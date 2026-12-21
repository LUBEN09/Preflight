# Golden-file and property tests for SARIF -> Finding normalization and redaction.

from __future__ import annotations

import json
import re

import pytest

from preflight.core.errors import NormalizationError
from preflight.core.redaction import redact_secrets
from preflight.normalizers.sarif import SarifNormalizer

TARGET_REF = "sample-node-app"


def _normalizer(redact_all: bool = True) -> SarifNormalizer:

    return SarifNormalizer(category="secrets", redact_all_snippets=redact_all)


def test_matches_golden_file(sarif_sample, golden_findings):

    findings = _normalizer().normalize(sarif_sample, TARGET_REF)

    actual = [
        {k: v for k, v in f.to_dict().items() if k not in {"id", "fingerprint"}} for f in findings
    ]

    assert actual == json.loads(golden_findings.read_text(encoding="utf-8"))


def test_ids_and_fingerprints_are_unique_and_well_formed(sarif_sample):

    findings = _normalizer().normalize(sarif_sample, TARGET_REF)

    assert len({f.fingerprint for f in findings}) == 3

    for finding in findings:
        assert re.fullmatch(r"[0-9a-f]{32}", finding.fingerprint)

        assert finding.id == f"F-{finding.fingerprint[:12]}"


def test_fingerprints_ignore_result_order_and_line_numbers(sarif_sample, tmp_path):

    baseline = {f.fingerprint for f in _normalizer().normalize(sarif_sample, TARGET_REF)}

    data = json.loads(sarif_sample.read_text(encoding="utf-8"))

    results = data["runs"][0]["results"]

    results.reverse()

    for result in results:
        result["locations"][0]["physicalLocation"]["region"]["startLine"] += 10

    shifted = tmp_path / "shifted.sarif"

    shifted.write_text(json.dumps(data), encoding="utf-8")

    assert {f.fingerprint for f in _normalizer().normalize(shifted, TARGET_REF)} == baseline


def test_pattern_redaction_never_leaks_secrets(sarif_sample):

    findings = _normalizer(redact_all=False).normalize(sarif_sample, TARGET_REF)

    dumped = json.dumps([f.to_dict() for f in findings])

    assert "AKIAIOSFODNN7EXAMPLE" not in dumped

    assert "sk_live_" not in dumped

    snippets = {f.file: f.snippet_redacted for f in findings if f.line in {1, 3}}

    assert snippets["src/config.js"] == "[REDACTED]"

    assert snippets[".env"] == "API_KEY=[REDACTED]"


def test_redact_all_mode_hides_every_snippet(sarif_sample):

    findings = _normalizer(redact_all=True).normalize(sarif_sample, TARGET_REF)

    assert {f.snippet_redacted for f in findings} == {"[REDACTED]"}


def test_no_absolute_client_paths_in_output(sarif_sample):

    findings = _normalizer().normalize(sarif_sample, TARGET_REF)

    dumped = json.dumps([f.to_dict() for f in findings])

    assert "/target" not in dumped

    assert all(not f.file.startswith("/") for f in findings)


def _sarif(tmp_path, results, rules=None):

    data = {
        "version": "2.1.0",
        "runs": [{"tool": {"driver": {"name": "t", "rules": rules or []}}, "results": results}],
    }

    path = tmp_path / "in.sarif"

    path.write_text(json.dumps(data), encoding="utf-8")

    return path


def test_empty_results_yield_no_findings(tmp_path):

    assert _normalizer().normalize(_sarif(tmp_path, []), TARGET_REF) == []


def test_security_severity_overrides_level(tmp_path):

    rules = [{"id": "r1", "properties": {"security-severity": "9.8"}}]

    results = [{"ruleId": "r1", "level": "note", "message": {"text": "m"}}]

    findings = _normalizer().normalize(_sarif(tmp_path, results, rules), TARGET_REF)

    assert findings[0].severity_proposed == "critical"

    assert findings[0].file == ""


@pytest.mark.parametrize("content", ["not json", '{"runs": "x"}', "[]"])
def test_invalid_sarif_raises(tmp_path, content):

    path = tmp_path / "bad.sarif"

    path.write_text(content, encoding="utf-8")

    with pytest.raises(NormalizationError):
        _normalizer().normalize(path, TARGET_REF)


def test_missing_file_raises(tmp_path):

    with pytest.raises(NormalizationError):
        _normalizer().normalize(tmp_path / "absent.sarif", TARGET_REF)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("password=hunter2hunter2", "password=[REDACTED]"),
        ("key AKIAIOSFODNN7EXAMPLE end", "key [REDACTED] end"),
        ("ghp_abcdefghijklmnopqrstuvwxyz0123456789", "[REDACTED]"),
        (
            "-----BEGIN RSA PRIVATE KEY-----\nMIIEabc\n-----END RSA PRIVATE KEY-----",
            "[REDACTED]",
        ),
        ("hello world", "hello world"),
    ],
)
def test_redact_secrets_patterns(raw, expected):

    assert redact_secrets(raw) == expected
