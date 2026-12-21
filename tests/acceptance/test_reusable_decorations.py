"""Reuse an authored scrollwork motif through ordinary SHAPE SVG manufacturing."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli


@pytest.mark.slow
def test_reusable_scrollwork_in_standalone_artifact(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    artifact = tmp_path / "coaster"
    artifact.mkdir()
    source = artifact / "scrollwork.svg"
    original = (
        '<svg xmlns="http://www.w3.org/2000/svg">'
        '<path d="M0 10 C0 0 18 0 18 10 C18 16 8 16 8 10" '
        'fill="none" stroke="#333333" stroke-width="1" stroke-linecap="round"/>'
        "</svg>"
    )
    source.write_text(original, encoding="utf-8")
    (artifact / "artifact.toml").write_text(
        '[realizations.decorated]\nvariant = "shape.coaster"\n'
        '[realizations.decorated.parameters]\nshape_decoration_source = "scrollwork.svg"\n'
        "shape_svg_background_fills = false\n"
        "[realizations.decorated.parameters.shape_decoration_instances.left]\n"
        "size = 10\nx = -25\n"
        "[realizations.decorated.parameters.shape_decoration_instances.right]\n"
        "size = 10\nx = 25\nrotation = 180\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(artifact)
    runner = CliRunner()
    result = runner.invoke(cli, ["build", "--realization=decorated", "--product=svg"])
    assert result.exit_code == 0, (result.output, result.exception)
    published = artifact / "decorated.svg"
    root = ET.parse(published).getroot()
    assert root.get("width") == "89mm"
    assert root.find(".//*[@id='cut-contour']") is not None
    assert root.find(".//*[@id='decoration-left']") is not None
    assert root.find(".//*[@id='decoration-right']") is not None
    assert root.find(".//*[@id='artwork-region-fill']") is None
    assert source.read_text(encoding="utf-8") == original
    first = published.read_bytes()

    source.write_text(original.replace("#333333", "#777777"), encoding="utf-8")
    result = runner.invoke(cli, ["build", "--realization=decorated", "--product=svg"])
    assert result.exit_code == 0, (result.output, result.exception)
    assert published.read_bytes() != first
    assert "#777777" in published.read_text(encoding="utf-8")
