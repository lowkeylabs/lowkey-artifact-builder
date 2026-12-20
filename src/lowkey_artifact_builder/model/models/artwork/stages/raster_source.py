"""
Raster-preserving Artwork Stage.

Registers PNG artwork without color separation or vector tracing.
JPEG sources are decoded and normalized to PNG. Supported SVG-wrapped
PNGs are registered in page coordinates.
"""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import hashlib
import json
import shutil

import numpy as np
from PIL import Image, UnidentifiedImageError
from scipy import ndimage

from lowkey_artifact_builder.engine import StageContext
from lowkey_artifact_builder.logging_config import get_logger
from lowkey_artifact_builder.model.models.artwork.embedded_png import (
    EmbeddedPNGError,
    load_embedded_png,
)
from lowkey_artifact_builder.tools.svg import presentation_dimensions

logger = get_logger(__name__)


class RasterSourceError(RuntimeError):
    """Raised when raster-preserving registration fails."""


def _remove_background(image: Image.Image) -> Image.Image:
    """Remove a dominant, connected exterior without altering foreground interiors."""
    rgba = np.array(image.convert("RGBA"))
    rgb = rgba[:, :, :3].astype(np.float64)
    alpha = rgba[:, :, 3]
    boundary = np.zeros(alpha.shape, dtype=bool)
    boundary[[0, -1], :] = True
    boundary[:, [0, -1]] = True
    visible = boundary & (alpha > 0)
    secondary = np.count_nonzero(visible) < 0.75 * np.count_nonzero(boundary)
    if secondary:
        transparent = np.asarray(
            ndimage.binary_propagation(boundary & (alpha == 0), mask=alpha == 0),
            dtype=bool,
        )
        visible |= np.asarray(ndimage.binary_dilation(transparent), dtype=bool) & (alpha > 0)
        if not np.any(visible):
            return Image.fromarray(rgba)

    background = np.median(rgb[visible], axis=0)
    distance = np.linalg.norm(rgb - background, axis=2)
    candidate = (distance <= 12.0) | (alpha == 0)
    if np.count_nonzero(candidate & visible) < 0.75 * np.count_nonzero(visible):
        logger.warning("Raster background is ambiguous; preserving the source image.")
        return Image.fromarray(rgba)

    exterior = np.asarray(
        ndimage.binary_propagation(boundary & candidate, mask=candidate), dtype=bool
    )
    # A transparent margin alone does not establish that the next color is
    # background. Require corroboration from enclosed matching visible color.
    if secondary and not np.any(candidate & ~exterior & (alpha > 0)):
        logger.warning("Secondary raster background is uncertain; preserving the source image.")
        return Image.fromarray(rgba)
    foreground = (~exterior) & (alpha > 0) & (distance > 12.0)
    if not np.any(foreground):
        logger.warning("No distinguishable raster foreground; preserving the source image.")
        return Image.fromarray(rgba)

    # Only modify a narrow exterior-facing transition when a contrasting
    # nearby foreground color explains the pixel as a blend with background.
    # Existing alpha scales the recovered foreground coverage.
    core = foreground & (distance > 60.0) & (alpha == 255)
    fringe = foreground & np.asarray(ndimage.binary_dilation(exterior), dtype=bool)
    fringe &= distance <= 60.0
    if np.any(core) and np.any(fringe):
        result = ndimage.distance_transform_edt(
            ~core,
            return_indices=True,
        )
        assert isinstance(result, tuple)
        _, indices = result

        ys, xs = np.nonzero(fringe)
        cy, cx = indices[:, ys, xs]
        nearby = (ys - cy) ** 2 + (xs - cx) ** 2 <= 9
        colors = rgb[cy, cx]
        direction = colors - background
        fraction = np.sum((rgb[ys, xs] - background) * direction, axis=1) / np.sum(
            direction * direction, axis=1
        )
        predicted = background + fraction[:, None] * direction
        valid = nearby & (fraction > 0) & (fraction < 1)
        valid &= np.linalg.norm(predicted - rgb[ys, xs], axis=1) <= 3.0
        rgba[ys[valid], xs[valid], :3] = colors[valid].astype(np.uint8)
        coverage = alpha[ys[valid], xs[valid]] * fraction[valid]
        rgba[ys[valid], xs[valid], 3] = np.maximum(1, np.rint(coverage)).astype(np.uint8)
    rgba[exterior, 3] = 0
    return Image.fromarray(rgba)


