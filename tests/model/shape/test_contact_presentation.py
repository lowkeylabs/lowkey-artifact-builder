"""Presentation policy for rectangular contact data, independent of vCard data."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest

from lowkey_artifact_builder.application.configuration import render_model_parameter_reference
from lowkey_artifact_builder.config import ConfigError, write_artifact_config
from lowkey_artifact_builder.engine import create_build_plans, create_required_fingerprints
from lowkey_artifact_builder.model.models.shape.contact_fields import (
    effective_fields,
    parse_vcard,
    qr_payload,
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
    "given_name": "Jane",
    "family_name": "Example",
    "organization": ["Example Studio"],
    "title": "Designer",
    "mobile": ["+15550123456"],
    "email": ["first@example.test", "second@example.test"],
    "website": ["https://example.test"],
}


def test_contact_presentation_defaults_preserve_existing_contract_and_discovery() -> None:
    resolver = model_test_resolver("shape", overrides=RECTANGLE)
    assert resolver("shape_field_order") == []
    assert resolver("shape_field_styles") == {}
    assert resolver("shape_field_artwork_fit") == "independent"
    reference = render_model_parameter_reference()
    for name in ("shape_field_order", "shape_field_styles", "shape_field_artwork_fit"):
        assert f"# {name} =" in reference


def test_display_selection_and_style_do_not_modify_contact_or_qr() -> None:
    original = model_test_resolver(
        "shape", overrides={**RECTANGLE, "shape_field": CONTACT, "shape_qr_mode": "vcard"}
    )
    presented = model_test_resolver(
        "shape",
        overrides={
            **RECTANGLE,
            "shape_field": CONTACT,
            "shape_qr_mode": "vcard",
            "shape_field_order": ["identity", "email"],
            "shape_field_styles": {"identity": {"size_scale": 1.2, "weight": "normal"}},
        },
    )
    validate_configuration(presented, validators=VALIDATORS)
    original_fields = effective_fields(original)
    presented_fields = effective_fields(presented)
    assert presented_fields == original_fields
    original_qr = qr_payload(original, original_fields)
    assert qr_payload(presented, presented_fields) == original_qr
    contact = parse_vcard(original_qr)
    assert contact["formatted_name"] == "Jane Example"
    assert contact["organization"] == ["Example Studio"]
    assert contact["email"] == ["first@example.test", "second@example.test"]
    assert contact["mobile"] == ["+15550123456"]
    assert contact["title"] == "Designer"


@pytest.mark.parametrize(
    ("parameter", "value"),
    [
        ("shape_field_order", "identity"),
        ("shape_field_order", ["identity", 1]),
        ("shape_field_order", ["identity", "identity"]),
        ("shape_field_order", ["unknown"]),
        ("shape_field_order", ["preferred_name"]),
        ("shape_field_order", ["photograph"]),
        ("shape_field_styles", []),
        ("shape_field_styles", {"unknown": {"weight": "bold"}}),
        ("shape_field_styles", {"identity": "bold"}),
        ("shape_field_styles", {"identity": {"color": "red"}}),
        ("shape_field_styles", {"identity": {"size_scale": 0}}),
        ("shape_field_styles", {"identity": {"size_scale": -1}}),
        ("shape_field_styles", {"identity": {"size_scale": True}}),
        ("shape_field_styles", {"identity": {"size_scale": float("inf")}}),
        ("shape_field_styles", {"identity": {"weight": "heavy"}}),
        ("shape_field_artwork_fit", "unsupported"),
    ],
)
def test_invalid_contact_presentation_is_rejected(parameter: str, value: object) -> None:
    # Construct outside the exception check: an unregistered parameter at
    # the RED baseline must not accidentally satisfy a value-validation test.
    resolver = model_test_resolver(
        "shape", overrides={**RECTANGLE, "shape_field": CONTACT, parameter: value}
    )
    with pytest.raises(ConfigError, match=parameter):
        validate_configuration(resolver, validators=VALIDATORS)


@pytest.mark.parametrize(
    "overrides",
    [
        {"shape_artwork_scale": 0.9},
        {"shape_artwork_offset_x": 2.0},
        {"shape_artwork_offset_y": -1.0},
        {"shape_artwork_boundary_policy": "clip"},
        {"shape_field_layout": "none"},
        {"shape_qr_mode": "website"},
        {
            "shape_field_layout": "name_tag",
            "shape_name_tag_layout": "manual",
            "shape_qr_mode": "custom",
        },
    ],
)
def test_matched_height_rejects_incompatible_policies(overrides: dict[str, object]) -> None:
    resolver = model_test_resolver(
        "shape",
        overrides={
            **RECTANGLE,
            "shape_field": CONTACT,
            "shape_qr_mode": "custom",
            "shape_field_artwork_fit": "matched-height",
            **overrides,
        },
    )
    with pytest.raises(ConfigError, match="matched.height"):
        validate_configuration(resolver, validators=VALIDATORS)


def test_presentation_changes_invalidate_compose_not_structure(tmp_path: Path) -> None:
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
    cases: tuple[dict[str, object], ...] = (
        {"shape_field_order": ["identity", "title", "email"]},
        {"shape_field_styles": {"organization": {"weight": "bold", "size_scale": 1.3}}},
    )
    for overrides in cases:
        changed = fingerprints(overrides)
        assert changed["structure"] == baseline["structure"]
        assert changed["compose"] != baseline["compose"]
