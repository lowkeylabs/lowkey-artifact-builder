"""
Public artifact-build orchestration.

This module provides the application-level engine boundary for planning and
building a configured artifact.

Callers identify the artifact they want planned or built. The engine owns
build-plan creation, Variant selection, dependency-aware orchestration,
persistent-state-aware incremental execution, production of the requested
artifact, and publication of an accessible manufacturing result.

Callers do not construct BuildPlans or select an execution strategy.
"""

# File: src/lowkey_artifact_builder/engine/artifact_build.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import shutil
from pathlib import Path

from lowkey_artifact_builder.config import (
    get_resolver,
)
from lowkey_artifact_builder.config.artifact import (
    realization_product_filename,
    validate_flat_generated_paths,
    validate_preview_name,
)
from lowkey_artifact_builder.config.paths import artifact_product_path, flat_context
from lowkey_artifact_builder.model import (
    ProductRef,
    build_model_registry,
)

from .dependency_build import (
    execute_dependency_build,
)
from .events import (
    EventSink,
)
from .execution import (
    ExecutionPlan,
)
from .plan import (
    BuildPlan,
    BuildPlanError,
    create_build_plans,
)
from .product_resolver import (
    ProductResolver,
)

MANUFACTURING_PRODUCTS = ("svg", "3mf", "png", "oxs")
SHARING_PRODUCTS = ("preview", "palette")
DIAGNOSTIC_PRODUCTS = ("quality",)
BUILD_PRODUCTS = (*MANUFACTURING_PRODUCTS, *SHARING_PRODUCTS, *DIAGNOSTIC_PRODUCTS)


class ManufacturingProductUnavailable(BuildPlanError):
    """No declared manufacturing Product for the selected format and representation."""


# =========================================================
# Publication
# =========================================================


def _validate_publication_paths(plan: BuildPlan, *, product: str) -> None:
    """Validate flat Product publication without mutating the Artifact."""
    if product in DIAGNOSTIC_PRODUCTS:
        return
    validate_preview_name(plan.artifact_id, plan.realization_name, product, root=plan.project_root)
    if flat_context(plan.project_root) is not None:
        publications = [
            plan.artifact_dir / realization_product_filename(plan.realization_name, product)
        ]
        if product == "3mf" and plan.model_name == "shape" and plan.resolver("shape_svg_enabled"):
            publications.append(plan.artifact_dir / f"{plan.realization_name}.svg")
        validate_flat_generated_paths(
            plan.artifact_id, plan.artifact_dir, publications, root=plan.project_root
        )


