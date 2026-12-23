"""
Stage context construction.

This module constructs execution contexts for declared model stages.

Independent stage context construction resolves artifact configuration,
model definitions, artifact-owned external input locations, canonical
product locations, and working-directory semantics without constructing
a BuildPlan.

Planned stage context construction adapts an already-realized BuildPlan
and one of its PlannedStage instances directly to StageContext. The
BuildPlan remains authoritative for resolved configuration, filesystem
locations, realization identity, and realized dependency structure.

Both paths converge on the same resolved StageContext construction
boundary.

Construction is side-effect free. It does not create directories,
materialize external inputs, validate prerequisite file existence, or
execute stages.
"""
# File: src/lowkey_artifact_builder/engine/context.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from lowkey_artifact_builder.config import (
    ConfigError,
    Resolver,
    get_resolver,
)
from lowkey_artifact_builder.config.paths import artifact_product_path, artifact_source_path
from lowkey_artifact_builder.engine.plan import (
    BuildPlanError,
    _plan_product_dependencies,
    _resolve_product_dependency_bindings,
)
from lowkey_artifact_builder.engine.product_resolver import (
    ProductResolver,
)
from lowkey_artifact_builder.engine.specs import (
    BuildPlan,
    PlannedStage,
    StageContext,
    StageContextError,
)
from lowkey_artifact_builder.model import (
    ModelNotFoundError,
    ModelSpec,
    ProductRef,
    StageSpec,
    build_model_registry,
)

# =========================================================
# Public interface
# =========================================================


def create_stage_context(
    artifact_id: str,
    *,
    stage_name: str,
    realization: str | None = None,
    project_root: Path | None = None,
    input_paths: Mapping[str, Path] | None = None,
    parameter_values: Mapping[str, object] | None = None,
    output_paths: Mapping[str, Path] | None = None,
) -> StageContext:
    """
    Construct the execution context for one declared artifact stage.

    Configuration is resolved for the requested artifact realization.
    Explicit parameter values may override parameters declared by the
    requested stage without modifying artifact configuration.

    The requested stage is resolved from the configured model.

    Explicit external inputs refer to their canonical artifact-owned
    locations. Direct dependency products are exposed using qualified
    names of the form '<stage>.<product>'. Outputs use their declarative
    product names and canonical product locations.

    Explicit input and output paths may replace the physical locations
    of filesystem inputs and products already declared by the resolved
    stage context. They cannot introduce new semantic inputs or outputs.

    This function performs resolution only. It does not create the
    workspace, materialize external inputs, check whether filesystem
    inputs exist, execute dependencies, or execute the requested stage.
    """

    root = project_root if project_root is not None else Path.cwd()

    try:
        resolver = get_resolver(
            artifact_id,
            realization=realization,
            project_root=root,
        )

    except ConfigError as exc:
        raise StageContextError(str(exc)) from exc

    model_name = resolver(
        "model",
    )

    if not isinstance(
        model_name,
        str,
    ):
        raise StageContextError("Artifact model must resolve to a string.")

    realization_name = resolver(
        "realization",
    )

    if not isinstance(
        realization_name,
        str,
    ):
        raise StageContextError("Artifact realization must resolve to a string.")

    registry = build_model_registry()

    try:
        model = registry.get_model(
            model_name,
        )

    except ModelNotFoundError as exc:
        raise StageContextError(f"Unknown model {model_name!r}.") from exc

    stage = _find_stage(
        model,
        stage_name,
    )

    resolver = _apply_parameter_values(
        artifact_id=artifact_id,
        stage=stage,
        resolver=resolver,
        parameter_values=parameter_values,
    )

    product_resolver = ProductResolver(
        project_root=root,
    )

    artifact_dir = product_resolver.artifact_dir(
        artifact_id,
    )

    inputs = _stage_inputs(
        artifact_id=artifact_id,
        model=model,
        realization_name=realization_name,
        stage=stage,
        resolver=resolver,
        project_root=root,
        artifact_dir=artifact_dir,
        product_resolver=product_resolver,
    )

    # Explicit alternative groups have the same binding semantics for
    # independent Stage execution, but do not realize producer stages.
    product_inputs: dict[str, ProductRef] = {}
    grouped = tuple(d for d in stage.product_dependencies if d.explicit_group is not None)
    if grouped:
        try:
            bindings = _resolve_product_dependency_bindings(
                artifact_id=artifact_id,
                realization_name=realization_name,
                product_dependencies=grouped,
                project_root=root,
            )
            dependencies = _plan_product_dependencies(
                bindings=bindings, registry=registry, product_resolver=product_resolver
            )
        except BuildPlanError as exc:
            raise StageContextError(str(exc)) from exc
        for dependency in dependencies:
            spec = dependency.binding.dependency
            name = spec.name or f"{spec.model}.{spec.stage}.{spec.product}"
            _add_input(
                artifact_id=artifact_id,
                stage=stage,
                inputs=inputs,
                name=name,
                path=dependency.path,
            )
            product_inputs[name] = dependency.product_ref

    inputs = _apply_input_paths(
        artifact_id=artifact_id,
        stage=stage,
        inputs=inputs,
        input_paths=input_paths,
    )

    outputs = _stage_outputs(
        artifact_id=artifact_id,
        model_name=model.name,
        realization_name=realization_name,
        stage=stage,
        product_resolver=product_resolver,
    )

    outputs = _apply_output_paths(
        artifact_id=artifact_id,
        stage=stage,
        outputs=outputs,
        output_paths=output_paths,
    )

    return _create_resolved_stage_context(
        artifact_id=artifact_id,
        model_name=model.name,
        stage_name=stage.name,
        project_root=root,
        artifact_dir=artifact_dir,
        resolver=resolver,
        inputs=inputs,
        outputs=outputs,
        product_inputs=product_inputs,
    )


