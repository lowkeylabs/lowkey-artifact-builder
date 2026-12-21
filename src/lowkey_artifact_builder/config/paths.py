"""Shared filesystem coordinates for legacy and self-contained Artifacts."""

# File: src/lowkey_artifact_builder/config/paths.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path, PureWindowsPath

from .config import ConfigError, _validate_artifact_id
from .context import ARTIFACT_MARKER, LIBRARY_MARKER, ArtifactContext, ContextKind, resolve_context


def flat_context(root: Path) -> ArtifactContext | None:
    """Resolve explicitly marked scope; retain unmarked legacy API coordinates.

    Low-level legacy configuration APIs historically accept empty workspace
    directories. CLI ownership checks, not path construction, restrict those
    operations during migration.
    """
    for directory in (root, *root.parents):
        for marker in (ARTIFACT_MARKER, LIBRARY_MARKER):
            path = directory / marker
            if path.exists() or path.is_symlink():
                return resolve_context(root)
    return None


def artifact_directory(root: Path, artifact_id: str) -> Path:
    """Resolve an existing flat Artifact or a legacy workspace coordinate."""
    _validate_artifact_id(artifact_id)
    context = flat_context(root)
    if context is None:
        return root / "artifacts" / artifact_id
    if artifact_id not in context.artifact_ids:
        raise ConfigError(f"Artifact {artifact_id!r} is not in the context at {root}.")
    if context.kind is ContextKind.STANDALONE_ARTIFACT:
        return context.directory
    assert context.library_root is not None
    return context.library_root / artifact_id


def owned_path(directory: Path, relative: str | Path) -> Path:
    """Resolve an Artifact-owned path without allowing external traversal."""
    value = str(relative)
    path = Path(value)
    windows_path = PureWindowsPath(value)
    if (
        not value.strip()
        or not path.parts
        or path.is_absolute()
        or windows_path.drive
        or windows_path.root
        or ".." in path.parts
        or ".." in windows_path.parts
    ):
        raise ConfigError(f"Artifact path escapes its directory: {directory / path}")
    destination = directory / path
    try:
        contained = destination.resolve().is_relative_to(directory.resolve())
    except (OSError, RuntimeError) as exc:
        raise ConfigError(f"Cannot resolve Artifact-owned path {destination}: {exc}") from exc
    if not contained:
        raise ConfigError(f"Artifact path escapes its directory: {destination}")
    current = directory
    for part in path.parts:
        current /= part
        if current.is_symlink():
            raise ConfigError(f"Artifact-owned path must not traverse a symlink: {current}")
    return destination


def validate_artifact_paths(directory: Path, document: Mapping[str, object]) -> None:
    """Apply one relative-path contract to flat configuration reads and writes."""
    for key in ("source", "original"):
        if key not in document:
            continue
        value = document[key]
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"Artifact {key} must be a non-empty relative path: {directory}")
        owned_path(directory, value)


def artifact_source_path(root: Path, directory: Path, value: str) -> Path:
    """Resolve configured input values using the owning layout."""
    if flat_context(root) is not None:
        return owned_path(directory, value)
    source = Path(value)
    return source if source.is_absolute() else root / source


def artifact_relative_value(root: Path, directory: Path, path: Path) -> str:
    """Serialize an input path relative to its owning layout."""
    if flat_context(root) is not None:
        relative = path.relative_to(directory)
        owned_path(directory, relative)
        return relative.as_posix()
    return str(path.relative_to(root))


def artifact_product_path(root: Path, directory: Path, relative: Path) -> Path:
    """Resolve a generated coordinate beneath an Artifact in the flat layout."""
    if flat_context(root) is not None:
        return owned_path(directory, relative)
    return directory / relative