def _publish_manufacturing_product(
    plan: BuildPlan,
    *,
    product: str = "svg",
) -> None:
    """
    Publish Realization-named manufacturing convenience files.

    Canonical Stage Products remain authoritative.

    For a 3MF request, publish the packaged Product when available.
    Preserve optional SHAPE SVG publication controlled by
    shape_svg_enabled.

    For an explicit SVG request, publish the canonical SHAPE Compose
    Product regardless of shape_svg_enabled. No Package Stage or
    packaged 3MF is required.

    Publication does not change Stage dependencies, fingerprints,
    or canonical Products. Disabling optional SVG publication does
    not delete an existing convenience file.
    """

    if product in DIAGNOSTIC_PRODUCTS:
        # Diagnostic Products have only their canonical Stage-owned home.
        return
    if product not in (*MANUFACTURING_PRODUCTS, *SHARING_PRODUCTS):
        raise ValueError(f"Unsupported published product: {product!r}.")

    _validate_publication_paths(plan, product=product)

    if product in {"svg", "png", "oxs", *SHARING_PRODUCTS} and plan.targets:
        target = plan.targets[0]
        selected = next(
            p
            for stage in plan.stages
            if stage.name == target.stage
            for p in stage.products
            if p.spec.name == target.product
        )
        shutil.copy2(
            selected.path,
            artifact_product_path(
                plan.project_root,
                plan.artifact_dir,
                Path(realization_product_filename(plan.realization_name, product)),
            ),
        )
        return

    if product == "png":
        # Complete realization rebuilds do not carry a single target.
        candidates = [
            p
            for stage in plan.stages
            for p in stage.products
            if p.spec.manufacturing_format == "png"
        ]
        if len(candidates) != 1:
            raise ManufacturingProductUnavailable("No unique PNG Product to publish.")
        shutil.copy2(
            candidates[0].path,
            artifact_product_path(
                plan.project_root, plan.artifact_dir, Path(f"{plan.realization_name}.png")
            ),
        )
        return

    if product == "3mf":
        package_stage = next(
            (stage for stage in plan.stages if stage.name == "package"),
            None,
        )

        if package_stage is None or not package_stage.products:
            return

        package_product = package_stage.products[0]

        if not package_product.path.is_file():
            return

        published_3mf = artifact_product_path(
            plan.project_root, plan.artifact_dir, Path(f"{plan.realization_name}.3mf")
        )

        try:
            shutil.copy2(
                package_product.path,
                published_3mf,
            )
        except OSError as exc:
            raise RuntimeError(
                f"Could not publish manufacturing Product "
                f"{package_product.path} to {published_3mf}: {exc}"
            ) from exc

    # SVG publication is currently SHAPE-specific.
    # Other Models retain their existing 3MF behavior.

    if plan.model_name != "shape":
        return

    # Explicit SVG requests always publish their selected Product.
    # During 3MF builds, SVG publication remains optional.

    if product == "3mf" and not plan.resolver("shape_svg_enabled"):
        return

    compose_stage = next(
        (stage for stage in plan.stages if stage.name == "compose"),
        None,
    )

    if compose_stage is None:
        raise RuntimeError(
            f"Cannot publish SVG for Shape Realization "
            f"{plan.realization_name!r}: "
            "Compose Stage is missing from the BuildPlan."
        )

    svg_product = next(
        (candidate for candidate in compose_stage.products if candidate.spec.name == "artifact"),
        None,
    )

    if svg_product is None:
        raise RuntimeError(
            f"Cannot publish SVG for Shape Realization "
            f"{plan.realization_name!r}: "
            "Compose Stage does not declare an artifact Product."
        )

    if not svg_product.path.is_file():
        raise RuntimeError(
            f"Cannot publish SVG for Shape Realization "
            f"{plan.realization_name!r}: "
            f"canonical Product is missing: {svg_product.path}"
        )

    published_svg = artifact_product_path(
        plan.project_root, plan.artifact_dir, Path(f"{plan.realization_name}.svg")
    )

    try:
        shutil.copy2(
            svg_product.path,
            published_svg,
        )
    except OSError as exc:
        raise RuntimeError(
            f"Could not publish manufacturing Product {svg_product.path} to {published_svg}: {exc}"
        ) from exc


# =========================================================
# Public interface
# =========================================================


