"""Resolve CLI selection separately from Library-wide dependency coordinates."""

# File: src/lowkey_artifact_builder/cli/context.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path
from typing import Any

import click

from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.config.context import ContextKind, resolve_context
from lowkey_artifact_builder.engine.stage import StageExecutionError, StageInputError

_ROOT_KEY = "artifact.project_root"
_DIRECTORY_KEY = "artifact.invocation_directory"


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


def command_project_root() -> Path:
    """Give command operations the owning Library or standalone coordinates."""
    ctx = click.get_current_context(silent=True)
    root = ctx.meta.get(_ROOT_KEY) if ctx is not None else None
    return root if isinstance(root, Path) else Path.cwd()


def invocation_directory(default: Path) -> Path:
    """Keep presentation relative to the actual invocation directory."""
    ctx = click.get_current_context(silent=True)
    directory = ctx.meta.get(_DIRECTORY_KEY) if ctx is not None else None
    return directory if isinstance(directory, Path) else default


def is_expected_stage_failure(exc: StageExecutionError) -> bool:
    """Identify explicit input failures and model value/configuration rejections.

    The engine preserves the original exception as the cause. Do not
    translate missing products, missing implementations, or unexpected
    programming failures into ordinary operator errors.
    """
    return isinstance(exc, StageInputError) or isinstance(exc.__cause__, ValueError | ConfigError)


class ContextCommand(click.Command):
    """Resolve ownership and narrow focused commands before invoking them."""

    def invoke(self, ctx: click.Context) -> Any:
        try:
            context = resolve_context(Path.cwd())
            if context.kind is ContextKind.UNRECOGNIZED and self._requests_mutation(ctx):
                raise click.ClickException(
                    f"No Artifact Library at {context.directory}. "
                    "Run artifact init to establish a new Library."
                )

            if context.artifact_id is not None:
                self._select_current_artifact(ctx, context.artifact_id)
            elif context.kind is ContextKind.LIBRARY:
                # Preflight explicit selection before a multi-Artifact BUILD
                # can execute the first valid Artifact.
                ids = ctx.params.get("artifact_ids", ())
                if self.name == "colors":
                    selected = ctx.params.get("artifact_id")
                    ids = (selected,) if selected is not None else ()
                for artifact_id in ids:
                    if artifact_id not in context.artifact_ids:
                        raise click.ClickException(f"Artifact {artifact_id!r} is not defined.")

            ctx.meta[_ROOT_KEY] = context.library_root or context.directory
            ctx.meta[_DIRECTORY_KEY] = context.directory
            return super().invoke(ctx)
        except ConfigError as exc:
            raise click.ClickException(str(exc)) from exc

    def _select_current_artifact(self, ctx: click.Context, artifact_id: str) -> None:
        params = ctx.params
        if params.get("build_all") or params.get("rebuild_all"):
            raise click.UsageError("Library-wide BUILD selectors require the Library root.")

        if self.name == "colors":
            selected = params.get("artifact_id")
            if selected is not None and selected != artifact_id:
                raise click.UsageError(f"Focused Artifact is {artifact_id!r}, not {selected!r}.")
            params["artifact_id"] = artifact_id
        else:
            selected = params.get("artifact_ids", ())
            if selected and selected != (artifact_id,):
                raise click.UsageError(
                    f"Focused Artifact is {artifact_id!r}; only that Artifact may be selected."
                )
            params["artifact_ids"] = (artifact_id,)

    def _requests_mutation(self, ctx: click.Context) -> bool:
        # Retain the established diagnostic-only behavior in unrecognized
        # directories; no operation in that context may establish ownership.
        params = ctx.params
        if self.name == "clean":
            return True
        if self.name == "config":
            return bool(
                params.get("create")
                or params.get("annotate")
                or params.get("parameters")
                or params.get("vcard") is not None
            )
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
