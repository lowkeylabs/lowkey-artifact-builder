"""Contract tests for independent registered SHAPE Perimeter geometry."""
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
from lowkey_artifact_builder.model.models.shape import MODEL
from lowkey_artifact_builder.model.models.shape.stages import compose
from lowkey_artifact_builder.model.models.shape.validation import VALIDATORS
from lowkey_artifact_builder.model.validation import validate_configuration
from tests.support.model_parameters import model_test_resolver

SVG = "http://www.w3.org/2000/svg"
BOUNDARIES = {
    "circle": '<circle cx="0" cy="0" r="0.5"/>',
    "square": '<rect x="-0.5" y="-0.5" width="1" height="1"/>',
    "polygon": '<polygon points="0,-0.5 0.5,0 0,0.5 -0.5,0"/>',
}


def _compose(
    directory: Path,
    geometry: str,
    **overrides: Any,
) -> tuple[ET.Element, ET.Element, dict[str, Any]]:
    directory.mkdir(parents=True, exist_ok=True)
    structure = directory / "structure.svg"
    structure.write_text(
        f'<svg xmlns="{SVG}" viewBox="-0.5 -0.5 1 1">{BOUNDARIES[geometry]}</svg>',
        encoding="utf-8",
    )
    resolver = model_test_resolver(
        "shape",
        overrides={"shape_size": 100.0, "shape_outer_ridge_width": 0.0, **overrides},
        project_root=directory,
    )
    validate_configuration(resolver, validators=VALIDATORS)
    outputs = {
        "composition": directory / "composition.svg",
        "manifest": directory / "products.json",
        "artifact": directory / "artifact.svg",
    }
    context = Mock(spec=StageContext)
    context.input.side_effect = {"structure.structure": structure}.__getitem__
    context.has_input.return_value = False
    context.output.side_effect = outputs.__getitem__
    context.resolver.side_effect = resolver
    context.resolver.color.side_effect = resolver.color
    compose.execute(context)
    return (
        ET.parse(outputs["composition"]).getroot(),
        ET.parse(outputs["artifact"]).getroot(),
        json.loads(outputs["manifest"].read_text(encoding="utf-8")),
    )


def _element(root: ET.Element, name: str) -> ET.Element:
    result = root.find(f".//*[@id='{name}']")
    assert result is not None, name
    return result


@pytest.mark.parametrize("geometry", ("circle", "square", "polygon"))
@pytest.mark.parametrize("ridge_width", (0.0, 3.0))
def test_perimeter_is_independent_registered_region(
    tmp_path: Path, geometry: str, ridge_width: float
) -> None:
    registered, svg, manifest = _compose(
        tmp_path / "perimeter",
        geometry,
        shape_perimeter_width=4.0,
        shape_perimeter_fill_color="black",
        shape_base_color="white",
        shape_outer_ridge_width=ridge_width,
    )
    _, original_svg, _ = _compose(
        tmp_path / "baseline", geometry, shape_outer_ridge_width=ridge_width
    )

    outer = _element(registered, "shape-boundary")
    inner = _element(registered, "perimeter-inner-boundary")
    outer_radius = compose.artwork_placement_circle(outer).radius
    inner_radius = compose.artwork_placement_circle(inner).radius
    assert outer_radius - inner_radius == pytest.approx(0.04, abs=1e-6)
    assert manifest["perimeter"]["outer_boundary"] == compose._registered_element_manifest(outer)
    assert manifest["perimeter"]["inner_boundary"] == compose._registered_element_manifest(inner)

    perimeter = _element(svg, "perimeter")
    red, green, blue = model_test_resolver("shape").color("black")["rgb"]
    assert perimeter.get("fill") == f"#{red:02x}{green:02x}{blue:02x}"
    assert perimeter.get("fill-rule") == "evenodd"
    assert perimeter.get("stroke") == "none"
    assert perimeter.get("d") == (
        compose._svg_boundary_path(outer) + " " + compose._svg_boundary_path(inner)
    )
    assert _element(svg, "cut-contour").attrib == _element(original_svg, "cut-contour").attrib
    assert svg.get("width") == original_svg.get("width")
    assert svg.get("height") == original_svg.get("height")

    if ridge_width:
        ridge_outer = _element(registered, "ridge-outer-boundary")
        ridge_inner = _element(registered, "ridge-inner-boundary")
        assert (
            compose._registered_element_manifest(ridge_outer)
            == manifest["perimeter"]["inner_boundary"]
        )
        ridge_inner_radius = compose.artwork_placement_circle(ridge_inner).radius
        assert inner_radius - ridge_inner_radius == pytest.approx(0.03, abs=1e-6)
        assert _element(svg, "outer-ridge").get("fill") != perimeter.get("fill")
        interior = ridge_inner
    else:
        assert registered.find(".//*[@id='ridge-inner-boundary']") is None
        assert svg.find(".//*[@id='outer-ridge']") is None
        interior = inner

    assert manifest["artwork_region_fill"]["boundary"] == compose._registered_element_manifest(
        interior
    )


