"""
Build command.

Builds effective Artifact Realizations through their declared Model
workflows. An unqualified build request reports read-only project build
status without requesting execution.

A configured Artifact may also execute exactly one declared Stage
independently, with optional explicit input, parameter, and output
bindings.
"""

# File: src/lowkey_artifact_builder/cli/cmd_build.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

import click

from lowkey_artifact_builder.cli.bindings import (
    BindingError,
    parse_parameter_bindings,
    parse_path_bindings,
)
from lowkey_artifact_builder.cli.context import (
    ContextCommand,
    command_project_root,
    invocation_directory,
    is_expected_stage_failure,
)
from lowkey_artifact_builder.cli.display import (
    display_build_plan,
)
from lowkey_artifact_builder.config import (
    ConfigError,
    discover_artifacts,
    get_realization_names,
    list_artifacts,
    materialize_artifact,
)
from lowkey_artifact_builder.config.artifact import realization_product_filename
from lowkey_artifact_builder.config.paths import artifact_directory, artifact_product_path
from lowkey_artifact_builder.engine import (
    BuildError,
    BuildPlanError,
    ExecutionEvent,
    ExecutionPlan,
    ProductState,
    create_artifact_build_plans,
    execute_artifact_build,
    execute_artifact_stage,
    prepare_incremental_build,
    rebuild_artifact,
)
from lowkey_artifact_builder.engine.artifact_build import (
    BUILD_PRODUCTS,
    DIAGNOSTIC_PRODUCTS,
    ManufacturingProductUnavailable,
)
from lowkey_artifact_builder.engine.product_resolver import ProductResolver
from lowkey_artifact_builder.engine.stage import StageExecutionError
from lowkey_artifact_builder.messaging import (
    SemanticMessenger,
    display_path,
)
from lowkey_artifact_builder.model import build_model_registry


class _ProductKwargs(TypedDict, total=False):
    product: str


# =========================================================
# CLI
# =========================================================


DEFAULT_MANUFACTURING_PRODUCT = "svg"


