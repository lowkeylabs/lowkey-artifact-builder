"""CREATE initializes an editable, inactive Model parameter reference."""

# File: tests/cli/test_create_annotation.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import tomllib
from pathlib import Path
from unittest.mock import Mock

import pytest
from click.testing import CliRunner, Result
from tomlkit.toml_document import TOMLDocument

from lowkey_artifact_builder.application import intake
from lowkey_artifact_builder.cli import cmd_create
from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.config.context import initialize_library

_BEGIN = "# BEGIN MODEL PARAMETER REFERENCE"
_END = "# END MODEL PARAMETER REFERENCE"


def _invoke(*args: str, input: str | None = None) -> Result:
    return CliRunner().invoke(cli, ["create", *args], input=input)


def _snapshot(root: Path) -> dict[Path, bytes | None]:
    return {
        path.relative_to(root): path.read_bytes() if path.is_file() else None
        for path in root.rglob("*")
    }


@pytest.mark.parametrize("suffix", [".svg", ".png"])
@pytest.mark.parametrize("flags", [(), ("--annotate",), ("--no-annotate",)])
def test_create_reference_is_inactive_and_optional(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, suffix: str, flags: tuple[str, ...]
) -> None:
    initialize_library(tmp_path)
    monkeypatch.chdir(tmp_path)
    source = tmp_path / f"customer{suffix}"
    source.write_bytes(b"artwork")
    result = _invoke(f"--source={source.name}", "--artifact-id=design", *flags)
    assert result.exit_code == 0, result.output
    target = tmp_path / "design"
    contents = (target / "artifact.toml").read_text(encoding="utf-8")
    assert tomllib.loads(contents) == {
        "source": f"artifact{suffix}",
        "original": f"originals/{source.name}",
    }
    if "--no-annotate" in flags:
        assert _BEGIN not in contents
        assert _END not in contents
    else:
        assert contents.count(_BEGIN) == contents.count(_END) == 1
        assert "# shape_outer_ridge_width = " in contents
        assert "# shape_inner_ridge_width = " in contents
        assert "# shape_top_border_label_text = " in contents
        assert "# shape_bottom_border_label_text = " in contents
        assert "# shape_border_label_max_glyph_height = " in contents
        assert "# shape_label_color = " in contents
    assert {path.name for path in target.iterdir()} == {
        "artifact.toml",
        f"artifact{suffix}",
        "originals",
    }
    assert source.read_bytes() == b"artwork"


@pytest.mark.parametrize("flags", [(), ("--no-annotate",)])
def test_source_less_create_annotation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, flags: tuple[str, ...]
) -> None:
    initialize_library(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = _invoke("--artifact-id=blank", *flags)
    assert result.exit_code == 0, result.output
    target = tmp_path / "blank"
    contents = (target / "artifact.toml").read_text(encoding="utf-8")
    assert tomllib.loads(contents) == {}
    assert (_BEGIN in contents) == ("--no-annotate" not in flags)
    assert {path.name for path in target.iterdir()} == {"artifact.toml"}


@pytest.mark.parametrize("flags", [(), ("--no-annotate",)])
def test_confirmed_standalone_annotation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, flags: tuple[str, ...]
) -> None:
    root = tmp_path / "design"
    root.mkdir()
    source = tmp_path / "customer.svg"
    source.write_bytes(b"art")
    monkeypatch.chdir(root)
    result = _invoke(f"--source={source}", *flags, input="y\n")
    assert result.exit_code == 0, result.output
    contents = (root / "artifact.toml").read_text(encoding="utf-8")
    assert tomllib.loads(contents) == {
        "source": "artifact.svg",
        "original": "originals/customer.svg",
    }
    assert (_BEGIN in contents) == ("--no-annotate" not in flags)


@pytest.mark.parametrize("flags", [(), ("--no-annotate",)])
def test_interactive_selection_uses_annotation_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, flags: tuple[str, ...]
) -> None:
    root = tmp_path / "library"
    root.mkdir()
    initialize_library(root)
    source = tmp_path / "customer.png"
    source.write_bytes(b"art")
    monkeypatch.chdir(root)
    monkeypatch.setattr(cmd_create, "select_source", Mock(return_value=source))
    result = _invoke("--source=downloads", *flags)
    assert result.exit_code == 0, result.output
    contents = (root / "customer" / "artifact.toml").read_text(encoding="utf-8")
    assert (_BEGIN in contents) == ("--no-annotate" not in flags)
    assert tomllib.loads(contents) == {
        "source": "artifact.png",
        "original": "originals/customer.png",
    }


