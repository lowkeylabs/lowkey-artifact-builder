"""Visible native SVG strokes participate in the registered Artwork contract."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from lowkey_artifact_builder.model.models.artwork.stages import extrude, prepare, raster, vector
from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    _collect_paths,
    _filled_region,
    validate_nonoverlapping_colors,
)

NS = "http://www.w3.org/2000/svg"
BUG02 = Path(__file__).resolve().parents[2] / "assets" / "bug02.svg"
type RGB = tuple[int, int, int]

BLUE: RGB = (0, 0, 255)
RED: RGB = (255, 0, 0)
GREEN: RGB = (0, 255, 0)
BLACK: RGB = (0, 0, 0)


def _regions(trace: Path) -> dict[RGB, BaseGeometry]:
    tree = ET.parse(trace)
    objects = raster._native_svg_objects(tree)
    validate_nonoverlapping_colors(tree, objects)
    indexed = _collect_paths(tree.getroot())
    regions: dict[RGB, list[BaseGeometry]] = {}
    for object_id, color in objects:
        element, matrix, rule = indexed[object_id]
        assert element.get("stroke", "none") == "none"
        region = _filled_region(element, matrix, rule)
        assert region is not None and not region.is_empty
        regions.setdefault(color, []).append(region)
    return {color: unary_union(parts) for color, parts in regions.items()}


def _prepare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str) -> tuple[Path, Path]:
    source = tmp_path / "source.svg"
    source.write_text(f'<svg xmlns="{NS}" viewBox="0 0 100 100">{content}</svg>', encoding="utf-8")

    def fake_envelope(source_path: Path, output: Path, *, mode: str) -> None:
        assert source_path == source
        assert mode == "alpha"
        output.write_text(f'<svg xmlns="{NS}"/>', encoding="utf-8")

    monkeypatch.setattr(prepare, "_derive_svg_envelope", fake_envelope)
    before = source.read_bytes()
    trace = tmp_path / "trace.svg"
    prepare._prepare_svg_source(source, trace, tmp_path / "envelope.svg", envelope_mode="alpha")
    assert source.read_bytes() == before
    return source, trace


@pytest.mark.parametrize(
    ("shape", "bounds", "interior"),
    [
        ('<circle cx="20" cy="20" r="10"/>', (9, 9, 31, 31), (20, 20)),
        ('<ellipse cx="20" cy="20" rx="10" ry="5"/>', (9, 14, 31, 26), (20, 20)),
        ('<rect x="10" y="10" width="20" height="10"/>', (9, 9, 31, 21), (20, 15)),
        ('<rect x="10" y="10" width="20" height="10" rx="3"/>', (9, 9, 31, 21), (20, 15)),
        ('<line x1="10" y1="10" x2="30" y2="10"/>', (10, 9, 30, 11), (20, 15)),
        ('<polyline points="10,10 30,10 30,20"/>', (10, 9, 31, 20), (20, 15)),
        ('<polygon points="10,10 30,10 30,20 10,20"/>', (9, 9, 31, 21), (20, 15)),
        ('<path d="M10 10 H30 V20"/>', (10, 9, 31, 20), (20, 15)),
    ],
)
def test_stroke_only_shapes_preserve_holes_and_bounds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    shape: str,
    bounds: tuple[float, float, float, float],
    interior: tuple[float, float],
) -> None:
    _, trace = _prepare(
        tmp_path, monkeypatch, f'<g fill="none" stroke="#00f" stroke-width="2">{shape}</g>'
    )
    regions = _regions(trace)
    assert set(regions) == {BLUE}
    assert regions[BLUE].bounds == pytest.approx(bounds, abs=0.01)
    assert not regions[BLUE].covers(Point(*interior))


@pytest.mark.parametrize(
    ("cap", "bounds", "corner"),
    [
        ("butt", (10, 8, 30, 12), False),
        ("round", (8, 8, 32, 12), False),
        ("square", (8, 8, 32, 12), True),
    ],
)
def test_stroke_caps(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    cap: str,
    bounds: tuple[float, float, float, float],
    corner: bool,
) -> None:
    _, trace = _prepare(
        tmp_path,
        monkeypatch,
        f'<path fill="none" stroke="black" stroke-width="4" stroke-linecap="{cap}" d="M10 10 H30"/>',
    )
    region = _regions(trace)[BLACK]
    assert region.bounds == pytest.approx(bounds, abs=0.01)
    assert region.covers(Point(8.2, 8.2)) == corner


@pytest.mark.parametrize(
    ("join", "limit", "outer_corner", "round_corner"),
    [
        ("miter", "4", True, True),
        ("miter", "1", False, False),
        ("bevel", "4", False, False),
        ("round", "4", False, True),
    ],
)
def test_stroke_joins_and_miter_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    join: str,
    limit: str,
    outer_corner: bool,
    round_corner: bool,
) -> None:
    _, trace = _prepare(
        tmp_path,
        monkeypatch,
        f'<path fill="none" stroke="#00f" stroke-width="4" stroke-linejoin="{join}" '
        f'stroke-miterlimit="{limit}" d="M10 10 H30 V30"/>',
    )
    region = _regions(trace)[BLUE]
    assert region.covers(Point(31.8, 8.2)) == outer_corner
    assert region.covers(Point(31.3, 8.7)) == round_corner


def test_inherited_style_and_nonuniform_transform(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source, trace = _prepare(
        tmp_path,
        monkeypatch,
        '<g fill="none" transform="translate(10 20) scale(2 3)" '
        'style="stroke:#00f;stroke-width:2;stroke-linecap:square">'
        '<path id="first" style="stroke:#f00;stroke-linecap:butt" d="M5 5 H15"/>'
        '<path id="second" d="M5 15 H15"/></g>',
    )
    regions = _regions(trace)
    assert regions[RED].bounds == pytest.approx((20, 32, 40, 38))
    assert regions[BLUE].bounds == pytest.approx((18, 62, 42, 68))
    assert regions[RED].area == pytest.approx(120)
    assert regions[BLUE].area == pytest.approx(144)
    first = trace.read_bytes()
    prepare._prepare_svg_source(source, trace, tmp_path / "envelope.svg", envelope_mode="alpha")
    assert trace.read_bytes() == first


@pytest.mark.parametrize(
    ("order", "red_area", "blue_area"), [("normal", 256, 320), ("stroke fill", 400, 176)]
)
def test_stroke_and_fill_participate_in_visible_color_partition(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    order: str,
    red_area: float,
    blue_area: float,
) -> None:
    _, trace = _prepare(
        tmp_path,
        monkeypatch,
        '<path id="base" fill="#0f0" d="M0 0H50V50H0Z"/>'
        '<path id="mixed" fill="#f00" stroke="#00f" stroke-width="4" '
        f'paint-order="{order}" d="M10 10H30V30H10Z"/>',
    )
    regions = _regions(trace)
    assert regions[GREEN].area == pytest.approx(1924)
    assert regions[RED].area == pytest.approx(red_area)
    assert regions[BLUE].area == pytest.approx(blue_area)
    assert regions[RED].covers(Point(20, 20))
    assert regions[BLUE].covers(Point(9, 20))
    assert regions[GREEN].covers(Point(2, 2))


def test_relative_move_and_open_subpaths_do_not_acquire_closing_strokes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, trace = _prepare(
        tmp_path,
        monkeypatch,
        '<path fill="none" stroke="#00f" stroke-width="2" d="M10 10 H20 V20 m10 0 h10 v10"/>',
    )
    region = _regions(trace)[BLUE]
    assert region.covers(Point(15, 10))
    assert region.covers(Point(35, 20))
    assert not region.covers(Point(15, 15))
    assert not region.covers(Point(25, 20))


@pytest.mark.parametrize(
    ("attribute", "diagnostic"),
    [
        ('stroke-opacity="0.5"', "stroke-opacity"),
        ('stroke-dasharray="2 1"', "stroke-dasharray"),
        ('vector-effect="non-scaling-stroke"', "vector-effect"),
        ('stroke-width="10%"', "stroke-width"),
    ],
)
def test_unsupported_stroke_policies_fail_explicitly(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    attribute: str,
    diagnostic: str,
) -> None:
    with pytest.raises(prepare.PrepareError, match=diagnostic):
        _prepare(
            tmp_path, monkeypatch, f'<path stroke="#00f" fill="none" {attribute} d="M10 10 H20"/>'
        )


@pytest.mark.slow
def test_bug02_registers_the_boundary_touching_stroked_circle(tmp_path: Path) -> None:
    """Actual Prepare/Raster/Vector reproduction, including the envelope hole."""
    before = BUG02.read_bytes()
    trace, envelope = tmp_path / "trace.svg", tmp_path / "envelope.svg"
    prepare._prepare_svg_source(BUG02, trace, envelope, envelope_mode="alpha")

    raster_manifest = tmp_path / "raster.json"
    raster._write_native_svg_manifest(trace, raster_manifest, ET.parse(trace))
    vector_manifest = tmp_path / "vector" / "products.json"
    vector_manifest.parent.mkdir()
    vector._execute_native_svg(
        raster_manifest,
        envelope,
        vector_manifest,
        json.loads(raster_manifest.read_text(encoding="utf-8")),
    )

    regions = _regions(vector_manifest.parent / "color-1.svg")
    assert set(regions) == {BLACK}
    ring = regions[BLACK]
    assert ring.bounds == pytest.approx((0, 0, 600, 600), abs=0.01)
    assert ring.area == pytest.approx(math.pi * (300**2 - 295**2), rel=0.001)
    assert ring.covers(Point(300, 2.5))
    assert not ring.covers(Point(300, 300))
    assert extrude._envelope_bounds(vector_manifest.parent / "envelope.svg") == pytest.approx(
        (0, 0, 600, 600), abs=1
    )
    assert BUG02.read_bytes() == before
