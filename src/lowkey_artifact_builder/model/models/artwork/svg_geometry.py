"""Interpret and validate filled native-SVG geometry across Artifact colors."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Sequence

from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import polygonize, unary_union
from svgpathtools import Path as SVGPath
from svgpathtools import parse_path

from lowkey_artifact_builder.formats.svg import SVG_NS

type RGB = tuple[int, int, int]
type Matrix = tuple[float, float, float, float, float, float]

_IDENTITY: Matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
_NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
_TRANSFORM = re.compile(r"([a-zA-Z]+)\s*\(([^)]*)\)")
_VALUES = re.compile(_NUMBER)


class SVGGeometryError(ValueError):
    """Raised when SVG filled geometry is invalid or cannot be interpreted."""


def _multiply(left: Matrix, right: Matrix) -> Matrix:
    """Compose affine transforms, applying right before left."""
    a, b, c, d, e, f = left
    g, h, i, j, k, offset_y = right

    return (
        a * g + c * h,
        b * g + d * h,
        a * i + c * j,
        b * i + d * j,
        a * k + c * offset_y + e,
        b * k + d * offset_y + f,
    )


def _transform_matrix(value: str) -> Matrix:
    """Parse standard SVG affine transform functions."""
    result = _IDENTITY
    remaining = value.strip()

    while remaining:
        match = _TRANSFORM.match(remaining)

        if match is None:
            raise SVGGeometryError(f"Unsupported SVG transform: {remaining!r}")

        name = match.group(1)
        arguments = match.group(2)
        values = [float(number) for number in _VALUES.findall(arguments)]

        residue = _VALUES.sub("", arguments)

        if residue.strip(" ,\t\r\n"):
            raise SVGGeometryError(f"Invalid SVG transform arguments: {arguments!r}")

        if name == "matrix" and len(values) == 6:
            local: Matrix = (
                values[0],
                values[1],
                values[2],
                values[3],
                values[4],
                values[5],
            )

        elif name == "translate" and len(values) in (1, 2):
            local = (
                1.0,
                0.0,
                0.0,
                1.0,
                values[0],
                values[1] if len(values) == 2 else 0.0,
            )

        elif name == "scale" and len(values) in (1, 2):
            local = (
                values[0],
                0.0,
                0.0,
                values[1] if len(values) == 2 else values[0],
                0.0,
                0.0,
            )

        elif name == "rotate" and len(values) in (1, 3):
            angle = math.radians(values[0])
            cosine, sine = math.cos(angle), math.sin(angle)

            rotation: Matrix = (
                cosine,
                sine,
                -sine,
                cosine,
                0.0,
                0.0,
            )

            if len(values) == 3:
                cx, cy = values[1:]

                local = _multiply(
                    _multiply(
                        (1, 0, 0, 1, cx, cy),
                        rotation,
                    ),
                    (1, 0, 0, 1, -cx, -cy),
                )
            else:
                local = rotation

        elif name == "skewX" and len(values) == 1:
            local = (
                1.0,
                0.0,
                math.tan(math.radians(values[0])),
                1.0,
                0.0,
                0.0,
            )

        elif name == "skewY" and len(values) == 1:
            local = (
                1.0,
                math.tan(math.radians(values[0])),
                0.0,
                1.0,
                0.0,
                0.0,
            )

        else:
            raise SVGGeometryError(f"Unsupported SVG transform: {name}({arguments})")

        result = _multiply(result, local)

        remaining = remaining[match.end() :].lstrip(" ,\t\r\n")

    return result


def _apply(
    matrix: Matrix,
    point: complex,
) -> tuple[float, float]:
    a, b, c, d, e, f = matrix

    return (
        a * point.real + c * point.imag + e,
        b * point.real + d * point.imag + f,
    )


def _style_value(
    element: ET.Element[str],
    name: str,
    inherited: str,
) -> str:
    result = element.get(name, inherited)

    for declaration in element.get("style", "").split(";"):
        key, separator, value = declaration.partition(":")

        if separator and key.strip().lower() == name:
            result = value.strip()

    return result.strip()


def _collect_paths(
    root: ET.Element[str],
) -> dict[str, tuple[ET.Element[str], Matrix, str]]:
    """Index paths with effective document transforms and fill rules."""
    found: dict[
        str,
        tuple[ET.Element[str], Matrix, str],
    ] = {}

    path_tag = f"{{{SVG_NS}}}path"
    group_tag = f"{{{SVG_NS}}}g"

    def visit(
        element: ET.Element[str],
        parent: Matrix,
        inherited_rule: str,
    ) -> None:
        local = _transform_matrix(element.get("transform", ""))

        matrix = _multiply(parent, local)

        rule = _style_value(
            element,
            "fill-rule",
            inherited_rule,
        ).lower()

        if rule not in ("evenodd", "nonzero"):
            raise SVGGeometryError(f"Unsupported SVG fill-rule: {rule!r}")

        if element.tag == path_tag:
            object_id = element.get("id")

            if not object_id:
                raise SVGGeometryError("Native SVG paths must have object IDs.")

            if object_id in found:
                raise SVGGeometryError(f"Duplicate native SVG object ID: {object_id}")

            found[object_id] = (
                element,
                matrix,
                rule,
            )

        elif element.tag == group_tag or element is root:
            for child in element:
                if child.tag in (path_tag, group_tag):
                    visit(child, matrix, rule)

    visit(root, _IDENTITY, "nonzero")

    return found


def _sample_subpath(
    subpath: SVGPath,
    matrix: Matrix,
    *,
    curve_step: float | None = None,
) -> list[tuple[float, float]]:
    """Sample a native subpath without inventing a closing segment."""
    points: list[tuple[float, float]] = []

    for segment in subpath:
        # Straight edges remain exact. Curves are subdivided
        # for geometric interpretation.
        start = _apply(matrix, segment.start)
        end = _apply(matrix, segment.end)
        chord = math.dist(start, end)

        try:
            length = segment.length(error=1e-5)
        except (
            ValueError,
            ZeroDivisionError,
            OverflowError,
        ) as exc:
            raise SVGGeometryError("Could not measure SVG curve.") from exc

        steps = (
            1
            if segment.__class__.__name__ == "Line"
            else max(
                16,
                min(
                    4096,
                    math.ceil(max(length, chord) / 0.1),
                ),
            )
        )

        if curve_step is not None and segment.__class__.__name__ != "Line":
            # For registered manufacturing partitions, sample in the final
            # coordinate scale. The Frobenius norm bounds affine stretching.
            a, b, c, d, _, _ = matrix
            reach = length * math.sqrt(a * a + b * b + c * c + d * d)
            if not math.isfinite(reach):
                raise SVGGeometryError("Non-finite transformed SVG curve length.")
            steps = max(16, math.ceil(reach / curve_step))
            if steps > 4096:
                raise SVGGeometryError("Transformed SVG curve exceeds planar subdivision limit.")

        if not points:
            points.append(start)

        # Evaluating a curve at t=1 can differ from its authored
        # endpoint by a few ulps. Polygonization requires exact
        # topological closure, not merely a small endpoint distance.
        points.extend(_apply(matrix, segment.point(i / steps)) for i in range(1, steps))
        points.append(end)

    return points


def _rings(
    element: ET.Element[str],
    matrix: Matrix,
    *,
    curve_step: float | None = None,
) -> list[list[tuple[float, float]]]:
    """Approximate closed SVG subpaths for validation or registered booleans."""
    path_data = element.get("d", "")

    try:
        path = parse_path(path_data)
    except (ValueError, TypeError) as exc:
        raise SVGGeometryError(f"Invalid SVG path {element.get('id')!r}: {exc}") from exc

    rings: list[list[tuple[float, float]]] = []

    for subpath in path.continuous_subpaths():
        if not subpath:
            continue

        points = _sample_subpath(subpath, matrix, curve_step=curve_step)

        if not all(math.isfinite(v) for point in points for v in point):
            raise SVGGeometryError("Non-finite SVG ring geometry.")
        if len(points) < 3:
            continue

        if points[0] != points[-1]:
            # SVG fill implicitly closes every open subpath, including
            # those with a very small gap between their endpoints.
            points.append(points[0])

        rings.append(points)

    return rings


def _winding_number(
    point: Point,
    ring: list[tuple[float, float]],
) -> int:
    """Compute the signed winding count of one ring around a test point."""
    x, y = point.x, point.y
    winding = 0

    for (x1, y1), (x2, y2) in zip(
        ring,
        ring[1:],
        strict=False,
    ):
        cross = (x2 - x1) * (y - y1) - (x - x1) * (y2 - y1)

        if y1 <= y < y2 and cross > 0:
            winding += 1

        elif y2 <= y < y1 and cross < 0:
            winding -= 1

    return winding


def _filled_region(
    element: ET.Element[str],
    matrix: Matrix,
    rule: str,
    *,
    curve_step: float | None = None,
) -> BaseGeometry | None:
    """Construct filled geometry using the authored SVG fill rule."""
    rings = _rings(element, matrix, curve_step=curve_step)

    if not rings:
        return None

    boundaries = unary_union([LineString(ring) for ring in rings])

    faces = list(polygonize(boundaries))

    selected: list[BaseGeometry] = []

    for face in faces:
        interior = face.representative_point()

        windings = [_winding_number(interior, ring) for ring in rings]

        filled = (
            sum(abs(number) for number in windings) % 2 == 1
            if rule == "evenodd"
            else sum(windings) != 0
        )

        if filled:
            selected.append(face)

    return unary_union(selected) if selected else None


def _polygon_paths(region: BaseGeometry, matrix: Matrix) -> str:
    """Serialize polygonal regions in the original object's local coordinates."""
    a, b, c, d, e, f = matrix
    determinant = a * d - b * c
    if determinant == 0:
        raise SVGGeometryError("Cannot partition a singular SVG transform.")

    def local(x: float, y: float) -> str:
        return f"{(d * (x - e) - c * (y - f)) / determinant:.17g} {(a * (y - f) - b * (x - e)) / determinant:.17g}"

    if region.is_empty:
        return ""
    if isinstance(region, Polygon):
        paths: list[str] = []
        for ring in (region.exterior, *region.interiors):
            points = [local(float(x), float(y)) for x, y in ring.coords]
            paths.append("M " + " L ".join(points[:-1]) + " Z")
        return " ".join(paths)
    if region.geom_type in {"MultiPolygon", "GeometryCollection"}:
        return " ".join(_polygon_paths(part, matrix) for part in region.geoms)  # type: ignore[attr-defined]
    return ""


