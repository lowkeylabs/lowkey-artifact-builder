"""Exact physical artwork sizing and rectangular alignment contracts."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from lowkey_artifact_builder.application.configuration import render_model_parameter_reference
from lowkey_artifact_builder.config import ConfigError, write_artifact_config
from lowkey_artifact_builder.engine import create_build_plans, create_required_fingerprints
from lowkey_artifact_builder.model.models.shape.field_layout import (
    FieldBox,
    MeasuredFields,
    matched_field_regions,
)
from lowkey_artifact_builder.model.models.shape.stages.compose import (
    RegisteredBounds,
    _fit_artwork_rectangle,
)
from lowkey_artifact_builder.model.models.shape.validation import VALIDATORS
from lowkey_artifact_builder.model.specs import ProductRef
from lowkey_artifact_builder.model.validation import validate_configuration
from tests.support.model_parameters import model_test_resolver

RECTANGLE: dict[str, object] = {
    "shape_geometry": "rectangle",
    "shape_width": 86.36,
    "shape_height": 53.34,
}
DEFAULTS: dict[str, object] = {
    "shape_artwork_width": 0.0,
    "shape_artwork_height": 0.0,
    "shape_artwork_horizontal_align": "center",
    "shape_artwork_vertical_align": "middle",
}


def test_artwork_placement_defaults_and_reference() -> None:
    resolver = model_test_resolver("shape", overrides=RECTANGLE)
    reference = render_model_parameter_reference()
    for name, default in DEFAULTS.items():
        assert resolver(name) == default
        assert f"# {name} =" in reference


@pytest.mark.parametrize(
    ("parameter", "value"),
    [
        ("shape_artwork_width", -1),
        ("shape_artwork_height", -1),
        ("shape_artwork_width", True),
        ("shape_artwork_height", "20"),
        ("shape_artwork_width", float("inf")),
        ("shape_artwork_height", float("nan")),
        ("shape_artwork_horizontal_align", "middle"),
        ("shape_artwork_vertical_align", "center"),
        ("shape_artwork_vertical_align", ["top"]),
        ("shape_artwork_horizontal_align", 0),
    ],
)
def test_invalid_placement_parameter(parameter: str, value: object) -> None:
    resolver = model_test_resolver("shape", overrides={**RECTANGLE, parameter: value})
    with pytest.raises(ConfigError, match=parameter):
        validate_configuration(resolver, validators=VALIDATORS)


@pytest.mark.parametrize(
    "overrides",
    [
        {"shape_artwork_width": 20.0, "shape_artwork_height": 10.0},
        {"shape_artwork_width": 20.0, "shape_artwork_scale": 0.5},
        {"shape_artwork_height": 10.0, "shape_artwork_scale": 2.0},
        {"shape_geometry": "circle", "shape_artwork_vertical_align": "top"},
        {"shape_geometry": "circle", "shape_artwork_horizontal_align": "right"},
    ],
)
def test_conflicting_placement_parameters(overrides: dict[str, object]) -> None:
    resolver = model_test_resolver("shape", overrides={**RECTANGLE, **overrides})
    with pytest.raises(ConfigError, match="shape_artwork"):
        validate_configuration(resolver, validators=VALIDATORS)


@pytest.mark.parametrize("geometry", ["rectangle", "circle"])
@pytest.mark.parametrize("dimension", ["shape_artwork_width", "shape_artwork_height"])
def test_single_dimension_is_valid_for_both_geometries(geometry: str, dimension: str) -> None:
    resolver = model_test_resolver(
        "shape", overrides={**RECTANGLE, "shape_geometry": geometry, dimension: 20.0}
    )
    validate_configuration(resolver, validators=VALIDATORS)


def test_placement_is_compose_only(tmp_path: Path) -> None:
    def fingerprints(overrides: dict[str, object]) -> dict[str, str]:
        write_artifact_config("card", {"model": "shape", **overrides}, project_root=tmp_path)
        plans = create_build_plans(
            "card",
            model_name="shape",
            variant_name="business_card",
            project_root=tmp_path,
            targets=(
                ProductRef(
                    artifact="card",
                    model="shape",
                    realization="shape_business_card",
                    stage="compose",
                    product="artifact",
                ),
            ),
        )
        assert len(plans) == 1
        return {name: value.value for name, value in create_required_fingerprints(plans[0]).items()}

    baseline = fingerprints({})
    cases: tuple[dict[str, object], ...] = (
        {"shape_artwork_width": 20.0},
        {"shape_artwork_height": 10.0},
        {"shape_artwork_horizontal_align": "left"},
        {"shape_artwork_vertical_align": "bottom"},
    )
    for overrides in cases:
        changed = fingerprints(overrides)
        assert changed["structure"] == baseline["structure"]
        assert changed["compose"] != baseline["compose"]


def test_rectangular_transform_applies_exact_size_before_offsets() -> None:
    # Coordinates are registered; physical scale is 100 mm per unit.
    interior = ET.Element(
        "{http://www.w3.org/2000/svg}rect",
        {"x": "-0.5", "y": "-0.3", "width": "1", "height": "0.6"},
    )
    bounds = RegisteredBounds(10, 20, 60, 30)
    transform = _fit_artwork_rectangle(
        interior,
        bounds,
        shape_size=100,
        physical_height=15,
        horizontal_align="right",
        vertical_align="top",
        offset_x=-2,
        offset_y=-3,
        scale=1,
    )
    assert transform.width == pytest.approx(0.30)
    assert transform.height == pytest.approx(0.15)
    assert transform.translate_x + bounds.x * transform.scale == pytest.approx(0.18)
    assert transform.translate_y + bounds.y * transform.scale == pytest.approx(-0.27)


def test_pair_exact_height_is_not_silently_enlarged_or_reduced() -> None:
    measured = MeasuredFields(FieldBox(0, 0, 30, 30), ET.Element("svg"), ("identity",))
    available = FieldBox(-0.5, -0.3, 1.0, 0.6)
    logo, fields = matched_field_regions(
        available,
        artwork_ratio=2,
        measurement=measured,
        shape_size=100,
        font_size=4,
        min_font_size=2,
        gap=2,
        target_height_mm=20,
        horizontal_align="right",
        vertical_align="bottom",
    )
    assert logo.height == pytest.approx(0.20)
    assert fields.height == pytest.approx(0.20)
    assert logo.width == pytest.approx(0.40)
    assert logo.y == pytest.approx(0.10)
    assert fields.right == pytest.approx(available.right)
    assert fields.x - logo.right == pytest.approx(0.02)
    for invalid in (5.0, 40.0):
        with pytest.raises(ValueError, match="matched-height"):
            matched_field_regions(
                available,
                artwork_ratio=2,
                measurement=measured,
                shape_size=100,
                font_size=4,
                min_font_size=2,
                gap=2,
                target_height_mm=invalid,
            )
