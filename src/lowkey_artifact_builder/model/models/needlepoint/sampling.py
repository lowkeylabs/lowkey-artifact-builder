"""Deterministic detail-preserving color selection on a half-stitch lattice."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

_SIMILARITY_SQUARED = 24**2
_CONTRAST_SQUARED = 48**2


def _smooth(rgb: NDArray[np.float64], alpha: NDArray[np.float64]) -> NDArray[np.float64]:
    """Average visible nearby colors only, without crossing strong edges."""
    height, width = alpha.shape
    numerator = rgb * alpha[..., None] * 4
    denominator = alpha * 4
    for dy, dx in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
        target = (
            slice(max(0, -dy), min(height, height - dy)),
            slice(max(0, -dx), min(width, width - dx)),
        )
        neighbor = (
            slice(max(0, dy), min(height, height + dy)),
            slice(max(0, dx), min(width, width + dx)),
        )
        distance = np.sum((rgb[target] - rgb[neighbor]) ** 2, axis=-1)
        weight = (
            alpha[neighbor]
            * (alpha[target] > 0)
            * (distance <= _SIMILARITY_SQUARED)
            * (1 if dx and dy else 2)
        )
        numerator[target] += rgb[neighbor] * weight[..., None]
        denominator[target] += weight
    return np.divide(
        numerator,
        denominator[..., None],
        out=np.zeros_like(rgb),
        where=denominator[..., None] > 0,
    )


def edge_preserving_colors(
    weighted: NDArray[np.float64], baseline: NDArray[np.uint8]
) -> NDArray[np.uint8]:
    """Choose RGB only; the unchanged area sample determines every stitch.

    Each of four half-stitch subcells is a possible anchor. Select the most
    supported similar-color cluster only in high-contrast cells; otherwise
    retain the smoothed alpha-weighted mean. Ties use row-major order.
    """
    rows, columns = baseline.shape[:2]
    if weighted.shape != (2 * rows, 2 * columns, 4) or baseline.shape != (rows, columns, 4):
        raise ValueError("Needlepoint subcell and baseline dimensions disagree.")
    alpha = np.clip(weighted[..., 3], 0.0, 1.0)
    rgb = np.divide(
        weighted[..., :3],
        weighted[..., 3, None],
        out=np.zeros_like(weighted[..., :3]),
        where=weighted[..., 3, None] > 0,
    )
    smoothed = _smooth(np.clip(rgb, 0, 255), alpha)
    colors = smoothed.reshape(rows, 2, columns, 2, 3).transpose(0, 2, 1, 3, 4)
    colors = colors.reshape(rows, columns, 4, 3)
    weights = alpha.reshape(rows, 2, columns, 2).transpose(0, 2, 1, 3)
    weights = weights.reshape(rows, columns, 4)
    total = weights.sum(axis=2)
    mean = np.divide(
        (colors * weights[..., None]).sum(axis=2),
        total[..., None],
        out=np.zeros((rows, columns, 3), dtype=np.float64),
        where=total[..., None] > 0,
    )
    best_support = np.zeros_like(total)
    best_color = mean.copy()
    high_contrast = np.zeros_like(total, dtype=np.bool_)
    for anchor in range(4):
        distance = np.sum((colors - colors[:, :, anchor, None, :]) ** 2, axis=-1)
        visible = weights[:, :, anchor] > 0
        high_contrast |= visible & np.any(
            (distance > _CONTRAST_SQUARED) & (weights > 0), axis=2
        )
        cluster = weights * (distance <= _SIMILARITY_SQUARED)
        support = cluster.sum(axis=2)
        better = visible & (support > best_support + 1e-12)
        if np.any(better):
            best_support[better] = support[better]
            best_color[better] = (
                (colors[better] * cluster[better][..., None]).sum(axis=1)
                / support[better][..., None]
            )
    use_cluster = high_contrast & (best_support >= 0.5 * total - 1e-12)
    mean[use_cluster] = best_color[use_cluster]
    result = baseline.copy()
    occupied = baseline[..., 3] == 255
    result[..., :3][occupied] = np.floor(
        np.clip(mean[occupied], 0, 255) + 0.5
    ).astype(np.uint8)
    return result
