"""
Artifact build planning.

This module converts configured artifact realizations, declarative model
definitions, and optional requested products into concrete BuildPlan
instances.

Planning resolves realization configuration and filesystem locations but
does not modify filesystem products or materialize external inputs.

When products are explicitly requested, planning constructs a
Realization Graph and materializes only the stages required by those
products and their transitive dependencies.

When no products are explicitly requested, all participating model
stages are planned. This preserves the normal complete-artifact build
behavior.

The realization-specific Resolver created during planning is retained by
the BuildPlan and is the authoritative configuration source throughout
execution.
"""
# File: src/lowkey_artifact_builder/engine/plan.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from pathlib import Path

from lowkey_artifact_builder.config import (
    ConfigError,
    Resolver,
    get_product_dependency_binding,
    get_realization_names,
    get_resolver,
    has_product_dependency_binding,
    load_artifact_config,
)
from lowkey_artifact_builder.config.paths import artifact_product_path, artifact_source_path
from lowkey_artifact_builder.engine.catalog import (
    build_product_catalog,
)
from lowkey_artifact_builder.engine.graph import (
    build_defined_graph,
)
from lowkey_artifact_builder.engine.product_resolver import (
    ProductResolver,
)
from lowkey_artifact_builder.engine.realization_graph import (
    RealizationGraphError,
    build_realization_graph,
)
from lowkey_artifact_builder.engine.specs import (
    BuildPlan,
    PlannedInput,
    PlannedProduct,
    PlannedProductDependency,
    PlannedStage,
)
from lowkey_artifact_builder.model import (
    ModelNotFoundError,
    ModelSpec,
    ProductDependencyBinding,
    ProductDependencySpec,
    ProductRef,
    StageSpec,
    build_model_registry,
)

# =========================================================
# Errors
# =========================================================


class BuildPlanError(RuntimeError):
    """
    Raised when an artifact build plan cannot be constructed.
    """


# =========================================================
# Public interface
# =========================================================


def _resolve_variant_realization(
    artifact_id: str,
    *,
    model_name: str | None,
    variant_name: str,
    project_root: Path,
) -> str:
    """
    Resolve one Variant selection to its Artifact Realization.

    Variant identifies reusable Model configuration. Realization identifies
    that Variant's application to one Artifact.

    Artifact configuration owns the realization catalog, including synthesized
    default realizations. Planning therefore discovers realizations through
    configuration and selects the one whose resolved Model and local Variant
    match the requested Variant.
    """

    matches: list[str] = []

    for realization_name in get_realization_names(
        artifact_id,
        project_root=project_root,
    ):
        resolver = get_resolver(
            artifact_id,
            realization=realization_name,
            project_root=project_root,
        )

        resolved_model = resolver("model")
        resolved_variant = resolver("variant")

        if model_name is not None and resolved_model != model_name:
            continue

        if resolved_variant != variant_name:
            continue

        matches.append(
            realization_name,
        )

    if not matches:
        qualified_variant = (
            f"{model_name}.{variant_name}" if model_name is not None else variant_name
        )

        raise BuildPlanError(f"No artifact realization applies Variant {qualified_variant!r}.")

    if len(matches) > 1:
        qualified_variant = (
            f"{model_name}.{variant_name}" if model_name is not None else variant_name
        )

        names = ", ".join(repr(name) for name in matches)

        raise BuildPlanError(
            f"Variant {qualified_variant!r} is applied by multiple artifact realizations: {names}."
        )

    return matches[0]


