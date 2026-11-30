"""Physical acceptance of residual SHAPE Base material partitions."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import math
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest
from shapely.geometry import LineString, Point
from shapely.ops import polygonize, unary_union

from lowkey_artifact_builder.engine.artifact_build import create_artifact_build_plans
from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.engine.stage import StageExecutionError
from lowkey_artifact_builder.model.models.shape.stages import extrude
from lowkey_artifact_builder.tools.openscad import OpenSCADError

from .test_artwork_svg_manufacturing import ARTIFACT, configure, vector_source

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
SIZE = 89.0


def _configure(
    root: Path,
    *,
    geometry: str = "circle",
    outer: float = 0.0,
    inner: float = 0.0,
    labels: bool = True,
    style: str = "raised",
    hole: float = 0.0,
) -> None:
    configure(
        root,
        vector_source(root),
        {
            "producer": {"variant": "artwork.vector"},
            "consumer": {
                "variant": "shape.default",
                "shape_geometry": geometry,
                "shape_sides": 8,
                "shape_size": SIZE,
                "shape_base_raise": 2.0,
                "shape_raise_style": style,
                "shape_outer_ridge_width": outer,
                "shape_outer_ridge_style": "integrated",
                "shape_outer_ridge_raise": 0.0,
                "shape_inner_ridge_width": inner,
                "shape_top_border_label_text": "TOP" if labels else "",
                "shape_bottom_border_label_text": "BOTTOM" if labels else "",
                "shape_hole_diameter": hole,
                "shape_hole_edge_distance": 1.0,
                "product_dependencies": {
                    "vector_svg": {"artifact": ARTIFACT, "realization": "producer"},
                },
            },
        },
    )


def _build(root: Path) -> Path:
    plans = create_artifact_build_plans(
        ARTIFACT, realization="consumer", product="3mf", project_root=root
    )
    assert len(plans) == 1
    plan = plans[0]
    execute_dependency_build(plan)
    return next(p.path for stage in plan.stages for p in stage.products if p.path.suffix == ".3mf")


def _meshes(path: Path) -> dict[str, ET.Element]:
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("3D/3dmodel.model"))
    objects = {obj.attrib["id"]: obj for obj in root.iter(f"{NS}object")}
    meshes = {}
    for item in root.iter(f"{NS}item"):
        assert "transform" not in item.attrib
        obj = objects[item.attrib["objectid"]]
        mesh = obj.find(f"{NS}mesh")
        assert mesh is not None
        meshes[obj.attrib["name"].split(" - ")[0]] = mesh
    assert meshes
    return meshes


def _section(mesh: ET.Element) -> list[LineString]:
    """Intersect triangles with a plane strictly inside the structural layer."""
    vertices = [
        tuple(float(v.attrib[axis]) for axis in ("x", "y", "z"))
        for v in mesh.iter(f"{NS}vertex")
    ]
    segments = []
    z = 0.731
    for triangle in mesh.iter(f"{NS}triangle"):
        points = [vertices[int(triangle.attrib[key])] for key in ("v1", "v2", "v3")]
        hits = []
        for a, b in zip(points, points[1:] + points[:1], strict=True):
            if (a[2] < z < b[2]) or (b[2] < z < a[2]):
                t = (z - a[2]) / (b[2] - a[2])
                hits.append(tuple(round(a[i] + t * (b[i] - a[i]), 5) for i in (0, 1)))
        if len(hits) == 2 and hits[0] != hits[1]:
            segments.append(LineString(hits))
    return segments


@pytest.mark.slow
@pytest.mark.parametrize("style", ["raised", "inlaid"])
@pytest.mark.parametrize(
    "outer,inner,labels,expected_base",
    [
        (0.0, 0.0, False, False),
        (0.0, 0.0, True, False),
        (0.0, 2.0, True, True),
        (2.0, 0.0, True, True),
        (2.0, 2.0, True, True),
    ],
    ids=["single-region", "combined-regions", "inner-only", "outer-only", "both-ridges"],
)
def test_residual_base_material(
    tmp_path: Path, style: str, outer: float, inner: float, labels: bool, expected_base: bool
) -> None:
    _configure(tmp_path, outer=outer, inner=inner, labels=labels, style=style)
    meshes = _meshes(_build(tmp_path))
    # Inlaid ridges own their full-depth footprints; with zero inset the
    # participating regions collectively consume the entire structural disk.
    assert ("base" in meshes) is (expected_base and style == "raised")
    assert "artwork-region-fill" in meshes
    if labels:
        assert "border-fill" in meshes
    # Polygonize all section boundaries, including internal material interfaces.
    # For a solid disk every bounded face must be occupied exactly once.
    segments = [_section(mesh) for mesh in meshes.values()]
    faces = list(polygonize(unary_union([line for group in segments for line in group])))
    assert faces
    footprint = unary_union(faces)
    assert footprint.area == pytest.approx(math.pi * (SIZE / 2) ** 2, rel=0.003)
    for face in faces:
        p = face.representative_point()
        count = 0
        for group in segments:
            # Odd-even ray crossing handles holes in each individual mesh.
            crossings = 0
            for line in group:
                (x1, y1), (x2, y2) = line.coords
                if (y1 > p.y) != (y2 > p.y):
                    x = x1 + (p.y - y1) * (x2 - x1) / (y2 - y1)
                    crossings += int(x > p.x)
            count += crossings % 2
        # Ignore numerical slivers at coincident tessellated interfaces.
        if face.area > 0.05:
            assert count == 1


@pytest.mark.slow
@pytest.mark.parametrize("geometry", ["circle", "square", "polygon"])
def test_single_region_boundary(tmp_path: Path, geometry: str) -> None:
    _configure(tmp_path, geometry=geometry, labels=False)
    meshes = _meshes(_build(tmp_path))
    assert "base" not in meshes
    region = meshes["artwork-region-fill"]
    vertices = list(region.iter(f"{NS}vertex"))
    for axis in ("x", "y"):
        values = [float(v.attrib[axis]) for v in vertices]
        assert max(values) - min(values) == pytest.approx(SIZE, abs=0.15)
    assert list(polygonize(unary_union(_section(region))))


@pytest.mark.slow
def test_combined_regions_preserve_hole(tmp_path: Path) -> None:
    _configure(tmp_path, hole=4.0)
    meshes = _meshes(_build(tmp_path))
    assert "base" not in meshes
    segments = [line for mesh in meshes.values() for line in _section(mesh)]
    # The hole center is 3 mm inward from the upper edge of the disk.
    for y in (-SIZE / 2 + 3.0, SIZE / 2 - 3.0):
        point = Point(0, y)
        crossings = 0
        for line in segments:
            (x1, y1), (x2, y2) = line.coords
            if (y1 > point.y) != (y2 > point.y):
                x = x1 + (point.y - y1) * (x2 - x1) / (y2 - y1)
                crossings += int(x > point.x)
        if crossings % 2 == 0:
            break
    else:
        pytest.fail("No subtractive hole at either vertical cardinal position")


@pytest.mark.slow
def test_residual_base_does_not_hide_render_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configure(tmp_path, inner=2.0)
    original = extrude.render_stl_source

    def fail_base(source: str, target: Path) -> Path:
        if target.name == "base.stl":
            raise OpenSCADError("deliberate unrelated rendering failure")
        return original(source, target)

    monkeypatch.setattr(extrude, "render_stl_source", fail_base)
    with pytest.raises(StageExecutionError, match="deliberate unrelated rendering failure"):
        _build(tmp_path)
