"""Model annotation is a discoverable reference, never active configuration."""

# File: tests/application/test_parameter_reference_refresh.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import tomllib
from pathlib import Path

import pytest

from lowkey_artifact_builder.application.configuration import annotate_artifact_configuration
from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.config.context import initialize_library


def _artifact(tmp_path: Path, contents: str) -> Path:
    initialize_library(tmp_path)
    target = tmp_path / "design"
    target.mkdir()
    marker = target / "artifact.toml"
    marker.write_text(contents, encoding="utf-8")
    return marker


def test_reference_includes_model_defaults_and_optional_typography(tmp_path: Path) -> None:
    path = _artifact(tmp_path, "")
    annotate_artifact_configuration("design", project_root=tmp_path)
    contents = path.read_text(encoding="utf-8")
    assert tomllib.loads(contents) == {}
    assert "# shape_outer_ridge_inset = 0.0" in contents
    assert '# shape_label_color = "black"' in contents
    assert "# shape_border_label_max_glyph_height = 5.0" in contents
    assert '# shape_border_label_font_family = "Arial"' in contents
    for position in ("top", "bottom"):
        for parameter in ("font_family", "font_weight", "font_style", "arc_degrees"):
            assert f"# shape_{position}_border_label_{parameter} = None" in contents
    assert contents.count("# shape_label_color = ") == 1
    assert contents.count("# shape_border_label_max_glyph_height = ") == 1
    assert (
        contents.index("# shape_outer_ridge_width = ")
        < contents.index("# shape_inner_ridge_width = ")
        < contents.index("# shape_border_label_width = ")
    )


def test_refresh_keeps_uncommented_values_and_authored_notes(tmp_path: Path) -> None:
    path = _artifact(
        tmp_path,
        '# Customer work\n[realizations.custom]\nvariant = "shape.coaster"\n[realizations.custom.parameters]\n',
    )
    annotate_artifact_configuration("design", project_root=tmp_path)
    edited = (
        path.read_text(encoding="utf-8")
        .replace(
            "# shape_size = 100.0",
            "shape_size = 89.0 # Operator override",
        )
        .replace(
            "# END MODEL PARAMETER REFERENCE",
            "# Keep this customer note\n# END MODEL PARAMETER REFERENCE",
        )
    )
    path.write_text(edited, encoding="utf-8")
    before = tomllib.loads(edited)
    assert before["realizations"]["custom"]["parameters"]["shape_size"] == 89.0
    annotate_artifact_configuration("design", project_root=tmp_path)
    refreshed = path.read_text(encoding="utf-8")
    assert tomllib.loads(refreshed) == before
    assert "# Customer work" in refreshed
    assert "shape_size = 89.0 # Operator override" in refreshed
    assert "# Keep this customer note" in refreshed
    assert refreshed.count("# BEGIN MODEL PARAMETER REFERENCE") == 1
    assert refreshed.count("# END MODEL PARAMETER REFERENCE") == 1
    assert refreshed.count("# shape_size = 100.0") == 1
    annotate_artifact_configuration("design", project_root=tmp_path)
    assert path.read_text(encoding="utf-8") == refreshed


def test_refresh_incomplete_reference_is_non_destructive(tmp_path: Path) -> None:
    path = _artifact(tmp_path, "# BEGIN MODEL PARAMETER REFERENCE\n# note\n")
    before = path.read_bytes()
    with pytest.raises(ConfigError, match="incomplete"):
        annotate_artifact_configuration("design", project_root=tmp_path)
    assert path.read_bytes() == before


def test_reference_like_multiline_value_is_not_corrupted(tmp_path: Path) -> None:
    path = _artifact(
        tmp_path,
        'note = """\n# BEGIN MODEL PARAMETER REFERENCE\n'
        '# shape_size = 100.0\n# END MODEL PARAMETER REFERENCE\n"""\n',
    )
    before = path.read_bytes()
    with pytest.raises(ConfigError):
        annotate_artifact_configuration("design", project_root=tmp_path)
    assert path.read_bytes() == before