def create_build_plan(
    artifact_id: str,
    *,
    model_name: str | None = None,
    variant_name: str | None = None,
    realization: str | None = None,
    targets: tuple[ProductRef, ...] | None = None,
    project_root: Path | None = None,
) -> BuildPlan:
    """
    Construct the build plan for one configured Artifact Realization.

    Variant and Realization are distinct coordinates.

    When targets are supplied, only stages required to produce those
    products and their transitive dependencies are planned.

    Product dependencies are first resolved to concrete producer
    Realizations. Alternative Artwork dependencies are then selected
    according to the producer's effective Artwork configuration.

    Only selected dependencies participate in the resulting BuildPlan,
    producer execution, and consumer fingerprinting.
    """

    if targets == ():
        raise BuildPlanError("Targeted build requires at least one product.")

    if variant_name is not None and realization is not None:
        raise BuildPlanError("variant_name and realization cannot be used together")

    root = project_root if project_root is not None else Path.cwd()

    if realization is None:
        if model_name is None:
            artifact_resolver = get_resolver(
                artifact_id,
                project_root=root,
            )

            resolved_model_name = artifact_resolver("model")

            if not isinstance(resolved_model_name, str):
                raise BuildPlanError("Artifact model must resolve to a string.")

            model_name = resolved_model_name

        if variant_name is None:
            variant_name = "default"

        realization = _resolve_variant_realization(
            artifact_id,
            model_name=model_name,
            variant_name=variant_name,
            project_root=root,
        )

    resolver = get_resolver(
        artifact_id,
        model=model_name,
        realization=realization,
        project_root=root,
    )

    resolved_model_name = resolver("model")

    if not isinstance(resolved_model_name, str):
        raise BuildPlanError("Artifact model must resolve to a string.")

    realization_name = resolver("realization")

    if not isinstance(realization_name, str):
        raise BuildPlanError("Artifact realization must resolve to a string.")

    registry = build_model_registry()

    try:
        model = registry.get_model(
            resolved_model_name,
        )
    except ModelNotFoundError as exc:
        raise BuildPlanError(f"unknown model {resolved_model_name!r}") from exc

    if not model.implicit_realizations and realization_name not in get_realization_names(
        artifact_id, project_root=root
    ):
        raise BuildPlanError(
            f"Realization {realization_name!r} must be explicitly configured "
            f"for Model {model.name!r}."
        )

    product_resolver = ProductResolver(
        project_root=root,
    )

    artifact_dir = product_resolver.artifact_dir(
        artifact_id,
    )

    selected_stages, product_dependencies = _select_stages(
        artifact_id=artifact_id,
        model=model,
        realization_name=realization_name,
        resolver=resolver,
        registry=registry,
        targets=targets,
    )

    # Resolve the producer identities using the existing
    # realization-scoped binding semantics.
    product_dependency_bindings = _resolve_product_dependency_bindings(
        artifact_id=artifact_id,
        realization_name=realization_name,
        product_dependencies=product_dependencies,
        project_root=root,
    )

    # Select alternative Artwork representations only after their
    # producer Realizations are known.
    product_dependencies, product_dependency_bindings = _select_artwork_product_dependencies(
        product_dependencies=product_dependencies,
        bindings=product_dependency_bindings,
        project_root=root,
    )

    planned_product_dependencies = _plan_product_dependencies(
        bindings=product_dependency_bindings,
        registry=registry,
        product_resolver=product_resolver,
    )

    stages = _plan_stages(
        artifact_id,
        model,
        realization_name,
        selected_stages,
        resolver,
        root,
        product_resolver,
    )

    return BuildPlan(
        artifact_id=artifact_id,
        model=model,
        realization_name=realization_name,
        resolver=resolver,
        project_root=root,
        artifact_dir=artifact_dir,
        stages=stages,
        targets=targets,
        product_dependencies=product_dependencies,
        product_dependency_bindings=product_dependency_bindings,
        planned_product_dependencies=planned_product_dependencies,
    )


def create_product_dependency_build_plan(
    dependency: PlannedProductDependency,
    *,
    project_root: Path | None = None,
) -> BuildPlan:
    """
    Construct the targeted producer build plan for one product dependency.

    The bound dependency identifies the concrete producer artifact and
    realization. Its ProductRef identifies the exact producer product
    required by the consumer.

    Targeted build planning therefore realizes only the producing stage
    and its transitive stage dependencies. Downstream producer stages are
    not included merely because they belong to the producer's complete
    artifact workflow.

    Producer planning remains delegated to create_build_plan so product
    selection, dependency closure, feature participation, configuration
    resolution, and filesystem materialization retain one authoritative
    implementation.
    """

    return create_build_plan(
        dependency.binding.artifact,
        realization=dependency.binding.realization,
        targets=(dependency.product_ref,),
        project_root=project_root,
    )


