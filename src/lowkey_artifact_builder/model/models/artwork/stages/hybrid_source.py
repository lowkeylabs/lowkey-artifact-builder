"""Source-preserving registration of a hybrid bitmap/vector SVG Product."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from lowkey_artifact_builder.engine import StageContext
from lowkey_artifact_builder.model.models.artwork.hybrid_svg import (
    HybridSVGError,
    register_hybrid_svg,
)


def execute(context: StageContext) -> None:
    if (
        context.resolver("artwork_representation") != "hybrid"
        or context.resolver("artwork_processing") != "none"
    ):
        raise HybridSVGError("hybrid_source requires hybrid representation and none processing.")
    source = context.input("source")
    output = context.output("svg")
    if source.suffix.lower() != ".svg":
        raise HybridSVGError("Hybrid Artwork requires an SVG source.")
    if source.resolve() == output.resolve():
        raise HybridSVGError("Hybrid SVG Product must not overwrite its source.")
    register_hybrid_svg(
        source,
        output,
        presentation_size=float(context.resolver("artwork_svg_size")),
    )
