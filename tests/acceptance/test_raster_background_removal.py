"""Observable raster background removal and registered Product contracts."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build

from .test_artwork_svg_manufacturing import (
    ARTIFACT,
    assert_planar_only,
    configure,
    embedded_png,
    svg_plan,
    svg_target,
)


def _config(processing: str = "remove-background") -> dict[str, str]:
    return {"variant": "artwork.raster", "artwork_processing": processing}


def _source(root: Path, case: str, suffix: str = "png") -> Path:
    path = root / f"customer.{suffix}"
    with Image.new("RGBA", (96, 64), (249, 248, 247, 255)) as image:
        draw = ImageDraw.Draw(image)
        if case == "transparent":
            image.paste((0, 0, 0, 0), (0, 0, 96, 64))
        if case != "uniform":
            draw.rectangle((24, 16, 71, 47), fill=(25, 50, 90, 255))
            draw.rectangle((38, 25, 57, 38), fill=(249, 248, 247, 255))
        if case == "near-uniform":
            for x in range(96):
                draw.point((x, 0), fill=(248 + x % 3, 248, 247, 253 + x % 3))
        if case == "touching":
            draw.rectangle((0, 28, 24, 35), fill=(25, 50, 90, 255))
        if case == "alpha":
            draw.rectangle((24, 16, 24, 47), fill=(25, 50, 90, 128))
            draw.point((30, 30), fill=(0, 0, 0, 0))
        if suffix == "jpg":
            with image.convert("RGB") as rgb:
                rgb.save(path, quality=100, subsampling=0)
        else:
            image.save(path)
    return path


def _build(root: Path, name: str) -> tuple[Path, bytes, dict[str, object]]:
    plan = svg_plan(root, name)
    assert_planar_only(plan, raster=True)
    _, svg = svg_target(plan)
    execute_dependency_build(plan)
    stage = next(stage for stage in plan.stages if stage.name == "raster_source")
    png = next(p.path for p in stage.products if p.spec.name == "artifact")
    metadata = next(p.path for p in stage.products if p.spec.name == "metadata")
    data = png.read_bytes()
    assert embedded_png(svg) == data
    return svg, data, json.loads(metadata.read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", ["uniform-background", "near-uniform", "touching", "alpha"])
def test_exterior_removal_preserves_foreground(tmp_path: Path, case: str) -> None:
    source = _source(tmp_path, case)
    original = source.read_bytes()
    configure(tmp_path, source, {"clean": _config()})
    _, data, metadata = _build(tmp_path, "clean")
    with Image.open(source) as before, Image.open(io.BytesIO(data)) as after:
        assert after.format == "PNG"
        assert after.size == before.size
        assert after.mode == "RGBA"
        assert after.getchannel("A").getpixel((0, 0)) == 0
        assert after.getchannel("A").getpixel((90, 50)) == 0
        for point in [(32, 20), (45, 30), (65, 40)]:
            assert after.getpixel(point) == before.getpixel(point)

        assert np.all(np.asarray(after.getchannel("A")) <= np.asarray(before.getchannel("A")))

        if case == "touching":
            assert after.getpixel((0, 31)) == before.getpixel((0, 31))
        if case == "alpha":
            assert after.getpixel((24, 30)) == before.getpixel((24, 30))
            assert after.getchannel("A").getpixel((30, 30)) == 0
    assert source.read_bytes() == original
    assert metadata["processing"] == "remove-background"
    assert metadata["representation"] == "raster"
    assert metadata["width"] == 96 and metadata["height"] == 64
    assert metadata["mode"] == "RGBA"
    assert metadata["sha256"] == hashlib.sha256(original).hexdigest()


def test_jpeg_background_removal(tmp_path: Path) -> None:
    source = _source(tmp_path, "uniform-background", "jpg")
    original = source.read_bytes()
    configure(tmp_path, source, {"clean": _config()})
    _, data, _ = _build(tmp_path, "clean")
    with Image.open(source) as before, Image.open(io.BytesIO(data)) as after:
        assert after.size == before.size
        assert after.getchannel("A").getpixel((0, 0)) == 0
        assert after.getpixel((32, 20)) == before.convert("RGBA").getpixel((32, 20))
        assert after.getpixel((45, 30)) == before.convert("RGBA").getpixel((45, 30))
    assert source.read_bytes() == original


@pytest.mark.parametrize("case", ["uniform", "transparent"])
def test_conservative_preservation(tmp_path: Path, case: str) -> None:
    source = _source(tmp_path, case)
    configure(tmp_path, source, {"clean": _config()})
    _, data, _ = _build(tmp_path, "clean")
    with Image.open(source) as before, Image.open(io.BytesIO(data)) as after:
        assert after.size == before.size
        assert after.convert("RGBA").tobytes() == before.convert("RGBA").tobytes()


def test_default_raster_remains_source_preserving(tmp_path: Path) -> None:
    source = _source(tmp_path, "uniform-background")
    configure(tmp_path, source, {"original": {"variant": "artwork.raster"}})
    _, data, metadata = _build(tmp_path, "original")
    assert data == source.read_bytes()
    assert metadata["processing"] == "none"


def test_processing_change_invalidates_only_selected_products(tmp_path: Path) -> None:
    source = _source(tmp_path, "uniform-background")
    realizations: dict[str, object] = {
        "selected": _config("none"),
        "original": _config("none"),
        "shape-selected": {
            "variant": "shape.coaster",
            "product_dependencies": {
                "raster_svg": {"artifact": ARTIFACT, "realization": "selected"}
            },
        },
        "shape-original": {
            "variant": "shape.coaster",
            "product_dependencies": {
                "raster_svg": {"artifact": ARTIFACT, "realization": "original"}
            },
        },
    }
    configure(tmp_path, source, realizations)

    def shape(name: str) -> Path:
        plan = svg_plan(tmp_path, name)
        assert_planar_only(plan)
        _, path = svg_target(plan)
        execute_dependency_build(plan)
        return path

    original, _, _ = _build(tmp_path, "original")
    selected, _, _ = _build(tmp_path, "selected")
    original_shape = shape("shape-original")
    selected_shape = shape("shape-selected")
    untouched = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in (original, original_shape)}
    assert embedded_png(selected_shape) == source.read_bytes()
    realizations["selected"] = _config()
    configure(tmp_path, source, realizations)
    shape("shape-selected")
    _, clean, _ = _build(tmp_path, "selected")
    assert clean != source.read_bytes()
    assert embedded_png(selected_shape) == clean
    shape("shape-original")
    assert all((p.read_bytes(), p.stat().st_mtime_ns) == state for p, state in untouched.items())
    current = {p: p.stat().st_mtime_ns for p in (selected, selected_shape)}
    shape("shape-selected")
    assert all(p.stat().st_mtime_ns == stamp for p, stamp in current.items())