def create_planned_stage_context(
    build_plan: BuildPlan,
    stage: PlannedStage,
) -> StageContext:
    """
    Construct StageContext from one stage of an existing BuildPlan.

    The supplied BuildPlan is authoritative. Configuration is not
    resolved again and canonical product paths are not recomputed.

    Explicit stage inputs use their already-realized artifact-owned
    PlannedInput paths.

    Products from direct dependency stages are exposed using qualified
    names of the form '<stage>.<product>' and their already-realized
    PlannedProduct paths.

    Outputs use the already-realized product paths belonging to the
    supplied PlannedStage.

    The supplied stage must be the exact PlannedStage instance belonging
    to the supplied BuildPlan. A structurally equal stage from another
    plan is not accepted.

    Construction is side-effect free.
    """

    _validate_planned_stage(
        build_plan=build_plan,
        stage=stage,
    )

    inputs = _planned_stage_inputs(
        build_plan=build_plan,
        stage=stage,
    )

    outputs = {product.name: product.path for product in stage.products}
    product_inputs: dict[str, ProductRef] = {}
    for dependency in stage.spec.product_dependencies:
        for planned in build_plan.planned_product_dependencies:
            if planned.binding.dependency == dependency:
                name = dependency.name or (
                    f"{dependency.model}.{dependency.stage}.{dependency.product}"
                )
                product_inputs[name] = planned.product_ref
                break

    return _create_resolved_stage_context(
        artifact_id=build_plan.artifact_id,
        model_name=build_plan.model_name,
        stage_name=stage.name,
        project_root=build_plan.project_root,
        artifact_dir=build_plan.artifact_dir,
        resolver=build_plan.resolver,
        inputs=inputs,
        outputs=outputs,
        product_inputs=product_inputs,
    )


# =========================================================
# Planned context construction
# =========================================================


