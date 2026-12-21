# Gitleaks adapter: isolated container run producing SARIF.

from __future__ import annotations

import json
import shutil
import subprocess
import time
import uuid
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import ClassVar, TypeAlias

from preflight.adapters.base import Status, ToolAdapter, ToolAdapterResult
from preflight.core.hashing import sha256_file
from preflight.core.models import AdapterSettings, Target
from preflight.core.redaction import redact_secrets

IMAGE = "zricethezav/gitleaks:latest"

SARIF_NAME = "gitleaks.sarif"

UNPRIVILEGED_USER = "65534:65534"


_RUNTIMES = ("docker", "podman")

_OK_EXIT_CODES = frozenset({0, 1})

_VERSION_TIMEOUT = 120

_KILL_TIMEOUT = 30


CommandRunner: TypeAlias = Callable[[Sequence[str], int], "subprocess.CompletedProcess[str]"]


def default_runner(args: Sequence[str], timeout: int) -> subprocess.CompletedProcess[str]:

    return subprocess.run(list(args), capture_output=True, text=True, timeout=timeout, check=False)


def detect_runtime() -> str | None:

    for candidate in _RUNTIMES:
        if shutil.which(candidate):
            return candidate

    return None


def _is_valid_sarif(path: Path) -> bool:

    if not path.is_file() or path.stat().st_size == 0:
        return False

    try:
        data = json.loads(path.read_text(encoding="utf-8"))

    except (OSError, ValueError):
        return False

    return isinstance(data, dict) and isinstance(data.get("runs"), list)


class GitleaksAdapter(ToolAdapter):
    name: ClassVar[str] = "gitleaks"

    category: ClassVar[str] = "secrets"

    def __init__(
        self,
        runtime: str | None = None,
        runner: CommandRunner = default_runner,
        image: str = IMAGE,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:

        self._runtime = runtime

        self._runner = runner

        self._image = image

        self._clock = clock

    def run(self, target: Target, settings: AdapterSettings, out_dir: Path) -> ToolAdapterResult:

        started = self._clock()

        raw_dir = out_dir / "raw" / self.name

        raw_dir.mkdir(parents=True, exist_ok=True)

        raw_dir.chmod(0o777)

        runtime = self._runtime or detect_runtime()

        if runtime is None:
            return self._result(
                target,
                started,
                version="unknown",
                status="failure",
                exit_code=-1,
                error="no container runtime found (docker or podman)",
            )

        try:
            version = self._tool_version(runtime)

        except (subprocess.TimeoutExpired, OSError):
            version = None

        if version is None:
            return self._result(
                target,
                started,
                version="unknown",
                status="failure",
                exit_code=-1,
                error="cannot determine tool version",
            )

        container = f"preflight-{self.name}-{uuid.uuid4().hex[:8]}"

        command = self._command(runtime, container, target, settings, raw_dir)

        try:
            completed = self._runner(command, settings.timeout_seconds)

        except subprocess.TimeoutExpired:
            self._kill(runtime, container)

            return self._result(
                target,
                started,
                version=version,
                status="failure",
                exit_code=-1,
                error=f"timeout after {settings.timeout_seconds}s",
            )

        except OSError as exc:
            return self._result(
                target,
                started,
                version=version,
                status="failure",
                exit_code=-1,
                error=f"container runtime failed to start: {type(exc).__name__}",
            )

        artifact = raw_dir / SARIF_NAME

        detail = self._sanitize(completed.stderr, target)

        code = completed.returncode

        if not _is_valid_sarif(artifact):
            return self._result(
                target,
                started,
                version=version,
                status="failure",
                exit_code=code,
                error=f"no valid SARIF produced (exit code {code}): {detail}",
            )

        if code in _OK_EXIT_CODES:
            return self._result(
                target,
                started,
                version=version,
                status="success",
                exit_code=code,
                artifact=artifact,
            )

        return self._result(
            target,
            started,
            version=version,
            status="partial",
            exit_code=code,
            artifact=artifact,
            error=f"tool exited with code {code}: {detail}",
        )

    def _command(
        self,
        runtime: str,
        container: str,
        target: Target,
        settings: AdapterSettings,
        raw_dir: Path,
    ) -> list[str]:

        args = [
            runtime,
            "run",
            "--rm",
            "--name",
            container,
            "--user",
            UNPRIVILEGED_USER,
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--read-only",
            "--tmpfs",
            "/tmp",
        ]

        if not settings.network:
            args += ["--network", "none"]

        args += [
            "-v",
            f"{target.path}:/target:ro",
            "-v",
            f"{raw_dir}:/out",
            self._image,
            "detect",
            "--source",
            "/target",
            "--no-git",
            "--redact",
            "--no-banner",
            "--report-format",
            "sarif",
            "--report-path",
            f"/out/{SARIF_NAME}",
        ]

        return args

    def _tool_version(self, runtime: str) -> str | None:

        completed = self._runner(
            [
                runtime,
                "run",
                "--rm",
                "--network",
                "none",
                "--user",
                UNPRIVILEGED_USER,
                self._image,
                "version",
            ],
            _VERSION_TIMEOUT,
        )

        version = completed.stdout.strip()

        if completed.returncode != 0 or not version:
            return None

        return version

    def _kill(self, runtime: str, container: str) -> None:

        try:
            self._runner([runtime, "kill", container], _KILL_TIMEOUT)

        except (subprocess.TimeoutExpired, OSError):
            return

    @staticmethod
    def _sanitize(text: str, target: Target) -> str:

        cleaned = (text or "").replace(str(target.path), "<target>")

        return redact_secrets(cleaned)[:500].strip()

    def _result(
        self,
        target: Target,
        started: float,
        *,
        version: str,
        status: Status,
        exit_code: int,
        artifact: Path | None = None,
        error: str | None = None,
    ) -> ToolAdapterResult:

        return ToolAdapterResult(
            tool=self.name,
            tool_version=version,
            container_image=self._image,
            target_ref=target.name,
            raw_artifact_path=f"raw/{self.name}/{SARIF_NAME}" if artifact else "",
            raw_artifact_format="sarif",
            artifact_hash=sha256_file(artifact) if artifact else "",
            duration_ms=int((self._clock() - started) * 1000),
            exit_code=exit_code,
            status=status,
            error_message=error,
        )