def create_build_plans(
    artifact_id: str,
    *,
    model_name: str | None = None,
    variant_name: str | None = None,
    realization: str | None = None,
    targets: tuple[ProductRef, ...] | None = None,
    project_root: Path | None = None,
) -> tuple[BuildPlan, ...]:
    """
    Construct build plans for one or more realizations of one artifact.

    variant_name and realization therefore cannot be supplied together as
    independent selectors.

    When a local Variant or realization is explicitly selected without
    targets, exactly one complete-artifact BuildPlan is constructed.

    When neither is selected and targets are omitted, configured realizations
    are discovered and planned in artifact.toml declaration order. Legacy
    single-realization artifact configuration produces exactly one plan for
    the implicit realization named "default".

    When targets are supplied, each target is routed to the realization
    identified by its ProductRef. A realization with no requested targets is
    omitted from the returned plans.
    """

    if targets == ():
        raise BuildPlanError("Targeted build requires at least one product.")

    if variant_name is not None and realization is not None:
        raise BuildPlanError("variant_name and realization cannot be used together")

    root = project_root if project_root is not None else Path.cwd()

    if variant_name is not None:
        realization = _resolve_variant_realization(
            artifact_id,
            model_name=model_name,
            variant_name=variant_name,
            project_root=root,
        )

    if targets is None and realization is not None:
        return (
            create_build_plan(
                artifact_id,
                model_name=model_name,
                realization=realization,
                project_root=root,
            ),
        )

    realization_names = get_realization_names(
        artifact_id,
        project_root=root,
    )

    if targets is None:
        return tuple(
            create_build_plan(
                artifact_id,
                model_name=model_name,
                realization=realization_name,
                project_root=root,
            )
            for realization_name in realization_names
        )

    _validate_target_artifact(
        artifact_id,
        targets,
    )

    return tuple(
        create_build_plan(
            artifact_id,
            model_name=model_name,
            realization=realization_name,
            targets=realization_targets,
            project_root=root,
        )
        for realization_name in realization_names
        if (
            realization_targets := tuple(
                target for target in targets if target.realization == realization_name
            )
        )
    )


# =========================================================
# Stage selection
# =========================================================


def _select_stages(
    *,
    artifact_id: str,
    model: ModelSpec,
    realization_name: str,
    resolver: Resolver,
    registry,
    targets: tuple[ProductRef, ...] | None,
) -> tuple[
    tuple[StageSpec, ...],
    tuple[ProductDependencySpec, ...],
]:
    """
    Select model stages and product dependencies required for one build plan.

    Without explicit targets, every feature-participating stage is
    selected together with the declarative product dependencies required
    by those participating stages.

    With explicit targets, a Realization Graph determines the target
    producers, their transitive stage dependency closure, and the
    declarative product dependencies required by that closure. Every
    required stage must also participate under the resolved feature
    configuration.
    """

    if targets is None:
        stages = tuple(
            stage
            for stage in model.stages
            if _stage_participates(
                stage,
                resolver,
            )
        )

        product_dependencies = tuple(
            dependency for stage in stages for dependency in stage.product_dependencies
        )

        return (
            stages,
            product_dependencies,
        )

    if not targets:
        raise BuildPlanError("Targeted build requires at least one product.")

    _validate_targets(
        artifact_id=artifact_id,
        model_name=model.name,
        realization_name=realization_name,
        targets=targets,
    )

    defined_graph = build_defined_graph(
        registry,
    )

    catalog = build_product_catalog(
        defined_graph,
    )

    try:
        realization_graph = build_realization_graph(
            defined_graph,
            catalog,
            targets=targets,
        )

    except RealizationGraphError as exc:
        raise BuildPlanError(str(exc)) from exc

    stages = tuple(stage.spec for stage in realization_graph.stages)

    _validate_required_stage_participation(
        stages,
        resolver,
    )

    return (
        stages,
        realization_graph.product_dependencies,
    )


# =========================================================
# Product dependency binding
# =========================================================


