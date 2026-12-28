"""Ordered and styled contact outlines and coordinated occupied-height SVG fitting."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import base64
import json
import math
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from click.testing import CliRunner
from PIL import Image, ImageDraw

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config import write_artifact_config
from lowkey_artifact_builder.engine import (
    create_product_dependency_fingerprint_resolver,
    create_required_fingerprints,
)
from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.formats.xs_svg import read_svg_displays
from lowkey_artifact_builder.tools.inkscape import query_all

from .test_artwork_svg_manufacturing import (
    ARTIFACT,
    NS,
    assert_planar_only,
    configure,
    embedded_png,
    svg_plan,
    svg_target,
)

# Physical SVG measurement tolerance (mm), not renderer pixel equality.
TOL = 0.04

ORDER = ["identity", "title", "mobile", "email", "website", "organization"]
CONTACT: dict[str, object] = {
    "preferred_name": "Sam",
    "formatted_name": "Sam Example",
    "organization": ["Example Studio"],
    "title": "Designer",
    "mobile": ["+15550123456"],
    "email": ["sam@example.test"],
    "website": ["https://example.test"],
}
STYLES: dict[str, object] = {
    "identity": {"weight": "bold", "size_scale": 1.3},
    "organization": {"weight": "bold", "size_scale": 1.3},
}


def _root_product(tmp_path: Path, realization: str) -> tuple[Path, ET.Element]:
    plan = svg_plan(tmp_path, realization)
    assert_planar_only(plan)
    _, product = svg_target(plan)
    execute_dependency_build(plan)
    root = ET.parse(product).getroot()
    assert root.find(f".//{NS}text") is None
    return product, root


def _contact_ids(root: ET.Element) -> list[str]:
    return [
        identifier
        for child in root
        if (identifier := child.get("id", "")).startswith("field-")
        and identifier != "field-preferred-name"
    ]


def _bounds_union(boxes: list[dict[str, float]]) -> dict[str, float]:
    x = min(b["x"] for b in boxes)
    y = min(b["y"] for b in boxes)
    right = max(b["x"] + b["width"] for b in boxes)
    bottom = max(b["y"] + b["height"] for b in boxes)
    return {"x": x, "y": y, "width": right - x, "height": bottom - y}


def _assert_vertical_match(logo: dict[str, float], text: dict[str, float]) -> None:
    assert logo["height"] == pytest.approx(text["height"], abs=TOL)
    assert logo["y"] == pytest.approx(text["y"], abs=TOL)
    assert logo["y"] + logo["height"] == pytest.approx(text["y"] + text["height"], abs=TOL)


@pytest.mark.slow
@pytest.mark.parametrize("variant", ["shape.business_card", "shape.name_tag"])
def test_order_and_style_control_actual_svg_contact_groups(tmp_path: Path, variant: str) -> None:
    # The same literal text in different semantic fields measures typography
    # without accidentally comparing different glyphs' ascenders/descenders.
    fields: dict[str, object] = {
        "preferred_name": "Sam",
        "given_name": "Sample",
        "family_name": "Studio",
        "organization": ["Sample Studio"],
        "title": "Sample Studio",
        "mobile": ["+15550123456"],
        "email": ["a@example.test", "b@example.test"],
        "website": ["https://example.test"],
        "role": "Hidden role",
    }
    order = ["identity", "title", "fax", "email", "website", "organization"]
    write_artifact_config(
        ARTIFACT,
        {
            "realizations": {
                "card": {
                    "variant": variant,
                    "shape_field": fields,
                    "shape_qr_mode": "custom",
                    "shape_field_order": order,
                    "shape_field_styles": {
                        **STYLES,
                        "title": {"weight": "bold", "size_scale": 1.0},
                    },
                }
            }
        },
        project_root=tmp_path,
    )
    product, root = _root_product(tmp_path, "card")
    # Missing FAX and unlisted mobile/role must not manufacture geometry.
    ids = ["field-identity", "field-title", "field-email", "field-website", "field-organization"]
    assert _contact_ids(root) == ids
    boxes = query_all(product)
    for upper, lower in zip(ids, ids[1:], strict=False):
        assert boxes[upper]["y"] + boxes[upper]["height"] < boxes[lower]["y"]
    identity, title, organization = (boxes[key] for key in (ids[0], ids[1], ids[-1]))
    assert identity["height"] == pytest.approx(organization["height"], abs=TOL)
    assert identity["width"] == pytest.approx(organization["width"], abs=TOL)
    assert identity["height"] == pytest.approx(title["height"] * 1.3, abs=TOL)
    assert identity["width"] == pytest.approx(title["width"] * 1.3, abs=TOL)
    # The email's two separate lines occupy a taller block than the one-line title.
    assert boxes["field-email"]["height"] > title["height"]
    if variant == "shape.name_tag":
        name = boxes["field-preferred-name"]
        assert name["y"] + name["height"] < identity["y"]


@pytest.mark.slow
def test_style_only_uses_default_field_sequence_and_explicit_normal_weight(tmp_path: Path) -> None:
    # Same glyphs at the same em, explicitly normal in both fields.
    write_artifact_config(
        ARTIFACT,
        {
            "realizations": {
                "card": {
                    "variant": "shape.business_card",
                    "shape_qr_mode": "custom",
                    "shape_field": {
                        "formatted_name": "Sample Studio",
                        "organization": ["Sample Studio"],
                        "title": "Sample Studio",
                    },
                    "shape_field_styles": {
                        "identity": {"weight": "normal", "size_scale": 1.0},
                        "organization": {"weight": "bold", "size_scale": 1.0},
                    },
                }
            }
        },
        project_root=tmp_path,
    )
    product, root = _root_product(tmp_path, "card")
    assert _contact_ids(root) == ["field-identity", "field-organization", "field-title"]
    boxes = query_all(product)
    assert boxes["field-identity"]["width"] == pytest.approx(boxes["field-title"]["width"], abs=TOL)
    assert boxes["field-identity"]["height"] == pytest.approx(
        boxes["field-title"]["height"], abs=TOL
    )
    # The existing DejaVu Sans bold outlines of this string are measurably wider.
    assert boxes["field-organization"]["width"] > boxes["field-title"]["width"] + TOL


@pytest.mark.slow
def test_default_presentation_retains_legacy_group_ids(tmp_path: Path) -> None:
    write_artifact_config(
        ARTIFACT,
        {
            "realizations": {
                "card": {
                    "variant": "shape.business_card",
                    "shape_field": CONTACT,
                    "shape_qr_mode": "custom",
                }
            }
        },
        project_root=tmp_path,
    )
    _, root = _root_product(tmp_path, "card")
    assert _contact_ids(root) == [
        "field-identity",
        "field-organization",
        "field-telephone",
        "field-electronic",
    ]


def _logo_source(
    root: Path, representation: str, *, padded: bool = False
) -> tuple[Path, bytes | None]:
    if representation == "vector":
        path = root / "logo.svg"
        path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="60" height="30" '
            'viewBox="0 0 60 30"><path fill="#145078" d="M0 0 H60 V30 H0 Z"/></svg>',
            encoding="utf-8",
        )
        return path, None
    buffer = BytesIO()
    background = (0, 0, 0, 0) if padded else (20, 80, 120, 255)
    with Image.new("RGBA", (60, 30), background) as image:
        if padded:
            # Opaque support W=40, H=20, with transparent 10/5 px page margins.
            ImageDraw.Draw(image).rectangle((10, 5, 49, 24), fill=(20, 80, 120, 255))
        image.save(buffer, format="PNG")
    png = buffer.getvalue()
    if representation == "raster":
        path = root / "logo.png"
        path.write_bytes(png)
    else:
        path = root / "logo.svg"
        encoded = base64.b64encode(png).decode("ascii")
        path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="60" height="30" '
            'viewBox="0 0 60 30">'
            f'<image id="bitmap" x="0" y="0" width="60" height="30" '
            f'href="data:image/png;base64,{encoded}"/>'
            '<path id="foreground" fill="#ffffff" d="M15 8 H20 V15 H15 Z"/>'
            "</svg>",
            encoding="utf-8",
        )
    return path, png


def _pair_config(
    representation: str, variant: str, *, qr: bool = False, portrait: bool = False
) -> dict[str, dict[str, object]]:
    # Keep the encoded website without printing a redundant long URL in QR cases.
    order = ["identity", "title", "organization"] if qr else ORDER
    shape: dict[str, object] = {
        "variant": variant,
        "shape_field": CONTACT,
        "shape_field_order": order,
        "shape_field_styles": STYLES,
        "shape_field_artwork_fit": "matched-height",
        "shape_field_font_size": 4.0,
        "shape_field_min_font_size": 1.5,
        "shape_field_margin": 2.0,
        "shape_field_gap": 1.5,
        "shape_svg_cut_contour": True,
        "shape_qr_mode": "website" if qr else "custom",
        "shape_qr_size": 22.0,
    }
    if variant == "shape.name_tag":
        shape["shape_name_tag_layout"] = "logo-contact-qr" if qr else "logo-contact"
    if portrait:
        shape.update({"shape_width": 53.34, "shape_height": 86.36})
    return {
        "artwork_default": {
            "variant": "artwork.default",
            "artwork_representation": representation,
            "artwork_processing": "auto" if representation == "vector" else "none",
        },
        "card": shape,
    }


@pytest.mark.slow
@pytest.mark.parametrize(
    ("representation", "variant", "qr", "portrait"),
    [
        ("vector", "shape.business_card", False, False),
        ("vector", "shape.name_tag", False, True),
        ("vector", "shape.name_tag", True, False),
        ("raster", "shape.name_tag", False, False),
        ("hybrid", "shape.name_tag", True, False),
    ],
)
def test_matched_pair_aligns_occupied_svg_and_preserves_other_geometry(
    tmp_path: Path,
    representation: str,
    variant: str,
    qr: bool,
    portrait: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source, png = _logo_source(tmp_path, representation)
    config = _pair_config(representation, variant, qr=qr, portrait=portrait)
    configure(tmp_path, source, dict(config))
    product, root = _root_product(tmp_path, "card")
    width, height = (53.34, 86.36) if portrait else (86.36, 53.34)
    assert root.get("width") == f"{width:g}mm"
    assert root.get("height") == f"{height:g}mm"
    assert root.find(".//*[@id='cut-contour']") is not None
    assert root.find(".//*[@id='artwork-region-fill']") is None
    assert root.find(f".//{NS}mask") is None
    ids = _contact_ids(root)
    assert ids == [
        f"field-{field}" for field in (["identity", "title", "organization"] if qr else ORDER)
    ]
    identifiers = [element.get("id") for element in root.iter() if element.get("id")]
    assert len(identifiers) == len(set(identifiers))
    boxes = query_all(product)
    logo = boxes["artwork"]
    text = _bounds_union([boxes[key] for key in ids])
    _assert_vertical_match(logo, text)
    assert logo["width"] / logo["height"] == pytest.approx(2.0, abs=0.02)
    assert text["x"] - (logo["x"] + logo["width"]) == pytest.approx(1.5, abs=TOL)
    assert logo["x"] >= 2.0 - TOL
    assert text["x"] + text["width"] <= width - 2.0 + TOL
    assert logo["y"] >= 2.0 - TOL
    assert logo["y"] + logo["height"] <= height - 2.0 + TOL
    if variant == "shape.name_tag":
        name = boxes["field-preferred-name"]
        assert name["y"] + name["height"] < logo["y"]
        assert name["height"] >= 8.0 - TOL
    if qr:
        qr_box = boxes["qr-light"]
        assert qr_box["width"] == pytest.approx(22.0, abs=TOL)
        assert qr_box["height"] == pytest.approx(22.0, abs=TOL)
        assert text["x"] + text["width"] <= qr_box["x"] - 1.5 + TOL
    else:
        assert root.find(".//*[@id='qr-light']") is None
    displays = read_svg_displays(product, "Matched card")
    assert displays.displays
    if png is not None:
        assert embedded_png(product) == png
        assert any(display["type"] == "BITMAP" for display in displays.displays)
    if representation == "hybrid":
        monkeypatch.chdir(tmp_path)
        result = CliRunner().invoke(
            cli, ["xs", "--device", "x1", "--output", "matched.xs", f"Matched={ARTIFACT}:card"]
        )
        assert result.exit_code == 0, (result.output, result.exception)
        with ZipFile(tmp_path / "matched.xs") as archive:
            assert archive.testzip() is None
            project = json.loads(archive.read("project.json"))
            cid = project["activeCanvasId"]
            native = json.loads(archive.read(f"canvases/{cid}/displays-0.json"))["displays"]
            bitmaps = [display for display in native if display["type"] == "BITMAP"]
            assert len(bitmaps) == 1
            assert archive.read(bitmaps[0]["resourcePath"]) == png
            assert len(native) > 1


@pytest.mark.slow
@pytest.mark.parametrize("representation", ["raster", "hybrid"])
def test_matched_fit_uses_nontransparent_support_not_padded_page(
    tmp_path: Path, representation: str
) -> None:
    source, png = _logo_source(tmp_path, representation, padded=True)
    config = _pair_config(representation, "shape.name_tag")
    # Isolate occupied fitting from the established transparent-only viewport
    # crop: the complete padded bitmap must fit on this larger test blank.
    config["card"].update({"shape_width": 180.0, "shape_height": 100.0})
    configure(tmp_path, source, dict(config))
    product, root = _root_product(tmp_path, "card")
    boxes = query_all(product)
    text = _bounds_union([boxes[key] for key in _contact_ids(root)])
    # Compose's established occupied_bounds are registered, origin-centered
    # units; SVG output is physical mm from its upper-left corner.
    manifest = json.loads((product.parent / "products.json").read_text(encoding="utf-8"))
    occupied = manifest["artwork"]["occupied_bounds"]
    physical_logo = {
        "x": float(occupied["x"]) * 180.0 + 180.0 / 2,
        "y": float(occupied["y"]) * 180.0 + 100.0 / 2,
        "width": float(occupied["width"]) * 180.0,
        "height": float(occupied["height"]) * 180.0,
    }
    _assert_vertical_match(physical_logo, text)
    assert physical_logo["width"] / physical_logo["height"] == pytest.approx(2.0, abs=0.02)
    assert embedded_png(product) == png
    # A matched occupied height may not be achieved simply by making the
    # entire transparent page the same height as the contact text.
    displays = read_svg_displays(product, "Padded pair")
    bitmap = next(display for display in displays.displays if display["type"] == "BITMAP")
    assert bitmap["height"] == pytest.approx(text["height"] * 1.5, abs=TOL)


@pytest.mark.slow
def test_matched_mode_leaves_name_cut_and_structure_invariant(tmp_path: Path) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = _pair_config("vector", "shape.name_tag")
    # A second Realization uses identical contact data/styles and nominal stock.
    original = config["card"]
    config["independent"] = {**original, "shape_field_artwork_fit": "independent"}
    configure(tmp_path, source, dict(config))
    independent, _ = _root_product(tmp_path, "independent")
    matched, _ = _root_product(tmp_path, "card")
    first = query_all(independent)
    second = query_all(matched)
    for identifier in ("field-preferred-name", "cut-contour"):
        for dimension in ("x", "y", "width", "height"):
            assert second[identifier][dimension] == pytest.approx(
                first[identifier][dimension], abs=TOL
            )


@pytest.mark.slow
def test_matched_fit_reports_minimum_readability_instead_of_distortion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = _pair_config("vector", "shape.business_card")
    card = config["card"]
    card.update(
        {
            "shape_width": 35.0,
            "shape_height": 20.0,
            "shape_field_font_size": 4.0,
            "shape_field_min_font_size": 4.0,
        }
    )
    configure(tmp_path, source, dict(config))
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["build", ARTIFACT, "--realization=card", "--product=svg"])
    assert result.exit_code != 0
    assert "minimum" in result.output.lower() or "min_font_size" in result.output.lower()
    assert "font" in result.output.lower()


def test_matched_fit_policy_is_a_compose_fingerprint_not_a_structure_parameter(
    tmp_path: Path,
) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = _pair_config("vector", "shape.business_card")
    card = config["card"]
    card["shape_field_artwork_fit"] = "independent"
    configure(tmp_path, source, dict(config))
    producer_before = svg_plan(tmp_path, "artwork_default")
    before = create_required_fingerprints(
        svg_plan(tmp_path, "card"),
        product_dependency_fingerprint=create_product_dependency_fingerprint_resolver(
            producer_before
        ),
    )
    artwork_before = create_required_fingerprints(producer_before)
    card["shape_field_artwork_fit"] = "matched-height"
    configure(tmp_path, source, dict(config))
    producer_after = svg_plan(tmp_path, "artwork_default")
    after = create_required_fingerprints(
        svg_plan(tmp_path, "card"),
        product_dependency_fingerprint=create_product_dependency_fingerprint_resolver(
            producer_after
        ),
    )
    artwork_after = create_required_fingerprints(producer_after)
    assert before["structure"].value == after["structure"].value
    assert before["compose"].value != after["compose"].value
    assert {key: val.value for key, val in artwork_before.items()} == {
        key: val.value for key, val in artwork_after.items()
    }


@pytest.mark.slow
@pytest.mark.parametrize("missing", ["artwork", "contact"])
def test_matched_pair_rejects_missing_participant(
    tmp_path: Path, missing: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _pair_config("vector", "shape.business_card")
    if missing == "artwork":
        write_artifact_config(
            ARTIFACT, {"realizations": {"card": config["card"]}}, project_root=tmp_path
        )
    else:
        source, _ = _logo_source(tmp_path, "vector")
        # The contact data is still present; only its visible selection is empty.
        config["card"]["shape_field_order"] = ["fax"]
        configure(tmp_path, source, dict(config))
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["build", ARTIFACT, "--realization=card", "--product=svg"])
    assert result.exit_code != 0
    message = result.output.lower()
    assert "matched" in message
    assert missing in message
    assert "requires" in message or "missing" in message


@pytest.mark.slow
def test_matched_square_logo_uses_largest_feasible_common_height(tmp_path: Path) -> None:
    source = tmp_path / "square.svg"
    source.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" '
        'viewBox="0 0 40 40"><path fill="#145078" d="M0 0 H40 V40 H0 Z"/></svg>',
        encoding="utf-8",
    )
    config = _pair_config("vector", "shape.business_card")
    # Measure nominal text on a generously sized source-less card, using
    # exactly the same field order and typography as the matched stock.
    nominal = tmp_path / "nominal"
    nominal.mkdir()
    text_config = {
        **config["card"],
        "shape_width": 250.0,
        "shape_height": 150.0,
        "shape_field_artwork_fit": "independent",
    }
    write_artifact_config(
        ARTIFACT, {"realizations": {"card": text_config}}, project_root=nominal
    )
    nominal_path, nominal_root = _root_product(nominal, "card")
    nominal_boxes = query_all(nominal_path)
    nominal_text = _bounds_union([nominal_boxes[key] for key in _contact_ids(nominal_root)])

    matched_root = tmp_path / "matched"
    matched_root.mkdir()
    source = source.replace(matched_root / source.name)
    configure(matched_root, source, dict(config))
    product, root = _root_product(matched_root, "card")
    boxes = query_all(product)
    logo = boxes["artwork"]
    text = _bounds_union([boxes[key] for key in _contact_ids(root)])
    _assert_vertical_match(logo, text)

    # Conservative rectangle inset for the stock's 3 mm circular corners,
    # followed by the explicit 2 mm field margin.
    inset = 3.0 * (1.0 - 1.0 / math.sqrt(2.0)) + 2.0
    usable_width = 86.36 - 2 * inset
    usable_height = 53.34 - 2 * inset
    text_ratio = nominal_text["width"] / nominal_text["height"]
    expected = min(
        nominal_text["height"], usable_height, (usable_width - 1.5) / (1 + text_ratio)
    )
    assert logo["width"] == pytest.approx(logo["height"], abs=TOL)
    assert logo["height"] == pytest.approx(expected, abs=TOL)
    pair_right = text["x"] + text["width"]
    assert (logo["x"] + pair_right) / 2 == pytest.approx(86.36 / 2, abs=TOL)
    assert logo["y"] + logo["height"] / 2 == pytest.approx(53.34 / 2, abs=TOL)
