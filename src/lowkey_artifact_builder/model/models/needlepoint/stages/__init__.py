"""Needlepoint Stage implementation registration."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from lowkey_artifact_builder.engine.registry import StageRegistry

from . import grid, oxs, palette, png, preview, quality, sample


def register_stage_implementations(registry: StageRegistry) -> None:
    registry.register("needlepoint", "sample", sample.execute)
    registry.register("needlepoint", "grid", grid.execute)
    registry.register("needlepoint", "png", png.execute)
    registry.register("needlepoint", "oxs", oxs.execute)
    registry.register("needlepoint", "preview", preview.execute)
    registry.register("needlepoint", "quality", quality.execute)
    registry.register("needlepoint", "palette", palette.execute)
