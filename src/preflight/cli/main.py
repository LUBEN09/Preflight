# Typer CLI: audit command; exit 3 if any tool failed.

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from preflight import __version__
from preflight.core.errors import PreflightError
from preflight.core.pipeline import run_audit
from preflight.core.profile import load_profile

app = typer.Typer(
    name="preflight",
    help="Pre-production audit orchestrator for apps and websites.",
    no_args_is_help=True,
    add_completion=False,
)


@app.command()
def version() -> None:
    """Print the installed version."""

    typer.echo(f"preflight {__version__}")


@app.command()
def audit(
    target: Annotated[
        Path,
        typer.Option(
            "--target",
            exists=True,
            file_okay=False,
            dir_okay=True,
            resolve_path=True,
            help="Directory to audit (mounted read-only inside the container).",
        ),
    ],
    out: Annotated[
        Path,
        typer.Option(
            "--out", resolve_path=True, help="Empty or new output directory (outside target)."
        ),
    ],
    profile: Annotated[
        str, typer.Option("--profile", help="Built-in profile name or path to a YAML profile.")
    ] = "node",
) -> None:
    """Run an audit: execute tools, normalize findings and render the draft report."""

    try:
        loaded = load_profile(profile)

        outcome = run_audit(target, loaded, out)

    except PreflightError as exc:
        typer.echo(f"error: {exc}", err=True)

        raise typer.Exit(code=1) from exc

    typer.echo(f"run: {outcome.run_id}")

    typer.echo(f"findings: {len(outcome.findings)}")

    typer.echo(f"report: {outcome.report_path}")

    typer.echo(f"manifest: {outcome.manifest_path}")

    for result in outcome.results:
        if result.status != "success":
            typer.echo(f"warning: {result.tool} finished as {result.status}", err=True)

    if outcome.has_failures:
        raise typer.Exit(code=3)


if __name__ == "__main__":
    app()
