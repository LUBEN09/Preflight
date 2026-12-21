# Normalizer contract: raw tool artifact in, canonical findings out.

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from preflight.core.models import Finding


class Normalizer(ABC):
    @abstractmethod
    def normalize(self, artifact_path: Path, target_ref: str) -> list[Finding]:

        raise NotImplementedError