def test_perimeter_zero_width_creates_no_region(tmp_path: Path) -> None:
    registered, svg, manifest = _compose(
        tmp_path,
        "circle",
        shape_perimeter_width=0.0,
        shape_perimeter_fill_color="black",
    )
    assert registered.find(".//*[@id='perimeter-inner-boundary']") is None
    assert svg.find(".//*[@id='perimeter']") is None
    assert "perimeter" not in manifest


def test_legacy_inset_preserves_ridge_placement_and_unpainted_band(tmp_path: Path) -> None:
    legacy, svg, manifest = _compose(
        tmp_path / "legacy", "circle", shape_outer_ridge_width=2.0, shape_outer_ridge_inset=4.0
    )
    explicit, new_svg, _ = _compose(
        tmp_path / "explicit", "circle", shape_outer_ridge_width=2.0, shape_perimeter_width=4.0
    )
    assert _element(legacy, "ridge-outer-boundary").get("r") == "0.46"
    assert float(_element(legacy, "ridge-inner-boundary").get("r", "0")) == pytest.approx(0.44)
    assert ET.tostring(legacy) == ET.tostring(explicit)
    assert ET.tostring(svg) == ET.tostring(new_svg)
    assert "perimeter" in manifest
    assert svg.find(".//*[@id='perimeter']") is None


def test_legacy_inset_without_ridge_remains_inactive(tmp_path: Path) -> None:
    registered, svg, manifest = _compose(tmp_path, "circle", shape_outer_ridge_inset=4.0)
    assert registered.find(".//*[@id='perimeter-inner-boundary']") is None
    assert svg.find(".//*[@id='perimeter']") is None
    assert "perimeter" not in manifest


@pytest.mark.parametrize("width", (-1.0, math.inf, math.nan, True, "4"))
def test_invalid_perimeter_width_is_rejected(tmp_path: Path, width: object) -> None:
    with pytest.raises(ConfigError, match="shape_perimeter_width"):
        _compose(tmp_path, "circle", shape_perimeter_width=width)


@pytest.mark.parametrize("geometry", ("circle", "square", "polygon"))
def test_collapsed_perimeter_is_rejected(tmp_path: Path, geometry: str) -> None:
    with pytest.raises(ValueError, match="Perimeter width"):
        _compose(tmp_path, geometry, shape_perimeter_width=50.0)


def test_perimeter_and_ridge_must_leave_interior(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="leave no Shape interior"):
        _compose(tmp_path, "circle", shape_perimeter_width=48.0, shape_outer_ridge_width=2.0)


@pytest.mark.parametrize("width", (0.0, 3.0))
def test_conflicting_legacy_inset_is_rejected(tmp_path: Path, width: float) -> None:
    with pytest.raises(ConfigError, match="conflicts"):
        _compose(
            tmp_path,
            "circle",
            shape_perimeter_width=width,
            shape_outer_ridge_inset=4.0,
            shape_outer_ridge_width=2.0,
        )


def test_explicit_and_equal_legacy_inset_is_accepted(tmp_path: Path) -> None:
    registered, _, _ = _compose(
        tmp_path,
        "circle",
        shape_perimeter_width=4.0,
        shape_outer_ridge_inset=4.0,
        shape_outer_ridge_width=2.0,
    )
    assert _element(registered, "perimeter-inner-boundary").get("r") == "0.46"


def test_perimeter_parameters_are_owned_by_compose() -> None:
    names = {"shape_perimeter_width", "shape_outer_ridge_inset", "shape_perimeter_fill_color"}
    assert names <= set(next(stage for stage in MODEL.stages if stage.name == "compose").parameters)
    for stage in MODEL.stages:
        if stage.name != "compose":
            assert names.isdisjoint(stage.parameters)


def test_perimeter_and_inner_ridge_partition_without_outer_ridge(tmp_path: Path) -> None:
    registered, svg, manifest = _compose(
        tmp_path,
        "circle",
        shape_perimeter_width=4.0,
        shape_perimeter_fill_color="black",
        shape_inner_ridge_width=2.0,
        shape_inner_to_outer_ridge_dist=5.0,
    )
    perimeter = _element(registered, "perimeter-inner-boundary")
    inner_ridge = _element(registered, "inner-ridge-outer-boundary")
    assert float(inner_ridge.get("r", "0")) == pytest.approx(0.41)
    assert manifest["border_fill"]["outer_boundary"] == compose._registered_element_manifest(
        perimeter
    )
    assert (
        _element(svg, "border-fill").get("d", "").startswith(compose._svg_boundary_path(perimeter))
    )


def test_perimeter_color_changes_only_svg_presentation(tmp_path: Path) -> None:
    registered, svg, manifest = _compose(
        tmp_path / "black", "circle", shape_perimeter_width=4.0, shape_perimeter_fill_color="black"
    )
    other_registered, other_svg, other_manifest = _compose(
        tmp_path / "white", "circle", shape_perimeter_width=4.0, shape_perimeter_fill_color="white"
    )
    assert ET.tostring(registered) == ET.tostring(other_registered)
    assert manifest == other_manifest
    black = _element(svg, "perimeter")
    white = _element(other_svg, "perimeter")
    assert black.get("d") == white.get("d")
    assert black.get("fill") != white.get("fill")
    black.set("fill", white.get("fill", ""))
    assert ET.tostring(svg) == ET.tostring(other_svg)