def _validate_planned_stage(
    *,
    build_plan: BuildPlan,
    stage: PlannedStage,
) -> None:
    """
    Validate that a PlannedStage belongs to the supplied BuildPlan.

    Identity rather than value equality is required because two plans may
    describe equivalent stage structure while belonging to different
    artifact workspaces or realizations.
    """

    if not any(candidate is stage for candidate in build_plan.stages):
        raise StageContextError(
            f"Stage {stage.name!r} does not belong to "
            f"build plan for artifact {build_plan.artifact_id!r}."
        )


def _planned_stage_inputs(
    *,
    build_plan: BuildPlan,
    stage: PlannedStage,
) -> dict[str, Path]:
    """
    Construct execution-facing inputs from an already-realized plan.

    Explicit inputs use their PlannedInput paths.

    Persistent products from direct dependency stages use qualified
    semantic names. Transitive dependencies are intentionally excluded.

    Bound Product dependencies declared by the stage use their
    consumer-semantic names when provided. Legacy unnamed dependencies
    retain their fully qualified definition-level names.
    """

    inputs: dict[str, Path] = {}

    # Explicit external inputs.
    for planned_input in stage.inputs:
        _add_planned_input(
            build_plan=build_plan,
            stage=stage,
            inputs=inputs,
            name=planned_input.name,
            path=planned_input.path,
        )

    # Direct same-model stage dependencies.
    stages = {candidate.name: candidate for candidate in build_plan.stages}

    for dependency_name in stage.dependencies:
        try:
            dependency_stage = stages[dependency_name]

        except KeyError as exc:
            raise StageContextError(
                f"Cannot construct context for stage "
                f"{stage.name!r} "
                f"of artifact {build_plan.artifact_id!r}: "
                f"dependency {dependency_name!r} "
                "is not present in the build plan."
            ) from exc

        for product in dependency_stage.products:
            _add_planned_input(
                build_plan=build_plan,
                stage=stage,
                inputs=inputs,
                name=f"{dependency_stage.name}.{product.name}",
                path=product.path,
            )

    # Bound cross-Product dependencies.
    for dependency in stage.spec.product_dependencies:
        for planned_dependency in build_plan.planned_product_dependencies:
            if planned_dependency.binding.dependency != dependency:
                continue

            input_name = dependency.name or (
                f"{dependency.model}.{dependency.stage}.{dependency.product}"
            )

            _add_planned_input(
                build_plan=build_plan,
                stage=stage,
                inputs=inputs,
                name=input_name,
                path=planned_dependency.path,
            )

            break

    return inputs


def _add_planned_input(
    *,
    build_plan: BuildPlan,
    stage: PlannedStage,
    inputs: dict[str, Path],
    name: str,
    path: Path,
) -> None:
    """
    Add one execution-facing input from an existing BuildPlan.
    """

    if name in inputs:
        raise StageContextError(
            f"Cannot construct context for stage "
            f"{stage.name!r} "
            f"of artifact {build_plan.artifact_id!r}: "
            f"duplicate input name {name!r}."
        )

    inputs[name] = path


# =========================================================
# Resolved context construction
# =========================================================


def _create_resolved_stage_context(
    *,
    artifact_id: str,
    model_name: str,
    stage_name: str,
    project_root: Path,
    artifact_dir: Path,
    resolver,
    inputs: dict[str, Path],
    outputs: dict[str, Path],
    product_inputs: dict[str, ProductRef],
) -> StageContext:
    """
    Construct StageContext from already-resolved execution values.

    This is the common context-construction boundary used by both
    independent stage resolution and graph-driven build execution.

    Callers remain responsible for resolving semantic stage inputs and
    outputs. This function owns the final execution-facing context
    representation and working-directory semantics.

    Construction is side-effect free.
    """

    working_dir = _stage_working_directory(
        artifact_dir,
        outputs,
    )

    return StageContext(
        artifact_id=artifact_id,
        model_name=model_name,
        stage_name=stage_name,
        project_root=project_root,
        artifact_dir=artifact_dir,
        working_dir=working_dir,
        resolver=resolver,
        inputs=inputs,
        outputs=outputs,
        product_inputs=product_inputs,
    )


