"""Explicit preview and copy-first migration of a legacy Library."""

# File: src/lowkey_artifact_builder/cli/cmd_migrate.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import click

from lowkey_artifact_builder.application.migration import apply_migration, preview_migration
from lowkey_artifact_builder.config import ConfigError


@click.command("migrate")
@click.option(
    "--destination",
    type=click.Path(path_type=Path),
    required=True,
    help="New Library directory outside the current legacy Library.",
)
@click.option("--apply", is_flag=True, help="Copy the verified migration into the destination.")
@click.option(
    "--allow-git", is_flag=True, help="Acknowledge a destination inside a Git working tree."
)
def cli(destination: Path, apply: bool, allow_git: bool) -> None:
    """Preview (default) or explicitly copy a legacy Library into a flat Library."""
    try:
        plan = preview_migration(Path.cwd(), destination, allow_git=allow_git)
        click.echo(f"Legacy Library: {plan.source}")
        click.echo(f"New Library: {plan.destination}")
        if allow_git:
            click.echo("Git working tree destination explicitly acknowledged.")
        for artifact in plan.artifacts:
            click.echo(
                f"  {artifact.artifact_id}: {len(artifact.files)} file(s), "
                f"{artifact.excluded_completions} completion record(s) invalidated"
            )
        click.echo(f"{len(plan.artifacts)} Artifact(s); legacy Library retained unchanged.")
        if not apply:
            click.echo("Preview only. Repeat with --apply to create the new Library.")
            return
        path = apply_migration(plan)
    except ConfigError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"Migrated Library: {path}")
    click.echo("Existing Products are unverified; rebuild before manufacturing.")
