# Same input and versions produce byte-identical artifacts.

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import UTC, datetime

import pytest

from preflight.adapters.gitleaks import GitleaksAdapter
from preflight.core.errors import PreflightError, TargetError
from preflight.core.hashing import hash_tree, sha256_file
from preflight.core.pipeline import run_audit
from preflight.core.profile import load_profile

FIXED_NOW = datetime(2026, 12, 20, 12, 0, 0, tzinfo=UTC)


@pytest.fixture
def run_once(make_adapter, node_project):

    def _run(out_dir):

        adapter, _ = make_adapter()

        return run_audit(
            node_project,
            load_profile("node"),
            out_dir,
            adapters={"gitleaks": adapter},
            now=FIXED_NOW,
        )

    return _run


def test_two_runs_produce_identical_artifacts(run_once, tmp_path):

    first = run_once(tmp_path / "a")

    second = run_once(tmp_path / "b")

    assert first.run_id == second.run_id

    assert first.run_id.startswith("run-20261220T120000Z-")

    assert sha256_file(first.report_path) == sha256_file(second.report_path)

    assert sha256_file(first.findings_path) == sha256_file(second.findings_path)

    assert first.manifest_path.read_bytes() == second.manifest_path.read_bytes()

    assert [f.fingerprint for f in first.findings] == [f.fingerprint for f in second.findings]

    assert first.results[0].artifact_hash == second.results[0].artifact_hash


def test_manifest_seals_the_run(run_once, tmp_path, node_project):

    outcome = run_once(tmp_path / "out")

    manifest = json.loads(outcome.manifest_path.read_text(encoding="utf-8"))

    assert (
        manifest["findings_hash"] == hashlib.sha256(outcome.findings_path.read_bytes()).hexdigest()
    )

    assert manifest["report"]["sha256"] == sha256_file(outcome.report_path)

    assert manifest["findings_count"] == 3

    assert manifest["target"]["integrity_hash"] == hash_tree(node_project)

    tool = manifest["tools"][0]

    raw = outcome.out_dir / "raw" / "gitleaks" / "gitleaks.sarif"

    assert tool["artifact_hash"] == sha256_file(raw)

    assert tool["version"] == "8.18.4"


def test_report_contains_no_secrets_or_client_paths(run_once, tmp_path, node_project):

    outcome = run_once(tmp_path / "out")

    report = outcome.report_path.read_text(encoding="utf-8")

    persisted = outcome.findings_path.read_text(encoding="utf-8")

    for text in (report, persisted):
        assert "AKIAIOSFODNN7EXAMPLE" not in text

        assert "sk_live_" not in text

        assert str(node_project) not in text

        assert "/target" not in text

    assert "[REDACTED]" in report

    assert "BORRADOR" in report


def test_tree_hash_is_stable_and_detects_changes(node_project, tmp_path):

    copy = tmp_path / "copy"

    shutil.copytree(node_project, copy)

    baseline = hash_tree(copy)

    assert baseline == hash_tree(node_project)

    (copy / ".git").mkdir()

    (copy / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")

    assert hash_tree(copy) == baseline

    (copy / "src" / "index.js").write_text("changed\n", encoding="utf-8")

    assert hash_tree(copy) != baseline


def test_output_directory_must_be_empty(run_once, tmp_path):

    out = tmp_path / "out"

    run_once(out)

    with pytest.raises(PreflightError, match="immutable"):
        run_once(out)


def test_output_directory_cannot_live_inside_target(make_adapter, tmp_path, node_project):

    copy = tmp_path / "project"

    shutil.copytree(node_project, copy)

    adapter, _ = make_adapter()

    with pytest.raises(TargetError, match="outside the target"):
        run_audit(
            copy, load_profile("node"), copy / "out", adapters={"gitleaks": adapter}, now=FIXED_NOW
        )


def test_failed_tool_is_reported_not_hidden(make_adapter, tmp_path, node_project):

    adapter, _ = make_adapter(sarif_path=None, detect_returncode=2)

    assert isinstance(adapter, GitleaksAdapter)

    outcome = run_audit(
        node_project,
        load_profile("node"),
        tmp_path / "out",
        adapters={"gitleaks": adapter},
        now=FIXED_NOW,
    )

    report = outcome.report_path.read_text(encoding="utf-8")

    assert outcome.has_failures

    assert outcome.findings == []

    assert "no terminaron correctamente" in report
