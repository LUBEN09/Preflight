# Markdown renderer: builds view data and delegates all wording to the decoupled Jinja template.

from __future__ import annotations

from pathlib import Path
from typing import Any, ClassVar

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from preflight.core.models import SEVERITY_ORDER, Finding
from preflight.renderers.base import ReportContext, ReportRenderer

TEMPLATE_DIR = Path(__file__).parent / "templates"

TEMPLATE_NAME = "markdown_report.md.jinja"


SEVERITY_LABELS = {
    "critical": "Crítica",
    "high": "Alta",
    "medium": "Media",
    "low": "Baja",
    "info": "Informativa",
}

REVIEW_LABELS = {
    "pending": "pendiente de revisión",
    "confirmed": "confirmado",
    "false_positive": "falso positivo",
    "accepted_risk": "riesgo aceptado",
}

PRIORITY_BY_SEVERITY = {
    "critical": "Inmediata",
    "high": "Inmediata",
    "medium": "Corto plazo",
    "low": "Planificada",
    "info": "Planificada",
}

DEFAULT_HINT = "Sin sugerencia automática; el auditor debe definir la remediación."


def _severity_of(finding: Finding) -> str:

    return finding.severity_final or finding.severity_proposed


def _rank(severity: str) -> int:

    return SEVERITY_ORDER.index(severity) if severity in SEVERITY_ORDER else len(SEVERITY_ORDER)


def _sort_key(finding: Finding) -> tuple[int, str, int, str]:

    return (_rank(_severity_of(finding)), finding.file, finding.line or 0, finding.id)


def _inline(text: str) -> str:

    return text.replace("`", "'").replace("\r", " ").replace("\n", " ")


def _cell(text: str) -> str:

    return _inline(text).replace("|", "/")


def _view(index: int, finding: Finding) -> dict[str, Any]:

    severity = _severity_of(finding)

    location = f"{finding.file}:{finding.line}" if finding.line else finding.file

    return {
        "index": index,
        "id": finding.id,
        "rule": _inline(finding.source_rule_id),
        "tool": _inline(finding.source_tool),
        "category": _inline(finding.category),
        "severity": SEVERITY_LABELS.get(severity, severity),
        "severity_kind": "confirmada" if finding.severity_final else "propuesta",
        "confidence": finding.confidence,
        "location": _inline(location),
        "cwe": finding.cwe or "n/d",
        "snippet": finding.snippet_redacted.replace("```", "'''"),
        "hint": _inline(finding.remediation_hint or DEFAULT_HINT),
        "review": REVIEW_LABELS.get(finding.review_status, finding.review_status),
    }


def _plan(findings: list[Finding]) -> list[dict[str, Any]]:

    groups: dict[tuple[str, str], list[Finding]] = {}

    for finding in findings:
        groups.setdefault((_severity_of(finding), finding.source_rule_id), []).append(finding)

    plan: list[dict[str, Any]] = []

    for (severity, rule), members in groups.items():
        files = sorted({m.file for m in members})

        shown = ", ".join(files[:5]) + (", ..." if len(files) > 5 else "")

        plan.append(
            {
                "priority": PRIORITY_BY_SEVERITY.get(severity, "Planificada"),
                "rule": _cell(rule),
                "severity": SEVERITY_LABELS.get(severity, severity),
                "count": len(members),
                "files": _cell(shown),
                "hint": _cell(members[0].remediation_hint or DEFAULT_HINT),
            }
        )

    return plan


class MarkdownRenderer(ReportRenderer):
    format_name: ClassVar[str] = "markdown"

    file_extension: ClassVar[str] = "md"

    def __init__(
        self, template_dir: Path = TEMPLATE_DIR, template_name: str = TEMPLATE_NAME
    ) -> None:

        self._template_name = template_name

        self._env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            undefined=StrictUndefined,
            keep_trailing_newline=True,
            trim_blocks=True,
            lstrip_blocks=True,
            autoescape=False,
        )

    def render(self, context: ReportContext) -> str:

        ordered = sorted(context.findings, key=_sort_key)

        counts = [
            {
                "label": SEVERITY_LABELS[sev],
                "count": sum(1 for f in ordered if _severity_of(f) == sev),
            }
            for sev in SEVERITY_ORDER
        ]

        failures = [t for t in context.tools if t.status != "success"]

        template = self._env.get_template(self._template_name)

        return template.render(
            context=context,
            findings=[_view(i, f) for i, f in enumerate(ordered, start=1)],
            severity_counts=counts,
            plan=_plan(ordered),
            tool_failures=failures,
        )
