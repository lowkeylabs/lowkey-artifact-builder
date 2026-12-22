"""A hybrid source registers once and remains independently editable in XS."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import json
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest
from click.testing import CliRunner
from PIL import Image

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.engine.artifact_build import create_artifact_build_plans
from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.engine.plan import BuildPlanError
from lowkey_artifact_builder.formats.xs_svg import SVGDisplays, read_svg_displays

from .test_artwork_svg_manufacturing import (
    ARTIFACT,
    assert_planar_only,
    configure,
    embedded_png,
    svg_plan,
    svg_target,
)

_PATH = "M-13 -14 H17 V6 H-13 Z M-3 -9 H7 V1 H-3 Z"


def _source(root: Path) -> tuple[Path, bytes]:
    buffer = BytesIO()
    with Image.new("RGBA", (40, 20), (158, 80, 32, 255)) as image:
        image.putpixel((1, 2), (173, 98, 40, 128))
        image.save(buffer, format="PNG")
    png = buffer.getvalue()
    encoded = base64.b64encode(png).decode("ascii")
    source = root / "customer.svg"
    source.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" width="200" height="100" '
        'viewBox="-23 -19 200 100" fill="#333f49">'
        '<g id="sunset" transform="translate(4 3)">'
        '<image id="photo" x="-23" y="-19" width="160" height="80" '
        f'preserveAspectRatio="none" xlink:href="data:image/png;base64,{encoded}"/>'
        '</g><g id="slate">'
        f'<path id="foreground" fill-rule="evenodd" d="{_PATH}"/>'
        "</g></svg>",
        encoding="utf-8",
    )
    return source, png


def _config() -> dict[str, str]:
    return {
        "variant": "artwork.default",
        "artwork_representation": "hybrid",
        "artwork_processing": "none",
    }


def _shape_configuration(*, explicit: bool) -> dict[str, object]:
    result: dict[str, object] = {
        "variant": "shape.coaster",
        "shape_artwork_scale": 0.8,
        "shape_artwork_offset_x": 2.0,
    }
    if explicit:
        result["product_dependencies"] = {
            "hybrid_svg": {"artifact": ARTIFACT, "realization": "selected"}
        }
    return result


def _displays(path: Path) -> tuple[SVGDisplays, dict[str, Any], dict[str, Any]]:
    records = read_svg_displays(path, "Hybrid")
    image = next(display for display in records.displays if display["type"] == "BITMAP")
    vector = next(
        display
        for display in records.displays
        if display["type"] == "PATH" and display["name"].endswith("foreground")
    )
    return records, image, vector


@pytest.mark.parametrize("explicit", [False, True])
def test_hybrid_svg_registration_and_shape_fit(tmp_path: Path, explicit: bool) -> None:
    source, png = _source(tmp_path)
    original = source.read_bytes()
    producer = "selected" if explicit else "artwork_default"
    configure(
        tmp_path,
        source,
        {
            producer: _config(),
            "unrelated": _config(),
            "coaster": _shape_configuration(explicit=explicit),
        },
    )
    upstream = svg_plan(tmp_path, producer)
    target, artwork_svg = svg_target(upstream)
    assert [stage.name for stage in upstream.stages] == ["hybrid_source"]

    shape = svg_plan(tmp_path, "coaster")
    _, shape_svg = svg_target(shape)
    assert_planar_only(shape)
    assert [
        dependency.product_ref
        for dependency in shape.planned_product_dependencies
        if dependency.product_ref.model == "artwork"
    ] == [target]

    execute_dependency_build(shape)
    assert source.read_bytes() == original
    assert embedded_png(artwork_svg) == embedded_png(shape_svg) == png
    root = ET.parse(artwork_svg).getroot()
    assert root.get("viewBox") == "-23 -19 200 100"
    assert root.get("width") == "100mm"
    assert root.get("height") == "50mm"

    standalone, original_image, original_vector = _displays(artwork_svg)
    records, image, vector = _displays(shape_svg)
    assert standalone.images[original_image["resourcePath"]] == png
    assert records.images[image["resourcePath"]] == png
    assert vector["originColor"] == original_vector["originColor"] == "#333f49"
    assert vector["fillRule"] == "evenodd"
    assert vector["dPath"] == original_vector["dPath"] == _PATH
    assert image["zOrder"] < vector["zOrder"]
    # Relative placement is invariant under the common page fit, even with
    # nonzero viewBox origin, group translation, and a Shape offset.
    ratio = image["width"] / original_image["width"]
    assert ratio > 0
    for axis in ("x", "y"):
        assert vector[axis] - image[axis] == pytest.approx(
            (original_vector[axis] - original_image[axis]) * ratio
        )
    assert vector["width"] == pytest.approx(original_vector["width"] * ratio)
    assert vector["height"] == pytest.approx(original_vector["height"] * ratio)

    producer_root = artwork_svg.parent.parent
    assert not (producer_root.parent / "unrelated").exists()
    assert not (producer_root / "10-prepare").exists()
    assert not (producer_root / "20-raster").exists()
    assert not (producer_root / "30-vector").exists()
    assert not (shape_svg.parent.parent / "30-extrude").exists()
    before = (artwork_svg.stat().st_mtime_ns, shape_svg.stat().st_mtime_ns)
    execute_dependency_build(svg_plan(tmp_path, "coaster"))
    assert (artwork_svg.stat().st_mtime_ns, shape_svg.stat().st_mtime_ns) == before

    # A vector-only source edit must propagate without replacing the bitmap.
    source.write_text(original.decode().replace("H17", "H19"), encoding="utf-8")
    execute_dependency_build(svg_plan(tmp_path, "coaster"))
    _, _, updated = _displays(shape_svg)
    assert updated["dPath"] == _PATH.replace("H17", "H19")
    assert embedded_png(shape_svg) == png


def test_native_xs_preserves_hybrid_displays_and_bitmap_resource(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, png = _source(tmp_path)
    configure(
        tmp_path,
        source,
        {"artwork_default": _config(), "coaster": _shape_configuration(explicit=False)},
    )
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(
        cli,
        ["xs", "--device", "x1", "--output", "hybrid.xs", f"Sunset={ARTIFACT}:coaster"],
    )
    assert result.exit_code == 0, result.output
    with ZipFile(tmp_path / "hybrid.xs") as archive:
        project = json.loads(archive.read("project.json"))
        canvas = project["activeCanvasId"]
        displays = json.loads(archive.read(f"canvases/{canvas}/displays-0.json"))["displays"]
        bitmap = next(item for item in displays if item["type"] == "BITMAP")
        foreground = next(item for item in displays if item["name"].endswith("foreground"))
        assert foreground["type"] == "PATH" and foreground["isFill"]
        assert bitmap["zOrder"] < foreground["zOrder"]
        assert archive.read(bitmap["resourcePath"]) == png


@pytest.mark.parametrize("realization", ["artwork_default", "coaster"])
def test_hybrid_is_ineligible_for_3mf(tmp_path: Path, realization: str) -> None:
    source, _ = _source(tmp_path)
    configure(
        tmp_path,
        source,
        {"artwork_default": _config(), "coaster": _shape_configuration(explicit=False)},
    )
    with pytest.raises(BuildPlanError, match=r"(?i)hybrid"):
        create_artifact_build_plans(
            ARTIFACT, realization=realization, product="3mf", project_root=tmp_path
        )


def test_explicit_hybrid_role_rejects_vector_producer(tmp_path: Path) -> None:
    source, _ = _source(tmp_path)
    configure(
        tmp_path,
        source,
        {
            "selected": {"variant": "artwork.default"},
            "coaster": _shape_configuration(explicit=True),
        },
    )
    with pytest.raises(BuildPlanError, match=r"(?i)representation"):
        svg_plan(tmp_path, "coaster")
