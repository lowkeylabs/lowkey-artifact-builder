"""SHAPE-owned named decoration placements in registered coordinates."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from lowkey_artifact_builder.model.models.artwork.decoration_svg import (
    SVG,
    load_svg_motif,
    matrix_attribute,
)
from lowkey_artifact_builder.model.models.artwork.svg_geometry import SVGMatrix, svg_apply
from lowkey_artifact_builder.model.models.shape.field_layout import FieldBox
from lowkey_artifact_builder.model.models.shape.planar import CLIP_REGIONS

_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")


@dataclass(frozen=True)
class DecorationInstance:
    size: float
    x: float
    y: float
    rotation: float
    color: str
    clip_region: str = ""


@dataclass(frozen=True)
class RegisteredDecoration:
    name: str
    group: ET.Element
    bounds: FieldBox
    matrix: SVGMatrix
    color: str
    clip_region: str = ""


def decoration_configuration(source: object, instances: object) -> dict[str, DecorationInstance]:
    """Validate authored parameters without resolving or reading filesystem paths."""
    if not isinstance(source, str) or (
        source and (not source.strip() or Path(source).suffix.lower() != ".svg")
    ):
        raise ValueError("shape_decoration_source must be empty or a local .svg path.")
    if not isinstance(instances, Mapping):
        raise ValueError("shape_decoration_instances must be a table of named instances.")
    table = cast(Mapping[object, object], instances)
    if bool(source) != bool(table):
        raise ValueError(
            "shape_decoration_source and shape_decoration_instances must be set together."
        )
    result: dict[str, DecorationInstance] = {}
    for name, value in table.items():
        if not isinstance(name, str) or not _NAME.fullmatch(name):
            raise ValueError(
                "Decoration instance names must start with a letter and use letters, digits, _ or -."
            )
        if not isinstance(value, Mapping):
            raise ValueError(f"Decoration {name!r} must be a table.")
        fields = cast(Mapping[object, object], value)
        if set(fields) - {"size", "x", "y", "rotation", "color", "clip_region"}:
            raise ValueError(f"Decoration {name!r} has unknown instance parameters.")

        def number(
            key: str,
            default: float | None,
            *,
            label: str = name,
            values: Mapping[object, object] = fields,
        ) -> float:
            raw = values.get(key, default)
            if isinstance(raw, bool) or not isinstance(raw, int | float) or not math.isfinite(raw):
                raise ValueError(f"Decoration {label!r} {key} must be a finite number.")
            return float(raw)

        size = number("size", None)
        if size <= 0:
            raise ValueError(f"Decoration {name!r} size must be positive.")
        color = fields.get("color", "")
        if not isinstance(color, str) or (color and not color.strip()):
            raise ValueError(f"Decoration {name!r} color must be empty or a logical color name.")
        region = fields.get("clip_region", "")
        if not isinstance(region, str) or (region and region not in CLIP_REGIONS):
            raise ValueError(
                f"Decoration {name!r} clip_region must be artwork, inner-ridge, border, outer-ridge or base."
            )
        result[name] = DecorationInstance(
            size, number("x", 0.0), number("y", 0.0), number("rotation", 0.0), color, region
        )
    return result


def _box(corners: list[tuple[float, float]]) -> FieldBox:
    x, y = min(p[0] for p in corners), min(p[1] for p in corners)
    return FieldBox(x, y, max(p[0] for p in corners) - x, max(p[1] for p in corners) - y)


def compose_decorations(
    source: Path,
    instances: Mapping[str, DecorationInstance],
    *,
    shape_size: float,
    contains: Callable[[FieldBox], bool],
    obstacles: tuple[FieldBox, ...],
    resolve_color: Callable[[str], str],
    clip: Callable[[ET.Element, str], FieldBox] | None = None,
) -> tuple[RegisteredDecoration, ...]:
    """Read the motif once, register independent transforms and reject overlaps."""
    motif = load_svg_motif(source)
    if not math.isfinite(shape_size) or shape_size <= 0:
        raise ValueError("Decorations require positive finite Shape size.")
    x0, y0, x1, y1 = motif.bounds
    center_x, center_y = (x0 + x1) / 2, (y0 + y1) / 2
    longest = max(x1 - x0, y1 - y0)
    result: list[RegisteredDecoration] = []
    for name in sorted(instances):
        item = instances[name]
        scale = item.size / longest / shape_size
        angle = math.radians(item.rotation % 360)
        a, b = math.cos(angle) * scale, math.sin(angle) * scale
        matrix: SVGMatrix = (
            a,
            b,
            -b,
            a,
            item.x / shape_size - a * center_x + b * center_y,
            -item.y / shape_size - b * center_x - a * center_y,
        )
        corners = [svg_apply(matrix, complex(x, y)) for x in (x0, x1) for y in (y0, y1)]
        if not all(math.isfinite(v) for point in corners for v in point):
            raise ValueError(f"Decoration {name!r} transform is non-finite.")
        bounds = _box(corners)
        if (
            bounds.width <= 0
            or bounds.height <= 0
            or (not item.clip_region and not contains(bounds))
        ):
            raise ValueError(f"Decoration {name!r} is outside the registered Shape interior.")
        fill = resolve_color(item.color) if item.color else ""
        group = ET.Element(
            SVG + "g",
            {
                "id": f"decoration-{name}",
                "transform": matrix_attribute(matrix),
                "stroke": "none",
            },
        )
        for path in motif.paths:
            ET.SubElement(
                group,
                SVG + "path",
                {
                    "d": path.data,
                    "transform": matrix_attribute(path.matrix),
                    "fill": fill or path.fill,
                    "fill-rule": path.fill_rule,
                },
            )
        if item.clip_region:
            if clip is None:
                raise ValueError("Decoration clipping requires registered Shape regions.")
            bounds = clip(group, item.clip_region)
        if any(bounds.overlaps(other) for other in obstacles) or any(
            bounds.overlaps(other.bounds) for other in result
        ):
            raise ValueError(f"Decoration {name!r} overlaps another foreground component.")
        result.append(
            RegisteredDecoration(name, group, bounds, matrix, item.color, item.clip_region)
        )
    return tuple(result)
