"""Shared perceptual design-color conversion for matching and diagnostics."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray


def rgb_to_lab(rgb: NDArray[np.uint8]) -> NDArray[np.float64]:
    """Convert sRGB to CIE Lab, D65 white and 2-degree observer, in float64."""
    encoded = rgb.astype(np.float64) / 255.0
    linear = np.where(encoded <= 0.04045, encoded / 12.92, ((encoded + 0.055) / 1.055) ** 2.4)
    matrix = np.array(
        [
            [0.4124564, 0.3575761, 0.1804375],
            [0.2126729, 0.7151522, 0.0721750],
            [0.0193339, 0.1191920, 0.9503041],
        ],
        dtype=np.float64,
    )
    xyz = (linear @ matrix.T) / np.array([0.95047, 1.0, 1.08883], dtype=np.float64)
    delta = 6.0 / 29.0
    f = np.where(xyz > delta**3, np.cbrt(xyz), xyz / (3.0 * delta**2) + 4.0 / 29.0)
    return np.stack(
        (
            116.0 * f[..., 1] - 16.0,
            500.0 * (f[..., 0] - f[..., 1]),
            200.0 * (f[..., 1] - f[..., 2]),
        ),
        axis=-1,
    )


def cie76_summary(
    actual_lab: NDArray[np.float64],
    reference_lab: NDArray[np.float64],
) -> tuple[float, float]:
    """Mean and nearest-rank p95 of a nonempty matched set of Lab colors."""
    distances = np.asarray(np.linalg.norm(actual_lab - reference_lab, axis=1), dtype=np.float64)
    if not len(distances):
        raise ValueError("Needlepoint color summary requires occupied reference cells.")
    return float(np.mean(distances)), float(
        np.sort(distances)[math.ceil(0.95 * len(distances)) - 1]
    )
