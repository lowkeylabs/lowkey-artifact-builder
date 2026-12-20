"""Phase 4: standalone SVG Products and manufacturing selection.

Use public manufacturing planning and CLI publication, without prescribing
which Stage owns SVG serialization. Explicit legacy representation overrides
isolate SVG behavior from the introduction of new Variant presets.
"""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import io
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from click.testing import CliRunner
from PIL import Image, ImageDraw

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config import write_artifact_config
from lowkey_artifact_builder.engine import BuildPlan
from lowkey_artifact_builder.engine.artifact_build import create_artifact_build_plans
from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.model import ProductRef
from lowkey_artifact_builder.tools import inkscape

ARTIFACT = "phase-four"
NS = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}href"


def raster_source(root: Path, suffix: str = "png") -> Path:
    path = root / f"customer.{suffix}"
    mode = "RGBA" if suffix == "png" else "RGB"
    with Image.new(mode, (19, 13), (23, 67, 201, 0) if mode == "RGBA" else (23, 67, 201)) as image:
        image.putpixel((9, 6), (180, 35, 80, 128) if mode == "RGBA" else (180, 35, 80))
        image.save(path)
    return path


def vector_source(root: Path) -> Path:
    path = root / "customer.svg"
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" '
        'viewBox="0 0 100 100">'
        '<path id="red" fill="#ff0000" d="M0 0 H50 V100 H0 Z"/>'
        '<path id="blue" fill="#0000ff" d="M50 0 H100 V100 H50 Z"/>'
        "</svg>",
        encoding="utf-8",
    )
    return path


def configure(root: Path, source: Path, realizations: dict[str, object]) -> None:
    write_artifact_config(
        ARTIFACT, {"source": str(source), "realizations": realizations}, project_root=root
    )


def raster_config() -> dict[str, str]:
    return {
        "variant": "artwork.default",
        "artwork_representation": "raster",
        "artwork_processing": "none",
    }


def svg_plan(root: Path, realization: str) -> BuildPlan:
    plans = create_artifact_build_plans(
        ARTIFACT, realization=realization, product="svg", project_root=root
    )
    assert len(plans) == 1
    return plans[0]


def svg_target(plan: BuildPlan) -> tuple[ProductRef, Path]:
    assert plan.targets is not None and len(plan.targets) == 1
    target = plan.targets[0]
    assert target.artifact == ARTIFACT
    assert target.realization == plan.realization_name
    paths = [
        product.path
        for stage in plan.stages
        if stage.name == target.stage
        for product in stage.products
        if product.spec.name == target.product
    ]
    assert len(paths) == 1
    assert paths[0].suffix == ".svg"
    return target, paths[0]


def assert_planar_only(plan: BuildPlan, *, raster: bool = False) -> None:
    forbidden = {"extrude", "package"}
    if raster:
        forbidden.update({"prepare", "raster", "vector"})
    assert not forbidden.intersection(stage.name for stage in plan.stages)


def embedded_png(path: Path) -> bytes:
    images = ET.parse(path).getroot().findall(f".//{NS}image")
    assert len(images) == 1
    href = images[0].get("href") or images[0].get(XLINK)
    assert href is not None and href.startswith("data:image/png;base64,")
    return base64.b64decode(href.partition(",")[2], validate=True)


def assert_self_contained(path: Path) -> None:
    root = ET.parse(path).getroot()
    assert root.tag == f"{NS}svg"
    assert not list(root.iter(f"{NS}text"))
    for element in root.iter():
        for attribute in ("href", XLINK):
            value = element.get(attribute)
            if value is not None:
                assert value.startswith(("#", "data:")), value


def render(path: Path, output: Path, *, dpi: int = 96) -> Image.Image:
    inkscape.run(
        path,
        args=(f"--export-filename={output}", f"--export-dpi={dpi}"),
    )
    with Image.open(output) as image:
        return image.convert("RGBA")


@pytest.mark.slow
@pytest.mark.parametrize("suffix", ["png", "jpg"])
def test_canonical_raster_svg_preserves_registered_image(tmp_path: Path, suffix: str) -> None:
    source = raster_source(tmp_path, suffix)
    configure(tmp_path, source, {"artwork-raster": raster_config()})
    plan = svg_plan(tmp_path, "artwork-raster")
    assert_planar_only(plan, raster=True)
    target, path = svg_target(plan)
    assert target.model == "artwork"
    execute_dependency_build(plan)
    assert_self_contained(path)
    data = embedded_png(path)
    with Image.open(source) as original, Image.open(io.BytesIO(data)) as actual:
        assert actual.format == "PNG"
        assert actual.size == original.size
        assert actual.mode == original.mode
        assert actual.tobytes() == original.tobytes()
    if suffix == "png":
        assert data == source.read_bytes()
    root = ET.parse(path).getroot()
    assert not any(root.iter(f"{NS}path"))
    assert not any(root.iter(f"{NS}rect"))
    with render(path, tmp_path / "raster-render.png", dpi=508) as rendered:
        assert rendered.width / rendered.height == pytest.approx(19 / 13, abs=0.03)
    metadata = [
        product.path
        for stage in plan.stages
        for product in stage.products
        if product.spec.name == "metadata"
    ]
    assert any(
        json.loads(item.read_text(encoding="utf-8")).get("representation") == "raster"
        for item in metadata
    )
    before = path.read_bytes(), path.stat().st_mtime_ns
    execute_dependency_build(svg_plan(tmp_path, "artwork-raster"))
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before


