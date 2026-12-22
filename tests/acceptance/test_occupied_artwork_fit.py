"""Opt-in Artwork fitting preserves the registered PNG and vector page."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import json
import math
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.engine.stage import StageExecutionError
from lowkey_artifact_builder.formats.xs_svg import read_svg_displays

from .test_artwork_svg_manufacturing import (
    assert_planar_only,
    configure,
    embedded_png,
    svg_plan,
    svg_target,
)


def _source(root: Path, representation: str, *, empty: bool = False) -> tuple[Path, bytes]:
    buffer = BytesIO()
    with Image.new("RGBA", (160, 160), (0, 0, 0, 0)) as image:
        if not empty:
            draw = ImageDraw.Draw(image)
            draw.ellipse((0, 0, 159, 159), fill=(232, 181, 74, 255))
            draw.ellipse((60, 60, 99, 99), fill=(0, 0, 0, 0))
            if representation == "hybrid":
                # The vector foreground supplies the lower half of the circle.
                draw.rectangle((0, 80, 159, 159), fill=(0, 0, 0, 0))
        image.save(buffer, format="PNG")
    png = buffer.getvalue()
    if representation == "raster":
        path = root / "customer.png"
        path.write_bytes(png)
        return path, png

    path = root / "customer.svg"
    encoded = base64.b64encode(png).decode("ascii")
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" '
        'viewBox="-20 -20 100 100">'
        '<g id="bitmap" transform="translate(2 3)">'
        '<image id="sunset" x="-22" y="-23" width="100" height="100" '
        f'preserveAspectRatio="none" href="data:image/png;base64,{encoded}"/>'
        '</g><g id="slate" transform="translate(30 30)" fill="#333f49">'
        '<path id="foreground" fill-rule="evenodd" '
        'd="M-50 0 A50 50 0 0 0 50 0 Z M-5 5 H5 V10 H-5 Z"/>'
        '</g></svg>',
        encoding="utf-8",
    )
    return path, png


def _configuration(representation: str, fit_mode: str | None = None) -> dict[str, object]:
    shape: dict[str, object] = {
        "variant": "shape.coaster",
        "shape_outer_ridge_width": 1.0,
        "shape_inner_ridge_width": 0.75,
        "shape_inner_to_outer_ridge_dist": 10.0,
    }
    if fit_mode is not None:
        shape["shape_artwork_fit_mode"] = fit_mode
    return {
        "artwork_default": {
            "variant": "artwork.default",
            "artwork_representation": representation,
            "artwork_processing": "none",
        },
        "coaster": shape,
    }


@pytest.mark.parametrize("representation", ["raster", "hybrid"])
def test_occupied_fit_fills_circle_without_altering_ridges_or_png(
    tmp_path: Path, representation: str
) -> None:
    source, png = _source(tmp_path, representation)
    original = source.read_bytes()
    configure(tmp_path, source, _configuration(representation))
    plan = svg_plan(tmp_path, "coaster")
    assert_planar_only(plan)
    _, path = svg_target(plan)
    execute_dependency_build(plan)
    default = ET.parse(path).getroot()
    baseline = read_svg_displays(path, "Default")
    original_bitmap = next(d for d in baseline.displays if d["type"] == "BITMAP")
    assert embedded_png(path) == png

    producer = svg_plan(tmp_path, "artwork_default")
    _, registered_svg = svg_target(producer)
    # Raster SHAPE consumes its PNG and metadata, but not its standalone SVG.
    # Check the actual producer Product(s) selected by the consuming plan.
    dependencies = [
        item.path for item in plan.planned_product_dependencies
        if item.product_ref.model == "artwork"
    ]
    assert dependencies
    if representation == "hybrid":
        assert dependencies == [registered_svg]
    before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in dependencies]

    configure(tmp_path, source, _configuration(representation, "occupied"))
    execute_dependency_build(svg_plan(tmp_path, "coaster"))
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in dependencies] == before
    fitted = ET.parse(path).getroot()
    assert fitted.attrib == default.attrib
    assert fitted.get("width") == "89mm"
    for identity in ("cut-contour", "inner-ridge", "outer-ridge"):
        old = default.find(f".//*[@id='{identity}']")
        new = fitted.find(f".//*[@id='{identity}']")
        assert old is not None and new is not None
        assert new.attrib == old.attrib

    actual = read_svg_displays(path, "Occupied")
    bitmap = next(d for d in actual.displays if d["type"] == "BITMAP")
    assert actual.images[bitmap["resourcePath"]] == png
    assert embedded_png(path) == png
    assert source.read_bytes() == original
    ratio = bitmap["width"] / original_bitmap["width"]
    assert 1.38 < ratio < 1.43
    assert bitmap["height"] / original_bitmap["height"] == pytest.approx(ratio)

    composition = ET.parse(path.parent / "composition.svg").getroot()
    inner = composition.find(".//*[@id='inner-ridge-inner-boundary']")
    assert inner is not None
    inner_radius = float(inner.attrib["r"])
    assert original_bitmap["width"] == pytest.approx(
        2 * inner_radius * 89 / math.sqrt(2), rel=1e-5
    )
    # A conservative pixel-edge fit fills the circle to within pixel tolerance.
    assert bitmap["width"] == pytest.approx(2 * inner_radius * 89, rel=0.025)
    if representation == "hybrid":
        old_vector = next(d for d in baseline.displays if d["name"].endswith("foreground"))
        vector = next(d for d in actual.displays if d["name"].endswith("foreground"))
        assert vector["dPath"] == old_vector["dPath"]
        assert vector["originColor"] == "#333f49"
        assert bitmap["zOrder"] < vector["zOrder"]
        for axis in ("x", "y"):
            assert vector[axis] - bitmap[axis] == pytest.approx(
                (old_vector[axis] - original_bitmap[axis]) * ratio
            )

    manifest = json.loads((path.parent / "products.json").read_text(encoding="utf-8"))
    assert manifest["artwork"]["fit_mode"] == "occupied"
    bounds = manifest["artwork"]["occupied_bounds"]
    assert bounds["x"] + bounds["width"] / 2 == pytest.approx(0.0)
    assert bounds["y"] + bounds["height"] / 2 == pytest.approx(0.0)
    assert not (path.parent.parent / "30-extrude").exists()

    current = path.stat().st_mtime_ns
    execute_dependency_build(svg_plan(tmp_path, "coaster"))
    assert path.stat().st_mtime_ns == current


def test_empty_raster_occupied_fit_is_rejected(tmp_path: Path) -> None:
    source, _ = _source(tmp_path, "raster", empty=True)
    configure(tmp_path, source, _configuration("raster", "occupied"))
    with pytest.raises(StageExecutionError, match="nonempty finite geometry"):
        execute_dependency_build(svg_plan(tmp_path, "coaster"))
