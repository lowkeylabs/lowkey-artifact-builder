"""Normalize supported native SVG strokes into ordinary filled Artwork paths."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator

from PIL import ImageColor
from shapely import BufferCapStyle, BufferJoinStyle
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union
from svgpathtools import parse_path

from lowkey_artifact_builder.formats.svg import SVG_NS
from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    SVG_IDENTITY,
    SVGGeometryError,
    _polygon_paths,
    _sample_subpath,
    _style_value,
)

_PATH = f"{{{SVG_NS}}}path"
_GROUP = f"{{{SVG_NS}}}g"
_PRIMITIVES = {f"{{{SVG_NS}}}{name}" for name in ("ellipse", "rect", "line", "polyline", "polygon")}
_NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
_NUMBERS = re.compile(_NUMBER)
_STROKE_DEFAULTS = {
    "stroke": "none",
    "stroke-width": "1",
    "stroke-linecap": "butt",
    "stroke-linejoin": "miter",
    "stroke-miterlimit": "4",
    "stroke-dasharray": "none",
    "stroke-dashoffset": "0",
    "stroke-opacity": "1",
    "fill": "black",
    "fill-opacity": "1",
    "paint-order": "normal",
    "color": "black",
    "marker-start": "none",
    "marker-mid": "none",
    "marker-end": "none",
}
_STROKE_PROPERTIES = {name for name in _STROKE_DEFAULTS if name.startswith("stroke")}
type XY = tuple[float, float]


def _length(value: str, name: str) -> float:
    """Accept user units and px; do not silently misinterpret relative units."""
    token = value.strip()
    if token.endswith("px"):
        token = token[:-2]
    if re.fullmatch(_NUMBER, token) is None:
        raise SVGGeometryError(f"Unsupported SVG {name}: {value!r}; use numeric user units.")
    result = float(token)
    if not math.isfinite(result):
        raise SVGGeometryError(f"Non-finite SVG {name}: {value!r}.")
    return result


def normalize_native_primitives(root: ET.Element[str]) -> None:
    """Normalize additional native primitives; circles use the existing normalizer."""
    for parent in root.iter():
        for index, element in enumerate(list(parent)):
            kind = element.tag
            if kind not in _PRIMITIVES:
                continue
            kind = kind.rsplit("}", 1)[-1]

            def number(
                name: str, default: str = "0", *, node: ET.Element[str] = element
            ) -> float:
                return _length(node.get(name, default), name)

            def xy(x: float, y: float) -> str:
                return f"{x:.17g} {y:.17g}"

            geometry_names: set[str]
            if kind == "ellipse":
                cx, cy, rx, ry = (number(name) for name in ("cx", "cy", "rx", "ry"))
                if rx <= 0 or ry <= 0:
                    raise SVGGeometryError("Native SVG ellipse requires positive radii.")
                right, left = xy(cx + rx, cy), xy(cx - rx, cy)
                radii = xy(rx, ry)
                data = f"M {right} A {radii} 0 1 0 {left} A {radii} 0 1 0 {right} Z"
                geometry_names = {"cx", "cy", "rx", "ry"}
            elif kind == "rect":
                x, y, width, height = (number(name) for name in ("x", "y", "width", "height"))
                if width <= 0 or height <= 0:
                    raise SVGGeometryError("Native SVG rectangle requires positive dimensions.")
                rx = number("rx", element.get("ry", "0"))
                ry = number("ry", element.get("rx", "0"))
                if rx < 0 or ry < 0:
                    raise SVGGeometryError("Native SVG rectangle radii cannot be negative.")
                rx, ry = min(rx, width / 2), min(ry, height / 2)
                if rx == 0 or ry == 0:
                    data = f"M {xy(x, y)} H {x + width:.17g} V {y + height:.17g} H {x:.17g} Z"
                else:
                    right, bottom = x + width, y + height
                    radii = xy(rx, ry)
                    data = (
                        f"M {xy(x + rx, y)} H {right - rx:.17g} "
                        f"A {radii} 0 0 1 {xy(right, y + ry)} V {bottom - ry:.17g} "
                        f"A {radii} 0 0 1 {xy(right - rx, bottom)} H {x + rx:.17g} "
                        f"A {radii} 0 0 1 {xy(x, bottom - ry)} V {y + ry:.17g} "
                        f"A {radii} 0 0 1 {xy(x + rx, y)} Z"
                    )
                geometry_names = {"x", "y", "width", "height", "rx", "ry"}
            elif kind == "line":
                x1, y1, x2, y2 = (number(name) for name in ("x1", "y1", "x2", "y2"))
                data = f"M {xy(x1, y1)} L {xy(x2, y2)}"
                geometry_names = {"x1", "y1", "x2", "y2"}
            else:
                points = element.get("points", "")
                values = [float(value) for value in _NUMBERS.findall(points)]
                if (
                    _NUMBERS.sub("", points).strip(" ,\t\r\n")
                    or len(values) < 4
                    or len(values) % 2
                    or not all(math.isfinite(value) for value in values)
                ):
                    raise SVGGeometryError(f"Invalid native SVG {kind} points.")
                data = "M " + " L ".join(
                    xy(x, y) for x, y in zip(values[::2], values[1::2], strict=True)
                )
                if kind == "polygon":
                    data += " Z"
                geometry_names = {"points"}

            if any(
                declaration.partition(":")[0].strip().lower() in geometry_names
                for declaration in element.get("style", "").split(";")
            ):
                raise SVGGeometryError(
                    f"Unsupported CSS geometry on native SVG {kind}; use geometry attributes."
                )
            attributes = {k: v for k, v in element.attrib.items() if k not in geometry_names}
            attributes["d"] = data
            path = ET.Element(_PATH, attributes)
            if kind == "line":
                # A line never paints a filled interior, even if fill is inherited.
                _set_paint(path, "fill", "none")
            path.tail = element.tail
            parent.remove(element)
            parent.insert(index, path)


def _set_paint(element: ET.Element[str], name: str, value: str) -> None:
    """Set an explicit presentation property without an overriding inline declaration."""
    element.set(name, value)
    _remove_style_properties(element, {name})


def _remove_style_properties(element: ET.Element[str], names: set[str]) -> None:
    style = element.get("style")
    if style is not None:
        remaining = ";".join(
            item for item in style.split(";") if item.partition(":")[0].strip().lower() not in names
        ).strip(";")
        if remaining:
            element.set("style", remaining)
        else:
            element.attrib.pop("style", None)


def _subpaths(data: str) -> Iterator[tuple[list[XY], bool]]:
    """Retain explicit move/close boundaries, unlike continuous_subpaths()."""
    current = 0j
    for move in re.split(r"(?=[Mm])", data.strip()):
        if not move:
            continue
        if move[0] not in "Mm":
            raise SVGGeometryError("A stroked SVG path must begin with a move command.")
        for index, chunk in enumerate(re.split(r"(?<=[Zz])", move)):
            if not chunk.strip():
                continue
            if index:
                # SVG permits further drawing commands after closepath.
                chunk = f"M {current.real:.17g} {current.imag:.17g} {chunk}"
            closed = chunk.rstrip().endswith(("Z", "z"))
            try:
                path = parse_path(chunk, current_pos=current)
            except (ValueError, TypeError, IndexError, AssertionError) as exc:
                raise SVGGeometryError("Invalid stroked native SVG path.") from exc
            if not path:
                values = _NUMBERS.findall(chunk)
                if len(values) == 2:
                    position = complex(float(values[0]), float(values[1]))
                    current = current + position if chunk[0] == "m" else position
                continue
            current = path[-1].end
            points = _sample_subpath(path, SVG_IDENTITY)
            if closed:
                current = path[0].start
                if points[-1] != points[0]:
                    points.append(points[0])
            # Repeated consecutive points do not define stroke directions.
            distinct = [points[0]]
            for point in points[1:]:
                if point != distinct[-1]:
                    distinct.append(point)
            yield distinct, closed


def _miter_wedge(
    first: XY, vertex: XY, last: XY, radius: float, limit: float
) -> tuple[Polygon | None, bool]:
    """Return the allowed outer miter triangle, or indicate SVG bevel fallback."""
    ux, uy = vertex[0] - first[0], vertex[1] - first[1]
    vx, vy = last[0] - vertex[0], last[1] - vertex[1]
    ul, vl = math.hypot(ux, uy), math.hypot(vx, vy)
    if ul == 0 or vl == 0:
        return None, False
    ux, uy, vx, vy = ux / ul, uy / ul, vx / vl, vy / vl
    cross = ux * vy - uy * vx
    dot = max(-1.0, min(1.0, ux * vx + uy * vy))
    if abs(cross) < 1e-12:
        return None, dot < 0
    ratio = math.sqrt(2 / (1 + dot)) if dot > -1 else math.inf
    if ratio > limit:
        return None, True
    side = -1 if cross > 0 else 1
    ax, ay = -uy * side, ux * side
    bx, by = -vy * side, vx * side
    px, py = vertex
    outer_a = (px + radius * ax, py + radius * ay)
    outer_b = (px + radius * bx, py + radius * by)
    tip = (px + radius * (ax + bx) / (1 + dot), py + radius * (ay + by) / (1 + dot))
    return Polygon([outer_a, tip, outer_b]), False


def _buffer_subpath(
    points: list[XY], closed: bool, radius: float, cap: str, join: str, limit: float
) -> BaseGeometry:
    """Expand a centerline in local user units, before authored transforms."""
    cap_style = {
        "butt": BufferCapStyle.flat,
        "round": BufferCapStyle.round,
        "square": BufferCapStyle.square,
    }[cap]
    if len(points) == 1:
        if closed or cap == "butt":
            return Polygon()
        return Point(points[0]).buffer(radius, quad_segs=32, cap_style=cap_style)

    line = LineString(points)
    # An open path that returns to its starting position still has two caps.
    # Split only this special case so GEOS cannot interpret the join as closed.
    if not closed and points[0] == points[-1]:
        split = next(i for i, point in enumerate(points[1:-1], 1) if point != points[0])
        parts = [
            _buffer_subpath(points[: split + 1], False, radius, "butt", join, limit),
            _buffer_subpath(points[split:], False, radius, "butt", join, limit),
        ]
        # Fill the interior join at the split without adding an artificial cap.
        if points[split - 1] != points[split + 1]:
            parts.append(
                _buffer_subpath(
                    points[split - 1 : split + 2], False, radius, "butt", join, limit
                )
            )
        elif join == "round":
            parts.append(Point(points[split]).buffer(radius, quad_segs=32))
        if cap == "round":
            parts.append(Point(points[0]).buffer(radius, quad_segs=32))
        elif cap == "square":
            for endpoint, neighbor in ((points[0], points[1]), (points[-1], points[-2])):
                x, y = endpoint
                dx, dy = x - neighbor[0], y - neighbor[1]
                length = math.hypot(dx, dy)
                dx, dy = radius * dx / length, radius * dy / length
                parts.append(
                    Polygon(
                        [
                            (x - dy, y + dx),
                            (x + dy, y - dx),
                            (x + dx + dy, y + dy - dx),
                            (x + dx - dy, y + dy + dx),
                        ]
                    )
                )
        return unary_union(parts)

    if join != "miter":
        join_style = {"round": BufferJoinStyle.round, "bevel": BufferJoinStyle.bevel}[join]
        return line.buffer(radius, quad_segs=32, cap_style=cap_style, join_style=join_style)

    vertices = points[:-1] if closed else points
    triples = (
        zip(vertices[-1:] + vertices[:-1], vertices, vertices[1:] + vertices[:1], strict=True)
        if closed
        else zip(vertices[:-2], vertices[1:-1], vertices[2:], strict=True)
    )
    wedges: list[BaseGeometry] = []
    fallback = False
    for first, vertex, last in triples:
        wedge, bevel = _miter_wedge(first, vertex, last, radius, limit)
        fallback |= bevel
        if wedge is not None:
            wedges.append(wedge)
    if not fallback:
        return line.buffer(
            radius,
            quad_segs=32,
            cap_style=cap_style,
            join_style=BufferJoinStyle.mitre,
            mitre_limit=limit,
        )

    # GEOS clips over-limit miters, whereas SVG falls back to a bevel.
    # Start with beveled joins and add only the miters allowed by SVG.
    base = line.buffer(
        radius, quad_segs=32, cap_style=cap_style, join_style=BufferJoinStyle.bevel
    )
    return unary_union([base, *wedges])


def _opaque_color(value: str) -> str:
    try:
        color = ImageColor.getrgb(value)
    except ValueError as exc:
        raise SVGGeometryError(f"Unsupported native SVG paint: {value!r}. Use a solid RGB color.") from exc
    if len(color) != 3:
        raise SVGGeometryError(f"Unsupported transparent SVG paint: {value!r}.")
    return "#{:02x}{:02x}{:02x}".format(*color)

def _validate_stroke_document(root: ET.Element[str]) -> None:
    """Reject compositing which the opaque region contract cannot represent."""
    for element in root.iter():
        if element.tag == f"{{{SVG_NS}}}style" or element.get("class"):
            raise SVGGeometryError("Unsupported CSS stylesheet/class in native stroked SVG.")
        for name, default in (
            ("opacity", "1"),
            ("fill-opacity", "1"),
            ("stroke-opacity", "1"),
            ("mask", "none"),
            ("clip-path", "none"),
            ("filter", "none"),
            ("mix-blend-mode", "normal"),
            ("isolation", "auto"),
            ("display", "inline"),
            ("visibility", "visible"),
            ("vector-effect", "none"),
            ("marker", "none"),
            ("marker-start", "none"),
            ("marker-mid", "none"),
            ("marker-end", "none"),
        ):
            value = _style_value(element, name, default)
            if value != default and not (
                name.endswith("opacity") and value in {"1.0", "100%", "inherit"}
            ):
                raise SVGGeometryError(f"Unsupported {name} in native stroked SVG: {value!r}.")


def normalize_native_strokes(root: ET.Element[str]) -> None:
    """Materialize inherited solid strokes as filled paths in document paint order."""
    paths: list[tuple[ET.Element[str], ET.Element[str], dict[str, str]]] = []

    def visit(parent: ET.Element[str], inherited: dict[str, str]) -> None:
        effective = {
            name: _style_value(parent, name, value) for name, value in inherited.items()
        }
        for name, value in effective.items():
            if value == "inherit":
                effective[name] = inherited[name]
        for child in list(parent):
            if child.tag == _GROUP:
                visit(child, effective)
            elif child.tag == _PATH:
                values = {
                    name: _style_value(child, name, value) for name, value in effective.items()
                }
                values = {
                    name: effective[name] if value == "inherit" else value
                    for name, value in values.items()
                }
                paths.append((parent, child, values))

    visit(root, _STROKE_DEFAULTS)
    if not any(values["stroke"].lower() != "none" for _, _, values in paths):
        return

    _validate_stroke_document(root)
    reserved = {element.get("id") for element in root.iter()}
    for parent, path, values in paths:
        stroke = values["stroke"].lower()
        fill = values["fill"].lower()
        if stroke == "none":
            # Prevent a group stroke from reappearing after color-layer selection.
            _set_paint(path, "stroke", "none")
            if fill != "none":
                _set_paint(
                    path, "fill", _opaque_color(values["color"] if fill == "currentcolor" else fill)
                )
            continue

        width = _length(values["stroke-width"], "stroke-width")
        if width < 0:
            raise SVGGeometryError("Native SVG stroke-width cannot be negative.")
        if values["stroke-dasharray"] != "none":
            raise SVGGeometryError("Unsupported native SVG stroke-dasharray; convert dashed strokes to paths.")
        cap, join = values["stroke-linecap"], values["stroke-linejoin"]
        if cap not in {"butt", "round", "square"} or join not in {"miter", "round", "bevel"}:
            raise SVGGeometryError("Unsupported native SVG stroke-linecap or stroke-linejoin.")
        limit = _length(values["stroke-miterlimit"], "stroke-miterlimit")
        if limit < 1:
            raise SVGGeometryError("Native SVG stroke-miterlimit must be at least one.")

        fill_color = (
            "none"
            if fill == "none"
            else _opaque_color(values["color"] if fill == "currentcolor" else fill)
        )
        stroke_color = _opaque_color(values["color"] if stroke == "currentcolor" else stroke)
        order = values["paint-order"].split()
        if order != ["normal"] and (
            not order
            or len(order) != len(set(order))
            or not set(order) <= {"fill", "stroke", "markers"}
        ):
            raise SVGGeometryError("Unsupported native SVG paint-order.")
        stroke_first = "stroke" in order and (
            "fill" not in order or order.index("stroke") < order.index("fill")
        )

        regions = (
            [
                _buffer_subpath(points, closed, width / 2, cap, join, limit)
                for points, closed in _subpaths(path.get("d", ""))
            ]
            if width
            else []
        )
        data = _polygon_paths(unary_union(regions), SVG_IDENTITY) if regions else ""

        _set_paint(path, "stroke", "none")
        _set_paint(path, "fill", fill_color)
        if not data:
            continue

        stroke_path = ET.Element(_PATH, dict(path.attrib))
        stroke_path.set("d", data)
        _set_paint(stroke_path, "fill", stroke_color)
        _set_paint(stroke_path, "fill-rule", "evenodd")
        object_id = path.get("id", "")
        position = list(parent).index(path)
        if fill_color == "none":
            stroke_path.tail = path.tail
            parent.remove(path)
            parent.insert(position, stroke_path)
        else:
            stem = f"{object_id}-stroke"
            stroke_id = stem
            suffix = 1
            while stroke_id in reserved:
                stroke_id = f"{stem}-{suffix}"
                suffix += 1
            reserved.add(stroke_id)
            stroke_path.set("id", stroke_id)
            parent.insert(position if stroke_first else position + 1, stroke_path)

    # Inherited stroke presentation must not survive into filled color layers.
    for element in root.iter():
        if element.tag in {_GROUP, _PATH} or element is root:
            for name in _STROKE_PROPERTIES:
                element.attrib.pop(name, None)
            _remove_style_properties(element, _STROKE_PROPERTIES)
