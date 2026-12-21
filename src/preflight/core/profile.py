# Declarative profile loader, validated with JSON Schema.

from __future__ import annotations

import re
from importlib import resources
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from preflight.core.errors import ProfileError
from preflight.core.models import AdapterSettings, Profile

_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


PROFILE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["name", "stack", "asvs_level", "adapters"],
    "additionalProperties": False,
    "properties": {
        "name": {"type": "string", "pattern": "^[a-z0-9][a-z0-9_-]*$"},
        "stack": {"type": "string", "minLength": 1},
        "asvs_level": {"type": "integer", "enum": [1, 2, 3]},
        "adapters": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["name"],
                "additionalProperties": False,
                "properties": {
                    "name": {"type": "string", "minLength": 1},
                    "network": {"type": "boolean"},
                    "timeout_seconds": {"type": "integer", "minimum": 1, "maximum": 3600},
                },
            },
        },
    },
}


def load_profile(reference: str) -> Profile:

    path = Path(reference)

    if path.suffix in {".yaml", ".yml"}:
        try:
            text = path.read_text(encoding="utf-8")

        except OSError as exc:
            raise ProfileError(f"cannot read profile file: {type(exc).__name__}") from exc

        return parse_profile(text)

    if not _NAME.match(reference):
        raise ProfileError(f"invalid profile name: {reference!r}")

    resource = resources.files("preflight.profiles").joinpath(f"{reference}.yaml")

    if not resource.is_file():
        raise ProfileError(f"unknown profile: {reference}")

    return parse_profile(resource.read_text(encoding="utf-8"))


def parse_profile(text: str) -> Profile:

    try:
        data = yaml.safe_load(text)

    except yaml.YAMLError as exc:
        raise ProfileError("profile is not valid YAML") from exc

    validator = Draft202012Validator(PROFILE_SCHEMA)

    errors = [
        f"{'/'.join(str(p) for p in error.absolute_path) or '<root>'}: {error.message}"
        for error in validator.iter_errors(data)
    ]

    if errors:
        raise ProfileError("invalid profile: " + "; ".join(errors))

    adapters = tuple(
        AdapterSettings(
            name=item["name"],
            network=bool(item.get("network", False)),
            timeout_seconds=int(item.get("timeout_seconds", 300)),
        )
        for item in data["adapters"]
    )

    return Profile(
        name=data["name"],
        stack=data["stack"],
        asvs_level=int(data["asvs_level"]),
        adapters=adapters,
    )
