"""Phase 7A.1: measured rectangular SHAPE SVG geometry."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.engine import StageContext
from lowkey_artifact_builder.model.models.shape.stages import compose, extrude, structure
from lowkey_artifact_builder.model.models.shape.validation import VALIDATORS
from lowkey_artifact_builder.model.validation import validate_configuration
from tests.support.model_parameters import model_test_resolver

SVG = "http://www.w3.org/2000/svg"


def _build(directory: Path, **overrides: Any) -> tuple[Path, Path, dict[str, Any]]:
    directory.mkdir(parents=True, exist_ok=True)
    resolver = model_test_resolver(
        "shape",
        overrides={
            "shape_geometry": "rectangle",
            "shape_width": 80.0,
            "shape_height": 50.0,
            "shape_size": 200.0,
            **overrides,
        },
        project_root=directory,
    )
    validate_configuration(resolver, validators=VALIDATORS)
    structure_path = directory / "structure.svg"
    context = Mock(spec=StageContext)
    context.resolver.side_effect = resolver
    context.output.side_effect = {"structure": structure_path}.__getitem__
    structure.execute(context)

    outputs = {
        "composition": directory / "composition.svg",
        "manifest": directory / "products.json",
        "artifact": directory / "artifact.svg",
    }
    context.input.side_effect = {"structure.structure": structure_path}.__getitem__
    context.has_input.return_value = False
    context.output.side_effect = outputs.__getitem__
    context.resolver.color.side_effect = resolver.color
    compose.execute(context)
    return (
        outputs["composition"],
        outputs["artifact"],
        json.loads(outputs["manifest"].read_text(encoding="utf-8")),
    )


def _component(root: ET.Element, name: str) -> ET.Element:
    result = root.find(f".//*[@id='{name}']")
    assert result is not None, name
    return result


@pytest.mark.parametrize(("width", "height"), [(80.0, 50.0), (50.0, 80.0), (60.0, 60.0)])
def test_rectangle_svg_uses_independent_physical_dimensions(
    tmp_path: Path, width: float, height: float
) -> None:
    composition, artifact, _ = _build(tmp_path, shape_width=width, shape_height=height)
    registered = ET.parse(composition).getroot()
    svg = ET.parse(artifact).getroot()
    boundary = _component(registered, "shape-boundary")
    scale = max(width, height)
    assert registered.get("data-shape-geometry") == "rectangle"
    assert registered.get("width") is None
    assert registered.get("height") is None
    assert float(boundary.get("width", "0")) == pytest.approx(width / scale)
    assert float(boundary.get("height", "0")) == pytest.approx(height / scale)
    assert float(boundary.get("x", "0")) == pytest.approx(-width / scale / 2)
    assert float(boundary.get("y", "0")) == pytest.approx(-height / scale / 2)
    assert svg.get("width") == f"{width:g}mm"
    assert svg.get("height") == f"{height:g}mm"
    assert [float(value) for value in svg.get("viewBox", "").split()] == pytest.approx(
        [-width / scale / 2, -height / scale / 2, width / scale, height / scale]
    )


def test_rounded_rectangle_offsets_and_manifest(tmp_path: Path) -> None:
    composition, artifact, manifest = _build(
        tmp_path,
        shape_corner_radius=6.0,
        shape_perimeter_width=2.0,
        shape_perimeter_fill_color="black",
        shape_outer_ridge_width=1.0,
        shape_inner_to_outer_ridge_dist=1.0,
        shape_inner_ridge_width=1.0,
    )
    registered = ET.parse(composition).getroot()
    for name, inset in (
        ("shape-boundary", 0),
        ("perimeter-inner-boundary", 2),
        ("ridge-outer-boundary", 2),
        ("ridge-inner-boundary", 3),
        ("inner-ridge-outer-boundary", 4),
        ("inner-ridge-inner-boundary", 5),
    ):
        item = _component(registered, name)
        assert float(item.get("width", "0")) * 80 == pytest.approx(80 - 2 * inset)
        assert float(item.get("height", "0")) * 80 == pytest.approx(50 - 2 * inset)
        assert float(item.get("rx", "0")) * 80 == pytest.approx(6 - inset)
        assert item.get("rx") == item.get("ry")
    assert manifest["perimeter"]["inner_boundary"]["rx"] == pytest.approx(4 / 80)
    assert manifest["artwork_region_fill"]["boundary"]["rx"] == pytest.approx(1 / 80)
    svg = ET.parse(artifact).getroot()
    assert _component(svg, "cut-contour").get("d", "").count(" A ") == 4
    assert _component(svg, "perimeter").get("d", "").count(" A ") == 8


def test_rectangle_offset_beyond_corner_radius_produces_sharp_inner_corners(
    tmp_path: Path,
) -> None:
    composition, _, _ = _build(tmp_path, shape_corner_radius=2.0, shape_perimeter_width=3.0)
    inner = _component(ET.parse(composition).getroot(), "perimeter-inner-boundary")
    assert inner.get("rx") is None
    assert inner.get("ry") is None


@pytest.mark.parametrize(
    ("parameter", "value"),
    [
        ("shape_width", 0.0),
        ("shape_width", True),
        ("shape_height", -1.0),
        ("shape_height", math.inf),
        ("shape_corner_radius", -1.0),
        ("shape_corner_radius", 26.0),
        ("shape_corner_radius", math.nan),
        ("shape_svg_cut_contour", "false"),
        ("shape_svg_background_fills", 0),
    ],
)
def test_invalid_rectangle_configuration(tmp_path: Path, parameter: str, value: object) -> None:
    with pytest.raises(ConfigError, match=parameter):
        _build(tmp_path, **{parameter: value})


def test_collapsed_rectangle_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Perimeter width"):
        _build(tmp_path, shape_perimeter_width=25.0)


def test_circular_labels_are_not_silently_mapped_to_rectangle(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="requires circular"):
        _build(tmp_path, shape_top_border_label_text="TOP")


def test_rectangle_requires_svg_not_3mf(tmp_path: Path) -> None:
    composition, _, _ = _build(tmp_path, shape_width=50.0, shape_height=50.0)
    with pytest.raises(ValueError, match="SVG only"):
        extrude._load_shape_boundary(composition)


def test_rectangle_artwork_fits_long_dimension_without_stretching(tmp_path: Path) -> None:
    composition, _, _ = _build(tmp_path)
    envelope = tmp_path / "envelope.svg"
    envelope.write_text(
        f'<svg xmlns="{SVG}"><rect x="10" y="20" width="100" height="25"/></svg>',
        encoding="utf-8",
    )
    artwork = compose.RegisteredArtwork(
        registered_extent=compose.RegisteredExtent(width=120.0, height=50.0),
        envelope=envelope,
        components=(),
    )
    fitted = compose.fit_registered_artwork_to_shape(
        artwork, composition=composition, shape_size=80
    )
    assert fitted.width == pytest.approx(1.0)
    assert fitted.height == pytest.approx(0.25)
    assert fitted.translate_x + 10 * fitted.scale == pytest.approx(-0.5)
    with pytest.raises(ValueError, match="exceeds"):
        compose.fit_registered_artwork_to_shape(
            artwork, composition=composition, shape_size=80, offset_x=1.0
        )


def test_rounded_rectangle_raster_fit_respects_corner_clearance(tmp_path: Path) -> None:
    composition, _, _ = _build(tmp_path, shape_corner_radius=5.0)
    artwork = compose.RegisteredRasterArtwork(path=tmp_path / "image.png", width=80, height=50)
    transform = compose.fit_registered_raster_to_shape(
        artwork, composition=composition, shape_size=80
    )
    assert transform.width < 1.0
    assert transform.width / transform.height == pytest.approx(80 / 50)
    inset = 5 / 80 * (1 - 1 / math.sqrt(2))
    assert transform.height == pytest.approx(50 / 80 - 2 * inset)
    assert transform.translate_x == pytest.approx(-transform.width / 2)


def test_decoration_svg_omits_cut_and_background_but_retains_geometry(tmp_path: Path) -> None:
    settings = {
        "shape_perimeter_width": 2.0,
        "shape_perimeter_fill_color": "black",
        "shape_outer_ridge_width": 1.0,
        "shape_inner_ridge_width": 1.0,
    }
    stock, cut_svg, stock_manifest = _build(tmp_path / "stock", **settings)
    decoration, decorated_svg, decoration_manifest = _build(
        tmp_path / "decoration",
        shape_svg_cut_contour=False,
        shape_svg_background_fills=False,
        **settings,
    )
    assert stock.read_bytes() == decoration.read_bytes()
    assert stock_manifest == decoration_manifest
    cut = ET.parse(cut_svg).getroot()
    decorated = ET.parse(decorated_svg).getroot()
    for name in ("cut-contour", "border-fill", "artwork-region-fill"):
        assert cut.find(f".//*[@id='{name}']") is not None
        assert decorated.find(f".//*[@id='{name}']") is None
    for name in ("perimeter", "outer-ridge", "inner-ridge"):
        assert _component(cut, name).attrib == _component(decorated, name).attrib
    assert cut.attrib == decorated.attrib
