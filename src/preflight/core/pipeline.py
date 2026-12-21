# Audit pipeline: ingest, execute, normalize, render and seal.

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from preflight.adapters import get_adapter
from preflight.adapters.base import ToolAdapter, ToolAdapterResult
from preflight.core.errors import PreflightError, TargetError
from preflight.core.hashing import hash_tree, sha256_bytes, sha256_file
from preflight.core.models import (
    SCHEMA_VERSION,
    AdapterSettings,
    Finding,
    Profile,
    Target,
    ToolRecord,
)
from preflight.normalizers.base import Normalizer
from preflight.normalizers.sarif import SarifNormalizer
from preflight.renderers.base import ReportContext, ReportRenderer
from preflight.renderers.markdown import MarkdownRenderer

_SHA = re.compile(r"^[0-9a-f]{40,64}$")


@dataclass(frozen=True)
class AuditOutcome:
    run_id: str

    out_dir: Path

    report_path: Path

    findings_path: Path

    manifest_path: Path

    findings: list[Finding]

    results: list[ToolAdapterResult]

    @property
    def has_failures(self) -> bool:

        return any(result.status == "failure" for result in self.results)


def run_audit(
    target_path: Path,
    profile: Profile,
    out_dir: Path,
    *,
    adapters: Mapping[str, ToolAdapter] | None = None,
    renderer: ReportRenderer | None = None,
    now: datetime | None = None,
) -> AuditOutcome:

    target = _build_target(target_path)

    selected = _resolve_adapters(profile, adapters)

    root = _prepare_out_dir(out_dir, target)

    moment = (now or datetime.now(UTC)).astimezone(UTC).replace(microsecond=0)

    config_hash = sha256_bytes(
        _canonical(
            {
                "schema": SCHEMA_VERSION,
                "profile": profile.to_dict(),
                "target": target.integrity_hash,
            }
        ).encode("utf-8")
    )

    run_id = f"run-{moment:%Y%m%dT%H%M%SZ}-{config_hash[:8]}"

    generated_at = f"{moment:%Y-%m-%dT%H:%M:%SZ}"

    results: list[ToolAdapterResult] = []

    findings: list[Finding] = []

    for settings, adapter in selected:
        result = adapter.run(target, settings, root)

        results.append(result)

        _write_json(root / "raw" / adapter.name / "adapter-result.json", result.to_dict())

        if result.status == "failure":
            continue

        normalizer = _normalizer_for(result.raw_artifact_format, adapter)

        findings.extend(normalizer.normalize(root / result.raw_artifact_path, target.name))

    findings.sort(key=lambda f: (f.file, f.line or 0, f.source_rule_id, f.id))

    findings_path = root / "normalized" / "findings.json"

    _write_json(
        findings_path,
        {"schema_version": SCHEMA_VERSION, "findings": [f.to_dict() for f in findings]},
    )

    findings_hash = sha256_file(findings_path)

    tools = [_record(result) for result in results]

    active_renderer = renderer or MarkdownRenderer()

    context = ReportContext(
        run_id=run_id,
        generated_at=generated_at,
        schema_version=SCHEMA_VERSION,
        target=target,
        profile=profile,
        findings=findings,
        tools=tools,
        findings_hash=findings_hash,
    )

    report_path = root / f"report.{active_renderer.file_extension}"

    _write_text(report_path, active_renderer.render(context))

    manifest_path = root / "manifest.json"

    _write_json(
        manifest_path,
        {
            "schema_version": SCHEMA_VERSION,
            "run_id": run_id,
            "generated_at": generated_at,
            "target": {
                "name": target.name,
                "commit": target.commit,
                "integrity_hash": target.integrity_hash,
            },
            "profile": profile.to_dict(),
            "config_hash": config_hash,
            "tools": [
                {
                    "tool": t.tool,
                    "version": t.tool_version,
                    "image": t.container_image,
                    "artifact": t.artifact_name,
                    "artifact_hash": t.artifact_hash,
                    "status": t.status,
                }
                for t in tools
            ],
            "findings_hash": findings_hash,
            "findings_count": len(findings),
            "report": {"file": report_path.name, "sha256": sha256_file(report_path)},
        },
    )

    return AuditOutcome(
        run_id=run_id,
        out_dir=root,
        report_path=report_path,
        findings_path=findings_path,
        manifest_path=manifest_path,
        findings=findings,
        results=results,
    )


def _build_target(target_path: Path) -> Target:

    resolved = target_path.resolve()

    if not resolved.is_dir():
        raise TargetError("target must be an existing directory")

    return Target(
        path=resolved,
        name=resolved.name,
        commit=_read_commit(resolved),
        integrity_hash=hash_tree(resolved),
    )


def _read_commit(root: Path) -> str | None:

    try:
        content = (root / ".git" / "HEAD").read_text(encoding="utf-8").strip()

        if content.startswith("ref: "):
            content = (root / ".git" / content[5:]).read_text(encoding="utf-8").strip()

    except OSError:
        return None

    return content if _SHA.match(content) else None


def _resolve_adapters(
    profile: Profile, overrides: Mapping[str, ToolAdapter] | None
) -> list[tuple[AdapterSettings, ToolAdapter]]:

    selected: list[tuple[AdapterSettings, ToolAdapter]] = []

    for settings in profile.adapters:
        if overrides and settings.name in overrides:
            selected.append((settings, overrides[settings.name]))

        else:
            selected.append((settings, get_adapter(settings.name)))

    return selected


def _prepare_out_dir(out_dir: Path, target: Target) -> Path:

    root = out_dir.resolve()

    if root == target.path or target.path in root.parents:
        raise TargetError("output directory must be outside the target")

    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise PreflightError(
            "output directory must not exist or be empty: audit runs are immutable"
        )

    root.mkdir(parents=True, exist_ok=True)

    return root


def _normalizer_for(artifact_format: str, adapter: ToolAdapter) -> Normalizer:

    if artifact_format == "sarif":
        return SarifNormalizer(
            category=adapter.category, redact_all_snippets=adapter.category == "secrets"
        )

    raise PreflightError(f"no normalizer registered for format {artifact_format!r}")


def _record(result: ToolAdapterResult) -> ToolRecord:

    name = Path(result.raw_artifact_path).name if result.raw_artifact_path else ""

    return ToolRecord(
        tool=result.tool,
        tool_version=result.tool_version,
        container_image=result.container_image,
        artifact_name=name,
        artifact_hash=result.artifact_hash,
        status=result.status,
        error_message=result.error_message,
    )


def _canonical(payload: Any) -> str:

    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _write_text(path: Path, text: str) -> None:

    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(text, encoding="utf-8", newline="\n")


def _write_json(path: Path, payload: Any) -> None:

    _write_text(path, json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False) + "\n")
