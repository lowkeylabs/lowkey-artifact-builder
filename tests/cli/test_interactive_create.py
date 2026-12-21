"""CREATE routes native selections through existing Artifact ownership rules."""

# File: tests/cli/test_interactive_create.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import tomllib
from pathlib import Path
from unittest.mock import Mock

import pytest
from click.testing import CliRunner, Result

from lowkey_artifact_builder.application.windows_dialog import SourceSelectionError
from lowkey_artifact_builder.cli import cmd_create
from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config.context import initialize_library


def _invoke(*args: str, input: str | None = None) -> Result:
    return CliRunner().invoke(cli, ["create", *args], input=input)


def _root(tmp_path: Path, context: str, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "designs"
    root.mkdir()
    if context == "library":
        initialize_library(root)
    elif context == "legacy":
        (root / "originals").mkdir()
        (root / "artifacts").mkdir()
    monkeypatch.chdir(root)
    return root


def _snapshot(root: Path) -> dict[Path, bytes | None]:
    return {
        p.relative_to(root): p.read_bytes() if p.is_file() else None
        for p in root.rglob("*")
    }


@pytest.mark.parametrize(("alias", "suffix"), [("downloads", ".SVG"), ("pictures", ".png")])
@pytest.mark.parametrize("explicit_id", [True, False])
def test_library_selected_source_copies_bytes_and_preserves_filename(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, alias: str, suffix: str, explicit_id: bool
) -> None:
    root = _root(tmp_path, "library", monkeypatch)
    selected = tmp_path / f"José's surf design{suffix}"
    selected.write_bytes(b"source artwork")
    dialog = Mock(return_value=selected)
    monkeypatch.setattr(cmd_create, "select_source", dialog)
    args = [f"--source={alias}"]
    if explicit_id:
        args.append("--artifact-id=leonard-surfer")
    result = _invoke(*args)
    assert result.exit_code == 0, result.output
    dialog.assert_called_once_with(alias)
    target = root / ("leonard-surfer" if explicit_id else selected.stem)
    document = tomllib.loads((target / "artifact.toml").read_text(encoding="utf-8"))
    assert document == {
        "source": f"artifact{suffix.lower()}",
        "original": f"originals/{selected.name}",
    }
    assert (target / document["source"]).read_bytes() == selected.read_bytes()
    assert (target / document["original"]).read_bytes() == selected.read_bytes()
    (target / document["source"]).write_bytes(b"edited")
    assert selected.read_bytes() == (target / document["original"]).read_bytes() == b"source artwork"
    assert not (target / "shape").exists()
    assert not (root / "artifacts").exists()


@pytest.mark.parametrize("confirmation", ["y\n", "n\n", ""])
def test_standalone_selection_requires_confirmation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, confirmation: str
) -> None:
    root = _root(tmp_path, "standalone", monkeypatch)
    source = tmp_path / "customer.svg"
    source.write_bytes(b"art")
    monkeypatch.setattr(cmd_create, "select_source", Mock(return_value=source))
    result = _invoke("--source=downloads", input=confirmation)
    assert source.read_bytes() == b"art"
    if confirmation == "y\n":
        assert result.exit_code == 0, result.output
        assert (root / "artifact.svg").read_bytes() == b"art"
        assert (root / "originals" / source.name).read_bytes() == b"art"
        assert not (root / source.stem).exists()
    else:
        assert result.exit_code != 0
        assert not list(root.iterdir())


@pytest.mark.parametrize("context", ["library", "standalone", "legacy"])
def test_cancelled_selection_is_successful_no_op(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, context: str
) -> None:
    root = _root(tmp_path, context, monkeypatch)
    before = _snapshot(root)
    dialog = Mock(return_value=None)
    monkeypatch.setattr(cmd_create, "select_source", dialog)
    result = _invoke("--source=pictures")
    assert result.exit_code == 0, result.output
    assert "cancelled" in result.output.lower()
    dialog.assert_called_once_with("pictures")
    assert _snapshot(root) == before


