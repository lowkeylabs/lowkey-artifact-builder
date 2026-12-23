"""Registered counted-stitch design Model."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from lowkey_artifact_builder.model.registry import ModelRegistry
from lowkey_artifact_builder.model.specs import (
    InputSpec,
    ModelSpec,
    ProductDependencySpec,
    ProductSpec,
    StageSpec,
)

from .stages import register_stage_implementations

MODEL = ModelSpec(
    name="needlepoint",
    title="Needlepoint",
    implicit_realizations=False,
    description="Registered, color-limited full-stitch grid and counted-stitch Products.",
    parameter_reference={
        "needlepoint_profile": ("custom (default), baseline, photographic, graphic, or auto.",),
        "needlepoint_sampling": (
            'Derived from profile; explicitly set "area" or "edge-preserving" to override.',
        ),
        "needlepoint_refinement": (
            'Derived from profile; explicitly set "none", "conservative", or "auto" to override.',
        ),
    },
    stages=(
        StageSpec(
            id=10,
            name="sample",
            description="Fit and sample one registered Artwork page on a square stitch lattice.",
            product_dependencies=(
                ProductDependencySpec(
                    name="raster_svg",
                    model="artwork",
                    stage="raster_source",
                    product="svg",
                    explicit_group="registered_artwork",
                ),
                ProductDependencySpec(
                    name="vector_svg",
                    model="artwork",
                    stage="vector",
                    product="svg",
                    explicit_group="registered_artwork",
                ),
                ProductDependencySpec(
                    name="hybrid_svg",
                    model="artwork",
                    stage="hybrid_source",
                    product="svg",
                    explicit_group="registered_artwork",
                ),
            ),
            parameters=("needlepoint_mesh", "needlepoint_width", "needlepoint_sampling"),
            products=(
                ProductSpec(name="samples", path="samples.png"),
                ProductSpec(name="metadata", path="sampling.json"),
                ProductSpec(name="selected", path="selected.png"),
                ProductSpec(name="selected_metadata", path="selected-sampling.json"),
            ),
        ),
        StageSpec(
            id=20,
            name="grid",
            description="Assign a stable color palette to occupied stitch locations.",
            dependencies=("sample",),
            inputs=(
                InputSpec(
                    name="thread_palette",
                    parameter="needlepoint_palette",
                    path="thread-palette.json",
                    description="Optional authorized local thread palette.",
                    optional=True,
                    realization_scoped=True,
                ),
            ),
            parameters=("needlepoint_color_count", "needlepoint_refinement", "needlepoint_profile"),
            products=(ProductSpec(name="grid", path="grid.json"),),
        ),
        StageSpec(
            id=30,
            name="png",
            description="Export exactly one pixel per authoritative stitch location.",
            dependencies=("grid",),
            products=(
                ProductSpec(
                    name="artifact",
                    path="artifact.png",
                    manufacturing_format="png",
                ),
            ),
        ),
        StageSpec(
            id=40,
            name="oxs",
            description="Export full-stitch chart interchange from the canonical grid.",
            dependencies=("grid",),
            products=(
                ProductSpec(name="artifact", path="artifact.oxs", manufacturing_format="oxs"),
            ),
        ),
        StageSpec(
            id=50,
            name="preview",
            description="Export an enlarged nearest-neighbor sharing image.",
            dependencies=("grid",),
            products=(
                ProductSpec(name="preview", path="preview.png", publication_selector="preview"),
            ),
        ),
        StageSpec(
            id=60,
            name="quality",
            description="Measure stitch-grid quality against baseline samples without editing it.",
            dependencies=("sample", "grid"),
            products=(
                ProductSpec(
                    name="report",
                    path="quality.json",
                    diagnostic_selector="quality",
                ),
            ),
        ),
        StageSpec(
            id=70,
            name="palette",
            description="Export the authoritative stitch palette as a printable PDF.",
            dependencies=("grid",),
            products=(
                ProductSpec(name="palette", path="palette.pdf", publication_selector="palette"),
            ),
        ),
    ),
)


def register_models(registry: ModelRegistry) -> None:
    registry.register_model(MODEL)


__all__ = ["register_models", "register_stage_implementations"]
