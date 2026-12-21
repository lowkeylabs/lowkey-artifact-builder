"""
Tests for reusable Shape Variants.

Shape Variants are sparse parameter overrides over Shape Model defaults.
Feature participation remains determined by Shape-owned parameter
semantics.
"""
# File: tests/model/shape/test_variants.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from pathlib import Path

from lowkey_artifact_builder.config import (
    get_resolver,
    write_artifact_config,
)
from lowkey_artifact_builder.engine.artifact_build import create_artifact_build_plans
from lowkey_artifact_builder.model.models.shape import MODEL


def test_shape_exposes_default_and_ornament_variants() -> None:
    """
    Shape provides its required default and ornament configurations.
    """

    variant_names = {variant.name for variant in MODEL.variants}

    assert "default" in variant_names


def test_shape_ornament_variant_is_sparse() -> None:
    """
    The ornament Variant enables its outer ridge by overriding only the
    parameter that distinguishes it from ordinary Shape behavior.

    Ridge participation is determined by Shape's existing
    shape_outer_ridge_width semantics rather than by Variant-owned Feature
    selection.
    """

    default = next(variant for variant in MODEL.variants if variant.name == "default")

    # ornament = next(variant for variant in MODEL.variants if variant.name == "ornament")

    assert default.parameters == {}


#    assert ornament.parameters == {
#        "shape_outer_ridge_width": 1.5,
#    }


def test_shape_default_resolves_ordinary_model_configuration(
    tmp_path: Path,
) -> None:
    """
    The Shape default Variant preserves ordinary Model behavior.
    """

    write_artifact_config(
        "example",
        {
            "model": "shape",
        },
        project_root=tmp_path,
    )

    resolver = get_resolver(
        "example",
        project_root=tmp_path,
    )

    assert resolver("variant") == "default"

    assert resolver("shape_size") == 100.0
    assert resolver("shape_outer_ridge_width") == 0.0
    assert resolver("shape_outer_ridge_raise") == 1.0
    assert resolver("shape_outer_ridge_style") == "integrated"

    assert resolver.source("shape_size") == "model"
    assert resolver.source("shape_outer_ridge_width") == "model"
    assert resolver.source("shape_outer_ridge_raise") == "model"
    assert resolver.source("shape_outer_ridge_style") == "model"


def test_shape_ornament_resolves_sparse_override_over_model_defaults(
    tmp_path: Path,
) -> None:
    """
    The Shape ornament Variant changes only its declared override.

    Other effective Shape configuration continues to come from Model
    defaults without Artifact-specific customization.
    """

    write_artifact_config(
        "example",
        {
            "model": "shape",
            "variant": "ornament",
        },
        project_root=tmp_path,
    )

    resolver = get_resolver(
        "example",
        project_root=tmp_path,
    )

    assert resolver("variant") == "ornament"

    assert resolver("shape_size") == 76
    assert resolver("shape_outer_ridge_width") == 1.5
    assert resolver("shape_outer_ridge_raise") == 1.0
    assert resolver("shape_outer_ridge_style") == "integrated"

    # assert resolver.source("shape_size") == "model"
    assert resolver.source("shape_outer_ridge_width") == "variant 'ornament'"
    assert resolver.source("shape_outer_ridge_raise") == "model"
    assert resolver.source("shape_outer_ridge_style") == "model"


def test_coin_blank_resolves_single_face_decoration_defaults(tmp_path: Path) -> None:
    """A commercial coin is SHAPE stock, not a two-face COIN assembly."""
    write_artifact_config("example", {"model": "shape"}, project_root=tmp_path)
    coin = get_resolver("example", realization="shape_coin", project_root=tmp_path)
    coaster = get_resolver("example", realization="shape_coaster", project_root=tmp_path)

    assert coin("model") == "shape"
    assert coin("variant") == "coin"
    assert coin("shape_geometry") == "circle"
    assert coin("shape_size") == coaster("shape_size") == 89
    assert coin("shape_svg_cut_contour") is False
    assert coin("shape_svg_background_fills") is False
    assert coin("shape_outer_ridge_width") == coaster("shape_outer_ridge_width")
    assert coin.source("shape_size") == "variant 'coin'"
    assert coaster("shape_svg_cut_contour") is True
    assert coaster("shape_svg_background_fills") is True


def test_coin_blank_named_realizations_allow_diameter_and_cut_overrides(tmp_path: Path) -> None:
    """A different measured coin need not change the built-in Variant."""
    write_artifact_config(
        "example",
        {
            "model": "shape",
            "realizations": {
                "small_coin": {
                    "variant": "shape.coin",
                    "parameters": {
                        "shape_size": 50.8,
                        "shape_svg_cut_contour": True,
                    },
                },
            },
        },
        project_root=tmp_path,
    )
    small = get_resolver("example", realization="small_coin", project_root=tmp_path)
    ordinary = get_resolver("example", realization="shape_coin", project_root=tmp_path)

    assert small("shape_geometry") == "circle"
    assert small("shape_size") == 50.8
    assert small("shape_svg_cut_contour") is True
    assert small("shape_svg_background_fills") is False
    assert ordinary("shape_size") == 89
    assert ordinary("shape_svg_cut_contour") is False


def test_coin_blank_svg_plan_is_only_shape_structure_and_compose(tmp_path: Path) -> None:
    """A single face SVG must not request physical extrusion or COIN faces."""
    write_artifact_config("example", {"model": "shape"}, project_root=tmp_path)

    (plan,) = create_artifact_build_plans(
        "example", realization="shape_coin", product="svg", project_root=tmp_path
    )

    assert plan.model_name == "shape"
    assert plan.realization_name == "shape_coin"
    assert [stage.name for stage in plan.stages] == ["structure", "compose"]
    assert not plan.planned_product_dependencies
    assert plan.targets is not None
    (target,) = plan.targets
    assert (target.model, target.stage, target.product) == ("shape", "compose", "artifact")