@click.command("build", cls=ContextCommand)
@click.pass_context
@click.argument(
    "artifact_ids",
    nargs=-1,
)
@click.option(
    "--stage",
    type=str,
    default=None,
    help="Execute exactly one declared stage independently.",
)
@click.option(
    "--realization",
    type=str,
    default=None,
    help="Select one artifact realization.",
)
@click.option(
    "--product",
    type=click.Choice(BUILD_PRODUCTS),
    default=None,
    help=f"Select a build Product (default: {DEFAULT_MANUFACTURING_PRODUCT}).",
)
@click.option(
    "--input",
    "input_bindings",
    metavar="NAME=PATH",
    multiple=True,
    help="Bind a declared stage input to a filesystem path.",
)
@click.option(
    "--parameter",
    "parameter_bindings",
    metavar="NAME=VALUE",
    multiple=True,
    help="Bind a declared stage parameter to an explicit value.",
)
@click.option(
    "--output",
    "output_bindings",
    metavar="NAME=PATH",
    multiple=True,
    help="Bind a declared stage output to a filesystem path.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Display build plans without performing any work.",
)
@click.option(
    "--build-all",
    is_flag=True,
    help="Incrementally build every effective Realization of every project Artifact.",
)
@click.option(
    "--rebuild",
    is_flag=True,
    help="Clean and rebuild the selected Artifact Realization.",
)
@click.option(
    "--rebuild-all",
    is_flag=True,
    help="Clean and rebuild every effective Realization of every project Artifact.",
)
def cli(
    ctx: click.Context,
    artifact_ids: tuple[str, ...],
    stage: str | None,
    realization: str | None,
    product: str | None,
    input_bindings: tuple[str, ...],
    parameter_bindings: tuple[str, ...],
    output_bindings: tuple[str, ...],
    dry_run: bool,
    build_all: bool,
    rebuild: bool,
    rebuild_all: bool,
) -> None:
    """
    Build configured artifacts.

    Bare ``artifact build`` shows Library status, or builds the current Artifact.

    Positional arguments are Artifact IDs.

    Without --stage, BUILD operates on effective Artifact Realizations.
    An optional --realization selects one Realization; otherwise BUILD
    incrementally builds every effective Realization of each selected
    Artifact.

    --product explicitly selects a manufacturing Product for normal
    execution or dry-run planning. Omitting it preserves the existing
    default manufacturing behavior.

    With --stage, exactly one declared Stage is executed independently.
    Product selection does not apply to independent Stage execution.
    """

    verbosity = 0

    if ctx.obj is not None:
        verbosity = ctx.obj.get(
            "verbosity",
            0,
        )

    messenger = SemanticMessenger(
        verbosity=verbosity,
        sink=click.echo,
    )

    if product is not None and stage is not None:
        raise click.UsageError("--product cannot be combined with --stage.")

    if product is not None and (rebuild or rebuild_all):
        raise click.UsageError("--product cannot be combined with --rebuild or --rebuild-all.")

    if build_all and rebuild_all:
        raise click.UsageError("--build-all and --rebuild-all cannot be used together.")

    if build_all and rebuild:
        raise click.UsageError("--build-all and --rebuild cannot be used together.")

    if rebuild_all and rebuild:
        raise click.UsageError("--rebuild-all and --rebuild cannot be used together.")

    if build_all and stage is not None:
        raise click.UsageError("--build-all cannot be combined with --stage.")

    if rebuild_all and stage is not None:
        raise click.UsageError("--rebuild-all cannot be combined with --stage.")

    if rebuild and stage is not None:
        raise click.UsageError("--rebuild cannot be combined with --stage.")

    if build_all and artifact_ids:
        raise click.UsageError("--build-all cannot be combined with Artifact IDs.")

    if build_all and realization is not None:
        raise click.UsageError("--build-all cannot be combined with --realization.")

    if rebuild_all and artifact_ids:
        raise click.UsageError("--rebuild-all cannot be combined with Artifact IDs.")

    if rebuild_all and realization is not None:
        raise click.UsageError("--rebuild-all cannot be combined with --realization.")

    if rebuild and not artifact_ids and realization is None:
        raise click.UsageError("--rebuild requires a narrowed build scope.")

    if rebuild and dry_run:
        raise click.UsageError("--rebuild cannot be combined with --dry-run.")

    if rebuild_all and dry_run:
        raise click.UsageError("--rebuild-all cannot be combined with --dry-run.")

    if dry_run and not artifact_ids and realization is None and not build_all:
        raise click.UsageError("--dry-run requires a build scope.")

    if not artifact_ids and realization is None and not build_all and not rebuild_all:
        if product is not None:
            raise click.UsageError("--product requires a build scope.")

        _display_build_status()
        return

    if not artifact_ids:
        artifact_ids = list_artifacts(
            project_root=command_project_root(),
        )

    if stage is not None:
        _execute_stage(
            artifact_ids,
            stage_name=stage,
            realization=realization,
            input_bindings=input_bindings,
            parameter_bindings=parameter_bindings,
            output_bindings=output_bindings,
            dry_run=dry_run,
        )
        return

    if input_bindings:
        raise click.UsageError("--input requires --stage.")

    if parameter_bindings:
        raise click.UsageError("--parameter requires --stage.")

    if output_bindings:
        raise click.UsageError("--output requires --stage.")

    if build_all:
        _execute_realizations(
            artifact_ids,
            dry_run=dry_run,
            messenger=messenger,
            product=product,
        )
        return

    if rebuild_all:
        _rebuild_all(
            artifact_ids,
        )
        return

    if rebuild:
        if realization is not None:
            _rebuild_realization(
                artifact_ids,
                realization=realization,
            )
            return

        if len(artifact_ids) != 1:
            raise click.UsageError("--rebuild requires one Artifact when --realization is omitted.")

        _rebuild_realizations(
            artifact_ids[0],
        )
        return

    if realization is not None:
        _execute_realization(
            artifact_ids,
            realization=realization,
            dry_run=dry_run,
            messenger=messenger,
            product=product,
        )
        return

    _execute_realizations(
        artifact_ids,
        dry_run=dry_run,
        messenger=messenger,
        product=product,
    )


# =========================================================
# Build status
# =========================================================


