"""Copy a recognized legacy Library into a new, verified flat Library."""

# File: src/lowkey_artifact_builder/application/migration.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
from collections.abc import MutableMapping
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any

import tomlkit
from tomlkit.exceptions import ParseError

from lowkey_artifact_builder.config.config import (
    ConfigError,
    _validate_artifact_document,
    _validate_artifact_id,
)
from lowkey_artifact_builder.config.context import (
    ARTIFACT_MARKER,
    LIBRARY_MARKER,
    ContextKind,
    git_working_tree,
    resolve_context,
)
from lowkey_artifact_builder.config.paths import validate_artifact_paths
from lowkey_artifact_builder.engine.completion import completion_path
from lowkey_artifact_builder.model import build_model_registry

_SOURCE_SUFFIXES = frozenset({".png", ".svg", ".jpg", ".jpeg"})
_COMPLETION_RECORD = completion_path(Path(".")).name
_RELATIVE_ROOT = Path(".")


@dataclass(frozen=True)
class CopyFile:
    source: Path
    relative: Path
    digest: str


@dataclass(frozen=True)
class MigratedArtifact:
    artifact_id: str
    configuration: str
    config_source: Path | None
    config_digest: str | None
    files: tuple[CopyFile, ...]
    directories: tuple[Path, ...]
    excluded_completions: int


@dataclass(frozen=True)
class MigrationPlan:
    source: Path
    destination: Path
    artifacts: tuple[MigratedArtifact, ...]
    workspace: CopyFile | None
    allow_git: bool = False


def _present(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _validate_destination(source: Path, destination: Path, allow_git: bool) -> None:
    if destination != destination.resolve():
        raise ConfigError(
            f"Migration destination must not traverse a symlink or '..': {destination}"
        )
    if destination.is_relative_to(source) or source.is_relative_to(destination):
        raise ConfigError("Migration destination must be outside the legacy Library.")
    if not destination.parent.is_dir():
        raise ConfigError(f"Migration destination parent does not exist: {destination.parent}")
    if any(
        path.name.casefold() == destination.name.casefold() for path in destination.parent.iterdir()
    ):
        raise ConfigError(f"Migration destination already exists: {destination}")
    if resolve_context(destination.parent).kind is not ContextKind.UNRECOGNIZED:
        raise ConfigError("Migration destination cannot be nested inside a managed context.")
    if git_working_tree(destination.parent) is not None and not allow_git:
        raise ConfigError(
            "Migration destination is in a Git working tree; use --allow-git to acknowledge."
        )


def _regular_owned(root: Path, path: Path) -> None:
    if not path.is_relative_to(root) or not path.resolve().is_relative_to(root):
        raise ConfigError(f"Migration input escapes legacy Library: {path}")
    current = root
    for part in path.relative_to(root).parts:
        current /= part
        if current.is_symlink():
            raise ConfigError(f"Migration input must not traverse a symlink: {current}")
    if not path.is_file():
        raise ConfigError(f"Migration input is missing or not a regular file: {path}")


@dataclass
class _Inventory:
    """Case-insensitive destination inventory for one Artifact."""

    files: dict[Path, CopyFile] = field(default_factory=dict)
    directories: set[Path] = field(default_factory=set)
    identities: dict[str, Path] = field(default_factory=dict)
    excluded_completions: int = 0

    def _identity(self, path: Path) -> None:
        key = path.as_posix().casefold()
        existing = self.identities.get(key)
        if existing is not None and existing != path:
            raise ConfigError(f"Case-insensitive migration path collision: {existing} and {path}")
        self.identities[key] = path

    def directory(self, path: Path) -> None:
        if path == Path("."):
            return
        self.directory(path.parent)
        self._identity(path)
        if path in self.files:
            raise ConfigError(f"Migration file/directory collision: {path}")
        self.directories.add(path)

    def add(self, source: Path, relative: Path) -> None:
        self.directory(relative.parent)
        self._identity(relative)
        if relative in self.directories:
            raise ConfigError(f"Migration file/directory collision: {relative}")
        digest = _digest(source)
        previous = self.files.get(relative)
        if previous is not None:
            if previous.digest != digest:
                raise ConfigError(
                    f"Conflicting migration files at {relative}: {previous.source} and {source}"
                )
            return
        self.files[relative] = CopyFile(source, relative, digest)


def _scan_artifact(directory: Path, inventory: _Inventory, relative: Path = _RELATIVE_ROOT) -> None:
    for child in sorted(directory.iterdir(), key=lambda path: path.name.casefold()):
        target = relative / child.name
        if child.is_symlink():
            raise ConfigError(f"Migration refuses symlink: {child}")
        if target == Path(ARTIFACT_MARKER):
            # Authored TOML is separately parsed and rewritten.
            continue
        if child.name in {LIBRARY_MARKER, ARTIFACT_MARKER}:
            raise ConfigError(f"Nested context marker in legacy Artifact: {child}")
        if child.is_dir():
            if child.name.casefold() == _COMPLETION_RECORD.casefold():
                raise ConfigError(f"Invalid completion record directory: {child}")
            inventory.directory(target)
            _scan_artifact(child, inventory, target)
        elif child.is_file():
            if child.name.casefold() == _COMPLETION_RECORD.casefold():
                inventory.excluded_completions += 1
            else:
                inventory.add(child, target)
        else:
            raise ConfigError(f"Unsupported filesystem entry in legacy Artifact: {child}")


def _legacy_input(root: Path, artifact_dir: Path, value: object, registration: Path | None) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"Expected a legacy input path, found {value!r}")
    raw = Path(value)
    windows = PureWindowsPath(value)
    if ".." in raw.parts or ".." in windows.parts or (windows.drive and not raw.is_absolute()):
        raise ConfigError(f"Unsafe legacy input path: {value!r}")
    path = raw if raw.is_absolute() else root / raw
    _regular_owned(root, path)
    if path.is_relative_to(root / "artifacts") and not path.is_relative_to(artifact_dir):
        raise ConfigError(f"Legacy input belongs to another Artifact: {path}")
    if path.is_relative_to(root / "originals") and path != registration:
        raise ConfigError(f"Legacy input belongs to another original registration: {path}")
    if path.suffix.lower() not in _SOURCE_SUFFIXES:
        raise ConfigError(f"Unsupported legacy Artwork input format: {path}")
    return path


