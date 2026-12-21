# Renderer contract: canonical model plus context in, report text out.

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from typing import ClassVar

from preflight.core.models import Finding, Profile, Target, ToolRecord


@dataclass(frozen=True)
class ReportContext:
    run_id: str

    generated_at: str

    schema_version: str

    target: Target

    profile: Profile

    findings: Sequence[Finding]

    tools: Sequence[ToolRecord]

    findings_hash: str


class ReportRenderer(ABC):
    format_name: ClassVar[str]

    file_extension: ClassVar[str]

    @abstractmethod
    def render(self, context: ReportContext) -> str:

        raise NotImplementedError