def partition_visible_colors(tree: ET.ElementTree[ET.Element[str]]) -> None:
    """Partition overlapping opaque fills in document painting order.

    Validate the opaque compositing contract for all native geometry.
    Only interacting paths are rewritten. Both sides of a shared curved
    boundary use the same sampled geometry, avoiding mismatched partitions.
    """
    root = tree.getroot()

    # Unsupported compositing is invalid even when there is no color
    # partitioning work to do. Validate before either fast-path return.
    # Strokes have already been normalized into filled vector regions.
    for element in root.iter():
        if element.tag == f"{{{SVG_NS}}}style" or element.get("class"):
            raise SVGGeometryError("Unsupported CSS in native SVG artwork.")
        for name, default in (
            ("opacity", "1"),
            ("fill-opacity", "1"),
            ("mask", "none"),
            ("clip-path", "none"),
            ("filter", "none"),
            ("mix-blend-mode", "normal"),
            ("display", "inline"),
            ("visibility", "visible"),
            ("stroke", "none"),
            ("isolation", "auto"),
        ):
            value = _style_value(element, name, default)
            if value == default:
                continue
            if name in {"opacity", "fill-opacity"}:
                if value == "inherit":
                    # Every ancestor is checked against this same contract.
                    continue
                numeric = value[:-1].strip() if value.endswith("%") else value
                if re.fullmatch(_NUMBER, numeric) is not None and float(numeric) == (
                    100.0 if value.endswith("%") else 1.0
                ):
                    continue
            raise SVGGeometryError(f"Unsupported {name} in native SVG artwork: {value!r}")
    indexed = _collect_paths(root)
    colors: dict[str, str] = {}
    parents = {child: parent for parent in root.iter() for child in parent}

    def visit(element: ET.Element[str], inherited: str) -> None:
        fill = _style_value(element, "fill", inherited).lower()
        if element.tag == f"{{{SVG_NS}}}path":
            object_id = element.get("id", "")
            if fill != "none":
                if len(fill) == 4 and fill.startswith("#"):
                    fill = "#" + "".join(c * 2 for c in fill[1:])
                colors[object_id] = "#000000" if fill == "black" else fill
        elif element is root or element.tag == f"{{{SVG_NS}}}g":
            for child in element:
                visit(child, fill)

    visit(root, "black")
    if len(set(colors.values())) < 2:
        return

    regions: dict[str, BaseGeometry] = {}
    for object_id in colors:
        element, matrix, rule = indexed[object_id]
        region = _filled_region(element, matrix, rule)
        if region is not None and not region.is_empty:
            regions[object_id] = region

    ids = list(regions)
    interacting: set[str] = set()
    for i, earlier in enumerate(ids):
        for later in ids[i + 1 :]:
            if (
                colors[earlier] != colors[later]
                and regions[earlier].intersection(regions[later]).area > 1e-9
            ):
                interacting.update((earlier, later))
    if not interacting:
        return

    if any(re.fullmatch(r"#[0-9a-f]{6}", color) is None for color in colors.values()):
        raise SVGGeometryError("Unsupported fill in overlapping native SVG artwork.")

    for i, object_id in enumerate(ids):
        if object_id not in interacting:
            continue
        element, matrix, _ = indexed[object_id]
        visible = regions[object_id]
        for later in ids[i + 1 :]:
            if colors[later] != colors[object_id]:
                visible = visible.difference(regions[later])
        data = _polygon_paths(visible, matrix)
        if not data:
            parents[element].remove(element)
            continue
        element.set("d", data)
        element.set("fill-rule", "evenodd")
        style = element.get("style")
        if style is not None:
            element.set(
                "style",
                ";".join(
                    part
                    for part in style.split(";")
                    if part.partition(":")[0].strip().lower() != "fill-rule"
                ),
            )


