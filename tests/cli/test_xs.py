"""Operator-visible assembly uses the real canonical SVG build path."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
from pathlib import Path
from zipfile import ZipFile

import pytest
from click.testing import CliRunner, Result
from PIL import Image

import lowkey_artifact_builder.cli.cmd_xs as cmd_xs
from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config import write_artifact_config
from lowkey_artifact_builder.config.context import initialize_library
from lowkey_artifact_builder.engine.stage import StageExecutionError


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(cli, ["xs", *args])


def _legacy(root: Path, artifact: str) -> Path:
    return write_artifact_config(
        artifact,
        {
            "model": "shape",
            "realizations": {
                "front": {"variant": "shape.coaster"},
                "back": {"variant": "shape.coaster"},
            },
        },
        project_root=root,
    ).parent


def test_xs_builds_only_selected_svg_products_and_reuses_current_geometry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = _legacy(tmp_path, "design-a")
    b = _legacy(tmp_path, "design-b")
    monkeypatch.chdir(tmp_path)
    args = ("--device", "m2", "Front=design-a:front", "design-b:back")
    result = _invoke("--output", "one.xs", *args)
    assert result.exit_code == 0, result.output
    sources = [a / "shape/front/20-compose/artifact.svg", b / "shape/back/20-compose/artifact.svg"]
    before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in sources]
    for artifact, realization in [(a, "front"), (b, "back")]:
        assert not (artifact / "shape" / realization / "30-extrude").exists()
        assert not (artifact / "shape" / realization / "40-package").exists()
        assert not (artifact / f"{realization}.3mf").exists()
    assert not (a / "shape/back").exists()
    assert not (b / "shape/front").exists()
    with ZipFile(tmp_path / "one.xs") as z:
        project = json.loads(z.read("project.json"))
        assert [
            json.loads(z.read(f"canvases/{cid}.json"))["title"]
            for cid in project["modules"]["canvases"]
        ] == ["Front", "design-b/back"]
    again = _invoke("--output", "two.xs", *args)
    assert again.exit_code == 0, again.output
    assert before == [(p.read_bytes(), p.stat().st_mtime_ns) for p in sources]


def test_invalid_selection_preflights_all_before_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    artifact = _legacy(tmp_path, "design")
    monkeypatch.chdir(tmp_path)
    args = ("--device", "x1", "--output", "assembly.xs")
    result = _invoke(*args, "design:front", "design:missing")
    assert result.exit_code != 0 and "Unknown Realization" in result.output
    assert not (artifact / "shape").exists()
    duplicate = _invoke(*args, "design:front", "Other=design:front")
    assert duplicate.exit_code != 0 and "Duplicate" in duplicate.output
    assert not (artifact / "shape").exists()
    assert not (tmp_path / "assembly.xs").exists()


def test_focused_library_artifact_cannot_select_sibling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_library(tmp_path)
    for name in ("design", "sibling"):
        path = tmp_path / name
        path.mkdir()
        (path / "artifact.toml").write_text('model = "shape"\n', encoding="utf-8")
    monkeypatch.chdir(tmp_path / "design")
    result = _invoke("--device", "m2", "--output", "assembly.xs", "sibling:shape_coaster")
    assert result.exit_code != 0 and "out-of-scope" in result.output
    assert not (tmp_path / "design" / "assembly.xs").exists()


def test_focused_standalone_realization_shorthand(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "design"
    root.mkdir()
    (root / "artifact.toml").write_text('model = "shape"\n', encoding="utf-8")
    monkeypatch.chdir(root)
    result = _invoke("--device", "x1", "--output", "one.xs", "Front=shape_coaster")
    assert result.exit_code == 0, result.output
    with ZipFile(root / "one.xs") as z:
        project = json.loads(z.read("project.json"))
        canvas = json.loads(z.read(f"canvases/{project['activeCanvasId']}.json"))
        assert canvas["title"] == "Front"


def test_real_raster_artwork_product_is_embedded_without_vector_or_3mf_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = write_artifact_config(
        "raster-design",
        {
            "model": "artwork",
            "source": "source.png",
            "artwork_representation": "raster",
            "artwork_processing": "none",
        },
        project_root=tmp_path,
    )
    # Legacy relative source resolution uses the Library root.
    source = tmp_path / "source.png"
    with Image.new("RGBA", (16, 8), (20, 30, 40, 255)) as image:
        image.save(source)
    monkeypatch.chdir(tmp_path)
    result = _invoke("--device", "m2", "--output", "raster.xs", "raster-design:artwork_default")
    assert result.exit_code == 0, result.output
    with ZipFile(tmp_path / "raster.xs") as z:
        project = json.loads(z.read("project.json"))
        cid = project["activeCanvasId"]
        displays = json.loads(z.read(f"canvases/{cid}/displays-0.json"))["displays"]
        assert len(displays) == 1 and displays[0]["type"] == "BITMAP"
        assert z.read(displays[0]["resourcePath"]) == source.read_bytes()
        assert [displays[0]["width"], displays[0]["height"]] == pytest.approx([100, 50])
    root = config.parent / "artwork/artwork_default"
    assert not (root / "30-vector").exists()
    assert not (root / "40-extrude").exists()


def test_xs_reports_expected_stage_rejection_without_traceback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(*args: object, **kwargs: object) -> None:
        try:
            raise ValueError("Planar foreground overlaps protected top-border-label geometry.")
        except ValueError as exc:
            raise StageExecutionError(f"Stage 'compose' failed: {exc}") from exc

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cmd_xs, "assemble_xs", fail)
    result = _invoke("--device", "m2", "--output", "assembly.xs", "design:front")
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit)
    assert "Error: Stage 'compose' failed:" in result.output
    assert "protected top-border-label" in result.output
    assert "Traceback" not in result.output
    assert not (tmp_path / "assembly.xs").exists()
