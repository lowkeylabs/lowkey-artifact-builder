"""Manufacturing acceptance regressions discovered during Phase 4.6."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.engine.artifact_build import create_artifact_build_plans
from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.engine.plan import BuildPlanError

from .test_artwork_svg_manufacturing import (
    ARTIFACT,
    configure,
    raster_config,
    raster_source,
    svg_plan,
    svg_target,
    vector_source,
)


def _shape_config(representation: str) -> dict[str, object]:
    return {
        "variant": "shape.coaster",
        "shape_size": 89.0,
        "shape_outer_ridge_width": 0.0,
        "shape_inner_ridge_width": 2.0,
        "product_dependencies": {
            f"{representation}_svg": {"artifact": ARTIFACT, "realization": "producer"}
        },
    }


@pytest.mark.parametrize("representation", ["raster", "vector"])
def test_shape_3mf_applicability(tmp_path: Path, representation: str) -> None:
    source = raster_source(tmp_path) if representation == "raster" else vector_source(tmp_path)
    producer = raster_config() if representation == "raster" else {"variant": "artwork.vector"}
    configure(tmp_path, source, {"producer": producer, "consumer": _shape_config(representation)})
    if representation == "raster":
        with pytest.raises(BuildPlanError, match=r"(?i)raster"):
            create_artifact_build_plans(
                ARTIFACT, realization="consumer", product="3mf", project_root=tmp_path
            )
    else:
        assert create_artifact_build_plans(
            ARTIFACT, realization="consumer", product="3mf", project_root=tmp_path
        )
    assert svg_plan(tmp_path, "consumer")


@pytest.mark.parametrize("consumer", ["producer", "consumer"])
def test_raster_3mf_cli_diagnostic(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, consumer: str
) -> None:
    configure(
        tmp_path,
        raster_source(tmp_path),
        {"producer": raster_config(), "consumer": _shape_config("raster")},
    )
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(
        cli, ["build", ARTIFACT, "--realization", consumer, "--product", "3mf", "--dry-run"]
    )
    assert result.exit_code != 0
    assert "raster" in result.output.lower()
    assert "3mf" in result.output.lower()
    assert "traceback" not in result.output.lower()
    assert result.exception is None or isinstance(result.exception, SystemExit)


@pytest.mark.slow
@pytest.mark.parametrize("variant", ["vector", "charm", "earrings", "shape-vector", "shape-raster"])
def test_svg_identifiers_are_unique(tmp_path: Path, variant: str) -> None:
    if variant.startswith("shape-"):
        representation = variant.removeprefix("shape-")
        source = raster_source(tmp_path) if representation == "raster" else vector_source(tmp_path)
        producer = raster_config() if representation == "raster" else {"variant": "artwork.vector"}
        consumer = _shape_config(representation)
        consumer.update(shape_top_border_label_text="TOP", shape_bottom_border_label_text="BOTTOM")
        configure(tmp_path, source, {"producer": producer, "output": consumer})
    else:
        configure(tmp_path, vector_source(tmp_path), {"output": {"variant": f"artwork.{variant}"}})
    plan = svg_plan(tmp_path, "output")
    _, path = svg_target(plan)
    execute_dependency_build(plan)
    root = ET.parse(path).getroot()
    ids = Counter(element.attrib["id"] for element in root.iter() if "id" in element.attrib)
    assert not {name: count for name, count in ids.items() if count > 1}


@pytest.mark.slow
@pytest.mark.parametrize("representation", ["raster", "vector"])
def test_canonical_svg_default_presentation_size(tmp_path: Path, representation: str) -> None:
    source = raster_source(tmp_path) if representation == "raster" else vector_source(tmp_path)
    config = raster_config() if representation == "raster" else {"variant": "artwork.vector"}
    configure(tmp_path, source, {"output": config})
    plan = svg_plan(tmp_path, "output")
    _, path = svg_target(plan)
    execute_dependency_build(plan)
    root = ET.parse(path).getroot()
    width, height = root.attrib["width"], root.attrib["height"]
    assert width.endswith("mm") and height.endswith("mm")
    w, h = float(width[:-2]), float(height[:-2])
    assert max(w, h) == pytest.approx(100.0)
    assert w / h == pytest.approx(19 / 13 if representation == "raster" else 1.0)


@pytest.mark.slow
@pytest.mark.parametrize(
    "width,style", [(0.0, "integrated"), (0.0, "separate"), (2.0, "integrated")]
)
def test_circle_base_respects_shape_envelope(tmp_path: Path, width: float, style: str) -> None:
    config = _shape_config("vector")
    config.update(
        shape_outer_ridge_width=width,
        shape_outer_ridge_style=style,
        shape_outer_ridge_raise=0.0,
        shape_top_border_label_text="TOP",
        shape_bottom_border_label_text="BOTTOM",
    )
    configure(
        tmp_path,
        vector_source(tmp_path),
        {
            "producer": {"variant": "artwork.vector"},
            "consumer": config,
        },
    )
    plans = create_artifact_build_plans(
        ARTIFACT, realization="consumer", product="3mf", project_root=tmp_path
    )
    assert len(plans) == 1
    plan = plans[0]
    execute_dependency_build(plan)
    path = next(p.path for stage in plan.stages for p in stage.products if p.path.suffix == ".3mf")
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("3D/3dmodel.model"))
    ns = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
    objects = {obj.attrib["id"]: obj for obj in root.iter(f"{ns}object")}
    items = list(root.iter(f"{ns}item"))
    assert items
    # The current package writes directly positioned meshes, not instances.
    # Fail explicitly if that representation changes rather than measuring
    # untransformed resource vertices as assembled geometry.
    assert all("transform" not in item.attrib for item in items)
    meshes = [objects[item.attrib["objectid"]] for item in items]
    assert all(obj.find(f"{ns}mesh") is not None for obj in meshes)
    base = next(obj for obj in meshes if obj.get("name", "").split(" - ")[0] == "base")
    border = next(obj for obj in meshes if obj.get("name", "").split(" - ")[0] == "border-fill")
    vertices = [vertex for obj in meshes for vertex in obj.iter(f"{ns}vertex")]
    assert vertices
    for axis in ("x", "y"):
        values = [float(vertex.attrib[axis]) for vertex in vertices]
        assert max(values) - min(values) == pytest.approx(89.0, abs=0.15)
        assert (max(values) + min(values)) / 2 == pytest.approx(0.0, abs=0.15)
        base_values = [float(vertex.attrib[axis]) for vertex in base.iter(f"{ns}vertex")]
        assert base_values
        assert min(base_values) >= -44.65
        assert max(base_values) <= 44.65
        if width == 0.0:
            # Border Fill owns the outer annulus when no Outer Ridge exists.
            border_values = [float(vertex.attrib[axis]) for vertex in border.iter(f"{ns}vertex")]
            assert border_values
            assert max(border_values) - min(border_values) == pytest.approx(89.0, abs=0.15)
    for vertex in vertices:
        x, y = float(vertex.attrib["x"]), float(vertex.attrib["y"])
        assert x * x + y * y <= 44.65**2
