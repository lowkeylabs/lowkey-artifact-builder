"""Interpret a single raster image wrapped in an SVG without vector retracing."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, UnidentifiedImageError

from lowkey_artifact_builder.formats.svg import SVG_NS
from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    SVG_IDENTITY,
    SVGMatrix,
    svg_apply,
    svg_multiply,
    svg_transform_matrix,
)
from lowkey_artifact_builder.tools.inkscape import InkscapeError, run

_IMAGE = f"{{{SVG_NS}}}image"
_XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
_LENGTH = re.compile(r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)(px|in|cm|mm|q|pt|pc)?")
_UNITS = {
    "px": 1.0,
    "in": 96.0,
    "cm": 96.0 / 2.54,
    "mm": 96.0 / 25.4,
    "q": 96.0 / 101.6,
    "pt": 96.0 / 72.0,
    "pc": 16.0,
}
# Account for numeric rounding in SVG exporters without discarding real placement.
_PIXEL_TOLERANCE = 0.002
_MAX_REGISTERED_PIXELS = 64_000_000


class EmbeddedPNGError(ValueError):
    """Raised for unsupported or invalid embedded raster SVG content."""


@dataclass(frozen=True, slots=True)
class EmbeddedPNG:
    """Registered page pixels and original PNG bytes when no transformation is needed."""

    image: Image.Image
    original_png: bytes | None


def _length(value: str, name: str) -> float:
    match = _LENGTH.fullmatch(value.strip())
    if match is None:
        raise EmbeddedPNGError(f"Unsupported SVG {name}: {value!r}; use an absolute length.")
    result = float(match[1]) * _UNITS[match[2] or "px"]
    if not math.isfinite(result):
        raise EmbeddedPNGError(f"Invalid SVG {name}: {value!r}.")
    return result


def _viewbox(root: ET.Element[str]) -> tuple[float, float, float, float] | None:
    source = root.get("viewBox")
    if source is None:
        return None
    try:
        x, y, width, height = (float(n) for n in source.replace(",", " ").split())
    except ValueError as exc:
        raise EmbeddedPNGError("Invalid SVG viewBox.") from exc
    if not all(math.isfinite(n) for n in (x, y, width, height)) or min(width, height) <= 0:
        raise EmbeddedPNGError("Invalid SVG viewBox dimensions.")
    return x, y, width, height


def _viewport_map(
    box: tuple[float, float, float, float],
    viewport: tuple[float, float, float, float],
    aspect: str,
) -> SVGMatrix:
    """Map a viewBox (or intrinsic PNG rectangle) into an SVG viewport."""
    x, y, width, height = box
    vx, vy, vw, vh = viewport
    if min(width, height, vw, vh) <= 0:
        raise EmbeddedPNGError("Embedded PNG viewport dimensions must be positive.")
    sx, sy = vw / width, vh / height
    values = aspect.split()
    if values and values[0] == "defer":
        values = values[1:]
    align = values[0] if values else "xMidYMid"
    mode = values[1] if len(values) == 2 else "meet"
    if len(values) > 2 or mode not in {"meet", "slice"}:
        raise EmbeddedPNGError(f"Unsupported SVG preserveAspectRatio: {aspect!r}.")
    dx = dy = 0.0
    if align != "none":
        factors = {"Min": 0.0, "Mid": 0.5, "Max": 1.0}
        if (
            len(align) != 8
            or align[0] != "x"
            or align[4] != "Y"
            or align[1:4] not in factors
            or align[5:8] not in factors
        ):
            raise EmbeddedPNGError(f"Unsupported SVG preserveAspectRatio: {aspect!r}.")
        sx = sy = min(sx, sy) if mode == "meet" else max(sx, sy)
        dx = (vw - sx * width) * factors[align[1:4]]
        dy = (vh - sy * height) * factors[align[5:8]]
    return sx, 0.0, 0.0, sy, vx + dx - sx * x, vy + dy - sy * y


def _page(root: ET.Element[str]) -> tuple[float, float, SVGMatrix]:
    box = _viewbox(root)
    width = root.get("width")
    height = root.get("height")
    w = None if width is None or width == "100%" else _length(width, "page width")
    h = None if height is None or height == "100%" else _length(height, "page height")
    if box is not None:
        if w is None and h is None:
            w, h = box[2], box[3]
        elif w is None and h is not None:
            w = h * box[2] / box[3]
        elif h is None and w is not None:
            h = w * box[3] / box[2]
    if w is None or h is None or not all(math.isfinite(n) and n > 0 for n in (w, h)):
        raise EmbeddedPNGError("Embedded PNG SVG requires positive page dimensions or a viewBox.")
    if box is None:
        box = (0.0, 0.0, w, h)
    page_map = _viewport_map(
        box, (0.0, 0.0, w, h), root.get("preserveAspectRatio", "xMidYMid meet")
    )
    return w, h, page_map


def _validate_element(element: ET.Element[str]) -> None:
    """Keep rendering limited to one image and ordinary geometry, not arbitrary SVG."""
    if element.get("class") or element.get("style", "").strip():
        raise EmbeddedPNGError(
            "Unsupported CSS styling in embedded PNG SVG; use presentation attributes."
        )
    for name, permitted in (
        ("opacity", {"1", "1.0", "100%"}),
        ("filter", {"none"}),
        ("mask", {"none"}),
        ("clip-path", {"none"}),
        ("mix-blend-mode", {"normal"}),
        ("display", {"inline"}),
        ("visibility", {"visible"}),
        ("overflow", {"hidden"}),
        ("clip", {"auto"}),
        ("transform-origin", {"0 0", "0px 0px"}),
        ("image-rendering", {"auto"}),
    ):
        value = element.get(name)
        if value is not None and value not in permitted:
            raise EmbeddedPNGError(f"Unsupported embedded PNG SVG {name}: {value!r}.")


def _image_placement(root: ET.Element[str], target: ET.Element[str]) -> SVGMatrix:
    """Validate the supported document hierarchy and collect the image transform."""
    found: SVGMatrix | None = None

    def visit(element: ET.Element[str], parent: SVGMatrix) -> None:
        nonlocal found
        tag = element.tag
        if tag in {f"{{{SVG_NS}}}title", f"{{{SVG_NS}}}desc", f"{{{SVG_NS}}}metadata"}:
            return
        if tag == f"{{{SVG_NS}}}style" and not (element.text or "").strip() and not len(element):
            return
        if tag == f"{{{SVG_NS}}}defs" and not len(element):
            return
        if element is not root and tag not in {_IMAGE, f"{{{SVG_NS}}}g"}:
            raise EmbeddedPNGError("Mixed image/vector or unsupported content in embedded PNG SVG.")
        _validate_element(element)
        local = svg_transform_matrix(element.get("transform", ""))
        if element is root and local != SVG_IDENTITY:
            raise EmbeddedPNGError(
                "Unsupported root SVG transform; use a group or image transform."
            )
        matrix = svg_multiply(parent, local)
        if not all(math.isfinite(n) for n in matrix):
            raise EmbeddedPNGError("Invalid embedded PNG SVG transform.")
        if element is target:
            if len(element):
                raise EmbeddedPNGError("Unsupported content inside embedded SVG image.")
            found = matrix
            return
        for child in element:
            visit(child, matrix)

    try:
        visit(root, SVG_IDENTITY)
    except (ValueError, OverflowError) as exc:
        raise EmbeddedPNGError(f"Invalid embedded PNG SVG transform: {exc}") from exc
    if found is None:
        raise EmbeddedPNGError("Embedded SVG image must be in the visible document hierarchy.")
    return found


def _encoded_png(element: ET.Element[str]) -> bytes:
    href = element.get("href")
    xlink = element.get(_XLINK_HREF)
    if href is not None and xlink is not None and href != xlink:
        raise EmbeddedPNGError("Conflicting SVG image href and xlink:href.")
    href = href if href is not None else xlink
    if href is None or not href.lower().startswith("data:image/png;base64,"):
        raise EmbeddedPNGError("Unsupported SVG image reference; embed one Base64 PNG.")
    try:
        payload = base64.b64decode("".join(href.split(",", 1)[1].split()), validate=True)
    except ValueError as exc:
        raise EmbeddedPNGError("Invalid embedded PNG Base64 data.") from exc
    if not payload.startswith(b"\x89PNG\r\n\x1a\n"):
        raise EmbeddedPNGError("Embedded SVG image is not a PNG.")
    return payload


def _bounds(
    matrix: SVGMatrix, rect: tuple[float, float, float, float]
) -> tuple[float, float, float, float]:
    x, y, w, h = rect
    corners = [svg_apply(matrix, complex(px, py)) for px in (x, x + w) for py in (y, y + h)]
    return (
        min(p[0] for p in corners),
        min(p[1] for p in corners),
        max(p[0] for p in corners),
        max(p[1] for p in corners),
    )


def _near(a: float, b: float) -> bool:
    return abs(a - b) <= _PIXEL_TOLERANCE


def _grid_map(width: int, height: int, page_w: float, page_h: float) -> SVGMatrix:
    return width / page_w, 0, 0, height / page_h, 0, 0


def _same_page(
    mapping: SVGMatrix,
    image_view: SVGMatrix,
    viewport: tuple[float, float, float, float],
    image_size: tuple[int, int],
    page_w: float,
    page_h: float,
) -> bool:
    """Detect a wrapper changing only the physical scale of the PNG."""
    w, h = image_size
    if not _near(page_w / page_h * h, w):
        return False
    grid = _grid_map(w, h, page_w, page_h)
    pixel_map = svg_multiply(grid, mapping)
    for x, y in ((0, 0), (w, 0), (0, h), (w, h)):
        px, py = svg_apply(pixel_map, complex(x, y))
        if not (_near(x, px) and _near(y, py)):
            return False
    left, top, right, bottom = _bounds(svg_multiply(grid, image_view), viewport)
    return (
        left <= _PIXEL_TOLERANCE
        and top <= _PIXEL_TOLERANCE
        and right >= w - _PIXEL_TOLERANCE
        and bottom >= h - _PIXEL_TOLERANCE
    )


def _output_size(mapping: SVGMatrix, page_w: float, page_h: float) -> tuple[int, int]:
    """Choose a page grid retaining the embedded PNG's finest affine sample spacing."""
    a, b, c, d, _, _ = mapping
    if not all(math.isfinite(n) for n in mapping):
        raise EmbeddedPNGError("Invalid embedded SVG image transform.")
    try:
        smallest = float(np.linalg.svd(np.array([[a, c], [b, d]]), compute_uv=False)[-1])
    except np.linalg.LinAlgError as exc:
        raise EmbeddedPNGError("Invalid embedded SVG image transform.") from exc
    if not math.isfinite(smallest) or smallest <= 0:
        raise EmbeddedPNGError("Embedded SVG image transform is singular.")
    w, h = page_w / smallest, page_h / smallest
    if not math.isfinite(w) or not math.isfinite(h) or w * h > _MAX_REGISTERED_PIXELS:
        raise EmbeddedPNGError(
            "Embedded PNG placement requires an excessively large registered page."
        )
    width, height = max(1, round(w)), max(1, round(h))
    if width * height > _MAX_REGISTERED_PIXELS:
        raise EmbeddedPNGError(
            "Embedded PNG placement requires an excessively large registered page."
        )
    return width, height


