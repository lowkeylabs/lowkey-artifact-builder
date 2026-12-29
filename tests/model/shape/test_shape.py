"""Tests for the shape model."""
# File: tests/model/shape/test_shape.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from lowkey_artifact_builder.model import (
    build_model_registry,
)
from lowkey_artifact_builder.model.models.shape import MODEL

# =========================================================
# Helpers
# =========================================================


def _compose_stage():
    """Return the Shape stage that composes registered geometry."""

    return next(stage for stage in MODEL.stages if stage.name == "compose")


def _structure_stage():
    """Return the Shape stage that produces structural geometry."""

    return next(stage for stage in MODEL.stages if stage.name == "structure")


def _extrude_stage():
    """Return the Shape stage that dimensionalizes registered geometry."""

    return next(stage for stage in MODEL.stages if stage.name == "extrude")


def _package_stage():
    """Return the Shape stage that packages physical components."""

    return next(stage for stage in MODEL.stages if stage.name == "package")


# =========================================================
# Model identity
# =========================================================


def test_shape_model_identity() -> None:
    """The shape model has the expected identity."""

    assert MODEL.name == "shape"
    assert MODEL.title == "Shape"


def test_shape_model_is_discovered() -> None:
    """The shape model participates in normal model discovery."""

    registry = build_model_registry()

    names = [model.name for model in registry.all_models()]

    assert "shape" in names


# =========================================================
# Registered composition
# =========================================================


def test_shape_declares_registered_composition_stage() -> None:
    """
    Shape declares a stage for composing registered Shape geometry.
    """

    compose_stage = _compose_stage()

    assert compose_stage.name == "compose"


def test_shape_compose_declares_registered_artwork_dependency() -> None:
    """
    Shape composition declares reusable Artwork product dependencies.

    Vector Artwork is consumed through its registered manifest, while
    source-preserving raster Artwork is consumed through its source artifact
    and associated metadata.

    Dependencies identify products by logical model, stage, and product
    identity without embedding artifact identity, realization identity,
    or generated filesystem paths.
    """

    compose_stage = _compose_stage()

    dependencies = {
        (
            dependency.model,
            dependency.stage,
            dependency.product,
            dependency.name,
        )
        for dependency in compose_stage.product_dependencies
    }

    assert dependencies == {
        ("artwork", "vector", "manifest", None),
        ("artwork", "hybrid_source", "svg", "hybrid_svg"),
        ("artwork", "vector", "svg", "vector_svg"),
        ("artwork", "raster_source", "svg", "raster_svg"),
        ("artwork", "raster_source", "artifact", "raster_artwork"),
        ("artwork", "raster_source", "metadata", "raster_metadata"),
    }


def test_shape_artwork_dependency_belongs_only_to_compose() -> None:
    """
    Registered Artwork enters Shape exclusively through composition.

    Structural Shape generation remains independent of Artwork, while
    extrusion and packaging consume the resulting Shape-local dependency
    closure rather than declaring their own Artwork dependencies.

    Compose owns vector manifest dependencies and both source-preserving
    raster dependencies: artifact and metadata.
    """

    dependencies_by_stage = {stage.name: stage.product_dependencies for stage in MODEL.stages}

    assert dependencies_by_stage["structure"] == ()
    assert dependencies_by_stage["extrude"] == ()
    assert dependencies_by_stage["package"] == ()

    compose_dependencies = dependencies_by_stage["compose"]

    assert {
        (
            dependency.model,
            dependency.stage,
            dependency.product,
        )
        for dependency in compose_dependencies
    } == {
        ("artwork", "vector", "manifest"),
        ("artwork", "hybrid_source", "svg"),
        ("artwork", "vector", "svg"),
        ("artwork", "raster_source", "svg"),
        ("artwork", "raster_source", "artifact"),
        ("artwork", "raster_source", "metadata"),
    }


# =========================================================
# Structural Shape declaration
# =========================================================


def test_shape_declares_structural_stage() -> None:
    """
    Shape declares an independently executable structural stage.

    Structural Shape production has no prerequisite stage or registered
    Artwork dependency.
    """

    structure_stage = _structure_stage()

    assert structure_stage.dependencies == ()
    assert structure_stage.product_dependencies == ()


def test_shape_structure_consumes_registered_geometry_parameters() -> None:
    """
    Structural production consumes all policy that can alter registered
    Shape geometry.

    Polygon side count and rotation participate here because they alter
    polygon structural geometry. Physical X/Y size and Z dimensions remain
    downstream physical policy.
    """

    structure_stage = _structure_stage()

    assert structure_stage.parameters == (
        "shape_geometry",
        "shape_sides",
        "shape_rotation",
        "shape_width",
        "shape_height",
        "shape_corner_radius",
    )


