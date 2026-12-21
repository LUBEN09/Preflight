# Adapter registry: the core resolves tools by name here and never imports a concrete adapter.

from __future__ import annotations

from preflight.adapters.base import ToolAdapter, ToolAdapterResult
from preflight.adapters.gitleaks import GitleaksAdapter
from preflight.core.errors import PreflightError

REGISTRY: dict[str, type[ToolAdapter]] = {GitleaksAdapter.name: GitleaksAdapter}


def available_adapters() -> list[str]:

    return sorted(REGISTRY)


def get_adapter(name: str) -> ToolAdapter:

    adapter_cls = REGISTRY.get(name)

    if adapter_cls is None:
        raise PreflightError(
            f"unsupported tool {name!r}; available: {', '.join(available_adapters())}"
        )

    return adapter_cls()


__all__ = ["REGISTRY", "ToolAdapter", "ToolAdapterResult", "available_adapters", "get_adapter"]