def _integer_placement(
    image: Image.Image,
    mapping: SVGMatrix,
    clip: tuple[float, float, float, float],
    size: tuple[int, int],
) -> Image.Image | None:
    """Preserve pixels for integral padding, clipping, rotation, and reflection."""
    a, b, c, d, e, f = (round(n) for n in mapping)
    if not all(_near(n, k) for n, k in zip(mapping, (a, b, c, d, e, f), strict=True)):
        return None
    det = a * d - b * c
    if abs(det) != 1 or abs(a) + abs(c) != 1 or abs(b) + abs(d) != 1:
        return None
    # Avoid rounding a very small per-pixel scale error into a large page error.
    for x, y in ((image.width, 0), (0, image.height), image.size):
        px, py = svg_apply(mapping, complex(x, y))
        if not (_near(px, a * x + c * y + e) and _near(py, b * x + d * y + f)):
            return None
    if not all(_near(n, round(n)) for n in clip):
        return None
    inverse = (
        d / det,
        -c / det,
        (c * f - d * e) / det,
        -b / det,
        a / det,
        (b * e - a * f) / det,
    )
    left, top, right, bottom = (round(n) for n in clip)
    left, top = max(0, left), max(0, top)
    right, bottom = min(size[0], right), min(size[1], bottom)
    with image.convert("RGBA") as rgba:
        placed = rgba.transform(
            size, Image.Transform.AFFINE, inverse, resample=Image.Resampling.NEAREST
        )
    if (left, top, right, bottom) == (0, 0, *size):
        return placed
    canvas = Image.new("RGBA", size)
    with placed:
        if right > left and bottom > top:
            with placed.crop((left, top, right, bottom)) as cropped:
                canvas.paste(cropped, (left, top))
    return canvas