def _rewrite_values(
    table: MutableMapping[str, Any],
    *,
    root: Path,
    artifact_dir: Path,
    registration: Path | None,
    inventory: _Inventory,
    top_level: bool = False,
) -> None:
    for key in ("source", "original"):
        if key not in table:
            continue
        source = _legacy_input(root, artifact_dir, table[key], registration)
        if key == "original":
            if registration is not None and source != registration:
                raise ConfigError(
                    f"Configured original conflicts with registered original: {source}"
                )
            relative = Path("originals") / source.name
        elif source.is_relative_to(artifact_dir) and not source.is_relative_to(
            artifact_dir / "originals"
        ):
            relative = source.relative_to(artifact_dir)
        elif top_level:
            relative = Path(f"artifact{source.suffix.lower()}")
        else:
            relative = Path("inputs") / source.name
        inventory.add(source, relative)
        table[key] = relative.as_posix()


def _rewrite_paths(
    table: MutableMapping[str, Any],
    *,
    root: Path,
    artifact_dir: Path,
    registration: Path | None,
    inventory: _Inventory,
) -> None:
    """Rewrite path parameters only in scopes understood by configuration.

    Logical dependency bindings and arbitrary table/Realization identities
    (including a Realization named 'source') remain unchanged.
    """

    def rewrite(scope: MutableMapping[str, Any], *, top_level: bool = False) -> None:
        _rewrite_values(
            scope,
            root=root,
            artifact_dir=artifact_dir,
            registration=registration,
            inventory=inventory,
            top_level=top_level,
        )
        parameters = scope.get("parameters", {})
        if not isinstance(parameters, MutableMapping):
            raise ConfigError("Artifact parameters must be a TOML table.")
        _rewrite_values(
            parameters,
            root=root,
            artifact_dir=artifact_dir,
            registration=registration,
            inventory=inventory,
        )

    rewrite(table, top_level=True)
    realizations = table.get("realizations", {})
    if not isinstance(realizations, MutableMapping):
        raise ConfigError("Artifact realizations must be a TOML table.")
    for realization in realizations.values():
        if not isinstance(realization, MutableMapping):
            raise ConfigError("Realization configuration must be a TOML table.")
        rewrite(realization)
    for model in build_model_registry().all_models():
        if model.name not in table:
            continue
        variants = table[model.name]
        if not isinstance(variants, MutableMapping):
            raise ConfigError(f"Artifact Model {model.name!r} must be a TOML table.")
        for variant in variants.values():
            if not isinstance(variant, MutableMapping):
                raise ConfigError("Artifact-local Variant configuration must be a TOML table.")
            rewrite(variant)


