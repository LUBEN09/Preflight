# Renderer behaviour: required sections, severity ordering, escaping and empty-report wording.

from __future__ import annotations

from dataclasses import replace

from preflight.core.models import SCHEMA_VERSION, Finding, ToolRecord
from preflight.core.profile import load_profile
from preflight.normalizers.sarif import SarifNormalizer
from preflight.renderers.base import ReportContext
from preflight.renderers.markdown import MarkdownRenderer

SECTIONS = [
    "## 1. Resumen ejecutivo",
    "## 2. Alcance",
    "### Esto no cubre",
    "## 3. Metodología",
    "## 4. Hallazgos priorizados",
    "## 5. Plan de remediación",
    "## 6. Manifiesto de sellado",
]


def _context(target, findings: list[Finding], tools: list[ToolRecord] | None = None):

    return ReportContext(
        run_id="run-test",
        generated_at="2026-12-20T12:00:00Z",
        schema_version=SCHEMA_VERSION,
        target=target,
        profile=load_profile("node"),
        findings=findings,
        tools=tools
        if tools is not None
        else [ToolRecord("gitleaks", "8.18.4", "img:1", "gitleaks.sarif", "a" * 64, "success")],
        findings_hash="b" * 64,
    )


def test_report_has_all_sections_in_order(target, sarif_sample):

    findings = SarifNormalizer(category="secrets", redact_all_snippets=True).normalize(
        sarif_sample, target.name
    )

    report = MarkdownRenderer().render(_context(target, findings))

    positions = [report.index(section) for section in SECTIONS]

    assert positions == sorted(positions)

    assert report.endswith("\n")

    assert "alineado con OWASP ASVS nivel 1" in report

    assert "no constituye una certificación" in report


def test_findings_are_ordered_by_severity(target, sarif_sample):

    findings = SarifNormalizer(category="secrets", redact_all_snippets=True).normalize(
        sarif_sample, target.name
    )

    report = MarkdownRenderer().render(_context(target, findings))

    assert report.index("[Alta] aws-access-token") < report.index("[Media] generic-api-key")

    assert "| Alta | 1 |" in report

    assert "| Media | 2 |" in report

    assert "Inmediata" in report

    assert "pendiente de revisión" in report


def test_empty_report_does_not_claim_safety(target):

    report = MarkdownRenderer().render(_context(target, []))

    assert "no propusieron hallazgos" in report

    assert "**no** implica ausencia de vulnerabilidades" in report

    assert "Sin hallazgos." in report


def test_failed_tool_is_flagged(target):

    failed = ToolRecord("gitleaks", "unknown", "img:1", "", "", "failure", "timeout after 300s")

    report = MarkdownRenderer().render(_context(target, [], [failed]))

    assert "no terminaron correctamente" in report

    assert "timeout after 300s" in report


def test_markdown_breaking_characters_are_neutralized(target, sarif_sample):

    base = SarifNormalizer(category="secrets", redact_all_snippets=True).normalize(
        sarif_sample, target.name
    )[0]

    nasty = replace(
        base, source_rule_id="rule|`x`", remediation_hint="a|b\nc", snippet_redacted="```evil```"
    )

    report = MarkdownRenderer().render(_context(target, [nasty]))

    assert "rule/'x'" in report

    assert "a/b c" in report

    assert "```evil```" not in report
