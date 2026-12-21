# Canonical domain model (AGENTS.md sección 6); schema version is recorded in every AuditRun.

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "0.1.0"

SEVERITY_ORDER = ("critical", "high", "medium", "low", "info")


@dataclass(frozen=True)
class Target:
    path: Path

    name: str

    commit: str | None

    integrity_hash: str


@dataclass(frozen=True)
class AdapterSettings:
    name: str

    network: bool = False

    timeout_seconds: int = 300


@dataclass(frozen=True)
class Profile:
    name: str

    stack: str

    asvs_level: int

    adapters: tuple[AdapterSettings, ...]

    def to_dict(self) -> dict[str, Any]:

        return {
            "name": self.name,
            "stack": self.stack,
            "asvs_level": self.asvs_level,
            "adapters": [
                {"name": a.name, "network": a.network, "timeout_seconds": a.timeout_seconds}
                for a in self.adapters
            ],
        }


@dataclass(frozen=True)
class Finding:
    id: str

    fingerprint: str

    source_tool: str

    source_rule_id: str

    target_ref: str

    file: str

    line: int | None

    snippet_redacted: str

    category: str

    severity_proposed: str

    confidence: str

    cwe: str | None = None

    owasp_top10: str | None = None

    asvs_requirement: str | None = None

    evidence_refs: list[str] = field(default_factory=list)

    remediation_hint: str | None = None

    review_status: str = "pending"

    reviewer: str | None = None

    review_notes: str | None = None

    severity_final: str | None = None

    extras: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:

        return asdict(self)


@dataclass(frozen=True)
class ToolRecord:
    tool: str

    tool_version: str

    container_image: str

    artifact_name: str

    artifact_hash: str

    status: str

    error_message: str | None = None
