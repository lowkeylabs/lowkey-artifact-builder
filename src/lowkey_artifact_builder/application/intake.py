"""Initialize editable self-contained Artifacts without executing manufacturing."""

# File: src/lowkey_artifact_builder/application/intake.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

import tomlkit

from lowkey_artifact_builder.application.configuration import (
    apply_model_parameter_reference,
    render_model_parameter_reference,
)
from lowkey_artifact_builder.config.config import ConfigError, _validate_artifact_id
from lowkey_artifact_builder.config.context import (
    ARTIFACT_MARKER,
    LIBRARY_MARKER,
    ContextKind,
    resolve_context,
)
from lowkey_artifact_builder.config.paths import owned_path

_SOURCE_SUFFIXES = frozenset({".png", ".svg"})


@dataclass(frozen=True)
class IntakeRequest:
    artifact_id: str
    source: Path | None = None


def _validate_id(artifact_id: str) -> None:
    _validate_artifact_id(artifact_id)
    if not artifact_id.strip() or PureWindowsPath(artifact_id).drive:
        raise ConfigError(f"Invalid Artifact ID {artifact_id!r}.")


def _validate_source(source: Path) -> None:
    if source.suffix.lower() not in _SOURCE_SUFFIXES:
        raise ConfigError("Artifact source must be a PNG or SVG file.")
    if source.is_symlink() or not source.is_file():
        raise ConfigError(f"Artifact source must be a regular, non-symlink file: {source}")


def _preflight(
    root: Path,
    requests: tuple[IntakeRequest, ...],
    *,
    standalone_confirmed: bool,
) -> tuple[tuple[Path, IntakeRequest], ...]:
    context = resolve_context(root)
    standalone = context.kind is ContextKind.UNRECOGNIZED
    if not standalone and context.kind is not ContextKind.LIBRARY:
        raise ConfigError(f"Cannot create an Artifact in {context.kind.value}: {root}")
    if standalone:
        if len(requests) != 1 or requests[0].source is None:
            raise ConfigError(
                "Standalone CREATE requires one explicit source; use artifact init for a Library."
            )
        if not standalone_confirmed:
            raise ConfigError(
                "Standalone CREATE requires confirmation; use artifact init for a Library."
            )
        if requests[0].artifact_id != root.name:
            raise ConfigError("Standalone Artifact ID must match the current directory name.")
        for child in root.iterdir():
            if child.is_dir() and any(
                (child / name).exists() or (child / name).is_symlink()
                for name in (ARTIFACT_MARKER, LIBRARY_MARKER)
            ):
                raise ConfigError(f"Cannot implicitly adopt nested context: {child}")

    occupied = {entry.name.casefold() for entry in root.iterdir()}
    proposed: set[str] = set()
    result: list[tuple[Path, IntakeRequest]] = []
    for request in requests:
        _validate_id(request.artifact_id)
        identity = request.artifact_id.casefold()
        if identity in proposed:
            raise ConfigError(f"Conflicting intake Artifact ID {request.artifact_id!r}.")
        proposed.add(identity)
        if request.source is not None:
            _validate_source(request.source)
        if standalone:
            assert request.source is not None
            reserved = {"originals", ARTIFACT_MARKER, f"artifact{request.source.suffix.lower()}"}
            if reserved & occupied:
                raise ConfigError(f"Standalone Artifact-owned path already exists in {root}.")
            target = root
        else:
            if identity in occupied:
                raise ConfigError(f"Artifact target already exists: {root / request.artifact_id}")
            target = root / request.artifact_id
        if request.source is not None:
            owned_path(target, Path("originals") / request.source.name)
            owned_path(target, f"artifact{request.source.suffix.lower()}")
        result.append((target, request))
    return tuple(result)


def _copy_new(source: Path, destination: Path, created: list[Path]) -> None:
    """Copy without overwriting and track even an incomplete created file."""
    with source.open("rb") as reader, destination.open("xb") as writer:
        created.append(destination)
        shutil.copyfileobj(reader, writer)


def _initialize(
    target: Path,
    request: IntakeRequest,
    *,
    create_directory: bool,
    created: list[Path],
    reference: str | None,
) -> None:
    if create_directory:
        target.mkdir()
        created.append(target)

    document = tomlkit.document()
    if request.source is not None:
        originals = target / "originals"
        originals.mkdir()
        created.append(originals)
        original = originals / request.source.name
        working = target / f"artifact{request.source.suffix.lower()}"
        _copy_new(request.source, original, created)
        _copy_new(original, working, created)
        document["source"] = working.name
        document["original"] = original.relative_to(target).as_posix()

    if reference is not None:
        document = apply_model_parameter_reference(document, reference)

    # Publish complete TOML last, exclusively and atomically. A partially
    # written marker (including empty TOML) must not establish identity.
    marker = target / ARTIFACT_MARKER
    with tempfile.TemporaryDirectory(dir=target, prefix=".intake-") as temporary:
        staged = Path(temporary) / ARTIFACT_MARKER
        with staged.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(tomlkit.dumps(document))
            stream.flush()
            os.fsync(stream.fileno())
        os.link(staged, marker)
        created.append(marker)


def create_artifacts(
    root: Path,
    requests: tuple[IntakeRequest, ...],
    *,
    standalone_confirmed: bool = False,
    annotate: bool = True,
) -> tuple[Path, ...]:
    """Preflight all requests, then establish each Artifact's owned files.

    Literal intake is copied, rather than consumed, in the flat layout.
    The inactive configuration reference is rendered once, before any mutation,
    and applied before publication of each Artifact marker. An error rolls back
    only files/directories created by this operation.
    """
    try:
        targets = _preflight(root, requests, standalone_confirmed=standalone_confirmed)
        reference = render_model_parameter_reference() if annotate and targets else None
    except OSError as exc:
        raise ConfigError(f"Cannot validate Artifact intake: {exc}") from exc
    created: list[Path] = []
    try:
        for target, request in targets:
            _initialize(
                target,
                request,
                create_directory=target != root,
                created=created,
                reference=reference,
            )
    except (OSError, ConfigError) as exc:
        cleanup_errors: list[str] = []
        for path in reversed(created):
            try:
                if path.is_dir():
                    path.rmdir()
                else:
                    path.unlink()
            except OSError as cleanup_error:
                cleanup_errors.append(str(cleanup_error))
        message = f"Cannot initialize Artifact: {exc}"
        if cleanup_errors:
            message += "; cleanup incomplete: " + "; ".join(cleanup_errors)
        raise ConfigError(message) from exc
    return tuple(target for target, _ in targets)