# =========================================================
# Stage resolution
# =========================================================


def _find_stage(
    model: ModelSpec,
    stage_name: str,
) -> StageSpec:
    """
    Return one declared stage from a model.

    Independent execution identifies stages by their semantic names.
    """

    for stage in model.stages:
        if stage.name == stage_name:
            return stage

    raise StageContextError(f"Unknown stage {stage_name!r} for model {model.name!r}.")


# =========================================================
# Stage inputs
# =========================================================


def _stage_inputs(
    *,
    artifact_id: str,
    model: ModelSpec,
    realization_name: str,
    stage: StageSpec,
    resolver,
    project_root: Path,
    artifact_dir: Path,
    product_resolver: ProductResolver,
) -> dict[str, Path]:
    """
    Resolve the canonical filesystem inputs exposed to one stage.

    Explicit inputs use their declarative names.

    Products from direct dependency stages use qualified names such as
    'raster.manifest'.

    Only direct dependencies are exposed. Transitive dependency
    traversal remains a planning concern.

    The returned mapping defines the authoritative semantic input
    namespace. Independent execution may subsequently replace physical
    paths for names in this mapping, but cannot introduce new inputs.
    """

    inputs: dict[str, Path] = {}

    _add_explicit_inputs(
        artifact_id=artifact_id,
        model_name=model.name,
        realization_name=realization_name,
        stage=stage,
        resolver=resolver,
        project_root=project_root,
        artifact_dir=artifact_dir,
        inputs=inputs,
    )

    _add_dependency_inputs(
        artifact_id=artifact_id,
        model=model,
        realization_name=realization_name,
        stage=stage,
        product_resolver=product_resolver,
        inputs=inputs,
    )

    return inputs


def _apply_parameter_values(
    *,
    artifact_id: str,
    stage: StageSpec,
    resolver: Resolver,
    parameter_values: Mapping[str, object] | None,
) -> Resolver:
    """
    Apply explicit values for parameters declared by one stage.

    Explicit values may replace only parameters named by the stage
    specification. They cannot introduce new stage parameters.

    The original artifact resolver is not modified.
    """

    if parameter_values is None:
        return resolver

    declared = set(
        stage.parameters,
    )

    for name in parameter_values:
        if name not in declared:
            raise StageContextError(
                f"Cannot construct context for stage "
                f"{stage.name!r} "
                f"of artifact {artifact_id!r}: "
                f"unknown parameter {name!r}."
            )

    return resolver.with_values(
        parameter_values,
        provenance="independent stage execution",
    )


def _apply_input_paths(
    *,
    artifact_id: str,
    stage: StageSpec,
    inputs: dict[str, Path],
    input_paths: Mapping[str, Path] | None,
) -> dict[str, Path]:
    """
    Apply explicit physical path bindings to resolved stage inputs.

    Explicit bindings may replace only input names already present in
    the resolved stage input namespace. They cannot introduce new
    semantic inputs.

    The original resolved input mapping is not modified.
    """

    if input_paths is None:
        return inputs

    resolved = dict(
        inputs,
    )

    for name, path in input_paths.items():
        if name not in resolved:
            raise StageContextError(
                f"Cannot construct context for stage "
                f"{stage.name!r} "
                f"of artifact {artifact_id!r}: "
                f"unknown input {name!r}."
            )

        resolved[name] = path

    return resolved


def _apply_output_paths(
    *,
    artifact_id: str,
    stage: StageSpec,
    outputs: dict[str, Path],
    output_paths: Mapping[str, Path] | None,
) -> dict[str, Path]:
    """
    Apply explicit physical path bindings to resolved stage outputs.

    Explicit bindings may replace only product names already present in
    the resolved stage output namespace. They cannot introduce new
    semantic outputs.

    The original resolved output mapping is not modified.
    """

    if output_paths is None:
        return outputs

    resolved = dict(
        outputs,
    )

    for name, path in output_paths.items():
        if name not in resolved:
            raise StageContextError(
                f"Cannot construct context for stage "
                f"{stage.name!r} "
                f"of artifact {artifact_id!r}: "
                f"unknown output {name!r}."
            )

        resolved[name] = path

    return resolved