def _display_build_status() -> None:
    """
    Display read-only build status for the current project.

    Artifact discovery begins with the authoritative ingested Artifact
    inventory. An Artifact whose baseline workspace has not been
    materialized is reported at that boundary without attempting
    Realization or Product planning.

    For materialized Artifacts, status is organized by effective
    Realization. Realization discovery is delegated to configuration so
    canonical and Artifact-declared Realizations follow the same semantics
    used by normal engine planning.

    Realization status is derived from the prepared ExecutionPlan rather
    than persisted separately. The earliest non-current persistent Product
    state in build order describes the Realization; a Realization whose
    persistent Products are all current is current.
    """

    project_root = command_project_root()

    artifacts = discover_artifacts(
        project_root=project_root,
    )

    if not artifacts:
        click.echo("No Artifacts found.")
        return

    for artifact in artifacts:
        if not artifact.materialized:
            click.echo(f"{artifact.artifact_id} needs materialization")
            continue

        try:
            realizations = get_realization_names(
                artifact.artifact_id,
                project_root=project_root,
            )

            for realization in realizations:
                plans = create_artifact_build_plans(
                    artifact.artifact_id,
                    realization=realization,
                    project_root=project_root,
                )

                for plan in plans:
                    execution_plan = prepare_incremental_build(
                        plan,
                    )

                    status = _execution_plan_status(
                        execution_plan,
                    )

                    click.echo(f"{artifact.artifact_id} {realization} {status.value}")

        except (
            ConfigError,
            BuildPlanError,
        ) as exc:
            raise click.ClickException(str(exc)) from exc


def _execution_plan_status(
    execution_plan: ExecutionPlan,
) -> ProductState:
    """
    Return the earliest non-current persistent product state in build order.

    Stages without persistent products contribute no state. If every
    persistent product is current, the Realization is current.
    """

    for stage in execution_plan.stages:
        for state in stage.product_states:
            if state is not ProductState.CURRENT:
                return state

    return ProductState.CURRENT


def _execute_realization(
    artifact_ids: tuple[str, ...],
    *,
    realization: str,
    dry_run: bool,
    messenger: SemanticMessenger,
    product: str | None = None,
) -> None:
    """
    Build one selected Realization for the selected Artifacts.

    An explicit manufacturing Product is forwarded to the application
    engine for both execution and dry-run planning.

    Omitting Product selection preserves existing engine defaults.

    Mutating execution materializes each Artifact baseline.
    Dry-run remains non-mutating.

    Independent Artifact builds continue after individual failures.
    """

    project_root = command_project_root()

    failures: list[str] = []

    product_kwargs: _ProductKwargs = {"product": product} if product is not None else {}

    for artifact_id in artifact_ids:
        try:
            if dry_run:
                plans = create_artifact_build_plans(
                    artifact_id,
                    realization=realization,
                    project_root=project_root,
                    **product_kwargs,
                )

                for plan in plans:
                    prepare_incremental_build(
                        plan,
                    )
                    display_build_plan(
                        plan,
                    )

                continue

            materialize_artifact(
                artifact_id,
                project_root=project_root,
            )

            execution_plans = execute_artifact_build(
                artifact_id,
                realization=realization,
                project_root=project_root,
                event_sink=messenger.execution_event,
                **product_kwargs,
            )

            for execution_plan in execution_plans:
                _display_manufacturing_result(
                    execution_plan,
                    project_root=project_root,
                    messenger=messenger,
                    product=product if product is not None else DEFAULT_MANUFACTURING_PRODUCT,
                )

        except (
            ConfigError,
            BuildPlanError,
            BuildError,
            StageExecutionError,
        ) as exc:
            if isinstance(exc, StageExecutionError) and not is_expected_stage_failure(exc):
                raise
            failures.append(
                str(exc),
            )

    if failures:
        raise click.ClickException(
            "\n".join(
                failures,
            )
        )


def _rebuild_realization(
    artifact_ids: tuple[str, ...],
    *,
    realization: str,
) -> None:
    """
    Rebuild one selected Realization for the selected Artifacts.

    Independent Artifact rebuilds continue after individual failures.
    After all requested Artifacts have been attempted, any failures are
    reported together as command failure.
    """

    project_root = command_project_root()

    failures: list[str] = []

    for artifact_id in artifact_ids:
        try:
            rebuild_artifact(
                artifact_id,
                realization=realization,
                project_root=project_root,
                event_sink=_display_execution_event,
            )

        except (
            ConfigError,
            BuildPlanError,
            BuildError,
            StageExecutionError,
        ) as exc:
            if isinstance(exc, StageExecutionError) and not is_expected_stage_failure(exc):
                raise
            failures.append(
                str(exc),
            )

    if failures:
        raise click.ClickException(
            "\n".join(
                failures,
            )
        )


