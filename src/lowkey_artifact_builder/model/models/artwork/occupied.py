"""Conservative occupied support of registered artwork for convex fitting only.

Support points bound occupied pixels/paths. They are not a filled mask, a
color partition, or an instruction to erase the region inside their hull.
"""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import math
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from svgpathtools import Arc, CubicBezier, Line, QuadraticBezier, parse_path
from svgpathtools import Path as SVGPath

type Point = tuple[float, float]
type Segment = Line | QuadraticBezier | CubicBezier | Arc


@dataclass(frozen=True)
class OccupiedSupport:
    """Finite nonempty support in the registered page's coordinate system."""

    points: tuple[Point, ...]

    def __post_init__(self) -> None:
        if not self.points or not all(math.isfinite(v) for point in self.points for v in point):
            raise ValueError("Occupied Artwork fitting requires nonempty finite geometry.")

    def bounds(self) -> tuple[float, float, float, float]:
        """Return left, top, right, bottom in page units."""
        return (
            min(x for x, _ in self.points),
            min(y for _, y in self.points),
            max(x for x, _ in self.points),
            max(y for _, y in self.points),
        )

    def radius(self, center_x: float, center_y: float) -> float:
        """Conservative maximum distance from a specified center."""
        return max(math.hypot(x - center_x, y - center_y) for x, y in self.points)


@dataclass(frozen=True)
class PNGSupport:
    width: int
    height: int
    points: tuple[Point, ...]


def read_png_support(source: Path | bytes) -> PNGSupport:
    """Read pixel-edge support without transforming or writing the PNG.

    Every nonzero-alpha pixel participates, including antialiasing. Per-row
    extremes enclose all occupied pixel squares for convex containment.
    This avoids building a point or polygon collection per occupied pixel.
    A transparent-only image has empty support, not a synthetic rectangle.
    """
    try:
        with Image.open(BytesIO(source) if isinstance(source, bytes) else source) as image:
            if image.format != "PNG" or getattr(image, "n_frames", 1) != 1:
                raise ValueError("Occupied Artwork requires a single-frame PNG.")
            width, height = image.size
            with image.convert("RGBA") as rgba:
                with rgba.getchannel("A") as alpha:
                    mask = np.asarray(alpha) > 0
                    if not np.any(mask):
                        return PNGSupport(width, height, ())
                    if np.all(mask):
                        return PNGSupport(
                            width,
                            height,
                            (
                                (0.0, 0.0),
                                (float(width), 0.0),
                                (0.0, float(height)),
                                (float(width), float(height)),
                            ),
                        )
                    rows = np.flatnonzero(mask.any(axis=1))
                    lefts = mask.argmax(axis=1)
                    rights = width - mask[:, ::-1].argmax(axis=1)
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError(f"Cannot read registered PNG occupancy: {exc}") from exc

    points: list[Point] = []
    for row in rows:
        left, right = float(lefts[row]), float(rights[row])
        top, bottom = float(row), float(row + 1)
        points.extend(((left, top), (right, top), (left, bottom), (right, bottom)))
    return PNGSupport(width, height, tuple(points))


def _curve_support(segment: Segment, tolerance: float, depth: int = 0) -> tuple[Point, ...]:
    if isinstance(segment, Line):
        return (
            (segment.start.real, segment.start.imag),
            (segment.end.real, segment.end.imag),
        )
    x0, x1, y0, y1 = segment.bbox()
    # Interval boxes conservatively enclose the curve. Subdivision avoids
    # using the entire curved object's rectangular bounding box as support.
    # Each final box is thin in at least one dimension, bounding excess
    # radial reach by the chosen registered-page tolerance.
    if min(x1 - x0, y1 - y0) <= tolerance or depth >= 20:
        return ((x0, y0), (x1, y0), (x0, y1), (x1, y1))
    first, second = segment.split(0.5)
    if not isinstance(first, (Line | QuadraticBezier | CubicBezier | Arc)) or not isinstance(
        second, (Line | QuadraticBezier | CubicBezier | Arc)
    ):
        raise ValueError("Unsupported subdivided registered path segment.")
    return (
        *_curve_support(first, tolerance, depth + 1),
        *_curve_support(second, tolerance, depth + 1),
    )


def path_support(data: str, *, tolerance: float) -> tuple[Point, ...]:
    """Conservatively bound already-registered opaque filled path geometry."""
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("Occupied path support requires a positive finite tolerance.")
    path = parse_path(data)
    if not isinstance(path, SVGPath) or not len(path):
        raise ValueError("Occupied Artwork requires nonempty registered path geometry.")
    points: list[Point] = []
    for segment in path:
        if not isinstance(segment, (Line | QuadraticBezier | CubicBezier | Arc)):
            raise ValueError("Unsupported registered path segment for occupied fitting.")
        points.extend(_curve_support(segment, tolerance))
    return tuple(points)