def test_native_host_error_is_actionable_and_does_not_initialize(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _root(tmp_path, "standalone", monkeypatch)
    dialog = Mock(side_effect=SourceSelectionError("WSL and wslpath required"))
    monkeypatch.setattr(cmd_create, "select_source", dialog)
    result = _invoke("--source=downloads")
    assert result.exit_code != 0
    assert "WSL and wslpath required" in result.output
    assert not list(root.iterdir())


@pytest.mark.parametrize("invalid", ["missing", "unsupported", "relative", "symlink"])
def test_selected_path_is_validated_before_artifact_creation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, invalid: str
) -> None:
    root = _root(tmp_path, "library", monkeypatch)
    source = tmp_path / "customer.svg"
    if invalid == "unsupported":
        source = tmp_path / "customer.txt"
        source.write_bytes(b"text")
    elif invalid == "relative":
        source = Path("customer.svg")
    elif invalid == "symlink":
        actual = tmp_path / "actual.svg"
        actual.write_bytes(b"art")
        source.symlink_to(actual)
    before = _snapshot(root)
    monkeypatch.setattr(cmd_create, "select_source", Mock(return_value=source))
    result = _invoke("--source=downloads")
    assert result.exit_code != 0
    assert _snapshot(root) == before


def test_literal_path_under_alias_named_directory_does_not_open_dialog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _root(tmp_path, "library", monkeypatch)
    (root / "downloads").mkdir()
    source = root / "downloads" / "art.svg"
    source.write_bytes(b"literal")
    dialog = Mock()
    monkeypatch.setattr(cmd_create, "select_source", dialog)
    result = _invoke("--source=./downloads/art.svg")
    assert result.exit_code == 0, result.output
    dialog.assert_not_called()
    assert source.read_bytes() == (root / "art" / "artifact.svg").read_bytes()


def test_explicit_literal_path_named_like_alias_still_requires_supported_extension(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _root(tmp_path, "library", monkeypatch)
    source = root / "pictures"
    source.write_bytes(b"not a supported extension")
    before = _snapshot(root)
    dialog = Mock()
    monkeypatch.setattr(cmd_create, "select_source", dialog)
    result = _invoke("--source=./pictures")
    assert result.exit_code != 0
    assert "PNG or SVG" in result.output
    dialog.assert_not_called()
    assert _snapshot(root) == before


def test_selected_source_cannot_overwrite_existing_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _root(tmp_path, "library", monkeypatch)
    original = tmp_path / "design.svg"
    original.write_bytes(b"first")
    assert _invoke(f"--source={original}", "--artifact-id=Design").exit_code == 0
    selected = tmp_path / "replacement.svg"
    selected.write_bytes(b"second")
    monkeypatch.setattr(cmd_create, "select_source", Mock(return_value=selected))
    before = _snapshot(root)
    result = _invoke("--source=downloads", "--artifact-id=design")
    assert result.exit_code != 0
    assert _snapshot(root) == before
    assert selected.read_bytes() == b"second"


@pytest.mark.parametrize("case", ["existing", "batch", "conflicting-id"])
def test_invalid_command_scope_is_rejected_before_opening_dialog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    root = _root(tmp_path, "standalone", monkeypatch)
    args = ["--source=pictures"]
    if case == "existing":
        (root / "artifact.toml").touch()
    elif case == "batch":
        args.append("--all-sources")
    else:
        args.append("--artifact-id=other")
    before = _snapshot(root)
    dialog = Mock()
    monkeypatch.setattr(cmd_create, "select_source", dialog)
    result = _invoke(*args)
    assert result.exit_code != 0
    dialog.assert_not_called()
    assert _snapshot(root) == before


def test_legacy_selected_file_is_copied_not_moved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _root(tmp_path, "legacy", monkeypatch)
    source = tmp_path / "Customer Design.PNG"
    source.write_bytes(b"art")
    monkeypatch.setattr(cmd_create, "select_source", Mock(return_value=source))
    result = _invoke("--source=downloads", "--artifact-id=design")
    assert result.exit_code == 0, result.output
    assert (root / "originals" / "design.png").read_bytes() == source.read_bytes() == b"art"
    assert not list((root / "artifacts").iterdir())
    before = _snapshot(root)
    result = _invoke("--source=downloads", "--artifact-id=DESIGN")
    assert result.exit_code != 0
    assert _snapshot(root) == before
    assert source.read_bytes() == b"art"


def test_legacy_selected_copy_failure_preserves_external_and_registry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _root(tmp_path, "legacy", monkeypatch)
    source = tmp_path / "art.svg"
    source.write_bytes(b"art")
    monkeypatch.setattr(cmd_create, "select_source", Mock(return_value=source))
    before = _snapshot(root)
    monkeypatch.setattr(cmd_create.os, "link", Mock(side_effect=OSError("copy publication failed")))
    result = _invoke("--source=downloads", "--artifact-id=design")
    assert result.exit_code != 0
    assert "copy publication failed" in result.output
    assert _snapshot(root) == before
    assert source.read_bytes() == b"art"
