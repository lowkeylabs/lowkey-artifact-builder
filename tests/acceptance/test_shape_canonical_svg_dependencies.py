"""Phase 4: explicit SHAPE consumption of canonical ARTWORK SVG Products.

Discover the semantic dependency role from the declared Product identity,
not from an assumed Stage name or an invented configuration key.
"""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from pathlib import Path

import pytest

from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.engine.plan import BuildPlanError
from lowkey_artifact_builder.model import ProductRef
from lowkey_artifact_builder.model.models.shape import MODEL

from .test_artwork_svg_manufacturing import (
    ARTIFACT,
    assert_planar_only,
    configure,
    embedded_png,
    raster_config,
    raster_source,
    render,
    svg_plan,
    svg_target,
    vector_source,
)


def _dependency_role(target: ProductRef) -> str:
    roles = {
        dependency.name or dependency.product
        for stage in MODEL.stages
        for dependency in stage.product_dependencies
        if (dependency.model, dependency.stage, dependency.product)
        == (target.model, target.stage, target.product)
    }
    assert len(roles) == 1, f"SHAPE must declare a canonical SVG dependency for {target}"
    return next(iter(roles))


@pytest.mark.slow
@pytest.mark.parametrize("representation", ["raster", "vector"])
def test_shape_selects_canonical_svg_and_registered_producer(
    tmp_path: Path, representation: str
) -> None:
    source = raster_source(tmp_path) if representation == "raster" else vector_source(tmp_path)
    config = raster_config() if representation == "raster" else {"variant": "artwork.default"}
    producer = "selected-artwork"
    consumer = "selected-shape"
    configure(tmp_path, source, {producer: config, "unrelated": config})
    target, canonical = svg_target(svg_plan(tmp_path, producer))
    role = _dependency_role(target)
    configure(
        tmp_path,
        source,
        {
            producer: config,
            "unrelated": config,
            consumer: {
                "variant": "shape.coaster",
                "product_dependencies": {role: {"artifact": ARTIFACT, "realization": producer}},
            },
        },
    )
    plan = svg_plan(tmp_path, consumer)
    assert_planar_only(plan)
    dependencies = [
        item for item in plan.planned_product_dependencies if item.product_ref.model == "artwork"
    ]
    assert any(item.product_ref == target and item.path == canonical for item in dependencies)
    assert all(item.product_ref.realization == producer for item in dependencies)
    _, shape_svg = svg_target(plan)
    execute_dependency_build(plan)
    assert canonical.is_file() and shape_svg.is_file()
    if representation == "raster":
        assert embedded_png(shape_svg) == embedded_png(canonical) == source.read_bytes()
    else:
        # The selected vector geometry must actually reach the consumer,
        # not merely appear in its dependency plan.
        with render(shape_svg, tmp_path / "shape-render.png", dpi=254) as image:
            colors = {
                image.getpixel((x, y)) for y in range(image.height) for x in range(image.width)
            }
            assert (255, 0, 0, 255) in colors
            assert (0, 0, 255, 255) in colors
    before = canonical.stat().st_mtime_ns, shape_svg.stat().st_mtime_ns
    execute_dependency_build(svg_plan(tmp_path, consumer))
    assert (canonical.stat().st_mtime_ns, shape_svg.stat().st_mtime_ns) == before
    assert not (tmp_path / "artifacts" / ARTIFACT / "artwork" / "unrelated").exists()


@pytest.mark.parametrize("invalid", ["missing", "incompatible", "ambiguous"])
def test_invalid_explicit_svg_selection_does_not_fall_back(tmp_path: Path, invalid: str) -> None:
    source = raster_source(tmp_path)
    realizations: dict[str, object] = {
        "raster-producer": raster_config(),
        "vector-producer": {"variant": "artwork.default"},
    }
    configure(tmp_path, source, realizations)
    raster, _ = svg_target(svg_plan(tmp_path, "raster-producer"))
    vector, _ = svg_target(svg_plan(tmp_path, "vector-producer"))
    raster_role = _dependency_role(raster)
    vector_role = _dependency_role(vector)
    assert raster_role != vector_role
    bindings = {
        raster_role: {
            "artifact": ARTIFACT,
            "realization": {
                "missing": "nonexistent-producer",
                "incompatible": "vector-producer",
                "ambiguous": "raster-producer",
            }[invalid],
        }
    }
    if invalid == "ambiguous":
        bindings[vector_role] = {"artifact": ARTIFACT, "realization": "vector-producer"}
    realizations["consumer"] = {"variant": "shape.coaster", "product_dependencies": bindings}
    configure(tmp_path, source, realizations)
    with pytest.raises(BuildPlanError, match=r"(?i)artwork|producer|representation|dependency"):
        svg_plan(tmp_path, "consumer")