def _add_explicit_inputs(
    *,
    artifact_id: str,
    model_name: str,
    realization_name: str,
    stage: StageSpec,
    resolver,
    project_root: Path,
    artifact_dir: Path,
    inputs: dict[str, Path],
) -> None:
    """
    Add artifact-owned locations for explicitly declared inputs.

    Independent stage contexts use the same source-format-aware
    materialization paths as build planning.
    """
    for input_spec in stage.inputs:
        value = resolver(
            input_spec.parameter,
        )

        if not isinstance(value, str):
            raise StageContextError(
                f"Input parameter "
                f"{input_spec.parameter!r} "
                f"for artifact {artifact_id!r} "
                "must resolve to a string path."
            )

        if input_spec.optional and value == "":
            continue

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

        _add_input(
            artifact_id=artifact_id,
            stage=stage,
            inputs=inputs,
            name=input_spec.name,
            path=artifact_product_path(project_root, artifact_dir, destination),
        )


def _add_dependency_inputs(
    *,
    artifact_id: str,
    model: ModelSpec,
    realization_name: str,
    stage: StageSpec,
    product_resolver: ProductResolver,
    inputs: dict[str, Path],
) -> None:
    """
    Add canonical products supplied by direct dependency stages.
    """

    stages = {candidate.name: candidate for candidate in model.stages}

    for dependency_name in stage.dependencies:
        try:
            dependency = stages[dependency_name]

        except KeyError as exc:
            raise StageContextError(
                f"Cannot construct context for stage "
                f"{stage.name!r} "
                f"of artifact {artifact_id!r}: "
                f"dependency {dependency_name!r} "
                f"is not declared by model {model.name!r}."
            ) from exc

        for product in dependency.products:
            name = f"{dependency.name}.{product.name}"

            path = product_resolver.product_path(
                artifact=artifact_id,
                model=model.name,
                realization=realization_name,
                stage=dependency,
                product=product,
            )

            _add_input(
                artifact_id=artifact_id,
                stage=stage,
                inputs=inputs,
                name=name,
                path=path,
            )


def _add_input(
    *,
    artifact_id: str,
    stage: StageSpec,
    inputs: dict[str, Path],
    name: str,
    path: Path,
) -> None:
    """
    Add one execution-facing filesystem input.

    Input names must remain unambiguous within StageContext.
    """

    if name in inputs:
        raise StageContextError(
            f"Cannot construct context for stage "
            f"{stage.name!r} "
            f"of artifact {artifact_id!r}: "
            f"duplicate input name {name!r}."
        )

    inputs[name] = path


# =========================================================
# Stage outputs
# =========================================================


def _stage_outputs(
    *,
    artifact_id: str,
    model_name: str,
    realization_name: str,
    stage: StageSpec,
    product_resolver: ProductResolver,
) -> dict[str, Path]:
    """
    Resolve canonical locations of all products declared by a stage.
    """

    return {
        product.name: product_resolver.product_path(
            artifact=artifact_id,
            model=model_name,
            realization=realization_name,
            stage=stage,
            product=product,
        )
        for product in stage.products
    }


# =========================================================
# Stage working directory
# =========================================================


def _stage_working_directory(
    artifact_dir: Path,
    outputs: dict[str, Path],
) -> Path:
    """
    Determine the working directory for stage execution.

    A stage with declared products executes from the common parent
    directory containing those products.

    A stage without declared products executes from the artifact
    directory.
    """

    if not outputs:
        return artifact_dir

    parents = [path.parent for path in outputs.values()]

    return Path(
        os.path.commonpath(
            parents,
        )
    )


# =========================================================
# Exports
# =========================================================


__all__ = [
    "create_planned_stage_context",
    "create_stage_context",
]
