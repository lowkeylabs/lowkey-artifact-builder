"""Legacy Library migration preserves owned data and invalidates provenance."""

# File: tests/application/test_library_migration.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import shutil
import tomllib
from pathlib import Path

import pytest

from lowkey_artifact_builder.application.migration import apply_migration, preview_migration
from lowkey_artifact_builder.config import ConfigError, discover_artifacts, load_artifact_config
from lowkey_artifact_builder.config.context import ContextKind, resolve_context
from lowkey_artifact_builder.engine.completion import StageCompletion, write_stage_completion
from lowkey_artifact_builder.engine.evidence import create_product_state_resolver
from lowkey_artifact_builder.engine.freshness import ProductFingerprint
from lowkey_artifact_builder.engine.plan import create_build_plan
from lowkey_artifact_builder.engine.state import ProductState

_SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="8" height="8"/></svg>'


def _legacy(tmp_path: Path) -> Path:
    source = tmp_path / "legacy"
    source.mkdir()
    (source / "originals").mkdir()
    (source / "artifacts").mkdir()
    return source


def _write(root: Path, relative: str, data: bytes) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _snapshot(root: Path) -> dict[str, bytes | None]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes() if path.is_file() else None
        for path in root.rglob("*")
    }


def test_copy_migration_preserves_originals_working_files_products_and_authored_config(
    tmp_path: Path,
) -> None:
    source = _legacy(tmp_path)
    _write(source, "originals/design.svg", _SVG)
    _write(source, "originals/producer.svg", _SVG)
    _write(source, "originals/blank.artifact", b"")
    _write(source, "artifacts/design/artifact.svg", b"edited SVG")
    _write(
        source,
        "artifacts/design/artifact.toml",
        b'# authored header\nsource = "artifacts/design/artifact.svg" # working copy\n'
        b'original = "originals/design.svg"\n'
        b'[realizations.coaster]\nvariant = "shape.coaster"\nshape_size = 89.0 # keep this\n'
        b'[realizations.coaster.product_dependencies.vector_svg]\nartifact = "producer"\n'
        b'realization = "artwork_default"\n',
    )
    stage = "artifacts/design/shape/coaster/20-compose"
    _write(source, f"{stage}/artifact.svg", b"canonical shape")
    _write(source, f"{stage}/.completion.json", b'{"old": true}')
    _write(source, "artifacts/design/coaster.svg", b"published shape")
    _write(source, "artifacts/design/coaster.3mf", b"published 3mf")
    _write(source, "artifacts/design/notes.txt", b"artifact notes")
    _write(source, "artifacts/configured/artifact.toml", b'model = "shape"\n')
    _write(source, "workspace.toml", b"# shared defaults\n[parameters]\nshape_size = 95.0\n")
    _write(source, "unrelated.txt", b"private library note")
    _write(source, "originals/unrelated.txt", b"unrelated")
    _write(source, "artifacts/unrelated/keep.txt", b"unrelated directory")
    before = _snapshot(source)
    destination = tmp_path / "flat"

    plan = preview_migration(source, destination)
    assert tuple(item.artifact_id for item in plan.artifacts) == (
        "blank",
        "configured",
        "design",
        "producer",
    )
    assert _snapshot(source) == before
    assert not destination.exists()
    assert apply_migration(plan) == destination
    assert _snapshot(source) == before
    assert resolve_context(source).kind is ContextKind.LEGACY_LIBRARY
    assert resolve_context(destination).artifact_ids == (
        "blank",
        "configured",
        "design",
        "producer",
    )

    design = destination / "design"
    assert (design / "originals" / "design.svg").read_bytes() == _SVG
    assert (design / "artifact.svg").read_bytes() == b"edited SVG"
    assert (design / "coaster.svg").read_bytes() == b"published shape"
    assert (design / "coaster.3mf").read_bytes() == b"published 3mf"
    assert (design / "notes.txt").read_bytes() == b"artifact notes"
    assert (
        design / "shape" / "coaster" / "20-compose" / "artifact.svg"
    ).read_bytes() == b"canonical shape"
    assert not (design / "shape" / "coaster" / "20-compose" / ".completion.json").exists()

    authored = (design / "artifact.toml").read_text(encoding="utf-8")
    assert "# authored header" in authored
    assert "# working copy" in authored
    assert "# keep this" in authored
    assert tomllib.loads(authored) == {
        "source": "artifact.svg",
        "original": "originals/design.svg",
        "realizations": {
            "coaster": {
                "variant": "shape.coaster",
                "shape_size": 89.0,
                "product_dependencies": {
                    "vector_svg": {"artifact": "producer", "realization": "artwork_default"}
                },
            }
        },
    }
    assert load_artifact_config("blank", project_root=destination) == {}
    assert load_artifact_config("configured", project_root=destination) == {"model": "shape"}
    assert (destination / "producer" / "artifact.svg").read_bytes() == _SVG
    assert (destination / "producer" / "originals" / "producer.svg").read_bytes() == _SVG
    assert (destination / "workspace.toml").read_bytes() == (source / "workspace.toml").read_bytes()
    assert not (destination / "unrelated.txt").exists()
    assert not (destination / "artifacts").exists()
    assert not (destination / "originals").exists()
    assert all(state.materialized for state in discover_artifacts(project_root=destination))

    build = create_build_plan("design", realization="coaster", project_root=destination)
    dependency = next(
        item
        for item in build.planned_product_dependencies
        if item.binding.dependency.product == "manifest"
    )
    assert dependency.binding.artifact == "producer"
    assert dependency.binding.realization == "artwork_default"
    assert (
        dependency.path
        == destination / "producer" / "artwork" / "artwork_default" / "30-vector" / "products.json"
    )