def test_raster_3mf_request_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configure(tmp_path, raster_source(tmp_path), {"preview": raster_config()})
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(
        cli, ["build", ARTIFACT, "--realization", "preview", "--product", "3mf", "--dry-run"]
    )
    assert result.exit_code != 0, result.output
    assert "3mf" in result.output.lower() or "raster" in result.output.lower()


@pytest.mark.slow
def test_canonical_vector_svg_preserves_registered_colors_and_registration(tmp_path: Path) -> None:
    configure(tmp_path, vector_source(tmp_path), {"artwork-vector": {"variant": "artwork.default"}})
    plan = svg_plan(tmp_path, "artwork-vector")
    assert_planar_only(plan)
    _, path = svg_target(plan)
    execute_dependency_build(plan)
    assert_self_contained(path)
    assert not list(ET.parse(path).getroot().iter(f"{NS}image"))
    with render(path, tmp_path / "vector.png") as image:
        bounds = image.getchannel("A").getbbox()
        assert bounds is not None
        left, top, right, bottom = bounds
        assert (right - left) / (bottom - top) == pytest.approx(1, abs=0.03)
        y = (top + bottom) // 2
        assert image.getpixel((left + (right - left) // 4, y)) == (255, 0, 0, 255)
        assert image.getpixel((left + 3 * (right - left) // 4, y)) == (0, 0, 255, 255)
    manifest = next(
        product.path
        for stage in plan.stages
        if stage.name == "vector"
        for product in stage.products
        if product.spec.name == "manifest"
    )
    assert len(json.loads(manifest.read_text(encoding="utf-8"))["products"]) == 2


@pytest.mark.slow
@pytest.mark.parametrize("variant", ["charm", "earrings"])
def test_physical_svg_preserves_size_and_open_attachment(tmp_path: Path, variant: str) -> None:
    name = "artwork-charm" if variant == "charm" else "artwork-earring"
    configure(tmp_path, vector_source(tmp_path), {name: {"variant": f"artwork.{variant}"}})
    plan = svg_plan(tmp_path, name)
    assert_planar_only(plan)
    _, path = svg_target(plan)
    execute_dependency_build(plan)
    assert_self_contained(path)
    root = ET.parse(path).getroot()
    assert root.get("width", "").endswith("mm")
    assert root.get("height", "").endswith("mm")
    size = float(plan.resolver("artwork_size"))
    diameter = float(plan.resolver("loop_inner_diameter"))
    width = float(plan.resolver("loop_width"))
    # Render at 20 pixels/mm. Inspect occupied geometry, not page margins.
    with render(path, tmp_path / "physical.png", dpi=508) as image:
        alpha = image.getchannel("A")
        bounds = alpha.point([0] * 128 + [255] * 128).getbbox()
        assert bounds is not None
        left, top, right, bottom = bounds
        assert (right - left) / 20 == pytest.approx(size, abs=0.3)
        assert (bottom - top) / 20 == pytest.approx(size + diameter + width, abs=0.3)
        x = (left + right) // 2
        y = top + round((width + diameter / 2) * 20)
        assert alpha.getpixel((x, y)) == 0
        attachment_alpha = alpha.getpixel((x, top + round(width * 10)))
        assert isinstance(attachment_alpha, int)
        assert attachment_alpha > 127
        # Flood-fill the opening: it must be enclosed by attachment material.
        mask = alpha.point([0] * 128 + [255] * 128)
        ImageDraw.floodfill(mask, (x, y), 128)
        assert all(
            mask.getpixel((x, edge)) != 128
            for x in range(mask.width)
            for edge in (0, mask.height - 1)
        )
        assert all(
            mask.getpixel((edge, y)) != 128
            for y in range(mask.height)
            for edge in (0, mask.width - 1)
        )
    # The same Variant still offers its existing 3MF Product independently.
    plans = create_artifact_build_plans(
        ARTIFACT, realization=name, product="3mf", project_root=tmp_path
    )
    assert len(plans) == 1
    assert plans[0].targets is not None
    assert plans[0].targets[0].realization == name
    assert any(
        product.path.suffix == ".3mf" for stage in plans[0].stages for product in stage.products
    )


def test_svg_publication_is_realization_qualified(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    configure(
        tmp_path,
        raster_source(tmp_path),
        {"artwork-raster": raster_config(), "second-preview": raster_config()},
    )
    monkeypatch.chdir(tmp_path)
    paths: list[Path] = []
    targets: list[ProductRef] = []
    for name in ("artwork-raster", "second-preview"):
        target, canonical = svg_target(svg_plan(tmp_path, name))
        result = CliRunner().invoke(
            cli, ["build", ARTIFACT, "--realization", name, "--product", "svg"]
        )
        assert result.exit_code == 0, f"{result.output}\n{result.exception!r}"
        published = tmp_path / "artifacts" / ARTIFACT / f"{name}.svg"
        assert published.read_bytes() == canonical.read_bytes()
        paths.append(canonical)
        targets.append(target)
    assert paths[0] != paths[1]
    assert targets[0] != targets[1]