def test_shape_structure_produces_persistent_structure() -> None:
    """
    Structural production declares one independently verifiable product.

    The product participates in the normal resumable-build and canonical
    product-resolution contracts.
    """

    structure_stage = _structure_stage()

    assert tuple(product.name for product in structure_stage.products) == ("structure",)


def test_shape_structure_has_canonical_relative_product_path() -> None:
    """
    Registered Shape structural geometry has a model-declared relative
    vector-product path.

    The structure stage persists registered two-dimensional geometry rather
    than dimensionalized manufacturing geometry or a packaged 3MF.

    Generated filesystem placement remains the responsibility of planning
    and product resolution rather than artifact configuration.
    """

    structure_stage = _structure_stage()

    product = next(product for product in structure_stage.products if product.name == "structure")

    assert product.path == "structure.svg"


# =========================================================
# Registered composition boundary
# =========================================================


def test_shape_compose_depends_on_structure_stage() -> None:
    """
    Shape composition follows registered structural production.

    Products from the Shape-local structure stage participate in the normal
    model-local stage dependency closure rather than the external product
    dependency mechanism.
    """

    compose_stage = _compose_stage()

    assert compose_stage.dependencies == ("structure",)


def test_shape_compose_produces_persistent_registered_composition() -> None:
    """
    Shape composition declares persistent registered-composition products.

    Registered Shape geometry remains available as composition.svg while a
    manifest provides the persistent contract through which downstream stages
    discover composition membership without scanning the stage directory.

    Compose also produces a manufacturing-ready two-dimensional SVG artifact.
    """

    compose_stage = _compose_stage()

    assert tuple(product.name for product in compose_stage.products) == (
        "composition",
        "manifest",
        "artifact",
    )


def test_shape_compose_products_have_canonical_relative_paths() -> None:
    """
    Shape composition products use canonical stage-local relative paths.

    The registered composition and its manifest remain available for downstream
    dimensionalization. The SVG artifact provides a separate two-dimensional
    manufacturing product.

    Generated filesystem placement remains the responsibility of planning
    and product resolution rather than the Shape model definition.
    """

    compose_stage = _compose_stage()

    paths = {product.name: product.path for product in compose_stage.products}

    assert paths == {
        "composition": "composition.svg",
        "manifest": "products.json",
        "artifact": "artifact.svg",
    }


def test_shape_compose_consumes_structural_partition_parameters() -> None:
    """
    Registered composition owns the complete relative structural partition.

    Outer- and inner-ridge widths and spacing are physical Shape policies
    expressed in registered space relative to shape_size. Border Label text,
    font, fitting, border, and path parameters likewise determine registered
    composition geometry.

    Top and Bottom Border Labels independently support font-family and
    arc-span overrides, inheriting effective shared values when omitted.

    Artwork offsets and scale adjust incorporated Artwork placement after
    automatic fitting and therefore belong to registered composition.

    Ridge, Border Label, and Artwork raises remain physical Z dimensions
    and therefore do not belong to registered composition.
    """

    compose_stage = _compose_stage()

    expected_parameters = {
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
        "shape_top_border_label_text",
        "shape_bottom_border_label_text",
        "shape_top_border_label_font_family",
        "shape_bottom_border_label_font_family",
        "shape_top_border_label_arc_degrees",
        "shape_bottom_border_label_arc_degrees",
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
        "shape_border_label_font_weight",
        "shape_border_label_font_style",
        "shape_top_border_label_font_weight",
        "shape_top_border_label_font_style",
        "shape_bottom_border_label_font_weight",
        "shape_bottom_border_label_font_style",
    }

    assert len(compose_stage.parameters) == len(expected_parameters)
    assert set(compose_stage.parameters) == expected_parameters


# =========================================================
# Physical dimensionalization boundary
# =========================================================


def test_shape_declares_extrude_stage_after_registered_composition() -> None:
    """
    Shape declares physical extrusion downstream of registered composition.

    Numeric stage IDs establish deterministic presentation order rather than
    semantic identity or dependency.
    """

    structure_stage = _structure_stage()
    compose_stage = _compose_stage()
    extrude_stage = _extrude_stage()

    assert structure_stage.id < compose_stage.id < extrude_stage.id


def test_shape_extrude_depends_on_compose_stage() -> None:
    """
    Shape extrusion follows registered composition.

    The composed Shape product belongs to the same model-local stage closure
    and therefore does not require an external product dependency binding.
    """

    extrude_stage = _extrude_stage()

    assert extrude_stage.dependencies == ("compose",)
    assert extrude_stage.product_dependencies == ()


