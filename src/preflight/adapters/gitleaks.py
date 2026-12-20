"""Isolated Gitleaks adapter."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal

AdapterStatus = Literal["success", "failure", "partial"]


class AdapterExecutionError(RuntimeError):
    """Raised when the analyzer cannot produce a valid SARIF artifact."""


@dataclass(frozen=True)
class GitleaksConfig:
    """Gitleaks settings loaded from a profile."""

    image: str
    version: str
    command: tuple[str, ...]
    output_path: PurePosixPath
    user: str
    network: str
    read_only: bool
    remove: bool
    timeout_seconds: int = 300

    @classmethod
    def from_profile(cls, profile: Mapping[str, object]) -> GitleaksConfig:
        """Build an immutable config from a declarative profile."""
        adapter = _mapping(profile.get("adapter"), "adapter")
        isolation = _mapping(profile.get("isolation"), "isolation")
        output = _mapping(adapter.get("output"), "adapter.output")

        command = _string_sequence(adapter.get("command"), "adapter.command")
        if not command:
            raise ValueError("adapter.command must not be empty")

        network = _string(isolation.get("network"), "isolation.network")
        if network != "none":
            raise ValueError("isolation.network must be 'none'")

        return cls(
            image=_string(adapter.get("image"), "adapter.image"),
            version=_string(adapter.get("version"), "adapter.version"),
            command=command,
            output_path=PurePosixPath(
                _string(output.get("path"), "adapter.output.path")
            ),
            user=_string(isolation.get("user"), "isolation.user"),
            network=network,
            read_only=_boolean(
                isolation.get("read_only"), "isolation.read_only"
            ),
            remove=_boolean(isolation.get("remove"), "isolation.remove"),
        )


@dataclass(frozen=True)
class ToolAdapterResult:
    """Metadata and raw SARIF artifact produced by an adapter."""

    tool: str
    tool_version: str
    container_image: str
    raw_artifact_path: Path
    artifact_hash: str
    duration_ms: int
    exit_code: int
    status: AdapterStatus
    error_message: str | None = None


def run_gitleaks(
    target: Path,
    output_dir: Path,
    config: GitleaksConfig,
    *,
    runtime: str | None = None,
) -> ToolAdapterResult:
    """Run Gitleaks in an isolated container and return its SARIF artifact."""
    target = target.resolve()
    output_dir = output_dir.resolve()

    if not target.is_dir():
        raise AdapterExecutionError("Target is not a readable directory")

    output_dir.mkdir(parents=True, exist_ok=True)
    output_dir.chmod(0o777)

    artifact_path = output_dir / config.output_path.name
    artifact_path.unlink(missing_ok=True)

    runtime_executable = _resolve_runtime(runtime)
    container_command = _container_command(
        runtime_executable,
        target,
        output_dir,
        config,
    )

    started_at = time.monotonic()
    try:
        completed = subprocess.run(
            container_command,
            check=False,
            capture_output=True,
            text=True,
            timeout=config.timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise AdapterExecutionError(
            "Gitleaks execution exceeded its timeout"
        ) from exc
    except OSError as exc:
        raise AdapterExecutionError(
            "Container runtime could not execute Gitleaks"
        ) from exc

    duration_ms = int((time.monotonic() - started_at) * 1000)
    if not _is_valid_sarif(artifact_path):
        raise AdapterExecutionError(
            "Gitleaks did not produce a valid SARIF artifact"
        )

    status: AdapterStatus = "success" if completed.returncode == 0 else "partial"
    error_message = (
        "Gitleaks exited with a non-zero status"
        if completed.returncode != 0
        else None
    )

    return ToolAdapterResult(
        tool="gitleaks",
        tool_version=config.version,
        container_image=config.image,
        raw_artifact_path=artifact_path,
        artifact_hash=hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
        duration_ms=duration_ms,
        exit_code=completed.returncode,
        status=status,
        error_message=error_message,
    )


def _container_command(
    runtime: str,
    target: Path,
    output_dir: Path,
    config: GitleaksConfig,
) -> list[str]:
    command = [
        runtime,
        "run",
        "--pull=never",
    ]
    if config.remove:
        command.append("--rm")
    command.extend(
        [
            "--network=none",
            "--user",
            config.user,
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--mount",
            f"type=bind,source={target},target=/target,readonly",
            "--mount",
            f"type=bind,source={output_dir},target={config.output_path.parent}",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "--entrypoint",
            config.command[0],
            config.image,
            *config.command[1:],
        ]
    )
    if config.read_only:
        command.insert(3, "--read-only")
    return command


def _resolve_runtime(runtime: str | None) -> str:
    candidates = (runtime,) if runtime else ("docker", "podman")
    for candidate in candidates:
        if candidate is None:
            continue
        executable = shutil.which(candidate)
        if executable:
            return executable
    raise AdapterExecutionError("No supported container runtime is available")


def _is_valid_sarif(path: Path) -> bool:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return (
        isinstance(document, dict)
        and document.get("version") == "2.1.0"
        and isinstance(document.get("runs"), list)
    )


def _mapping(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} must be a mapping")
    return value


def _string(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _boolean(value: object, field: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{field} must be a boolean")
    return value


def _string_sequence(value: object, field: str) -> tuple[str, ...]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise ValueError(f"{field} must be a sequence of strings")
    items = tuple(value)
    if not all(isinstance(item, str) for item in items):
        raise ValueError(f"{field} must be a sequence of strings")
    return tuple(item for item in items if isinstance(item, str))
