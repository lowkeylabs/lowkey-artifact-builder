"""Explicit Library initialization."""

# File: src/lowkey_artifact_builder/cli/cmd_init.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import click

from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.config.context import (
    ContextKind,
    git_working_tree,
    initialize_library,
    resolve_context,
)


@click.command("init")
@click.option(
    "--allow-git", is_flag=True, help="Acknowledge initialization inside a Git working tree."
)
def cli(allow_git: bool) -> None:
    """Initialize an empty Artifact Library in the current directory."""
    directory = Path.cwd()
    try:
        context = resolve_context(directory)
        if context.kind is ContextKind.LIBRARY:
            click.echo(f"Artifact Library already initialized: {context.directory}")
            return
        if context.kind is ContextKind.UNRECOGNIZED:
            git_root = git_working_tree(directory)
            if git_root is not None:
                click.echo(f"Warning: {directory} is inside a Git working tree at {git_root}.")
                if not allow_git:
                    click.confirm(
                        "Initialize a private Artifact Library here anyway?",
                        abort=True,
                    )
                    allow_git = True
        context = initialize_library(directory, allow_git=allow_git)
    except ConfigError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"Initialized Artifact Library: {context.directory}")
