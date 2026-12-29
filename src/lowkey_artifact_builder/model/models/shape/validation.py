"""
Shape model configuration validation.

Shape configuration validators express semantic invariants owned by
the Shape model.
"""
# File: src/lowkey_artifact_builder/model/models/shape/validation.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math

from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.model.models.shape.contact_fields import (
    effective_fields,
    preferred_name,
    presentation_settings,
    qr_payload,
)
from lowkey_artifact_builder.model.models.shape.decorations import decoration_configuration
from lowkey_artifact_builder.model.models.shape.field_layout import NAME_TAG_LAYOUTS
from lowkey_artifact_builder.model.models.shape.planar import CLIP_REGIONS
from lowkey_artifact_builder.model.validation import (
    ConfigurationResolver,
    ConfigurationValidator,
)


def _validate_outer_ridge_style(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require outer-ridge style to be one of the supported styles.
    """

    ridge_style = resolver(
        "shape_outer_ridge_style",
    )

    if ridge_style not in (
        "integrated",
        "separate",
    ):
        raise ConfigError("shape_outer_ridge_style must be one of: integrated, separate.")


def _validate_geometry(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require Shape geometry to be one of the supported geometry types.
    """

    geometry = resolver(
        "shape_geometry",
    )

    if geometry not in (
        "circle",
        "square",
        "rectangle",
        "polygon",
    ):
        raise ConfigError("shape_geometry must be one of: circle, square, rectangle, polygon.")


def _validate_svg_presentation(resolver: ConfigurationResolver) -> None:
    for name in ("shape_svg_cut_contour", "shape_svg_background_fills"):
        if not isinstance(resolver(name), bool):
            raise ConfigError(f"{name} must be a Boolean.")


def _validate_rectangle_dimensions(resolver: ConfigurationResolver) -> None:
    """Validate rectangle dimensions only for the selected rectangle geometry."""
    if resolver("shape_geometry") != "rectangle":
        return

    width = resolver("shape_width")
    height = resolver("shape_height")
    radius = resolver("shape_corner_radius")
    if isinstance(width, bool) or not isinstance(width, int | float):
        raise ConfigError("shape_width must be a positive finite number.")
    if isinstance(height, bool) or not isinstance(height, int | float):
        raise ConfigError("shape_height must be a positive finite number.")
    if not math.isfinite(width) or width <= 0:
        raise ConfigError("shape_width must be a positive finite number.")
    if not math.isfinite(height) or height <= 0:
        raise ConfigError("shape_height must be a positive finite number.")
    if (
        isinstance(radius, bool)
        or not isinstance(radius, int | float)
        or not math.isfinite(radius)
        or not 0 <= radius <= min(width, height) / 2
    ):
        raise ConfigError("shape_corner_radius must be between zero and half the shorter side.")


def _validate_outer_ridge_width(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require outer-ridge width to be nonnegative.
    """

    ridge_width = resolver(
        "shape_outer_ridge_width",
    )

    if not isinstance(
        ridge_width,
        int | float,
    ):
        raise ConfigError("shape_outer_ridge_width must be numeric.")

    if ridge_width < 0:
        raise ConfigError("shape_outer_ridge_width must be greater than or equal to 0.")


def _validate_outer_ridge_raise(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require the outer-ridge top to remain at or above the base bottom.
    """

    base_raise = resolver(
        "shape_base_raise",
    )

    ridge_raise = resolver(
        "shape_outer_ridge_raise",
    )

    if not isinstance(
        base_raise,
        int | float,
    ):
        raise ConfigError("shape_base_raise must be numeric.")

    if not isinstance(
        ridge_raise,
        int | float,
    ):
        raise ConfigError("shape_outer_ridge_raise must be numeric.")

    if ridge_raise < -base_raise:
        raise ConfigError(
            "shape_outer_ridge_raise must be greater than or equal to -shape_base_raise."
        )


def _validate_polygon_sides(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require polygon geometry to use at least three integer sides.
    """

    geometry = resolver(
        "shape_geometry",
    )

    sides = resolver(
        "shape_sides",
    )

    if geometry != "polygon":
        return

    if (
        not isinstance(
            sides,
            int,
        )
        or isinstance(
            sides,
            bool,
        )
        or sides < 3
    ):
        raise ConfigError(
            "shape_sides must be an integer greater than or equal to 3 "
            "when shape_geometry is 'polygon'."
        )


def _validate_outer_ridge_color(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require the outer-ridge color to be a nonempty semantic color name.
    """

    ridge_color = resolver(
        "shape_outer_ridge_color",
    )

    if (
        not isinstance(
            ridge_color,
            str,
        )
        or not ridge_color.strip()
    ):
        raise ConfigError("shape_outer_ridge_color must be a nonempty color name.")


def _validate_base_color(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require the base color to be a nonempty semantic color name.
    """

    base_color = resolver(
        "shape_base_color",
    )

    if (
        not isinstance(
            base_color,
            str,
        )
        or not base_color.strip()
    ):
        raise ConfigError("shape_base_color must be a nonempty color name.")


def _validate_inner_ridge_width(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require inner-ridge width to be nonnegative.
    """

    ridge_width = resolver(
        "shape_inner_ridge_width",
    )

    if not isinstance(
        ridge_width,
        int | float,
    ):
        raise ConfigError("shape_inner_ridge_width must be numeric.")

    if ridge_width < 0:
        raise ConfigError("shape_inner_ridge_width must be greater than or equal to 0.")


def _validate_inner_ridge_raise(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require inner-ridge raise to be nonnegative.
    """

    ridge_raise = resolver("shape_inner_ridge_raise")

    if not isinstance(ridge_raise, (int | float)):
        raise ConfigError(
            "shape_inner_ridge_raise must be numeric.",
        )

    if ridge_raise < 0:
        raise ConfigError(
            "shape_inner_ridge_raise must be greater than or equal to zero.",
        )


def _validate_inner_to_outer_ridge_dist(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require inner-ridge positioning distance to be nonnegative.
    """

    ridge_distance = resolver(
        "shape_inner_to_outer_ridge_dist",
    )

    if not isinstance(
        ridge_distance,
        int | float,
    ):
        raise ConfigError("shape_inner_to_outer_ridge_dist must be numeric.")

    if ridge_distance < 0:
        raise ConfigError("shape_inner_to_outer_ridge_dist must be greater than or equal to 0.")


def _validate_inner_ridge_color(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require the inner-ridge color to be a nonempty semantic color name.
    """

    ridge_color = resolver(
        "shape_inner_ridge_color",
    )

    if (
        not isinstance(
            ridge_color,
            str,
        )
        or not ridge_color.strip()
    ):
        raise ConfigError("shape_inner_ridge_color must be a nonempty color name.")


def _border_label_participates(
    text: object,
) -> bool:
    """
    Return whether Border Label text causes the label to participate.
    """

    return isinstance(text, str) and bool(text.strip())


def _validate_border_label_typography(resolver: ConfigurationResolver) -> None:
    for prefix in ("shape_border_label", "shape_top_border_label", "shape_bottom_border_label"):
        weight_name = f"{prefix}_font_weight"
        style_name = f"{prefix}_font_style"
        if resolver(weight_name) not in (
            "normal",
            "bold",
            "100",
            "200",
            "300",
            "400",
            "500",
            "600",
            "700",
            "800",
            "900",
        ):
            raise ConfigError(f"{weight_name} must be normal, bold, or a string weight 100–900.")
        if resolver(style_name) not in ("normal", "italic", "oblique"):
            raise ConfigError(f"{style_name} must be normal, italic, or oblique.")


def _validate_border_label_width(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require Border Label clear-border width to be nonnegative.
    """

    width = resolver(
        "shape_border_label_width",
    )

    if not isinstance(
        width,
        int | float,
    ):
        raise ConfigError("shape_border_label_width must be numeric.")

    if width < 0:
        raise ConfigError("shape_border_label_width must be greater than or equal to zero.")


def _validate_border_label_max_glyph_height(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require positive maximum glyph height when a Border Label participates.
    """

    top_text = resolver(
        "shape_top_border_label_text",
    )
    bottom_text = resolver(
        "shape_bottom_border_label_text",
    )

    if not (_border_label_participates(top_text) or _border_label_participates(bottom_text)):
        return

    max_glyph_height = resolver(
        "shape_border_label_max_glyph_height",
    )

    if not isinstance(
        max_glyph_height,
        int | float,
    ):
        raise ConfigError("shape_border_label_max_glyph_height must be numeric.")

    if max_glyph_height <= 0:
        raise ConfigError("shape_border_label_max_glyph_height must be greater than zero.")


def _validate_border_label_arc_degrees(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require Border Label maximum span to be greater than zero and less than 180 degrees.
    """

    arc_degrees = resolver(
        "shape_border_label_arc_degrees",
    )

    if not isinstance(
        arc_degrees,
        int | float,
    ):
        raise ConfigError("shape_border_label_arc_degrees must be numeric.")

    if arc_degrees <= 0 or arc_degrees >= 180:
        raise ConfigError(
            "shape_border_label_arc_degrees must be greater than zero and less than 180."
        )


def _validate_border_label_end_margin(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require Border Label end margin to be nonnegative.
    """

    end_margin = resolver(
        "shape_border_label_end_margin",
    )

    if not isinstance(
        end_margin,
        int | float,
    ):
        raise ConfigError("shape_border_label_end_margin must be numeric.")

    if end_margin < 0:
        raise ConfigError("shape_border_label_end_margin must be greater than or equal to zero.")


def _validate_hole_diameter(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require Hole diameter to be nonnegative.

    Zero disables Hole participation.
    """

    diameter = resolver(
        "shape_hole_diameter",
    )

    if isinstance(
        diameter,
        bool,
    ) or not isinstance(
        diameter,
        int | float,
    ):
        raise ConfigError("shape_hole_diameter must be numeric.")

    if diameter < 0:
        raise ConfigError("shape_hole_diameter must be greater than or equal to zero.")


def _validate_hole_position(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require a participating Hole to use a supported cardinal position.
    """

    diameter = resolver(
        "shape_hole_diameter",
    )

    if diameter == 0:
        return

    position = resolver(
        "shape_hole_position",
    )

    if (
        isinstance(
            position,
            bool,
        )
        or not isinstance(
            position,
            int,
        )
        or position
        not in (
            0,
            90,
            180,
            -90,
        )
    ):
        raise ConfigError(
            "shape_hole_position must be one of 0, 90, 180, or -90 when the Hole participates."
        )


def _validate_hole_edge_distance(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require a participating Hole to remain at least 0.4 mm from the Shape edge.
    """

    diameter = resolver(
        "shape_hole_diameter",
    )

    if diameter == 0:
        return

    edge_distance = resolver(
        "shape_hole_edge_distance",
    )

    if isinstance(
        edge_distance,
        bool,
    ) or not isinstance(
        edge_distance,
        int | float,
    ):
        raise ConfigError("shape_hole_edge_distance must be numeric.")

    if edge_distance < 0.4:
        raise ConfigError(
            "shape_hole_edge_distance must be greater than or equal to 0.4 "
            "when the Hole participates."
        )


def _validate_loop_inner_diameter(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require Loop inner diameter to be nonnegative.

    Zero disables Loop participation.
    """

    diameter = resolver(
        "shape_loop_inner_diameter",
    )

    if isinstance(
        diameter,
        bool,
    ) or not isinstance(
        diameter,
        int | float,
    ):
        raise ConfigError("shape_loop_inner_diameter must be numeric.")

    if diameter < 0:
        raise ConfigError("shape_loop_inner_diameter must be greater than or equal to zero.")


def _validate_loop_width(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require a participating Loop to have positive radial width.
    """

    diameter = resolver(
        "shape_loop_inner_diameter",
    )

    if diameter == 0:
        return

    width = resolver(
        "shape_loop_width",
    )

    if isinstance(
        width,
        bool,
    ) or not isinstance(
        width,
        int | float,
    ):
        raise ConfigError("shape_loop_width must be numeric.")

    if width <= 0:
        raise ConfigError("shape_loop_width must be greater than zero when the Loop participates.")


def _validate_loop_position(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require a participating Loop to use a supported cardinal position.
    """

    diameter = resolver(
        "shape_loop_inner_diameter",
    )

    if diameter == 0:
        return

    position = resolver(
        "shape_loop_position",
    )

    if (
        isinstance(
            position,
            bool,
        )
        or not isinstance(
            position,
            int,
        )
        or position
        not in (
            0,
            90,
            180,
            -90,
        )
    ):
        raise ConfigError(
            "shape_loop_position must be one of 0, 90, 180, or -90 when the Loop participates."
        )


def _validate_raise_style(
    resolver: ConfigurationResolver,
) -> None:
    """
    Require Shape raise style to be one of the supported styles.
    """

    raise_style = resolver(
        "shape_raise_style",
    )

    if raise_style not in (
        "raised",
        "inlaid",
    ):
        raise ConfigError("shape_raise_style must be one of: raised, inlaid.")


def _validate_loop_raise(
    resolver: ConfigurationResolver,
) -> None:
    """
    Validate Shape Loop raise when the Loop participates.
    """

    inner_diameter = resolver(
        "shape_loop_inner_diameter",
    )

    if not isinstance(
        inner_diameter,
        int | float,
    ) or isinstance(
        inner_diameter,
        bool,
    ):
        return

    if inner_diameter <= 0.0:
        return

    raise_value = resolver(
        "shape_loop_raise",
    )

    if (
        not isinstance(
            raise_value,
            int | float,
        )
        or isinstance(
            raise_value,
            bool,
        )
        or raise_value <= 0.0
    ):
        raise ConfigError(
            "shape_loop_raise must be greater than zero when Shape Loop participates."
        )


def _validate_qr_configuration(
    resolver: ConfigurationResolver,
) -> None:
    """
    Validate QR configuration only when the QR payload participates.
    """
    import math

    payload = resolver("shape_qr_payload")

    if not isinstance(payload, str):
        raise ConfigError("shape_qr_payload must be a string.")

    if resolver("shape_geometry") == "rectangle":
        try:
            payload = qr_payload(resolver, effective_fields(resolver))
        except ValueError as exc:
            raise ConfigError(str(exc)) from exc

    if not payload:
        return

    size = resolver("shape_qr_size")
    if resolver("shape_geometry") == "rectangle":
        _validate_rectangle_dimensions(resolver)
        width, height = resolver("shape_width"), resolver("shape_height")
        assert isinstance(width, int | float) and isinstance(height, int | float)
        shape_size = max(width, height)
    else:
        shape_size = resolver("shape_size")

    if (
        isinstance(shape_size, bool)
        or not isinstance(shape_size, int | float)
        or not math.isfinite(shape_size)
        or shape_size <= 0
    ):
        raise ConfigError("shape_size must be a positive finite number.")

    if (
        isinstance(size, bool)
        or not isinstance(size, int | float)
        or not math.isfinite(size)
        or size <= 0
    ):
        raise ConfigError("shape_qr_size must be a positive finite number.")

    if size > shape_size:
        raise ConfigError("shape_qr_size must not exceed shape_size.")

    alignment = resolver("shape_qr_alignment")
    if alignment not in (
        "centered",
        "inner-aligned",
        "outer-aligned",
    ):
        raise ConfigError("shape_qr_alignment must be centered, inner-aligned, or outer-aligned.")

    position = resolver("shape_qr_position")
    if (
        isinstance(position, bool)
        or not isinstance(position, int | float)
        or not math.isfinite(position)
    ):
        raise ConfigError("shape_qr_position must be a finite number.")

    raise_value = resolver("shape_qr_raise")
    if (
        isinstance(raise_value, bool)
        or not isinstance(raise_value, int | float)
        or not math.isfinite(raise_value)
        or raise_value <= 0
    ):
        raise ConfigError("shape_qr_raise must be positive.")

    for parameter in ("shape_qr_dark_color", "shape_qr_light_color"):
        color = resolver(parameter)
        if not isinstance(color, str) or not color.strip():
            raise ConfigError(f"{parameter} must be a nonempty color name.")


def _validate_contact_configuration(resolver: ConfigurationResolver) -> None:
    layout = resolver("shape_field_layout")
    mode = resolver("shape_qr_mode")
    if layout not in ("none", "contact", "name_tag"):
        raise ConfigError("shape_field_layout must be none, contact, or name_tag.")
    if mode not in ("custom", "website", "vcard"):
        raise ConfigError("shape_qr_mode must be custom, website, or vcard.")
    if (layout != "none" or mode != "custom") and resolver("shape_geometry") != "rectangle":
        raise ConfigError(
            "Contact layout and generated contact QR modes require rectangular SVG geometry."
        )
    try:
        fields = effective_fields(resolver)
        presentation_settings(resolver)
        if layout == "name_tag":
            preferred_name(fields)
        horizontal = resolver("shape_field_horizontal_align")
        vertical = resolver("shape_field_vertical_align")
        if not isinstance(horizontal, str) or horizontal not in ("left", "center", "right"):
            raise ValueError("shape_field_horizontal_align must be left, center, or right.")
        if not isinstance(vertical, str) or vertical not in ("top", "middle", "bottom"):
            raise ValueError("shape_field_vertical_align must be top, middle, or bottom.")
        fit = resolver("shape_field_artwork_fit")
        if fit not in ("independent", "matched-height"):
            raise ValueError("shape_field_artwork_fit must be independent or matched-height.")
        if fit == "matched-height":
            if horizontal != "left" or vertical != "top":
                raise ValueError(
                    "matched-height requires default shape_field_horizontal_align and "
                    "shape_field_vertical_align; use Artwork anchors for the pair."
                )
            if resolver("shape_geometry") != "rectangle" or layout not in ("contact", "name_tag"):
                raise ValueError("matched-height requires rectangular visible contact layout.")
            if resolver("shape_artwork_boundary_policy") != "reject":
                raise ValueError("matched-height requires reject Artwork boundary policy.")
            if (
                resolver("shape_artwork_scale") != 1.0
                or resolver("shape_artwork_offset_x") != 0.0
                or resolver("shape_artwork_offset_y") != 0.0
            ):
                raise ValueError("matched-height requires default Artwork scale and offsets.")
            if layout == "name_tag" and resolver("shape_name_tag_layout") not in (
                "auto",
                "logo-contact",
                "logo-contact-qr",
            ):
                raise ValueError("matched-height requires an automatic Artwork/contact name tag.")
            if layout == "contact" and qr_payload(resolver, fields):
                raise ValueError("matched-height contact layout requires QR disabled.")
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    if layout == "none":
        return
    for name in ("shape_field_font_family", "shape_field_color"):
        value = resolver(name)
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"{name} must be a nonempty string.")
    for name in (
        "shape_field_font_size",
        "shape_field_min_font_size",
        "shape_field_margin",
        "shape_field_gap",
    ):
        value = resolver(name)
        if (
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or not math.isfinite(value)
        ):
            raise ConfigError(f"{name} must be a finite number.")
        if value < 0 or (name.endswith("font_size") and value == 0):
            raise ConfigError(f"{name} has an invalid nonpositive dimension.")
    size = resolver("shape_field_font_size")
    minimum = resolver("shape_field_min_font_size")
    assert isinstance(size, int | float) and isinstance(minimum, int | float)
    if minimum > size:
        raise ConfigError("shape_field_min_font_size must not exceed shape_field_font_size.")
    if layout == "name_tag":
        preset = resolver("shape_name_tag_layout")
        if preset not in NAME_TAG_LAYOUTS:
            raise ConfigError("shape_name_tag_layout must be a supported name tag layout preset.")
        fraction = resolver("shape_name_tag_name_fraction")
        maximum = resolver("shape_name_tag_max_glyph_height")
        minimum = resolver("shape_name_tag_min_glyph_height")
        if (
            isinstance(fraction, bool)
            or not isinstance(fraction, int | float)
            or not math.isfinite(fraction)
            or not 0 < fraction < 1
        ):
            raise ConfigError("shape_name_tag_name_fraction must be between zero and one.")
        if (
            isinstance(maximum, bool)
            or isinstance(minimum, bool)
            or not isinstance(maximum, int | float)
            or not isinstance(minimum, int | float)
            or not math.isfinite(maximum)
            or not math.isfinite(minimum)
            or not 0 < minimum <= maximum
        ):
            raise ConfigError("Name tag glyph heights must satisfy 0 < minimum <= maximum.")


def _validate_artwork_adjustments(
    resolver: ConfigurationResolver,
) -> None:
    """
    Validate configured Artwork placement adjustments.

    Offsets are physical millimeters and must be finite.
    Scale is a positive, finite multiplier of automatic fitting.

    Geometric containment is validated by Shape Compose, where the
    registered Artwork envelope and Shape interior are available.
    """
    for parameter in (
        "shape_artwork_offset_x",
        "shape_artwork_offset_y",
    ):
        value = resolver(parameter)

        if (
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or not math.isfinite(value)
        ):
            raise ConfigError(f"{parameter} must be a finite number.")

    fit_mode = resolver("shape_artwork_fit_mode")
    if not isinstance(fit_mode, str) or fit_mode not in ("registered", "occupied"):
        raise ConfigError("shape_artwork_fit_mode must be 'registered' or 'occupied'.")

    policy = resolver("shape_artwork_boundary_policy")
    if not isinstance(policy, str) or policy not in ("reject", "clip"):
        raise ConfigError("shape_artwork_boundary_policy must be 'reject' or 'clip'.")
    region = resolver("shape_artwork_clip_region")
    if not isinstance(region, str) or region not in CLIP_REGIONS:
        raise ConfigError(
            "shape_artwork_clip_region must be artwork, inner-ridge, border, outer-ridge or base."
        )
    if policy == "reject" and region != "artwork":
        raise ConfigError(
            "shape_artwork_clip_region requires shape_artwork_boundary_policy='clip'."
        )

    scale = resolver("shape_artwork_scale")

    if (
        isinstance(scale, bool)
        or not isinstance(scale, int | float)
        or not math.isfinite(scale)
        or scale <= 0.0
    ):
        raise ConfigError("shape_artwork_scale must be a positive finite number.")

    dimensions: dict[str, float] = {}
    for parameter in ("shape_artwork_width", "shape_artwork_height"):
        value = resolver(parameter)
        if (
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or not math.isfinite(value)
            or value < 0.0
        ):
            raise ConfigError(f"{parameter} must be a nonnegative finite number in mm.")
        dimensions[parameter] = float(value)
    if all(dimensions.values()):
        raise ConfigError("Specify only one of shape_artwork_width and shape_artwork_height.")
    if any(dimensions.values()) and scale != 1.0:
        raise ConfigError("Exact shape_artwork_width or shape_artwork_height requires scale=1.0.")

    for parameter, choices, default in (
        ("shape_artwork_horizontal_align", ("left", "center", "right"), "center"),
        ("shape_artwork_vertical_align", ("top", "middle", "bottom"), "middle"),
    ):
        value = resolver(parameter)
        if not isinstance(value, str) or value not in choices:
            raise ConfigError(f"{parameter} must be one of {', '.join(choices)}.")
        if value != default and resolver("shape_geometry") != "rectangle":
            raise ConfigError(f"{parameter} requires rectangle geometry for nondefault alignment.")


def _validate_perimeter_configuration(resolver: ConfigurationResolver) -> None:
    width = resolver("shape_perimeter_width")
    legacy = resolver("shape_outer_ridge_inset")
    for parameter, value in (
        ("shape_perimeter_width", width),
        ("shape_outer_ridge_inset", legacy),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or not math.isfinite(value)
            or value < 0
        ):
            raise ConfigError(f"{parameter} must be nonnegative and finite.")

    ridge_width = resolver("shape_outer_ridge_width")
    if isinstance(ridge_width, int | float) and ridge_width > 0 and legacy != 0 and legacy != width:
        raise ConfigError(
            "shape_perimeter_width conflicts with deprecated shape_outer_ridge_inset."
        )

    color = resolver("shape_perimeter_fill_color")
    if not isinstance(color, str) or (color and not color.strip()):
        raise ConfigError("shape_perimeter_fill_color must be empty or a logical color name.")


def _validate_decorations(resolver: ConfigurationResolver) -> None:
    try:
        decoration_configuration(
            resolver("shape_decoration_source"), resolver("shape_decoration_instances")
        )
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc


VALIDATORS = (
    ConfigurationValidator(
        parameters=("shape_geometry",),
        validate=_validate_geometry,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_geometry",
            "shape_sides",
        ),
        validate=_validate_polygon_sides,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_base_raise",
            "shape_outer_ridge_raise",
        ),
        validate=_validate_outer_ridge_raise,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_base_raise",
            "shape_inner_ridge_raise",
        ),
        validate=_validate_inner_ridge_raise,
    ),
    ConfigurationValidator(
        parameters=("shape_outer_ridge_width",),
        validate=_validate_outer_ridge_width,
    ),
    ConfigurationValidator(
        parameters=("shape_inner_ridge_width",),
        validate=_validate_inner_ridge_width,
    ),
    ConfigurationValidator(
        parameters=("shape_inner_to_outer_ridge_dist",),
        validate=_validate_inner_to_outer_ridge_dist,
    ),
    ConfigurationValidator(
        parameters=("shape_outer_ridge_style",),
        validate=_validate_outer_ridge_style,
    ),
    ConfigurationValidator(
        parameters=("shape_raise_style",),
        validate=_validate_raise_style,
    ),
    ConfigurationValidator(
        parameters=("shape_base_color",),
        validate=_validate_base_color,
    ),
    ConfigurationValidator(
        parameters=("shape_outer_ridge_color",),
        validate=_validate_outer_ridge_color,
    ),
    ConfigurationValidator(
        parameters=("shape_inner_ridge_color",),
        validate=_validate_inner_ridge_color,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_border_label_font_weight",
            "shape_border_label_font_style",
            "shape_top_border_label_font_weight",
            "shape_top_border_label_font_style",
            "shape_bottom_border_label_font_weight",
            "shape_bottom_border_label_font_style",
        ),
        validate=_validate_border_label_typography,
    ),
    ConfigurationValidator(
        parameters=("shape_border_label_width",),
        validate=_validate_border_label_width,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_top_border_label_text",
            "shape_bottom_border_label_text",
            "shape_border_label_max_glyph_height",
        ),
        validate=_validate_border_label_max_glyph_height,
    ),
    ConfigurationValidator(
        parameters=("shape_border_label_arc_degrees",),
        validate=_validate_border_label_arc_degrees,
    ),
    ConfigurationValidator(
        parameters=("shape_border_label_end_margin",),
        validate=_validate_border_label_end_margin,
    ),
    ConfigurationValidator(
        parameters=("shape_hole_diameter",),
        validate=_validate_hole_diameter,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_hole_diameter",
            "shape_hole_position",
        ),
        validate=_validate_hole_position,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_hole_diameter",
            "shape_hole_edge_distance",
        ),
        validate=_validate_hole_edge_distance,
    ),
    ConfigurationValidator(
        parameters=("shape_loop_inner_diameter",),
        validate=_validate_loop_inner_diameter,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_loop_inner_diameter",
            "shape_loop_width",
        ),
        validate=_validate_loop_width,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_loop_inner_diameter",
            "shape_loop_position",
        ),
        validate=_validate_loop_position,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_loop_inner_diameter",
            "shape_loop_raise",
        ),
        validate=_validate_loop_raise,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_qr_payload",
            "shape_qr_mode",
            "shape_field",
            "shape_field_imported",
            "shape_qr_size",
            "shape_size",
            "shape_qr_alignment",
            "shape_qr_position",
            "shape_qr_raise",
            "shape_qr_dark_color",
            "shape_qr_light_color",
        ),
        validate=_validate_qr_configuration,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_artwork_offset_x",
            "shape_artwork_offset_y",
            "shape_artwork_scale",
            "shape_artwork_width",
            "shape_artwork_height",
            "shape_artwork_horizontal_align",
            "shape_artwork_vertical_align",
            "shape_geometry",
            "shape_artwork_fit_mode",
            "shape_artwork_boundary_policy",
            "shape_artwork_clip_region",
        ),
        validate=_validate_artwork_adjustments,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_perimeter_width",
            "shape_perimeter_fill_color",
            "shape_outer_ridge_inset",
            "shape_outer_ridge_width",
        ),
        validate=_validate_perimeter_configuration,
    ),
    ConfigurationValidator(
        parameters=("shape_geometry", "shape_width", "shape_height", "shape_corner_radius"),
        validate=_validate_rectangle_dimensions,
    ),
    ConfigurationValidator(
        parameters=(
            "shape_field",
            "shape_field_imported",
            "shape_field_layout",
            "shape_field_order",
            "shape_field_styles",
            "shape_field_artwork_fit",
            "shape_field_horizontal_align",
            "shape_field_vertical_align",
            "shape_name_tag_name_fraction",
            "shape_name_tag_max_glyph_height",
            "shape_name_tag_min_glyph_height",
            "shape_name_tag_layout",
            "shape_field_font_family",
            "shape_field_font_size",
            "shape_field_min_font_size",
            "shape_field_margin",
            "shape_field_gap",
            "shape_field_color",
            "shape_qr_mode",
            "shape_qr_payload",
            "shape_geometry",
            "shape_artwork_boundary_policy",
            "shape_artwork_scale",
            "shape_artwork_offset_x",
            "shape_artwork_offset_y",
        ),
        validate=_validate_contact_configuration,
    ),
    ConfigurationValidator(
        parameters=("shape_svg_cut_contour", "shape_svg_background_fills"),
        validate=_validate_svg_presentation,
    ),
    ConfigurationValidator(
        parameters=("shape_decoration_source", "shape_decoration_instances"),
        validate=_validate_decorations,
    ),
)


__all__ = [
    "VALIDATORS",
]