def test_migrated_product_is_not_current_without_completion_evidence(tmp_path: Path) -> None:
    source = _legacy(tmp_path)
    _write(source, "artifacts/design/artifact.toml", b'model = "shape"\n')
    stage = "artifacts/design/shape/shape_default/20-compose"
    _write(source, f"{stage}/artifact.svg", _SVG)
    fingerprint = ProductFingerprint("sha256", "a" * 64)
    write_stage_completion(
        source / stage,
        StageCompletion(
            artifact_id="design",
            model_name="shape",
            realization="shape_default",
            stage_name="compose",
            products=("artifact",),
            fingerprint=fingerprint,
        ),
    )
    legacy_resolver = create_product_state_resolver(
        working_dir=source / stage, required_fingerprints={"artifact": fingerprint}
    )
    assert legacy_resolver("artifact", Path("artifact.svg")) is ProductState.CURRENT
    destination = tmp_path / "flat"
    apply_migration(preview_migration(source, destination))

    migrated_stage = destination / "design" / "shape" / "shape_default" / "20-compose"
    assert (migrated_stage / "artifact.svg").read_bytes() == _SVG
    resolver = create_product_state_resolver(
        working_dir=migrated_stage, required_fingerprints={"artifact": fingerprint}
    )
    assert resolver("artifact", Path("artifact.svg")) is ProductState.INCOMPLETE
    assert (source / stage / ".completion.json").is_file()


def test_migration_rewrites_explicit_local_source_at_realization_scope(tmp_path: Path) -> None:
    source = _legacy(tmp_path)
    _write(source, "input.svg", _SVG)
    _write(source, "alternate.svg", b"<svg/>")
    _write(
        source,
        "artifacts/design/artifact.toml",
        b'source = "input.svg"\n[realizations.source]\nvariant = "artwork.vector"\n'
        b'[realizations.source.parameters]\nsource = "alternate.svg" # alternative\n',
    )
    destination = tmp_path / "flat"
    apply_migration(preview_migration(source, destination))
    target = destination / "design"
    document = load_artifact_config("design", project_root=destination)
    assert document["source"] == "artifact.svg"
    assert document["realizations"]["source"]["parameters"]["source"] == "inputs/alternate.svg"
    assert (target / "artifact.svg").read_bytes() == _SVG
    assert (target / "inputs" / "alternate.svg").read_bytes() == b"<svg/>"
    assert "# alternative" in (target / "artifact.toml").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "conflict", ["case", "malformed", "partial", "external", "workspace", "missing"]
)
def test_migration_preflight_rejects_conflicts_without_writes(
    tmp_path: Path, conflict: str
) -> None:
    source = _legacy(tmp_path)
    _write(source, "originals/design.svg", _SVG)
    if conflict == "case":
        _write(source, "originals/DESIGN.png", b"png")
    elif conflict == "malformed":
        _write(source, "artifacts/design/artifact.toml", b"[bad")
    elif conflict == "partial":
        _write(source, "artifacts/design/artifact.svg", _SVG)
    elif conflict == "external":
        _write(tmp_path, "external.svg", _SVG)
        _write(source, "artifacts/design/artifact.toml", b'source = "../external.svg"\n')
    elif conflict == "workspace":
        _write(source, "workspace.toml", b'[parameters]\nsource = "shared.svg"\n')
    else:
        _write(source, "artifacts/design/artifact.toml", b'source = "missing.svg"\n')
    before = _snapshot(source)
    destination = tmp_path / "flat"
    with pytest.raises(ConfigError):
        preview_migration(source, destination)
    assert not destination.exists()
    assert _snapshot(source) == before
    assert not list(tmp_path.glob(".artifact-migration-*"))


