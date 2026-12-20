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


@pytest.mark.parametrize(
    "other_path",
    [
        "",
        '<path id="same-color" fill="#f00" d="M40 40H80V80H40Z"/>',
        '<path id="same-color-overlap" fill="#f00" d="M10 10H30V30H10Z"/>',
        '<path id="different-color" fill="#00f" d="M40 40H80V80H40Z"/>',
    ],
    ids=["single-path", "same-color-disjoint", "same-color-overlap", "different-colors-disjoint"],
)
@pytest.mark.parametrize(
    ("attribute", "definitions", "diagnostic"),
    [
        ('opacity="0"', "", "opacity"),
        ('style="opacity:0.5"', "", "opacity"),
        ('fill-opacity="50%"', "", "fill-opacity"),
        (
            'clip-path="url(#clip)"',
            '<defs><clipPath id="clip"><path d="M0 0H10V10H0Z"/></clipPath></defs>',
            "clip-path",
        ),
        (
            'mask="url(#mask)"',
            '<defs><mask id="mask"><path fill="#fff" d="M0 0H10V10H0Z"/></mask></defs>',
            "mask",
        ),
        (
            'filter="url(#blur)"',
            '<defs><filter id="blur"><feGaussianBlur stdDeviation="2"/></filter></defs>',
            "filter",
        ),
        ('style="mix-blend-mode:multiply"', "", "mix-blend-mode"),
        ('display="none"', "", "display"),
        ('style="visibility:hidden"', "", "visibility"),
        ('class="unresolved-style"', "", "CSS"),
    ],
)
def test_native_compositing_is_validated_even_without_color_overlap(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    other_path: str,
    attribute: str,
    definitions: str,
    diagnostic: str,
) -> None:
    """Unsupported rendering cannot become manufactured geometry via a fast path."""
    source = _source(
        tmp_path,
        definitions
        + f'<g {attribute}><path id="affected" fill="#f00" d="M0 0H20V20H0Z"/></g>'
        + other_path,
    )
    before = source.read_bytes()

    with pytest.raises(prepare.PrepareError, match=diagnostic):
        _prepare(source, tmp_path, monkeypatch)

    assert source.read_bytes() == before
    assert not (tmp_path / "trace.svg").exists()
    assert not (tmp_path / "envelope.svg").exists()


@pytest.mark.parametrize(
    "attribute",
    [
        'opacity="0.5"',
        'fill-opacity="0"',
        'style="opacity:1;fill-opacity:0.5"',
    ],
)
def test_compositing_on_individual_paths_is_validated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, attribute: str
) -> None:
    source = _source(
        tmp_path,
        f'<path id="affected" fill="#f00" {attribute} d="M0 0H20V20H0Z"/>'
        '<path id="visible" fill="#f00" d="M40 40H60V60H40Z"/>',
    )
    with pytest.raises(prepare.PrepareError, match="opacity"):
        _prepare(source, tmp_path, monkeypatch)


def test_compositing_on_the_document_root_is_validated(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "source.svg"
    source.write_text(
        f'<svg xmlns="{NS}" viewBox="0 0 100 100" opacity="0.5">'
        '<path id="shape" fill="#f00" d="M0 0H20V20H0Z"/></svg>',
        encoding="utf-8",
    )
    with pytest.raises(prepare.PrepareError, match="opacity"):
        _prepare(source, tmp_path, monkeypatch)


@pytest.mark.parametrize("second_fill", ["#f00", "#00f"])
def test_opaque_disjoint_geometry_retains_authored_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    second_fill: str,
) -> None:
    """Validation must not rewrite supported disjoint geometry or reject opaque inheritance."""
    source = _source(
        tmp_path,
        '<g opacity="100.0%" fill-opacity="1.000">'
        '<path id="first" fill="#f00" opacity="inherit" d="M0 0H20V20H0Z"/>'
        f'<path id="second" fill="{second_fill}" style="fill-opacity:inherit" '
        'd="M40 40H60V60H40Z"/></g>',
    )
    before = source.read_bytes()
    trace = _prepare(source, tmp_path, monkeypatch)

    source_paths = ET.parse(source).getroot().iter(f"{{{NS}}}path")
    trace_paths = ET.parse(trace).getroot().iter(f"{{{NS}}}path")
    assert [path.attrib for path in trace_paths] == [path.attrib for path in source_paths]
    assert _areas(trace) == {"first": 400, "second": 400}
    assert source.read_bytes() == before


def test_supported_single_color_stroke_remains_valid(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Compositing validation sees normalized strokes, not authored stroke declarations."""
    source = _source(
        tmp_path,
        '<g opacity="1.0"><path id="line" fill="none" stroke="#f00" '
        'stroke-width="2" opacity="inherit" d="M10 10H30"/></g>',
    )
    assert _areas(_prepare(source, tmp_path, monkeypatch)) == {"line": pytest.approx(40)}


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
