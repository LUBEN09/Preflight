# SARIF 2.1.0 normalizer: stable fingerprints, relative paths and mandatory secret redaction.

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from preflight.core.errors import NormalizationError
from preflight.core.models import Finding
from preflight.core.redaction import REDACTED, redact_secrets
from preflight.normalizers.base import Normalizer

_LEVEL_TO_SEVERITY = {"error": "high", "warning": "medium", "note": "low", "none": "info"}

_PRECISION_TO_CONFIDENCE = {"very-high": "high", "high": "high", "medium": "medium", "low": "low"}

_CWE = re.compile(r"cwe[-_/ ]?(\d+)", re.IGNORECASE)


def _dict(value: object) -> dict[str, Any]:

    return value if isinstance(value, dict) else {}


def _list(value: object) -> list[Any]:

    return value if isinstance(value, list) else []


def _text(value: object, default: str = "") -> str:

    return value if isinstance(value, str) else default


def _severity(level: str, properties: dict[str, Any]) -> str:

    raw = properties.get("security-severity")

    if isinstance(raw, str | int | float) and not isinstance(raw, bool):
        try:
            score = float(raw)

        except ValueError:
            return _LEVEL_TO_SEVERITY.get(level, "medium")

        if score >= 9.0:
            return "critical"

        if score >= 7.0:
            return "high"

        if score >= 4.0:
            return "medium"

        if score > 0.0:
            return "low"

        return "info"

    return _LEVEL_TO_SEVERITY.get(level, "medium")


def _cwe(tags: list[str]) -> str | None:

    for tag in tags:
        match = _CWE.search(tag)

        if match:
            return f"CWE-{match.group(1)}"

    return None


@dataclass(frozen=True)
class _Raw:
    tool: str

    rule_id: str

    file: str

    line: int | None

    snippet: str

    snippet_hash: str

    message: str

    level: str

    severity: str

    confidence: str

    cwe: str | None

    hint: str | None


class SarifNormalizer(Normalizer):
    def __init__(
        self,
        category: str = "unknown",
        redact_all_snippets: bool = False,
        path_prefixes: tuple[str, ...] = ("/target/",),
    ) -> None:

        self._category = category

        self._redact_all = redact_all_snippets

        self._prefixes = path_prefixes

    def normalize(self, artifact_path: Path, target_ref: str) -> list[Finding]:

        data = self._load(artifact_path)

        raws: list[_Raw] = []

        for run in _list(data.get("runs")):
            raws.extend(self._parse_run(_dict(run)))

        raws.sort(key=lambda r: (r.file, r.line or 0, r.rule_id, r.snippet_hash, r.tool))

        seen: dict[tuple[str, str, str, str], int] = {}

        findings: list[Finding] = []

        for raw in raws:
            key = (raw.tool, raw.rule_id, raw.file, raw.snippet_hash)

            occurrence = seen.get(key, 0)

            seen[key] = occurrence + 1

            material = "|".join([*key, str(occurrence)])

            fingerprint = hashlib.sha256(material.encode("utf-8")).hexdigest()[:32]

            location = f"{raw.file}:{raw.line}" if raw.line else raw.file

            findings.append(
                Finding(
                    id=f"F-{fingerprint[:12]}",
                    fingerprint=fingerprint,
                    source_tool=raw.tool,
                    source_rule_id=raw.rule_id,
                    target_ref=target_ref,
                    file=raw.file,
                    line=raw.line,
                    snippet_redacted=raw.snippet,
                    category=self._category,
                    cwe=raw.cwe,
                    severity_proposed=raw.severity,
                    confidence=raw.confidence,
                    evidence_refs=[location],
                    remediation_hint=raw.hint,
                    extras={"sarif_level": raw.level, "message": raw.message},
                )
            )

        return findings

    @staticmethod
    def _load(path: Path) -> dict[str, Any]:

        try:
            data = json.loads(path.read_text(encoding="utf-8"))

        except (OSError, ValueError) as exc:
            raise NormalizationError(f"cannot read SARIF artifact: {type(exc).__name__}") from exc

        if not isinstance(data, dict) or not isinstance(data.get("runs"), list):
            raise NormalizationError("invalid SARIF: missing 'runs' list")

        return data

    def _parse_run(self, run: dict[str, Any]) -> list[_Raw]:

        driver = _dict(_dict(run.get("tool")).get("driver"))

        tool = _text(driver.get("name"), "unknown")

        rules = {_text(_dict(r).get("id")): _dict(r) for r in _list(driver.get("rules"))}

        return [self._parse_result(tool, rules, _dict(r)) for r in _list(run.get("results"))]

    def _parse_result(
        self, tool: str, rules: dict[str, dict[str, Any]], result: dict[str, Any]
    ) -> _Raw:

        rule_id = _text(result.get("ruleId"), "unknown")

        rule = rules.get(rule_id, {})

        properties = _dict(rule.get("properties"))

        tags = [str(tag) for tag in _list(properties.get("tags"))]

        locations = _list(result.get("locations"))

        physical = _dict(_dict(locations[0] if locations else None).get("physicalLocation"))

        region = _dict(physical.get("region"))

        raw_line = region.get("startLine")

        line = raw_line if isinstance(raw_line, int) and not isinstance(raw_line, bool) else None

        file = self._relativize(_text(_dict(physical.get("artifactLocation")).get("uri")))

        snippet = self._redact_snippet(_text(_dict(region.get("snippet")).get("text")))

        snippet_hash = hashlib.sha256(" ".join(snippet.split()).encode("utf-8")).hexdigest()[:16]

        default_level = _text(_dict(rule.get("defaultConfiguration")).get("level"), "warning")

        level = _text(result.get("level"), default_level)

        message = redact_secrets(
            self._strip_prefixes(_text(_dict(result.get("message")).get("text")))
        )

        hint_text = redact_secrets(_text(_dict(rule.get("help")).get("text")))

        precision = _text(properties.get("precision"))

        return _Raw(
            tool=tool,
            rule_id=rule_id,
            file=file,
            line=line,
            snippet=snippet,
            snippet_hash=snippet_hash,
            message=message,
            level=level,
            severity=_severity(level, properties),
            confidence=_PRECISION_TO_CONFIDENCE.get(precision, "medium"),
            cwe=_cwe(tags),
            hint=hint_text or None,
        )

    def _redact_snippet(self, snippet: str) -> str:

        stripped = snippet.strip()

        if not stripped:
            return ""

        if self._redact_all:
            return REDACTED

        return redact_secrets(stripped, aggressive=True)

    def _strip_prefixes(self, text: str) -> str:

        for prefix in self._prefixes:
            text = text.replace(prefix, "")

        return text

    def _relativize(self, uri: str) -> str:

        path = uri.removeprefix("file://").replace("\\", "/")

        for prefix in self._prefixes:
            if path.startswith(prefix):
                path = path[len(prefix) :]

                break

        return path.lstrip("/")
