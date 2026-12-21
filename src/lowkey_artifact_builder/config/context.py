"""Resolve filesystem ownership without changing configuration or build state."""

# File: src/lowkey_artifact_builder/config/context.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PureWindowsPath

from .config import ConfigError, _validate_artifact_document, _validate_artifact_id

LIBRARY_MARKER = ".artifact-library.toml"
ARTIFACT_MARKER = "artifact.toml"
_LIBRARY_DOCUMENT = {"schema_version": 1}
_LEGACY_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".svg", ".artifact"})


class ContextKind(StrEnum):
    """The recognized ownership of the invocation directory."""

    LIBRARY = "library"
    LIBRARY_ARTIFACT = "library-artifact"
    STANDALONE_ARTIFACT = "standalone-artifact"
    LEGACY_LIBRARY = "legacy-library"
    UNRECOGNIZED = "unrecognized"


@dataclass(frozen=True)
class ArtifactContext:
    """Logical scope and identity, independent of Product path resolution."""

    kind: ContextKind
    directory: Path
    library_root: Path | None = None
    artifact_id: str | None = None
    artifact_ids: tuple[str, ...] = ()


def _present(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def _document(path: Path) -> dict[str, object]:
    if path.is_symlink() or not path.is_file():
        raise ConfigError(f"Context marker must be a regular, non-symlink file: {path}")
    try:
        with path.open("rb") as stream:
            return tomllib.load(stream)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"Invalid context marker {path}: {exc}") from exc


def _validate_library(root: Path) -> None:
    document = _document(root / LIBRARY_MARKER)
    if (
        type(document.get("schema_version")) is not int
        or document != _LIBRARY_DOCUMENT
    ):
        raise ConfigError(f"Unsupported Library marker schema: {root / LIBRARY_MARKER}")


def _validate_flat_artifact(root: Path) -> None:
    _validate_artifact_id(root.name)
    document = _document(root / ARTIFACT_MARKER)
    _validate_artifact_document(document)
    # A source-less or not-yet-built Artifact is valid. Context identity does
    # not depend on a source being present or on Model/Variant resolution.
    if (root / "originals").is_symlink():
        raise ConfigError(f"Artifact originals must not be a symlink: {root / 'originals'}")
    for key in ("source", "original"):
        if key not in document:
            continue
        value = document[key]
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"Artifact {key} must be a non-empty relative path: {root}")
        path = Path(value)
        windows_path = PureWindowsPath(value)
        if (
            path.is_absolute()
            or windows_path.drive
            or windows_path.root
            or ".." in path.parts
            or ".." in windows_path.parts
            or not (root / path).resolve().is_relative_to(root)
        ):
            raise ConfigError(f"Artifact {key} escapes its directory: {root / path}")


def _legacy_layout(root: Path, *, flat: bool = False) -> bool:
    """Recognize prior registrations or an explicitly prepared two-dir layout."""
    originals = root / "originals"
    artifacts = root / "artifacts"
    for path in (originals, artifacts):
        if path.is_symlink():
            raise ConfigError(f"Legacy layout must not traverse a symlink: {path}")
    # A flat Library may contain Artifacts whose opaque IDs happen to be
    # 'originals' or 'artifacts'; their configuration takes precedence here.
    originals_is_legacy = originals.is_dir() and not (flat and _present(originals / ARTIFACT_MARKER))
    artifacts_is_legacy = artifacts.is_dir() and not (flat and _present(artifacts / ARTIFACT_MARKER))

    registered = False
    if originals_is_legacy:
        for entry in originals.iterdir():
            if entry.suffix.lower() not in _LEGACY_SUFFIXES:
                continue
            if entry.is_symlink():
                raise ConfigError(f"Legacy registration must not be a symlink: {entry}")
            if entry.is_file():
                registered = True

    materialized = False
    if artifacts_is_legacy:
        for entry in artifacts.iterdir():
            if entry.is_symlink():
                raise ConfigError(f"Legacy Artifact directory must not be a symlink: {entry}")
            marker = entry / ARTIFACT_MARKER
            if entry.is_dir() and _present(marker):
                if marker.is_symlink():
                    raise ConfigError(f"Legacy Artifact marker must not be a symlink: {marker}")
                # Legacy configuration validity remains the legacy loader's
                # responsibility. Even broken state must not be flattened.
                materialized = True

    return registered or materialized or (originals_is_legacy and artifacts_is_legacy)


