"""Canonical indexed grid: color reduction and exact palette/count validation."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray
from PIL import Image

from lowkey_artifact_builder.engine import StageContext
from lowkey_artifact_builder.model import ProductRef

from ..layout import (
    AREA_POLICY,
    EDGE_POLICY,
    SUPERSAMPLE,
    Layout,
    color_limit,
    layout_for,
    validate_dimensions,
)
from ..profiles import profile_metadata, profile_name, select_refinement, validate_profile_metadata
from ..refinement import refine_cells, refinement_mode, validate_refinement
from ..thread_palette import ThreadPalette, load_thread_palette, validate_palette_source

_RGB = re.compile(r"[0-9A-F]{6}")
_DIGEST = re.compile(r"[0-9a-f]{64}")
_STAGES = {"raster": "raster_source", "vector": "vector", "hybrid": "hybrid_source"}


def read_document(path: Path) -> dict[str, Any]:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("Cannot read Needlepoint grid or sampling metadata.") from exc
    if not isinstance(document, dict):
        raise ValueError("Needlepoint metadata must be a JSON object.")
    return document


def validate_sampling(document: dict[str, Any]) -> Layout:
    """Validate shared metadata before any grid generation or export."""
    if type(document.get("schema_version")) is not int or document["schema_version"] != 1:
        raise ValueError("Unsupported Needlepoint grid schema version.")
    columns, rows = validate_dimensions(document.get("columns"), document.get("rows"))
    sampling = document.get("sampling")
    source = document.get("source")
    if not isinstance(sampling, dict) or not isinstance(source, dict):
        raise ValueError("Missing Needlepoint source or sampling metadata.")
    page = sampling.get("page")
    if (
        not isinstance(page, list)
        or len(page) != 4
        or any(type(value) not in (int, float) for value in page)
    ):
        raise ValueError("Invalid Needlepoint registered page metadata.")
    x, y, width, height = (float(value) for value in page)
    layout = layout_for(
        (x, y, width, height), document.get("mesh"), document.get("requested_width_inches")
    )
    if (columns, rows) != (layout.columns, layout.rows):
        raise ValueError("Needlepoint dimensions do not match the registered page and mesh.")
    for name, expected in (
        ("scale", layout.scale),
        ("offset_x", layout.offset_x),
        ("offset_y", layout.offset_y),
    ):
        value = sampling.get(name)
        if (
            not isinstance(value, int | float)
            or isinstance(value, bool)
            or not math.isclose(value, expected, rel_tol=1e-12, abs_tol=1e-12)
        ):
            raise ValueError("Invalid Needlepoint uniform placement metadata.")
    if sampling.get("policy") not in (AREA_POLICY, EDGE_POLICY):
        raise ValueError("Unsupported Needlepoint sampling policy.")
    identities = ("artifact", "model", "realization", "stage", "product")
    if any(not isinstance(source.get(name), str) for name in identities):
        raise ValueError("Invalid Needlepoint source Product identity.")
    ref = ProductRef(
        artifact=source["artifact"],
        model=source["model"],
        realization=source["realization"],
        stage=source["stage"],
        product=source["product"],
    )
    representation = source.get("representation")
    digest = source.get("sha256")
    if (
        not isinstance(representation, str)
        or _STAGES.get(representation) != ref.stage
        or ref.model != "artwork"
        or ref.product != "svg"
        or not isinstance(digest, str)
        or _DIGEST.fullmatch(digest) is None
    ):
        raise ValueError("Invalid Needlepoint registered Artwork provenance.")
    renderer = sampling.get("renderer")
    if representation == "raster":
        if renderer is not None or sampling.get("supersample") is not None:
            raise ValueError("Unexpected renderer metadata for raster sampling.")
    elif (
        not isinstance(renderer, str)
        or not renderer.strip()
        or sampling.get("supersample") != SUPERSAMPLE
    ):
        raise ValueError("Missing Needlepoint renderer provenance.")
    return layout


def build_grid(
    samples: NDArray[np.uint8],
    metadata: dict[str, Any],
    limit: int,
    *,
    thread_palette: ThreadPalette | None = None,
    refinement: str = "none",
    profile: str = "custom",
    reference_samples: NDArray[np.uint8] | None = None,
) -> dict[str, Any]:
    """Quantize occupied cells, optionally map to threads, and persist indexed assignments."""
    layout = validate_sampling(metadata)
    limit = color_limit(limit)
    refinement = refinement_mode(refinement)
    profile = profile_name(profile)
    if samples.dtype != np.uint8 or samples.shape != (layout.rows, layout.columns, 4):
        raise ValueError("Needlepoint sample PNG does not match the declared grid dimensions.")
    alpha = samples[..., 3]
    occupied = alpha == 255
    if not np.all((alpha == 0) | occupied) or np.any(samples[..., :3][~occupied]):
        raise ValueError("Needlepoint sample PNG must have canonical binary alpha.")
    rgb = samples[..., :3][occupied]
    if not len(rgb):
        raise ValueError("Needlepoint grid contains no occupied stitch locations.")

    # The exact flat colors are retained whenever possible. Only occupied
    # cells enter the quantizer, in their original row-major order.
    if len(np.unique(rgb, axis=0)) > limit:
        with Image.frombytes("RGB", (len(rgb), 1), rgb.tobytes()) as row:
            with row.quantize(
                colors=limit, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
            ) as quantized:
                with quantized.convert("RGB") as mapped:
                    rgb = np.asarray(mapped, dtype=np.uint8).reshape(-1, 3).copy()

    colors = [bytes(pixel).hex().upper() for pixel in rgb]
    palette: list[dict[str, Any]]
    palette_source: dict[str, str] = {"mode": "rgb"}
    if thread_palette is None:
        counts = Counter(colors)
        palette = [
            {"index": index, "rgb": color, "count": counts[color]}
            for index, color in enumerate(sorted(counts))
        ]
        indices = {entry["rgb"]: entry["index"] for entry in palette}
    else:
        matches = thread_palette.match(sorted(set(colors)))
        colors = [matches[color].code for color in colors]
        counts = Counter(colors)
        threads = {thread.code: thread for thread in matches.values()}
        palette = [
            {
                "index": index,
                "rgb": threads[code].rgb,
                "count": counts[code],
                "code": code,
                "name": threads[code].name,
            }
            for index, code in enumerate(sorted(counts))
        ]
        indices = {entry["code"]: entry["index"] for entry in palette}
        palette_source = thread_palette.source_metadata()
    cells = np.full((layout.rows, layout.columns), -1, dtype=np.int32)
    cells[occupied] = [indices[color] for color in colors]
    refinement_metadata: dict[str, str | int] | None = None
    selection: dict[str, Any] | None = None
    if refinement in ("conservative", "auto"):
        palette_rgb = np.asarray(
            [list(bytes.fromhex(entry["rgb"])) for entry in palette], dtype=np.uint8
        )
        candidate, candidate_metadata = refine_cells(cells, samples, palette_rgb)
        if refinement == "auto":
            if reference_samples is None:
                raise ValueError("Automatic Needlepoint refinement requires the area reference.")
            selection = select_refinement(
                cells, candidate, palette_rgb, reference_samples, candidate_metadata
            )
        if selection is None or selection["selected"] == "conservative":
            cells, refinement_metadata = candidate, candidate_metadata
    if refinement_metadata is not None:
        final_counts = Counter(int(index) for index in cells[occupied])
        retained = [index for index in range(len(palette)) if index in final_counts]
        lookup = np.full(len(palette), -1, dtype=np.int32)
        palette = [
            {**palette[old], "index": new, "count": final_counts[old]}
            for new, old in enumerate(retained)
        ]
        for new, old in enumerate(retained):
            lookup[old] = new
        cells[occupied] = lookup[cells[occupied]]
    result = {
        **metadata,
        "color_count_limit": limit,
        "palette_source": palette_source,
        "palette": palette,
        "cells": cells.tolist(),
    }
    if profile != "custom" or refinement == "auto":
        result["profile"] = profile_metadata(profile, metadata["sampling"]["policy"], refinement)
    if refinement_metadata is not None:
        result["refinement"] = refinement_metadata
    if selection is not None:
        result["refinement_selection"] = selection
    validate_grid(result)
    return result


def validate_grid(document: dict[str, Any]) -> Layout:
    """Reject inconsistent dimensions, palette identity, indices or counts."""
    layout = validate_sampling(document)
    limit = color_limit(document.get("color_count_limit"))
    is_thread = validate_palette_source(document.get("palette_source"))
    palette = document.get("palette")
    cells = document.get("cells")
    if not isinstance(palette, list) or not 1 <= len(palette) <= limit:
        raise ValueError("Needlepoint grid palette exceeds its color limit or is empty.")
    if not isinstance(cells, list) or len(cells) != layout.rows:
        raise ValueError("Needlepoint grid rows are inconsistent.")
    counts: Counter[int] = Counter()
    for row in cells:
        if not isinstance(row, list) or len(row) != layout.columns:
            raise ValueError("Needlepoint grid columns are inconsistent.")
        for cell in row:
            if type(cell) is not int or not -1 <= cell < len(palette):
                raise ValueError("Needlepoint grid contains an invalid palette index.")
            if cell != -1:
                counts[cell] += 1
    previous = ""
    for index, entry in enumerate(palette):
        if not isinstance(entry, dict):
            raise ValueError("Invalid Needlepoint palette entry.")
        rgb = entry.get("rgb")
        count = entry.get("count")
        identity = entry.get("code") if is_thread else rgb
        if (
            not isinstance(identity, str)
            or not identity.strip()
            or identity <= previous
            or (is_thread and (not isinstance(entry.get("name"), str) or not entry["name"].strip()))
            or (not is_thread and ("code" in entry or "name" in entry))
            or type(entry.get("index")) is not int
            or entry["index"] != index
            or not isinstance(rgb, str)
            or _RGB.fullmatch(rgb) is None
            or type(count) is not int
            or count <= 0
            or counts[index] != count
        ):
            raise ValueError("Needlepoint palette index, order, color or count is inconsistent.")
        previous = identity
    if "refinement" in document:
        validate_refinement(document["refinement"], sum(counts.values()))
    validate_profile_metadata(document, sum(counts.values()))
    return layout


def execute(context: StageContext) -> None:
    metadata = read_document(context.input("sample.selected_metadata"))
    layout = validate_sampling(metadata)
    limit = color_limit(context.resolver("needlepoint_color_count"))
    profile = profile_name(context.resolver("needlepoint_profile"))
    refinement = refinement_mode(context.resolver("needlepoint_refinement"))
    reference_samples = None
    if refinement == "auto":
        reference = read_document(context.input("sample.metadata"))
        if (
            validate_sampling(reference) != layout
            or reference["source"] != metadata["source"]
            or reference["sampling"] != {**metadata["sampling"], "policy": AREA_POLICY}
        ):
            raise ValueError(
                "Automatic Needlepoint refinement requires the registered area reference."
            )
        with Image.open(context.input("sample.samples")) as image:
            if (
                image.format != "PNG"
                or image.mode != "RGBA"
                or image.size != (layout.columns, layout.rows)
                or getattr(image, "is_animated", False)
            ):
                raise ValueError("Invalid Needlepoint area reference PNG for automatic refinement.")
            reference_samples = np.asarray(image, dtype=np.uint8)
    thread_palette = (
        load_thread_palette(context.input("thread_palette"))
        if context.has_input("thread_palette")
        else None
    )
    with Image.open(context.input("sample.selected")) as image:
        if (
            image.format != "PNG"
            or image.mode != "RGBA"
            or image.size != (layout.columns, layout.rows)
            or getattr(image, "is_animated", False)
        ):
            raise ValueError("Needlepoint samples must be a single RGBA PNG of grid dimensions.")
        grid = build_grid(
            np.asarray(image, dtype=np.uint8),
            metadata,
            limit,
            thread_palette=thread_palette,
            refinement=refinement,
            profile=profile,
            reference_samples=reference_samples,
        )
    output = context.output("grid")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(grid, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8"
    )
