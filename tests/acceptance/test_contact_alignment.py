"""Measured SVG contact alignment on business cards and name tags."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import math
from pathlib import Path

import pytest

from lowkey_artifact_builder.tools.inkscape import query_all

from .test_artwork_svg_manufacturing import configure
from .test_contact_presentation import (
    TOL,
    _bounds_union,
    _contact_ids,
    _logo_source,
    _pair_config,
    _root_product,
)

WIDTH = 86.36
HEIGHT = 53.34
INSET = 3.0 * (1.0 - 1.0 / math.sqrt(2.0))


@pytest.mark.slow
def test_independent_card_contact_and_logo_center_vertically(tmp_path: Path) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = _pair_config("vector", "shape.business_card")
    config["card"].update(
        {
            "shape_field_artwork_fit": "independent",
            "shape_artwork_height": 20.0,
            "shape_artwork_horizontal_align": "left",
            "shape_artwork_vertical_align": "middle",
            "shape_field_font_size": 3.2,
            "shape_field_gap": 3.0,
        }
    )
    config["middle"] = {
        **config["card"],
        "shape_field_vertical_align": "middle",
    }
    configure(tmp_path, source, dict(config))
    original, original_root = _root_product(tmp_path, "card")
    product, root = _root_product(tmp_path, "middle")
    before = query_all(original)
    after = query_all(product)
    baseline = _bounds_union([before[key] for key in _contact_ids(original_root)])
    contact = _bounds_union([after[key] for key in _contact_ids(root)])
    logo = after["artwork"]
    assert contact["y"] > baseline["y"] + TOL
    assert contact["y"] + contact["height"] / 2 == pytest.approx(HEIGHT / 2, abs=TOL)
    assert logo["y"] + logo["height"] / 2 == pytest.approx(HEIGHT / 2, abs=TOL)
    assert contact["x"] - (logo["x"] + logo["width"]) == pytest.approx(3, abs=TOL)
    for dimension in ("x", "width", "height"):
        assert contact[dimension] == pytest.approx(baseline[dimension], abs=TOL)
    for identifier in ("artwork", "cut-contour"):
        for dimension in ("x", "y", "width", "height"):
            assert after[identifier][dimension] == pytest.approx(
                before[identifier][dimension], abs=TOL
            )


@pytest.mark.slow
def test_name_tag_lower_block_alignment_preserves_upper_name(tmp_path: Path) -> None:
    source, _ = _logo_source(tmp_path, "vector")
    config = _pair_config("vector", "shape.name_tag")
    config["card"].update(
        {
            "shape_field_artwork_fit": "independent",
            "shape_field_font_size": 2.2,
            "shape_field_min_font_size": 1.5,
        }
    )
    config["bottom"] = {
        **config["card"],
        "shape_field_horizontal_align": "right",
        "shape_field_vertical_align": "bottom",
    }
    configure(tmp_path, source, dict(config))
    original, original_root = _root_product(tmp_path, "card")
    product, root = _root_product(tmp_path, "bottom")
    before = query_all(original)
    after = query_all(product)
    baseline = _bounds_union([before[key] for key in _contact_ids(original_root)])
    contact = _bounds_union([after[key] for key in _contact_ids(root)])
    assert contact["y"] > baseline["y"] + TOL
    assert contact["x"] > baseline["x"] + TOL
    assert contact["x"] + contact["width"] == pytest.approx(WIDTH - INSET - 2, abs=TOL)
    assert contact["y"] + contact["height"] == pytest.approx(HEIGHT - INSET - 2, abs=TOL)
    for dimension in ("width", "height"):
        assert contact[dimension] == pytest.approx(baseline[dimension], abs=TOL)
    for identifier in ("field-preferred-name", "artwork", "cut-contour"):
        for dimension in ("x", "y", "width", "height"):
            assert after[identifier][dimension] == pytest.approx(
                before[identifier][dimension], abs=TOL
            )
