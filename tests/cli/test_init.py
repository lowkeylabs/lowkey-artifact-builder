"""Public initialization and non-destructive context enforcement."""

# File: tests/cli/test_init.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import tomllib
from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli


def test_init_writes_only_explicit_identity_and_is_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    first = runner.invoke(cli, ["init"])
    assert first.exit_code == 0, first.output
    marker = tmp_path / ".artifact-library.toml"
    assert tomllib.loads(marker.read_text(encoding="utf-8")) == {"schema_version": 1}
    before = marker.stat().st_mtime_ns
    second = runner.invoke(cli, ["init"])
    assert second.exit_code == 0, second.output
    assert marker.stat().st_mtime_ns == before
    assert tuple(tmp_path.iterdir()) == (marker,)


@pytest.mark.parametrize("confirmation", ["n\n", ""])
def test_init_in_git_tree_requires_acknowledgment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, confirmation: str
) -> None:
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["init"], input=confirmation)
    assert result.exit_code != 0
    assert "git working tree" in result.output.lower()
    assert {path.name for path in tmp_path.iterdir()} == {".git"}


def test_explicit_git_acknowledgment_allows_init(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["init", "--allow-git"])
    assert result.exit_code == 0, result.output
    assert "warning" in result.output.lower()
    assert (tmp_path / ".artifact-library.toml").is_file()


@pytest.mark.parametrize("existing", ["legacy", "artifact", "malformed", "child"])
def test_init_never_adopts_or_overwrites_existing_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, existing: str
) -> None:
    marker = tmp_path / ".artifact-library.toml"
    if existing == "legacy":
        (tmp_path / "originals").mkdir()
        (tmp_path / "originals" / "existing.artifact").touch()
    elif existing == "artifact":
        (tmp_path / "artifact.toml").touch()
    elif existing == "malformed":
        marker.write_text("schema_version = 99\n", encoding="utf-8")
    else:
        (tmp_path / "child").mkdir()
        (tmp_path / "child" / "artifact.toml").touch()
    monkeypatch.chdir(tmp_path)
    before = tuple(sorted(tmp_path.rglob("*")))
    result = CliRunner().invoke(cli, ["init"])
    assert result.exit_code != 0
    assert tuple(sorted(tmp_path.rglob("*"))) == before
    if existing == "malformed":
        assert marker.read_text(encoding="utf-8") == "schema_version = 99\n"
    else:
        assert not marker.exists()


def test_init_in_library_subfolder_refuses_nested_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".artifact-library.toml").write_text("schema_version = 1\n", encoding="utf-8")
    child = tmp_path / "unmanaged"
    child.mkdir()
    monkeypatch.chdir(child)
    result = CliRunner().invoke(cli, ["init"])
    assert result.exit_code != 0
    assert not list(child.iterdir())


@pytest.mark.parametrize(
    "args",
    [
        ["create", "--source=customer.svg"],
        ["create", "--artifact-id=blank"],
        ["create", "--all-sources"],
        ["build", "customer", "--realization=shape_coaster"],
        ["build", "customer", "--stage=structure", "--realization=shape_coaster"],
        ["config", "customer", "--annotate"],
        ["clean", "--force"],
        ["colors", "--recolor=library"],
    ],
)
def test_unknown_context_cannot_mutate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, args: list[str]
) -> None:
    source = tmp_path / "customer.svg"
    source.write_bytes(b"customer artwork")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, args)
    assert result.exit_code != 0
    assert "artifact init" in result.output.lower()
    assert tuple(tmp_path.iterdir()) == (source,)
    assert source.read_bytes() == b"customer artwork"


def test_empty_flat_library_never_creates_legacy_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "customer.svg"
    source.write_bytes(b"customer artwork")
    marker = tmp_path / ".artifact-library.toml"
    marker.write_text("schema_version = 1\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    result = runner.invoke(cli, ["build", "customer"])
    assert result.exit_code != 0
    assert "not defined" in result.output
    for args in (["build"], ["show"], ["clean", "--force"]):
        result = runner.invoke(cli, args)
        assert result.exit_code == 0, result.output
        if args == ["show"]:
            assert "No Artifacts found" in result.output
            assert "originals" not in result.output
    assert set(tmp_path.iterdir()) == {marker, source}


def test_existing_legacy_intake_is_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    originals = tmp_path / "originals"
    originals.mkdir()
    (originals / "existing.artifact").touch()
    source = tmp_path / "customer.svg"
    source.write_bytes(b"customer artwork")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["create", "--source=customer.svg"])
    assert result.exit_code == 0, result.output
    assert (originals / "customer.svg").read_bytes() == b"customer artwork"
    assert not source.exists()
    assert not (tmp_path / "artifacts").exists()
    assert not (tmp_path / ".artifact-library.toml").exists()