def _render_page(
    source: Path,
    root: ET.Element[str],
    size: tuple[int, int],
    page_w: float,
    page_h: float,
) -> Image.Image:
    """Render only the validated single-image document when resampling is necessary."""
    with TemporaryDirectory(prefix="artwork-embedded-png-") as directory:
        output = Path(directory) / "page.png"
        normalized = Path(directory) / "page.svg"
        try:
            # Resolve standalone page dimensions exactly as the geometry
            # calculation did, without modifying the original SVG file.
            root.set("width", f"{page_w:.17g}px")
            root.set("height", f"{page_h:.17g}px")
            ET.register_namespace("", SVG_NS)
            ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
            ET.ElementTree(root).write(normalized, encoding="utf-8", xml_declaration=True)
            run(
                normalized,
                actions=(
                    "export-area-page",
                    "export-background-opacity:0",
                    "export-type:png",
                    f"export-width:{size[0]}",
                    f"export-height:{size[1]}",
                    f"export-filename:{output}",
                    "export-do",
                ),
            )
            with Image.open(output) as rendered:
                if rendered.size != size:
                    raise EmbeddedPNGError(
                        "Embedded PNG SVG renderer returned unexpected page dimensions."
                    )
                return rendered.convert("RGBA")
        except (InkscapeError, OSError) as exc:
            raise EmbeddedPNGError(f"Could not render embedded PNG SVG: {source}") from exc


