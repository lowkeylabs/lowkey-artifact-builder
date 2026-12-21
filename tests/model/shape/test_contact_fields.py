"""Contact fields, vCard interchange, and rectangular contact placement."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest

from lowkey_artifact_builder.application.configuration import render_model_parameter_reference
from lowkey_artifact_builder.config import ConfigError, get_resolver, write_artifact_config
from lowkey_artifact_builder.engine import create_build_plans, create_required_fingerprints
from lowkey_artifact_builder.model.models.shape.contact_fields import (
    contact_blocks,
    effective_fields,
    parse_vcard,
    qr_payload,
    read_vcard,
    serialize_vcard,
)
from lowkey_artifact_builder.model.models.shape.field_layout import FieldBox, fit_field_box
from lowkey_artifact_builder.model.models.shape.validation import VALIDATORS
from lowkey_artifact_builder.model.specs import ProductRef
from lowkey_artifact_builder.model.validation import validate_configuration
from tests.support.model_parameters import model_test_resolver

CARD = (
    "BEGIN:VCARD\r\nVERSION:4.0\r\nFN:Zoë Example\r\n"
    "N:Example;Zoë;;;\r\nORG:Example\\; Studio;Design\r\n"
    "TITLE:Designer\r\nitem1.TEL;TYPE=work:tel:+15551234567\r\n"
    "TEL;VALUE=text:555-7654\r\nEMAIL:zoe@example.test\r\n"
    "URL:https://example.test/\r\n portfolio\r\n"
    "ADR:;;123 Main St;Richmond;VA;23220;USA\r\n"
    "X-SOCIALPROFILE:https://example.test/social\r\n"
    "PHOTO:https://example.test/photo.png\r\nNOTE:private\r\nEND:VCARD\r\n"
)


def test_business_card_variant_uses_measured_decoration_defaults(tmp_path: Path) -> None:
    write_artifact_config("card", {"model": "shape"}, project_root=tmp_path)
    resolver = get_resolver("card", realization="shape_business_card", project_root=tmp_path)
    assert resolver("variant") == "business_card"
    assert resolver("shape_geometry") == "rectangle"
    assert resolver("shape_width") == pytest.approx(86.36)
    assert resolver("shape_height") == pytest.approx(53.34)
    assert resolver("shape_corner_radius") == pytest.approx(3.0)
    assert resolver("shape_svg_cut_contour") is False
    assert resolver("shape_svg_background_fills") is False
    assert resolver("shape_field_layout") == "contact"
    assert resolver("shape_qr_mode") == "vcard"
    assert resolver.source("shape_width") == "variant 'business_card'"
    portrait = resolver.with_values(
        {"shape_width": 53.34, "shape_height": 86.36, "shape_svg_cut_contour": True},
        provenance="test",
    )
    assert portrait("shape_width") == pytest.approx(53.34)
    assert portrait("shape_svg_cut_contour") is True


@pytest.mark.parametrize("extension", [".vcf", ".vcard"])
def test_vcard_intake_unfolds_and_preserves_repeated_fields(tmp_path: Path, extension: str) -> None:
    path = tmp_path / f"contact{extension}"
    path.write_bytes(CARD.encode("utf-8"))
    fields = read_vcard(path)
    assert fields["formatted_name"] == "Zoë Example"
    assert fields["organization"] == ["Example; Studio", "Design"]
    assert fields["telephone"] == ["+15551234567", "555-7654"]
    assert fields["website"] == ["https://example.test/portfolio"]
    assert fields["address"] == [["", "", "123 Main St", "Richmond", "VA", "23220", "USA"]]
    assert fields["photograph"] == "https://example.test/photo.png"
    assert "note" not in fields
    assert path.read_bytes() == CARD.encode("utf-8")


def test_vcard_3_and_escaped_text() -> None:
    fields = parse_vcard(
        "BEGIN:VCARD\nVERSION:3.0\nFN:Example\\, Jane\nN:Example;Jane;;;\nORG:A\\;B\nEND:VCARD\n"
    )
    assert fields["formatted_name"] == "Example, Jane"
    assert fields["organization"] == ["A;B"]


@pytest.mark.parametrize(
    "text",
    [
        CARD + CARD,
        CARD.replace("4.0", "2.1"),
        CARD.replace("END:VCARD", ""),
        CARD.replace("FN:", "FN;ENCODING=QUOTED-PRINTABLE:"),
    ],
)
def test_invalid_vcard_is_rejected(text: str) -> None:
    with pytest.raises(ValueError):
        parse_vcard(text)


def test_explicit_toml_fields_override_import_and_drive_both_text_and_qr() -> None:
    resolver = model_test_resolver(
        "shape",
        overrides={
            "shape_field_imported": parse_vcard(CARD),
            "shape_field": {
                "formatted_name": "Jane Custom",
                "telephone": [],
                "email": ["custom@example.test"],
            },
            "shape_qr_mode": "vcard",
        },
    )
    fields = effective_fields(resolver)
    blocks = contact_blocks(fields)
    assert blocks["identity"] == ["Jane Custom"]
    assert "telephone" not in blocks
    assert "custom@example.test" in blocks["electronic"]
    payload = qr_payload(resolver, fields)
    assert payload.startswith("BEGIN:VCARD\r\nVERSION:4.0\r\n")
    assert "FN:Jane Custom\r\n" in payload
    assert "EMAIL:custom@example.test\r\n" in payload
    assert "TEL;" not in payload
    assert "PHOTO:" not in payload
    assert "private" not in payload
    assert parse_vcard(payload)["organization"] == ["Example; Studio", "Design"]


def test_qr_modes_and_explicit_payload_precedence() -> None:
    fields = parse_vcard(CARD)
    resolver = model_test_resolver("shape", overrides={"shape_qr_mode": "website"})
    assert qr_payload(resolver, fields) == "https://example.test/portfolio"
    explicit = resolver.with_values({"shape_qr_payload": "custom text"}, provenance="test")
    assert qr_payload(explicit, fields) == "custom text"
    custom = resolver.with_values({"shape_qr_mode": "custom"}, provenance="test")
    assert qr_payload(custom, fields) == ""
    vcard = resolver.with_values({"shape_qr_mode": "vcard"}, provenance="test")
    assert qr_payload(vcard, {}) == ""
    assert qr_payload(vcard, {"custom": ["Thank you"]}) == ""


def test_vcard_folding_is_utf8_octet_safe() -> None:
    name = "É" * 70
    payload = serialize_vcard({"formatted_name": name})
    assert all(len(line.encode("utf-8")) <= 75 for line in payload.splitlines())
    assert parse_vcard(payload)["formatted_name"] == name


def test_field_fit_reserves_qr_and_artwork_without_stretching() -> None:
    interior = FieldBox(-0.45, -0.25, 0.9, 0.5)
    qr = FieldBox(0.15, -0.15, 0.3, 0.3)
    artwork = FieldBox(-0.45, -0.25, 0.15, 0.15)
    box, factor = fit_field_box(
        interior, (qr, artwork), width_mm=45, height_mm=20, shape_size=86.36
    )
    assert not box.overlaps(qr)
    assert not box.overlaps(artwork)
    assert 0 < factor <= 1
    assert 45 * factor / 86.36 <= box.width + 1e-9
    assert 20 * factor / 86.36 <= box.height + 1e-9
    with pytest.raises(ValueError, match="No free rectangle"):
        fit_field_box(interior, (interior,), width_mm=45, height_mm=20, shape_size=86.36)


def test_contact_field_reference_is_inactive_and_discoverable() -> None:
    reference = render_model_parameter_reference()
    assert "# shape_field = {}" in reference
    assert "# shape_field_imported = {}" in reference
    assert "# | Identity: formatted_name" in reference
    assert "# | Populated by artifact config --vcard" in reference
    assert all(not line or line.startswith("#") for line in reference.splitlines())


@pytest.mark.parametrize(
    ("parameter", "value"),
    [
        ("shape_field", {"unknown": "value"}),
        ("shape_field", {"telephone": "not an array"}),
        ("shape_field", {"address": [["not seven parts"]]}),
        ("shape_field_font_size", 0),
        ("shape_field_min_font_size", 5),
        ("shape_field_gap", -1),
        ("shape_qr_mode", "unsupported"),
    ],
)
def test_invalid_contact_configuration_is_rejected(parameter: str, value: object) -> None:
    resolver = model_test_resolver(
        "shape",
        overrides={
            "shape_geometry": "rectangle",
            "shape_width": 86.36,
            "shape_height": 53.34,
            "shape_field_layout": "contact",
            parameter: value,
        },
    )
    with pytest.raises(ConfigError):
        validate_configuration(resolver, validators=VALIDATORS)


def test_contact_changes_invalidate_compose_not_structure(tmp_path: Path) -> None:
    def fingerprints(name: str) -> dict[str, str]:
        write_artifact_config(
            "card",
            {
                "model": "shape",
                "shape_field_imported": {
                    "formatted_name": name,
                },
            },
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
        return {key: value.value for key, value in create_required_fingerprints(plans[0]).items()}

    first = fingerprints("First Name")
    second = fingerprints("Second Name")
    assert first["structure"] == second["structure"]
    assert first["compose"] != second["compose"]


def test_mobile_and_fax_are_distinct_semantic_fields() -> None:
    fields = parse_vcard(
        "BEGIN:VCARD\nVERSION:4.0\nFN:Jane Example\n"
        "TEL;TYPE=work,cell:tel:+15551234567\n"
        "TEL;TYPE=fax:tel:+15557654321\nEND:VCARD\n"
    )
    assert fields["mobile"] == ["+15551234567"]
    assert fields["fax"] == ["+15557654321"]
    assert contact_blocks(fields)["telephone"] == ["Mobile: +15551234567", "Fax: +15557654321"]
    assert parse_vcard(serialize_vcard(fields)) == fields