def _prepare_artifact(root: Path, artifact_id: str, registration: Path | None) -> MigratedArtifact:
    directory = root / "artifacts" / artifact_id
    marker = directory / ARTIFACT_MARKER
    inventory = _Inventory()
    config_source = None
    config_digest = None
    if _present(directory):
        if (
            not directory.is_dir()
            or directory.is_symlink()
            or not marker.is_file()
            or marker.is_symlink()
        ):
            raise ConfigError(f"Legacy Artifact workspace is incomplete or unsafe: {directory}")
        data = marker.read_bytes()
        config_source = marker
        config_digest = hashlib.sha256(data).hexdigest()
        document = tomlkit.parse(data.decode("utf-8"))
        _validate_artifact_document(document.unwrap())
        _scan_artifact(directory, inventory)
    else:
        document = tomlkit.document()

    # Reserve the generated configuration name even on case-sensitive hosts.
    inventory._identity(Path(ARTIFACT_MARKER))
    original = (
        registration
        if registration is not None and registration.suffix.lower() in _SOURCE_SUFFIXES
        else None
    )
    _rewrite_paths(
        document,
        root=root,
        artifact_dir=directory,
        registration=original,
        inventory=inventory,
    )
    if original is not None:
        relative = Path("originals") / original.name
        inventory.add(original, relative)
        if "original" not in document:
            document["original"] = relative.as_posix()
    if "source" not in document and "original" in document:
        # An original with no working-source assignment acquires an independent
        # working copy. Do not replace an already-present canonical working file.
        original_value = document["original"]
        if not isinstance(original_value, str):
            raise ConfigError(f"Invalid original path in Artifact {artifact_id!r}.")
        original_copy = inventory.files[Path(original_value)]
        working = Path(f"artifact{original_copy.source.suffix.lower()}")
        if working not in inventory.files:
            inventory.add(original_copy.source, working)
        document["source"] = working.as_posix()
    _validate_artifact_document(document.unwrap())
    return MigratedArtifact(
        artifact_id,
        tomlkit.dumps(document),
        config_source,
        config_digest,
        tuple(sorted(inventory.files.values(), key=lambda item: item.relative.as_posix())),
        tuple(sorted(inventory.directories)),
        inventory.excluded_completions,
    )


def _registrations(root: Path) -> dict[str, tuple[str, Path | None]]:
    identities: dict[str, tuple[str, Path | None]] = {}
    originals = root / "originals"
    if originals.is_dir():
        for path in sorted(originals.iterdir()):
            if path.suffix.lower() not in _SOURCE_SUFFIXES | {".artifact"}:
                continue
            _regular_owned(root, path)
            artifact_id = path.stem
            _validate_artifact_id(artifact_id)
            key = artifact_id.casefold()
            if key in identities:
                raise ConfigError(
                    f"Conflicting legacy registrations: {identities[key][1]} and {path}"
                )
            if path.suffix.lower() == ".artifact" and path.stat().st_size:
                raise ConfigError(f"Source-less registration must be empty: {path}")
            identities[key] = artifact_id, path
    artifacts = root / "artifacts"
    if artifacts.is_dir():
        for directory in sorted(artifacts.iterdir()):
            if not directory.is_dir():
                continue
            key = directory.name.casefold()
            if not _present(directory / ARTIFACT_MARKER):
                if key in identities:
                    raise ConfigError(f"Legacy Artifact workspace is incomplete: {directory}")
                continue  # unrelated directory, retained in legacy Library
            _validate_artifact_id(directory.name)
            previous = identities.get(key)
            if previous is not None and previous[0] != directory.name:
                raise ConfigError(
                    f"Conflicting Artifact IDs {previous[0]!r} and {directory.name!r}"
                )
            if previous is None:
                identities[key] = directory.name, None
    return identities


