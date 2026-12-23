"""Render a sharing preview without altering canonical stitch colors."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from PIL import Image

from lowkey_artifact_builder.engine import StageContext

from .grid import read_document
from .png import grid_pixels

PREVIEW_SCALE = 8


def execute(context: StageContext) -> None:
    pixels = grid_pixels(read_document(context.input("grid.grid")))
    output = context.output("preview")
    output.parent.mkdir(parents=True, exist_ok=True)
    with (
        Image.fromarray(pixels) as image,
        image.resize(
            (image.width * PREVIEW_SCALE, image.height * PREVIEW_SCALE),
            Image.Resampling.NEAREST,
        ) as preview,
    ):
        preview.save(output, format="PNG")