def _resolve_product_dependency_bindings(
    *,
    artifact_id: str,
    realization_name: str,
    product_dependencies: tuple[ProductDependencySpec, ...],
    project_root: Path,
) -> tuple[ProductDependencyBinding, ...]:
    """
    Resolve active declarative Product dependencies to concrete producers.

    Explicit configuration is authoritative, in this order:

    1. The consuming Realization's Product dependency binding.
    2. The Artifact-level Product dependency binding.

    Explicit producer bindings must identify an existing Realization whose
    resolved Model matches the declarative dependency's producer Model.

    A dependency that explicitly selects a producer Variant binds to the
    canonical same-Artifact Realization for that Model Variant.

    Otherwise, existing implicit dependency semantics are preserved:

    - when the consuming Realization is itself the canonical default
      Realization for the producer Model, bind to that Realization;
    - otherwise, Artifact-level source ownership permits binding to
      the producer Model's canonical default Realization;
    - without an explicit binding, producer Variant, matching canonical
      Realization, or Artifact-owned source, leave the dependency unbound.

    A source configured only on a named Realization does not establish
    an implicit producer for other Realizations.

    Configuration failures are translated to BuildPlanError.

    Producer build planning remains outside this function.
    """

    bindings: list[ProductDependencyBinding] = []

    try:
        artifact_config = load_artifact_config(
            artifact_id,
            project_root=project_root,
        )

        has_artifact_source = "source" in artifact_config

        groups: dict[str, list[ProductDependencySpec]] = {}
        for dependency in product_dependencies:
            if dependency.explicit_group is not None:
                groups.setdefault(dependency.explicit_group, []).append(dependency)
        chosen: set[ProductDependencySpec] = set()
        for group, alternatives in groups.items():
            explicit = [
                dependency
                for dependency in alternatives
                if has_product_dependency_binding(
                    artifact_id, dependency, realization=realization_name, project_root=project_root
                )
            ]
            if len(explicit) != 1:
                roles = ", ".join(d.name or d.product for d in alternatives)
                raise BuildPlanError(
                    f"Product dependency group {group!r} requires exactly one explicit "
                    f"binding ({roles}); found {len(explicit)}."
                )
            chosen.add(explicit[0])
        product_dependencies = tuple(
            d for d in product_dependencies if d.explicit_group is None or d in chosen
        )

        svg_dependencies = tuple(
            d for d in product_dependencies if d.model == "artwork" and d.product == "svg"
        )
        explicit_svg = tuple(
            d
            for d in svg_dependencies
            if has_product_dependency_binding(
                artifact_id, d, realization=realization_name, project_root=project_root
            )
        )
        if len(explicit_svg) > 1:
            raise BuildPlanError("Ambiguous Artwork SVG dependency selection.")
        for dependency in product_dependencies:
            # Hybrid registration is itself the complete reusable SVG Product.
            # The legacy raster/vector SVG roles remain explicit aliases for
            # their corresponding registered component Products.
            if (
                dependency in svg_dependencies
                and dependency not in explicit_svg
                and (dependency.name != "hybrid_svg" or explicit_svg)
            ):
                continue
            if (
                explicit_svg
                and dependency.model == "artwork"
                and dependency not in svg_dependencies
            ):
                selected = explicit_svg[0]
                if dependency.stage != selected.stage:
                    continue
                binding = get_product_dependency_binding(
                    artifact_id, selected, realization=realization_name, project_root=project_root
                )
                bindings.append(
                    ProductDependencyBinding(
                        dependency=dependency,
                        artifact=binding.artifact,
                        realization=binding.realization,
                    )
                )
                continue
            if has_product_dependency_binding(
                artifact_id,
                dependency,
                realization=realization_name,
                project_root=project_root,
            ):
                binding = get_product_dependency_binding(
                    artifact_id,
                    dependency,
                    realization=realization_name,
                    project_root=project_root,
                )

                producer_realizations = get_realization_names(
                    binding.artifact,
                    project_root=project_root,
                )

                if binding.realization not in producer_realizations:
                    raise BuildPlanError(
                        f"Product dependency "
                        f"{dependency.model}/{dependency.stage}/"
                        f"{dependency.product} selects unknown producer "
                        f"Realization {binding.realization!r} "
                        f"for Artifact {binding.artifact!r}."
                    )

                producer_resolver = get_resolver(
                    binding.artifact,
                    realization=binding.realization,
                    project_root=project_root,
                )

                producer_model = producer_resolver("model")

                if producer_model != dependency.model:
                    raise BuildPlanError(
                        f"Product dependency "
                        f"{dependency.model}/{dependency.stage}/"
                        f"{dependency.product} selects producer "
                        f"Realization {binding.realization!r} "
                        f"of Artifact {binding.artifact!r}, "
                        f"which resolves to Model {producer_model!r} "
                        f"instead of required Model "
                        f"{dependency.model!r}."
                    )

                if dependency in explicit_svg:
                    expected = {
                        "raster_source": "raster",
                        "vector": "vector",
                        "hybrid_source": "hybrid",
                    }[dependency.stage]
                    if producer_resolver("artwork_representation") != expected:
                        raise BuildPlanError("Incompatible Artwork SVG producer representation.")
                bindings.append(binding)
                continue

            if dependency.variant is not None:
                producer_realization = f"{dependency.model}_{dependency.variant}"

                bindings.append(
                    ProductDependencyBinding(
                        dependency=dependency,
                        artifact=artifact_id,
                        realization=producer_realization,
                    )
                )
                continue

            canonical_realization = f"{dependency.model}_default"

            if realization_name == canonical_realization:
                bindings.append(
                    ProductDependencyBinding(
                        dependency=dependency,
                        artifact=artifact_id,
                        realization=realization_name,
                    )
                )
                continue

            if not has_artifact_source:
                continue

            bindings.append(
                ProductDependencyBinding(
                    dependency=dependency,
                    artifact=artifact_id,
                    realization=canonical_realization,
                )
            )

    except ConfigError as exc:
        raise BuildPlanError(
            f"Unable to resolve product dependencies for artifact {artifact_id!r}: {exc}"
        ) from exc

    return tuple(bindings)


