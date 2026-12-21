"""Operator-controlled copy-first Library migration."""

# File: tests/cli/test_legacy_migration.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config.context import ContextKind, initialize_library, resolve_context


def _legacy(tmp_path: Path) -> Path:
    source = tmp_path / "legacy"
    source.mkdir()
    (source / "originals").mkdir()
    (source / "originals" / "design.svg").write_bytes(b"<svg/>")
    return source


def test_migration_preview_has_no_side_effects_and_apply_is_explicit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _legacy(tmp_path)
    monkeypatch.chdir(source)
    runner = CliRunner()
    result = runner.invoke(cli, ["migrate", "--destination=../flat"])
    assert result.exit_code == 0, result.output
    assert "Preview only" in result.output
    assert "design" in result.output
    assert not (tmp_path / "flat").exists()
    assert {path.name for path in tmp_path.iterdir()} == {"legacy"}
    assert resolve_context(source).kind is ContextKind.LEGACY_LIBRARY

    result = runner.invoke(cli, ["migrate", "--destination=../flat", "--apply"])
    assert result.exit_code == 0, result.output
    destination = tmp_path / "flat"
    assert resolve_context(destination).artifact_ids == ("design",)
    assert (destination / "design" / "artifact.svg").read_bytes() == b"<svg/>"
    assert (source / "originals" / "design.svg").read_bytes() == b"<svg/>"
    assert resolve_context(source).kind is ContextKind.LEGACY_LIBRARY
    assert "rebuild" in result.output.lower()

    repeated = runner.invoke(cli, ["migrate", "--destination=../flat", "--apply"])
    assert repeated.exit_code != 0
    assert "already exists" in repeated.output
    assert (destination / "design" / "artifact.svg").read_bytes() == b"<svg/>"


@pytest.mark.parametrize("kind", ["unknown", "flat"])
def test_migrate_refuses_nonlegacy_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    root = tmp_path / "source"
    root.mkdir()
    if kind == "flat":
        initialize_library(root)
    monkeypatch.chdir(root)
    result = CliRunner().invoke(cli, ["migrate", "--destination=../destination", "--apply"])
    assert result.exit_code != 0
    assert "legacy Library" in result.output
    assert not (tmp_path / "destination").exists()


def test_migration_refuses_existing_destination_without_adopting_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _legacy(tmp_path)
    destination = tmp_path / "flat"
    destination.mkdir()
    unrelated = destination / "keep.txt"
    unrelated.write_text("keep", encoding="utf-8")
    monkeypatch.chdir(source)
    result = CliRunner().invoke(cli, ["migrate", f"--destination={destination}", "--apply"])
    assert result.exit_code != 0
    assert "already exists" in result.output
    assert tuple(destination.iterdir()) == (unrelated,)
    assert unrelated.read_text(encoding="utf-8") == "keep"


def test_migration_refuses_nested_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _legacy(tmp_path)
    monkeypatch.chdir(source)
    result = CliRunner().invoke(cli, ["migrate", "--destination=flat", "--apply"])
    assert result.exit_code != 0
    assert "outside" in result.output
    assert not (source / "flat").exists()


def test_git_destination_requires_explicit_acknowledgment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _legacy(tmp_path)
    repository = tmp_path / "repo"
    repository.mkdir()
    (repository / ".git").mkdir()
    monkeypatch.chdir(source)
    destination = repository / "flat"
    args = ["migrate", f"--destination={destination}", "--apply"]
    runner = CliRunner()
    refused = runner.invoke(cli, args)
    assert refused.exit_code != 0
    assert "--allow-git" in refused.output
    assert not destination.exists()
    accepted = runner.invoke(cli, [*args, "--allow-git"])
    assert accepted.exit_code == 0, accepted.output
    assert resolve_context(destination).kind is ContextKind.LIBRARY
