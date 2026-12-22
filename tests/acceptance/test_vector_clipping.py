"""Product selection and native XS translation for vector region clipping."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.engine.stage import StageExecutionError
from lowkey_artifact_builder.formats.xs_svg import read_svg_displays

from .test_artwork_svg_manufacturing import (
    assert_planar_only,
    configure,
    raster_config,
    raster_source,
    svg_plan,
    svg_target,
)


@pytest.mark.slow
def test_vector_clip_reuses_producer_and_manufactures_interrupted_ridge(tmp_path: Path) -> None:
    source = tmp_path / "wings.svg"
    shutil.copyfile(Path(__file__).parents[1] / "assets" / "wing-precedence.svg", source)
    original = source.read_bytes()
    shape: dict[str, object] = {
        "variant": "shape.coaster",
        "shape_outer_ridge_width": 2.0,
        "shape_inner_ridge_width": 2.0,
        "shape_inner_to_outer_ridge_dist": 10.0,
        "shape_svg_background_fills": False,
    }
    realizations: dict[str, object] = {
        "artwork_default": {"variant": "artwork.default"},
        "coaster": shape,
    }
    configure(tmp_path, source, realizations)
    plan = svg_plan(tmp_path, "coaster")
    assert_planar_only(plan)
    _, artifact = svg_target(plan)
    execute_dependency_build(plan)
    baseline = ET.parse(artifact).getroot()
    dependencies = [item.path for item in plan.planned_product_dependencies
                    if item.product_ref.model == "artwork"]
    assert dependencies
    before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in dependencies]

    shape.update(
        shape_artwork_boundary_policy="clip", shape_artwork_clip_region="border",
        shape_artwork_scale=1.6,
    )
    configure(tmp_path, source, realizations)
    execute_dependency_build(svg_plan(tmp_path, "coaster"))
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in dependencies] == before
    result = ET.parse(artifact).getroot()
    assert result.attrib == baseline.attrib
    old_cut = baseline.find(".//*[@id='cut-contour']")
    new_cut = result.find(".//*[@id='cut-contour']")
    assert old_cut is not None and new_cut is not None and old_cut.attrib == new_cut.attrib
    manifest = json.loads((artifact.parent / "products.json").read_text(encoding="utf-8"))
    assert "inner-ridge" in manifest["planar_precedence"]["subtracted_components"]
    displays = read_svg_displays(artifact, "Wing precedence")
    assert any(group["groupName"] == "artwork" for group in displays.groups.values())
    assert any(item["name"] == "inner-ridge" for item in displays.displays)
    assert not (artifact.parent.parent / "30-extrude").exists()
    assert original == source.read_bytes()
    stamp = artifact.stat().st_mtime_ns
    execute_dependency_build(svg_plan(tmp_path, "coaster"))
    assert artifact.stat().st_mtime_ns == stamp


def test_raster_clip_is_explicitly_deferred(tmp_path: Path) -> None:
    configure(tmp_path, raster_source(tmp_path), {
        "artwork_default": raster_config(),
        "coaster": {
            "variant": "shape.coaster",
            "shape_artwork_boundary_policy": "clip",
        },
    })
    with pytest.raises(StageExecutionError, match="vector Artwork only"):
        execute_dependency_build(svg_plan(tmp_path, "coaster"))