def _library_children(root: Path) -> tuple[str, ...]:
    if _legacy_layout(root, flat=True):
        raise ConfigError(f"Conflicting flat and legacy Library layouts: {root}")
    identities: dict[str, str] = {}
    for child in sorted(root.iterdir(), key=lambda path: path.name.casefold()):
        if not child.is_dir():
            continue
        artifact_marker = child / ARTIFACT_MARKER
        library_marker = child / LIBRARY_MARKER
        if _present(library_marker):
            raise ConfigError(f"Nested Library is not supported: {child}")
        if not _present(artifact_marker):
            continue
        if child.is_symlink():
            raise ConfigError(f"Artifact directory must not be a symlink: {child}")
        _validate_flat_artifact(child)
        identity = child.name.casefold()
        if identity in identities:
            raise ConfigError(
                f"Conflicting Artifact IDs {identities[identity]!r} and {child.name!r}."
            )
        identities[identity] = child.name
    return tuple(sorted(identities.values()))


def resolve_context(directory: Path) -> ArtifactContext:
    """Recognize only explicit identity and legacy evidence; never create state."""
    try:
        return _resolve_context(directory)
    except (OSError, RuntimeError) as exc:
        raise ConfigError(f"Unable to inspect context {directory}: {exc}") from exc


def _resolve_context(directory: Path) -> ArtifactContext:
    root = directory.resolve()
    if not root.is_dir():
        raise ConfigError(f"Context directory does not exist: {root}")
    if directory.absolute() != root:
        raise ConfigError(f"Context path must not traverse a symlink or '..': {directory}")

    library = _present(root / LIBRARY_MARKER)
    artifact = _present(root / ARTIFACT_MARKER)
    if library and artifact:
        raise ConfigError(f"Conflicting Library and Artifact markers: {root}")

    parent_library: Path | None = None
    for ancestor in root.parents:
        if _present(ancestor / ARTIFACT_MARKER):
            raise ConfigError(f"Nested context within Artifact {ancestor}; work at its root.")
        if _present(ancestor / LIBRARY_MARKER):
            _validate_library(ancestor)
            if ancestor == root.parent and artifact and not library:
                parent_library = ancestor
                continue
            raise ConfigError(f"Nested context within Library {ancestor}; work at its root.")
        if _legacy_layout(ancestor):
            raise ConfigError(f"Legacy Library context is at {ancestor}; work at its root.")

    if library:
        _validate_library(root)
        return ArtifactContext(
            ContextKind.LIBRARY,
            root,
            library_root=root,
            artifact_ids=_library_children(root),
        )

    if artifact:
        _validate_flat_artifact(root)
        if parent_library is not None:
            ids = _library_children(parent_library)
            return ArtifactContext(
                ContextKind.LIBRARY_ARTIFACT,
                root,
                library_root=parent_library,
                artifact_id=root.name,
                artifact_ids=ids,
            )
        return ArtifactContext(
            ContextKind.STANDALONE_ARTIFACT,
            root,
            artifact_id=root.name,
            artifact_ids=(root.name,),
        )

    if _legacy_layout(root):
        return ArtifactContext(ContextKind.LEGACY_LIBRARY, root, library_root=root)

    return ArtifactContext(ContextKind.UNRECOGNIZED, root)


def git_working_tree(directory: Path) -> Path | None:
    """Recognize Git roots and worktrees without invoking Git."""
    root = directory.resolve()
    return next((path for path in (root, *root.parents) if _present(path / ".git")), None)


def initialize_library(directory: Path, *, allow_git: bool = False) -> ArtifactContext:
    """Exclusively establish a Library identity, without adopting legacy state."""
    context = resolve_context(directory)
    if context.kind is ContextKind.LIBRARY:
        return context
    if context.kind is not ContextKind.UNRECOGNIZED:
        raise ConfigError(f"Cannot initialize a Library in {context.kind.value}: {context.directory}")
    root = context.directory
    if git_working_tree(root) is not None and not allow_git:
        raise ConfigError(f"Git working tree requires explicit acknowledgment: {root}")
    # INIT establishes an empty Library; it is not a migration or adoption tool.
    if _library_children(root):
        raise ConfigError(f"Cannot implicitly adopt existing Artifact directories in {root}.")

    marker = root / LIBRARY_MARKER
    created = False
    try:
        with marker.open("x", encoding="utf-8", newline="\n") as stream:
            created = True
            stream.write("schema_version = 1\n")
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as exc:
        if created:
            marker.unlink(missing_ok=True)
        raise ConfigError(f"Unable to initialize Library {root}: {exc}") from exc

    return ArtifactContext(ContextKind.LIBRARY, root, library_root=root)
