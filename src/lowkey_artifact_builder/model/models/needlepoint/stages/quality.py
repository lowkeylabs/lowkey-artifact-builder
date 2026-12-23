"""Read-only diagnostics of the authoritative stitch grid against baseline samples."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray
from PIL import Image

from lowkey_artifact_builder.engine import StageContext
from lowkey_artifact_builder.model import ProductRef

from ..layout import AREA_POLICY
from .grid import read_document, validate_grid, validate_sampling

_METRIC_VERSION = "stitch-quality-v1"
_RARE_MAX = 2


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


def _fraction(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def component_metrics(
    cells: list[list[int]], palette_size: int, *, connectivity: int
) -> dict[str, Any]:
    """Visit each occupied cell once using a bounded iterative flood fill."""
    if connectivity not in (4, 8):
        raise ValueError("Needlepoint quality connectivity must be 4 or 8.")
    rows, columns = len(cells), len(cells[0])
    labels = [color for row in cells for color in row]
    visited = bytearray(len(labels))
    offsets = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if connectivity == 8:
        offsets += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    histograms: list[Counter[int]] = [Counter() for _ in range(palette_size)]
    for start, color in enumerate(labels):
        if color < 0 or visited[start]:
            continue
        stack = [start]
        visited[start] = 1
        size = 0
        while stack:
            pos = stack.pop()
            size += 1
            y, x = divmod(pos, columns)
            for dy, dx in offsets:
                ny, nx = y + dy, x + dx
                if not (0 <= ny < rows and 0 <= nx < columns):
                    continue
                neighbor = ny * columns + nx
                if not visited[neighbor] and labels[neighbor] == color:
                    visited[neighbor] = 1
                    stack.append(neighbor)
        histograms[color][size] += 1

    total: Counter[int] = Counter()
    for histogram in histograms:
        total.update(histogram)
    occupied = sum(size * count for size, count in total.items())
    count = sum(total.values())

    def distribution(histogram: Counter[int]) -> list[dict[str, int]]:
        return [{"size": size, "count": histogram[size]} for size in sorted(histogram)]

    return {
        "component_count": count,
        "mean_component_size": _fraction(occupied, count),
        "size_distribution": distribution(total),
        "singleton_components": total[1],
        "singleton_cell_fraction": _fraction(total[1], occupied),
        "two_cell_components": total[2],
        "two_cell_fraction": _fraction(2 * total[2], occupied),
        "by_palette": [
            {
                "index": index,
                "component_count": sum(histogram.values()),
                "size_distribution": distribution(histogram),
            }
            for index, histogram in enumerate(histograms)
        ],
    }


def boundary_metrics(cells: NDArray[np.int32]) -> dict[str, int]:
    """Count cardinal edges once, with outside the lattice treated as unstitched."""
    occupied = cells >= 0
    different = 0
    silhouette = 0
    for first, second in ((cells[:, :-1], cells[:, 1:]), (cells[:-1, :], cells[1:, :])):
        different += int(np.count_nonzero((first >= 0) & (second >= 0) & (first != second)))
        silhouette += int(np.count_nonzero((first >= 0) != (second >= 0)))
    # Count all four lattice sides, including both sides of a one-cell-wide lattice.
    silhouette += sum(
        int(np.count_nonzero(edge))
        for edge in (occupied[0, :], occupied[-1, :], occupied[:, 0], occupied[:, -1])
    )
    return {"occupied_color_edges": different, "occupied_unstitched_edges": silhouette}


def measure_quality(
    document: dict[str, Any], reference: dict[str, Any], samples: NDArray[np.uint8]
) -> dict[str, Any]:
    """Measure compatible grids; compare only jointly occupied cells for color error."""
    layout = validate_grid(document)
    reference_layout = validate_sampling(reference)
    if reference["sampling"]["policy"] != AREA_POLICY:
        raise ValueError("Needlepoint quality requires the unchanged area-sampled reference.")
    if layout != reference_layout or document["source"] != reference["source"]:
        raise ValueError("Needlepoint quality reference has incompatible source or registration.")
    if samples.dtype != np.uint8 or samples.shape != (layout.rows, layout.columns, 4):
        raise ValueError("Needlepoint quality reference PNG does not match grid dimensions.")
    alpha = samples[..., 3]
    reference_occupied = alpha == 255
    if not np.all((alpha == 0) | reference_occupied):
        raise ValueError("Needlepoint quality reference must have binary alpha.")
    if not np.any(reference_occupied):
        raise ValueError("Needlepoint quality reference has no occupied stitches.")

    cells = np.asarray(document["cells"], dtype=np.int32)
    occupied = cells >= 0
    occupied_count = int(np.count_nonzero(occupied))
    matched = occupied & reference_occupied
    matched_count = int(np.count_nonzero(matched))
    colors = np.asarray(
        [list(bytes.fromhex(entry["rgb"])) for entry in document["palette"]], dtype=np.uint8
    )
    mean: float | None = None
    p95: float | None = None
    if matched_count:
        actual_lab = rgb_to_lab(colors[cells[matched]])
        reference_lab = rgb_to_lab(samples[..., :3][matched])
        distances = np.asarray(np.linalg.norm(actual_lab - reference_lab, axis=1), dtype=np.float64)
        mean = float(np.mean(distances))
        # Nearest-rank percentile; never interpolate between actual error observations.
        p95 = float(np.sort(distances)[math.ceil(0.95 * matched_count) - 1])

    return {
        "metric_version": _METRIC_VERSION,
        "columns": layout.columns,
        "rows": layout.rows,
        "mesh": layout.mesh,
        "requested_width_inches": layout.requested_width,
        "source": document["source"],
        "sampling": document["sampling"],
        "reference_sampling": reference["sampling"],
        "color_policy": "occupied-rgb-mediancut-no-dither-v1",
        "color_count_limit": document["color_count_limit"],
        "palette_source": document["palette_source"],
        "occupancy": {
            "total": layout.columns * layout.rows,
            "occupied": occupied_count,
            "unstitched": layout.columns * layout.rows - occupied_count,
            "reference_occupied": int(np.count_nonzero(reference_occupied)),
            "mismatch_count": int(np.count_nonzero(occupied != reference_occupied)),
        },
        "palette": {
            "used_count": len(colors),
            "unused_count": 0,
            "rare_max_stitches": _RARE_MAX,
            "rare_indices": [
                entry["index"] for entry in document["palette"] if entry["count"] <= _RARE_MAX
            ],
            "entries": [
                {**entry, "fraction": _fraction(entry["count"], occupied_count)}
                for entry in document["palette"]
            ],
        },
        "components": {
            str(connectivity): component_metrics(
                document["cells"], len(colors), connectivity=connectivity
            )
            for connectivity in (4, 8)
        },
        "boundaries": boundary_metrics(cells),
        "color_error": {
            "metric": "CIE76",
            "matched_cells": matched_count,
            "mean": mean,
            "p95": p95,
        },
        "feature_retention": {"status": "not_evaluated"},
    }


def _identity(context: StageContext, stage: str, product: str, path: Path) -> dict[str, str]:
    realization = context.resolver("realization")
    if not isinstance(realization, str):
        raise ValueError("Needlepoint quality requires a resolved Realization identity.")
    ref = ProductRef(
        artifact=context.artifact_id,
        model=context.model_name,
        realization=realization,
        stage=stage,
        product=product,
    )
    return {
        "artifact": ref.artifact,
        "model": ref.model,
        "realization": ref.realization,
        "stage": ref.stage,
        "product": ref.product,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def execute(context: StageContext) -> None:
    grid_path = context.input("grid.grid")
    metadata_path = context.input("sample.metadata")
    sample_path = context.input("sample.samples")
    document = read_document(grid_path)
    reference = read_document(metadata_path)
    # Validate dimensions before decoding the image.
    layout = validate_sampling(reference)
    with Image.open(sample_path) as image:
        if (
            image.format != "PNG"
            or image.mode != "RGBA"
            or image.size != (layout.columns, layout.rows)
            or getattr(image, "is_animated", False)
        ):
            raise ValueError("Needlepoint quality requires a single grid-sized RGBA sample PNG.")
        report = measure_quality(document, reference, np.asarray(image, dtype=np.uint8))
    report.update(
        schema_version=1,
        grid=_identity(context, "grid", "grid", grid_path),
        reference={
            "samples": _identity(context, "sample", "samples", sample_path),
            "metadata": _identity(context, "sample", "metadata", metadata_path),
        },
    )
    output = context.output("report")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8"
    )
