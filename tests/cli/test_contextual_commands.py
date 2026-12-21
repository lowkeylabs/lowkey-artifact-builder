"""Ordinary commands select only the current Artifact in focused contexts."""

# File: tests/cli/test_contextual_commands.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path
from unittest.mock import Mock

import pytest
from click.testing import CliRunner, Result

import lowkey_artifact_builder.cli.cmd_build as cmd_build
import lowkey_artifact_builder.cli.cmd_color as cmd_color
from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.cli.context import command_project_root
from lowkey_artifact_builder.config import get_resolver
from lowkey_artifact_builder.config.context import initialize_library
from lowkey_artifact_builder.engine import (
    BuildPlan,
    BuildPlanError,
    ExecutionPlan,
    create_artifact_build_plans,
)
from lowkey_artifact_builder.engine.artifact_build import ManufacturingProductUnavailable

_SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="8" height="8"/></svg>'
_CONFIGURATION = 'source = "artifact.svg"\noriginal = "originals/customer.svg"\n'


def _artifact(root: Path, name: str) -> Path:
    directory = root / name
    directory.mkdir()
    (directory / "originals").mkdir()
    (directory / "originals" / "customer.svg").write_bytes(_SVG)
    (directory / "artifact.svg").write_bytes(_SVG)
    (directory / "artifact.toml").write_text(_CONFIGURATION, encoding="utf-8")
    (directory / "notes.txt").write_text("keep", encoding="utf-8")
    return directory


def _snapshot(directory: Path) -> dict[Path, bytes | None]:
    return {
        path.relative_to(directory): path.read_bytes() if path.is_file() else None
        for path in directory.rglob("*")
    }


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(cli, list(args))


@pytest.fixture
def library(tmp_path: Path) -> tuple[Path, Path, Path]:
    initialize_library(tmp_path)
    first = _artifact(tmp_path, "design")
    sibling = _artifact(tmp_path, "sibling")
    (tmp_path / "workspace.toml").write_text("[parameters]\nshape_size = 97.0\n", encoding="utf-8")
    return tmp_path, first, sibling


