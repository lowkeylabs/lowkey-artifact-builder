"""
Derived configuration values for the shape model.

Derived values are calculated from resolved artifact configuration.
They are not stored in parameters.toml.

Each derivation receives the artifact Resolver and may consume values
from any resolved configuration scope.

Explicitly configured values take precedence over derivations.
"""
# File: src/lowkey_artifact_builder/model/models/shape/derived.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from lowkey_artifact_builder.config import Resolver


# =========================================================
# Derivations
# =========================================================


def derive_shape_perimeter_width(resolver: Resolver) -> float:
    """Preserve historical inset geometry only with a participating ridge."""
    ridge_width = resolver("shape_outer_ridge_width")
    if isinstance(ridge_width, int | float) and ridge_width > 0:
        return resolver("shape_outer_ridge_inset")
    return 0.0


def derive_shape_outer_ridge_color(
    resolver: Resolver,
) -> str:
    """
    Derive the outer-ridge color from the resolved base color.

    By default, the outer ridge uses the same semantic printing color
    as the Shape base.

    Because the base color is resolved through the artifact Resolver,
    workspace or artifact overrides of shape_base_color are reflected
    in the derived ridge color.

    An explicitly configured shape_outer_ridge_color value overrides
    this derivation through normal configuration resolution.

    Shape configuration validity is enforced separately by the model's
    configuration validators.
    """

    return resolver(
        "shape_base_color",
    )


def derive_shape_artwork_fill_color(
    resolver: Resolver,
) -> None:
    """
    Derive the default Artwork fill color.

    By default, Shape does not produce Artwork fill geometry.

    An explicitly configured shape_artwork_fill_color value overrides
    this derivation through normal configuration resolution.
    """

    del resolver

    return None


def derive_shape_artwork_region_fill_color(
    resolver: Resolver,
) -> str:
    """
    Derive the Artwork Region Fill color from the resolved base color.

    By default, Artwork Region Fill uses the same semantic printing
    color as the Shape base.

    Because the base color is resolved through the artifact Resolver,
    workspace or artifact overrides of shape_base_color are reflected
    in the derived Artwork Region Fill color.

    An explicitly configured shape_artwork_region_fill_color value
    overrides this derivation through normal configuration resolution.

    Shape configuration validity is enforced separately by the model's
    configuration validators.
    """

    return resolver(
        "shape_base_color",
    )


def derive_shape_inner_ridge_color(
    resolver: Resolver,
) -> str:
    """
    Derive the inner-ridge color from the resolved base color.

    By default, the inner ridge uses the same semantic printing color
    as the Shape base.

    Because the base color is resolved through the artifact Resolver,
    workspace or artifact overrides of shape_base_color are reflected
    in the derived ridge color.

    An explicitly configured shape_inner_ridge_color value overrides
    this derivation through normal configuration resolution.

    Shape configuration validity is enforced separately by the model's
    configuration validators.
    """

    return resolver(
        "shape_base_color",
    )


def derive_shape_border_fill_color(
    resolver: Resolver,
) -> str:
    """
    Derive the Border Fill color from the resolved base color.

    By default, Border Fill uses the same semantic printing color
    as the Shape base.

    Because the base color is resolved through the artifact Resolver,
    workspace or artifact overrides of shape_base_color are reflected
    in the derived Border Fill color.

    An explicitly configured shape_border_fill_color value overrides
    this derivation through normal configuration resolution.

    Shape configuration validity is enforced separately by the model's
    configuration validators.
    """

    return resolver(
        "shape_base_color",
    )


def derive_shape_top_border_label_color(
    resolver: Resolver,
) -> str:
    """
    Derive the Top Border Label color from the resolved
    shared Shape label color.

    An explicitly configured Top Border Label color
    overrides this derivation.
    """
    return resolver("shape_label_color")


def derive_shape_bottom_border_label_color(
    resolver: Resolver,
) -> str:
    """
    Derive the Bottom Border Label color from the resolved
    shared Shape label color.

    An explicitly configured Bottom Border Label color
    overrides this derivation.
    """
    return resolver("shape_label_color")


def derive_shape_top_border_label_font_family(
    resolver: Resolver,
) -> str:
    """
    Derive the Top Border Label font from the resolved shared font.

    Workspace, Artifact, and Realization overrides of the shared font
    are inherited unless a Top-specific font is explicitly configured.
    """

    return str(resolver("shape_border_label_font_family"))


def derive_shape_bottom_border_label_font_family(
    resolver: Resolver,
) -> str:
    """
    Derive the Bottom Border Label font from the resolved shared font.

    Workspace, Artifact, and Realization overrides of the shared font
    are inherited unless a Bottom-specific font is explicitly configured.
    """

    return str(resolver("shape_border_label_font_family"))


