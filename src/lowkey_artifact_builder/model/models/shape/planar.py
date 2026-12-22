"""SHAPE planar clipping and precedence over registered occupied geometry."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from copy import deepcopy
from dataclasses import dataclass

from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    SVG_IDENTITY,
    SVGMatrix,
    _filled_region,
    _polygon_paths,
    _style_value,
    svg_multiply,
    svg_transform_matrix,
)
from lowkey_artifact_builder.model.models.artwork.svg_strokes import normalize_native_primitives
from lowkey_artifact_builder.model.models.shape.field_layout import FieldBox

SVG = "{http://www.w3.org/2000/svg}"
_NAMEDVIEW = "{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}namedview"
CLIP_REGIONS = ("artwork", "inner-ridge", "border", "outer-ridge", "base")
# Sample curved boundaries in common registered Shape units. At 100 mm,
# this limits the nominal curve subdivision length to about 0.1 mm.
CURVE_STEP = 0.001
AREA_TOLERANCE = 1e-12
LOWER_COMPONENTS = ("perimeter", "border-fill", "artwork-region-fill", "outer-ridge", "inner-ridge")


@dataclass
class FilledPart:
    element: ET.Element
    parent: ET.Element
    matrix: SVGMatrix
    region: BaseGeometry
    color: str = ""

    def replace(self, region: BaseGeometry) -> None:
        """Persist actual paths in the original local coordinate system."""
        data = _polygon_paths(region, self.matrix)
        self.region = region
        if not data:
            self.parent.remove(self.element)
            return
        # Primitive geometry cannot remain on an element converted to a path.
        for name in ("cx", "cy", "r", "rx", "ry", "x", "y", "width", "height", "points"):
            self.element.attrib.pop(name, None)
        self.element.tag = SVG + "path"
        self.element.set("d", data)
        self.element.set("fill-rule", "evenodd")
        if style := self.element.get("style"):
            remaining = ";".join(
                item
                for item in style.split(";")
                if item.partition(":")[0].strip().lower() != "fill-rule"
            ).strip(";")
            if remaining:
                self.element.set("style", remaining)
            else:
                self.element.attrib.pop("style", None)


def _path(element: ET.Element) -> ET.Element:
    """Interpret registered filled primitives without mutating untouched paths."""
    if element.tag == SVG + "path":
        return element
    if element.tag == SVG + "circle":
        x, y, r = (float(element.get(key, "0")) for key in ("cx", "cy", "r"))
        if not all(math.isfinite(v) for v in (x, y, r)) or r <= 0:
            raise ValueError("Planar clipping requires a finite positive circle.")
        return ET.Element(
            SVG + "path",
            {"d": f"M{x - r} {y} A{r} {r} 0 1 0 {x + r} {y} A{r} {r} 0 1 0 {x - r} {y} Z"},
        )
    holder = ET.Element(SVG + "g")
    holder.append(deepcopy(element))
    normalize_native_primitives(holder)
    if holder[0].tag != SVG + "path":
        raise ValueError(f"Unsupported planar clipping geometry: {element.tag}.")
    return holder[0]


def filled_parts(group: ET.Element, *, allow_bitmap: bool = False) -> list[FilledPart]:
    """Read the actual opaque occupied regions, preserving holes and transforms."""
    parts: list[FilledPart] = []

    def walk(
        element: ET.Element,
        parent: ET.Element,
        matrix: SVGMatrix,
        fill: str,
        rule: str,
        stroke: str,
    ) -> None:
        # Inkscape emits namedview (including editor-only children) when
        # converting labels to paths. Like document metadata, it is not
        # painted geometry. Skip only this known editor element.
        if element.tag in {SVG + "title", SVG + "desc", SVG + "metadata", _NAMEDVIEW}:
            return
        if element.tag == SVG + "defs" and not len(element):
            return
        matrix = svg_multiply(matrix, svg_transform_matrix(element.get("transform", "")))
        if not all(math.isfinite(value) for value in matrix):
            raise ValueError("Non-finite planar clipping transform.")
        for key, default in (
            ("opacity", "1"),
            ("fill-opacity", "1"),
            ("mask", "none"),
            ("clip-path", "none"),
            ("filter", "none"),
            ("display", "inline"),
            ("visibility", "visible"),
            ("mix-blend-mode", "normal"),
        ):
            value = _style_value(element, key, default)
            if value == default or (
                key in {"opacity", "fill-opacity"} and value in {"1.0", "100%", "inherit"}
            ):
                continue
            raise ValueError(f"Unsupported {key} in planar clipping: {value!r}.")
        if element.get("class"):
            raise ValueError("Unsupported CSS class in planar clipping.")

        def paint(key: str, previous: str) -> str:
            value = _style_value(element, key, previous)
            return previous if value == "inherit" else value

        fill, rule, stroke = paint("fill", fill), paint("fill-rule", rule), paint("stroke", stroke)
        if rule not in {"evenodd", "nonzero"}:
            raise ValueError(f"Unsupported planar fill rule: {rule!r}.")
        if element.tag in {SVG + "g", SVG + "svg"}:
            for child in element:
                walk(child, element, matrix, fill, rule, stroke)
            return
        if element.tag == SVG + "image" and allow_bitmap:
            # The bitmap owner already resolved occupied cells in this same
            # registered coordinate system. Never treat its rectangle as fill.
            return
        if stroke != "none" or len(element) or fill.startswith("url("):
            raise ValueError("Planar clipping requires opaque filled vector geometry.")
        if fill == "none":
            return
        if element.tag not in {
            SVG + name for name in ("path", "rect", "circle", "ellipse", "polygon", "polyline")
        }:
            raise ValueError(f"Unsupported planar clipping geometry: {element.tag}.")
        region = _filled_region(_path(element), matrix, rule, curve_step=CURVE_STEP)
        if region is None or region.is_empty or region.area <= 0:
            raise ValueError("Planar clipping requires nonempty filled geometry.")
        parts.append(FilledPart(element, parent, matrix, region, fill.lower()))

    # A group or individual structural path can be read with the same walker.
    holder = ET.Element(SVG + "g")
    holder.append(group)
    walk(group, holder, SVG_IDENTITY, "black", "nonzero", "none")
    return parts


def path_region(data: str, *, rule: str = "nonzero") -> BaseGeometry:
    """Interpret a registered structural region using the same curve sampling."""
    region = _filled_region(
        ET.Element(SVG + "path", {"d": data}), SVG_IDENTITY, rule, curve_step=CURVE_STEP
    )
    if region is None or region.is_empty or region.area <= 0:
        raise ValueError("Selected planar clipping region is empty.")
    return region


def clip_group(
    group: ET.Element, region: BaseGeometry, *, bitmap_occupation: BaseGeometry | None = None
) -> FieldBox:
    """Clip vector paths to a region and include the already-clipped bitmap cells."""
    parts = filled_parts(group, allow_bitmap=bitmap_occupation is not None)
    visible: list[BaseGeometry] = [bitmap_occupation] if bitmap_occupation is not None else []
    for part in parts:
        if not region.covers(part.region):
            part.replace(part.region.intersection(region))
        if part.region.area > 0:
            visible.append(part.region)
    if not visible:
        raise ValueError(f"Planar clipping leaves {group.get('id', 'component')} empty.")
    left, top, right, bottom = unary_union(visible).bounds
    return FieldBox(float(left), float(top), float(right - left), float(bottom - top))


def apply_precedence(
    root: ET.Element, foreground_ids: set[str], *, bitmap_occupation: BaseGeometry | None = None
) -> tuple[str, ...]:
    """Subtract actual foreground occupation from lower registered surface paths.

    Protected labels and QR geometry are never clipped. Curved interacting
    paths are rewritten on both sides of the same sampled partition.
    """
    groups = {element.get("id", ""): element for element in root}
    foreground = [
        part
        for name in sorted(foreground_ids)
        for part in filled_parts(
            groups[name], allow_bitmap=name == "artwork" and bitmap_occupation is not None
        )
    ]
    if not foreground and bitmap_occupation is None:
        raise ValueError("Planar foreground contains no filled geometry.")
    by_color: dict[str, list[BaseGeometry]] = {}
    for part in foreground:
        by_color.setdefault(part.color, []).append(part.region)
    color_regions = [unary_union(regions) for regions in by_color.values()]
    for index, first in enumerate(color_regions):
        if any(
            first.intersection(second).area > AREA_TOLERANCE
            for second in color_regions[index + 1 :]
        ):
            raise ValueError("Planar foreground contains overlapping different-color geometry.")
    # Raster cells are not vector color partitions. Preserve the authored
    # hybrid internal bitmap/vector overlap and independent display records;
    # only the occupied union takes precedence over lower SHAPE surfaces.
    occupation = unary_union(
        color_regions if bitmap_occupation is None else [*color_regions, bitmap_occupation]
    )

    for identity, group in groups.items():
        if identity in {
            "top-border-label",
            "bottom-border-label",
            "qr-light",
        } or identity.startswith("field-"):
            if identity == "qr-light":
                # The rounded footprint contains the complete quiet zone and
                # every QR module; avoid polygonizing the modules themselves.
                footprint = group.find(SVG + "rect")
                if footprint is None:
                    raise ValueError("Planar QR protection requires its registered footprint.")
                protected_group = ET.Element(SVG + "g")
                protected_group.append(deepcopy(footprint))
            else:
                protected_group = group
            protected = unary_union([part.region for part in filled_parts(protected_group)])
            if occupation.intersection(protected).area > AREA_TOLERANCE:
                raise ValueError(f"Planar foreground overlaps protected {identity} geometry.")

    structure = groups["structure"]
    changed: list[str] = []
    interacting: set[int] = set()
    for element in list(structure):
        identity = element.get("id", "")
        if identity not in LOWER_COMPONENTS:
            continue
        lower = path_region(element.attrib["d"], rule=element.get("fill-rule", "nonzero"))
        if lower.intersection(occupation).area <= AREA_TOLERANCE:
            continue
        changed.append(identity)
        for index, part in enumerate(foreground):
            if lower.intersection(part.region).area > AREA_TOLERANCE:
                interacting.add(index)
        FilledPart(element, structure, SVG_IDENTITY, lower).replace(lower.difference(occupation))
    for index in sorted(interacting):
        part = foreground[index]
        part.replace(part.region)
    return tuple(changed)
