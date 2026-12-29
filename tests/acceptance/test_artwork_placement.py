"""Physical SVG artwork sizes and alignment, without changing the blank."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import json
import math
from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.tools.inkscape import query_all

from .test_artwork_svg_manufacturing import ARTIFACT, configure, embedded_png
from .test_contact_presentation import (
    TOL,
    _assert_vertical_match,
    _bounds_union,
    _contact_ids,
    _logo_source,
    _pair_config,
    _root_product,
)

WIDTH = 86.36
HEIGHT = 53.34
INSET = 3.0 * (1.0 - 1.0 / math.sqrt(2.0))


def _configuration(
    representation: str, overrides: dict[str, object]
) -> dict[str, dict[str, object]]:
    return {
        "artwork_default": {
            "variant": "artwork.default",
            "artwork_representation": representation,
            "artwork_processing": "auto" if representation == "vector" else "none",
        },
        "card": {
            "variant": "shape.business_card",
            "shape_field_layout": "none",
            "shape_qr_mode": "custom",
            "shape_svg_cut_contour": True,
            **overrides,
        },
    }


@pytest.mark.slow
@pytest.mark.parametrize(
    ("representation", "horizontal", "vertical", "dimension", "value"),
    [
        ("vector", "left", "top", "height", 10.0),
        ("vector", "right", "bottom", "width", 20.0),
        ("raster", "center", "middle", "height", 10.0),
        ("hybrid", "left", "bottom", "width", 20.0),
    ],
)
def test_exact_dimensions_and_anchor(
    tmp_path: Path,
    representation: str,
    horizontal: str,
    vertical: str,
    dimension: str,
    value: float,
) -> None:
    source, png = _logo_source(tmp_path, representation)
    config = _configuration(
        representation,
        {
            f"shape_artwork_{dimension}": value,
            "shape_artwork_horizontal_align": horizontal,
            "shape_artwork_vertical_align": vertical,
        },
    )
    configure(tmp_path, source, dict(config))
    product, root = _root_product(tmp_path, "card")
    assert root.get("width") == f"{WIDTH:g}mm"
    assert root.get("height") == f"{HEIGHT:g}mm"
    measured = query_all(product)
    logo = measured["artwork"]
    assert logo["width"] == pytest.approx(20.0, abs=TOL)
    assert logo["height"] == pytest.approx(10.0, abs=TOL)
    expected_x = {
        "left": INSET,
        "center": (WIDTH - 20) / 2,
        "right": WIDTH - INSET - 20,
    }
    expected_y = {
        "top": INSET,
        "middle": (HEIGHT - 10) / 2,
        "bottom": HEIGHT - INSET - 10,
    }
    assert logo["x"] == pytest.approx(expected_x[horizontal], abs=TOL)
    assert logo["y"] == pytest.approx(expected_y[vertical], abs=TOL)
    assert root.find(".//*[@id='cut-contour']") is not None
    if png is not None:
        assert embedded_png(product) == png


@pytest.mark.slow
def test_offsets_follow_alignment_even_with_relative_scale(tmp_path: Path) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = _configuration(
        "vector",
        {
            "shape_artwork_scale": 0.5,
            "shape_artwork_horizontal_align": "left",
            "shape_artwork_vertical_align": "top",
            "shape_artwork_offset_x": 2.0,
            "shape_artwork_offset_y": -3.0,
        },
    )
    configure(tmp_path, source, dict(config))
    product, _ = _root_product(tmp_path, "card")
    logo = query_all(product)["artwork"]
    expected_width = min(WIDTH - 2 * INSET, 2 * (HEIGHT - 2 * INSET)) * 0.5
    assert logo["width"] == pytest.approx(expected_width, abs=TOL)
    assert logo["height"] == pytest.approx(expected_width / 2, abs=TOL)
    assert logo["x"] == pytest.approx(INSET + 2, abs=TOL)
    assert logo["y"] == pytest.approx(INSET + 3, abs=TOL)


@pytest.mark.slow
@pytest.mark.parametrize("representation", ["raster", "hybrid"])
def test_exact_occupied_size_excludes_padding(tmp_path: Path, representation: str) -> None:
    source, png = _logo_source(tmp_path, representation, padded=True)
    config = _configuration(
        representation,
        {"shape_artwork_fit_mode": "occupied", "shape_artwork_height": 10.0},
    )
    configure(tmp_path, source, dict(config))
    product, _ = _root_product(tmp_path, "card")
    manifest = json.loads((product.parent / "products.json").read_text(encoding="utf-8"))
    occupied = manifest["artwork"]["occupied_bounds"]
    assert float(occupied["height"]) * WIDTH == pytest.approx(10, abs=TOL)
    assert float(occupied["width"]) * WIDTH == pytest.approx(20, abs=TOL)
    # Padded page itself is taller; bytes are unchanged because it fits the viewport.
    logo = query_all(product)["artwork"]
    assert logo["height"] == pytest.approx(15, abs=TOL)
    assert embedded_png(product) == png


@pytest.mark.slow
@pytest.mark.parametrize("representation", ["vector", "raster", "hybrid"])
def test_exact_dimensions_on_circular_stock(tmp_path: Path, representation: str) -> None:
    source, _ = _logo_source(tmp_path, representation)
    config = _configuration(representation, {"variant": "shape.coin", "shape_artwork_width": 20.0})
    configure(tmp_path, source, dict(config))
    product, root = _root_product(tmp_path, "card")
    logo = query_all(product)["artwork"]
    assert root.get("width") == "89mm"
    assert root.get("height") == "89mm"
    assert logo["width"] == pytest.approx(20, abs=TOL)
    assert logo["height"] == pytest.approx(10, abs=TOL)
    assert logo["x"] + logo["width"] / 2 == pytest.approx(44.5, abs=TOL)
    assert logo["y"] + logo["height"] / 2 == pytest.approx(44.5, abs=TOL)


@pytest.mark.slow
@pytest.mark.parametrize(
    ("dimension", "value", "vertical"),
    [("height", 20.0, "top"), ("width", 40.0, "bottom")],
)
def test_matched_exact_size_and_pair_anchor(
    tmp_path: Path, dimension: str, value: float, vertical: str
) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = _pair_config("vector", "shape.business_card")
    config["card"].update(
        {
            f"shape_artwork_{dimension}": value,
            "shape_artwork_horizontal_align": "left",
            "shape_artwork_vertical_align": vertical,
            "shape_field_min_font_size": 1.0,
        }
    )
    configure(tmp_path, source, dict(config))
    product, root = _root_product(tmp_path, "card")
    boxes = query_all(product)
    logo = boxes["artwork"]
    text = _bounds_union([boxes[key] for key in _contact_ids(root)])
    _assert_vertical_match(logo, text)
    assert logo["height"] == pytest.approx(20, abs=TOL)
    assert logo["width"] == pytest.approx(40, abs=TOL)
    assert logo["x"] == pytest.approx(INSET + 2, abs=TOL)
    expected_y = INSET + 2 if vertical == "top" else HEIGHT - INSET - 2 - 20
    assert logo["y"] == pytest.approx(expected_y, abs=TOL)


@pytest.mark.slow
@pytest.mark.parametrize("matched", [False, True])
def test_infeasible_exact_dimension_is_rejected(
    tmp_path: Path, matched: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = (
        _pair_config("vector", "shape.business_card") if matched else _configuration("vector", {})
    )
    config["card"]["shape_artwork_height"] = 100.0
    configure(tmp_path, source, dict(config))
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["build", ARTIFACT, "--realization=card", "--product=svg"])
    assert result.exit_code != 0
    assert "exceeds" in result.output.lower()


@pytest.mark.slow
def test_exact_size_in_name_tag_lower_band_leaves_name_unchanged(tmp_path: Path) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = _pair_config("vector", "shape.name_tag")
    original = config["card"]
    original["shape_field_min_font_size"] = 1.0
    config["exact"] = {
        **original,
        "shape_artwork_height": 16.0,
        "shape_artwork_vertical_align": "bottom",
    }
    configure(tmp_path, source, dict(config))
    baseline, _ = _root_product(tmp_path, "card")
    product, root = _root_product(tmp_path, "exact")
    before = query_all(baseline)
    after = query_all(product)
    logo = after["artwork"]
    _assert_vertical_match(logo, _bounds_union([after[key] for key in _contact_ids(root)]))
    assert logo["height"] == pytest.approx(16.0, abs=TOL)
    assert logo["y"] + logo["height"] == pytest.approx(HEIGHT - INSET - 2, abs=TOL)
    for identifier in ("field-preferred-name", "cut-contour"):
        for dimension in ("x", "y", "width", "height"):
            assert after[identifier][dimension] == pytest.approx(
                before[identifier][dimension], abs=TOL
            )


@pytest.mark.slow
def test_exact_size_allows_explicit_clipping_not_rescaling(tmp_path: Path) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = _configuration(
        "vector",
        {
            "shape_artwork_width": 100.0,
            "shape_artwork_boundary_policy": "clip",
            "shape_artwork_clip_region": "artwork",
        },
    )
    configure(tmp_path, source, dict(config))
    product, root = _root_product(tmp_path, "card")
    logo = query_all(product)["artwork"]
    # A width of 100 mm implies a 50 mm tall logo before clipping. The
    # side edges cross the stock; central vertical extent must not shrink.
    assert logo["height"] == pytest.approx(50.0, abs=TOL)
    assert logo["width"] < 100
    assert root.get("width") == f"{WIDTH:g}mm"
    assert root.find(".//*[@id='cut-contour']") is not None
