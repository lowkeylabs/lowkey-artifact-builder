"""End-to-end registered logo, text and QR composition in a name tag."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import base64
import json
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from click.testing import CliRunner
from PIL import Image

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.formats.xs_svg import read_svg_displays
from lowkey_artifact_builder.tools.inkscape import query_all

from .test_artwork_svg_manufacturing import ARTIFACT, configure, embedded_png, svg_plan, svg_target


@pytest.mark.slow
@pytest.mark.parametrize("representation", ["vector", "raster", "hybrid"])
def test_logo_contact_and_qr_are_independent_xs_ready_components(
    tmp_path: Path, representation: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    png: bytes | None = None
    if representation in ("raster", "hybrid"):
        buffer = BytesIO()
        with Image.new("RGBA", (60, 30), (20, 80, 120, 255)) as image:
            image.save(buffer, format="PNG")
        png = buffer.getvalue()
    if representation == "raster":
        assert png is not None
        source = tmp_path / "logo.png"
        source.write_bytes(png)
    elif representation == "hybrid":
        assert png is not None
        source = tmp_path / "logo.svg"
        encoded = base64.b64encode(png).decode("ascii")
        source.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="60" height="30" '
            'viewBox="0 0 60 30">'
            f'<image id="bitmap" x="0" y="0" width="60" height="30" '
            f'href="data:image/png;base64,{encoded}"/>'
            '<path id="foreground" fill="#ffffff" d="M10 5 H20 V15 H10 Z"/>'
            "</svg>",
            encoding="utf-8",
        )
    else:
        source = tmp_path / "logo.svg"
        source.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="60" height="30" '
            'viewBox="0 0 60 30"><path fill="#145078" d="M0 0 H60 V30 H0 Z"/></svg>',
            encoding="utf-8",
        )

    config: dict[str, object] = {
        "artwork_default": {
            "variant": "artwork.default",
            "artwork_representation": representation,
            "artwork_processing": "auto" if representation == "vector" else "none",
        },
        "tag": {
            "variant": "shape.name_tag",
            "shape_name_tag_layout": "logo-contact-qr",
            "shape_qr_mode": "website",
            "shape_qr_size": 22.0,
            "shape_field": {
                "preferred_name": "Bob",
                "formatted_name": "Bob Example",
                "website": ["https://example.test"],
            },
        },
    }
    configure(tmp_path, source, config)
    plan = svg_plan(tmp_path, "tag")
    _, product = svg_target(plan)
    execute_dependency_build(plan)
    root = ET.parse(product).getroot()
    assert root.get("width") == "86.36mm"
    assert root.get("height") == "53.34mm"
    assert root.find(".//{http://www.w3.org/2000/svg}mask") is None
    assert root.find(".//*[@id='cut-contour']") is None
    assert root.find(".//{http://www.w3.org/2000/svg}text") is None
    boxes = query_all(product)
    name = boxes["field-preferred-name"]
    logo = boxes["artwork"]
    text = boxes["field-identity"]
    qr = boxes["qr-light"]
    assert name["y"] + name["height"] < min(logo["y"], text["y"], qr["y"])
    assert logo["x"] + logo["width"] < text["x"]
    assert text["x"] + text["width"] < qr["x"]
    assert qr["width"] == pytest.approx(22.0, abs=0.03)
    assert qr["height"] == pytest.approx(22.0, abs=0.03)
    for identity in ("qr-light", "qr-dark"):
        group = root.find(f".//*[@id='{identity}']")
        assert group is not None
        assert all(
            element.get("fill", group.get("fill")) == group.get("fill") for element in group.iter()
        )
    displays = read_svg_displays(product, "Name tag")
    assert displays.displays
    if png is not None:
        assert embedded_png(product) == png
        assert any(display["type"] == "BITMAP" for display in displays.displays)
    if representation == "hybrid":
        assert root.find(".//*[@id='hybrid-artwork']") is not None
        artwork = root.find(".//*[@id='artwork']")
        assert artwork is not None
        assert artwork.find(".//{http://www.w3.org/2000/svg}image") is not None
        assert artwork.find(".//{http://www.w3.org/2000/svg}path") is not None

        # Exercise actual XS assembly, not just the SVG display parser.
        monkeypatch.chdir(tmp_path)
        result = CliRunner().invoke(
            cli, ["xs", "--device", "x1", "--output", "hybrid.xs", f"Hybrid={ARTIFACT}:tag"]
        )
        assert result.exit_code == 0, (result.output, result.exception)
        with ZipFile(tmp_path / "hybrid.xs") as archive:
            project = json.loads(archive.read("project.json"))
            cid = project["activeCanvasId"]
            canvas = json.loads(archive.read(f"canvases/{cid}.json"))
            assert canvas["title"] == "Hybrid"
            native = json.loads(archive.read(f"canvases/{cid}/displays-0.json"))["displays"]
            bitmaps = [display for display in native if display["type"] == "BITMAP"]
            assert len(bitmaps) == 1
            assert archive.read(bitmaps[0]["resourcePath"]) == png

    manifests = [
        json.loads(path.read_text(encoding="utf-8")) for path in tmp_path.rglob("products.json")
    ]
    layout = next(
        manifest["name_tag_regions"] for manifest in manifests if "name_tag_regions" in manifest
    )
    assert set(layout) == {"upper", "lower", "logo", "contact", "qr"}
