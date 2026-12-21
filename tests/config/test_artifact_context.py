"""Filesystem ownership and context identity are independent of builds."""

# File: tests/config/test_context.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest

from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.config.context import (
    ContextKind,
    initialize_library,
    resolve_context,
)


def _artifact(path: Path, document: str = "") -> Path:
    path.mkdir()
    (path / "artifact.toml").write_text(document, encoding="utf-8")
    return path


def test_unknown_directory_does_not_acquire_identity(tmp_path: Path) -> None:
    (tmp_path / "originals").mkdir()
    (tmp_path / "artwork.png").touch()
    context = resolve_context(tmp_path)
    assert context.kind is ContextKind.UNRECOGNIZED
    assert not (tmp_path / ".artifact-library.toml").exists()
    assert not (tmp_path / "artifacts").exists()


def test_empty_initialized_library_has_no_artifacts(tmp_path: Path) -> None:
    initialized = initialize_library(tmp_path)
    assert initialized.kind is ContextKind.LIBRARY
    assert initialized == resolve_context(tmp_path)
    assert initialized.artifact_ids == ()
    assert initialized.library_root == tmp_path
    assert {p.name for p in tmp_path.iterdir()} == {".artifact-library.toml"}


def test_library_and_child_resolve_same_scope(tmp_path: Path) -> None:
    initialize_library(tmp_path)
    child = _artifact(tmp_path / "leonard-surfer", 'source = "artifact.svg"\n')
    _artifact(tmp_path / "blank")
    unrelated = tmp_path / "unrelated"
    unrelated.mkdir()
    _artifact(unrelated / "nested")
    inventory = resolve_context(tmp_path)
    focused = resolve_context(child)
    assert inventory.artifact_ids == ("blank", "leonard-surfer")
    assert focused.kind is ContextKind.LIBRARY_ARTIFACT
    assert focused.library_root == inventory.library_root == tmp_path
    assert focused.artifact_id == "leonard-surfer"
    assert focused.artifact_ids == inventory.artifact_ids


def test_standalone_source_less_artifact_has_no_library(tmp_path: Path) -> None:
    child = _artifact(tmp_path / "leonard-surfer")
    context = resolve_context(child)
    assert context.kind is ContextKind.STANDALONE_ARTIFACT
    assert context.library_root is None
    assert context.artifact_id == "leonard-surfer"
    assert context.artifact_ids == ("leonard-surfer",)


@pytest.mark.parametrize("suffix", [".png", ".svg", ".jpeg", ".artifact"])
def test_legacy_preserved_registration_establishes_context(tmp_path: Path, suffix: str) -> None:
    originals = tmp_path / "originals"
    originals.mkdir()
    (originals / f"legacy{suffix}").touch()
    assert resolve_context(tmp_path).kind is ContextKind.LEGACY_LIBRARY
    assert not (tmp_path / ".artifact-library.toml").exists()


def test_legacy_materialized_artifact_establishes_context(tmp_path: Path) -> None:
    (tmp_path / "artifacts").mkdir()
    child = _artifact(tmp_path / "artifacts" / "old", 'source = "artifacts/old/artifact.svg"\n')
    assert resolve_context(tmp_path).kind is ContextKind.LEGACY_LIBRARY
    with pytest.raises(ConfigError, match="Legacy Library"):
        resolve_context(child)


def test_explicitly_prepared_empty_legacy_layout_is_recognized(tmp_path: Path) -> None:
    (tmp_path / "artifacts").mkdir()
    (tmp_path / "originals").mkdir()
    assert resolve_context(tmp_path).kind is ContextKind.LEGACY_LIBRARY


@pytest.mark.parametrize("value", ["", "schema_version = true", "schema_version = 2", "[broken"])
def test_invalid_library_marker_does_not_fall_back(tmp_path: Path, value: str) -> None:
    marker = tmp_path / ".artifact-library.toml"
    marker.write_text(value, encoding="utf-8")
    with pytest.raises(ConfigError, match="marker"):
        resolve_context(tmp_path)
    assert marker.read_text(encoding="utf-8") == value


@pytest.mark.parametrize(
    "document",
    ["[broken", "model = 42", "source = 42", 'source = "../outside.png"', 'original = "/tmp/x"'],
)
def test_malformed_artifact_marker_is_not_standalone(tmp_path: Path, document: str) -> None:
    child = _artifact(tmp_path / "invalid", document)
    with pytest.raises(ConfigError):
        resolve_context(child)


def test_conflicting_identity_markers_rejected(tmp_path: Path) -> None:
    initialize_library(tmp_path)
    (tmp_path / "artifact.toml").touch()
    with pytest.raises(ConfigError, match="Conflicting"):
        resolve_context(tmp_path)


def test_malformed_library_child_not_silently_ignored(tmp_path: Path) -> None:
    initialize_library(tmp_path)
    _artifact(tmp_path / "bad", "[broken")
    with pytest.raises(ConfigError, match="bad"):
        resolve_context(tmp_path)


def test_nested_context_is_not_independent(tmp_path: Path) -> None:
    initialize_library(tmp_path)
    parent = _artifact(tmp_path / "parent")
    nested = _artifact(parent / "nested")
    with pytest.raises(ConfigError, match="Nested"):
        resolve_context(nested)


def test_case_insensitive_ids_are_unambiguous(tmp_path: Path) -> None:
    initialize_library(tmp_path)
    _artifact(tmp_path / "Example")
    if (tmp_path / "example").exists():
        pytest.skip("Filesystem already enforces case-insensitive identity")
    _artifact(tmp_path / "example")
    with pytest.raises(ConfigError, match="Conflicting Artifact IDs"):
        resolve_context(tmp_path)


def test_symlinked_artifact_cannot_escape_library(tmp_path: Path) -> None:
    outside = _artifact(tmp_path / "outside")
    library = tmp_path / "library"
    library.mkdir()
    initialize_library(library)
    (library / "alias").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ConfigError, match="symlink"):
        resolve_context(library)


def test_symlinked_source_cannot_escape_artifact(tmp_path: Path) -> None:
    outside = tmp_path / "outside.png"
    outside.touch()
    artifact = _artifact(tmp_path / "standalone", 'source = "artifact.png"\n')
    (artifact / "artifact.png").symlink_to(outside)
    with pytest.raises(ConfigError, match="escapes"):
        resolve_context(artifact)
