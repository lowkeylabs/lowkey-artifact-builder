"""Verify conservative classification of OpenSCAD empty geometry failures."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import Mock

import pytest

from lowkey_artifact_builder.tools import openscad

EMPTY = "Current top level object is empty."
STATISTICS = (
    "Geometries in cache: 8\n"
    "Geometry cache size in bytes: 29232\n"
    "CGAL Polyhedrons in cache: 0\n"
    "CGAL cache size in bytes: 0\n"
    "Total rendering time: 0:00:00.002\n"
)


@pytest.mark.parametrize(
    "stdout,stderr,expected",
    [
        ("", EMPTY, openscad.OpenSCADEmptyGeometryError),
        ("", STATISTICS + EMPTY, openscad.OpenSCADEmptyGeometryError),
        (STATISTICS, EMPTY, openscad.OpenSCADEmptyGeometryError),
        ("ERROR: Parser error", EMPTY, openscad.OpenSCADError),
        ("", "WARNING: Invalid geometry\n" + EMPTY, openscad.OpenSCADError),
        ("", "Unexpected diagnostic\n" + EMPTY, openscad.OpenSCADError),
        ("", EMPTY + "\n" + EMPTY, openscad.OpenSCADError),
        ("", STATISTICS, openscad.OpenSCADError),
        ("", "ERROR: Parser error", openscad.OpenSCADError),
        ("", "", openscad.OpenSCADError),
    ],
    ids=[
        "empty-only",
        "empty-with-statistics",
        "split-streams",
        "error-in-stdout",
        "warning-in-stderr",
        "unknown-diagnostic",
        "duplicate-empty",
        "statistics-only",
        "parser-error",
        "silent-failure",
    ],
)
def test_failed_render_classification(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    stdout: str,
    stderr: str,
    expected: type[openscad.OpenSCADError],
) -> None:
    source = tmp_path / "shape.scad"
    source.write_text("cube(1);", encoding="utf-8")
    monkeypatch.setattr(openscad, "find_openscad", lambda: "openscad")
    monkeypatch.setattr(
        openscad.subprocess,
        "run",
        Mock(return_value=CompletedProcess(["openscad"], 1, stdout, stderr)),
    )
    with pytest.raises(openscad.OpenSCADError) as error:
        openscad.render_stl(source, tmp_path / "shape.stl")
    assert type(error.value) is expected
    assert stdout in str(error.value)
    assert stderr in str(error.value)


def test_missing_stl_is_not_confirmed_empty_geometry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "shape.scad"
    source.write_text("cube(1);", encoding="utf-8")
    monkeypatch.setattr(openscad, "find_openscad", lambda: "openscad")
    monkeypatch.setattr(
        openscad.subprocess,
        "run",
        Mock(return_value=CompletedProcess(["openscad"], 0, "", "")),
    )
    with pytest.raises(openscad.OpenSCADError, match="without creating") as error:
        openscad.render_stl(source, tmp_path / "shape.stl")
    assert type(error.value) is openscad.OpenSCADError