def _select_artwork_product_dependencies(
    *,
    product_dependencies: tuple[ProductDependencySpec, ...],
    bindings: tuple[ProductDependencyBinding, ...],
    project_root: Path,
) -> tuple[
    tuple[ProductDependencySpec, ...],
    tuple[ProductDependencyBinding, ...],
]:
    """
    Select the Artwork Product representation required by a consumer.

    Vector Artwork requires its registered vector manifest.

    Source-preserving raster Artwork requires two registered Products:
    the PNG artifact and its metadata. Both must originate from the
    same producer Artifact and Realization.

    Selection uses each bound producer's effective configuration,
    rather than assuming that the consumer configuration describes
    the producer.

    Hybrid Artwork requires its canonical registered SVG Product.

    Vector, raster and hybrid representations are alternatives. Unrelated
    Product dependencies are unaffected.

    Multiple independently selected Artwork producers are rejected.
    """

    vector_identity = (
        "artwork",
        "vector",
        "manifest",
    )

    raster_artifact_identity = (
        "artwork",
        "raster_source",
        "artifact",
    )

    raster_metadata_identity = (
        "artwork",
        "raster_source",
        "metadata",
    )

    raster_identities = {
        raster_artifact_identity,
        raster_metadata_identity,
    }

    hybrid_identity = ("artwork", "hybrid_source", "svg")

    alternatives = {
        hybrid_identity,
        vector_identity,
        *raster_identities,
    }

    def identity(
        dependency: ProductDependencySpec,
    ) -> tuple[str, str, str]:
        return (
            dependency.model,
            dependency.stage,
            dependency.product,
        )

    def producer_identity(
        binding: ProductDependencyBinding,
    ) -> tuple[str, str]:
        return (
            binding.artifact,
            binding.realization,
        )

    selected_bindings: list[ProductDependencyBinding] = []
    selected_artwork: list[ProductDependencyBinding] = []
    hybrid_producers: set[tuple[str, str]] = set()

    for binding in bindings:
        dependency = binding.dependency
        dependency_identity = identity(dependency)

        if dependency.explicit_group is not None or dependency_identity not in alternatives:
            selected_bindings.append(binding)
            continue

        producer_resolver = get_resolver(
            binding.artifact,
            realization=binding.realization,
            project_root=project_root,
        )

        representation = producer_resolver("artwork_representation")

        processing = producer_resolver("artwork_processing")

        is_raster = representation == "raster" and processing in ("none", "remove-background")

        if representation == "hybrid":
            hybrid_producers.add(producer_identity(binding))
            if dependency_identity == hybrid_identity:
                selected_artwork.append(binding)
        elif is_raster:
            if dependency_identity in raster_identities:
                selected_artwork.append(binding)
        elif dependency_identity == vector_identity:
            selected_artwork.append(binding)

    # Validate the selected representation as a group, rather
    # than counting individual Products as independent Artwork.
    selected_producers = {producer_identity(binding) for binding in selected_artwork}

    declares_hybrid = any(
        identity(dependency) == hybrid_identity for dependency in product_dependencies
    )
    if declares_hybrid and hybrid_producers - selected_producers:
        raise BuildPlanError("Hybrid Artwork requires its registered hybrid_svg Product.")

    if len(selected_producers) > 1:
        selected_names = ", ".join(
            f"{artifact}/{realization}" for artifact, realization in sorted(selected_producers)
        )

        raise BuildPlanError(
            f"Shape Artwork dependencies select multiple producers: {selected_names}."
        )

    selected_identities = {identity(binding.dependency) for binding in selected_artwork}

    if selected_artwork:
        selected_producer = selected_artwork[0]

        producer_resolver = get_resolver(
            selected_producer.artifact,
            realization=selected_producer.realization,
            project_root=project_root,
        )

        is_raster = producer_resolver("artwork_representation") == "raster" and producer_resolver(
            "artwork_processing"
        ) in ("none", "remove-background")

        if is_raster:
            missing = raster_identities - selected_identities

            if missing:
                missing_products = ", ".join(sorted(product for _, _, product in missing))

                raise BuildPlanError(
                    "Raster Artwork requires both registered "
                    "raster_source Products: artifact and metadata. "
                    f"Missing: {missing_products}."
                )

            if selected_identities != raster_identities:
                raise BuildPlanError("Raster Artwork selected unexpected Artwork Products.")

        elif producer_resolver("artwork_representation") == "hybrid":
            if selected_identities != {hybrid_identity}:
                raise BuildPlanError("Hybrid Artwork requires its registered hybrid_svg Product.")
        elif selected_identities != {vector_identity}:
            raise BuildPlanError("Vector Artwork requires its registered vector manifest.")

    selected_bindings.extend(selected_artwork)

    selected_dependencies = {binding.dependency for binding in selected_bindings}

    # Preserve the original declaration order, including unrelated
    # dependencies that have no concrete producer binding.
    selected_product_dependencies = tuple(
        dependency
        for dependency in product_dependencies
        if (
            (
                dependency.explicit_group is None
                and identity(dependency) not in alternatives
                and not (dependency.model == "artwork" and dependency.product == "svg")
            )
            or dependency in selected_dependencies
        )
    )

    # Preserve the original binding order.
    selected_binding_set = set(selected_bindings)

    ordered_bindings = tuple(binding for binding in bindings if binding in selected_binding_set)

    return (
        selected_product_dependencies,
        ordered_bindings,
    )