def _rebuild_realizations(
    artifact_id: str,
) -> None:
    """
    Rebuild every effective Realization of one Artifact.

    Independent Realization rebuilds continue after individual failures.
    After all requested Realizations have been attempted, any failures are
    reported together as command failure.
    """

    project_root = command_project_root()

    try:
        realizations = get_realization_names(
            artifact_id,
            project_root=project_root,
        )
    except ConfigError as exc:
        raise click.ClickException(
            str(exc),
        ) from exc

    failures: list[str] = []

    for realization in realizations:
        try:
            rebuild_artifact(
                artifact_id,
                realization=realization,
                project_root=project_root,
                event_sink=_display_execution_event,
            )

        except ManufacturingProductUnavailable as exc:
            click.echo(f"{artifact_id} {realization} skipped: {exc}")

        except (
            ConfigError,
            BuildPlanError,
            BuildError,
            StageExecutionError,
        ) as exc:
            if isinstance(exc, StageExecutionError) and not is_expected_stage_failure(exc):
                raise
            failures.append(
                str(exc),
            )

    if failures:
        raise click.ClickException(
            "\n".join(
                failures,
            )
        )


def _execute_realizations(
    artifact_ids: tuple[str, ...],
    *,
    dry_run: bool,
    messenger: SemanticMessenger,
    product: str | None = None,
) -> None:
    """
    Build every effective Realization for the selected Artifacts.

    Normal build execution addresses Artifact + Realization.
    Effective Realization discovery remains owned by configuration.

    Explicit Product selection applies to each selected Realization.
    Omitting Product selection preserves existing engine defaults.

    Mutating build execution materializes each Artifact baseline
    before Realization discovery. Dry-run remains non-mutating.

    Independent Realization builds continue after individual failures.
    After all requested builds have been attempted, failures are
    reported together.
    """

    project_root = command_project_root()

    failures: list[str] = []

    product_kwargs: _ProductKwargs = {"product": product} if product is not None else {}

    for artifact_id in artifact_ids:
        try:
            if not dry_run:
                materialize_artifact(
                    artifact_id,
                    project_root=project_root,
                )

            realizations = get_realization_names(
                artifact_id,
                project_root=project_root,
            )

        except ConfigError as exc:
            failures.append(
                str(exc),
            )
            continue

        for realization in realizations:
            try:
                if dry_run:
                    plans = create_artifact_build_plans(
                        artifact_id,
                        realization=realization,
                        project_root=project_root,
                        **product_kwargs,
                    )

                    for plan in plans:
                        prepare_incremental_build(
                            plan,
                        )
                        display_build_plan(
                            plan,
                        )

                    continue

                execution_plans = execute_artifact_build(
                    artifact_id,
                    realization=realization,
                    project_root=project_root,
                    event_sink=messenger.execution_event,
                    **product_kwargs,
                )

                for execution_plan in execution_plans:
                    _display_manufacturing_result(
                        execution_plan,
                        project_root=project_root,
                        messenger=messenger,
                        product=product if product is not None else DEFAULT_MANUFACTURING_PRODUCT,
                    )

            except ManufacturingProductUnavailable as exc:
                messenger.message(f"{artifact_id} {realization} skipped: {exc}")

            except (
                ConfigError,
                BuildPlanError,
                BuildError,
                StageExecutionError,
            ) as exc:
                if isinstance(exc, StageExecutionError) and not is_expected_stage_failure(exc):
                    raise
                failures.append(
                    str(exc),
                )

    if failures:
        raise click.ClickException(
            "\n".join(
                failures,
            )
        )


def _rebuild_all(
    artifact_ids: tuple[str, ...],
) -> None:
    """
    Rebuild every effective Realization of the selected Artifacts.

    Independent Artifact and Realization rebuilds continue after individual
    failures. After all requested independent rebuilds have been attempted,
    any failures are reported together as command failure.
    """

    project_root = command_project_root()

    failures: list[str] = []

    for artifact_id in artifact_ids:
        try:
            realizations = get_realization_names(
                artifact_id,
                project_root=project_root,
            )
        except ConfigError as exc:
            failures.append(
                str(exc),
            )
            continue

        for realization in realizations:
            try:
                rebuild_artifact(
                    artifact_id,
                    realization=realization,
                    project_root=project_root,
                    event_sink=_display_execution_event,
                )

            except ManufacturingProductUnavailable as exc:
                click.echo(f"{artifact_id} {realization} skipped: {exc}")

            except (
                ConfigError,
                BuildPlanError,
                BuildError,
                StageExecutionError,
            ) as exc:
                if isinstance(exc, StageExecutionError) and not is_expected_stage_failure(exc):
                    raise
                failures.append(
                    str(exc),
                )

    if failures:
        raise click.ClickException(
            "\n".join(
                failures,
            )
        )


# =========================================================
# Build observation
# =========================================================


