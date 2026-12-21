"""Transitional CLI scope guard while legacy Product paths remain in use."""

# File: src/lowkey_artifact_builder/cli/context.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path
from typing import Any

import click

from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.config.context import ContextKind, resolve_context


def require_legacy_intake(root: Path) -> None:
    """Prevent legacy CREATE from bootstrapping an unrecognized directory."""
    try:
        context = resolve_context(root)
    except ConfigError as exc:
        raise click.ClickException(str(exc)) from exc
    if context.kind is not ContextKind.LEGACY_LIBRARY:
        raise click.ClickException(
            f"No legacy Artifact Library at {root}. "
            "Use artifact init for a new Library, or confirm a standalone CREATE with an explicit source."
        )


class LegacyContextCommand(click.Command):
    """Keep existing commands from applying legacy paths to new contexts."""

    def invoke(self, ctx: click.Context) -> Any:
        try:
            context = resolve_context(Path.cwd())
        except ConfigError as exc:
            raise click.ClickException(str(exc)) from exc

        if context.kind is ContextKind.LEGACY_LIBRARY:
            return super().invoke(ctx)

        if context.kind is not ContextKind.UNRECOGNIZED:
            raise click.ClickException(
                f"Recognized {context.kind.value} at {context.directory}. "
                "This command still requires the legacy Library layout; "
                "context-aware command routing is not implemented yet."
            )

        # CREATE preflights its requested intake before checking ownership:
        # an empty queue and failed source validation do not mutate state.
        if self.name != "create" and self._requests_mutation(ctx):
            raise click.ClickException(
                f"No Artifact Library at {context.directory}. "
                "Run artifact init to establish a new Library."
            )
        # Existing read-only empty-directory queries remain available during
        # transition, but must not silently establish ownership.
        return super().invoke(ctx)

    def _requests_mutation(self, ctx: click.Context) -> bool:
        params = ctx.params
        if self.name == "clean":
            return True
        if self.name == "config":
            return bool(params.get("create") or params.get("annotate") or params.get("parameters"))
        if self.name == "colors":
            return params.get("recolor") is not None
        if self.name == "build":
            return bool(
                not params.get("dry_run")
                and (
                    params.get("artifact_ids")
                    or params.get("realization")
                    or params.get("stage")
                    or params.get("build_all")
                    or params.get("rebuild_all")
                    or params.get("rebuild")
                )
            )
        return False