def test_migration_refuses_symlinked_artifact_file(tmp_path: Path) -> None:
    source = _legacy(tmp_path)
    outside = _write(tmp_path, "outside.svg", _SVG)
    _write(source, "artifacts/design/artifact.toml", b'model = "shape"\n')
    (source / "artifacts" / "design" / "linked.svg").symlink_to(outside)
    with pytest.raises(ConfigError, match="symlink"):
        preview_migration(source, tmp_path / "flat")
    assert outside.read_bytes() == _SVG


def test_apply_rejects_source_change_since_preview(tmp_path: Path) -> None:
    source = _legacy(tmp_path)
    original = _write(source, "originals/design.svg", _SVG)
    destination = tmp_path / "flat"
    plan = preview_migration(source, destination)
    original.write_bytes(b"changed")
    with pytest.raises(ConfigError, match="changed since migration preview"):
        apply_migration(plan)
    assert not destination.exists()
    assert original.read_bytes() == b"changed"


def test_copy_failure_cleans_staging_and_preserves_legacy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _legacy(tmp_path)
    _write(source, "originals/design.svg", _SVG)
    before = _snapshot(source)
    destination = tmp_path / "flat"
    plan = preview_migration(source, destination)

    def fail_copy(*args: object, **kwargs: object) -> None:
        raise OSError("simulated copy failure")

    monkeypatch.setattr(shutil, "copy2", fail_copy)
    with pytest.raises(ConfigError, match="simulated copy failure"):
        apply_migration(plan)
    assert not destination.exists()
    assert not list(tmp_path.glob(".artifact-migration-*"))
    assert _snapshot(source) == before


def test_failed_marker_publication_removes_partial_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _legacy(tmp_path)
    _write(source, "originals/design.svg", _SVG)
    before = _snapshot(source)
    destination = tmp_path / "flat"
    plan = preview_migration(source, destination)
    original_rename = Path.rename

    def fail_marker(path: Path, target: Path) -> Path:
        if path.name == ".artifact-library.toml":
            raise OSError("simulated marker publication failure")
        return original_rename(path, target)

    monkeypatch.setattr(Path, "rename", fail_marker)
    with pytest.raises(ConfigError, match="simulated marker publication failure"):
        apply_migration(plan)
    assert not destination.exists()
    assert _snapshot(source) == before
    assert not list(tmp_path.glob(".artifact-migration-*"))


def test_migration_preserves_native_jpeg_registration(tmp_path: Path) -> None:
    source = _legacy(tmp_path)
    _write(source, "originals/photo.JPEG", b"legacy JPEG bytes")
    destination = tmp_path / "flat"
    apply_migration(preview_migration(source, destination))
    target = destination / "photo"
    assert (target / "originals" / "photo.JPEG").read_bytes() == b"legacy JPEG bytes"
    assert (target / "artifact.jpeg").read_bytes() == b"legacy JPEG bytes"
    assert load_artifact_config("photo", project_root=destination) == {
        "source": "artifact.jpeg",
        "original": "originals/photo.JPEG",
    }
