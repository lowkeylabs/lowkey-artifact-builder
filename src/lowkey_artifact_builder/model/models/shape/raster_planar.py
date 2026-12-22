"""Planar occupied pixel-cell clipping of a registered embedded PNG.

No tracing, resampling, SVG masks, or changes to upstream Artwork Products.
"""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import binascii
import hashlib
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from io import BytesIO

import numpy as np
from numpy.typing import NDArray
from PIL import Image
from shapely.geometry import LineString, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from lowkey_artifact_builder.model.models.artwork.svg_geometry import (
    SVG_IDENTITY,
    SVGMatrix,
    svg_multiply,
    svg_transform_matrix,
)

SVG = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}href"
# Bound construction complexity for pathological, highly fragmented alpha masks.
MAX_RUN_RECTANGLES = 100_000
PIXEL_TOLERANCE = 1e-8

type PixelWindow = tuple[int, int, int, int]
type Bounds = tuple[float, float, float, float]


@dataclass(frozen=True)
class BitmapResult:
    occupation: BaseGeometry | None
    provenance: dict[str, object]


@dataclass(frozen=True)
class PixelGrid:
    """Rendered image origin and pixel steps in local and registered units."""

    x: float
    y: float
    sx: float
    sy: float
    scale: float
    tx: float
    ty: float
    width: int
    height: int

    @property
    def registered_x(self) -> float:
        return self.x * self.scale + self.tx

    @property
    def registered_y(self) -> float:
        return self.y * self.scale + self.ty

    @property
    def dx(self) -> float:
        return self.sx * self.scale

    @property
    def dy(self) -> float:
        return self.sy * self.scale

    def bounds(self, window: PixelWindow) -> Bounds:
        left, top, right, bottom = window
        return (
            self.registered_x + left * self.dx,
            self.registered_y + top * self.dy,
            self.registered_x + right * self.dx,
            self.registered_y + bottom * self.dy,
        )


def _image(group: ET.Element) -> tuple[ET.Element, SVGMatrix]:
    """Identify the one registered PNG and retain its complete group transform."""
    found: list[tuple[ET.Element, SVGMatrix]] = []

    def visit(element: ET.Element, parent: SVGMatrix) -> None:
        matrix = svg_multiply(parent, svg_transform_matrix(element.get("transform", "")))
        if element.tag == SVG + "g":
            for child in element:
                visit(child, matrix)
        elif element.tag == SVG + "image":
            found.append((element, matrix))

    visit(group, SVG_IDENTITY)
    if len(found) != 1:
        raise ValueError("Registered bitmap clipping requires exactly one embedded PNG.")
    element, matrix = found[0]
    a, b, c, d, _, _ = matrix
    if a <= 0 or a != d or b != 0 or c != 0 or not all(math.isfinite(v) for v in matrix):
        raise ValueError("Registered bitmap clipping requires scale and translation.")
    return element, matrix


