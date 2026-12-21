"""Interpret a bounded, self-contained native SVG motif without a Model Stage."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from shapely.errors import GEOSException
from svgpathtools import parse_path

from lowkey_artifact_builder.formats.svg import SVG_NS
from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    SVG_IDENTITY,
    SVGGeometryError,
    SVGMatrix,
    _filled_region,
    _style_value,
    svg_apply,
    svg_multiply,
    svg_transform_matrix,
    validate_nonoverlapping_colors,
)
from lowkey_artifact_builder.model.models.artwork.svg_strokes import (
    _opaque_color,
    normalize_native_primitives,
    normalize_native_strokes,
)

SVG = f"{{{SVG_NS}}}"
_PAINT = {
    "fill",
    "fill-rule",
    "stroke",
    "stroke-width",
    "stroke-linecap",
    "stroke-linejoin",
    "stroke-miterlimit",
    "stroke-dasharray",
    "stroke-dashoffset",
    "paint-order",
    "color",
}
_GEOMETRY = {
    "svg": {"viewBox", "width", "height", "version"},
    "g": set(),
    "path": {"d"},
    "circle": {"cx", "cy", "r"},
    "ellipse": {"cx", "cy", "rx", "ry"},
    "rect": {"x", "y", "width", "height", "rx", "ry"},
    "polygon": {"points"},
    "polyline": {"points"},
    "line": {"x1", "y1", "x2", "y2"},
}


@dataclass(frozen=True)
class MotifPath:
    """A filled path with its authored transform and resolved paint."""

    data: str
    matrix: SVGMatrix
    fill: str
    fill_rule: str


@dataclass(frozen=True)
class SVGMotif:
    """Opaque filled paths and a conservative occupied bounding rectangle."""

    paths: tuple[MotifPath, ...]
    bounds: tuple[float, float, float, float]


def _validate_document(root: ET.Element) -> None:
    if root.tag != SVG + "svg":
        raise SVGGeometryError("Decoration source requires an SVG root.")
    for parent in root.iter():
        for child in list(parent):
            if child.tag in {SVG + "title", SVG + "desc", SVG + "metadata"} or (
                child.tag == SVG + "defs" and not len(child)
            ):
                parent.remove(child)

    ids: set[str] = set()
    for element in root.iter():
        kind = element.tag.removeprefix(SVG)
        if (
            element.tag != SVG + kind
            or kind not in _GEOMETRY
            or (kind == "svg" and element is not root)
        ):
            raise SVGGeometryError(f"Unsupported decoration SVG element: {element.tag!r}.")
        if kind not in {"svg", "g"} and len(element):
            raise SVGGeometryError("Decoration SVG geometry cannot contain child elements.")
        for name in element.attrib:
            if name not in _PAINT | _GEOMETRY[kind] | {"id", "style", "transform"}:
                raise SVGGeometryError(f"Unsupported decoration SVG attribute: {name!r}.")
        for declaration in element.get("style", "").split(";"):
            if not declaration.strip():
                continue
            name, separator, _ = declaration.partition(":")
            if not separator or name.strip() not in _PAINT:
                raise SVGGeometryError(f"Unsupported decoration SVG style: {declaration!r}.")
        if (name := element.get("id")) is not None:
            if name in ids:
                raise SVGGeometryError(f"Duplicate decoration SVG ID: {name!r}.")
            ids.add(name)

    # Feed circles through ARTWORK's existing ellipse normalization.
    for element in root.iter(SVG + "circle"):
        radius = element.attrib.pop("r", "0")
        element.tag = SVG + "ellipse"
        element.set("rx", radius)
        element.set("ry", radius)


def _number(value: float) -> str:
    return f"{value:.17g}"


def matrix_attribute(matrix: SVGMatrix) -> str:
    """Serialize an SVG affine transform in canonical order."""
    return "matrix(" + " ".join(_number(value) for value in matrix) + ")"


def load_svg_motif(source: Path) -> SVGMotif:
    """Reuse ARTWORK primitive/stroke/geometry interpretation for one motif.

    Preserve filled path geometry and transformations, not the document's
    presentation viewport. Reject constructs outside this bounded subset.
    """
    try:
        root = ET.parse(source).getroot()
        _validate_document(root)
        normalize_native_primitives(root)
        for index, path in enumerate(root.iter(SVG + "path"), start=1):
            path.set("id", f"motif-{index}")
        normalize_native_strokes(root)

        paths: list[MotifPath] = []
        bounds: list[tuple[float, float]] = []
        normalized = ET.Element(SVG + "svg")
        colors: list[tuple[str, tuple[int, int, int]]] = []

        def visit(
            element: ET.Element,
            parent: SVGMatrix,
            inherited_fill: str,
            inherited_rule: str,
            inherited_color: str,
        ) -> None:
            matrix = svg_multiply(parent, svg_transform_matrix(element.get("transform", "")))
            if not all(math.isfinite(value) for value in matrix):
                raise SVGGeometryError("Decoration SVG transforms must be finite.")
            fill = _style_value(element, "fill", inherited_fill)
            rule = _style_value(element, "fill-rule", inherited_rule)
            color = _style_value(element, "color", inherited_color)
            if fill == "inherit":
                fill = inherited_fill
            if rule == "inherit":
                rule = inherited_rule
            if color == "inherit":
                color = inherited_color
            if rule not in {"nonzero", "evenodd"}:
                raise SVGGeometryError(f"Unsupported decoration SVG fill-rule: {rule!r}.")

            if element.tag == SVG + "path":
                if fill == "none":
                    return
                fill = _opaque_color(color if fill.lower() == "currentcolor" else fill)
                data = element.get("d", "")
                region = _filled_region(element, matrix, rule)
                if region is None or region.is_empty or region.area <= 0:
                    raise SVGGeometryError("Decoration SVG path has no filled area.")
                x0, x1, y0, y1 = parse_path(data).bbox()
                corners = [svg_apply(matrix, complex(x, y)) for x in (x0, x1) for y in (y0, y1)]
                if not all(math.isfinite(v) for corner in corners for v in corner):
                    raise SVGGeometryError("Decoration SVG bounds must be finite.")
                bounds.extend(corners)
                paths.append(MotifPath(data, matrix, fill, rule))
                name = f"motif-path-{len(paths)}"
                ET.SubElement(
                    normalized,
                    SVG + "path",
                    {
                        "id": name,
                        "d": data,
                        "transform": matrix_attribute(matrix),
                        "fill": fill,
                        "fill-rule": rule,
                    },
                )
                colors.append((name, (int(fill[1:3], 16), int(fill[3:5], 16), int(fill[5:7], 16))))
                return
            for child in element:
                visit(child, matrix, fill, rule, color)

        visit(root, SVG_IDENTITY, "black", "nonzero", "black")
        if not paths:
            raise SVGGeometryError("Decoration SVG requires visible filled geometry.")
        validate_nonoverlapping_colors(ET.ElementTree(normalized), colors)
        x0, y0 = min(x for x, _ in bounds), min(y for _, y in bounds)
        x1, y1 = max(x for x, _ in bounds), max(y for _, y in bounds)
        if not all(math.isfinite(v) and v > 0 for v in (x1 - x0, y1 - y0)):
            raise SVGGeometryError("Decoration SVG requires positive finite bounds.")
        if (viewport := root.get("viewBox")) is not None:
            values = [float(value) for value in viewport.replace(",", " ").split()]
            if len(values) != 4 or not all(math.isfinite(value) for value in values):
                raise SVGGeometryError("Decoration SVG requires a valid viewBox.")
            vx, vy, vw, vh = values
            if (
                vw <= 0
                or vh <= 0
                or (x0 < vx - 1e-9 or y0 < vy - 1e-9 or x1 > vx + vw + 1e-9 or y1 > vy + vh + 1e-9)
            ):
                raise SVGGeometryError("Decoration SVG must fit its authored viewBox.")
        return SVGMotif(tuple(paths), (x0, y0, x1, y1))

    except (
        OSError,
        ET.ParseError,
        ValueError,
        TypeError,
        AssertionError,
        ZeroDivisionError,
        OverflowError,
        GEOSException,
    ) as exc:
        raise SVGGeometryError(f"Invalid decoration SVG {source.name}: {exc}") from exc
