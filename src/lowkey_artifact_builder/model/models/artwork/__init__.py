"""
Artwork model definition.

The Artwork model converts source raster artwork into registered,
color-separated geometry that may be consumed by another model or
physically dimensionalized into standalone printable components.

Artifact colors are discovered from the source artwork during
preparation. Raster and vector processing preserve Artifact-color
identity while producing registered geometry without assigning physical
printer colors.

Standalone extrusion consumes the canonical registered Artwork vector
representation and converts it into physical geometry while preserving
Artifact-color identity and logical Artifact-color attachments for
participating Artwork Features. Physical printer-color assignment is
deferred until packaging.

Standalone packaging resolves Artifact colors against the configured
printer colors, applies inherited or explicit physical colors to
participating Artwork Features, and produces the final multicomponent
3MF.

Filesystem layout, dependency resolution, configuration resolution,
and execution planning are responsibilities of the build engine.
"""
# File: src/lowkey_artifact_builder/model/models/artwork/__init__.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import Protocol

from lowkey_artifact_builder.model.registry import (
    ModelRegistry,
)
from lowkey_artifact_builder.model.specs import (
    InputSpec,
    ModelSpec,
    ProductDependencySpec,
    ProductSpec,
    StageSpec,
    VariantSpec,
)

# =========================================================
# Stage implementation registration protocol
# =========================================================


class StageImplementationRegistry(
    Protocol,
):
    """
    Minimal registry interface required by this model package.

    The concrete stage registry belongs to the build engine. The model
    package depends only on the registration operation needed to
    contribute its executable stage implementations.
    """

    def register(
        self,
        model_name: str,
        stage_name: str,
        implementation,
    ) -> None:
        """
        Register an executable implementation for a model stage.
        """

        ...


# =========================================================
# Stages
# =========================================================


STAGES = (
    StageSpec(
        id=5,
        name="source",
        description=("Register the original Artwork source without image processing."),
        inputs=(
            InputSpec(
                name="source",
                parameter="source",
                path="artifact.png",
                description="Materialized original Artwork source.",
            ),
        ),
        parameters=(
            "artwork_representation",
            "artwork_processing",
            "artwork_svg_size",
        ),
        products=(
            ProductSpec(
                name="artifact",
                path="artifact.source",
                description="Byte-preserved original Artwork source.",
            ),
            ProductSpec(
                name="metadata",
                path="metadata.json",
                description="Source format and provenance metadata.",
            ),
        ),
    ),
    StageSpec(
        id=15,
        name="raster_source",
        description=(
            "Register raster Artwork as a PNG without color separation or vector tracing."
        ),
        inputs=(
            InputSpec(
                name="source",
                parameter="source",
                path="artifact.png",
                description="Materialized original Artwork source.",
            ),
        ),
        parameters=(
            "artwork_representation",
            "artwork_processing",
        ),
        products=(
            ProductSpec(
                name="artifact",
                path="artifact.png",
                description="Raster-preserving PNG Artwork.",
                manufacturing_representation="raster",
            ),
            ProductSpec(
                name="metadata",
                path="metadata.json",
                description="Raster format, dimensions, and provenance.",
                manufacturing_representation="raster",
            ),
            ProductSpec(
                name="svg",
                path="artwork.svg",
                manufacturing_format="svg",
                manufacturing_representation="raster",
            ),
        ),
    ),
    StageSpec(
        id=16,
        name="hybrid_source",
        description="Register co-located bitmap and native vector SVG geometry.",
        inputs=(
            InputSpec(
                name="source",
                parameter="source",
                path="artifact.png",
                description="Materialized original hybrid SVG source.",
            ),
        ),
        parameters=(
            "artwork_representation",
            "artwork_processing",
            "artwork_svg_size",
        ),
        products=(
            ProductSpec(
                name="svg",
                path="artwork.svg",
                manufacturing_format="svg",
                manufacturing_representation="hybrid",
            ),
        ),
    ),
    StageSpec(
        id=10,
        name="prepare",
        description=(
            "Trace the source artwork using the configured Artifact "
            "color count and derive its envelope."
        ),
        inputs=(
            InputSpec(
                name="source",
                parameter="source",
                path="artifact.png",
                description=(
                    "Source raster artwork materialized into the artifact workspace for tracing."
                ),
            ),
        ),
        parameters=(
            "artifact_color_count",
            "artwork_envelope_mode",
        ),
        products=(
            ProductSpec(
                name="trace",
                path="trace.svg",
                description="Multicolor vector trace of the source artwork.",
            ),
            ProductSpec(
                name="envelope",
                path="envelope.svg",
                description="Envelope surrounding outside of image.",
            ),
        ),
    ),
    StageSpec(
        id=20,
        name="raster",
        description=(
            "Build registered, mutually exclusive raster color layers "
            "while preserving Artifact-color identity."
        ),
        dependencies=("prepare",),
        parameters=(
            "artwork_pixels",
            "artwork_min_island_area",
            "artwork_island_connectivity",
        ),
        products=(
            ProductSpec(
                name="manifest",
                path="products.json",
                description=(
                    "Manifest describing the generated raster color "
                    "layers and their Artifact-color identities."
                ),
            ),
        ),
    ),
    StageSpec(
        id=30,
        name="vector",
        description=("Convert registered raster color layers into registered vector geometry."),
        dependencies=(
            "prepare",
            "raster",
        ),
        parameters=("artwork_svg_size",),
        products=(
            ProductSpec(
                name="manifest",
                path="products.json",
                description="Manifest describing the generated registered vector color layers.",
            ),
            ProductSpec(
                name="svg",
                path="artwork.svg",
                manufacturing_format="svg",
                manufacturing_representation="vector",
            ),
        ),
    ),
    StageSpec(
        id=35,
        name="physical_svg",
        dependencies=("vector",),
        parameters=("artwork_size", "loop_inner_diameter", "loop_width", "loop_position"),
        products=(
            ProductSpec(
                name="artifact",
                path="artifact.svg",
                manufacturing_format="svg",
                manufacturing_representation="vector",
                manufacturing_variants=("charm", "earrings"),
            ),
        ),
    ),
    StageSpec(
        id=40,
        name="extrude",
        description=(
            "Extrude canonical registered vector color layers into printable STL components."
        ),
        product_dependencies=(
            ProductDependencySpec(
                model="artwork",
                stage="vector",
                product="manifest",
            ),
        ),
        parameters=(
            "artwork_size",
            "artwork_raise",
            "loop_inner_diameter",
            "loop_width",
            "loop_position",
            "loop_raise",
            "artwork_base_raise",
            "artwork_outer_ridge_width",
            "artwork_outer_ridge_raise",
        ),
        products=(
            ProductSpec(
                name="manifest",
                path="products.json",
                description=(
                    "Manifest describing the generated Artwork STL "
                    "components and their preserved Artifact-color "
                    "identities and logical Feature attachments."
                ),
            ),
        ),
    ),
    StageSpec(
        id=50,
        name="package",
        description=(
            "Resolve physical printer-color assignments and package "
            "the Artwork STL components into the final 3MF."
        ),
        dependencies=("extrude",),
        parameters=(
            "printer_colors",
            "loop_color",
            "artwork_base_color",
            "artwork_outer_ridge_color",
        ),
        products=(
            ProductSpec(
                name="artifact",
                path="artifact.3mf",
                manufacturing_format="3mf",
                manufacturing_representation="vector",
                description="Final printable multicomponent 3MF artifact.",
            ),
        ),
    ),
)


