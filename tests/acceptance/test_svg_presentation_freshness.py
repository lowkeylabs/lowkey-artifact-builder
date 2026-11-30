"""Presentation-only SVG sizing must not invalidate physical manufacturing."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from lowkey_artifact_builder.engine.artifact_build import create_artifact_build_plans
from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build

from .test_artwork_svg_manufacturing import ARTIFACT, configure, svg_plan, svg_target, vector_source


@pytest.mark.slow
def test_presentation_size_preserves_current_3mf(tmp_path: Path) -> None:
    source = vector_source(tmp_path)

    def configure_size(size: float) -> None:
        configure(
            tmp_path,
            source,
            {"output": {"variant": "artwork.vector", "artwork_svg_size": size}},
        )

    def physical() -> Path:
        plans = create_artifact_build_plans(
            ARTIFACT, realization="output", product="3mf", project_root=tmp_path
        )
        assert len(plans) == 1
        plan = plans[0]
        execute_dependency_build(plan)
        return next(
            p.path for stage in plan.stages for p in stage.products if p.path.suffix == ".3mf"
        )

    def presentation() -> Path:
        plan = svg_plan(tmp_path, "output")
        _, path = svg_target(plan)
        execute_dependency_build(plan)
        return path

    configure_size(100.0)
    svg = presentation()
    model = physical()
    original = (model.read_bytes(), model.stat().st_mtime_ns)
    before = ET.parse(svg).getroot()
    configure_size(125.0)
    after = ET.parse(presentation()).getroot()
    assert before.attrib["viewBox"] == after.attrib["viewBox"]
    assert float(after.attrib["width"].removesuffix("mm")) == pytest.approx(125.0)
    assert physical() == model
    assert (model.read_bytes(), model.stat().st_mtime_ns) == original
