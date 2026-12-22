"""Translate the supported canonical SVG subset into native XS display records."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import binascii
import hashlib
import math
import re
import xml.etree.ElementTree as ET
from copy import deepcopy
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Any
from uuid import uuid4

from PIL import Image, ImageColor
from svgpathtools import Path as SVGPath
from svgpathtools import parse_path

from .svg import SVG_NS
from .xs_defaults import BITMAP_DEFAULTS, LAYERS, PATH_DEFAULTS

_NS = f"{{{SVG_NS}}}"
_XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
_SODIPODI_NS = "{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}"
_NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
_TRANSFORM = re.compile(r"([a-zA-Z]+)\s*\(([^)]*)\)")
_PAINT = {
    "fill": "black",
    "stroke": "none",
    "stroke-width": "1",
    "fill-rule": "nonzero",
    "stroke-linecap": "butt",
    "stroke-linejoin": "miter",
    "stroke-miterlimit": "4",
    "color": "black",
}
_NEUTRAL = {
    "opacity": {"1", "1.0"},
    "fill-opacity": {"1", "1.0"},
    "stroke-opacity": {"1", "1.0"},
    "stroke-dasharray": {"none"},
    "stroke-dashoffset": {"0", "0.0"},
    "display": {"inline"},
    "visibility": {"visible"},
    "vector-effect": {"none"},
    "mask": {"none"},
    "clip-path": {"none"},
    "filter": {"none"},
    "paint-order": {"normal"},
    "marker-start": {"none"},
    "marker-mid": {"none"},
    "marker-end": {"none"},
    "overflow": {"visible", "hidden"},
}
_GEOMETRY = {
    "svg": {"width", "height", "viewBox", "version", "preserveAspectRatio"},
    "g": set(),
    "path": {"d"},
    "circle": {"cx", "cy", "r"},
    "ellipse": {"cx", "cy", "rx", "ry"},
    "rect": {"x", "y", "width", "height", "rx", "ry"},
    "polygon": {"points"},
    "polyline": {"points"},
    "line": {"x1", "y1", "x2", "y2"},
    "image": {"x", "y", "width", "height", "preserveAspectRatio", "href", _XLINK_HREF},
}


class XSRepresentationError(ValueError):
    """An SVG cannot be represented faithfully by the supported XS writer."""


def _number(value: str) -> float:
    if re.fullmatch(_NUMBER, value.strip()) is None:
        raise XSRepresentationError(f"Expected a finite SVG number, got {value!r}.")
    result = float(value)
    if not math.isfinite(result):
        raise XSRepresentationError(f"Non-finite SVG number: {value!r}.")
    return result


def _numbers(value: str) -> list[float]:
    if re.sub(_NUMBER, "", value).strip(" ,\t\r\n"):
        raise XSRepresentationError(f"Invalid SVG numeric list: {value!r}.")
    return [_number(v) for v in re.findall(_NUMBER, value)]


def _length_mm(value: str) -> float:
    match = re.fullmatch(rf"\s*({_NUMBER})mm\s*", value)
    if match is None:
        raise XSRepresentationError("Canonical SVG must declare physical width and height in mm.")
    result = _number(match[1])
    if result <= 0:
        raise XSRepresentationError("Canonical SVG dimensions must be positive.")
    return result


@dataclass(frozen=True)
class _Placement:
    """Orientation-preserving similarity: z -> multiplier*z + offset."""

    multiplier: complex = 1 + 0j
    offset: complex = 0j

    def then_local(self, local: _Placement) -> _Placement:
        result = _Placement(
            self.multiplier * local.multiplier,
            self.multiplier * local.offset + self.offset,
        )
        if (
            not all(
                math.isfinite(value)
                for value in (
                    result.multiplier.real,
                    result.multiplier.imag,
                    result.offset.real,
                    result.offset.imag,
                )
            )
            or abs(result.multiplier) == 0
        ):
            raise XSRepresentationError("SVG transform is singular or non-finite.")
        return result

    @property
    def scale(self) -> float:
        return abs(self.multiplier)


def _transform(value: str) -> _Placement:
    result = _Placement()
    remaining = value.strip()
    while remaining:
        match = _TRANSFORM.match(remaining)
        if match is None:
            raise XSRepresentationError(f"Unsupported SVG transform: {remaining!r}.")
        name, arguments = match.groups()
        v = _numbers(arguments)
        if name == "translate" and len(v) in (1, 2):
            local = _Placement(offset=complex(v[0], v[1] if len(v) == 2 else 0))
        elif name == "scale" and len(v) in (1, 2) and (len(v) == 1 or v[0] == v[1]):
            local = _Placement(complex(v[0]))
        elif name == "rotate" and len(v) in (1, 3):
            angle = math.radians(v[0])
            multiplier = complex(math.cos(angle), math.sin(angle))
            center = complex(v[1], v[2]) if len(v) == 3 else 0j
            local = _Placement(multiplier, center - multiplier * center)
        elif (
            name == "matrix"
            and len(v) == 6
            and math.isclose(v[0], v[3], rel_tol=1e-10, abs_tol=1e-12)
            and math.isclose(v[1], -v[2], rel_tol=1e-10, abs_tol=1e-12)
        ):
            local = _Placement(complex(v[0], v[1]), complex(v[4], v[5]))
        else:
            raise XSRepresentationError(
                f"Unsupported SVG transform (requires uniform scale/rotation/translation): {match[0]}"
            )
        result = result.then_local(local)
        remaining = remaining[match.end() :].lstrip(" ,\t\r\n")
    return result


def _style(element: ET.Element, kind: str, inherited: dict[str, str]) -> dict[str, str]:
    paint = inherited.copy()
    attrs = {
        key: value.strip()
        for key, value in element.attrib.items()
        if key not in _GEOMETRY[kind] | {"id", "style", "transform"}
    }
    for declaration in element.get("style", "").split(";"):
        if not declaration.strip():
            continue
        key, separator, value = declaration.partition(":")
        if not separator:
            raise XSRepresentationError(f"Invalid SVG style: {declaration!r}.")
        attrs[key.strip()] = value.strip()
    for key, value in attrs.items():
        if key in _PAINT:
            if value != "inherit":
                paint[key] = value
        elif key in _NEUTRAL and value in _NEUTRAL[key]:
            continue
        elif key.startswith("data-") or key.startswith("{http://www.inkscape.org/"):
            continue
        elif key.startswith(_SODIPODI_NS):
            continue
        elif key == "aria-label":
            # Accessibility metadata does not affect SVG geometry or paint.
            continue
        elif kind == "path" and key in {"font-weight", "font-size", "font-family", "text-anchor"}:
            # Inkscape's text-to-path export retains the originating typography.
            # The outline is already fully represented by d; never reinterpret it.
            continue
        else:
            raise XSRepresentationError(f"Unsupported SVG attribute/style {key}={value!r}.")
    return paint


def _rgb(value: str, paint: dict[str, str]) -> str:
    if value == "currentColor":
        value = paint["color"]
    try:
        color = ImageColor.getrgb(value)
    except ValueError as exc:
        raise XSRepresentationError(f"Unsupported SVG paint: {value!r}.") from exc
    if len(color) != 3:
        raise XSRepresentationError(f"Transparent SVG paint is unsupported: {value!r}.")
    return "#{:02x}{:02x}{:02x}".format(*color)


def _path_data(element: ET.Element, kind: str) -> str:
    def n(key: str, default: str = "0") -> float:
        return _number(element.get(key, default))

    if kind == "path":
        return element.get("d", "")
    if kind in {"circle", "ellipse"}:
        x, y = n("cx"), n("cy")
        rx, ry = (n("r"), n("r")) if kind == "circle" else (n("rx"), n("ry"))
        if rx <= 0 or ry <= 0:
            raise XSRepresentationError("SVG ellipse radii must be positive.")
        return f"M {x - rx} {y} A {rx} {ry} 0 1 0 {x + rx} {y} A {rx} {ry} 0 1 0 {x - rx} {y} Z"
    if kind == "rect":
        x, y, w, h = n("x"), n("y"), n("width"), n("height")
        if w <= 0 or h <= 0:
            raise XSRepresentationError("SVG rectangle dimensions must be positive.")
        rx = n("rx", element.get("ry", "0"))
        ry = n("ry", element.get("rx", "0"))
        if rx < 0 or ry < 0:
            raise XSRepresentationError("SVG rectangle radii must not be negative.")
        rx, ry = min(rx, w / 2), min(ry, h / 2)
        if not rx or not ry:
            return f"M {x} {y} h {w} v {h} h {-w} Z"
        return (
            f"M {x + rx} {y} H {x + w - rx} A {rx} {ry} 0 0 1 {x + w} {y + ry} "
            f"V {y + h - ry} A {rx} {ry} 0 0 1 {x + w - rx} {y + h} "
            f"H {x + rx} A {rx} {ry} 0 0 1 {x} {y + h - ry} "
            f"V {y + ry} A {rx} {ry} 0 0 1 {x + rx} {y} Z"
        )
    if kind == "line":
        return f"M {n('x1')} {n('y1')} L {n('x2')} {n('y2')}"
    values = _numbers(element.get("points", ""))
    if len(values) < 4 or len(values) % 2:
        raise XSRepresentationError("Invalid SVG polygon/polyline points.")
    points = " ".join(str(v) for v in values)
    return f"M {points}" + (" Z" if kind == "polygon" else "")


@dataclass
class SVGDisplays:
    """Canvas-local native records and original embedded image resources."""

    displays: list[dict[str, Any]] = field(default_factory=list)
    groups: dict[str, Any] = field(default_factory=dict)
    layers: dict[str, Any] = field(default_factory=dict)
    images: dict[str, bytes] = field(default_factory=dict)


def _vector(
    element: ET.Element, kind: str, placement: _Placement, paint: dict[str, str]
) -> tuple[dict[str, Any], str]:
    filled = paint["fill"] != "none"
    stroked = paint["stroke"] != "none"
    if filled == stroked:
        raise XSRepresentationError("Expected exactly one visible vector fill or stroke.")
    if paint["fill-rule"] not in {"nonzero", "evenodd"}:
        raise XSRepresentationError("Unsupported SVG fill rule.")
    d = _path_data(element, kind)
    if not d.strip():
        raise XSRepresentationError("Empty SVG path.")
    try:
        path = parse_path(d)
        if not len(path):
            raise XSRepresentationError("Empty SVG geometry.")
        # Rotation is flattened into path coordinates, while positive uniform
        # scale and translation use the same XS transform form as native imports.
        angle = math.degrees(math.atan2(placement.multiplier.imag, placement.multiplier.real))
        if abs(angle) > 1e-10:
            rotated = path.rotated(angle, origin=0j)
            if not isinstance(rotated, SVGPath):
                raise XSRepresentationError("SVG path rotation did not produce a Path.")
            path = rotated
            d = path.d()
        subpaths = path.continuous_subpaths()
        closed = all(subpath.isclosed() for subpath in subpaths)
        x0, x1, y0, y1 = path.bbox()
    except (ValueError, TypeError, AssertionError, IndexError, ZeroDivisionError) as exc:
        raise XSRepresentationError(f"Invalid or unsupported SVG path: {exc}") from exc
    if filled and not closed:
        raise XSRepresentationError("Open filled SVG paths require explicit closure.")
    if not all(math.isfinite(v) for v in (x0, x1, y0, y1)) or (x0 == x1 and y0 == y1):
        raise XSRepresentationError("SVG path bounds are empty or non-finite.")
    s = placement.scale
    x, y = placement.offset.real, placement.offset.imag
    rgb = _rgb(paint["fill"] if filled else paint["stroke"], paint)
    result = deepcopy(PATH_DEFAULTS)
    result.update(
        x=x + x0 * s,
        y=y + y0 * s,
        width=(x1 - x0) * s,
        height=(y1 - y0) * s,
        offsetX=x,
        offsetY=y,
        graphicX=x,
        graphicY=y,
        scale={"x": s, "y": s},
        transform=[s, 0, 0, s, x, y],
        dPath=d,
        isFill=filled,
        isClosePath=closed,
        isCompoundPath=len(subpaths) > 1,
        fillRule=paint["fill-rule"],
        enableDash=stroked,
    )
    result["fill"].update(visible=filled, color=int(rgb[1:], 16) if filled else 0)
    width = _number(paint["stroke-width"].removesuffix("px")) if stroked else 1.0
    if stroked and width <= 0:
        raise XSRepresentationError("SVG stroke width must be positive.")
    result["stroke"].update(
        visible=stroked,
        color=int(rgb[1:], 16) if stroked else 0,
        width=(width if stroked else 1) * s * 72 / 25.4,
        cap=paint["stroke-linecap"],
        join=paint["stroke-linejoin"],
        miterLimit=_number(paint["stroke-miterlimit"]) if stroked else 4,
    )
    if stroked and (
        paint["stroke-linecap"] not in {"butt", "round", "square"}
        or paint["stroke-linejoin"] not in {"miter", "round", "bevel"}
    ):
        raise XSRepresentationError("Unsupported SVG stroke cap or join.")
    return result, rgb


def _bitmap(
    element: ET.Element, placement: _Placement, canvas: SVGDisplays
) -> tuple[dict[str, Any], str]:
    href = element.get("href", element.get(_XLINK_HREF, ""))
    prefix, sep, encoded = href.partition(",")
    if not sep or prefix != "data:image/png;base64":
        raise XSRepresentationError("Only self-contained embedded PNG images are supported.")
    try:
        pixels = base64.b64decode("".join(encoded.split()), validate=True)
        with Image.open(BytesIO(pixels)) as image:
            if image.format != "PNG" or getattr(image, "n_frames", 1) != 1:
                raise XSRepresentationError("Embedded image must be a single-frame PNG.")
            pw, ph = image.size
            image.verify()
    except (ValueError, OSError, binascii.Error, Image.DecompressionBombError) as exc:
        raise XSRepresentationError(f"Invalid embedded PNG: {exc}") from exc
    if abs(placement.multiplier.imag) > 1e-10 or placement.multiplier.real <= 0:
        raise XSRepresentationError("Rotated or reflected PNG placement is unsupported.")
    s = placement.scale
    x = _number(element.get("x", "0")) * s + placement.offset.real
    y = _number(element.get("y", "0")) * s + placement.offset.imag
    w = _number(element.get("width", "")) * s
    h = _number(element.get("height", "")) * s
    if w <= 0 or h <= 0:
        raise XSRepresentationError("SVG image dimensions must be positive.")
    aspect = element.get("preserveAspectRatio", "xMidYMid meet")
    if aspect in {"xMidYMid", "xMidYMid meet"}:
        scale = min(w / pw, h / ph)
        x, y = x + (w - pw * scale) / 2, y + (h - ph * scale) / 2
        w, h = pw * scale, ph * scale
    elif aspect != "none":
        raise XSRepresentationError(f"Unsupported PNG preserveAspectRatio: {aspect!r}.")
    sx, sy = w / pw, h / ph
    resource = f"resources/{hashlib.sha256(pixels).hexdigest()}.png"
    canvas.images[resource] = pixels
    result = deepcopy(BITMAP_DEFAULTS)
    result.update(
        x=x,
        y=y,
        offsetX=x,
        offsetY=y,
        width=w,
        height=h,
        originWidth=pw,
        originHeight=ph,
        scale={"x": sx, "y": sy},
        transform=[sx, 0, 0, sy, x, y],
        lockRatio=math.isclose(sx, sy),
        dpi={"dpiX": 25.4 / sx, "dpiY": 25.4 / sy},
        resourcePath=resource,
    )
    return result, "#000000"


def read_svg_displays(source: Path, title: str) -> SVGDisplays:
    """Read one physically dimensioned SVG; reject unsupported appearance."""
    try:
        raw = source.read_bytes()
        if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
            raise XSRepresentationError("SVG document types and entities are unsupported.")
        root = ET.fromstring(raw)
        if root.tag != _NS + "svg":
            raise XSRepresentationError("Expected an SVG document.")
        w, h = _length_mm(root.get("width", "")), _length_mm(root.get("height", ""))
        box = _numbers(root.get("viewBox", ""))
        if len(box) != 4 or box[2] <= 0 or box[3] <= 0:
            raise XSRepresentationError("Expected a positive four-number SVG viewBox.")
        x0, y0, bw, bh = box
        sx, sy = w / bw, h / bh
        if not math.isclose(sx, sy, rel_tol=1e-5):
            raise XSRepresentationError("SVG viewport and viewBox must have the same aspect ratio.")
        if root.get("preserveAspectRatio", "xMidYMid meet") not in {
            "xMidYMid meet",
            "xMidYMid",
            "none",
        }:
            raise XSRepresentationError("Unsupported SVG viewport alignment.")
        # Each canvas starts at the same 10 mm page margin. This is placement,
        # not a jig, bed-fit or machine-specific layout decision.
        s = min(sx, sy)
        placement = _Placement(
            complex(s), complex(10 - x0 * s + (w - bw * s) / 2, 10 - y0 * s + (h - bh * s) / 2)
        )
        canvas = SVGDisplays()
        digest = hashlib.sha256(raw).hexdigest()

        def walk(
            element: ET.Element, parent: _Placement, inherited: dict[str, str], tags: list[str]
        ) -> None:
            if element.tag in {
                _NS + "title",
                _NS + "desc",
                _NS + "metadata",
                _SODIPODI_NS + "namedview",
            } or (element.tag == _NS + "defs" and not len(element)):
                return
            kind = element.tag.removeprefix(_NS)
            if element.tag != _NS + kind or kind not in _GEOMETRY:
                raise XSRepresentationError(f"Unsupported SVG element: {element.tag}.")
            if kind == "svg" and element is not root:
                raise XSRepresentationError("Nested SVG viewports are unsupported.")
            paint = _style(element, kind, inherited)
            local = parent.then_local(_transform(element.get("transform", "")))
            if kind in {"svg", "g"}:
                tag = "g-" + str(uuid4())
                start = len(canvas.displays)
                for child in element:
                    walk(child, local, paint, [tag, *tags])
                if len(canvas.displays) > start:
                    canvas.groups[tag] = {
                        "groupName": title if kind == "svg" else element.get("id", "group"),
                        "groupTag": tag,
                        "visible": True,
                        "enableTransform": True,
                        "zOrder": len(canvas.displays),
                        "rotation": 0,
                    }
                return
            if len(element):
                raise XSRepresentationError(f"Unexpected children within SVG {kind}.")
            if kind == "image":
                display, rgb = _bitmap(element, local, canvas)
            else:
                display, rgb = _vector(element, kind, local, paint)
            layer = LAYERS.get(rgb, rgb)
            canvas.layers.setdefault(
                layer, {"name": layer.upper(), "order": len(canvas.layers) + 1, "visible": True}
            )
            order = len(canvas.displays) + 1
            display.update(
                id=str(uuid4()),
                name=element.get("id", f"{kind}-{order}"),
                zOrder=order,
                groupTags=tags,
                originColor=rgb,
                layerTag=layer,
                layerColor=layer,
                customData={
                    "from": {"xtool_trace_id": "sha256:" + digest},
                    "tabBreaks": {},
                    "startPoint": {},
                },
            )
            bounds = (display["x"], display["y"], display["width"], display["height"])
            if not all(math.isfinite(v) for v in bounds):
                raise XSRepresentationError("Non-finite SVG display bounds.")
            # Do not silently discard viewport clipping. Small rounding differences
            # are possible in canonical SVG; stroke centerlines define bounds.
            x, y, dw, dh = bounds
            if x < 9.99 or y < 9.99 or x + dw > 10 + w + 0.01 or y + dh > 10 + h + 0.01:
                raise XSRepresentationError(
                    "SVG geometry extends outside the supported physical viewport."
                )
            canvas.displays.append(display)

        walk(root, placement, _PAINT, [])
        if not canvas.displays:
            raise XSRepresentationError("SVG contains no supported visible geometry.")
        return canvas
    except (OSError, ET.ParseError, XSRepresentationError) as exc:
        raise XSRepresentationError(f"{title}: {exc}") from exc
