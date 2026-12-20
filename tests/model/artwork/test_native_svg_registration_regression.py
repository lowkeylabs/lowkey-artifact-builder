"""Native SVG partition and envelope registration regressions."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterable
from pathlib import Path

import pytest
from PIL import Image
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry

from lowkey_artifact_builder.model.models.artwork.stages import (
    extrude,
    prepare,
    raster,
    vector,
)
from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    _collect_paths,
    _filled_region,
    validate_nonoverlapping_colors,
)

NS = "http://www.w3.org/2000/svg"
SURFER = Path(__file__).resolve().parents[2] / "assets" / "leonard-surfer.svg"


def _prepared_regions(
    source: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, BaseGeometry]:
    """Exercise Prepare's native path partition independently of rendering."""

    def fake_envelope(source_path: Path, output: Path, *, mode: str) -> None:
        assert source_path == source
        assert mode == "alpha"
        output.write_text(f'<svg xmlns="{NS}"/>', encoding="utf-8")

    monkeypatch.setattr(prepare, "_derive_svg_envelope", fake_envelope)
    trace = tmp_path / "trace.svg"
    prepare._prepare_svg_source(
        source, trace, tmp_path / "envelope.svg", envelope_mode="alpha"
    )

    tree = ET.parse(trace)
    validate_nonoverlapping_colors(tree, raster._native_svg_objects(tree))
    regions: dict[str, BaseGeometry] = {}
    for object_id, (element, matrix, rule) in _collect_paths(tree.getroot()).items():
        region = _filled_region(element, matrix, rule)
        assert region is not None
        assert not region.is_empty
        regions[object_id] = region

    return regions


@pytest.mark.slow
def test_nearly_closed_native_subpath_keeps_visible_fill(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SVG filling closes open contours even when the gap is subnanometric."""
    source = tmp_path / "source.svg"
    source.write_text(
        f'<svg xmlns="{NS}" viewBox="0 0 20 20">'
        '<path id="background" fill="#006f95" d="M0 0H20V20H0Z"/>'
        '<path id="foreground" fill="#ffffff" '
        'd="M5 5 L15 5 L15 15 L5 15 L5 5.0000000001"/>'
        "</svg>",
        encoding="utf-8",
    )

    regions = _prepared_regions(source, tmp_path, monkeypatch)

    assert regions["foreground"].area == pytest.approx(100)
    assert regions["background"].area == pytest.approx(300)
    assert regions["foreground"].covers(Point(10, 10))
    assert not regions["background"].covers(Point(10, 10))


@pytest.mark.slow
def test_leonard_surfer_preserves_authored_white_interiors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Check actual surfer and board interiors, not just total color count."""
    before = SURFER.read_bytes()
    regions = _prepared_regions(SURFER, tmp_path, monkeypatch)

    # These source-coordinate points are white in the original rendered
    # artwork, but blue in the defective Phase 6C output.
    for x, y in ((190.5, 10.5), (260.5, 100.5), (250.5, 175.5)):
        point = Point(x, y)
        assert regions["white-shapes"].covers(point)
        assert not regions["blue-shapes"].covers(point)

    # A known blue point must remain blue.
    assert regions["blue-shapes"].covers(Point(300.5, 250.5))
    assert not regions["white-shapes"].covers(Point(300.5, 250.5))
    assert SURFER.read_bytes() == before


@pytest.mark.parametrize(
    ("view_box", "aspect", "size", "pixel_bounds", "authored_bounds", "registered_bounds"),
    [
        (
            "5 -110 514 514",
            "",
            (1200, 1200),
            (0, 0, 1200, 1200),
            (5, -110, 519, 404),
            (0, 0, 514, 514),
        ),
        (
            "10 -20 100 50",
            "",
            (300, 300),
            (30, 90, 270, 210),
            (20, -15, 100, 25),
            (10, 30, 90, 70),
        ),
        (
            "10 -20 100 50",
            ' preserveAspectRatio="none"',
            (300, 300),
            (30, 30, 270, 270),
            (20, -15, 100, 25),
            (10, 30, 90, 70),
        ),
        (
            "10 -20 100 50",
            ' preserveAspectRatio="xMaxYMax meet"',
            (300, 300),
            (30, 165, 270, 285),
            (20, -15, 100, 25),
            (10, 30, 90, 70),
        ),
        (
            "10 -20 100 50",
            ' preserveAspectRatio="xMidYMid slice"',
            (300, 300),
            (30, 30, 270, 270),
            (40, -15, 80, 25),
            (30, 30, 70, 70),
        ),
    ],
)
def test_native_envelope_registers_in_authored_coordinates(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    view_box: str,
    aspect: str,
    size: tuple[int, int],
    pixel_bounds: tuple[int, int, int, int],
    authored_bounds: tuple[float, float, float, float],
    registered_bounds: tuple[float, float, float, float],
) -> None:
    """Viewport resolution and origin must not change physical placement."""
    source = tmp_path / "source.svg"
    source.write_text(
        f'<svg xmlns="{NS}" viewBox="{view_box}" '
        f'width="{size[0]}" height="{size[1]}"{aspect}/>',
        encoding="utf-8",
    )

    def fake_run(source_path: Path, *, actions: Iterable[str]) -> str:
        assert source_path == source
        output = next(a.partition(":")[2] for a in actions if a.startswith("export-filename:"))
        image = Image.new("RGBA", size)
        image.paste((0, 111, 149, 255), pixel_bounds)
        image.save(output)
        return ""

    monkeypatch.setattr(prepare, "run", fake_run)

    prepared = tmp_path / "prepare" / "envelope.svg"
    prepared.parent.mkdir()
    prepare._derive_svg_envelope(source, prepared, mode="alpha")
    assert extrude._envelope_bounds(prepared) == pytest.approx(authored_bounds)

    registration, crop = vector._native_registration(ET.parse(source))
    registered = tmp_path / "vector" / "envelope.svg"
    vector._register_native_envelope(
        prepared,
        registered,
        registration=registration,
        extent=crop.size,
    )
    assert extrude._envelope_bounds(registered) == pytest.approx(registered_bounds)