def test_shape_extrude_consumes_physical_dimensionalization_parameters() -> None:
    """
    Shape extrusion owns the complete physical dimensionalization partition.

    Raise style selects the Shape-owned physical Z dimensionalization policy.
    Physical dimensions that affect dimensionalized Shape geometry belong here.
    Outer- and inner-ridge raises control their raised-style physical Z
    dimensions. Top and Bottom Border Label raises independently control their
    raised-style physical Z dimensions. Artwork-fill participation and
    raised-style height are controlled by shape_artwork_fill_raise.

    Shape Hole is likewise physical manufacturing geometry. Its diameter,
    cardinal position, and edge distance therefore belong to Extrude rather
    than registered composition or packaging.

    Shape Loop is additive physical manufacturing geometry. Its participation,
    radial width, cardinal position, and raised-style physical height therefore
    belong to Extrude rather than registered composition or packaging.

    Physical color policy does not participate in extrusion.
    """

    extrude_stage = _extrude_stage()

    assert extrude_stage.parameters == (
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
    )


def test_shape_extrude_produces_physical_component_manifest() -> None:
    """
    Shape extrusion declares one persistent manifest describing its physical
    manufacturing components.

    Component membership varies with Shape structure. A no-ridge Shape has
    only a base component, while a Shape with a ridge has distinct base and
    ridge component geometry. The manifest provides the stable declared
    product through which downstream packaging discovers those components.
    """

    extrude_stage = _extrude_stage()

    assert tuple(product.name for product in extrude_stage.products) == ("manifest",)

    product = extrude_stage.products[0]

    assert product.path == "products.json"


def test_shape_extrude_does_not_produce_final_artifact() -> None:
    """
    Shape extrusion does not own final artifact packaging.

    Physical component production and final 3MF assembly are separate stage
    responsibilities.
    """

    extrude_stage = _extrude_stage()

    assert all(product.name != "artifact" for product in extrude_stage.products)

    assert all(product.path != "artifact.3mf" for product in extrude_stage.products)


# =========================================================
# Packaging boundary
# =========================================================


def test_shape_declares_package_stage_after_extrusion() -> None:
    """
    Shape declares packaging downstream of physical extrusion.

    Numeric stage IDs preserve deterministic presentation order while the
    explicit dependency establishes the semantic prerequisite.
    """

    extrude_stage = _extrude_stage()
    package_stage = _package_stage()

    assert extrude_stage.id < package_stage.id


def test_shape_package_depends_on_extrude_stage() -> None:
    """
    Shape packaging follows production of physical manufacturing geometry.

    The extrusion products belong to the same model-local stage closure.
    """

    package_stage = _package_stage()

    assert package_stage.dependencies == ("extrude",)
    assert package_stage.product_dependencies == ()


def test_shape_extrude_does_not_consume_physical_color_parameters() -> None:
    """
    Physical color assignment is not material to Shape extrusion.

    Changing Shape-owned physical colors or incorporated Artwork printer
    assignments must not invalidate otherwise unchanged extruded geometry.
    """

    extrude_stage = _extrude_stage()

    assert "printer_colors" not in extrude_stage.parameters
    assert "shape_base_color" not in extrude_stage.parameters
    assert "shape_outer_ridge_color" not in extrude_stage.parameters
    assert "shape_inner_ridge_color" not in extrude_stage.parameters
    assert "shape_artwork_fill_color" not in extrude_stage.parameters
    assert "shape_loop_color" not in extrude_stage.parameters


def test_shape_package_consumes_only_packaging_parameters() -> None:
    """
    Shape packaging owns physical color assignment and persistent Shape metadata.

    printer_colors resolves incorporated Artwork Artifact-color identities.
    Shape-owned colors are physical packaging policy rather than geometry or
    component-participation policy.

    Raise style is also consumed by Package so the packaged Shape Product can
    persist the Shape-level compatibility metadata required by downstream
    consumers without reopening source configuration.
    """

    package_stage = _package_stage()

    assert package_stage.parameters == (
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
    )


def test_shape_package_produces_complete_reusable_artifact() -> None:
    """
    Shape packaging produces one complete reusable packaged Shape Product.

    The packaged 3MF carries physical component geometry, semantic component
    identity, resolved physical colors, and persistent Shape-level compatibility
    metadata required by downstream consumers. No companion Package Product is
    required to consume the packaged Shape.
    """

    package_stage = _package_stage()

    assert tuple(product.name for product in package_stage.products) == ("artifact",)

    artifact = package_stage.products[0]

    assert artifact.path == "artifact.3mf"


def test_shape_final_artifact_has_single_package_producer() -> None:
    """
    The canonical final Shape artifact has exactly one producer.

    artifact.3mf belongs exclusively to the package stage rather than to
    structural, composition, or extrusion production.
    """

    producers = tuple(
        stage.name
        for stage in MODEL.stages
        for product in stage.products
        if product.path == "artifact.3mf"
    )

    assert producers == ("package",)