def _display_execution_event(
    event: ExecutionEvent,
) -> None:
    """
    Present one semantic incremental execution event.

    Build events identify the realized artifact build. Stage events
    identify whether a stage is executing, completed successfully,
    reused from persistent state, or failed.
    """

    if event.kind == "build.started":
        click.echo(f"Building {event.artifact_id} ({event.model_name}/{event.realization})")
        return

    if event.kind == "build.completed":
        click.echo(f"Build completed: {event.artifact_id}")
        return

    if event.kind == "build.failed":
        click.echo(f"Build failed: {event.artifact_id}")
        return

    if event.kind == "stage.started":
        click.echo(f"Stage started: {event.stage_name}")
        return

    if event.kind == "stage.completed":
        click.echo(f"Stage completed: {event.stage_name}")
        return

    if event.kind == "stage.skipped":
        click.echo(f"Stage skipped: {event.stage_name}")
        return

    if event.kind == "stage.failed":
        click.echo(f"Stage failed: {event.stage_name}")


# =========================================================
# Independent stage execution
# =========================================================


def _execute_stage(
    artifact_ids: tuple[str, ...],
    *,
    stage_name: str,
    realization: str | None,
    input_bindings: tuple[str, ...],
    parameter_bindings: tuple[str, ...],
    output_bindings: tuple[str, ...],
    dry_run: bool,
) -> None:
    """
    Execute exactly one declared artifact stage independently.

    Command-line bindings are translated into the typed mappings
    consumed by the engine. Stage-specific semantic validation remains
    the responsibility of the engine.
    """

    if len(artifact_ids) != 1:
        raise click.UsageError("Independent stage execution requires a single artifact.")

    if dry_run:
        raise click.UsageError("--dry-run is not supported with --stage.")

    artifact_id = artifact_ids[0]
    project_root = command_project_root()

    try:
        input_paths = parse_path_bindings(
            input_bindings,
            project_root=Path.cwd(),
        )

        parameter_values = parse_parameter_bindings(
            parameter_bindings,
        )

        output_paths = parse_path_bindings(
            output_bindings,
            project_root=Path.cwd(),
        )

        execute_artifact_stage(
            artifact_id,
            stage_name=stage_name,
            realization=realization,
            project_root=project_root,
            input_paths=input_paths or None,
            parameter_values=parameter_values or None,
            output_paths=output_paths or None,
        )

    except (
        BindingError,
        BuildError,
        StageExecutionError,
    ) as exc:
        if isinstance(exc, StageExecutionError) and not is_expected_stage_failure(exc):
            raise
        raise click.ClickException(str(exc)) from exc


def _manufacturing_result_status(
    execution_plan: ExecutionPlan,
) -> str:
    """
    Return the operator-facing result of successful manufacturing execution.

    ExecutionPlan records the persistent Product states observed before
    execution. A Realization whose persistent Products were already CURRENT
    reused its existing manufacturing result. Any non-current persistent
    Product means work was required to make the requested result current.
    """

    if _execution_plan_status(execution_plan) is ProductState.CURRENT:
        return "current"

    return "built"


def _display_manufacturing_result(
    execution_plan: ExecutionPlan,
    *,
    project_root: Path,
    messenger: SemanticMessenger,
    product: str,
) -> None:
    """
    Present one successful manufacturing result.

    Routine BUILD output emphasizes the Artifact, Realization, whether work
    was required, and the accessible Realization-named 3MF. Canonical Stage
    Product paths remain an engine concern.
    """

    status = _manufacturing_result_status(
        execution_plan,
    )

    if product in DIAGNOSTIC_PRODUCTS:
        model = build_model_registry().get_model(execution_plan.model_name)
        # The execution plan has already selected one declared diagnostic.
        ((stage, spec),) = [
            (stage, spec)
            for stage in model.stages
            for spec in stage.products
            if spec.diagnostic_selector == product
        ]
        published = ProductResolver(project_root=project_root).product_path(
            artifact=execution_plan.artifact_id,
            model=execution_plan.model_name,
            realization=execution_plan.realization,
            stage=stage,
            product=spec,
        )
    else:
        published = artifact_product_path(
            project_root,
            artifact_directory(project_root, execution_plan.artifact_id),
            Path(realization_product_filename(execution_plan.realization, product)),
        )

    messenger.message(
        f"{execution_plan.artifact_id} "
        f"{execution_plan.realization} "
        f"{status} "
        f"{display_path(published, project_root=invocation_directory(project_root))}"
    )


if __name__ == "__main__":
    cli()