def execute(context: StageContext) -> None:
    """Register raster Artwork as a reusable PNG Product."""

    representation = context.resolver("artwork_representation")
    processing = context.resolver("artwork_processing")

    if representation != "raster" or processing not in ("none", "remove-background"):
        raise RasterSourceError(
            "Artwork raster_source Stage requires "
            "artwork_representation='raster' and "
            "artwork_processing='none' or 'remove-background'."
        )

    source = context.input("source")
    artifact = context.output("artifact")
    metadata = context.output("metadata")

    if not source.is_file():
        raise RasterSourceError(f"Artwork source does not exist: {source}")

    if artifact.resolve() == source.resolve():
        raise RasterSourceError("Raster Product must not overwrite its source.")

    if artifact.resolve() == metadata.resolve():
        raise RasterSourceError("Raster Product and metadata paths must differ.")

    source_format = source.suffix.lower().removeprefix(".")
    if source_format not in {"png", "jpg", "jpeg", "svg"}:
        raise RasterSourceError(
            f"Unsupported raster source format {source_format!r}. Expected PNG, JPEG, or embedded PNG SVG."
        )

    try:
        original_png = None
        if source_format == "svg":
            embedded = load_embedded_png(source)
            if embedded is None:
                raise RasterSourceError(
                    "Raster SVG source must contain one embedded Base64 PNG; "
                    "use vector representation for native SVG artwork."
                )
            image = embedded.image
            original_png = embedded.original_png
        else:
            image = Image.open(source)

        with image:
            if source_format != "svg" and image.format not in {"PNG", "JPEG"}:
                raise RasterSourceError(f"Unsupported image encoding: {image.format!r}")

            image.load()
            width, height = image.size
            mode = image.mode

            artifact.parent.mkdir(parents=True, exist_ok=True)

            if processing == "remove-background":
                with _remove_background(image) as processed:
                    mode = processed.mode
                    processed.save(artifact, format="PNG")
            elif original_png is not None:
                artifact.write_bytes(original_png)
            elif source_format != "svg" and image.format == "PNG":
                shutil.copyfile(source, artifact)
            else:
                image.save(artifact, format="PNG")

    except EmbeddedPNGError as exc:
        raise RasterSourceError(f"Could not interpret embedded SVG PNG: {exc}") from exc
    except (OSError, UnidentifiedImageError) as exc:
        raise RasterSourceError(f"Cannot decode raster Artwork source: {source}") from exc

    digest = hashlib.sha256(source.read_bytes()).hexdigest()

    provenance = {
        "representation": "raster",
        "processing": processing,
        "format": "png",
        "source_format": source_format,
        "source_name": source.name,
        "width": width,
        "height": height,
        "mode": mode,
        "sha256": digest,
    }

    metadata.parent.mkdir(parents=True, exist_ok=True)
    metadata.write_text(
        json.dumps(provenance, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    if "svg" in context.outputs:
        physical_width, physical_height = presentation_dimensions(
            width, height, float(context.resolver("artwork_svg_size"))
        )
        encoded = base64.b64encode(artifact.read_bytes()).decode("ascii")
        context.output("svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{physical_width}" height="{physical_height}" viewBox="0 0 {width} {height}">'
            f'<image width="{width}" height="{height}" xlink:href="data:image/png;base64,{encoded}"/></svg>\n',
            encoding="utf-8",
        )
