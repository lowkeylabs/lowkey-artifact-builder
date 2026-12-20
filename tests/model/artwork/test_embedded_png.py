"""SVG-wrapped PNG sources retain pixel data, registration, and representation."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import hashlib
import json
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from typing import Any, cast

import pytest
from PIL import Image

from lowkey_artifact_builder.config import write_artifact_config
from lowkey_artifact_builder.engine import StageContext
from lowkey_artifact_builder.engine.dependency_build import execute_dependency_build
from lowkey_artifact_builder.engine.plan import create_build_plans
from lowkey_artifact_builder.model.models.artwork import embedded_png
from lowkey_artifact_builder.model.models.artwork.stages import prepare
from lowkey_artifact_builder.model.specs import ProductRef

NS = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
BUG01 = Path(__file__).resolve().parents[2] / "assets" / "bug01.svg"


def _png(size: tuple[int, int] = (4, 3)) -> bytes:
    """A known RGBA pattern with opaque, translucent and transparent pixels."""
    with Image.new("RGBA", size, (17, 71, 203, 255)) as image:
        image.putpixel((0, 0), (230, 13, 42, 128))
        image.putpixel((size[0] - 1, size[1] - 1), (120, 30, 70, 0))
        with BytesIO() as output:
            image.save(output, format="PNG")
            return output.getvalue()


def _uri(data: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def _source(
    tmp_path: Path,
    data: bytes,
    *,
    page: str = 'width="4" height="3" viewBox="0 0 4 3"',
    placement: str = 'x="0" y="0" width="4" height="3"',
    href: str = "href",
    wrap: str = "{}",
) -> Path:
    source = tmp_path / "customer.svg"
    image = f'<image {placement} {href}="{_uri(data)}"/>'
    source.write_text(
        f'<svg xmlns="{NS}" xmlns:xlink="{XLINK}" {page}>{wrap.format(image)}</svg>',
        encoding="utf-8",
    )
    return source


@pytest.mark.parametrize("href", ["href", "xlink:href"])
def test_full_page_png_is_preserved_byte_for_byte(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    href: str,
) -> None:
    data = _png()
    source = _source(
        tmp_path,
        data,
        page='width="40mm" height="30mm" viewBox="10 -5 40 30"',
        placement='width="4" height="3" transform="translate(10 -5) scale(10)"',
        href=href,
    )

    def unexpected_renderer(*args: Any, **kwargs: Any) -> None:
        pytest.fail("A scale-only SVG wrapper must not render or resample its PNG.")

    monkeypatch.setattr(embedded_png, "run", unexpected_renderer)
    before = source.read_bytes()
    decoded = embedded_png.load_embedded_png(source)
    assert decoded is not None
    with decoded.image as image, Image.open(BytesIO(data)) as original:
        assert decoded.original_png == data
        assert image.size == (4, 3)
        assert image.tobytes() == original.tobytes()
    assert source.read_bytes() == before


def test_native_svg_remains_native(tmp_path: Path) -> None:
    source = tmp_path / "native.svg"
    source.write_text(
        f'<svg xmlns="{NS}"><path fill="#000" d="M0 0H10V10Z"/></svg>', encoding="utf-8"
    )
    assert embedded_png.load_embedded_png(source) is None


def test_translated_image_preserves_document_margins_and_alpha(tmp_path: Path) -> None:
    data = _png()
    source = _source(
        tmp_path,
        data,
        page='width="10" height="8" viewBox="100 200 10 8"',
        placement='x="1" y="2" width="4" height="3"',
        wrap='<g transform="translate(100 200)">{}</g>',
    )
    decoded = embedded_png.load_embedded_png(source)
    assert decoded is not None
    with decoded.image as image, Image.open(BytesIO(data)) as original:
        assert decoded.original_png is None
        assert image.size == (10, 8)
        assert image.getpixel((0, 0)) == (0, 0, 0, 0)
        assert image.getpixel((9, 7)) == (0, 0, 0, 0)
        with image.crop((1, 2, 5, 5)) as region:
            assert region.tobytes() == original.tobytes()


def test_root_letterboxing_is_retained(tmp_path: Path) -> None:
    data = _png()
    source = _source(
        tmp_path,
        data,
        page='width="8" height="3" viewBox="0 0 4 3"',
    )
    decoded = embedded_png.load_embedded_png(source)
    assert decoded is not None
    with decoded.image as image, Image.open(BytesIO(data)) as original:
        assert image.size == (8, 3)
        with image.crop((2, 0, 6, 3)) as occupied:
            assert occupied.tobytes() == original.tobytes()
        assert image.getpixel((0, 1)) == (0, 0, 0, 0)


def test_rotation_preserves_pixels_and_swaps_page_dimensions(tmp_path: Path) -> None:
    data = _png()
    source = _source(
        tmp_path,
        data,
        page='width="3" height="4" viewBox="0 0 3 4"',
        placement='width="4" height="3" transform="translate(3 0) rotate(90)"',
    )
    decoded = embedded_png.load_embedded_png(source)
    assert decoded is not None
    with decoded.image as image, Image.open(BytesIO(data)) as original:
        assert image.size == (3, 4)
        with original.transpose(Image.Transpose.ROTATE_270) as rotated:
            assert image.tobytes() == rotated.tobytes()


def test_slice_clips_to_the_image_viewport(tmp_path: Path) -> None:
    data = _png((6, 3))
    source = _source(
        tmp_path,
        data,
        page='width="6" height="3" viewBox="0 0 6 3"',
        placement='x="1" width="4" height="3" preserveAspectRatio="xMinYMin slice"',
    )
    decoded = embedded_png.load_embedded_png(source)
    assert decoded is not None
    with decoded.image as image, Image.open(BytesIO(data)) as original:
        assert image.size == (6, 3)
        assert image.getpixel((0, 0)) == (0, 0, 0, 0)
        assert image.getpixel((5, 0)) == (0, 0, 0, 0)
        with image.crop((1, 0, 5, 3)) as occupied, original.crop((0, 0, 4, 3)) as expected:
            assert occupied.tobytes() == expected.tobytes()


@pytest.mark.slow
def test_nonuniform_image_transform_requires_geometric_resampling(tmp_path: Path) -> None:
    source = _source(
        tmp_path,
        _png(),
        page='width="8" height="3" viewBox="0 0 8 3"',
        placement='width="4" height="3" transform="scale(2 1)"',
    )
    decoded = embedded_png.load_embedded_png(source)
    assert decoded is not None
    with decoded.image as image:
        assert decoded.original_png is None
        assert image.size == (8, 3)
        assert image.mode == "RGBA"
        assert image.getpixel((3, 1)) == (17, 71, 203, 255)


@pytest.mark.parametrize(
    ("content", "diagnostic"),
    [
        ('<image width="4" height="3" href="external.png"/>', "Base64 PNG"),
        ('<image width="4" height="3" href="data:image/jpeg;base64,aGVsbG8="/>', "Base64 PNG"),
        ('<image width="4" height="3" href="data:image/png;base64,!!!"/>', "Base64"),
        ('<image width="4" height="3" href="data:image/png;base64,aGVsbG8="/>', "not a PNG"),
        ("<image/><image/>", "exactly one"),
        ("<image/><path d='M0 0H4V3Z'/>", "Mixed image/vector"),
        ('<image opacity="0.5"/>', "opacity"),
    ],
)
def test_unsupported_image_documents_are_rejected(
    tmp_path: Path,
    content: str,
    diagnostic: str,
) -> None:
    source = tmp_path / "unsupported.svg"
    source.write_text(f'<svg xmlns="{NS}" viewBox="0 0 4 3">{content}</svg>', encoding="utf-8")
    with pytest.raises(embedded_png.EmbeddedPNGError, match=diagnostic):
        embedded_png.load_embedded_png(source)


def _raster_products(tmp_path: Path, source: Path, processing: str) -> dict[str, Path]:
    write_artifact_config(
        "embedded",
        {
            "source": str(source),
            "realizations": {
                "raster": {
                    "model": "artwork",
                    "parameters": {
                        "artwork_representation": "raster",
                        "artwork_processing": processing,
                    },
                }
            },
        },
        project_root=tmp_path,
    )
    target = ProductRef(
        artifact="embedded",
        model="artwork",
        realization="raster",
        stage="raster_source",
        product="svg",
    )
    plans = create_build_plans(
        "embedded",
        realization="raster",
        targets=(target,),
        project_root=tmp_path,
    )
    assert len(plans) == 1
    plan = plans[0]
    assert {stage.name for stage in plan.stages} == {"raster_source"}
    execute_dependency_build(plan)
    return {product.spec.name: product.path for stage in plan.stages for product in stage.products}


def test_bug01_builds_raster_product_without_rendering_or_tracing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before = BUG01.read_bytes()
    element = ET.parse(BUG01).getroot().find(f"{{{NS}}}image")
    assert element is not None
    expected = base64.b64decode(element.attrib[f"{{{XLINK}}}href"].split(",", 1)[1])

    def unexpected_renderer(*args: Any, **kwargs: Any) -> None:
        pytest.fail("The xTool scale-only wrapper must preserve its PNG bytes.")

    monkeypatch.setattr(embedded_png, "run", unexpected_renderer)
    outputs = _raster_products(tmp_path, BUG01, "none")
    assert outputs["artifact"].read_bytes() == expected
    svg_root = ET.parse(outputs["svg"]).getroot()
    assert svg_root.get("viewBox") == "0 0 1431 2000"
    svg_image = svg_root.find(f"{{{NS}}}image")
    assert svg_image is not None
    assert base64.b64decode(svg_image.attrib[f"{{{XLINK}}}href"].split(",", 1)[1]) == expected
    data = json.loads(outputs["metadata"].read_text(encoding="utf-8"))
    assert data["source_format"] == "svg"
    assert data["representation"] == "raster"
    assert data["processing"] == "none"
    assert (data["width"], data["height"]) == (1431, 2000)
    assert data["sha256"] == hashlib.sha256(before).hexdigest()
    assert BUG01.read_bytes() == before


def test_source_preservation_keeps_the_svg_wrapper(tmp_path: Path) -> None:
    source = _source(tmp_path, _png())
    before = source.read_bytes()
    write_artifact_config(
        "embedded",
        {
            "source": str(source),
            "realizations": {
                "original": {
                    "model": "artwork",
                    "parameters": {
                        "artwork_representation": "source",
                        "artwork_processing": "none",
                    },
                }
            },
        },
        project_root=tmp_path,
    )
    target = ProductRef(
        artifact="embedded",
        model="artwork",
        realization="original",
        stage="source",
        product="artifact",
    )
    plans = create_build_plans(
        "embedded",
        realization="original",
        targets=(target,),
        project_root=tmp_path,
    )
    assert len(plans) == 1
    assert {stage.name for stage in plans[0].stages} == {"source"}
    execute_dependency_build(plans[0])
    product = next(
        product
        for stage in plans[0].stages
        for product in stage.products
        if product.spec.name == "artifact"
    )
    assert product.path.read_bytes() == before
    assert source.read_bytes() == before


def test_remove_background_uses_existing_raster_processing(tmp_path: Path) -> None:
    with Image.new("RGBA", (20, 20), "white") as image, BytesIO() as output:
        image.paste((0, 0, 0, 255), (5, 5, 15, 15))
        image.save(output, format="PNG")
        source = _source(
            tmp_path,
            output.getvalue(),
            page='viewBox="0 0 20 20"',
            placement='width="20" height="20"',
        )
    outputs = _raster_products(tmp_path, source, "remove-background")
    with Image.open(outputs["artifact"]) as image:
        assert image.size == (20, 20)
        assert image.getpixel((0, 0)) == (255, 255, 255, 0)
        assert image.getpixel((9, 9)) == (0, 0, 0, 255)
    metadata = json.loads(outputs["metadata"].read_text(encoding="utf-8"))
    assert metadata["processing"] == "remove-background"


class _PrepareContext:
    def __init__(self, source: Path, folder: Path) -> None:
        self.source = source
        self.folder = folder

    def input(self, name: str) -> Path:
        assert name == "source"
        return self.source

    def output(self, name: str) -> Path:
        return self.folder / f"{name}.svg"

    def resolver(self, name: str) -> str | int:
        return {"artwork_envelope_mode": "alpha", "artifact_color_count": 1}[name]


def test_vector_prepare_uses_same_png_policy_and_envelope(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with Image.new("RGBA", (30, 30)) as image, BytesIO() as output:
        image.paste((0, 0, 0, 255), (5, 5, 25, 25))
        image.save(output, format="PNG")
        payload = output.getvalue()
    png = tmp_path / "customer.png"
    png.write_bytes(payload)
    svg = _source(tmp_path, payload, page='viewBox="0 0 30 30"', placement='width="30" height="30"')
    observed: list[tuple[tuple[int, int], bytes]] = []

    def trace(source: Path, target: Path) -> None:
        with Image.open(source) as image:
            observed.append((image.size, image.convert("RGBA").tobytes()))
        target.write_text(f'<svg xmlns="{NS}"/>', encoding="utf-8")

    def skip_clip(trace: Path, envelope: Any) -> None:
        pass

    monkeypatch.setattr(prepare, "_trace_single_color", trace)
    monkeypatch.setattr(prepare, "_clip_trace_to_envelope", skip_clip)
    a, b = tmp_path / "png", tmp_path / "svg"
    prepare.execute(cast(StageContext, _PrepareContext(png, a)))
    prepare.execute(cast(StageContext, _PrepareContext(svg, b)))
    assert len(observed) == 2
    assert observed[0] == observed[1]
    assert (a / "envelope.svg").read_bytes() == (b / "envelope.svg").read_bytes()
