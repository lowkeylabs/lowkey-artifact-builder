"""Independent contact-column alignment without changing data or typography."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import Mock

import pytest

from lowkey_artifact_builder.application.configuration import render_model_parameter_reference
from lowkey_artifact_builder.config import ConfigError, write_artifact_config
from lowkey_artifact_builder.engine import create_build_plans, create_required_fingerprints
from lowkey_artifact_builder.model.models.shape import field_layout
from lowkey_artifact_builder.model.models.shape.contact_fields import effective_fields, qr_payload
from lowkey_artifact_builder.model.models.shape.field_layout import (
    SVG,
    FieldBox,
    MeasuredFields,
    compose_fields,
)
from lowkey_artifact_builder.model.models.shape.validation import VALIDATORS
from lowkey_artifact_builder.model.specs import ProductRef
from lowkey_artifact_builder.model.validation import validate_configuration
from tests.support.model_parameters import model_test_resolver

RECTANGLE: dict[str, object] = {
    "shape_geometry": "rectangle",
    "shape_width": 86.36,
    "shape_height": 53.34,
    "shape_field_layout": "contact",
}
CONTACT: dict[str, object] = {
    "formatted_name": "Jane Example",
    "organization": ["Example Studio"],
    "title": "Designer",
    "website": ["https://example.test"],
}
DEFAULTS: dict[str, object] = {
    "shape_field_horizontal_align": "left",
    "shape_field_vertical_align": "top",
}


def test_contact_alignment_defaults_and_reference() -> None:
    resolver = model_test_resolver("shape", overrides=RECTANGLE)
    reference = render_model_parameter_reference()
    for name, value in DEFAULTS.items():
        assert resolver(name) == value
        assert f"# {name} =" in reference


@pytest.mark.parametrize(
    ("parameter", "value"),
    [
        ("shape_field_horizontal_align", "middle"),
        ("shape_field_horizontal_align", "unknown"),
        ("shape_field_horizontal_align", True),
        ("shape_field_vertical_align", "center"),
        ("shape_field_vertical_align", ["top"]),
        ("shape_field_vertical_align", 0),
    ],
)
def test_invalid_contact_anchor(parameter: str, value: object) -> None:
    resolver = model_test_resolver("shape", overrides={**RECTANGLE, parameter: value})
    with pytest.raises(ConfigError, match=parameter):
        validate_configuration(resolver, validators=VALIDATORS)


@pytest.mark.parametrize(
    ("parameter", "value"),
    [
        ("shape_field_horizontal_align", "right"),
        ("shape_field_vertical_align", "middle"),
    ],
)
def test_matched_mode_rejects_independent_anchor(parameter: str, value: str) -> None:
    resolver = model_test_resolver(
        "shape",
        overrides={
            **RECTANGLE,
            "shape_field": CONTACT,
            "shape_qr_mode": "custom",
            "shape_field_artwork_fit": "matched-height",
            parameter: value,
        },
    )
    with pytest.raises(ConfigError, match="matched-height"):
        validate_configuration(resolver, validators=VALIDATORS)


def test_alignment_preserves_contact_data_and_qr() -> None:
    data: dict[str, object] = {**RECTANGLE, "shape_field": CONTACT, "shape_qr_mode": "vcard"}
    before = model_test_resolver("shape", overrides=data)
    after = model_test_resolver(
        "shape",
        overrides={
            **data,
            "shape_field_horizontal_align": "right",
            "shape_field_vertical_align": "middle",
        },
    )
    validate_configuration(after, validators=VALIDATORS)
    assert effective_fields(before) == effective_fields(after)
    assert qr_payload(before, effective_fields(before)) == qr_payload(
        after, effective_fields(after)
    )


def test_alignment_is_compose_only(tmp_path: Path) -> None:
    def fingerprints(overrides: dict[str, object]) -> dict[str, str]:
        write_artifact_config(
            "card",
            {"model": "shape", "shape_field": CONTACT, **overrides},
            project_root=tmp_path,
        )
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
    changes: tuple[dict[str, object], ...] = (
        {"shape_field_horizontal_align": "center"},
        {"shape_field_vertical_align": "middle"},
    )
    for overrides in changes:
        changed = fingerprints(overrides)
        assert changed["structure"] == baseline["structure"]
        assert changed["compose"] != baseline["compose"]


def _synthetic_measurement() -> MeasuredFields:
    # Representative pre-outlined contact bounds in mm; no external renderer.
    root = ET.Element(f"{{{SVG}}}svg")
    for name in ("identity", "title"):
        group = ET.SubElement(root, f"{{{SVG}}}g", {"id": f"field-block-{name}"})
        ET.SubElement(group, f"{{{SVG}}}path", {"d": "M10 10 H42 V48 H10 Z"})
    return MeasuredFields(FieldBox(10, 10, 32, 38), root, ("identity", "title"))


@pytest.mark.parametrize("horizontal", ["left", "center", "right"])
@pytest.mark.parametrize("vertical", ["top", "middle", "bottom"])
def test_contact_anchor_uses_selected_free_rectangle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, horizontal: str, vertical: str
) -> None:
    monkeypatch.setattr(field_layout, "measure_fields", Mock(return_value=_synthetic_measurement()))
    # Margin 2 mm, obstacle gap 3 mm, shape scale 100 mm per registered unit.
    # The contact is too tall to occupy either strip above/below the obstacle.
    # Its maximal free rectangle is x=.27..98, y=.02..58.
    obstacle = FieldBox(0.0, 0.20, 0.24, 0.20)
    layout = compose_fields(
        tmp_path,
        blocks={"identity": ["Jane Example"], "title": ["Designer"]},
        interior=FieldBox(0.0, 0.0, 1.0, 0.60),
        obstacles=(obstacle,),
        shape_size=100,
        font_family="Arial",
        font_size=3,
        min_font_size=1,
        margin=2,
        gap=3,
        horizontal_align=horizontal,
        vertical_align=vertical,
    )
    expected_x = {"left": 0.27, "center": 0.465, "right": 0.66}[horizontal]
    expected_y = {"top": 0.02, "middle": 0.11, "bottom": 0.20}[vertical]
    assert layout.bounds.x == pytest.approx(expected_x)
    assert layout.bounds.y == pytest.approx(expected_y)
    assert layout.bounds.width == pytest.approx(0.32)
    assert layout.bounds.height == pytest.approx(0.38)
    assert layout.font_scale == pytest.approx(1)
    assert not layout.bounds.overlaps(obstacle.inset(-0.03))
    # Both fields use one common transform, retaining relative typography.
    transforms = [
        ET.parse(path).getroot().find(f"{{{SVG}}}g") for path in layout.components.values()
    ]
    assert len(transforms) == 2
    first, second = transforms
    assert first is not None and second is not None
    assert first.get("transform") == second.get("transform")
