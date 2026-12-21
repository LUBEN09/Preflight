# Adapter contract: run one analysis tool in isolation and return a ToolAdapterResult.

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, ClassVar, Literal

from preflight.core.models import AdapterSettings, Target

Status = Literal["success", "failure", "partial"]


@dataclass(frozen=True)
class ToolAdapterResult:
    tool: str

    tool_version: str

    container_image: str

    target_ref: str

    raw_artifact_path: str

    raw_artifact_format: str

    artifact_hash: str

    duration_ms: int

    exit_code: int

    status: Status

    error_message: str | None = None

    def to_dict(self) -> dict[str, Any]:

        return asdict(self)


class ToolAdapter(ABC):
    name: ClassVar[str]

    category: ClassVar[str]

    @abstractmethod
    def run(self, target: Target, settings: AdapterSettings, out_dir: Path) -> ToolAdapterResult:

        raise NotImplementedError
