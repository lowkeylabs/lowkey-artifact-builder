"""Native SVG painting order at the Prepare/Raster boundary."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from lowkey_artifact_builder.model.models.artwork.stages import prepare, raster
from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    _collect_paths,
    _filled_region,
    validate_nonoverlapping_colors,
)

NS = "http://www.w3.org/2000/svg"


def _prepare(source: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    def envelope(source_path: Path, output: Path, *, mode: str) -> None:
        assert source_path == source
        assert mode == "alpha"
        output.write_text(f'<svg xmlns="{NS}"/>', encoding="utf-8")

    monkeypatch.setattr(prepare, "_derive_svg_envelope", envelope)
    trace = tmp_path / "trace.svg"
    prepare._prepare_svg_source(source, trace, tmp_path / "envelope.svg", envelope_mode="alpha")
    return trace


def _source(tmp_path: Path, paths: str) -> Path:
    source = tmp_path / "source.svg"
    source.write_text(f'<svg xmlns="{NS}" viewBox="0 0 100 100">{paths}</svg>', encoding="utf-8")
    return source


def _areas(trace: Path) -> dict[str, float]:
    tree = ET.parse(trace)
    objects = raster._native_svg_objects(tree)
    validate_nonoverlapping_colors(tree, objects)
    areas: dict[str, float] = {}
    for object_id, (element, matrix, rule) in _collect_paths(tree.getroot()).items():
        region = _filled_region(element, matrix, rule)
        assert region is not None
        areas[object_id] = region.area
    return areas


@pytest.mark.parametrize("reverse", [False, True])
def test_painting_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reverse: bool) -> None:
    paths = [
        '<path id="red" fill="#f00" d="M0 0H80V80H0Z"/>',
        '<path id="blue" fill="#00f" d="M40 40H100V100H40Z"/>',
    ]
    if reverse:
        paths.reverse()
    source = _source(tmp_path, "".join(paths))
    before = source.read_bytes()
    trace = _prepare(source, tmp_path, monkeypatch)
    assert _areas(trace) == (
        {"red": 6400, "blue": 2000} if reverse else {"red": 4800, "blue": 3600}
    )
    first = trace.read_bytes()
    assert _prepare(source, tmp_path, monkeypatch).read_bytes() == first
    assert source.read_bytes() == before


def test_holes_transforms_and_occlusion(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = _source(
        tmp_path,
        '<path id="hidden" fill="#0f0" d="M0 0H100V100H0Z"/>'
        '<path id="red" fill="#f00" d="M0 0H100V100H0Z"/>'
        '<g transform="translate(20 20)"><path id="blue" fill="#00f" fill-rule="evenodd" '
        'd="M0 0H60V60H0Z M10 10H50V50H10Z"/></g>',
    )
    assert _areas(_prepare(source, tmp_path, monkeypatch)) == {"red": 8000, "blue": 2000}


def test_unsupported_opacity(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = _source(
        tmp_path,
        '<path id="red" fill="#f00" d="M0 0H80V80H0Z"/>'
        '<g opacity="0.5"><path id="blue" fill="#00f" d="M40 40H100V100H40Z"/></g>',
    )
    with pytest.raises(prepare.PrepareError, match="opacity"):
        _prepare(source, tmp_path, monkeypatch)


@pytest.mark.slow
def test_leonard_surfer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = Path(__file__).resolve().parents[2] / "assets" / "leonard-surfer.svg"
    before = source.read_bytes()
    trace = _prepare(source, tmp_path, monkeypatch)
    areas = _areas(trace)
    assert set(areas) == {"blue-shapes", "white-shapes"}
    assert all(area > 0 for area in areas.values())
    assert ET.parse(trace).getroot().get("viewBox") == ET.parse(source).getroot().get("viewBox")
    assert source.read_bytes() == before