def test_batch_renders_one_shared_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_library(tmp_path)
    monkeypatch.chdir(tmp_path)
    for name in ("first.svg", "second.png"):
        (tmp_path / name).write_bytes(b"art")
    renderer = Mock(wraps=intake.render_model_parameter_reference)
    monkeypatch.setattr(intake, "render_model_parameter_reference", renderer)
    result = _invoke("--all-sources")
    assert result.exit_code == 0, result.output
    renderer.assert_called_once_with()
    first = (tmp_path / "first" / "artifact.toml").read_text(encoding="utf-8")
    second = (tmp_path / "second" / "artifact.toml").read_text(encoding="utf-8")
    assert _BEGIN in first and _BEGIN in second
    assert first.split(_BEGIN)[1] == second.split(_BEGIN)[1]


def test_opt_out_does_not_render_reference(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    initialize_library(tmp_path)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "design.svg").write_bytes(b"art")
    renderer = Mock(side_effect=ConfigError("reference unavailable"))
    monkeypatch.setattr(intake, "render_model_parameter_reference", renderer)
    result = _invoke("--all-sources", "--no-annotate")
    assert result.exit_code == 0, result.output
    renderer.assert_not_called()
    assert _BEGIN not in (tmp_path / "design" / "artifact.toml").read_text(encoding="utf-8")


def test_render_failure_preserves_library(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    initialize_library(tmp_path)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "design.svg").write_bytes(b"art")
    before = _snapshot(tmp_path)
    monkeypatch.setattr(
        intake,
        "render_model_parameter_reference",
        Mock(side_effect=ConfigError("reference unavailable")),
    )
    result = _invoke("--source=design.svg")
    assert result.exit_code != 0
    assert "reference unavailable" in result.output
    assert _snapshot(tmp_path) == before


def test_batch_annotation_failure_rolls_back_all_intake(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_library(tmp_path)
    monkeypatch.chdir(tmp_path)
    for name in ("first.svg", "second.png"):
        (tmp_path / name).write_bytes(b"art")
    before = _snapshot(tmp_path)
    apply = intake.apply_model_parameter_reference
    calls = 0

    def fail_second(document: TOMLDocument, reference: str) -> TOMLDocument:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise ConfigError("second reference unavailable")
        return apply(document, reference)

    monkeypatch.setattr(intake, "apply_model_parameter_reference", fail_second)
    result = _invoke("--all-sources")
    assert result.exit_code != 0
    assert "second reference unavailable" in result.output
    assert calls == 2
    assert _snapshot(tmp_path) == before


def test_cancel_and_status_do_not_render_or_create(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_library(tmp_path)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "queued.svg").write_bytes(b"art")
    before = _snapshot(tmp_path)
    renderer = Mock(side_effect=ConfigError("reference unavailable"))
    monkeypatch.setattr(intake, "render_model_parameter_reference", renderer)
    monkeypatch.setattr(cmd_create, "select_source", Mock(return_value=None))
    assert _invoke().exit_code == 0
    assert _invoke("--source=downloads").exit_code == 0
    renderer.assert_not_called()
    assert _snapshot(tmp_path) == before


def test_legacy_default_still_registers_without_materializing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "originals").mkdir()
    (tmp_path / "artifacts").mkdir()
    (tmp_path / "customer.svg").write_bytes(b"art")
    monkeypatch.chdir(tmp_path)
    before = _snapshot(tmp_path)
    result = _invoke("--source=customer.svg", "--annotate")
    assert result.exit_code != 0
    assert "without artifact.toml" in result.output
    assert _snapshot(tmp_path) == before
    result = _invoke("--source=customer.svg")
    assert result.exit_code == 0, result.output
    assert (tmp_path / "originals" / "customer.svg").read_bytes() == b"art"
    assert not list((tmp_path / "artifacts").iterdir())


def test_config_refresh_reuses_create_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_library(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = _invoke("--artifact-id=design")
    assert result.exit_code == 0, result.output
    path = tmp_path / "design" / "artifact.toml"
    before = path.read_bytes()
    assert _BEGIN.encode() in before
    monkeypatch.chdir(path.parent)
    result = CliRunner().invoke(cli, ["config", "--annotate"])
    assert result.exit_code == 0, result.output
    assert path.read_bytes() == before