def load_embedded_png(source: Path) -> EmbeddedPNG | None:
    """Return registered PNG page pixels, or None for a native vector SVG.

    Exactly one data-URI PNG is supported. The original bytes are returned for
    a page-filling image whose only transformation is physical scale.
    """
    try:
        document = source.read_bytes()
        root = ET.fromstring(document)
    except (OSError, ET.ParseError) as exc:
        raise EmbeddedPNGError(f"Could not parse SVG source: {source}") from exc
    images = [element for element in root.iter() if element.tag.rsplit("}", 1)[-1] == "image"]
    if not images:
        return None
    if b"<!DOCTYPE" in document or b"<?xml-stylesheet" in document:
        raise EmbeddedPNGError(
            "Unsupported external stylesheet or document type in embedded PNG SVG."
        )
    if root.tag != f"{{{SVG_NS}}}svg" or len(images) != 1 or images[0].tag != _IMAGE:
        raise EmbeddedPNGError("Embedded PNG SVG must contain exactly one SVG image.")
    element = images[0]
    placement = _image_placement(root, element)
    page_w, page_h, page_map = _page(root)
    viewport = (
        _length(element.get("x", "0"), "image x"),
        _length(element.get("y", "0"), "image y"),
        _length(element.get("width", ""), "image width"),
        _length(element.get("height", ""), "image height"),
    )
    image_view = svg_multiply(page_map, placement)
    payload = _encoded_png(element)
    try:
        with Image.open(BytesIO(payload)) as image:
            if image.format != "PNG" or getattr(image, "is_animated", False):
                raise EmbeddedPNGError("Embedded SVG image must be a single-frame PNG.")
            image.load()
            source_map = _viewport_map(
                (0.0, 0.0, float(image.width), float(image.height)),
                viewport,
                element.get("preserveAspectRatio", "xMidYMid meet"),
            )
            mapping = svg_multiply(image_view, source_map)
            if not all(math.isfinite(n) for n in mapping):
                raise EmbeddedPNGError("Invalid embedded SVG image transform.")
            if _same_page(mapping, image_view, viewport, image.size, page_w, page_h):
                return EmbeddedPNG(image.copy(), payload)
            size = _output_size(mapping, page_w, page_h)
            grid = _grid_map(*size, page_w, page_h)
            positioned = _integer_placement(
                image,
                svg_multiply(grid, mapping),
                _bounds(svg_multiply(grid, image_view), viewport),
                size,
            )
            if positioned is not None:
                return EmbeddedPNG(positioned, None)
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise EmbeddedPNGError("Invalid or excessively large embedded SVG PNG data.") from exc
    return EmbeddedPNG(_render_page(source, root, size, page_w, page_h), None)
