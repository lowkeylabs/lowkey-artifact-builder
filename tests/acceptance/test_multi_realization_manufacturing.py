"""Integrated manufacturing acceptance across independent Realizations."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import io
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from lowkey_artifact_builder.engine.artifact_build import create_artifact_build_plans
from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.model import ProductRef

from .test_artwork_svg_manufacturing import (
    ARTIFACT,
    NS,
    assert_planar_only,
    assert_self_contained,
    configure,
    embedded_png,
    svg_plan,
    svg_target,
)

NAMES = ("original", "clean", "vector")
SIZE = 89.0
CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"


def _write_source(path: Path, *, changed: bool = False) -> None:
    with Image.new("RGB", (160, 160), (255, 255, 255)) as image:
        draw = ImageDraw.Draw(image)
        draw.rectangle((20, 30, 69 if changed else 99, 129), fill=(0, 0, 0))
        draw.rectangle((115, 80, 139, 129), fill=(0, 0, 0))
        image.save(path)


def _setup(root: Path) -> Path:
    source = root / "customer.png"
    _write_source(source)
    realizations: dict[str, object] = {
        "artwork-original": {"variant": "artwork.raster"},
        "artwork-clean": {
            "variant": "artwork.raster",
            "artwork_processing": "remove-background",
        },
        "artwork-vector": {"variant": "artwork.vector", "artifact_color_count": 1},
    }
    for name in NAMES:
        role = "vector_svg" if name == "vector" else "raster_svg"
        realizations[f"coaster-{name}"] = {
            "variant": "shape.coaster",
            "shape_size": SIZE,
            "shape_top_border_label_text": "TOP",
            "shape_bottom_border_label_text": "BOTTOM",
            "product_dependencies": {
                role: {"artifact": ARTIFACT, "realization": f"artwork-{name}"},
            },
        }
    configure(root, source, realizations)
    return source


def _targets(root: Path) -> dict[str, tuple[ProductRef, Path]]:
    return {
        name: svg_target(svg_plan(root, name))
        for suffix in NAMES
        for name in (f"artwork-{suffix}", f"coaster-{suffix}")
    }


def _build(root: Path, name: str) -> None:
    plan = svg_plan(root, f"coaster-{name}")
    assert_planar_only(plan)
    dependencies = [
        item for item in plan.planned_product_dependencies if item.product_ref.model == "artwork"
    ]
    assert dependencies
    assert all(item.product_ref.realization == f"artwork-{name}" for item in dependencies)
    producer = svg_plan(root, f"artwork-{name}")
    assert_planar_only(producer, raster=name != "vector")
    execute_dependency_build(plan)


def _snapshot(path: Path) -> tuple[bytes, int]:
    return path.read_bytes(), path.stat().st_mtime_ns


def _verify_content(root: Path, source: Path, name: str) -> None:
    _, artwork = svg_target(svg_plan(root, f"artwork-{name}"))
    _, coaster = svg_target(svg_plan(root, f"coaster-{name}"))
    assert_self_contained(artwork)
    assert_self_contained(coaster)
    shape = ET.parse(coaster).getroot()
    for axis in ("width", "height"):
        value = shape.attrib[axis]
        assert value.endswith("mm")
        assert float(value.removesuffix("mm")) == pytest.approx(SIZE)
    for identity in ("cut-contour", "structure", "top-border-label", "bottom-border-label"):
        assert shape.find(f".//*[@id='{identity}']") is not None
    group = shape.find(".//*[@id='artwork']")
    assert group is not None
    if name == "vector":
        assert not list(group.iter(f"{NS}image"))
        assert list(group)
        assert not list(ET.parse(artwork).getroot().iter(f"{NS}image"))
    else:
        data = embedded_png(artwork)
        assert embedded_png(coaster) == data
        if name == "original":
            assert data == source.read_bytes()
        else:
            with Image.open(io.BytesIO(data)) as image:
                assert image.mode == "RGBA"
                assert image.getchannel("A").getpixel((0, 0)) == 0
                assert image.getpixel((30, 50)) == (0, 0, 0, 255)
                with Image.open(source) as original:
                    assert image.size == original.size
                    expected_alpha = 255 if original.getpixel((85, 50)) == (0, 0, 0) else 0
                    assert image.getchannel("A").getpixel((85, 50)) == expected_alpha


@pytest.mark.slow
def test_multi_realization_manufacturing_products(tmp_path: Path) -> None:
    source = _setup(tmp_path)
    targets = _targets(tmp_path)
    assert len({ref for ref, _ in targets.values()}) == 6
    assert len({path for _, path in targets.values()}) == 6
    original = source.read_bytes()
    current: dict[Path, tuple[bytes, int]] = {}
    for name in NAMES:
        _build(tmp_path, name)
        _verify_content(tmp_path, source, name)
        assert all(_snapshot(path) == state for path, state in current.items())
        for prefix in ("artwork", "coaster"):
            path = targets[f"{prefix}-{name}"][1]
            current[path] = _snapshot(path)
        assert all(not path.exists() for _, path in targets.values() if path not in current)
    for name in NAMES:
        _build(tmp_path, name)
    assert all(_snapshot(path) == state for path, state in current.items())
    assert source.read_bytes() == original
    assert not list((tmp_path / "artifacts").rglob("*.stl"))
    assert not list((tmp_path / "artifacts").rglob("*.3mf"))


@pytest.mark.slow
def test_source_change_invalidates_all_dependent_realizations(tmp_path: Path) -> None:
    source = _setup(tmp_path)
    targets = _targets(tmp_path)
    for name in NAMES:
        _build(tmp_path, name)
    before = {name: _snapshot(path) for name, (_, path) in targets.items()}
    _write_source(source, changed=True)
    pending = set(targets)
    for name in NAMES:
        _build(tmp_path, name)
        _verify_content(tmp_path, source, name)
        for prefix in ("artwork", "coaster"):
            key = f"{prefix}-{name}"
            pending.remove(key)
            assert targets[key][1].read_bytes() != before[key][0]
        assert all(_snapshot(targets[key][1]) == before[key] for key in pending)
    assert _targets(tmp_path) == targets
    after = {name: _snapshot(path) for name, (_, path) in targets.items()}
    for name in NAMES:
        _build(tmp_path, name)
    assert all(_snapshot(path) == after[name] for name, (_, path) in targets.items())


@pytest.mark.slow
def test_vector_3mf_preserves_independent_svg_products(tmp_path: Path) -> None:
    source = _setup(tmp_path)
    for name in NAMES:
        _build(tmp_path, name)
    targets = _targets(tmp_path)
    raster = {
        path: _snapshot(path) for name, (_, path) in targets.items() if not name.endswith("vector")
    }
    plans = create_artifact_build_plans(
        ARTIFACT, realization="coaster-vector", product="3mf", project_root=tmp_path
    )
    assert len(plans) == 1
    plan = plans[0]
    execute_dependency_build(plan)
    physical = next(
        p.path for stage in plan.stages for p in stage.products if p.path.suffix == ".3mf"
    )
    with zipfile.ZipFile(physical) as archive:
        model = ET.fromstring(archive.read("3D/3dmodel.model"))
    objects = model.findall(f".//{CORE}object")
    names = {obj.attrib["name"].split(" - ")[0] for obj in objects if "name" in obj.attrib}
    assert "artwork-region-fill" in names
    assert "artwork-1" in names
    assert all(_snapshot(path) == state for path, state in raster.items())
    for name in ("original", "clean"):
        _build(tmp_path, name)
        _verify_content(tmp_path, source, name)
    assert all(_snapshot(path) == state for path, state in raster.items())
