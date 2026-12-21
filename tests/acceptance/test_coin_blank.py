"""Single-face engraving and optional stock cutting for a circular coin blank."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli

SVG = "http://www.w3.org/2000/svg"


@pytest.mark.slow
def test_coin_blank_svg_preserves_registered_circle_and_independent_qr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    artifact = tmp_path / "coin"
    artifact.mkdir()
    (artifact / "artifact.toml").write_text(
        '[realizations.shape_coin.parameters]\n'
        'shape_qr_payload = "https://example.test"\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(artifact)
    runner = CliRunner()

    result = runner.invoke(cli, ["build", "--realization=shape_coin", "--product=svg"])
    assert result.exit_code == 0, (result.output, result.exception)
    published = artifact / "shape_coin.svg"
    root = ET.parse(published).getroot()
    assert root.get("width") == "89mm"
    assert root.get("height") == "89mm"
    assert root.find(".//*[@id='cut-contour']") is None
    assert root.find(".//*[@id='artwork-region-fill']") is None
    assert root.find(".//*[@id='border-fill']") is None
    assert root.find(".//*[@id='qr-light']") is not None
    assert root.find(".//*[@id='qr-dark']") is not None

    composition = artifact / "shape" / "shape_coin" / "20-compose" / "composition.svg"
    circle = ET.parse(composition).getroot().find(".//*[@id='shape-boundary']")
    assert circle is not None
    assert circle.tag == f"{{{SVG}}}circle"
    assert float(circle.get("r", "0")) == pytest.approx(0.5)

    result = runner.invoke(
        cli,
        ["config", "--realization=shape_coin", "--parameters=shape_svg_cut_contour=true"],
    )
    assert result.exit_code == 0, (result.output, result.exception)
    result = runner.invoke(cli, ["build", "--realization=shape_coin", "--product=svg"])
    assert result.exit_code == 0, (result.output, result.exception)
    cut = ET.parse(published).getroot()
    assert cut.get("width") == "89mm"
    assert cut.get("height") == "89mm"
    assert cut.find(".//*[@id='cut-contour']") is not None
    assert cut.find(".//*[@id='artwork-region-fill']") is None
    assert cut.find(".//*[@id='qr-dark']") is not None
    assert not (artifact / "shape" / "shape_coin" / "30-extrude").exists()
    assert not (artifact / "shape" / "shape_coin" / "40-package").exists()
