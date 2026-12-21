# Contract tests for GitleaksAdapter using a scripted runner (no Docker required).

from __future__ import annotations

import hashlib
import shutil

import pytest

from preflight.adapters import available_adapters, get_adapter
from preflight.adapters.gitleaks import IMAGE, SARIF_NAME, GitleaksAdapter
from preflight.core.errors import PreflightError
from preflight.core.models import AdapterSettings

SETTINGS = AdapterSettings(name="gitleaks")


def test_success_returns_complete_result(make_adapter, target, tmp_path):

    adapter, _ = make_adapter()

    result = adapter.run(target, SETTINGS, tmp_path)

    artifact = tmp_path / result.raw_artifact_path

    assert result.status == "success"

    assert result.tool == "gitleaks"

    assert result.tool_version == "8.18.4"

    assert result.container_image == IMAGE

    assert result.target_ref == target.name

    assert result.exit_code == 1

    assert result.raw_artifact_format == "sarif"

    assert result.raw_artifact_path == f"raw/gitleaks/{SARIF_NAME}"

    assert result.artifact_hash == hashlib.sha256(artifact.read_bytes()).hexdigest()

    assert result.duration_ms >= 0

    assert result.error_message is None


def test_clean_scan_exit_zero_is_success(make_adapter, target, tmp_path):

    adapter, _ = make_adapter(detect_returncode=0)

    assert adapter.run(target, SETTINGS, tmp_path).status == "success"


def test_container_is_isolated(make_adapter, target, tmp_path):

    adapter, runner = make_adapter()

    adapter.run(target, SETTINGS, tmp_path)

    detect = runner.calls[-1]

    assert detect[:2] == ["docker", "run"]

    assert "--rm" in detect

    assert detect[detect.index("--network") + 1] == "none"

    assert detect[detect.index("--user") + 1] == "65534:65534"

    assert detect[detect.index("--cap-drop") + 1] == "ALL"

    assert "--read-only" in detect

    assert "--redact" in detect

    assert "--no-git" in detect

    assert f"{target.path}:/target:ro" in detect

    assert detect.count("-v") == 2

    assert detect[detect.index("--report-format") + 1] == "sarif"


def test_network_is_only_enabled_when_profile_allows_it(make_adapter, target, tmp_path):

    adapter, runner = make_adapter()

    adapter.run(target, AdapterSettings(name="gitleaks", network=True), tmp_path)

    assert "--network" not in runner.calls[-1]


def test_missing_runtime_fails_without_running_anything(
    monkeypatch, make_adapter, target, tmp_path
):

    _, runner = make_adapter()

    monkeypatch.setattr(shutil, "which", lambda name: None)

    adapter = GitleaksAdapter(runtime=None, runner=runner)

    result = adapter.run(target, SETTINGS, tmp_path)

    assert result.status == "failure"

    assert "container runtime" in (result.error_message or "")

    assert runner.calls == []


def test_timeout_fails_and_kills_container(make_adapter, target, tmp_path):

    adapter, runner = make_adapter(raise_timeout=True)

    result = adapter.run(target, SETTINGS, tmp_path)

    assert result.status == "failure"

    assert "timeout" in (result.error_message or "")

    assert result.raw_artifact_path == ""

    assert result.artifact_hash == ""

    assert any(call[1] == "kill" for call in runner.calls)


def test_nonzero_exit_with_valid_sarif_is_partial(make_adapter, target, tmp_path):

    adapter, _ = make_adapter(detect_returncode=2)

    result = adapter.run(target, SETTINGS, tmp_path)

    assert result.status == "partial"

    assert result.exit_code == 2

    assert result.artifact_hash != ""

    assert "2" in (result.error_message or "")


def test_missing_artifact_is_failure(make_adapter, target, tmp_path):

    adapter, _ = make_adapter(sarif_path=None, detect_returncode=2)

    result = adapter.run(target, SETTINGS, tmp_path)

    assert result.status == "failure"

    assert result.artifact_hash == ""


def test_corrupt_artifact_is_failure(make_adapter, target, tmp_path):

    adapter, _ = make_adapter(sarif_path=None, sarif_text="{not json", detect_returncode=0)

    result = adapter.run(target, SETTINGS, tmp_path)

    assert result.status == "failure"

    assert "no valid SARIF" in (result.error_message or "")


def test_version_failure_is_failure(make_adapter, target, tmp_path):

    adapter, runner = make_adapter(version_returncode=1)

    result = adapter.run(target, SETTINGS, tmp_path)

    assert result.status == "failure"

    assert "version" in (result.error_message or "")

    assert len(runner.calls) == 1


def test_error_message_hides_target_path_and_secrets(make_adapter, target, tmp_path):

    stderr = f"failed reading {target.path}/.env with key AKIAIOSFODNN7EXAMPLE"

    adapter, _ = make_adapter(sarif_path=None, detect_returncode=2, stderr=stderr)

    message = adapter.run(target, SETTINGS, tmp_path).error_message or ""

    assert str(target.path) not in message

    assert "AKIAIOSFODNN7EXAMPLE" not in message

    assert "<target>" in message

    assert "[REDACTED]" in message


def test_registry_resolves_known_and_rejects_unknown_tools():

    assert "gitleaks" in available_adapters()

    assert isinstance(get_adapter("gitleaks"), GitleaksAdapter)

    with pytest.raises(PreflightError, match="unsupported tool"):
        get_adapter("nope")