@pytest.mark.parametrize("command", ["show", "config"])
def test_focused_inspection_matches_explicit_library_selection(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    root, first, _ = library
    before = _snapshot(root)
    monkeypatch.chdir(root)
    explicit = _invoke(command, "design", "--realization=shape_coaster")
    assert explicit.exit_code == 0, explicit.output
    monkeypatch.chdir(first)
    focused = _invoke(command, "--realization=shape_coaster")
    assert focused.exit_code == 0, focused.output
    assert focused.output == explicit.output
    assert _snapshot(root) == before


def test_focused_config_modifies_only_current_artifact(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, first, sibling = library
    before = _snapshot(sibling)
    monkeypatch.chdir(first)
    # Workspace precedence survives the focused invocation.
    assert (
        get_resolver("design", realization="shape_coaster", project_root=first)("shape_size")
        == 97.0
    )
    result = _invoke("config", "--realization=shape_coaster", "--parameters=shape_size=89.0")
    assert result.exit_code == 0, result.output
    assert (
        get_resolver("design", realization="shape_coaster", project_root=root)("shape_size") == 89.0
    )
    assert _snapshot(sibling) == before
    annotated = _invoke("config", "--annotate")
    assert annotated.exit_code == 0, annotated.output
    assert "Annotated artifact.toml" in annotated.output
    assert _snapshot(sibling) == before


@pytest.mark.parametrize("library_owned", [False, True])
def test_empty_source_less_configuration_can_be_edited_and_cleaned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, library_owned: bool
) -> None:
    if library_owned:
        initialize_library(tmp_path)
    target = tmp_path / "blank"
    target.mkdir()
    (target / "artifact.toml").touch()
    monkeypatch.chdir(target)
    for args in [
        ("config",),
        ("clean",),
        ("config", "--realization=shape_coaster", "--parameters=shape_size=89.0"),
        ("config", "--annotate"),
    ]:
        result = _invoke(*args)
        assert result.exit_code == 0, result.output
    assert (
        get_resolver("blank", realization="shape_coaster", project_root=target)("shape_size")
        == 89.0
    )


@pytest.mark.parametrize("recolor", [None, "library"])
def test_colors_selects_current_artifact_not_library(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch, recolor: str | None
) -> None:
    root, first, _ = library
    before = _snapshot(root)
    calls: list[tuple[str | None, str | None, str | None, Path]] = []

    def fake_colors(
        artifact_id: str | None, *, realization: str | None, recolor: str | None
    ) -> object:
        calls.append((artifact_id, realization, recolor, command_project_root()))
        return object()

    monkeypatch.setattr(cmd_color, "run_colors", fake_colors)
    monkeypatch.setattr(cmd_color, "display_color_analysis", Mock())
    monkeypatch.chdir(first)
    args = ["colors", "--realization=shape_coaster"]
    if recolor is not None:
        args.append(f"--recolor={recolor}")
    result = _invoke(*args)
    assert result.exit_code == 0, result.output
    assert calls == [("design", "shape_coaster", recolor, root)]
    assert _snapshot(root) == before


@pytest.mark.parametrize(
    "args",
    [
        ("show", "sibling"),
        ("config", "sibling", "--annotate"),
        ("colors", "sibling", "--recolor=library"),
        ("build", "design", "sibling"),
        ("build", "sibling", "--dry-run"),
        ("build", "--build-all"),
        ("build", "--rebuild-all"),
        ("clean", "sibling", "--force"),
    ],
)
def test_focused_conflicting_or_broad_selection_is_refused_before_mutation(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch, args: tuple[str, ...]
) -> None:
    root, first, _ = library
    before = _snapshot(root)
    monkeypatch.chdir(first)
    result = _invoke(*args)
    assert result.exit_code != 0
    assert "Focused Artifact" in result.output or "Library root" in result.output
    assert _snapshot(root) == before


def test_bare_focused_build_executes_only_effective_current_realizations(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, first, _ = library
    execute = Mock(return_value=())
    monkeypatch.setattr(cmd_build, "execute_artifact_build", execute)
    monkeypatch.setattr(
        cmd_build,
        "get_realization_names",
        lambda *args, **kwargs: ("shape_coaster", "shape_ornament"),
    )
    monkeypatch.chdir(first)
    result = _invoke("build")
    assert result.exit_code == 0, result.output
    assert [call.args for call in execute.call_args_list] == [("design",), ("design",)]
    assert [call.kwargs["realization"] for call in execute.call_args_list] == [
        "shape_coaster",
        "shape_ornament",
    ]
    assert all(call.kwargs["project_root"] == root for call in execute.call_args_list)


def test_bare_library_build_remains_status_only(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, _, _ = library
    status = Mock()
    execute = Mock(return_value=())
    monkeypatch.setattr(cmd_build, "_display_build_status", status)
    monkeypatch.setattr(cmd_build, "execute_artifact_build", execute)
    monkeypatch.chdir(root)
    assert _invoke("build").exit_code == 0
    status.assert_called_once_with()
    execute.assert_not_called()


def test_focused_bulk_build_skips_unavailable_format_but_reports_other_failures(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _, first, _ = library
    monkeypatch.chdir(first)
    monkeypatch.setattr(
        cmd_build,
        "get_realization_names",
        lambda *args, **kwargs: ("coin_default", "shape_coaster"),
    )
    execute = Mock(
        side_effect=[ManufacturingProductUnavailable("no SVG"), BuildPlanError("bad plan")]
    )
    monkeypatch.setattr(cmd_build, "execute_artifact_build", execute)
    result = _invoke("build")
    assert result.exit_code != 0
    assert "coin_default skipped" in result.output
    assert "bad plan" in result.output
    assert execute.call_count == 2
    execute.side_effect = ManufacturingProductUnavailable("no SVG")
    result = _invoke("build", "--realization=coin_default")
    assert result.exit_code != 0
    assert "no SVG" in result.output
    assert "skipped" not in result.output


def test_focused_dependency_plan_is_identical_to_library_plan(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, first, sibling = library
    (first / "artifact.toml").write_text(
        _CONFIGURATION
        + '[realizations.coaster]\nvariant = "shape.coaster"\n'
        + "[realizations.coaster.product_dependencies.vector_svg]\n"
        + 'artifact = "sibling"\nrealization = "artwork_default"\n',
        encoding="utf-8",
    )
    plans: list[BuildPlan] = []
    monkeypatch.setattr(cmd_build, "display_build_plan", plans.append)
    before = _snapshot(root)
    monkeypatch.chdir(root)
    explicit = _invoke("build", "design", "--realization=coaster", "--dry-run")
    assert explicit.exit_code == 0, explicit.output
    monkeypatch.chdir(first)
    implicit = _invoke("build", "--realization=coaster", "--dry-run")
    assert implicit.exit_code == 0, implicit.output
    assert len(plans) == 2
    for plan in plans:
        assert plan.artifact_dir == first
        assert plan.project_root == root
        assert plan.resolver("shape_size") == 97.0
        assert tuple(stage.name for stage in plan.stages) == ("structure", "compose")
        assert any(
            dependency.binding.artifact == "sibling" and dependency.path.is_relative_to(sibling)
            for dependency in plan.planned_product_dependencies
        )
    assert plans[0].targets == plans[1].targets
    assert plans[0].planned_product_dependencies == plans[1].planned_product_dependencies
    assert _snapshot(root) == before


def test_standalone_can_plan_self_dependency_but_not_external_sibling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = _artifact(tmp_path, "design")
    _artifact(tmp_path, "sibling")
    plans: list[BuildPlan] = []
    monkeypatch.setattr(cmd_build, "display_build_plan", plans.append)
    monkeypatch.chdir(first)
    before = _snapshot(tmp_path)
    result = _invoke("build", "--realization=shape_coaster", "--dry-run")
    assert result.exit_code == 0, result.output
    assert len(plans) == 1
    assert plans[0].planned_product_dependencies
    assert all(
        dependency.binding.artifact == "design"
        for dependency in plans[0].planned_product_dependencies
    )
    assert _snapshot(tmp_path) == before
    (first / "artifact.toml").write_text(
        _CONFIGURATION
        + '[realizations.coaster]\nvariant = "shape.coaster"\n'
        + "[realizations.coaster.product_dependencies.vector_svg]\n"
        + 'artifact = "sibling"\nrealization = "artwork_default"\n',
        encoding="utf-8",
    )
    before = _snapshot(tmp_path)
    result = _invoke("build", "--realization=coaster", "--dry-run")
    assert result.exit_code != 0
    assert "sibling" in result.output and "context" in result.output
    assert _snapshot(tmp_path) == before


@pytest.mark.parametrize("realization_only", [False, True])
def test_focused_clean_preserves_inputs_notes_and_siblings(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch, realization_only: bool
) -> None:
    root, first, sibling = library
    for directory in (first, sibling):
        for name in ("shape_coaster", "shape_ornament"):
            stage = directory / "shape" / name / "20-compose"
            stage.mkdir(parents=True)
            (stage / "artifact.svg").write_bytes(_SVG)
            (directory / f"{name}.svg").write_bytes(_SVG)
    before_sibling = _snapshot(sibling)
    before_config = (first / "artifact.toml").read_bytes()
    monkeypatch.chdir(first)
    args = ("clean", "--realization=shape_coaster") if realization_only else ("clean",)
    result = _invoke(*args)
    assert result.exit_code == 0, result.output
    assert not (first / "shape" / "shape_coaster").exists()
    assert not (first / "shape_coaster.svg").exists()
    assert (first / "shape_ornament.svg").exists() is realization_only
    assert (first / "artifact.toml").read_bytes() == before_config
    assert (first / "originals" / "customer.svg").read_bytes() == _SVG
    assert (first / "artifact.svg").read_bytes() == _SVG
    assert (first / "notes.txt").read_text() == "keep"
    assert _snapshot(sibling) == before_sibling
    assert not (root / "artifacts").exists()


def test_focused_clean_refuses_an_authored_source_inside_generated_silo(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, first, _ = library
    (first / "shape").mkdir()
    (first / "shape" / "customer.svg").write_bytes(_SVG)
    (first / "artifact.toml").write_text('source = "shape/customer.svg"\n', encoding="utf-8")
    before = _snapshot(root)
    monkeypatch.chdir(first)
    result = _invoke("clean")
    assert result.exit_code != 0
    assert "overlapping Artifact-owned input" in result.output
    assert _snapshot(root) == before


def test_focused_clean_refuses_generated_symlink(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, first, sibling = library
    (first / "shape").symlink_to(sibling, target_is_directory=True)
    before = _snapshot(sibling)
    monkeypatch.chdir(first)
    result = _invoke("clean")
    assert result.exit_code != 0
    assert "escapes" in result.output or "symlink" in result.output
    assert _snapshot(sibling) == before
    assert (first / "shape").is_symlink()
    assert not (root / "artifacts").exists()


def test_coin_has_no_svg_manufacturing_product(
    library: tuple[Path, Path, Path],
) -> None:
    root, _, _ = library
    with pytest.raises(ManufacturingProductUnavailable, match="No unique applicable svg"):
        create_artifact_build_plans(
            "design", realization="coin_default", product="svg", project_root=root
        )


def test_focused_build_result_path_is_relative_to_invocation(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, first, _ = library
    execution = ExecutionPlan(
        artifact_id="design", model_name="shape", realization="shape_coaster", stages=()
    )
    monkeypatch.setattr(cmd_build, "execute_artifact_build", Mock(return_value=(execution,)))
    monkeypatch.chdir(root)
    explicit = _invoke("build", "design", "--realization=shape_coaster")
    assert explicit.exit_code == 0, explicit.output
    assert "current design/shape_coaster.svg" in explicit.output
    monkeypatch.chdir(first)
    focused = _invoke("build", "--realization=shape_coaster")
    assert focused.exit_code == 0, focused.output
    assert "current shape_coaster.svg" in focused.output


def test_focused_build_cannot_publish_over_working_source(
    library: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, first, _ = library
    (first / "artifact.toml").write_text(
        _CONFIGURATION + '[realizations.artifact]\nvariant = "shape.coaster"\n',
        encoding="utf-8",
    )
    before = _snapshot(root)
    monkeypatch.chdir(first)
    result = _invoke("build", "--realization=artifact")
    assert result.exit_code != 0
    assert "overlapping Artifact-owned input" in result.output
    assert _snapshot(root) == before
