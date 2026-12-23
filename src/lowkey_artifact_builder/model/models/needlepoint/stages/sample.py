"""Sample canonical registered Artwork into a transparent provisional grid."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import hashlib
import json
import math
import xml.etree.ElementTree as ET
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.typing import NDArray
from PIL import Image

from lowkey_artifact_builder.engine import StageContext
from lowkey_artifact_builder.model.models.artwork.embedded_png import load_embedded_png
from lowkey_artifact_builder.tools import inkscape

from ..layout import (
    AREA_POLICY,
    EDGE_POLICY,
    MAX_SOURCE_PIXELS,
    SUPERSAMPLE,
    Layout,
    layout_for,
    sampling_mode,
)
from ..sampling import edge_preserving_colors

_NS = "{http://www.w3.org/2000/svg}"
_XLINK = "{http://www.w3.org/1999/xlink}href"
_METADATA = {
    _NS + "title",
    _NS + "desc",
    _NS + "metadata",
    "{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}namedview",
}
_GEOMETRY = {
    _NS + name
    for name in ("svg", "g", "path", "rect", "circle", "ellipse", "line", "polygon", "polyline")
}
_ROLES = ("raster_svg", "vector_svg", "hybrid_svg")


def registered_page(root: ET.Element) -> tuple[float, float, float, float]:
    if root.tag != _NS + "svg":
        raise ValueError("Needlepoint requires a canonical registered SVG.")
    try:
        x, y, width, height = map(float, root.attrib["viewBox"].replace(",", " ").split())
    except (ValueError, KeyError) as exc:
        raise ValueError("Needlepoint requires a valid four-number SVG viewBox.") from exc
    return x, y, width, height


def _load_svg(source: Path) -> tuple[ET.Element, str]:
    raw = source.read_bytes()
    if any(token in raw.upper() for token in (b"<!DOCTYPE", b"<!ENTITY", b"<?XML-STYLESHEET")):
        raise ValueError("Unsupported document type, entity or stylesheet in registered Artwork.")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError("Invalid registered Artwork SVG.") from exc
    return root, hashlib.sha256(raw).hexdigest()


def _safe_render_tree(root: ET.Element, *, hybrid: bool) -> None:
    """Keep only the self-contained supported canonical rendering subset.

    ARTWORK owns validation/registration. This is a defensive check of
    the completed Product before giving it to the external renderer.
    """
    images = 0

    def visit(element: ET.Element) -> None:
        nonlocal images
        if element.tag == _NS + "image":
            images += 1
            href = element.get("href") or element.get(_XLINK) or ""
            if not hybrid or not href.startswith("data:image/png;base64,"):
                raise ValueError("Needlepoint requires self-contained registered PNG imagery.")
        elif element.tag not in _GEOMETRY or (element.tag == _NS + "svg" and element is not root):
            raise ValueError(f"Unsupported registered SVG rendering element: {element.tag}.")
        for key, value in element.attrib.items():
            local = key.rsplit("}", 1)[-1].lower()
            if local == "href" and element.tag == _NS + "image":
                if not value.startswith("data:image/png;base64,"):
                    raise ValueError("External registered SVG image is unsupported.")
                continue
            lowered = value.lower()
            if (
                local in {"href", "src", "base", "filter", "mask", "clip-path"}
                or local.startswith("on")
                or "url(" in "".join(lowered.split())
                or "@import" in lowered
            ):
                raise ValueError(f"Unsupported registered SVG rendering attribute: {key}.")
        for child in list(element):
            if child.tag in _METADATA or (child.tag == _NS + "defs" and len(child) == 0):
                element.remove(child)
            else:
                visit(child)

    visit(root)
    if images != int(hybrid):
        raise ValueError("Unexpected number of registered SVG images.")


def _render(root: ET.Element, layout: Layout, *, hybrid: bool) -> tuple[Image.Image, str]:
    _safe_render_tree(root, hybrid=hybrid)
    width = layout.columns * SUPERSAMPLE
    height = layout.rows * SUPERSAMPLE
    # Nest the original page to retain its clipping and common registration.
    # Physical units are replaced only on the temporary page; both axes
    # retain the same uniform scale.
    wrapper = ET.Element(
        _NS + "svg",
        {"width": f"{width}px", "height": f"{height}px", "viewBox": f"0 0 {width} {height}"},
    )
    root.set("width", f"{layout.paint_width * SUPERSAMPLE:.17g}")
    root.set("height", f"{layout.paint_height * SUPERSAMPLE:.17g}")
    root.set("x", f"{layout.offset_x * SUPERSAMPLE:.17g}")
    root.set("y", f"{layout.offset_y * SUPERSAMPLE:.17g}")
    root.set("preserveAspectRatio", "none")
    root.set("overflow", "hidden")
    wrapper.append(root)
    ET.register_namespace("", _NS[1:-1])
    ET.register_namespace("xlink", _XLINK.rsplit("}", 1)[0][1:])
    with TemporaryDirectory(prefix="needlepoint-") as temporary:
        svg = Path(temporary) / "sample.svg"
        png = Path(temporary) / "sample.png"
        ET.ElementTree(wrapper).write(svg, encoding="utf-8", xml_declaration=True)
        version = inkscape.version()
        inkscape.run(
            svg,
            actions=(
                "export-area-page",
                "export-background-opacity:0",
                "export-type:png",
                f"export-width:{width}",
                f"export-height:{height}",
                f"export-filename:{png}",
                "export-do",
            ),
        )
        with Image.open(png) as image:
            if image.size != (width, height):
                raise ValueError("Needlepoint renderer returned unexpected grid dimensions.")
            return image.convert("RGBA"), version


def _binary_rgba(weighted: NDArray[np.float64]) -> NDArray[np.uint8]:
    """Convert per-cell premultiplied RGB sums and normalized alpha to samples."""
    alpha = weighted[..., 3]
    occupied = alpha >= 0.5 - 1e-12
    result = np.zeros(weighted.shape, dtype=np.uint8)
    result[..., 3][occupied] = 255
    result[..., :3][occupied] = np.floor(
        np.clip(weighted[..., :3][occupied] / alpha[occupied][:, None], 0, 255) + 0.5
    ).astype(np.uint8)
    return result


def _premultiply(image: Image.Image) -> NDArray[np.float64]:
    data = np.array(image, dtype=np.float64)
    data[..., 3] /= 255.0
    data[..., :3] *= data[..., 3, None]
    return data


def _sample_rendered(image: Image.Image, layout: Layout) -> NDArray[np.uint8]:
    data = _premultiply(image)
    cells = data.reshape(layout.rows, SUPERSAMPLE, layout.columns, SUPERSAMPLE, 4)
    return _binary_rgba(cells.mean(axis=(1, 3)))


def _weighted_raster(image: Image.Image, layout: Layout) -> NDArray[np.float64]:
    """Integrate piecewise-constant pixel footprints exactly by separable overlap.

    Process one target row at a time, accumulating vertical intersections in
    bounded source-row chunks. A prefix integral of the resulting source
    columns yields horizontal intersections even at fractional boundaries.
    No dense (source pixels × target cells) weights or per-pixel Python loops.
    """
    width, height = image.size
    if width * height > MAX_SOURCE_PIXELS:
        raise ValueError("Registered raster exceeds the Needlepoint source pixel limit.")
    if image.mode != "RGBA":
        raise ValueError("Needlepoint sampling requires RGBA raster data.")
    sx = layout.paint_width / width
    sy = layout.paint_height / height
    if min(sx, sy) <= 0:
        raise ValueError("Needlepoint raster scale must be positive.")
    xe = np.clip((np.arange(layout.columns + 1) - layout.offset_x) / sx, 0, width)
    ye = np.clip((np.arange(layout.rows + 1) - layout.offset_y) / sy, 0, height)
    weighted = np.zeros((layout.rows, layout.columns, 4), dtype=np.float64)
    index = np.floor(xe).astype(np.intp)
    fraction = xe - index
    # Crop source rows in bounded batches; avoid a full-size float RGBA copy.
    chunk = max(1, 1_000_000 // width)
    for row in range(layout.rows):
        lo, hi = float(ye[row]), float(ye[row + 1])
        if hi <= lo:
            continue
        start, stop = math.floor(lo), min(height, math.ceil(hi))
        vertical_sum = np.zeros((width, 4), dtype=np.float64)
        for first in range(start, stop, chunk):
            last = min(stop, first + chunk)
            positions = np.arange(first, last, dtype=np.float64)
            weights = np.maximum(0.0, np.minimum(positions + 1, hi) - np.maximum(positions, lo))
            with image.crop((0, first, width, last)) as strip:
                data = _premultiply(strip)
            vertical_sum += np.einsum("i,ijk->jk", weights, data)
        cumulative = np.concatenate(
            (np.zeros((1, 4), dtype=np.float64), np.cumsum(vertical_sum, axis=0)), axis=0
        )
        integrals = (
            cumulative[index] + fraction[:, None] * vertical_sum[np.minimum(index, width - 1)]
        )
        weighted[row] = np.diff(integrals, axis=0) * (sx * sy)
    return weighted


def sample_raster(image: Image.Image, layout: Layout) -> NDArray[np.uint8]:
    """Retain the exact 11.2 area/alpha baseline."""
    return _binary_rgba(_weighted_raster(image, layout))


def sample_raster_pair(
    image: Image.Image, layout: Layout, *, mode: str
) -> tuple[NDArray[np.uint8], NDArray[np.uint8]]:
    mode = sampling_mode(mode)
    baseline = sample_raster(image, layout)
    if mode == "area":
        return baseline, baseline
    sublayout = replace(
        layout,
        columns=2 * layout.columns,
        rows=2 * layout.rows,
        scale=2 * layout.scale,
        offset_x=2 * layout.offset_x,
        offset_y=2 * layout.offset_y,
    )
    return baseline, edge_preserving_colors(_weighted_raster(image, sublayout), baseline)


def sample_rendered_pair(
    image: Image.Image, layout: Layout, *, mode: str
) -> tuple[NDArray[np.uint8], NDArray[np.uint8]]:
    mode = sampling_mode(mode)
    if mode == "area":
        baseline = _sample_rendered(image, layout)
        return baseline, baseline
    data = _premultiply(image)
    cells = data.reshape(layout.rows, SUPERSAMPLE, layout.columns, SUPERSAMPLE, 4)
    baseline = _binary_rgba(cells.mean(axis=(1, 3)))
    # Both candidates use the same registered 4x render. Aggregate 2x2
    # rendered footprints into each half-stitch subcell.
    half = data.reshape(2 * layout.rows, 2, 2 * layout.columns, 2, 4).mean(axis=(1, 3))
    del cells, data
    return baseline, edge_preserving_colors(half, baseline)


def execute(context: StageContext) -> None:
    roles = [role for role in _ROLES if context.has_input(role)]
    if len(roles) != 1 or roles[0] not in context.product_inputs:
        raise ValueError(
            "Needlepoint requires exactly one explicitly bound registered Artwork SVG."
        )
    role = roles[0]
    reference = context.product_inputs[role]
    source = context.input(role)
    root, digest = _load_svg(source)
    layout = layout_for(
        registered_page(root),
        context.resolver("needlepoint_mesh"),
        context.resolver("needlepoint_width"),
    )
    mode = sampling_mode(context.resolver("needlepoint_sampling"))
    renderer: str | None = None
    if role == "raster_svg":
        embedded = load_embedded_png(source)
        if embedded is None:
            raise ValueError("Registered raster SVG must contain a single embedded PNG.")
        with embedded.image as image:
            if image.width * image.height > MAX_SOURCE_PIXELS:
                raise ValueError("Registered raster exceeds the Needlepoint source pixel limit.")
            with image.convert("RGBA") as rgba:
                pixels, selected = sample_raster_pair(rgba, layout, mode=mode)
    else:
        try:
            rendered, renderer = _render(root, layout, hybrid=role == "hybrid_svg")
        except (inkscape.InkscapeError, OSError) as exc:
            raise ValueError(f"Cannot render registered Artwork for Needlepoint: {exc}") from exc
        with rendered:
            pixels, selected = sample_rendered_pair(rendered, layout, mode=mode)
    if not np.any(pixels[..., 3]):
        raise ValueError("Needlepoint sampling produced no occupied stitch locations.")
    sampling = {
        "page": list(layout.page),
        "scale": layout.scale,
        "offset_x": layout.offset_x,
        "offset_y": layout.offset_y,
        "policy": AREA_POLICY,
        "supersample": SUPERSAMPLE if renderer is not None else None,
        "renderer": renderer,
    }
    metadata = {
        "schema_version": 1,
        "columns": layout.columns,
        "rows": layout.rows,
        "mesh": layout.mesh,
        "requested_width_inches": layout.requested_width,
        "source": {
            **asdict(reference),
            "representation": role.removesuffix("_svg"),
            "sha256": digest,
        },
        "sampling": sampling,
    }
    output = context.output("samples")
    output.parent.mkdir(parents=True, exist_ok=True)
    with Image.fromarray(pixels) as image:
        image.save(output, format="PNG")
    context.output("metadata").write_text(
        json.dumps(metadata, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8"
    )
    with Image.fromarray(selected) as image:
        image.save(context.output("selected"), format="PNG")
    selected_metadata = {
        **metadata,
        "sampling": {
            **sampling,
            "policy": EDGE_POLICY if mode == "edge-preserving" else AREA_POLICY,
        },
    }
    context.output("selected_metadata").write_text(
        json.dumps(selected_metadata, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
