# Exception hierarchy shared across the pipeline.

from __future__ import annotations


class PreflightError(Exception):
    pass


class ProfileError(PreflightError):
    pass


class TargetError(PreflightError):
    pass


class NormalizationError(PreflightError):
    pass
