# End-to-end CLI behaviour with the container runtime replaced by a scripted fake.

from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

from preflight import __version__
from preflight.cli.main import app

runner = CliRunner()


@pytest.fixture
def patched(monkeypatch, make_adapter):

    def _patch(**kwargs):

        adapter, _ = make_adapter(**kwargs)

        monkeypatch.setattr("preflight.core.pipeline.get_adapter", lambda name: adapter)

    return _patch


def _audit(node_project, out, *extra):

    return runner.invoke(app, ["audit", "--target", str(node_project), "--out", str(out), *extra])


def test_version_command():

    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0

    assert __version__ in result.output


def test_audit_generates_report_and_manifest(patched, node_project, tmp_path):

    patched()

    out = tmp_path / "out"

    result = _audit(node_project, out, "--profile", "node")

    assert result.exit_code == 0, result.output

    assert "findings: 3" in result.output

    report = (out / "report.md").read_text(encoding="utf-8")

    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))

    assert "# Informe de auditoría pre-producción" in report

    assert "AKIAIOSFODNN7EXAMPLE" not in report

    assert manifest["findings_count"] == 3

    assert (out / "normalized" / "findings.json").is_file()

    assert (out / "raw" / "gitleaks" / "gitleaks.sarif").is_file()


def test_profile_defaults_to_node(patched, node_project, tmp_path):

    patched()

    assert _audit(node_project, tmp_path / "out").exit_code == 0


def test_tool_failure_returns_exit_code_3(patched, node_project, tmp_path):

    patched(sarif_path=None, detect_returncode=2)

    out = tmp_path / "out"

    result = _audit(node_project, out)

    assert result.exit_code == 3

    assert (out / "report.md").is_file()


def test_unknown_profile_returns_exit_code_1(node_project, tmp_path):

    result = _audit(node_project, tmp_path / "out", "--profile", "cobol")

    assert result.exit_code == 1

    assert "unknown profile" in result.output


def test_non_empty_output_directory_is_refused(patched, node_project, tmp_path):

    patched()

    out = tmp_path / "out"

    out.mkdir()

    (out / "keep.txt").write_text("x", encoding="utf-8")

    result = _audit(node_project, out)

    assert result.exit_code == 1

    assert "immutable" in result.output


def test_missing_target_is_rejected(tmp_path):

    result = runner.invoke(
        app, ["audit", "--target", str(tmp_path / "absent"), "--out", str(tmp_path / "out")]
    )

    assert result.exit_code != 0
