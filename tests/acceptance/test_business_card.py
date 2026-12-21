"""Business-card contact manufacturing through the ordinary SVG build path."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli


@pytest.mark.slow
@pytest.mark.parametrize(("width", "height"), [(86.36, 53.34), (53.34, 86.36)])
def test_business_card_import_and_svg_build(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    width: float,
    height: float,
) -> None:
    card = tmp_path / "card"
    card.mkdir()
    (card / "artifact.toml").write_text(
        f"[parameters]\nshape_width = {width}\nshape_height = {height}\n",
        encoding="utf-8",
    )
    source = tmp_path / "contact.vcard"
    source.write_text(
        "BEGIN:VCARD\nVERSION:4.0\nFN:Jane Example\n"
        "ORG:Example Studio\nEMAIL:jane@example.test\nEND:VCARD\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(card)
    runner = CliRunner()
    result = runner.invoke(
        cli, ["config", "--realization=shape_business_card", f"--vcard={source}"]
    )
    assert result.exit_code == 0, (result.output, result.exception)
    result = runner.invoke(cli, ["build", "--realization=shape_business_card", "--product=svg"])
    assert result.exit_code == 0, (result.output, result.exception)
    roots = [ET.parse(path).getroot() for path in card.rglob("*.svg")]
    svg = next(root for root in roots if root.find(".//*[@id='field-identity']") is not None)
    assert svg.get("width") == f"{width:g}mm"
    assert svg.get("height") == f"{height:g}mm"
    assert svg.find(".//*[@id='cut-contour']") is None
    assert svg.find(".//*[@id='border-fill']") is None
    assert svg.find(".//*[@id='artwork-region-fill']") is None
    assert svg.find(".//*[@id='field-organization']") is not None
    assert svg.find(".//*[@id='field-electronic']") is not None
    assert svg.find(".//*[@id='qr-dark']") is not None
    assert svg.find(".//*[@id='qr-light']") is not None
    assert svg.find(".//{http://www.w3.org/2000/svg}text") is None
    manifests = [
        json.loads(path.read_text(encoding="utf-8")) for path in card.rglob("products.json")
    ]
    manifest = next(item for item in manifests if "fields" in item)
    assert set(manifest["fields"]["components"]) == {"identity", "organization", "electronic"}