def preview_migration(source: Path, destination: Path, *, allow_git: bool = False) -> MigrationPlan:
    """Validate all identities, authored paths, collisions and source bytes without writing."""
    try:
        source = source.absolute()
        supplied_destination = destination.absolute()
        destination = Path(os.path.abspath(supplied_destination))
        if supplied_destination.resolve() != destination:
            raise ConfigError(
                f"Migration destination must not traverse a symlink: {supplied_destination}"
            )
        if resolve_context(source).kind is not ContextKind.LEGACY_LIBRARY:
            raise ConfigError(f"Migration requires a recognized legacy Library: {source}")
        _validate_destination(source, destination, allow_git)
        registrations = _registrations(source)
        reserved = {LIBRARY_MARKER.casefold(), ARTIFACT_MARKER.casefold(), "workspace.toml"}
        artifacts: list[MigratedArtifact] = []
        for artifact_id, registration in sorted(registrations.values()):
            if (
                not artifact_id.strip()
                or artifact_id.casefold() in reserved
                or PureWindowsPath(artifact_id).drive
            ):
                raise ConfigError(f"Artifact ID collides with flat Library metadata: {artifact_id}")
            artifact = _prepare_artifact(source, artifact_id, registration)
            validate_artifact_paths(
                destination / artifact_id, tomlkit.parse(artifact.configuration).unwrap()
            )
            artifacts.append(artifact)

        workspace = None
        workspace_path = source / "workspace.toml"
        if _present(workspace_path):
            _regular_owned(source, workspace_path)
            document = tomlkit.parse(workspace_path.read_text(encoding="utf-8"))
            parameters = document.get("parameters", {})
            if not isinstance(parameters, MutableMapping):
                raise ConfigError("Legacy workspace parameters must be a table.")
            if "source" in parameters or "original" in parameters:
                raise ConfigError(
                    "Shared workspace input paths require explicit Artifact-local configuration before migration."
                )
            workspace = CopyFile(workspace_path, Path("workspace.toml"), _digest(workspace_path))

        return MigrationPlan(source, destination, tuple(artifacts), workspace, allow_git)
    except (OSError, UnicodeError, ParseError) as exc:
        raise ConfigError(f"Cannot preview legacy Library migration: {exc}") from exc


def _copy_verified(item: CopyFile, directory: Path) -> None:
    destination = directory / item.relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(item.source, destination)
    if _digest(destination) != item.digest:
        raise ConfigError(f"Source changed or copy verification failed: {item.source}")


def apply_migration(plan: MigrationPlan) -> Path:
    """Build and verify a new Library; never mutate the original Library.

    The caller must keep the legacy Library quiescent while migration runs.
    A private staging directory is validated before the destination is created.
    The destination is reserved exclusively and the Library marker moved last.
    """
    destination = plan.destination
    created = False
    try:
        _validate_destination(plan.source, destination, plan.allow_git)
        # Recheck plan before a write, including changes to registrations,
        # authored TOML, source bytes, and the workspace configuration.
        if preview_migration(plan.source, destination, allow_git=plan.allow_git) != plan:
            raise ConfigError(
                "Legacy Library changed since migration preview; regenerate the plan."
            )
        with tempfile.TemporaryDirectory(
            dir=destination.parent, prefix=".artifact-migration-"
        ) as temporary:
            staged = Path(temporary)
            if plan.workspace is not None:
                _copy_verified(plan.workspace, staged)
            for artifact in plan.artifacts:
                target = staged / artifact.artifact_id
                target.mkdir()
                for relative in artifact.directories:
                    (target / relative).mkdir(parents=True, exist_ok=True)
                for item in artifact.files:
                    _copy_verified(item, target)
                if artifact.config_source is not None:
                    if _digest(artifact.config_source) != artifact.config_digest:
                        raise ConfigError(
                            f"Authored configuration changed: {artifact.config_source}"
                        )
                document = tomlkit.parse(artifact.configuration)
                validate_artifact_paths(target, document.unwrap())
                (target / ARTIFACT_MARKER).write_text(artifact.configuration, encoding="utf-8")
            (staged / LIBRARY_MARKER).write_text("schema_version = 1\n", encoding="utf-8")
            context = resolve_context(staged)
            if context.kind is not ContextKind.LIBRARY or context.artifact_ids != tuple(
                sorted(item.artifact_id for item in plan.artifacts)
            ):
                raise ConfigError("Migration staging Library failed ownership verification.")
            _validate_destination(plan.source, destination, plan.allow_git)
            destination.mkdir()
            created = True
            for child in sorted(staged.iterdir()):
                if child.name != LIBRARY_MARKER:
                    child.rename(destination / child.name)
            (staged / LIBRARY_MARKER).rename(destination / LIBRARY_MARKER)
            resolved = resolve_context(destination)
            if (
                resolved.kind is not ContextKind.LIBRARY
                or resolved.artifact_ids != context.artifact_ids
            ):
                raise ConfigError("Migrated Library failed destination ownership verification.")
    except (OSError, ConfigError, ParseError, KeyboardInterrupt) as exc:
        if created:
            try:
                shutil.rmtree(destination)
            except OSError as cleanup_error:
                raise ConfigError(
                    f"Migration failed: {exc}; destination cleanup incomplete: {cleanup_error}. "
                    "The legacy Library was not modified."
                ) from exc
        raise ConfigError(f"Migration failed: {exc}. The legacy Library was not modified.") from exc
    return destination
