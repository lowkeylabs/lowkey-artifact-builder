"""Clipped registered vector geometry and deliberate ridge precedence."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.formats.xs_svg import read_svg_displays
from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    SVG_IDENTITY,
    SVGMatrix,
    _filled_region,
    _style_value,
    svg_multiply,
    svg_transform_matrix,
)
from lowkey_artifact_builder.model.models.shape.planar import apply_precedence
from lowkey_artifact_builder.model.models.shape.stages import extrude
from lowkey_artifact_builder.model.models.shape.validation import VALIDATORS
from lowkey_artifact_builder.model.validation import validate_configuration
from tests.model.shape.test_decorations import _build, _component
from tests.support.model_parameters import model_test_resolver

SVG = "{http://www.w3.org/2000/svg}"
WINGS = "M0 0 L40 7 L40 13 L0 20 Z M60 7 L100 0 V20 L60 13 Z M4 6 H17 V14 H4 Z"
BODY = "M44 3 H56 V17 H44 Z"


def _artwork(root: Path) -> Path:
    root.mkdir()
    for name, data in (
        ("wings", WINGS),
        ("body", BODY),
        ("envelope", "M 0 0 L 100 0 L 100 20 L 0 20 Z"),
    ):
        (root / f"{name}.svg").write_text(
            f'<svg xmlns="{SVG[1:-1]}"><path fill-rule="evenodd" d="{data}"/></svg>',
            encoding="utf-8",
        )
    manifest = root / "products.json"
    manifest.write_text(
        json.dumps(
            {
                "registered_extent": 100,
                "envelope": "envelope.svg",
                "products": [
                    {
                        "index": index,
                        "path": f"{name}.svg",
                        "artifact_color": {
                            "index": index,
                            "rgb": dict(zip(("red", "green", "blue"), color, strict=True)),
                        },
                    }
                    for index, name, color in (
                        (1, "wings", (147, 98, 38)),
                        (2, "body", (37, 60, 82)),
                    )
                ],
            }
        ),
        encoding="utf-8",
    )
    return manifest


def _region(element: ET.Element) -> BaseGeometry:
    """Reinterpret the persisted paths, rather than inspect painter order."""
    regions: list[BaseGeometry] = []

    def visit(node: ET.Element, matrix: SVGMatrix, rule: str) -> None:
        matrix = svg_multiply(matrix, svg_transform_matrix(node.get("transform", "")))
        rule = _style_value(node, "fill-rule", rule)
        if node.tag == SVG + "path":
            geometry = _filled_region(node, matrix, rule)
            if geometry is not None:
                regions.append(geometry)
        else:
            for child in node:
                visit(child, matrix, rule)

    visit(element, SVG_IDENTITY, "nonzero")
    return unary_union(regions)


def _shape(directory: Path, producer: Path, **overrides: Any) -> tuple[Path, Path, dict[str, Any]]:
    return _build(
        directory,
        instances={},
        artwork_manifest=producer,
        shape_decoration_source="",
        shape_inner_ridge_width=2.0,
        shape_inner_to_outer_ridge_dist=10.0,
        **overrides,
    )


def test_wing_precedence_removes_only_occupied_ridge_geometry(tmp_path: Path) -> None:
    producer = _artwork(tmp_path / "artwork")
    originals = {p.name: p.read_bytes() for p in producer.parent.iterdir()}
    _, default_path, _ = _shape(tmp_path / "default", producer)
    default = ET.parse(default_path).getroot()
    with pytest.raises(ValueError, match="exceeds"):
        _shape(tmp_path / "reject", producer, shape_artwork_scale=1.22)

    composition, artifact, manifest = _shape(
        tmp_path / "clip",
        producer,
        shape_artwork_scale=1.22,
        shape_artwork_boundary_policy="clip",
        shape_artwork_clip_region="base",
    )
    result = ET.parse(artifact).getroot()
    assert result.attrib == default.attrib
    for identity in ("cut-contour", "outer-ridge"):
        assert _component(result, identity).attrib == _component(default, identity).attrib
    wing = _region(_component(result, "artwork-1"))
    body = _region(_component(result, "artwork-2"))
    ridge = _region(_component(result, "inner-ridge"))
    registered = ET.parse(composition).getroot()
    radius = (
        sum(
            float(_component(registered, name).attrib["r"])
            for name in ("inner-ridge-inner-boundary", "inner-ridge-outer-boundary")
        )
        / 2
    )
    assert wing.covers(Point(radius, 0))
    assert not ridge.covers(Point(radius, 0))
    # The left wing's explicitly unoccupied hole preserves the underlying ridge.
    assert not wing.covers(Point(-radius, 0))
    assert ridge.covers(Point(-radius, 0))
    assert ridge.covers(Point(0, radius))
    assert ridge.intersection(wing.union(body)).area < 1e-10
    assert wing.intersection(body).area < 1e-10
    assert _component(result, "artwork-1").get("fill") == "#936226"
    assert _component(result, "artwork-2").get("fill") == "#253c52"
    assert not result.findall(f".//{SVG}mask")
    assert not result.findall(f".//{SVG}clipPath")
    assert {p.name: p.read_bytes() for p in producer.parent.iterdir()} == originals
    assert manifest["artwork"]["clip_region"] == "base"
    assert manifest["planar_precedence"]["geometry"] == "artifact.svg"
    assert "inner-ridge" in manifest["planar_precedence"]["subtracted_components"]
    with pytest.raises(ValueError, match="SVG only"):
        extrude._load_shape_boundary(composition)

    displays = read_svg_displays(artifact, "Wing precedence")
    paths = {entry["name"]: entry for entry in displays.displays}
    assert paths["inner-ridge"]["dPath"] == _component(result, "inner-ridge").get("d")
    assert paths["cut-contour"]["isFill"] is False
    assert paths["inner-ridge"]["isFill"] is True


@pytest.mark.parametrize(
    ("region", "edge"),
    [
        ("artwork", 0.275),
        ("inner-ridge", 0.3),
        ("border", 0.425),
        ("outer-ridge", 0.45),
        ("base", 0.5),
    ],
)
def test_clip_region_limits_actual_geometry_without_growing_blank(
    tmp_path: Path, region: str, edge: float
) -> None:
    producer = _artwork(tmp_path / "artwork")
    _, artifact, _ = _shape(
        tmp_path / "shape",
        producer,
        shape_perimeter_width=4.0,
        shape_artwork_boundary_policy="clip",
        shape_artwork_clip_region=region,
        shape_artwork_scale=2.2,
    )
    root = ET.parse(artifact).getroot()
    wing = _region(_component(root, "artwork-1"))
    assert root.get("width") == "80mm"
    assert -edge - 0.0001 <= wing.bounds[0] < -edge + 0.01
    assert wing.bounds[2] == pytest.approx(edge, abs=0.0001)
    if region in {"outer-ridge", "base"}:
        ridge = _region(_component(root, "outer-ridge"))
        assert not ridge.covers(Point(0.4375, 0))
        assert ridge.covers(Point(0, 0.4375))
        assert ridge.intersection(wing).area < 1e-10
    if region == "border":
        assert _region(_component(root, "outer-ridge")).covers(Point(0.4375, 0))
    read_svg_displays(artifact, "Clipped wing")


def test_decoration_instances_select_regions_independently(tmp_path: Path) -> None:
    _, artifact, manifest = _build(
        tmp_path,
        motif=f'<svg xmlns="{SVG[1:-1]}"><path d="M0 0 H20 V4 H0 Z" fill="#123456"/></svg>',
        instances={
            "left": {"size": 12, "x": -27, "clip_region": "artwork"},
            "right": {"size": 12, "x": 27, "clip_region": "inner-ridge"},
        },
        shape_inner_ridge_width=2.0,
        shape_inner_to_outer_ridge_dist=10.0,
    )
    root = ET.parse(artifact).getroot()
    left = _region(_component(root, "decoration-left"))
    right = _region(_component(root, "decoration-right"))
    ridge = _region(_component(root, "inner-ridge"))
    assert left.bounds[0] == pytest.approx(-0.325, abs=0.0001)
    assert right.bounds[2] == pytest.approx(0.35, abs=0.0001)
    assert ridge.covers(Point(-0.3375, 0))
    assert not ridge.covers(Point(0.3375, 0))
    assert manifest["decorations"]["left"]["clip_region"] == "artwork"
    assert manifest["decorations"]["right"]["clip_region"] == "inner-ridge"
    assert ridge.intersection(right).area < 1e-10
    read_svg_displays(artifact, "Decorations")


def test_missing_and_empty_decoration_regions_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="does not participate"):
        _build(
            tmp_path / "missing",
            instances={"one": {"size": 10, "clip_region": "inner-ridge"}},
            shape_inner_ridge_width=0.0,
        )
    with pytest.raises(ValueError, match="empty"):
        _build(tmp_path / "empty", instances={"one": {"size": 10, "x": 100, "clip_region": "base"}})


def test_protected_qr_is_not_hidden_by_artwork(tmp_path: Path) -> None:
    producer = _artwork(tmp_path / "artwork")
    with pytest.raises(ValueError, match="protected qr-light"):
        _shape(
            tmp_path / "shape",
            producer,
            shape_artwork_boundary_policy="clip",
            shape_qr_payload="https://example.test",
            shape_qr_size=20.0,
            shape_qr_alignment="centered",
            shape_qr_position=0.0,
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"shape_artwork_boundary_policy": "extend"},
        {"shape_artwork_boundary_policy": "clip", "shape_artwork_clip_region": "unknown"},
        {"shape_artwork_clip_region": "inner-ridge"},
    ],
)
def test_invalid_artwork_clip_configuration(tmp_path: Path, overrides: dict[str, str]) -> None:
    resolver = model_test_resolver("shape", overrides=overrides, project_root=tmp_path)
    with pytest.raises(ConfigError, match="shape_artwork_(boundary_policy|clip_region)"):
        validate_configuration(resolver, validators=VALIDATORS)


@pytest.mark.slow
def test_protected_border_label_cannot_be_overwritten(tmp_path: Path) -> None:
    producer = _artwork(tmp_path / "artwork")
    data = json.loads(producer.read_text(encoding="utf-8"))
    data["products"] = data["products"][:1]
    producer.write_text(json.dumps(data), encoding="utf-8")
    (producer.parent / "wings.svg").write_text(
        f'<svg xmlns="{SVG[1:-1]}"><path d="M0 0 H100 V20 H0 Z"/></svg>',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="protected top-border-label"):
        _shape(
            tmp_path / "shape",
            producer,
            shape_artwork_boundary_policy="clip",
            shape_artwork_clip_region="base",
            shape_artwork_scale=8.0,
            shape_artwork_offset_y=18.0,
            shape_top_border_label_text="TOP",
        )


@pytest.mark.parametrize("overlap", [False, True])
def test_namedview_does_not_participate_in_border_label_protection(overlap: bool) -> None:
    """Inkscape metadata must neither block clipping nor hide protected glyphs."""
    root = ET.fromstring(
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd">'
        '<g id="structure"/>'
        '<g id="top-border-label">'
        '<sodipodi:namedview id="namedview1" pageopacity="0.0">'
        '<sodipodi:guide position="0,1"/></sodipodi:namedview>'
        '<defs/><g transform="translate(0 0.3)">'
        '<path id="glyph" d="M-0.1 0 H0.1 V0.05 H-0.1 Z"/>'
        '</g></g><g id="artwork">'
        '<path d="M-0.1 0 H0.1 V0.05 H-0.1 Z"/>'
        "</g></svg>"
    )
    label = _component(root, "top-border-label")
    before = ET.tostring(label)
    if overlap:
        _component(root, "artwork").set("transform", "translate(0 0.3)")
        with pytest.raises(ValueError, match="protected top-border-label"):
            apply_precedence(root, {"artwork"})
    else:
        assert apply_precedence(root, {"artwork"}) == ()
    assert ET.tostring(label) == before