def derive_shape_top_border_label_font_weight(resolver: Resolver) -> str:
    return str(resolver("shape_border_label_font_weight"))


def derive_shape_top_border_label_font_style(resolver: Resolver) -> str:
    return str(resolver("shape_border_label_font_style"))


def derive_shape_bottom_border_label_font_weight(resolver: Resolver) -> str:
    return str(resolver("shape_border_label_font_weight"))


def derive_shape_bottom_border_label_font_style(resolver: Resolver) -> str:
    return str(resolver("shape_border_label_font_style"))


def derive_shape_top_border_label_arc_degrees(
    resolver: Resolver,
) -> float:
    """
    Derive the Top Border Label arc from the resolved shared arc.

    Workspace, Artifact, and Realization overrides of the shared arc
    are inherited unless a Top-specific arc is explicitly configured.
    """

    return float(resolver("shape_border_label_arc_degrees"))


def derive_shape_bottom_border_label_arc_degrees(
    resolver: Resolver,
) -> float:
    """
    Derive the Bottom Border Label arc from the resolved shared arc.

    Workspace, Artifact, and Realization overrides of the shared arc
    are inherited unless a Bottom-specific arc is explicitly configured.
    """

    return float(resolver("shape_border_label_arc_degrees"))


def derive_shape_loop_raise(
    resolver: Resolver,
) -> float:
    """
    Derive the Loop raise from the resolved base raise.

    By default, the Loop uses the same physical height as the Shape base.

    Because the base raise is resolved through the artifact Resolver,
    workspace or artifact overrides of shape_base_raise are reflected
    in the derived Loop raise.

    An explicitly configured shape_loop_raise value overrides this
    derivation through normal configuration resolution.

    Shape configuration validity is enforced separately by the model's
    configuration validators.
    """

    return resolver(
        "shape_base_raise",
    )


def derive_shape_loop_color(
    resolver: Resolver,
) -> str:
    """
    Derive the Loop color from the resolved base color.

    By default, the Loop uses the same semantic printing color as the
    Shape base.

    Because the base color is resolved through the artifact Resolver,
    workspace or artifact overrides of shape_base_color are reflected
    in the derived Loop color.

    An explicitly configured shape_loop_color value overrides this
    derivation through normal configuration resolution.

    Shape configuration validity is enforced separately by the model's
    configuration validators.
    """

    return resolver(
        "shape_base_color",
    )


# =========================================================
# Registry
# =========================================================


DERIVED = {
    "shape_perimeter_width": derive_shape_perimeter_width,
    "shape_outer_ridge_color": derive_shape_outer_ridge_color,
    "shape_inner_ridge_color": derive_shape_inner_ridge_color,
    "shape_border_fill_color": derive_shape_border_fill_color,
    "shape_artwork_region_fill_color": derive_shape_artwork_region_fill_color,
    "shape_top_border_label_color": derive_shape_top_border_label_color,
    "shape_bottom_border_label_color": derive_shape_bottom_border_label_color,
    "shape_top_border_label_font_family": derive_shape_top_border_label_font_family,
    "shape_top_border_label_font_style": derive_shape_top_border_label_font_style,
    "shape_top_border_label_font_weight": derive_shape_top_border_label_font_weight,
    "shape_bottom_border_label_font_family": derive_shape_bottom_border_label_font_family,
    "shape_bottom_border_label_font_style": derive_shape_bottom_border_label_font_style,
    "shape_bottom_border_label_font_weight": derive_shape_bottom_border_label_font_weight,
    "shape_top_border_label_arc_degrees": derive_shape_top_border_label_arc_degrees,
    "shape_bottom_border_label_arc_degrees": derive_shape_bottom_border_label_arc_degrees,
    "shape_artwork_fill_color": derive_shape_artwork_fill_color,
    "shape_loop_raise": derive_shape_loop_raise,
    "shape_loop_color": derive_shape_loop_color,
}


# =========================================================
# Exports
# =========================================================


__all__ = [
    "DERIVED",
    "derive_shape_artwork_fill_color",
    "derive_shape_artwork_region_fill_color",
    "derive_shape_border_fill_color",
    "derive_shape_bottom_border_label_arc_degrees",
    "derive_shape_bottom_border_label_color",
    "derive_shape_bottom_border_label_font_family",
    "derive_shape_bottom_border_label_font_style",
    "derive_shape_bottom_border_label_font_weight",
    "derive_shape_inner_ridge_color",
    "derive_shape_loop_color",
    "derive_shape_loop_raise",
    "derive_shape_outer_ridge_color",
    "derive_shape_perimeter_width",
    "derive_shape_top_border_label_arc_degrees",
    "derive_shape_top_border_label_color",
    "derive_shape_top_border_label_font_family",
    "derive_shape_top_border_label_font_style",
    "derive_shape_top_border_label_font_weight",
]
