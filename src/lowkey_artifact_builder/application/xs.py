"""Resolve selected canonical SVG Products and assemble a native XS project."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from lowkey_artifact_builder.config import (
    discover_artifacts,
    get_realization_names,
    materialize_artifact,
)
from lowkey_artifact_builder.config.context import ContextKind, resolve_context
from lowkey_artifact_builder.engine import (
    EventSink,
    create_artifact_build_plans,
    execute_artifact_build,
)
from lowkey_artifact_builder.formats.xs import XSCanvas, XSError, validate_xs_destination, write_xs
from lowkey_artifact_builder.formats.xs_defaults import DEVICES


@dataclass(frozen=True)
class _Selection:
    artifact: str
    realization: str
    canvas: str


def assemble_xs(
    directory: Path,
    selections: Sequence[str],
    *,
    output: Path,
    device: str,
    event_sink: EventSink | None = None,
) -> Path:
    """Build only explicitly selected SVG dependency closures, then package them."""
    context = resolve_context(directory)
    root = context.library_root or context.directory
    if context.kind is ContextKind.UNRECOGNIZED:
        raise XSError("Run XS in a recognized Library or standalone Artifact.")
    destination = output if output.is_absolute() else context.directory / output
    validate_xs_destination(destination)
    if device not in DEVICES:
        raise XSError(f"Unsupported XS device {device!r}; select m2 or x1.")
    if context.kind is ContextKind.LEGACY_LIBRARY:
        known = {
            state.artifact_id
            for state in discover_artifacts(project_root=root)
            if state.materialized
        }
    else:
        known = set(context.artifact_ids)
    if context.artifact_id is not None:
        known = {context.artifact_id}
    parsed: list[_Selection] = []
    identities: set[tuple[str, str]] = set()
    names: set[str] = set()
    for requested in selections:
        explicit, sep, reference = requested.partition("=")
        if not sep:
            reference = explicit
        parts = reference.split(":")
        if len(parts) == 1 and context.artifact_id is not None:
            artifact, realization = context.artifact_id, parts[0]
        elif len(parts) == 2:
            artifact, realization = parts
        else:
            raise XSError(f"Invalid selection {requested!r}; use [NAME=]ARTIFACT:REALIZATION.")
        if not realization or artifact not in known:
            raise XSError(f"Unknown or out-of-scope Artifact/Realization: {reference!r}.")
        name = explicit if sep else f"{artifact}/{realization}"
        if not name.strip() or any(ord(c) < 32 for c in name):
            raise XSError(f"Invalid canvas name: {name!r}.")
        identity = (artifact, realization)
        if identity in identities or name.casefold() in names:
            raise XSError(f"Duplicate Product selection or canvas name: {requested!r}.")
        if realization not in get_realization_names(artifact, project_root=root):
            raise XSError(f"Unknown Realization {realization!r} for Artifact {artifact!r}.")
        identities.add(identity)
        names.add(name.casefold())
        parsed.append(_Selection(artifact, realization, name))
    if not parsed:
        raise XSError("Select at least one Artifact/Realization.")
    # Resolve every selection against the ordinary non-mutating Product planner
    # before beginning any build. Never scan convenience filenames for inputs.
    canvases: list[XSCanvas] = []
    for selected in parsed:
        plans = create_artifact_build_plans(
            selected.artifact,
            realization=selected.realization,
            product="svg",
            project_root=root,
        )
        if len(plans) != 1:
            raise XSError(f"Selection does not identify one SVG Product: {selected.canvas}")
        plan = plans[0]
        if not plan.targets or len(plan.targets) != 1:
            raise XSError(f"Selection does not identify one SVG Product: {selected.canvas}")
        target = plan.targets[0]
        paths = [
            product.path
            for stage in plan.stages
            if stage.name == target.stage
            for product in stage.products
            if product.name == target.product
        ]
        if len(paths) != 1:
            raise XSError(f"Cannot resolve canonical SVG Product: {selected.canvas}")
        canvases.append(XSCanvas(selected.canvas, paths[0]))
    for selected in parsed:
        materialize_artifact(selected.artifact, project_root=root)
        execute_artifact_build(
            selected.artifact,
            realization=selected.realization,
            product="svg",
            project_root=root,
            event_sink=event_sink,
        )
    write_xs(destination, canvases, device=device)
    return destination
