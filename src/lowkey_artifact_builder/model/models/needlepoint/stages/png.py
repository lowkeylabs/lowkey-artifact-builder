"""Export the authoritative Needlepoint grid as exact RGBA pixels."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import NDArray
from PIL import Image

from lowkey_artifact_builder.engine import StageContext

from .grid import read_document, validate_grid


def grid_pixels(document: dict[str, Any]) -> NDArray[np.uint8]:
    """Translate only indices to colors; never independently resample or map."""
    layout = validate_grid(document)
    # Entry zero of this private lookup corresponds to canonical -1 (cloth).
    palette = np.zeros((len(document["palette"]) + 1, 4), dtype=np.uint8)
    for index, entry in enumerate(document["palette"], start=1):
        palette[index] = [*bytes.fromhex(entry["rgb"]), 255]
    indices = np.asarray(document["cells"], dtype=np.int32)
    pixels = palette[indices + 1]
    return pixels.reshape(layout.rows, layout.columns, 4)


def execute(context: StageContext) -> None:
    pixels = grid_pixels(read_document(context.input("grid.grid")))
    output = context.output("artifact")
    output.parent.mkdir(parents=True, exist_ok=True)
    with Image.fromarray(pixels) as image:
        image.save(output, format="PNG")
