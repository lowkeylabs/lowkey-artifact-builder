"""Physical grid validation and aspect-preserving registered page placement."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

MAX_DIMENSION = 1024
MAX_CELLS = 250_000
MAX_SOURCE_PIXELS = 64_000_000
SUPERSAMPLE = 4
AREA_POLICY = "area-alpha-srgb-v1"
EDGE_POLICY = "edge-preserving-subcell-v1"


def sampling_mode(value: object) -> str:
    if not isinstance(value, str) or value not in ("area", "edge-preserving"):
        raise ValueError("needlepoint_sampling must be 'area' or 'edge-preserving'.")
    return value


def mesh_value(value: object) -> int:
    if type(value) is not int or not 1 <= value <= 100:
        raise ValueError("needlepoint_mesh must be an integer from 1 to 100.")
    return value


def width_value(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError("needlepoint_width must be a positive finite number in inches.")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError("needlepoint_width must be a positive finite number in inches.") from exc
    if not math.isfinite(result) or result <= 0:
        raise ValueError("needlepoint_width must be a positive finite number in inches.")
    return result


def color_limit(value: object) -> int:
    if type(value) is not int or not 1 <= value <= 256:
        raise ValueError("needlepoint_color_count must be an integer from 1 to 256.")
    return value


def validate_dimensions(columns: object, rows: object) -> tuple[int, int]:
    if (
        type(columns) is not int
        or type(rows) is not int
        or not 1 <= columns <= MAX_DIMENSION
        or not 1 <= rows <= MAX_DIMENSION
        or columns * rows > MAX_CELLS
    ):
        raise ValueError(
            "Needlepoint grid must have 1–1024 columns and rows and at most 250,000 cells."
        )
    return columns, rows


def _columns(mesh: int, width: float) -> int:
    rounded = (Decimal(str(width)) * mesh).to_integral_value(rounding=ROUND_HALF_UP)
    if not 1 <= rounded <= MAX_DIMENSION:
        raise ValueError("Needlepoint width must produce 1–1024 stitch columns.")
    return int(rounded)


@dataclass(frozen=True, slots=True)
class Layout:
    columns: int
    rows: int
    mesh: int
    requested_width: float
    page: tuple[float, float, float, float]
    scale: float
    offset_x: float
    offset_y: float

    @property
    def paint_width(self) -> float:
        return self.page[2] * self.scale

    @property
    def paint_height(self) -> float:
        return self.page[3] * self.scale


def layout_for(page: tuple[float, float, float, float], mesh: object, width: object) -> Layout:
    """Round dimensions half-up, then fit the entire page without stretching."""
    m = mesh_value(mesh)
    w = width_value(width)
    x, y, pw, ph = page
    if not all(math.isfinite(n) for n in (*page, x + pw, y + ph)) or pw <= 0 or ph <= 0:
        raise ValueError("Needlepoint requires a positive finite registered SVG page.")
    columns = _columns(m, w)
    rounded = (Decimal(columns) * Decimal(str(ph)) / Decimal(str(pw))).to_integral_value(
        rounding=ROUND_HALF_UP
    )
    if rounded > MAX_DIMENSION:
        raise ValueError("Needlepoint grid must have 1–1024 stitch rows.")
    rows = max(1, int(rounded))
    validate_dimensions(columns, rows)
    scale = min(columns / pw, rows / ph)
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Needlepoint registration has an invalid uniform scale.")
    left = max(0.0, (columns - pw * scale) / 2)
    top = max(0.0, (rows - ph * scale) / 2)
    return Layout(columns, rows, m, w, page, scale, left, top)
