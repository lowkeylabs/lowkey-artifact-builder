"""Verify residual Base material outside an inset separate Outer Ridge."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
import math
from pathlib import Path

import pytest
from shapely.geometry import Point, Polygon, box
from shapely.ops import polygonize, unary_union

from .test_artwork_svg_manufacturing import ARTIFACT, configure, vector_source
from .test_shape_residual_base import SIZE, _build, _meshes, _section


@pytest.mark.slow
@pytest.mark.parametrize("geometry", ["circle", "square", "polygon"])
@pytest.mark.parametrize("style", ["raised", "inlaid"])
def test_outer_ridge_retains_exposed_base_perimeter(
    tmp_path: Path, geometry: str, style: str
) -> None:
    inset = 3.0
    configure(
        tmp_path,
        vector_source(tmp_path),
        {
            "producer": {"variant": "artwork.vector"},
            "consumer": {
                "variant": "shape.default",
                "shape_geometry": geometry,
                "shape_sides": 8,
                "shape_size": SIZE,
                "shape_base_raise": 2.0,
                "shape_raise_style": style,
                "shape_outer_ridge_width": 2.0,
                "shape_outer_ridge_inset": inset,
                "shape_outer_ridge_style": "separate",
                "shape_outer_ridge_raise": 1.0 if style == "raised" else 0.0,
                "shape_inner_ridge_width": 2.0,
                "shape_top_border_label_text": "TOP" if geometry == "circle" else "",
                "shape_bottom_border_label_text": "BOTTOM" if geometry == "circle" else "",
                "product_dependencies": {
                    "vector_svg": {"artifact": ARTIFACT, "realization": "producer"},
                },
            },
        },
    )
    meshes = _meshes(_build(tmp_path))
    assert "base" in meshes
    assert "artwork-region-fill" in meshes
    assert "border-fill" in meshes
    segments = {name: _section(mesh) for name, mesh in meshes.items()}
    faces = list(polygonize(unary_union([line for group in segments.values() for line in group])))
    assert faces
    radius = SIZE / 2
    if geometry == "circle":
        expected = Point(0, 0).buffer(radius, quad_segs=64)
    elif geometry == "square":
        expected = box(-radius, -radius, radius, radius)
    else:
        expected = Polygon(
            [
                (radius * math.cos(i * math.pi / 4), radius * math.sin(i * math.pi / 4))
                for i in range(8)
            ]
        )
    footprint = unary_union(faces)
    assert footprint.symmetric_difference(expected).area <= expected.area * 0.003
    perimeter = expected.difference(expected.buffer(-inset))

    def owners(point: Point) -> set[str]:
        result = set()
        for name, group in segments.items():
            crossings = 0
            for line in group:
                (x1, y1), (x2, y2) = line.coords
                if (y1 > point.y) != (y2 > point.y):
                    x = x1 + (point.y - y1) * (x2 - x1) / (y2 - y1)
                    crossings += int(x > point.x)
            if crossings % 2:
                result.add(name)
        return result

    base_faces = []
    for face in faces:
        if face.area > 0.05:
            material = owners(face.representative_point())
            assert len(material) == 1
            if material == {"base"}:
                base_faces.append(face)
    base_section = unary_union(base_faces)
    assert perimeter.difference(base_section).area <= perimeter.area * 0.005
    if style == "inlaid":
        assert base_section.difference(perimeter).area <= perimeter.area * 0.005
    # Sample the exposed strip away from its mating boundaries. The octagon
    # has cardinal vertices, so radial midpoint samples also lie in the strip.
    for angle in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
        r = radius - inset / 2
        assert owners(Point(r * math.cos(angle), r * math.sin(angle))) == {"base"}
