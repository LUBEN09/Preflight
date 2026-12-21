# Shared fakes and fixtures: a scripted container runtime so no test needs Docker.

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import pytest

from preflight.adapters.gitleaks import GitleaksAdapter
from preflight.core.hashing import hash_tree
from preflight.core.models import Target

FIXTURES = Path(__file__).parent / "fixtures"


def _host_out_dir(args: Sequence[str]) -> Path | None:

    for index, arg in enumerate(args[:-1]):
        if arg == "-v" and args[index + 1].endswith(":/out"):
            return Path(args[index + 1][: -len(":/out")])

    return None


class FakeRunner:
    def __init__(
        self,
        sarif_path: Path | None = None,
        sarif_text: str | None = None,
        detect_returncode: int = 1,
        version: str = "8.18.4",
        version_returncode: int = 0,
        raise_timeout: bool = False,
        stderr: str = "",
    ) -> None:

        self.sarif_path = sarif_path

        self.sarif_text = sarif_text

        self.detect_returncode = detect_returncode

        self.version = version

        self.version_returncode = version_returncode

        self.raise_timeout = raise_timeout

        self.stderr = stderr

        self.calls: list[list[str]] = []

    def __call__(self, args: Sequence[str], timeout: int) -> subprocess.CompletedProcess[str]:

        command = list(args)

        self.calls.append(command)

        if command[1] == "kill":
            return subprocess.CompletedProcess(command, 0, "", "")

        if command[-1] == "version":
            return subprocess.CompletedProcess(
                command, self.version_returncode, f"{self.version}\n", ""
            )

        if self.raise_timeout:
            raise subprocess.TimeoutExpired(cmd=command, timeout=timeout)

        out_dir = _host_out_dir(command)

        if out_dir is not None:
            if self.sarif_text is not None:
                (out_dir / "gitleaks.sarif").write_text(self.sarif_text, encoding="utf-8")

            elif self.sarif_path is not None:
                shutil.copyfile(self.sarif_path, out_dir / "gitleaks.sarif")

        return subprocess.CompletedProcess(command, self.detect_returncode, "", self.stderr)


@pytest.fixture
def sarif_sample() -> Path:

    return FIXTURES / "sarif" / "gitleaks_sample.sarif"


@pytest.fixture
def golden_findings() -> Path:

    return FIXTURES / "sarif" / "gitleaks_sample.golden.json"


@pytest.fixture
def node_project() -> Path:

    return (FIXTURES / "node_project").resolve()


@pytest.fixture
def target(node_project: Path) -> Target:

    return Target(
        path=node_project,
        name=node_project.name,
        commit=None,
        integrity_hash=hash_tree(node_project),
    )


@pytest.fixture
def make_adapter(sarif_sample: Path) -> Callable[..., tuple[GitleaksAdapter, FakeRunner]]:

    def _make(**kwargs: Any) -> tuple[GitleaksAdapter, FakeRunner]:

        kwargs.setdefault("sarif_path", sarif_sample)

        runner = FakeRunner(**kwargs)

        return GitleaksAdapter(runtime="docker", runner=runner), runner

    return _make