def create_artifact_build_plans(
    artifact_id: str,
    *,
    model_name: str | None = None,
    variant_name: str | None = None,
    realization: str | None = None,
    all_variants: bool = False,
    product: str = "svg",
    project_root: Path | None = None,
) -> tuple[BuildPlan, ...]:
    """
    Construct manufacturing build plans for configured Artifact Realizations.

    The caller may explicitly request a SHAPE SVG or the established
    packaged 3MF. The default remains 3MF for compatibility.

    Product selection determines the terminal ProductRef. Generic planning
    owns the required Stage and Product dependency closure.
    """

    if product not in BUILD_PRODUCTS:
        raise ValueError(
            f"Unsupported build product: {product!r}. Expected svg, 3mf, png, oxs, preview, palette or quality."
        )

    if realization is not None and all_variants:
        raise ValueError(
            "realization and all_variants cannot be used together",
        )

    if variant_name is not None and all_variants:
        raise ValueError(
            "variant_name and all_variants cannot be used together",
        )

    root = project_root if project_root is not None else Path.cwd()

    selected_plans: tuple[BuildPlan, ...]

    if all_variants:
        resolver = get_resolver(
            artifact_id,
            project_root=root,
        )

        resolved_model_name = model_name
        if resolved_model_name is None:
            resolved_model_name = resolver("model")

        if not isinstance(
            resolved_model_name,
            str,
        ):
            raise ValueError("Artifact model must resolve to a string.")

        registry = build_model_registry()
        model = registry.get_model(
            resolved_model_name,
        )

        selected: list[BuildPlan] = []

        for variant in model.variants:
            selected.extend(
                create_build_plans(
                    artifact_id,
                    model_name=resolved_model_name,
                    variant_name=variant.name,
                    project_root=root,
                )
            )

        selected_plans = tuple(selected)

    elif realization is not None:
        selected_plans = create_build_plans(
            artifact_id,
            model_name=model_name,
            realization=realization,
            project_root=root,
        )

    else:
        resolved_model_name = model_name

        if resolved_model_name is None:
            resolver = get_resolver(
                artifact_id,
                project_root=root,
            )

            resolved_model = resolver("model")

            if not isinstance(
                resolved_model,
                str,
            ):
                raise ValueError("Artifact model must resolve to a string.")

            resolved_model_name = resolved_model

        selected_plans = create_build_plans(
            artifact_id,
            model_name=resolved_model_name,
            variant_name=variant_name or "default",
            project_root=root,
        )

    manufacturing_plans: list[BuildPlan] = []

    for selected_plan in selected_plans:
        model = build_model_registry().get_model(selected_plan.model_name)
        representation = (
            selected_plan.resolver("artwork_representation") if model.name == "artwork" else None
        )
        variant = selected_plan.resolver("variant")
        candidates = [
            (stage, spec)
            for stage in model.stages
            for spec in stage.products
            if (
                (product in DIAGNOSTIC_PRODUCTS and spec.diagnostic_selector == product)
                or (product in SHARING_PRODUCTS and spec.publication_selector == product)
                or (product in MANUFACTURING_PRODUCTS and spec.manufacturing_format == product)
            )
            and (
                spec.manufacturing_representation is None
                or spec.manufacturing_representation == representation
            )
            and (
                not spec.manufacturing_variants
                or variant in spec.manufacturing_variants
                or variant in tuple(f"{model.name}.{v}" for v in spec.manufacturing_variants)
            )
        ]
        specific = [(stage, spec) for stage, spec in candidates if spec.manufacturing_variants]
        candidates = specific or candidates
        if not candidates:
            raise ManufacturingProductUnavailable(
                f"No unique applicable {product} manufacturing Product for "
                f"{selected_plan.realization_name!r} (representation: {representation}). "
                "Select a compatible representation or manufacturing format."
            )
        if len(candidates) != 1:
            raise BuildPlanError(
                f"No unique applicable {product} manufacturing Product for "
                f"{selected_plan.realization_name!r} (representation: {representation}). "
                "Select a compatible representation or manufacturing format."
            )
        stage, spec = candidates[0]
        stage_name = stage.name
        registry = build_model_registry()
        for dependency in selected_plan.planned_product_dependencies:
            ref = dependency.product_ref
            producer = registry.get_model(ref.model)
            for producer_stage in producer.stages:
                if producer_stage.name != ref.stage:
                    continue
                for producer_product in producer_stage.products:
                    if (
                        producer_product.name == ref.product
                        and producer_product.manufacturing_representation
                        in spec.incompatible_dependency_representations
                    ):
                        raise BuildPlanError(
                            f"Realization {selected_plan.realization_name!r} cannot produce "
                            f"{product} using {producer_product.manufacturing_representation} "
                            "Artwork. Select a compatible representation or request SVG."
                        )

        target = ProductRef(
            artifact=selected_plan.artifact_id,
            model=selected_plan.model_name,
            realization=selected_plan.realization_name,
            stage=stage_name,
            product=spec.name,
        )

        manufacturing_plans.extend(
            create_build_plans(
                artifact_id,
                model_name=selected_plan.model_name,
                realization=selected_plan.realization_name,
                targets=(target,),
                project_root=root,
            )
        )

    return tuple(manufacturing_plans)


