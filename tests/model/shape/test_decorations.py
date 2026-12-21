"""Registered reusable decoration geometry, source freshness and SVG export."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from lowkey_artifact_builder.config import ConfigError, write_artifact_config
from lowkey_artifact_builder.engine import (
    StageContext,
    create_required_fingerprints,
    create_stage_context,
)
from lowkey_artifact_builder.engine.artifact_build import create_artifact_build_plans
from lowkey_artifact_builder.engine.build import materialize_inputs
from lowkey_artifact_builder.model.models.shape.stages import compose, extrude, structure
from lowkey_artifact_builder.model.models.shape.validation import VALIDATORS
from lowkey_artifact_builder.model.validation import validate_configuration
from tests.support.model_parameters import model_test_resolver

SVG = "http://www.w3.org/2000/svg"
MOTIF = (
    f'<svg xmlns="{SVG}" viewBox="0 0 20 10">'
    '<g transform="translate(2 2)" fill="#123456">'
    '<path id="a" d="M0 0 H4 V6 H0 Z"/>'
    '<path id="b" fill="#abcdef" d="M8 0 H16 V6 H8 Z"/>'
    "</g></svg>"
)
INSTANCES = {
    "left": {"size": 12.0, "x": -20.0, "y": 8.0},
    "right": {"size": 16.0, "x": 20.0, "y": -8.0, "rotation": 90.0, "color": "test-black"},
}


def _build(
    directory: Path,
    *,
    motif: str = MOTIF,
    instances: object = INSTANCES,
    artwork_manifest: Path | None = None,
    **overrides: Any,
) -> tuple[Path, Path, dict[str, Any]]:
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / "motif.svg"
    source.write_text(motif, encoding="utf-8")
    resolver = model_test_resolver(
        "shape",
        project_root=directory,
        overrides={
            "shape_size": 80.0,
            "shape_outer_ridge_width": 2.0,
            "shape_decoration_source": "motif.svg",
            "shape_decoration_instances": instances,
            **overrides,
        },
    )
    validate_configuration(resolver, validators=VALIDATORS)
    context = Mock(spec=StageContext)
    context.resolver.side_effect = resolver
    context.resolver.color.side_effect = resolver.color
    structural = directory / "structure.svg"
    context.output.side_effect = {"structure": structural}.__getitem__
    structure.execute(context)
    inputs = {"structure.structure": structural}
    if artwork_manifest is not None:
        inputs["artwork.vector.manifest"] = artwork_manifest
    if resolver("shape_decoration_source"):
        inputs["decoration_source"] = source
    context.has_input.side_effect = inputs.__contains__
    context.input.side_effect = inputs.__getitem__
    outputs = {
        name: directory / file
        for name, file in (
            ("composition", "composition.svg"),
            ("artifact", "artifact.svg"),
            ("manifest", "products.json"),
        )
    }
    context.output.side_effect = outputs.__getitem__
    compose.execute(context)
    return (
        outputs["composition"],
        outputs["artifact"],
        json.loads(outputs["manifest"].read_text(encoding="utf-8")),
    )


def _component(root: ET.Element, name: str) -> ET.Element:
    item = root.find(f".//*[@id='{name}']")
    assert item is not None
    return item


@pytest.mark.parametrize("geometry", ["circle", "rectangle"])
def test_reused_source_preserves_independent_transforms_and_colors(
    tmp_path: Path,
    geometry: str,
) -> None:
    composition, artifact, manifest = _build(
        tmp_path,
        shape_geometry=geometry,
        shape_width=80.0,
        shape_height=50.0,
    )
    registered, physical = ET.parse(composition).getroot(), ET.parse(artifact).getroot()
    assert physical.get("width") == "80mm"
    assert physical.get("height") == ("80mm" if geometry == "circle" else "50mm")
    assert set(manifest["decorations"]) == {"left", "right"}
    for name, colors, dimensions, center in (
        ("left", ["#123456", "#abcdef"], (12.0, 4.5), (-20.0, -8.0)),
        ("right", ["#000000", "#000000"], (6.0, 16.0), (20.0, 8.0)),
    ):
        entry = manifest["decorations"][name]
        box = entry["bounds"]
        assert (box["width"] * 80, box["height"] * 80) == pytest.approx(dimensions)
        assert (
            (box["x"] + box["width"] / 2) * 80,
            (box["y"] + box["height"] / 2) * 80,
        ) == pytest.approx(center)
        group = _component(physical, f"decoration-{name}")
        assert group.get("transform") == _component(registered, f"decoration-{name}").get(
            "transform"
        )
        assert [path.get("fill") for path in group] == colors
        assert all(path.tag == f"{{{SVG}}}path" for path in group)
        assert all(path.get("transform") == "matrix(1 0 0 1 2 2)" for path in group)
        assert [path.get("d") for path in group] == ["M0 0 H4 V6 H0 Z", "M8 0 H16 V6 H8 Z"]
    assert manifest["decorations"]["right"]["matrix"][1] == pytest.approx(0.0125)
    assert _component(physical, "cut-contour") is not None
    with pytest.raises(ValueError, match="SVG only"):
        extrude._load_shape_boundary(composition)


def test_absent_decorations_preserve_existing_svg_and_manifest(tmp_path: Path) -> None:
    _, artifact, manifest = _build(tmp_path, instances={}, shape_decoration_source="")
    assert "decorations" not in manifest
    assert not any(
        node.get("id", "").startswith("decoration-") for node in ET.parse(artifact).getroot()
    )


def test_decoration_svg_is_deterministic_and_preserves_source(tmp_path: Path) -> None:
    _, first, _ = _build(tmp_path / "first")
    _, second, _ = _build(tmp_path / "second", instances=dict(reversed(list(INSTANCES.items()))))
    assert first.read_bytes() == second.read_bytes()
    assert (tmp_path / "first" / "motif.svg").read_text(encoding="utf-8") == MOTIF


def test_solid_stroke_and_primitives_reuse_artwork_geometry(tmp_path: Path) -> None:
    _, artifact, _ = _build(
        tmp_path,
        motif=(
            f'<svg xmlns="{SVG}"><path d="M0 0 H10" fill="none" '
            'stroke="#123456" stroke-width="2"/><circle cx="15" cy="1" r="1" '
            'fill="#abcdef"/></svg>'
        ),
        instances={"center": {"size": 12}},
    )
    group = _component(ET.parse(artifact).getroot(), "decoration-center")
    assert [path.get("fill") for path in group] == ["#123456", "#abcdef"]
    assert all(path.tag == f"{{{SVG}}}path" for path in group)


@pytest.mark.parametrize(
    "instances",
    [
        {"bad": {"size": 0}},
        {"bad": {"size": True}},
        {"bad": {"size": math.nan}},
        {"bad": {"size": 10, "x": math.inf}},
        {"bad": {"size": 10, "rotation": "90"}},
        {"bad": {"size": 10, "unknown": 2}},
        {"bad name": {"size": 10}},
        {},
    ],
)
def test_invalid_decoration_configuration(tmp_path: Path, instances: object) -> None:
    with pytest.raises(ConfigError, match="[Dd]ecoration"):
        _build(tmp_path, instances=instances)


@pytest.mark.parametrize(
    "motif",
    [
        "<svg/>",
        f'<svg xmlns="{SVG}"><image href="file:///image.png"/></svg>',
        f'<svg xmlns="{SVG}"><path d="M0 0 H4 V4 Z" fill="url(#gradient)"/></svg>',
        f'<svg xmlns="{SVG}"><path d="M0 0 H4 V4 Z" opacity=".5"/></svg>',
        f'<svg xmlns="{SVG}"><path d="M0 0 H4" fill="#000"/></svg>',
        f'<svg xmlns="{SVG}"><path d="M0 0 H4 V4 H0 Z" fill="#000"/>'
        '<path d="M1 1 H5 V5 H1 Z" fill="#fff"/></svg>',
    ],
)
def test_unsupported_svg_source_is_rejected(tmp_path: Path, motif: str) -> None:
    with pytest.raises(ValueError, match="decoration SVG"):
        _build(tmp_path, motif=motif)


@pytest.mark.parametrize(
    "instances, message",
    [
        ({"cross": {"size": 20, "x": 35}}, "outside"),
        ({"one": {"size": 20}, "two": {"size": 10}}, "overlaps"),
    ],
)
def test_invalid_placement_is_not_clipped_or_repositioned(
    tmp_path: Path,
    instances: object,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        _build(tmp_path, instances=instances)


def test_qr_quiet_zone_is_reserved(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="overlaps"):
        _build(
            tmp_path,
            instances={"center": {"size": 10}},
            shape_qr_payload="https://example.test",
            shape_qr_size=20.0,
            shape_qr_alignment="centered",
            shape_qr_position=0.0,
        )


def test_occupied_artwork_bounds_are_reserved(tmp_path: Path) -> None:
    artwork = tmp_path / "artwork"
    artwork.mkdir()
    for name in ("component.svg", "envelope.svg"):
        (artwork / name).write_text(
            f'<svg xmlns="{SVG}"><rect x="0" y="0" width="20" height="10"/></svg>',
            encoding="utf-8",
        )
    manifest = artwork / "products.json"
    manifest.write_text(
        json.dumps(
            {
                "registered_extent": 20,
                "envelope": "envelope.svg",
                "products": [
                    {
                        "index": 1,
                        "path": "component.svg",
                        "artifact_color": {
                            "index": 1,
                            "rgb": {"red": 30, "green": 30, "blue": 30},
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="overlaps"):
        _build(
            tmp_path / "shape",
            instances={"center": {"size": 10}},
            artwork_manifest=manifest,
            shape_artwork_scale=0.5,
        )


def test_unknown_logical_color_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="Unknown color"):
        _build(tmp_path, instances={"center": {"size": 10, "color": "not-a-real-color"}})


def test_decoration_input_is_optional_isolated_and_content_fingerprinted(tmp_path: Path) -> None:
    source = tmp_path / "motif.svg"
    source.write_text(MOTIF, encoding="utf-8")
    write_artifact_config(
        "example",
        {
            "model": "shape",
            "realizations": {
                "plain": {"variant": "shape.coaster"},
                "first": {
                    "variant": "shape.coaster",
                    "shape_decoration_source": str(source),
                    "shape_decoration_instances": INSTANCES,
                },
                "second": {
                    "variant": "shape.coaster",
                    "shape_decoration_source": str(source),
                    "shape_decoration_instances": INSTANCES,
                },
            },
        },
        project_root=tmp_path,
    )
    (first,) = create_artifact_build_plans(
        "example",
        realization="first",
        product="svg",
        project_root=tmp_path,
    )
    (second,) = create_artifact_build_plans(
        "example",
        realization="second",
        product="svg",
        project_root=tmp_path,
    )
    (plain,) = create_artifact_build_plans(
        "example",
        realization="plain",
        product="svg",
        project_root=tmp_path,
    )
    assert [stage.name for stage in first.stages] == ["structure", "compose"]
    assert not any(stage.inputs for stage in plain.stages)
    (input_first,) = first.stages[-1].inputs
    (input_second,) = second.stages[-1].inputs
    assert input_first.source_path == input_second.source_path == source
    assert input_first.path != input_second.path
    context = create_stage_context(
        "example",
        realization="first",
        stage_name="compose",
        project_root=tmp_path,
    )
    assert context.input("decoration_source") == input_first.path
    materialize_inputs(first)
    assert input_first.path.read_bytes() == source.read_bytes()
    before = create_required_fingerprints(first)
    source.write_text(MOTIF.replace("#123456", "#654321"), encoding="utf-8")
    after = create_required_fingerprints(first)
    assert before["structure"] == after["structure"]
    assert before["compose"] != after["compose"]
