"""Native assembly keeps physical SVG content and editable processing references."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import hashlib
import json
from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest
from PIL import Image

from lowkey_artifact_builder.formats.xs import XSCanvas, XSError, write_xs
from lowkey_artifact_builder.formats.xs_svg import XSRepresentationError

_HEAD = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="89mm" height="89mm" viewBox="-0.5 -0.5 1 1">'
)
_OUTLINE = '<path id="cut-contour" d="M -.5 0 A .5 .5 0 1 0 .5 0 A .5 .5 0 1 0 -.5 0 Z" fill="none" stroke="#202020" stroke-width=".0011235955"/>'
_MARK = '<g id="artwork" transform="translate(-.25 -.2) scale(.1)"><rect id="mark" width="2" height="1" fill="#008050"/></g>'
_RING = '<path id="perimeter" d="M -.48 -.48 H .48 V .48 H -.48 Z M -.45 -.45 H .45 V .45 H -.45 Z" fill="#2040c0" fill-rule="evenodd"/>'


def _svg(path: Path, body: str) -> Path:
    path.write_text(_HEAD + body + "</svg>", encoding="utf-8")
    return path


def _read(z: ZipFile, path: str) -> dict[str, Any]:
    return json.loads(z.read(path))


def _png() -> bytes:
    with BytesIO() as stream:
        with Image.new("RGBA", (16, 8), (50, 100, 150, 0)) as image:
            image.putpixel((1, 2), (0, 0, 0, 255))
            image.save(stream, format="PNG")
        return stream.getvalue()


@pytest.mark.parametrize(
    "device,code,laser",
    [
        ("m2", "JS002-1", "laser_blue_20W"),
        ("x1", "JS001-1", "55@co2"),
    ],
)
def test_two_canvas_project_preserves_dimensions_images_and_editability(
    tmp_path: Path, device: str, code: str, laser: str
) -> None:
    vector = _svg(tmp_path / "vector.svg", _OUTLINE + _RING + _MARK)
    png = _png()
    encoded = base64.b64encode(png).decode()
    raster = _svg(
        tmp_path / "raster.svg",
        _OUTLINE
        + f'<g id="artwork"><image id="image" x="-.25" y="-.2" width=".2" height=".1" href="data:image/png;base64,{encoded}"/></g>',
    )
    source_bytes = [p.read_bytes() for p in (vector, raster)]
    output = tmp_path / "project.xs"
    write_xs(output, [XSCanvas("Front", vector), XSCanvas("Back", raster)], device=device)
    with ZipFile(output) as z:
        assert z.testzip() is None
        assert z.read(".format") == b"v2"
        project = _read(z, "project.json")
        assert project["version"] == "2.0.0"
        assert project["activeDeviceId"] == code
        cids = project["modules"]["canvases"]
        assert len(cids) == len(set(cids)) == 2
        assert project["activeCanvasId"] == cids[0]
        dev = _read(z, f"devices/device-{code}.json")
        profiles = _read(z, "profiles.json")["profiles"]
        all_ids: set[str] = set()
        for cid, title in zip(cids, ["Front", "Back"], strict=True):
            canvas = _read(z, f"canvases/{cid}.json")
            assert canvas["title"] == title
            displays = _read(z, f"canvases/{cid}/displays-0.json")["displays"]
            assert canvas["chunkLayout"]["displayCount"] == len(displays)
            by_name = {v["name"]: v for v in displays}
            ids = {v["id"] for v in displays}
            assert len(ids) == len(displays) and not all_ids & ids
            all_ids.update(ids)
            outline = by_name["cut-contour"]
            assert [outline[key] for key in ("x", "y", "width", "height")] == pytest.approx(
                [10, 10, 89, 89]
            )
            assert outline["isFill"] is False
            assert outline["stroke"]["width"] == pytest.approx(0.1 * 72 / 25.4)
            for display in displays:
                assert all(tag in canvas["groupData"] for tag in display["groupTags"])
                assert display["layerTag"] in canvas["layerData"]
            mode = dev["processing"][cid]["modes"]["LASER_PLANE"]
            assert mode["data"]["material"] == 0 and mode["patches"] == {}
            active = {b["bindingId"]: b for b in mode["bindings"] if "shadowOf" not in b}
            bound = [i for b in active.values() for i in b["displayIds"]]
            assert len(bound) == len(ids) and set(bound) == ids
            for binding in mode["bindings"]:
                profile_id = binding["baseProfileId"]
                assert profile_id in mode["profileRefs"]
                assert binding["canvasId"] == cid
                profile = profiles[profile_id]
                if "shadowOf" in binding:
                    assert not binding["displayIds"] and binding["shadowOf"] in active
                else:
                    assert profile["processingType"] != "VECTOR_CUTTING"
                    assert profile["values"]["laser"] == laser
            ops = {profiles[b["baseProfileId"]]["processingType"] for b in mode["bindings"]}
            assert "VECTOR_CUTTING" in ops
            assert ("INK_PRINT" in ops) == (device == "x1")
            if title == "Front":
                ring = by_name["perimeter"]
                assert ring["fillRule"] == "evenodd" and ring["isCompoundPath"]
                mark = by_name["mark"]
                assert mark["originColor"] == "#008050"
                assert mark["fill"]["color"] == 0x008050
                assert [mark[k] for k in ("x", "y", "width", "height")] == pytest.approx(
                    [32.25, 36.7, 17.8, 8.9]
                )
                assert len(mark["groupTags"]) == 2
            else:
                image = by_name["image"]
                assert image["type"] == "BITMAP"
                assert [image[k] for k in ("x", "y", "width", "height")] == pytest.approx(
                    [32.25, 36.7, 17.8, 8.9]
                )
                resource = image["resourcePath"]
                assert z.read(resource) == png
                assert Path(resource).stem == hashlib.sha256(png).hexdigest()
                assert _read(z, resource + ".meta.json")["ref"] == resource
    assert source_bytes == [p.read_bytes() for p in (vector, raster)]


def test_long_vector_uses_self_contained_content_addressed_bucket(tmp_path: Path) -> None:
    d = "M -.2 -.2 " + "L .2 -.2 L .2 .2 L -.2 .2 L -.2 -.2 " * 160 + "Z"
    svg = _svg(tmp_path / "art.svg", f'<path id="large" d="{d}" fill="black"/>')
    output = tmp_path / "art.xs"
    write_xs(output, [XSCanvas("One", svg), XSCanvas("Two", svg)], device="m2")
    with ZipFile(output) as z:
        digest = hashlib.sha256(d.encode()).hexdigest()
        index = _read(z, "vectors/svg/index.json")
        assert index["entryCount"] == 1
        assert index["entries"][digest]["size"] == len(d.encode())
        assert _read(z, "vectors/svg/data-0.json")["entries"][digest] == d
        for cid in _read(z, "project.json")["modules"]["canvases"]:
            obj = _read(z, f"canvases/{cid}/displays-0.json")["displays"][0]
            assert "dPath" not in obj
            assert obj["vectorRef"]["vectorHash"] == digest


def test_rotation_preserves_registered_geometry(tmp_path: Path) -> None:
    svg = _svg(
        tmp_path / "rotated.svg",
        '<g transform="translate(.1 .1) rotate(90)"><rect width=".2" height=".1" fill="black"/></g>',
    )
    output = tmp_path / "rotated.xs"
    write_xs(output, [XSCanvas("Rotated", svg)], device="m2")
    with ZipFile(output) as z:
        cid = _read(z, "project.json")["activeCanvasId"]
        obj = _read(z, f"canvases/{cid}/displays-0.json")["displays"][0]
        assert [obj[k] for k in ("x", "y", "width", "height")] == pytest.approx(
            [54.5, 63.4, 8.9, 17.8]
        )


@pytest.mark.parametrize(
    "body",
    [
        '<g mask="url(#mask)"><rect width=".2" height=".2"/></g>',
        '<image href="file:///missing.png" width=".1" height=".1"/>',
        '<text x="0" y="0">Unconverted label</text>',
        '<rect width=".2" height=".2" fill="red" stroke="black"/>',
        '<g transform="scale(2 1)"><rect width=".2" height=".2"/></g>',
    ],
)
def test_unsupported_second_canvas_never_publishes_partial_archive(
    tmp_path: Path, body: str
) -> None:
    valid = _svg(tmp_path / "valid.svg", _OUTLINE)
    invalid = _svg(tmp_path / "invalid.svg", body)
    output = tmp_path / "project.xs"
    with pytest.raises(XSRepresentationError, match="Invalid"):
        write_xs(output, [XSCanvas("Valid", valid), XSCanvas("Invalid", invalid)], device="m2")
    assert not output.exists()
    assert not list(tmp_path.glob(".xs-*.tmp"))


def test_output_and_version_guardrails(tmp_path: Path) -> None:
    svg = _svg(tmp_path / "valid.svg", _OUTLINE)
    output = tmp_path / "project.xs"
    output.write_bytes(b"existing")
    with pytest.raises(XSError, match="already exists"):
        write_xs(output, [XSCanvas("Front", svg)], device="m2")
    assert output.read_bytes() == b"existing"
    output.unlink()
    with pytest.raises(XSError, match="Unsupported XS version"):
        write_xs(output, [XSCanvas("Front", svg)], device="m2", version="3")
    with pytest.raises(XSError, match="unique"):
        write_xs(output, [XSCanvas("Front", svg), XSCanvas("front", svg)], device="m2")
    assert not output.exists()


def test_outlined_border_label_editor_metadata_does_not_change_geometry(tmp_path: Path) -> None:
    """Canonical Inkscape-generated labels are paths, not live SVG text."""
    d = "M -.12 -.37 H .12 V -.35 H -.12 Z"
    source = _svg(
        tmp_path / "label.svg",
        _OUTLINE
        + '<g id="top-border-label" fill="#272729" stroke="none">'
        + '<defs id="top-border-label-defs1"/>'
        + '<sodipodi:namedview xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"'
        + ' id="top-border-label-namedview1" pagecolor="#ffffff" borderopacity="1"/>'
        + f'<path id="top-border-label-border-label-text" d="{d}"'
        + ' style="font-weight:700;font-size:0.0857134px;font-family:Arial;text-anchor:middle"'
        + ' aria-label="Coaster label"/>'
        + "</g>",
    )
    before = source.read_bytes()
    output = tmp_path / "label.xs"
    write_xs(output, [XSCanvas("Label", source)], device="x1")
    with ZipFile(output) as z:
        cid = _read(z, "project.json")["activeCanvasId"]
        canvas = _read(z, f"canvases/{cid}.json")
        displays = _read(z, f"canvases/{cid}/displays-0.json")["displays"]
        by_name = {display["name"]: display for display in displays}
        assert set(by_name) == {"cut-contour", "top-border-label-border-label-text"}
        label = by_name["top-border-label-border-label-text"]
        assert label["dPath"] == d
        assert label["isFill"] is True and label["originColor"] == "#272729"
        assert [label[k] for k in ("x", "y", "width", "height")] == pytest.approx(
            [43.82, 21.57, 21.36, 1.78]
        )
        assert any(
            canvas["groupData"][tag]["groupName"] == "top-border-label"
            for tag in label["groupTags"]
        )
    assert source.read_bytes() == before
