"""Closeout acceptance for source-less rectangular identity Products and XS."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config import get_resolver
from lowkey_artifact_builder.model.models.shape.contact_fields import (
    effective_fields,
    parse_vcard,
    preferred_name,
    qr_payload,
)
from lowkey_artifact_builder.tools.inkscape import query_all


@pytest.mark.slow
def test_shared_identity_and_imported_nickname_assemble_independent_canvases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    artifact = tmp_path / "identity"
    artifact.mkdir()
    (artifact / "artifact.toml").write_text(
        """
[parameters.shape_field]
formatted_name = "Robert Example"
given_name = "Robert"
family_name = "Example"
website = ["https://example.test"]

[realizations.landscape_tag]
variant = "shape.name_tag"

[realizations.portrait_tag]
variant = "shape.name_tag"

[realizations.portrait_tag.parameters]
shape_width = 53.34
shape_height = 86.36
shape_name_tag_layout = "contact-qr"
shape_qr_mode = "website"
shape_qr_size = 20.0

[realizations.business_card]
variant = "shape.business_card"

[realizations.business_card.parameters]
shape_qr_size = 30.0
""",
        encoding="utf-8",
    )
    vcard = tmp_path / "contact.vcf"
    vcard.write_text(
        "BEGIN:VCARD\nVERSION:4.0\nFN:Robert Example\nN:Example;Robert;;;\n"
        "NICKNAME:Bob\nURL:https://example.test\nEND:VCARD\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(artifact)
    runner = CliRunner()
    result = runner.invoke(cli, ["config", "--realization=portrait_tag", f"--vcard={vcard}"])
    assert result.exit_code == 0, (result.output, result.exception)
    # Only the persisted contact snapshot may participate in subsequent builds.
    vcard.unlink()

    # Both tags inherit the shared authored identity; only portrait imports a nickname.
    for tag, expected_name in (("landscape_tag", "Robert"), ("portrait_tag", "Bob")):
        resolver = get_resolver("identity", realization=tag, project_root=artifact)
        tag_fields = effective_fields(resolver)
        assert tag_fields["formatted_name"] == "Robert Example"
        assert preferred_name(tag_fields) == expected_name
    business = get_resolver("identity", realization="business_card", project_root=artifact)
    fields = effective_fields(business)
    assert "preferred_name" not in fields
    assert parse_vcard(qr_payload(business, fields))["formatted_name"] == "Robert Example"

    result = runner.invoke(
        cli,
        [
            "xs",
            "--device",
            "x1",
            "--output",
            "identity.xs",
            "Landscape=landscape_tag",
            "Portrait=portrait_tag",
            "Business=business_card",
        ],
    )
    assert result.exit_code == 0, (result.output, result.exception)
    for realization, width, height, tag, has_qr in (
        ("landscape_tag", 86.36, 53.34, True, False),
        ("portrait_tag", 53.34, 86.36, True, True),
        ("business_card", 86.36, 53.34, False, True),
    ):
        path = artifact / "shape" / realization / "20-compose" / "artifact.svg"
        svg = ET.parse(path).getroot()
        assert svg.get("width") == f"{width:g}mm"
        assert svg.get("height") == f"{height:g}mm"
        assert svg.find(".//*[@id='cut-contour']") is None
        assert svg.find(".//*[@id='border-fill']") is None
        assert svg.find(".//*[@id='artwork-region-fill']") is None
        assert svg.find(".//{http://www.w3.org/2000/svg}text") is None
        assert (svg.find(".//*[@id='field-preferred-name']") is not None) is tag
        assert svg.find(".//*[@id='field-identity']") is not None
        assert (svg.find(".//*[@id='qr-light']") is not None) is has_qr
        assert (svg.find(".//*[@id='qr-dark']") is not None) is has_qr
        if tag:
            bounds = query_all(path)
            prominent = bounds["field-preferred-name"]
            assert 8.0 - 0.02 <= prominent["height"] <= 14.0 + 0.02
            assert prominent["x"] + prominent["width"] / 2 == pytest.approx(width / 2, abs=0.05)
            assert prominent["y"] + prominent["height"] < bounds["field-identity"]["y"]
            if has_qr:
                assert prominent["y"] + prominent["height"] < bounds["qr-light"]["y"]
        assert not (path.parent.parent / "30-extrude").exists()
        assert not (path.parent.parent / "40-package").exists()

    with ZipFile(artifact / "identity.xs") as archive:
        assert archive.testzip() is None
        project = json.loads(archive.read("project.json"))
        canvases = project["modules"]["canvases"]
        assert [json.loads(archive.read(f"canvases/{cid}.json"))["title"] for cid in canvases] == [
            "Landscape",
            "Portrait",
            "Business",
        ]
        assert all(
            json.loads(archive.read(f"canvases/{cid}/displays-0.json"))["displays"]
            for cid in canvases
        )
