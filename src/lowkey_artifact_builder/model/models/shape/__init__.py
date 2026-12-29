"""
Shape model definition.

The shape model defines parameterized geometric bodies that may consume
registered Artwork geometry.

The current declaration establishes registered structural Shape production,
registered composition, canonical SVG generation, physical dimensionalization,
optional outer- and inner-ridge policy, physical-component discovery, and
final artifact packaging.
"""

# File: src/lowkey_artifact_builder/model/models/shape/__init__.py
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
    VariantSpec,
)

from .stages import register_stage_implementations

# =========================================================
# Model definition
# =========================================================


MODEL = ModelSpec(
    name="shape",
    title="Shape",
    description=("Parameterized geometric body that may consume registered Artwork geometry."),
    parameter_reference={
        "shape_decoration_instances": (
            "Named tables: size (mm), x/y (mm from center), rotation (degrees), color (optional).",
            "Example: shape_decoration_instances = { left = { size = 10, x = -20 } }",
        ),
        "shape_field": (
            "Identity: formatted_name, family_name, given_name, additional_name (strings).",
            "Identity: honorific_prefix, honorific_suffix, preferred_name (strings).",
            "Organization: organization (array of strings), title, role (strings).",
            "Address: address (array of seven-part ADR arrays).",
            "Telephone: telephone, mobile, fax (arrays of strings).",
            "Electronic: email, website (arrays of strings).",
            "Social: social (array of strings).",
            "Custom: custom (array of strings).",
            "Media metadata: logo, photograph (URI strings; no automatic retrieval).",
            'Example: shape_field = { formatted_name = "Jane Example", telephone = [] }',
        ),
        "shape_artwork_width": (
            "Exact fitted Artwork width in mm; zero means automatic. Excludes height.",
        ),
        "shape_artwork_height": (
            "Exact fitted Artwork height in mm; zero means automatic. Excludes width.",
        ),
        "shape_artwork_horizontal_align": (
            "Rectangular placement: left, center, right; default center.",
        ),
        "shape_artwork_vertical_align": (
            "Rectangular placement: top, middle, bottom; default middle.",
        ),
        "shape_field_order": (
            "Empty retains the default sequence; nonempty selects and orders visible fields.",
            'Example: shape_field_order = ["identity", "title", "organization"]',
        ),
        "shape_field_styles": (
            "Per display field: positive size_scale multiplier; normal or bold weight.",
            "Example: shape_field_styles = { organization = { size_scale = 1.3, "
            'weight = "bold" } }',
        ),
        "shape_field_horizontal_align": (
            "Independent contact block: left, center, right; default left.",
        ),
        "shape_field_vertical_align": (
            "Independent contact block: top, middle, bottom; default top.",
        ),
        "shape_field_artwork_fit": (
            "independent or matched-height; matched height requires Artwork and visible contact.",
        ),
        "shape_field_imported": (
            "Populated by artifact config --vcard; authored shape_field keys take precedence.",
        ),
    },
    variants=(
        VariantSpec(
            name="ornament",
            description=("Shape with an enabled outer ridge suitable for an ornament."),
            parameters={
                "shape_outer_ridge_width": 1.5,
                "shape_size": 76,
            },
        ),
        VariantSpec(
            name="coaster",
            description=("Shape with an enabled outer ridge suitable for an ornament."),
            parameters={
                "shape_size": 89,
            },
        ),
        VariantSpec(
            name="coin",
            description="Decoration-only SVG for one face of a pre-cut circular coin blank.",
            parameters={
                "shape_geometry": "circle",
                "shape_size": 89,
                "shape_svg_cut_contour": False,
                "shape_svg_background_fills": False,
            },
        ),
        VariantSpec(
            name="business_card",
            description="Decoration-only SVG for a pre-cut rectangular business card.",
            parameters={
                "shape_geometry": "rectangle",
                "shape_width": 86.36,
                "shape_height": 53.34,
                "shape_corner_radius": 3.0,
                "shape_svg_cut_contour": False,
                "shape_svg_background_fills": False,
                "shape_field_layout": "contact",
                "shape_qr_mode": "vcard",
                "shape_qr_alignment": "outer-aligned",
                "shape_qr_position": 90.0,
            },
        ),
        VariantSpec(
            name="name_tag",
            description="Decoration-only SVG with a prominent preferred name and contact fields.",
            parameters={
                "shape_geometry": "rectangle",
                "shape_width": 86.36,
                "shape_height": 53.34,
                "shape_corner_radius": 3.0,
                "shape_svg_cut_contour": False,
                "shape_svg_background_fills": False,
                "shape_field_layout": "name_tag",
                "shape_qr_mode": "custom",
                "shape_qr_payload": "",
            },
        ),
        VariantSpec(
            name="inlaid",
            description=("Shape using full-depth inlaid physical component dimensionalization."),
            parameters={
                "shape_raise_style": "inlaid",
            },
        ),
    ),
    stages=(
        StageSpec(
            id=10,
            name="structure",
            description=("Produce registered structural Shape geometry."),
            parameters=(
                "shape_geometry",
                "shape_sides",
                "shape_rotation",
                "shape_width",
                "shape_height",
                "shape_corner_radius",
            ),
            products=(
                ProductSpec(
                    name="structure",
                    path="structure.svg",
                    description=("Registered structural Shape geometry."),
                ),
            ),
        ),
        StageSpec(
            id=20,
            name="compose",
            description=("Compose registered structural Shape and Artwork geometry."),
            dependencies=("structure",),
            inputs=(
                InputSpec(
                    name="decoration_source",
                    parameter="shape_decoration_source",
                    path="decoration-source.svg",
                    description="One reusable authored SVG motif.",
                    optional=True,
                    realization_scoped=True,
                ),
            ),
            product_dependencies=(
                ProductDependencySpec(
                    name="hybrid_svg", model="artwork", stage="hybrid_source", product="svg"
                ),
                ProductDependencySpec(
                    name="raster_svg", model="artwork", stage="raster_source", product="svg"
                ),
                ProductDependencySpec(
                    name="vector_svg", model="artwork", stage="vector", product="svg"
                ),
                ProductDependencySpec(
                    model="artwork",
                    stage="vector",
                    product="manifest",
                ),
                ProductDependencySpec(
                    name="raster_artwork",
                    model="artwork",
                    stage="raster_source",
                    product="artifact",
                ),
                ProductDependencySpec(
                    name="raster_metadata",
                    model="artwork",
                    stage="raster_source",
                    product="metadata",
                ),
            ),
            parameters=(
                "shape_size",
                "shape_width",
                "shape_height",
                "shape_outer_ridge_width",
                "shape_outer_ridge_inset",
                "shape_perimeter_width",
                "shape_perimeter_fill_color",
                "shape_svg_cut_contour",
                "shape_svg_background_fills",
                "shape_outer_ridge_style",
                "shape_inner_ridge_width",
                "shape_inner_to_outer_ridge_dist",
                "shape_border_label_width",
                "shape_border_label_max_glyph_height",
                "shape_border_label_arc_degrees",
                "shape_border_label_end_margin",
                "shape_border_label_font_family",
                "shape_border_label_font_weight",
                "shape_border_label_font_style",
                "shape_top_border_label_text",
                "shape_bottom_border_label_text",
                "shape_top_border_label_font_family",
                "shape_top_border_label_font_weight",
                "shape_top_border_label_font_style",
                "shape_bottom_border_label_font_family",
                "shape_bottom_border_label_font_weight",
                "shape_bottom_border_label_font_style",
                "shape_top_border_label_arc_degrees",
                "shape_bottom_border_label_arc_degrees",
                "shape_decoration_instances",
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
                "shape_qr_size",
                "shape_qr_alignment",
                "shape_qr_position",
                "shape_artwork_offset_x",
                "shape_artwork_offset_y",
                "shape_artwork_scale",
                "shape_artwork_width",
                "shape_artwork_height",
                "shape_artwork_horizontal_align",
                "shape_artwork_vertical_align",
                "shape_artwork_fit_mode",
                "shape_artwork_boundary_policy",
                "shape_artwork_clip_region",
            ),
            products=(
                ProductSpec(
                    name="composition",
                    path="composition.svg",
                    description=("Registered composed Shape geometry."),
                ),
                ProductSpec(
                    name="manifest",
                    path="products.json",
                    description=("Manifest describing persistent registered Shape composition."),
                ),
                ProductSpec(
                    name="artifact",
                    path="artifact.svg",
                    manufacturing_format="svg",
                    description=(
                        "Canonical physically dimensioned SVG representation "
                        "of the composed Shape, excluding the solid base."
                    ),
                ),
            ),
        ),
        StageSpec(
            id=30,
            name="extrude",
            description=(
                "Dimensionalize registered Shape geometry and produce "
                "independently printable physical components."
            ),
            dependencies=("compose",),
            parameters=(
                "shape_size",
                "shape_base_raise",
                "shape_raise_style",
                "shape_outer_ridge_raise",
                "shape_outer_ridge_style",
                "shape_inner_ridge_raise",
                "shape_top_border_label_raise",
                "shape_bottom_border_label_raise",
                "shape_artwork_raise",
                "shape_artwork_fill_raise",
                "shape_hole_diameter",
                "shape_hole_position",
                "shape_hole_edge_distance",
                "shape_loop_inner_diameter",
                "shape_loop_width",
                "shape_loop_position",
                "shape_loop_raise",
                "shape_qr_raise",
            ),
            products=(
                ProductSpec(
                    name="manifest",
                    path="products.json",
                    description=(
                        "Manifest describing independently printable physical Shape components."
                    ),
                ),
            ),
        ),
        StageSpec(
            id=40,
            name="package",
            description=(
                "Assign physical colors and package physical Shape components "
                "into the final artifact."
            ),
            dependencies=("extrude",),
            parameters=(
                "printer_colors",
                "shape_raise_style",
                "shape_base_color",
                "shape_outer_ridge_color",
                "shape_inner_ridge_color",
                "shape_top_border_label_color",
                "shape_bottom_border_label_color",
                "shape_artwork_fill_color",
                "shape_loop_color",
                "shape_qr_dark_color",
                "shape_qr_light_color",
            ),
            products=(
                ProductSpec(
                    name="artifact",
                    path="artifact.3mf",
                    manufacturing_format="3mf",
                    incompatible_dependency_representations=("raster", "hybrid"),
                    description=("Complete reusable packaged Shape Product."),
                ),
            ),
        ),
    ),
)


# =========================================================
# Registration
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


__all__ = [
    "register_models",
    "register_stage_implementations",
]