def validate_nonoverlapping_colors(
    tree: ET.ElementTree[ET.Element[str]],
    objects: Sequence[tuple[str, RGB]],
) -> None:
    """Reject positive-area overlap between different Artifact colors.

    Same-color overlap and boundary contact are allowed. Holes and
    inherited SVG transforms are respected. Geometry is not rewritten
    or rasterized.

    Raises:
        SVGGeometryError: Unsupported geometry or conflicting object IDs.
    """
    root = tree.getroot()

    if root.tag != f"{{{SVG_NS}}}svg":
        raise SVGGeometryError("Artwork source is not an SVG document.")

    indexed = _collect_paths(root)

    regions: list[tuple[str, RGB, BaseGeometry]] = []

    for object_id, color in objects:
        try:
            element, matrix, rule = indexed[object_id]
        except KeyError as exc:
            raise SVGGeometryError(f"Missing native SVG object: {object_id}") from exc

        region = _filled_region(
            element,
            matrix,
            rule,
        )

        if region is None or region.is_empty:
            continue

        for prior_id, prior_color, prior_region in regions:
            if prior_color == color:
                continue

            intersection = region.intersection(prior_region)

            if intersection.area > 1e-9:
                raise SVGGeometryError(
                    f"Native SVG color overlap between objects "
                    f"{prior_id!r} and {object_id!r}. "
                    "Separate their filled interiors "
                    "or assign the same Artifact color."
                )

        regions.append((object_id, color, region))


SVGMatrix = Matrix
SVG_IDENTITY = _IDENTITY

svg_transform_matrix = _transform_matrix
svg_multiply = _multiply
svg_apply = _apply


__all__ = [
    "SVGGeometryError",
    "SVGMatrix",
    "SVG_IDENTITY",
    "svg_transform_matrix",
    "svg_multiply",
    "svg_apply",
    "validate_nonoverlapping_colors",
    "partition_visible_colors",
]
