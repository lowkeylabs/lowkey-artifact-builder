"""Alpha-cell precedence, clipping, provenance and native XS bitmap placement."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageDraw
from shapely.geometry import Point

from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.engine.stage import StageExecutionError
from lowkey_artifact_builder.formats.xs_svg import read_svg_displays
from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    SVG_IDENTITY,
    _filled_region,
)

from .test_artwork_svg_manufacturing import (
    assert_planar_only,
    configure,
    embedded_png,
    svg_plan,
    svg_target,
)

NS = "{http://www.w3.org/2000/svg}"


def _wing_source(root: Path, representation: str) -> tuple[Path, bytes]:
    """Left bitmap wing has a transparent hole and nonzero partial alpha."""
    buffer = BytesIO()
    with Image.new("RGBA", (100, 20), (0, 0, 0, 0)) as image:
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 39, 19), fill=(147, 98, 38, 127))
        draw.rectangle((5, 7, 17, 12), fill=(0, 0, 0, 0))
        if representation == "raster":
            draw.rectangle((60, 0, 99, 19), fill=(37, 60, 82, 255))
        image.save(buffer, format="PNG")
    png = buffer.getvalue()
    if representation == "raster":
        source = root / "customer.png"
        source.write_bytes(png)
    else:
        source = root / "customer.svg"
        encoded = base64.b64encode(png).decode("ascii")
        source.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="20" '
            'viewBox="-20 -10 100 20">'
            '<g transform="translate(2 3)"><image id="wing" x="-22" y="-13" '
            'width="100" height="20" preserveAspectRatio="none" '
            f'href="data:image/png;base64,{encoded}"/></g>'
            '<g transform="translate(-20 -10)" fill="#253c52">'
            '<path id="right-wing" d="M60 0 H100 V20 H60 Z"/></g></svg>',
            encoding="utf-8",
        )
    return source, png


def _config(representation: str, **overrides: object) -> dict[str, object]:
    return {
        "artwork_default": {
            "variant": "artwork.default",
            "artwork_representation": representation,
            "artwork_processing": "none",
        },
        "coaster": {
            "variant": "shape.coaster",
            "shape_artwork_fit_mode": "occupied",
            "shape_outer_ridge_width": 2.0,
            "shape_inner_ridge_width": 2.0,
            "shape_inner_to_outer_ridge_dist": 10.0,
            "shape_svg_background_fills": False,
            **overrides,
        },
    }


def _component(root: ET.Element, identity: str) -> ET.Element:
    element = root.find(f".//*[@id='{identity}']")
    assert element is not None
    return element


@pytest.mark.parametrize("representation", ["raster", "hybrid"])
def test_alpha_and_vector_wings_interrupt_the_ridge_without_reencoding(
    tmp_path: Path, representation: str
) -> None:
    source, png = _wing_source(tmp_path, representation)
    original = source.read_bytes()
    configure(tmp_path, source, _config(representation))
    plan = svg_plan(tmp_path, "coaster")
    assert_planar_only(plan)
    _, artifact = svg_target(plan)
    execute_dependency_build(plan)
    baseline = ET.parse(artifact).getroot()
    dependencies = [
        item.path
        for item in plan.planned_product_dependencies
        if item.product_ref.model == "artwork"
    ]
    assert dependencies
    before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in dependencies]

    configure(
        tmp_path,
        source,
        _config(
            representation,
            shape_artwork_scale=1.25,
            shape_artwork_boundary_policy="clip",
            shape_artwork_clip_region="border",
        ),
    )
    execute_dependency_build(svg_plan(tmp_path, "coaster"))
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in dependencies] == before
    assert source.read_bytes() == original
    root = ET.parse(artifact).getroot()
    assert root.attrib == baseline.attrib
    for identity in ("cut-contour", "outer-ridge"):
        assert _component(root, identity).attrib == _component(baseline, identity).attrib

    ridge = _filled_region(_component(root, "inner-ridge"), SVG_IDENTITY, "evenodd")
    assert ridge is not None
    structure = ET.parse(artifact.parent / "composition.svg").getroot()
    radius = (
        sum(
            float(_component(structure, name).attrib["r"])
            for name in ("inner-ridge-inner-boundary", "inner-ridge-outer-boundary")
        )
        / 2
    )
    # At center-left the source has a fully transparent hole. Slightly above
    # it the half-alpha cells occupy that same ridge. Right is bitmap or vector.
    assert ridge.covers(Point(-radius, 0))
    assert not ridge.covers(Point(-math.sqrt(radius**2 - 0.045**2), 0.045))
    assert not ridge.covers(Point(radius, 0))
    assert ridge.covers(Point(0, radius))
    assert embedded_png(artifact) == png
    manifest = json.loads((artifact.parent / "products.json").read_text(encoding="utf-8"))
    bitmap = manifest["artwork"]["bitmap_resource"]
    assert bitmap["derived"] is False
    assert bitmap["removed_occupied_pixels"] == 0
    assert bitmap["source_sha256"] == bitmap["resource_sha256"] == hashlib.sha256(png).hexdigest()
    assert "inner-ridge" in manifest["planar_precedence"]["subtracted_components"]
    display = read_svg_displays(artifact, "Wings")
    raster = next(d for d in display.displays if d["type"] == "BITMAP")
    assert display.images[raster["resourcePath"]] == png
    if representation == "hybrid":
        wing = next(d for d in display.displays if d["name"].endswith("right-wing"))
        assert wing["originColor"] == "#253c52"
        assert raster["zOrder"] < wing["zOrder"]
    assert not (artifact.parent.parent / "30-extrude").exists()
    stamp = artifact.stat().st_mtime_ns
    execute_dependency_build(svg_plan(tmp_path, "coaster"))
    assert artifact.stat().st_mtime_ns == stamp


@pytest.mark.parametrize("representation", ["raster", "hybrid"])
def test_base_clip_retains_only_full_pixel_cells_and_crops_the_display(
    tmp_path: Path, representation: str
) -> None:
    source, png = _wing_source(tmp_path, representation)
    original = source.read_bytes()
    configure(
        tmp_path,
        source,
        _config(
            representation,
            shape_artwork_scale=2.1,
            shape_artwork_boundary_policy="clip",
            shape_artwork_clip_region="base",
        ),
    )
    plan = svg_plan(tmp_path, "coaster")
    assert_planar_only(plan)
    _, artifact = svg_target(plan)
    execute_dependency_build(plan)
    assert source.read_bytes() == original
    root = ET.parse(artifact).getroot()
    assert root.get("width") == "89mm"
    assert root.get("height") == "89mm"
    manifest = json.loads((artifact.parent / "products.json").read_text(encoding="utf-8"))
    bitmap = manifest["artwork"]["bitmap_resource"]
    assert bitmap["derived"] is True
    assert bitmap["removed_occupied_pixels"] > 0
    left, top, right, bottom = bitmap["pixel_window"]
    assert 0 < left < right < 100
    assert (top, bottom) == (0, 20)
    derived = embedded_png(artifact)
    assert derived != png
    assert bitmap["source_sha256"] == hashlib.sha256(png).hexdigest()
    assert bitmap["resource_sha256"] == hashlib.sha256(derived).hexdigest()

    display = read_svg_displays(artifact, "Base clip")
    raster = next(d for d in display.displays if d["type"] == "BITMAP")
    assert display.images[raster["resourcePath"]] == derived
    assert raster["originWidth"] == right - left
    assert raster["originHeight"] == bottom - top
    sx = raster["width"] / raster["originWidth"]
    sy = raster["height"] / raster["originHeight"]
    with Image.open(BytesIO(png)) as original_image, Image.open(BytesIO(derived)) as result:
        assert result.size == (right - left, bottom - top)
        retained = 0
        for row in range(result.height):
            for col in range(result.width):
                pixel = result.getpixel((col, row))
                assert isinstance(pixel, tuple)
                if pixel[3] == 0:
                    continue
                assert pixel == original_image.getpixel((col + left, row + top))
                retained += 1
                for dx in (0, 1):
                    for dy in (0, 1):
                        x = raster["x"] + (col + dx) * sx - 54.5
                        y = raster["y"] + (row + dy) * sy - 54.5
                        assert math.hypot(x, y) <= 44.5 + 1e-6
        assert retained > 0
    if representation == "hybrid":
        assert any(d["name"].endswith("right-wing") for d in display.displays)


@pytest.mark.parametrize("representation", ["raster", "hybrid"])
def test_reject_policy_crops_only_transparent_viewport_margins(
    tmp_path: Path, representation: str
) -> None:
    buffer = BytesIO()
    with Image.new("RGBA", (200, 100), (0, 0, 0, 0)) as image:
        ImageDraw.Draw(image).rectangle((80, 30, 119, 69), fill=(100, 30, 80, 127))
        image.save(buffer, format="PNG")
    png = buffer.getvalue()
    if representation == "raster":
        source = tmp_path / "customer.png"
        source.write_bytes(png)
    else:
        source = tmp_path / "customer.svg"
        encoded = base64.b64encode(png).decode("ascii")
        # Actual image occupies a 100x50 rectangle center-aligned in the
        # square viewport; preserve its placement under nested translation.
        source.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" '
            'viewBox="-20 -20 100 100"><g transform="translate(3 4)">'
            '<image id="padded" x="-23" y="-24" width="100" height="100" '
            f'href="data:image/png;base64,{encoded}"/></g>'
            '<path id="center" fill="#123456" d="M28 28 H32 V32 H28 Z"/></svg>',
            encoding="utf-8",
        )
    original = source.read_bytes()
    configure(tmp_path, source, _config(representation))
    plan = svg_plan(tmp_path, "coaster")
    _, artifact = svg_target(plan)
    execute_dependency_build(plan)
    manifest = json.loads((artifact.parent / "products.json").read_text(encoding="utf-8"))
    bitmap = manifest["artwork"]["bitmap_resource"]
    assert bitmap["derived"] is True
    assert bitmap["removed_occupied_pixels"] == 0
    assert "planar_precedence" not in manifest
    left, top, right, bottom = bitmap["pixel_window"]
    assert 0 < left < 80 < 120 < right < 200
    assert top <= 30 and bottom >= 70
    derived = embedded_png(artifact)
    with Image.open(BytesIO(png)) as before, Image.open(BytesIO(derived)) as after:
        with before.crop((left, top, right, bottom)) as expected:
            assert after.tobytes() == expected.tobytes()
    display = read_svg_displays(artifact, "Transparent margins")
    raster = next(d for d in display.displays if d["type"] == "BITMAP")
    assert raster["x"] >= 10 - 1e-8
    assert raster["x"] + raster["width"] <= 99 + 1e-8
    assert raster["x"] + raster["width"] / 2 == pytest.approx(54.5)
    assert raster["y"] + raster["height"] / 2 == pytest.approx(54.5)
    if representation == "hybrid":
        vector = next(d for d in display.displays if d["name"].endswith("center"))
        assert vector["x"] + vector["width"] / 2 == pytest.approx(54.5)
        assert vector["y"] + vector["height"] / 2 == pytest.approx(54.5)
    assert source.read_bytes() == original


def test_empty_bitmap_clip_is_rejected(tmp_path: Path) -> None:
    source, _ = _wing_source(tmp_path, "raster")
    configure(
        tmp_path,
        source,
        _config(
            "raster",
            shape_artwork_offset_x=200.0,
            shape_artwork_boundary_policy="clip",
            shape_artwork_clip_region="base",
        ),
    )
    with pytest.raises(StageExecutionError, match="bitmap empty"):
        execute_dependency_build(svg_plan(tmp_path, "coaster"))


def test_occupied_bitmap_cannot_erase_protected_qr(tmp_path: Path) -> None:
    source = tmp_path / "opaque.png"
    with Image.new("RGBA", (80, 80), (10, 20, 30, 64)) as image:
        image.save(source, format="PNG")
    configure(
        tmp_path,
        source,
        _config(
            "raster",
            shape_artwork_boundary_policy="clip",
            shape_qr_payload="https://example.test",
            shape_qr_size=20.0,
            shape_qr_alignment="centered",
            shape_qr_position=0.0,
        ),
    )
    with pytest.raises(StageExecutionError, match="protected qr-light"):
        execute_dependency_build(svg_plan(tmp_path, "coaster"))
