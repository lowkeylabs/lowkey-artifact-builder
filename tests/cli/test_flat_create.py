"""Flat CREATE establishes editable ownership without manufacturing."""

# File: tests/cli/test_flat_create.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import tomllib
from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config.context import ContextKind, initialize_library, resolve_context


@pytest.mark.parametrize("suffix", [".svg", ".PNG"])
def test_flat_library_create_preserves_filename_and_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, suffix: str
) -> None:
    initialize_library(tmp_path)
    source = tmp_path / f"Customer Design{suffix}"
    source.write_bytes(b"source artwork")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["create", f"--source={source.name}", "--artifact-id=design"])
    assert result.exit_code == 0, result.output
    target = tmp_path / "design"
    working = target / f"artifact{suffix.lower()}"
    original = target / "originals" / source.name
    assert tomllib.loads((target / "artifact.toml").read_text()) == {
        "source": working.name,
        "original": f"originals/{source.name}",
    }
    assert source.read_bytes() == original.read_bytes() == working.read_bytes()
    working.write_bytes(b"edited working source")
    assert original.read_bytes() == b"source artwork"
    assert resolve_context(target).kind is ContextKind.LIBRARY_ARTIFACT
    assert not (tmp_path / "artifacts").exists()
    assert not (tmp_path / "originals").exists()
    assert not (target / "shape").exists()


def test_flat_library_source_less_create_is_materialized(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_library(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["create", "--artifact-id=blank"])
    assert result.exit_code == 0, result.output
    target = tmp_path / "blank"
    assert tomllib.loads((target / "artifact.toml").read_text()) == {}
    assert {path.name for path in target.iterdir()} == {"artifact.toml"}
    assert resolve_context(tmp_path).artifact_ids == ("blank",)


@pytest.mark.parametrize("response", ["n\n", ""])
def test_standalone_declined_or_unanswered_never_initializes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, response: str
) -> None:
    root = tmp_path / "design"
    root.mkdir()
    source = root / "customer.svg"
    source.write_bytes(b"svg")
    monkeypatch.chdir(root)
    result = CliRunner().invoke(cli, ["create", "--source=customer.svg"], input=response)
    assert result.exit_code != 0
    assert tuple(root.iterdir()) == (source,)
    assert source.read_bytes() == b"svg"


def test_confirmed_standalone_uses_current_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "design"
    root.mkdir()
    external = tmp_path / "original.svg"
    external.write_bytes(b"external")
    monkeypatch.chdir(root)
    result = CliRunner().invoke(cli, ["create", f"--source={external}"], input="y\n")
    assert result.exit_code == 0, result.output
    context = resolve_context(root)
    assert context.kind is ContextKind.STANDALONE_ARTIFACT
    assert context.artifact_id == "design"
    assert context.library_root is None
    assert (root / "originals" / external.name).read_bytes() == external.read_bytes()
    assert (root / "artifact.svg").read_bytes() == b"external"
    assert not (root / "design").exists()


def test_standalone_rejects_conflicting_explicit_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "customer.svg"
    source.write_bytes(b"svg")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(
        cli, ["create", "--source=customer.svg", "--artifact-id=other"], input="y\n"
    )
    assert result.exit_code != 0
    assert tuple(tmp_path.iterdir()) == (source,)


def test_flat_batch_preflight_rejects_collision_without_partial_registration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_library(tmp_path)
    (tmp_path / "a.svg").write_bytes(b"a")
    (tmp_path / "b.svg").write_bytes(b"b")
    (tmp_path / "B").mkdir()
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["create", "--all-sources"])
    assert result.exit_code != 0
    assert not (tmp_path / "a").exists()
    assert (tmp_path / "B").is_dir()
    assert not (tmp_path / "B" / "artifact.toml").exists()


def test_flat_batch_creates_distinct_children(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_library(tmp_path)
    (tmp_path / "a.svg").write_bytes(b"same")
    (tmp_path / "b.svg").write_bytes(b"same")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["create", "--all-sources"])
    assert result.exit_code == 0, result.output
    assert resolve_context(tmp_path).artifact_ids == ("a", "b")
    assert (tmp_path / "a" / "originals" / "a.svg").read_bytes() == b"same"
    assert (tmp_path / "b" / "originals" / "b.svg").read_bytes() == b"same"


def test_flat_existing_artifact_cannot_be_recreated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_library(tmp_path)
    source = tmp_path / "design.svg"
    source.write_bytes(b"original")
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    assert runner.invoke(cli, ["create", "--source=design.svg"]).exit_code == 0
    source.write_bytes(b"replacement")
    result = runner.invoke(cli, ["create", "--source=design.svg"])
    assert result.exit_code != 0
    target = tmp_path / "design"
    assert (target / "originals" / "design.svg").read_bytes() == b"original"
    assert (target / "artifact.svg").read_bytes() == b"original"
    monkeypatch.chdir(target)
    result = runner.invoke(cli, ["create", f"--source={source}"])
    assert result.exit_code != 0
    assert (target / "artifact.svg").read_bytes() == b"original"


def test_flat_create_preserves_unrelated_path_on_collision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "customer.svg"
    source.write_bytes(b"svg")
    unrelated = tmp_path / "artifact.svg"
    unrelated.write_bytes(b"unrelated")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["create", "--source=customer.svg"], input="y\n")
    assert result.exit_code != 0
    assert unrelated.read_bytes() == b"unrelated"
    assert not (tmp_path / "artifact.toml").exists()
    assert not (tmp_path / "originals").exists()


def test_flat_create_copy_failure_leaves_no_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import shutil

    initialize_library(tmp_path)
    source = tmp_path / "customer.svg"
    source.write_bytes(b"svg")
    monkeypatch.chdir(tmp_path)

    def fail_copy(*args: object, **kwargs: object) -> None:
        raise OSError("simulated copy failure")

    monkeypatch.setattr(shutil, "copyfileobj", fail_copy)
    result = CliRunner().invoke(cli, ["create", "--source=customer.svg"])
    assert result.exit_code != 0
    assert "simulated copy failure" in result.output
    assert source.read_bytes() == b"svg"
    assert not (tmp_path / "customer").exists()
    assert resolve_context(tmp_path).artifact_ids == ()


def test_standalone_git_warning_and_decline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".git").mkdir()
    (tmp_path / "customer.svg").touch()
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["create", "--source=customer.svg"], input="n\n")
    assert result.exit_code != 0
    assert "Git working tree" in result.output
    assert not (tmp_path / "artifact.toml").exists()
