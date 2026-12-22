"""Register a bounded, self-contained hybrid SVG without rendering its content."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import binascii
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageColor
from svgpathtools import Path as SVGPath
from svgpathtools import parse_path

from lowkey_artifact_builder.model.models.artwork.occupied import (
    OccupiedSupport,
    Point,
    path_support,
    read_png_support,
)
from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    SVG_IDENTITY,
    SVGMatrix,
    svg_apply,
    svg_multiply,
    svg_transform_matrix,
)
from lowkey_artifact_builder.tools.svg import presentation_dimensions

_NS = "{http://www.w3.org/2000/svg}"
_XLINK = "{http://www.w3.org/1999/xlink}href"
_NAMEDVIEW = "{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}namedview"
_NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
_UNITS = {
    "": 1.0,
    "px": 1.0,
    "mm": 96 / 25.4,
    "cm": 96 / 2.54,
    "in": 96.0,
    "pt": 96 / 72,
    "pc": 16.0,
    "q": 96 / 101.6,
}
_PAINT = {"fill", "stroke", "fill-rule"}
_ASPECT = {"none", "xMidYMid", "xMidYMid meet"}
_METADATA = {_NS + "title", _NS + "desc", _NS + "metadata", _NAMEDVIEW}
_GEOMETRY = {
    "svg": {"width", "height", "viewBox", "version", "preserveAspectRatio"},
    "g": {"transform"},
    "path": {"d", "transform"},
    "image": {"x", "y", "width", "height", "href", _XLINK, "preserveAspectRatio", "transform"},
}


class HybridSVGError(ValueError):
    """The authored SVG cannot be faithfully preserved as a hybrid Product."""


def _number(value: str) -> float:
    if not re.fullmatch(_NUMBER, value.strip()):
        raise HybridSVGError(f"Expected a finite numeric SVG coordinate, got {value!r}.")
    result = float(value)
    if not math.isfinite(result):
        raise HybridSVGError("Non-finite SVG coordinate.")
    return result


def _length(value: str) -> float:
    match = re.fullmatch(rf"\s*({_NUMBER})(px|mm|cm|in|pt|pc|q)?\s*", value)
    if match is None:
        raise HybridSVGError(f"Expected an absolute SVG page dimension, got {value!r}.")
    result = _number(match[1]) * _UNITS[match[2] or ""]
    if not math.isfinite(result) or result <= 0:
        raise HybridSVGError("Hybrid SVG page dimensions must be positive and finite.")
    return result


def _page(root: ET.Element) -> tuple[float, float, float, float]:
    if root.tag != _NS + "svg":
        raise HybridSVGError("Hybrid Artwork requires an SVG document.")
    parts = root.get("viewBox", "").replace(",", " ").split()
    if len(parts) != 4:
        raise HybridSVGError("Hybrid Artwork requires an explicit four-number SVG viewBox.")
    x, y, width, height = (_number(part) for part in parts)
    if min(width, height) <= 0 or not all(math.isfinite(v) for v in (x + width, y + height)):
        raise HybridSVGError("Hybrid SVG viewBox must describe a positive finite page.")
    page_width = _length(root.get("width", ""))
    page_height = _length(root.get("height", ""))
    if not math.isclose(page_width / width, page_height / height, rel_tol=1e-6):
        raise HybridSVGError("Hybrid SVG page and viewBox must have the same aspect ratio.")
    if root.get("preserveAspectRatio", "xMidYMid meet") not in _ASPECT:
        raise HybridSVGError("Unsupported hybrid SVG page alignment.")
    return x, y, width, height


@dataclass(frozen=True)
class RegisteredHybridArtwork:
    """The reusable SVG Product and the common registered page in source units."""

    path: Path
    x: float
    y: float
    width: float
    height: float

    @classmethod
    def load(cls, source: Path) -> RegisteredHybridArtwork:
        return cls(source, *_page(ET.parse(source).getroot()))


def _placement(element: ET.Element, parent: SVGMatrix) -> SVGMatrix:
    if "transform" not in element.attrib:
        return parent
    a, b, c, d, e, f = svg_transform_matrix(element.attrib["transform"])
    if (
        not all(math.isfinite(v) for v in (a, b, c, d, e, f))
        or a <= 0
        or b != 0
        or c != 0
        or a != d
    ):
        raise HybridSVGError(
            "Hybrid SVG transforms require positive uniform scale and translation."
        )
    # Normalize equivalent transform lists without changing geometry, so later
    # consumers need not re-interpret arbitrary authored affine operations.
    element.set("transform", f"matrix({a:.17g} 0 0 {a:.17g} {e:.17g} {f:.17g})")
    result = svg_multiply(parent, (a, 0.0, 0.0, a, e, f))
    if not all(math.isfinite(v) for v in result) or result[0] <= 0:
        raise HybridSVGError("Hybrid SVG transform exceeds finite coordinates.")
    return result


def _embedded_png_bytes(element: ET.Element) -> bytes:
    if "href" in element.attrib and _XLINK in element.attrib:
        raise HybridSVGError("Hybrid SVG image must have one unambiguous href.")
    href = element.get("href", element.get(_XLINK, ""))
    prefix, sep, encoded = href.partition(",")
    if not sep or prefix != "data:image/png;base64":
        raise HybridSVGError("Hybrid Artwork requires a self-contained Base64 PNG image.")
    try:
        return base64.b64decode("".join(encoded.split()), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise HybridSVGError(f"Invalid hybrid PNG: {exc}") from exc


def _validate_png(element: ET.Element) -> None:
    png = _embedded_png_bytes(element)
    try:
        with Image.open(BytesIO(png)) as image:
            if image.format != "PNG" or getattr(image, "n_frames", 1) != 1:
                raise HybridSVGError("Hybrid Artwork requires a single-frame PNG.")
            image.verify()
    except (ValueError, OSError, binascii.Error, Image.DecompressionBombError) as exc:
        raise HybridSVGError(f"Invalid hybrid PNG: {exc}") from exc
    # Keep the original encoded image, not Pillow's decoded pixels.
    if element.get("preserveAspectRatio", "xMidYMid meet") not in _ASPECT:
        raise HybridSVGError("Unsupported hybrid PNG preserveAspectRatio.")


def hybrid_occupied_support(artwork: RegisteredHybridArtwork) -> OccupiedSupport:
    """Bound the bitmap and vector union in page-relative registered units.

    Registration already established the supported hierarchy and appearance.
    Decode alpha only for fitting; preserve the original path and PNG payload.
    """
    root = ET.parse(artwork.path).getroot()
    points: list[Point] = []
    # Limit conservative curved-edge overestimation to 0.1% of the page's
    # longest edge. The support is used for containment, not clipping.
    tolerance = max(artwork.width, artwork.height) * 0.001

    def visit(element: ET.Element, parent: SVGMatrix) -> None:
        matrix = _placement(element, parent)
        if element.tag in {_NS + "svg", _NS + "g"}:
            for child in element:
                visit(child, matrix)
            return
        if element.tag == _NS + "image":
            raster = read_png_support(_embedded_png_bytes(element))
            x = _number(element.get("x", "0"))
            y = _number(element.get("y", "0"))
            width = _number(element.get("width", ""))
            height = _number(element.get("height", ""))
            sx, sy = width / raster.width, height / raster.height
            aspect = element.get("preserveAspectRatio", "xMidYMid meet")
            if aspect in {"xMidYMid", "xMidYMid meet"}:
                sx = sy = min(sx, sy)
                x += (width - raster.width * sx) / 2
                y += (height - raster.height * sy) / 2
            elif aspect != "none":
                raise HybridSVGError("Unsupported hybrid PNG preserveAspectRatio.")
            points.extend(
                svg_apply(matrix, complex(x + px * sx, y + py * sy)) for px, py in raster.points
            )
        elif element.tag == _NS + "path":
            points.extend(
                svg_apply(matrix, complex(px, py))
                for px, py in path_support(element.get("d", ""), tolerance=tolerance / matrix[0])
            )
        else:
            raise HybridSVGError(f"Unsupported registered hybrid element: {element.tag}.")

    # Match the page-relative origin used by SHAPE's common raster-page fit.
    visit(root, (1.0, 0.0, 0.0, 1.0, -artwork.x, -artwork.y))
    return OccupiedSupport(tuple(points))


def register_hybrid_svg(source: Path, output: Path, *, presentation_size: float) -> None:
    """Validate the initial hybrid subset and write its canonical physical SVG."""
    raw = source.read_bytes()
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise HybridSVGError("SVG document types and entities are unsupported.")
    root = ET.fromstring(raw)
    x, y, width, height = _page(root)
    ids: set[str] = set()
    images = paths = 0
    tolerance = max(width, height) * 1e-7

    def bounded(left: float, top: float, right: float, bottom: float, matrix: SVGMatrix) -> None:
        s, _, _, _, dx, dy = matrix
        coordinates = (left * s + dx, top * s + dy, right * s + dx, bottom * s + dy)
        mapped_left, mapped_top, mapped_right, mapped_bottom = coordinates
        if (
            not all(math.isfinite(v) for v in coordinates)
            or mapped_left < x - tolerance
            or mapped_top < y - tolerance
            or mapped_right > x + width + tolerance
            or mapped_bottom > y + height + tolerance
        ):
            raise HybridSVGError("Hybrid SVG geometry extends beyond the registered page.")

    def visit(element: ET.Element, inherited: dict[str, str], parent: SVGMatrix) -> None:
        nonlocal images, paths
        kind = element.tag.removeprefix(_NS)
        if element.tag != _NS + kind or kind not in _GEOMETRY:
            raise HybridSVGError(f"Unsupported hybrid SVG element: {element.tag}.")
        if kind == "svg" and element is not root:
            raise HybridSVGError("Nested SVG viewports are unsupported in hybrid Artwork.")
        paint = inherited.copy()
        for key, value in list(element.attrib.items()):
            if key in _PAINT:
                if value != "inherit":
                    paint[key] = value
            elif key == "id":
                if not value or value in ids:
                    raise HybridSVGError(f"Invalid or duplicate SVG identifier: {value!r}.")
                ids.add(value)
            elif key in _GEOMETRY[kind]:
                continue
            elif key.startswith(("{http://www.inkscape.org/", "{http://sodipodi.sourceforge.net/")):
                del element.attrib[key]
            else:
                raise HybridSVGError(f"Unsupported hybrid SVG attribute: {key}.")
        matrix = _placement(element, parent)

        if kind in {"svg", "g"}:
            for child in list(element):
                if child.tag in _METADATA or (child.tag == _NS + "defs" and not len(child)):
                    # Editor/document metadata cannot participate in manufacturing.
                    element.remove(child)
                else:
                    visit(child, paint, matrix)
            return
        if len(element):
            raise HybridSVGError(f"Unexpected children inside hybrid SVG {kind}.")

        if kind == "image":
            images += 1
            _validate_png(element)
            left = _number(element.get("x", "0"))
            top = _number(element.get("y", "0"))
            w = _number(element.get("width", ""))
            h = _number(element.get("height", ""))
            if min(w, h) <= 0:
                raise HybridSVGError("Hybrid image dimensions must be positive.")
            bounded(left, top, left + w, top + h, matrix)
            return

        paths += 1
        if paint["fill"] == "none" or paint["stroke"] != "none":
            raise HybridSVGError("Hybrid vector paths require solid fills without strokes.")
        if paint["fill-rule"] not in {"nonzero", "evenodd"}:
            raise HybridSVGError("Unsupported hybrid SVG fill rule.")
        try:
            color = ImageColor.getrgb(paint["fill"])
            if len(color) != 3:
                raise HybridSVGError("Hybrid vector paths require opaque solid colors.")
            path = parse_path(element.get("d", ""))
            if not isinstance(path, SVGPath) or not len(path):
                raise HybridSVGError("Hybrid Artwork requires nonempty vector geometry.")
            if not all(subpath.isclosed() for subpath in path.continuous_subpaths()):
                raise HybridSVGError("Hybrid vector paths must be explicitly closed.")
            x0, x1, y0, y1 = path.bbox()
        except (ValueError, TypeError, AssertionError, IndexError, ZeroDivisionError) as exc:
            raise HybridSVGError(f"Invalid hybrid vector path: {exc}") from exc
        if x1 <= x0 or y1 <= y0:
            raise HybridSVGError("Hybrid vector paths must have positive planar bounds.")
        bounded(x0, y0, x1, y1, matrix)

    visit(root, {"fill": "black", "stroke": "none", "fill-rule": "nonzero"}, SVG_IDENTITY)
    if images != 1 or paths < 1:
        raise HybridSVGError(
            "Hybrid Artwork requires exactly one embedded PNG and at least one vector path."
        )

    # Root-level paint applies equally after embedding the registered fragment
    # in Shape; move it inside the page rather than discarding it on import.
    root_paint = {key: root.attrib.pop(key) for key in _PAINT if key in root.attrib}
    if root_paint:
        group = ET.Element(_NS + "g", root_paint)
        for child in list(root):
            root.remove(child)
            group.append(child)
        root.append(group)

    physical_width, physical_height = presentation_dimensions(width, height, presentation_size)
    root.set("width", physical_width)
    root.set("height", physical_height)
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.register_namespace("", _NS[1:-1])
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)
