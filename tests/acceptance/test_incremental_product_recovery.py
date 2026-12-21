"""
End-to-end acceptance tests for incremental product recovery.

These tests verify that persistent products cannot be reused when their
materialized filesystem state no longer agrees with successful completion
metadata.

Missing or invalid persistent products require their producing stage to
execute again. Downstream stages whose required build context is unchanged
remain reusable when their own persistent state remains valid.

Successful incremental execution repairs the damaged realization and
restores full reuse.
"""
# File: tests/acceptance/test_incremental_product_recovery.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config import materialize_artifact
from lowkey_artifact_builder.engine import (
    BuildPlan,
    PlannedStage,
    create_build_plans,
    execute_dependency_build,
    plan_dependency_build,
)
from lowkey_artifact_builder.model.specs import ProductRef

# =========================================================
# Helpers
# =========================================================


def _configure_artifact(
    *,
    project_root: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Create and materialize the acceptance Artifact.

    The repository's known-good nydeli artwork is copied into the
    isolated project, ingested through the public CREATE workflow, and
    then materialized into its baseline Artifact workspace before direct
    engine planning.
    """

    repository_root = Path(__file__).resolve().parents[2]

    fixture_source = repository_root / "tests" / "assets" / "nydeli-clean.png"

    assert fixture_source.is_file(), f"Acceptance artwork does not exist: {fixture_source}"

    (project_root / "originals").mkdir(exist_ok=True)
    (project_root / "artifacts").mkdir(exist_ok=True)
    source = project_root / "nydeli-clean.png"

    shutil.copy2(
        fixture_source,
        source,
    )

    monkeypatch.chdir(
        project_root,
    )

    runner = CliRunner()

    create_result = runner.invoke(
        cli,
        [
            "create",
            "--artifact-id=nydeli",
            "--source=nydeli-clean.png",
        ],
    )

    assert create_result.exit_code == 0, (
        f"Artifact creation failed:\n{create_result.output}\n{create_result.exception!r}"
    )

    materialize_artifact(
        "nydeli",
        project_root=project_root,
    )


def _create_plan(
    project_root: Path,
    *,
    stage: str = "vector",
    product: str = "manifest",
) -> BuildPlan:
    """
    Return the BuildPlan targeting one explicit Artwork Product.
    """

    target = ProductRef(
        artifact="nydeli",
        model="artwork",
        realization="artwork_default",
        stage=stage,
        product=product,
    )

    plans = create_build_plans(
        "nydeli",
        realization="artwork_default",
        targets=(target,),
        project_root=project_root,
    )

    assert len(plans) == 1

    plan = plans[0]

    assert plan.artifact_id == "nydeli"
    assert plan.model_name == "artwork"
    assert plan.realization_name == "artwork_default"

    return plan


def _required_stage_names(
    plan: BuildPlan,
) -> tuple[str, ...]:
    """
    Return stages requiring dependency-aware incremental execution.
    """

    execution_plan = plan_dependency_build(
        plan,
    )

    return tuple(execution.stage_name for execution in execution_plan.required_stages)


def _stage(
    plan: BuildPlan,
    name: str,
) -> PlannedStage:
    """
    Return one realized stage by name.
    """

    matches = tuple(stage for stage in plan.stages if stage.name == name)

    assert len(matches) == 1, f"Expected exactly one stage named {name!r}, found {len(matches)}."

    return matches[0]


# =========================================================
# Missing product detection
# =========================================================


@pytest.mark.slow
def test_missing_persistent_product_requires_producing_stage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A missing persistent product invalidates its producing stage.
    """

    project_root = tmp_path

    _configure_artifact(
        project_root=project_root,
        monkeypatch=monkeypatch,
    )

    plan = _create_plan(
        project_root,
    )

    execute_dependency_build(
        plan,
    )

    assert (
        _required_stage_names(
            plan,
        )
        == ()
    )

    stage = _stage(
        plan,
        "vector",
    )

    assert stage.products

    missing = stage.products[0].path

    assert missing.is_file()

    missing.unlink()

    required = _required_stage_names(
        plan,
    )

    assert stage.name in required


# =========================================================
# Recovery scope
# =========================================================


@pytest.mark.slow
def test_missing_product_does_not_invalidate_unchanged_downstream_context(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Product loss alone does not change required downstream provenance.

    The producing stage must execute because its persistent product is
    absent, while downstream stages remain reusable when their own
    products and required fingerprints remain current.
    """

    project_root = tmp_path

    _configure_artifact(
        project_root=project_root,
        monkeypatch=monkeypatch,
    )

    plan = _create_plan(
        project_root,
        stage="package",
        product="artifact",
    )

    execute_dependency_build(
        plan,
    )

    vector_plan = _create_plan(
        project_root,
    )

    stage = _stage(
        vector_plan,
        "vector",
    )

    assert stage.products

    stage.products[0].path.unlink()

    vector_required = _required_stage_names(
        vector_plan,
    )

    assert stage.name in vector_required

    # Repair the missing producer Product.
    rebuilt = execute_dependency_build(
        vector_plan,
    )

    rebuilt_names = tuple(execution.stage_name for execution in rebuilt.required_stages)

    assert stage.name in rebuilt_names
    assert all(product.path.is_file() for product in stage.products)

    # The producer is now reusable.
    assert _required_stage_names(vector_plan) == ()

    # Its restored build context must not invalidate completed consumers.
    required = _required_stage_names(
        plan,
    )

    descendants = {
        candidate.name for candidate in plan.stages if candidate.name in {"extrude", "package"}
    }

    assert descendants == {"extrude", "package"}

    for descendant in descendants:
        assert descendant not in required


# =========================================================
# Product recovery
# =========================================================


@pytest.mark.slow
def test_missing_product_real_rebuild_repairs_and_reconverges(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Incremental execution recreates a missing product and restores reuse.
    """

    project_root = tmp_path

    _configure_artifact(
        project_root=project_root,
        monkeypatch=monkeypatch,
    )

    plan = _create_plan(
        project_root,
    )

    execute_dependency_build(
        plan,
    )

    stage = _stage(
        plan,
        "vector",
    )

    assert stage.products

    missing = stage.products[0].path

    assert missing.is_file()

    missing.unlink()

    required_before = _required_stage_names(
        plan,
    )

    assert stage.name in required_before

    rebuilt = execute_dependency_build(
        plan,
    )

    rebuilt_names = tuple(execution.stage_name for execution in rebuilt.required_stages)

    assert rebuilt_names == required_before

    assert missing.is_file()

    assert (
        _required_stage_names(
            plan,
        )
        == ()
    )

    second = execute_dependency_build(
        plan,
    )

    assert second.required_stages == ()