def _plan_product_dependencies(
    *,
    bindings: tuple[ProductDependencyBinding, ...],
    registry,
    product_resolver: ProductResolver,
) -> tuple[PlannedProductDependency, ...]:
    """
    Materialize bound cross-artifact product dependency locations.

    Each binding identifies a concrete producer artifact and realization.
    The declarative dependency identifies the producer model, stage, and
    product. ProductResolver combines those identities with the producer
    ProductSpec to determine the canonical persistent product path.

    Planning resolves paths only. It does not configure, plan, execute,
    or otherwise inspect the producer artifact.
    """

    planned: list[PlannedProductDependency] = []

    for binding in bindings:
        dependency = binding.dependency

        try:
            producer_model = registry.get_model(
                dependency.model,
            )

        except ModelNotFoundError as exc:
            raise BuildPlanError(f"Unknown product dependency model {dependency.model!r}.") from exc

        producer_stage = _find_product_dependency_stage(
            producer_model,
            dependency,
        )

        producer_product = _find_product_dependency_product(
            producer_stage,
            dependency,
        )

        planned.append(
            PlannedProductDependency(
                binding=binding,
                path=product_resolver.product_path(
                    artifact=binding.artifact,
                    model=dependency.model,
                    realization=binding.realization,
                    stage=producer_stage,
                    product=producer_product,
                ),
            )
        )

    return tuple(planned)


