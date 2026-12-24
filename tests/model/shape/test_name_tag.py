"""Preferred-name contact resolution and protected name-tag region semantics."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest

from lowkey_artifact_builder.config import ConfigError, get_resolver, write_artifact_config
from lowkey_artifact_builder.model.models.shape.contact_fields import (
    contact_blocks,
    effective_fields,
    parse_vcard,
    preferred_name,
    qr_payload,
)
from lowkey_artifact_builder.model.models.shape.field_layout import (
    FieldBox,
    compose_name_tag_fields,
)
from lowkey_artifact_builder.model.models.shape.validation import VALIDATORS
from lowkey_artifact_builder.model.validation import validate_configuration
from tests.support.model_parameters import model_test_resolver


def test_name_tag_variant_is_a_decoration_only_rectangle(tmp_path: Path) -> None:
    write_artifact_config("card", {"model": "shape"}, project_root=tmp_path)
    resolver = get_resolver("card", realization="shape_name_tag", project_root=tmp_path)
    assert resolver("variant") == "name_tag"
    assert resolver("shape_geometry") == "rectangle"
    assert resolver("shape_width") == pytest.approx(86.36)
    assert resolver("shape_height") == pytest.approx(53.34)
    assert resolver("shape_svg_cut_contour") is False
    assert resolver("shape_svg_background_fills") is False
    assert resolver("shape_field_layout") == "name_tag"
    assert resolver("shape_name_tag_layout") == "auto"
    assert resolver("shape_name_tag_name_fraction") == pytest.approx(1 / 3)
    assert resolver("shape_qr_mode") == "custom"


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_preferred_name_import_override_and_formal_business_identity(version: str) -> None:
    imported = parse_vcard(
        f"BEGIN:VCARD\nVERSION:{version}\nFN:Robert Example\n"
        "N:Example;Robert;;;\nNICKNAME: ,Bob\\, Jr.,Rob\nEND:VCARD\n"
    )
    resolver = model_test_resolver(
        "shape",
        overrides={
            "shape_field_imported": imported,
            "shape_qr_mode": "vcard",
        },
    )
    fields = effective_fields(resolver)
    assert preferred_name(fields) == "Bob, Jr."
    assert contact_blocks(fields)["identity"] == ["Robert Example"]
    assert "FN:Robert Example\r\n" in qr_payload(resolver, fields)
    assert "NICKNAME:" not in qr_payload(resolver, fields)
    authored = resolver.with_values({"shape_field": {"preferred_name": "Rob"}}, provenance="test")
    assert preferred_name(effective_fields(authored)) == "Rob"
    suppressed = resolver.with_values({"shape_field": {"preferred_name": ""}}, provenance="test")
    assert preferred_name(effective_fields(suppressed)) == "Robert"


def test_preferred_name_only_is_not_a_generated_vcard_identity() -> None:
    resolver = model_test_resolver("shape", overrides={"shape_qr_mode": "vcard"})
    assert qr_payload(resolver, {"preferred_name": "Bob"}) == ""
    assert preferred_name({"formatted_name": "Robert Example"}) == "Robert Example"


@pytest.mark.parametrize(
    "overrides",
    [
        {"shape_field": {"preferred_name": 1}},
        {"shape_field": {}},
        {"shape_field": {"preferred_name": "Two\nLines"}},
        {"shape_name_tag_layout": "invalid"},
        {"shape_name_tag_name_fraction": 0},
        {"shape_name_tag_name_fraction": 1},
        {"shape_name_tag_name_fraction": True},
        {"shape_name_tag_min_glyph_height": 15},
        {"shape_name_tag_max_glyph_height": 0},
        {"shape_geometry": "circle"},
    ],
)
def test_invalid_name_tag_configuration_is_rejected(overrides: dict[str, object]) -> None:
    resolver = model_test_resolver(
        "shape",
        overrides={
            "shape_geometry": "rectangle",
            "shape_width": 86.36,
            "shape_height": 53.34,
            "shape_field_layout": "name_tag",
            "shape_field": {"preferred_name": "Bob"},
            **overrides,
        },
    )
    with pytest.raises(ConfigError):
        validate_configuration(resolver, validators=VALIDATORS)


def test_foreground_cannot_enter_the_protected_name_band(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="protected preferred-name region"):
        compose_name_tag_fields(
            tmp_path,
            name="Bob",
            blocks={},
            interior=FieldBox(-0.5, -0.3, 1.0, 0.6),
            obstacles=(FieldBox(0.1, -0.2, 0.2, 0.1),),
            shape_size=86.36,
            font_family="DejaVu Sans",
            font_size=3.0,
            min_font_size=1.5,
            margin=2.5,
            gap=2.0,
            name_fraction=1 / 3,
            glyph_heights=(8.0, 14.0),
        )
