# Profile loader: built-in profile, custom YAML, schema validation and name safety.

from __future__ import annotations

import pytest

from preflight.core.errors import ProfileError
from preflight.core.profile import load_profile, parse_profile


def test_builtin_node_profile():

    profile = load_profile("node")

    assert profile.name == "node"

    assert profile.stack == "node"

    assert profile.asvs_level == 1

    assert [a.name for a in profile.adapters] == ["gitleaks"]

    assert profile.adapters[0].network is False

    assert profile.adapters[0].timeout_seconds == 300


def test_custom_yaml_file(tmp_path):

    path = tmp_path / "custom.yaml"

    path.write_text(
        "name: custom\n"
        "stack: python\n"
        "asvs_level: 2\n"
        "adapters:\n"
        "  - name: gitleaks\n"
        "    timeout_seconds: 60\n",
        encoding="utf-8",
    )

    profile = load_profile(str(path))

    assert profile.asvs_level == 2

    assert profile.adapters[0].timeout_seconds == 60


@pytest.mark.parametrize(
    "text",
    [
        "name: x\nstack: node\nasvs_level: 5\nadapters:\n  - name: gitleaks\n",
        "name: x\nstack: node\nasvs_level: 1\nadapters: []\n",
        "name: x\nstack: node\nasvs_level: 1\n",
        "name: x\nstack: node\nasvs_level: 1\nextra: true\nadapters:\n  - name: gitleaks\n",
        "name: [unclosed\n",
    ],
)
def test_invalid_profiles_are_rejected(text):

    with pytest.raises(ProfileError):
        parse_profile(text)


@pytest.mark.parametrize("reference", ["../node", "Node", "no such", "missing"])
def test_unknown_or_unsafe_names_are_rejected(reference):

    with pytest.raises(ProfileError):
        load_profile(reference)


def test_unreadable_profile_file(tmp_path):

    with pytest.raises(ProfileError):
        load_profile(str(tmp_path / "absent.yaml"))