def _find_product_dependency_stage(
    model: ModelSpec,
    dependency: ProductDependencySpec,
) -> StageSpec:
    """
    Return the stage that produces a declarative product dependency.
    """

    for stage in model.stages:
        if stage.name == dependency.stage:
            return stage

    raise BuildPlanError(
        f"Unknown product dependency stage {dependency.model}/{dependency.stage!s}."
    )


def _find_product_dependency_product(
    stage: StageSpec,
    dependency: ProductDependencySpec,
):
    """
    Return the ProductSpec identified by a declarative dependency.
    """

    for product in stage.products:
        if product.name == dependency.product:
            return product

    raise BuildPlanError(
        f"Unknown product dependency {dependency.model}/{dependency.stage}/{dependency.product}."
    )


def _validate_targets(
    *,
    artifact_id: str,
    model_name: str,
    realization_name: str,
    targets: tuple[ProductRef, ...],
) -> None:
    """
    Validate targets against the configured artifact realization.
    """

    for target in targets:
        if target.artifact != artifact_id:
            raise BuildPlanError(
                f"Target artifact {target.artifact!r} "
                f"does not match configured artifact "
                f"{artifact_id!r}."
            )

        if target.model != model_name:
            raise BuildPlanError(
                f"Target model {target.model!r} does not match configured model {model_name!r}."
            )

        if target.realization != realization_name:
            raise BuildPlanError(
                f"Target realization {target.realization!r} "
                f"does not match configured realization "
                f"{realization_name!r}."
            )


def _validate_target_artifact(
    artifact_id: str,
    targets: tuple[ProductRef, ...],
) -> None:
    """
    Validate that all multi-realization targets belong to the artifact.
    """

    for target in targets:
        if target.artifact != artifact_id:
            raise BuildPlanError(
                f"Target artifact {target.artifact!r} "
                f"does not match configured artifact "
                f"{artifact_id!r}."
            )


def _validate_required_stage_participation(
    stages: tuple[StageSpec, ...],
    resolver: Resolver,
) -> None:
    """
    Validate that every stage required by a target participates.

    A target dependency closure is structural. Feature configuration
    may disable a structurally required stage. Such a target cannot be
    built and therefore fails planning explicitly.
    """

    for stage in stages:
        if _stage_participates(
            stage,
            resolver,
        ):
            continue

        raise BuildPlanError(f"Target requires non-participating stage {stage.name!r}.")


# =========================================================
# Stage planning
# =========================================================


def _plan_stages(
    artifact_id: str,
    model: ModelSpec,
    realization_name: str,
    selected_stages: tuple[StageSpec, ...],
    resolver: Resolver,
    project_root: Path,
    product_resolver: ProductResolver,
) -> tuple[PlannedStage, ...]:
    """
    Materialize selected model stages for one artifact realization.

    Stage parameter values are intentionally not copied into the plan.
    StageSpec declares which parameters a stage normally consumes, and
    the BuildPlan retains the authoritative realization Resolver.

    Every dependency of a selected stage must also be selected.
    """

    selected_names = {stage.name for stage in selected_stages}

    for stage in selected_stages:
        _validate_stage_dependencies(
            stage,
            selected_names,
        )

    return tuple(
        _plan_stage(
            artifact_id,
            model.name,
            realization_name,
            stage,
            resolver,
            project_root,
            product_resolver,
        )
        for stage in selected_stages
    )


def _plan_stage(
    artifact_id: str,
    model_name: str,
    realization_name: str,
    stage: StageSpec,
    resolver: Resolver,
    project_root: Path,
    product_resolver: ProductResolver,
) -> PlannedStage:
    """
    Materialize one declarative stage for an artifact realization.

    Filesystem inputs and products are resolved to concrete paths.
    Configuration parameter values remain in the realization Resolver.
    """

    artifact_dir = product_resolver.artifact_dir(
        artifact_id,
    )

    inputs = _plan_stage_inputs(
        artifact_id,
        stage,
        resolver,
        project_root,
        artifact_dir,
        model_name,
        realization_name,
    )

    products = _plan_stage_products(
        artifact_id=artifact_id,
        model_name=model_name,
        realization_name=realization_name,
        stage=stage,
        product_resolver=product_resolver,
    )

    return PlannedStage(
        spec=stage,
        inputs=inputs,
        products=products,
    )