def execute_artifact_build(
    artifact_id: str,
    *,
    model_name: str | None = None,
    variant_name: str | None = None,
    realization: str | None = None,
    all_variants: bool = False,
    product: str = "svg",
    project_root: Path | None = None,
    event_sink: EventSink | None = None,
) -> tuple[ExecutionPlan, ...]:
    """
    Build and publish selected manufacturing Products for an Artifact.

    The default manufacturing Product remains the packaged 3MF.

    An explicit SVG request targets the canonical SHAPE Compose
    Product without requiring SHAPE Extrude or Package.

    Build-plan selection is shared with non-executing callers such
    as dry-run. Each selected BuildPlan is executed through
    dependency-aware orchestration.

    After successful execution, publish the selected manufacturing
    Product using its Realization-qualified convenience filename.

    Existing 3MF publication and optional SVG publication behavior
    remain compatible with previous callers.

    Return the execution plan produced for each selected build plan
    in planning order.
    """

    plans = create_artifact_build_plans(
        artifact_id,
        model_name=model_name,
        variant_name=variant_name,
        realization=realization,
        all_variants=all_variants,
        product=product,
        project_root=project_root,
    )

    execution_plans: list[ExecutionPlan] = []

    for plan in plans:
        _validate_publication_paths(plan, product=product)
        execution_plan = execute_dependency_build(
            plan,
            event_sink=event_sink,
        )

        _publish_manufacturing_product(
            plan,
            product=product,
        )

        execution_plans.append(
            execution_plan,
        )

    return tuple(
        execution_plans,
    )


def rebuild_artifact(
    artifact_id: str,
    *,
    realization: str,
    project_root: Path | None = None,
    event_sink: EventSink | None = None,
) -> tuple[ExecutionPlan, ...]:
    """
    Rebuild one selected Artifact Realization.

    The selected Realization's generated products are removed before
    dependency-aware execution. Generated products belonging to sibling
    Realizations are preserved.

    After successful execution, any current canonical package Product is
    published as the Realization-named convenience 3MF.
    """

    root = project_root if project_root is not None else Path.cwd()

    plans = create_artifact_build_plans(
        artifact_id,
        realization=realization,
        project_root=root,
    )

    product_resolver = ProductResolver(
        project_root=root,
    )

    def rebuild_product(plan: BuildPlan) -> str:
        if any(
            p.spec.manufacturing_format == "png" for stage in plan.stages for p in stage.products
        ):
            return "png"
        return "svg"

    for plan in plans:
        _validate_publication_paths(plan, product=rebuild_product(plan))
        realization_dir = product_resolver.realization_dir(
            artifact=plan.artifact_id,
            model=plan.model_name,
            realization=plan.realization_name,
        )

        if flat_context(root) is not None:
            validate_flat_generated_paths(
                plan.artifact_id, plan.artifact_dir, [realization_dir], root=root
            )
        if realization_dir.exists():
            shutil.rmtree(
                realization_dir,
            )

    execution_plans: list[ExecutionPlan] = []

    for plan in plans:
        execution_plan = execute_dependency_build(
            plan,
            event_sink=event_sink,
        )

        _publish_manufacturing_product(plan, product=rebuild_product(plan))

        execution_plans.append(
            execution_plan,
        )

    return tuple(
        execution_plans,
    )


__all__ = [
    "create_artifact_build_plans",
    "execute_artifact_build",
    "rebuild_artifact",
]
