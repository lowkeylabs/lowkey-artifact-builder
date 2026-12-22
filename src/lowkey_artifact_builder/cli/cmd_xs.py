"""Explicit native xTool Studio project assembly."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from pathlib import Path

import click

from lowkey_artifact_builder.application.xs import assemble_xs
from lowkey_artifact_builder.cli.context import is_expected_stage_failure
from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.engine import BuildError, BuildPlanError, DependencyBuildError
from lowkey_artifact_builder.engine.stage import StageExecutionError
from lowkey_artifact_builder.formats.xs import XSError
from lowkey_artifact_builder.formats.xs_svg import XSRepresentationError
from lowkey_artifact_builder.messaging import SemanticMessenger, display_path


@click.command("xs")
@click.pass_context
@click.option("--device", type=click.Choice(["m2", "x1"]), required=True)
@click.option("--output", type=click.Path(path_type=Path, dir_okay=False), required=True)
@click.argument("selections", nargs=-1, required=True, metavar="[NAME=]ARTIFACT:REALIZATION ...")
def cli(ctx: click.Context, device: str, output: Path, selections: tuple[str, ...]) -> None:
    """Assemble explicitly selected canonical SVG Products into named XS canvases."""
    messenger = SemanticMessenger(verbosity=(ctx.obj or {}).get("verbosity", 0), sink=click.echo)
    try:
        path = assemble_xs(
            Path.cwd(),
            selections,
            output=output,
            device=device,
            event_sink=messenger.execution_event,
        )
    except (
        ConfigError,
        BuildPlanError,
        BuildError,
        DependencyBuildError,
        StageExecutionError,
        XSError,
        XSRepresentationError,
        OSError,
    ) as exc:
        if isinstance(exc, StageExecutionError) and not is_expected_stage_failure(exc):
            raise
        raise click.ClickException(str(exc)) from exc
    messenger.message(f"Created XS: {display_path(path, project_root=Path.cwd())}")
