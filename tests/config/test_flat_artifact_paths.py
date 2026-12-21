"""Artifact ownership controls configuration, source, and Product coordinates."""

# File: tests/config/test_flat_artifact_paths.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest

from lowkey_artifact_builder.config import (
    ConfigError,
    artifact_config_path,
    discover_artifacts,
    load_artifact_config,
    materialize_artifact,
    update_artifact_config,
)
from lowkey_artifact_builder.config.context import initialize_library
from lowkey_artifact_builder.engine.artifact_build import _publish_manufacturing_product
from lowkey_artifact_builder.engine.context import create_stage_context
from lowkey_artifact_builder.engine.plan import create_build_plan
from lowkey_artifact_builder.engine.product_resolver import ProductResolver
from lowkey_artifact_builder.model import ProductRef


def _configured_artifact(root: Path, *, library: bool) -> Path:
    if library:
        initialize_library(root)
    target = root / "design"
    target.mkdir()
    (target / "originals").mkdir()
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="8" height="8"/></svg>'
    (target / "originals" / "customer.svg").write_bytes(svg)
    (target / "artifact.svg").write_bytes(svg)
    (target / "artifact.toml").write_text(
        'source = "artifact.svg"\noriginal = "originals/customer.svg"\n',
        encoding="utf-8",
    )
    return target


@pytest.mark.parametrize("library", [True, False])
def test_flat_paths_are_independent_of_invocation_location(tmp_path: Path, library: bool) -> None:
    target = _configured_artifact(tmp_path, library=library)
    roots = (tmp_path, target) if library else (target,)
    for root in roots:
        assert artifact_config_path("design", project_root=root) == target / "artifact.toml"
        assert load_artifact_config("design", project_root=root)["source"] == "artifact.svg"
        states = discover_artifacts(project_root=root)
        assert len(states) == 1
        assert states[0].artifact_id == "design"
        assert states[0].materialized
        assert states[0].original_path == target / "originals" / "customer.svg"
        materialize_artifact("design", project_root=root)
        plan = create_build_plan("design", realization="artwork_default", project_root=root)
        assert plan.artifact_dir == target
        prepare = next(stage for stage in plan.stages if stage.name == "prepare")
        source = next(item for item in prepare.inputs if item.name == "source")
        assert source.source_path == source.path == target / "artifact.svg"
        context = create_stage_context(
            "design", stage_name="prepare", realization="artwork_default", project_root=root
        )
        assert context.inputs["source"] == target / "artifact.svg"
        vector = next(stage for stage in plan.stages if stage.name == "vector")
        assert any(
            item.path == target / "artwork" / "artwork_default" / "30-vector" / "artwork.svg"
            for item in vector.products
        )
    assert not (target / "artwork").exists()
    assert not (tmp_path / "artifacts").exists()


def test_flat_config_update_does_not_create_legacy_paths(tmp_path: Path) -> None:
    target = _configured_artifact(tmp_path, library=True)
    update_artifact_config("design", {"model": "artwork"}, project_root=tmp_path)
    assert load_artifact_config("design", project_root=target)["model"] == "artwork"
    assert not (tmp_path / "artifacts").exists()


def test_standalone_cannot_resolve_unowned_artifact(tmp_path: Path) -> None:
    target = _configured_artifact(tmp_path, library=False)
    with pytest.raises(ConfigError):
        artifact_config_path("missing", project_root=target)
    with pytest.raises(ConfigError):
        ProductResolver(target).artifact_dir("missing")


def test_flat_generated_paths_reject_symlink_escape(tmp_path: Path) -> None:
    target = _configured_artifact(tmp_path, library=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    (target / "artwork").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ConfigError, match="escapes"):
        ProductResolver(tmp_path).model_dir(artifact="design", model="artwork")


def test_legacy_paths_retain_root_relative_configuration(tmp_path: Path) -> None:
    assert artifact_config_path("design", project_root=tmp_path) == (
        tmp_path / "artifacts" / "design" / "artifact.toml"
    )
    assert ProductResolver(tmp_path).artifact_dir("design") == tmp_path / "artifacts" / "design"


def test_flat_config_rejects_escaping_source_before_write(tmp_path: Path) -> None:
    target = _configured_artifact(tmp_path, library=True)
    marker = target / "artifact.toml"
    original = marker.read_bytes()
    with pytest.raises(ConfigError, match="escapes"):
        update_artifact_config("design", {"source": "../outside.svg"}, project_root=tmp_path)
    assert marker.read_bytes() == original


@pytest.mark.parametrize("library", [True, False])
def test_flat_publication_is_artifact_local(tmp_path: Path, library: bool) -> None:
    target = _configured_artifact(tmp_path, library=library)
    root = tmp_path if library else target
    ref = ProductRef(
        artifact="design",
        model="artwork",
        realization="artwork_default",
        stage="vector",
        product="svg",
    )
    plan = create_build_plan(
        "design", realization="artwork_default", targets=(ref,), project_root=root
    )
    canonical = target / "artwork" / "artwork_default" / "30-vector" / "artwork.svg"
    canonical.parent.mkdir(parents=True)
    canonical.write_bytes(b"canonical SVG")
    _publish_manufacturing_product(plan, product="svg")
    assert (target / "artwork_default.svg").read_bytes() == canonical.read_bytes()
    assert not (target / "artwork_default.3mf").exists()
    assert not (tmp_path / "artifacts").exists()