# =========================================================
# Stage participation
# =========================================================


def _stage_participates(
    stage: StageSpec,
    resolver: Resolver,
) -> bool:
    """
    Return whether a stage participates in the artifact build.

    Stages without feature requirements always participate.

    A stage with feature requirements participates only when every
    required feature resolves to a truthy value.
    """

    for feature in stage.requires_features:
        if not resolver(feature):
            return False

    return True


# =========================================================
# Dependency validation
# =========================================================


def _validate_stage_dependencies(
    stage: StageSpec,
    participating_names: set[str],
) -> None:
    """
    Validate that all dependencies of a selected stage also participate.
    """

    missing = tuple(
        dependency for dependency in stage.dependencies if dependency not in participating_names
    )

    if not missing:
        return

    names = ", ".join(repr(name) for name in missing)

    raise BuildPlanError(f"Stage {stage.name!r} depends on non-participating stage(s): {names}.")


# =========================================================
# External inputs
# =========================================================


def _plan_stage_inputs(
    artifact_id: str,
    stage: StageSpec,
    resolver: Resolver,
    project_root: Path,
    artifact_dir: Path,
    model_name: str,
    realization_name: str,
) -> tuple[PlannedInput, ...]:
    """
    Materialize external filesystem input locations for one stage.

    Configured source paths are Artifact-relative in the flat layout and
    project-root-relative in legacy workspaces.

    Artifact-owned paths are resolved relative to the artifact
    directory.

    Planning does not copy or modify the external resources.
    """

    return tuple(
        _plan_input(
            artifact_id,
            input_spec,
            resolver,
            project_root,
            artifact_dir,
            model_name,
            realization_name,
        )
        for input_spec in stage.inputs
        if not (input_spec.optional and resolver(input_spec.parameter) == "")
    )


def _plan_input(
    artifact_id: str,
    input_spec,
    resolver: Resolver,
    project_root: Path,
    artifact_dir: Path,
    model_name: str,
    realization_name: str,
) -> PlannedInput:
    """
    Plan one external filesystem input.

    Native SVG Artwork retains its extension when materialized so the
    prepare stage can distinguish SVG from raster input.
    """
    value = resolver(
        input_spec.parameter,
    )

    if not isinstance(value, str):
        raise BuildPlanError(
            f"Input parameter "
            f"{input_spec.parameter!r} "
            f"for artifact {artifact_id!r} "
            "must resolve to a string path."
        )

    source_path = artifact_source_path(project_root, artifact_dir, value)

    destination = Path(input_spec.path)

    if (
        input_spec.name == "source"
        and input_spec.parameter == "source"
        and destination == Path("artifact.png")
        and source_path.suffix.lower() in {".svg", ".jpg", ".jpeg"}
    ):
        destination = destination.with_suffix(source_path.suffix.lower())

    if input_spec.realization_scoped:
        destination = Path(model_name) / realization_name / destination

    return PlannedInput(
        spec=input_spec,
        source_path=source_path,
        path=artifact_product_path(project_root, artifact_dir, destination),
    )


# =========================================================
# Products
# =========================================================


def _plan_stage_products(
    *,
    artifact_id: str,
    model_name: str,
    realization_name: str,
    stage: StageSpec,
    product_resolver: ProductResolver,
) -> tuple[PlannedProduct, ...]:
    """
    Materialize persistent product locations for one stage.

    Product paths declared by ProductSpec are relative to their
    producing stage. ProductResolver owns the canonical filesystem
    hierarchy containing those stage-relative paths.
    """

    return tuple(
        PlannedProduct(
            spec=product,
            path=product_resolver.product_path(
                artifact=artifact_id,
                model=model_name,
                realization=realization_name,
                stage=stage,
                product=product,
            ),
        )
        for product in stage.products
    )


# =========================================================
# Exports
# =========================================================


__all__ = [
    "BuildPlanError",
    "create_build_plan",
    "create_build_plans",
    "create_product_dependency_build_plan",
]