# =========================================================
# Model
# =========================================================


MODEL = ModelSpec(
    name="artwork",
    title="Artwork",
    description=(
        "Multicolor 2.5D artwork consisting of independently printable "
        "color components with no underlying base."
    ),
    variants=(
        VariantSpec(
            name="raster",
            description="Source-preserving raster Artwork.",
            parameters={"artwork_representation": "raster", "artwork_processing": "none"},
        ),
        VariantSpec(
            name="vector",
            description="Registered vector Artwork.",
            parameters={"artwork_representation": "vector", "artwork_processing": "auto"},
        ),
        VariantSpec(
            name="charm",
            description=("Durable looped Artwork suitable for use as a charm."),
            parameters={
                "artwork_size": 40.0,
                "artwork_raise": 2.4,
                "loop_inner_diameter": 4.0,
                "loop_width": 3.0,
            },
        ),
        VariantSpec(
            name="earrings",
            description=("Smaller, thinner looped Artwork suitable for earrings."),
            parameters={
                "artwork_size": 30.0,
                "artwork_raise": 1.5,
                "loop_inner_diameter": 1.0,
                "loop_width": 1.5,
            },
        ),
    ),
    stages=STAGES,
    defined_in=__name__,
)


# =========================================================
# Model registration
# =========================================================


def register_models(
    registry: ModelRegistry,
) -> None:
    """
    Register models defined by this package.
    """

    registry.register_model(
        MODEL,
    )


# =========================================================
# Stage implementation registration
# =========================================================


def register_stage_implementations(
    registry: StageImplementationRegistry,
) -> None:
    """
    Register executable stage implementations for the Artwork model.

    Implementation discovery is delegated to the Artwork stages
    package so this module remains primarily the declarative model
    definition and public registration surface.
    """

    from .stages import (
        register_stage_implementations as register,
    )

    register(
        registry,
    )


__all__ = [
    "MODEL",
    "STAGES",
    "register_models",
    "register_stage_implementations",
]