def _png(element: ET.Element) -> bytes:
    if "href" in element.attrib and XLINK in element.attrib:
        raise ValueError("Registered bitmap requires one unambiguous PNG href.")
    href = element.get("href", element.get(XLINK, ""))
    prefix, sep, encoded = href.partition(",")
    if not sep or prefix != "data:image/png;base64":
        raise ValueError("Registered bitmap requires a self-contained PNG.")
    try:
        return base64.b64decode("".join(encoded.split()), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError("Invalid registered PNG payload.") from exc


def _grid(element: ET.Element, matrix: SVGMatrix, width: int, height: int) -> PixelGrid:
    x, y = float(element.get("x", "0")), float(element.get("y", "0"))
    w, h = float(element.attrib["width"]), float(element.attrib["height"])
    if min(w, h, width, height) <= 0 or not all(math.isfinite(v) for v in (x, y, w, h)):
        raise ValueError("Registered bitmap requires finite positive dimensions.")
    sx, sy = w / width, h / height
    aspect = element.get("preserveAspectRatio", "xMidYMid meet")
    if aspect in {"xMidYMid", "xMidYMid meet"}:
        sx = sy = min(sx, sy)
        x += (w - width * sx) / 2
        y += (h - height * sy) / 2
    elif aspect != "none":
        raise ValueError("Unsupported registered bitmap aspect ratio.")
    scale, _, _, _, tx, ty = matrix
    grid = PixelGrid(x, y, sx, sy, scale, tx, ty, width, height)
    if min(grid.dx, grid.dy) <= 0 or not all(
        math.isfinite(v) for v in (*grid.bounds((0, 0, width, height)), grid.dx, grid.dy)
    ):
        raise ValueError("Registered bitmap pixel placement is non-finite.")
    return grid


def _interval(low: float, high: float, origin: float, step: float, count: int) -> tuple[int, int]:
    """Indices of whole pixel cells contained within a registered interval."""
    start = min(count, max(0, math.ceil((low - origin) / step - PIXEL_TOLERANCE)))
    end = min(count, max(0, math.floor((high - origin) / step + PIXEL_TOLERANCE)))
    return start, max(start, end)


def _viewport_window(grid: PixelGrid, viewport: Bounds) -> PixelWindow:
    left, top, right, bottom = viewport
    x0, x1 = _interval(left, right, grid.registered_x, grid.dx, grid.width)
    y0, y1 = _interval(top, bottom, grid.registered_y, grid.dy, grid.height)
    return x0, y0, x1, y1


def _row_interval(region: BaseGeometry, y: float) -> tuple[float, float] | None:
    left, top, right, bottom = region.bounds
    if y < top or y > bottom:
        return None
    section = region.intersection(LineString(((left, y), (right, y))))
    if section.is_empty or section.geom_type == "Point":
        return None
    section_left, _, section_right, _ = section.bounds
    if not math.isclose(section.length, section_right - section_left, abs_tol=1e-12):
        raise ValueError("Bitmap clipping requires a convex Shape region.")
    return float(section_left), float(section_right)


def _clip_alpha(alpha: NDArray[np.uint8], grid: PixelGrid, region: BaseGeometry) -> None:
    """Retain full cells inside a convex region using its row-edge intervals.

    A cell in a convex region is contained iff its four corners are contained.
    Intersect the two horizontal edge intervals; no per-pixel GEOS objects.
    """
    if region.geom_type != "Polygon" or region.convex_hull.difference(region).area > 1e-12:
        raise ValueError("Bitmap clipping requires a convex Shape region.")
    if region.covers(box(*grid.bounds((0, 0, grid.width, grid.height)))):
        return
    upper = _row_interval(region, grid.registered_y)
    for row in range(grid.height):
        lower = _row_interval(region, grid.registered_y + (row + 1) * grid.dy)
        if upper is None or lower is None:
            alpha[row, :] = 0
        else:
            left, right = max(upper[0], lower[0]), min(upper[1], lower[1])
            start, end = _interval(left, right, grid.registered_x, grid.dx, grid.width)
            alpha[row, :start] = 0
            alpha[row, end:] = 0
        upper = lower


def _occupied_region(alpha: NDArray[np.uint8], grid: PixelGrid) -> BaseGeometry:
    """Union occupied pixel runs, merging identical adjacent rows vertically."""
    active: dict[tuple[int, int], int] = {}
    rectangles: list[BaseGeometry] = []

    def emit(run: tuple[int, int], start: int, end: int) -> None:
        if len(rectangles) >= MAX_RUN_RECTANGLES:
            raise ValueError("Bitmap alpha geometry exceeds the planar occupancy complexity limit.")
        rectangles.append(box(*grid.bounds((run[0], start, run[1], end))))

    for row, values in enumerate(alpha):
        edges = np.flatnonzero(np.diff(np.pad(values > 0, (1, 1), constant_values=False)))
        runs = {(int(start), int(end)) for start, end in zip(edges[::2], edges[1::2], strict=True)}
        for run in sorted(active.keys() - runs):
            emit(run, active.pop(run), row)
        for run in sorted(runs - active.keys()):
            active[run] = row
    for run, start in sorted(active.items()):
        emit(run, start, grid.height)
    if not rectangles:
        raise ValueError("Planar clipping leaves the registered bitmap empty.")
    return unary_union(rectangles)


def prepare_bitmap(
    group: ET.Element,
    *,
    viewport: Bounds,
    clip: BaseGeometry | None,
    expected_size: tuple[int, int] | None = None,
) -> BitmapResult | None:
    """Resolve one bitmap for SVG/XS, retaining PNG bytes unless pixels change.

    The default reject policy may crop only transparent margins beyond the
    viewport. Explicit clipping discards full occupied cells crossing the
    selected region. Nonzero alpha (including partial alpha) reserves the
    entire retained cell against lower Shape features, without compositing or
    changing its original alpha. Hybrid vector paint order stays independent.
    """
    element, matrix = _image(group)
    original = _png(element)
    try:
        with Image.open(BytesIO(original)) as image:
            if image.format != "PNG" or getattr(image, "n_frames", 1) != 1:
                raise ValueError("Registered bitmap clipping requires a single-frame PNG.")
            if expected_size is not None and image.size != expected_size:
                raise ValueError("Registered raster metadata and PNG dimensions differ.")
            grid = _grid(element, matrix, *image.size)
            full = (0, 0, grid.width, grid.height)
            crop = _viewport_window(grid, viewport)
            if clip is None and crop == full:
                return None
            # Pillow conversion to RGBA cannot preserve 16-bit sample depth.
            if len(original) < 26 or original[24] > 8:
                raise ValueError("Bitmap clipping/cropping requires PNG samples of at most 8 bits.")
            with image.convert("RGBA") as rgba:
                with rgba.getchannel("A") as channel:
                    alpha: NDArray[np.uint8] = np.array(channel, dtype=np.uint8)
                before = int(np.count_nonzero(alpha))
                if clip is not None:
                    _clip_alpha(alpha, grid, clip)
                left, top, right, bottom = crop
                inside = int(np.count_nonzero(alpha[top:bottom, left:right]))
                remaining = int(np.count_nonzero(alpha))
                if inside != remaining:
                    if clip is None:
                        raise ValueError(
                            "Occupied bitmap cells extend outside the supported viewport."
                        )
                    # The nominal selected region is already inside the
                    # viewport; enforce its pixel window against roundoff.
                    alpha[:top, :] = 0
                    alpha[bottom:, :] = 0
                    alpha[:, :left] = 0
                    alpha[:, right:] = 0
                    remaining = inside
                if right <= left or bottom <= top or (clip is not None and remaining == 0):
                    raise ValueError("Planar clipping leaves the registered bitmap empty.")

                occupation = _occupied_region(alpha, grid) if clip is not None else None
                removed = before - remaining
                derived = removed > 0 or crop != full
                result = original
                if derived:
                    with Image.fromarray(alpha) as channel:
                        rgba.putalpha(channel)
                    with rgba.crop(crop) as cropped:
                        cropped.info.pop("transparency", None)
                        buffer = BytesIO()
                        cropped.save(buffer, format="PNG")
                        result = buffer.getvalue()
                    element.attrib.pop(XLINK, None)
                    element.set(
                        "href", "data:image/png;base64," + base64.b64encode(result).decode("ascii")
                    )
                    if crop != full:
                        # Use the actual rendered image rectangle, not its
                        # former meet viewport. Keep the authored parent
                        # transforms and the original local pixel spacing.
                        element.set("x", f"{grid.x + left * grid.sx:.17g}")
                        element.set("y", f"{grid.y + top * grid.sy:.17g}")
                        element.set("width", f"{(right - left) * grid.sx:.17g}")
                        element.set("height", f"{(bottom - top) * grid.sy:.17g}")
                        element.set("preserveAspectRatio", "none")
                provenance: dict[str, object] = {
                    "geometry": "artifact.svg",
                    "element_id": element.get("id"),
                    "source_sha256": hashlib.sha256(original).hexdigest(),
                    "resource_sha256": hashlib.sha256(result).hexdigest(),
                    "source_size": [grid.width, grid.height],
                    "pixel_window": list(crop),
                    "resource_size": [right - left, bottom - top],
                    "removed_occupied_pixels": removed,
                    "derived": derived,
                    "alpha_occupancy": "nonzero-pixel-cell",
                    "registered_bounds": list(grid.bounds(crop)),
                }
                return BitmapResult(occupation, provenance)
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError(f"Cannot interpret registered PNG for planar composition: {exc}") from exc
