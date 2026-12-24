"""Name-tag SVG production with independently fitted registered name geometry."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.tools.inkscape import query_all


@pytest.mark.slow
@pytest.mark.parametrize("name", ["Bob", "Christopher"])
def test_name_tag_outline_fits_upper_band_and_keeps_contact_below(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    card = tmp_path / "card"
    card.mkdir()
    (card / "artifact.toml").write_text(
        '[realizations.shape_name_tag]\nvariant = "shape.name_tag"\n'
        "[realizations.shape_name_tag.parameters.shape_field]\n"
        f'preferred_name = "{name}"\nformatted_name = "{name} Example"\n'
        'organization = ["Example Studio"]\nwebsite = ["https://example.test"]\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(card)
    result = CliRunner().invoke(cli, ["build", "--realization=shape_name_tag", "--product=svg"])
    assert result.exit_code == 0, (result.output, result.exception)
    path = next(
        candidate
        for candidate in card.rglob("*.svg")
        if ET.parse(candidate).getroot().find(".//*[@id='field-preferred-name']") is not None
        and ET.parse(candidate).getroot().get("width") == "86.36mm"
    )
    root = ET.parse(path).getroot()
    assert root.get("height") == "53.34mm"
    assert root.find(".//*[@id='cut-contour']") is None
    assert root.find(".//*[@id='border-fill']") is None
    assert root.find(".//*[@id='artwork-region-fill']") is None
    assert root.find(".//*[@id='qr-dark']") is None
    assert root.find(".//{http://www.w3.org/2000/svg}text") is None

    boxes = query_all(path)
    prominent = boxes["field-preferred-name"]
    assert 8.0 - 0.02 <= prominent["height"] <= 14.0 + 0.02
    assert prominent["x"] + prominent["width"] / 2 == pytest.approx(86.36 / 2, abs=0.05)
    assert prominent["y"] >= 0
    assert prominent["y"] + prominent["height"] < 53.34 / 3 + 0.5
    for field in ("identity", "organization", "electronic"):
        assert boxes[f"field-{field}"]["y"] > prominent["y"] + prominent["height"]
