"""Border Label font-face selection and inheritance."""

from __future__ import annotations

from pathlib import Path

import pytest

from lowkey_artifact_builder.config import get_resolver, write_artifact_config
from lowkey_artifact_builder.model.models.shape.border_labels import (
    fit_circular_border_labels,
    measure_label_metrics,
    write_registered_circular_label_svg,
)


def test_border_label_typography_inherits_independently(tmp_path: Path) -> None:
    write_artifact_config(
        "typography",
        {
            "model": "shape",
            "parameters": {
                "shape_border_label_font_weight": "bold",
                "shape_border_label_font_style": "italic",
                "shape_bottom_border_label_font_style": "normal",
            },
        },
        project_root=tmp_path,
    )
    resolver = get_resolver("typography", project_root=tmp_path)
    assert resolver("shape_top_border_label_font_weight") == "bold"
    assert resolver("shape_bottom_border_label_font_weight") == "bold"
    assert resolver("shape_top_border_label_font_style") == "italic"
    assert resolver("shape_bottom_border_label_font_style") == "normal"


@pytest.mark.slow
def test_border_label_face_changes_measurement_and_paths(tmp_path: Path) -> None:
    paths: list[bytes] = []
    for weight, style in (
        ("normal", "normal"),
        ("bold", "normal"),
        ("normal", "italic"),
        ("bold", "italic"),
    ):
        fit = fit_circular_border_labels(
            top_text="Morrison",
            bottom_text=None,
            font_family="DejaVu Serif",
            font_weight=weight,
            font_style=style,
            reference_radius=50.0,
            border_width=1.0,
            max_glyph_height=5.0,
            arc_degrees=140.0,
            end_margin=1.0,
        )
        assert fit.top is not None
        output = tmp_path / "label.svg"
        write_registered_circular_label_svg(
            output,
            text=fit.top.text,
            font_family="DejaVu Serif",
            font_weight=weight,
            font_style=style,
            font_size=fit.top.font_size,
            metrics=fit.top.metrics,
            rendered_height=fit.top.rendered_height,
            baseline_path="M -0.4,0 A 0.4,0.4 0 0 1 0.4,0",
            shape_size=100.0,
            position="top",
        )
        paths.append(output.read_bytes())
    assert len(set(paths)) == 4


@pytest.mark.slow
def test_border_label_equivalent_bold_weights() -> None:
    assert measure_label_metrics(
        text="Morrison", font_family="DejaVu Serif", font_weight="bold"
    ) == measure_label_metrics(text="Morrison", font_family="DejaVu Serif", font_weight="700")
