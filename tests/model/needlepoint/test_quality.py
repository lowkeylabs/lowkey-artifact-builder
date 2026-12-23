"""Synthetic benchmark fixtures with exact metric and feature expectations."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray
from PIL import Image

from lowkey_artifact_builder.model.models.needlepoint.layout import (
    AREA_POLICY,
    EDGE_POLICY,
    layout_for,
)
from lowkey_artifact_builder.model.models.needlepoint.profiles import profile_defaults
from lowkey_artifact_builder.model.models.needlepoint.stages.grid import build_grid
from lowkey_artifact_builder.model.models.needlepoint.stages.png import grid_pixels
from lowkey_artifact_builder.model.models.needlepoint.stages.quality import (
    measure_quality,
    rgb_to_lab,
)
from lowkey_artifact_builder.model.models.needlepoint.stages.sample import sample_raster_pair
from lowkey_artifact_builder.model.models.needlepoint.thread_palette import load_thread_palette


def _metadata(
    columns: int, rows: int, mesh: int = 1, *, source_size: tuple[int, int] | None = None
) -> dict[str, Any]:
    width, height = source_size or (columns, rows)
    layout = layout_for((0.0, 0.0, float(width), float(height)), mesh, columns / mesh)
    assert (layout.columns, layout.rows) == (columns, rows)
    return {
        "schema_version": 1,
        "columns": columns,
        "rows": rows,
        "mesh": mesh,
        "requested_width_inches": layout.requested_width,
        "source": {
            "artifact": "design",
            "model": "artwork",
            "realization": "registered",
            "stage": "raster_source",
            "product": "svg",
            "representation": "raster",
            "sha256": "a" * 64,
        },
        "sampling": {
            "page": list(layout.page),
            "scale": layout.scale,
            "offset_x": layout.offset_x,
            "offset_y": layout.offset_y,
            "policy": "area-alpha-srgb-v1",
            "supersample": None,
            "renderer": None,
        },
    }


def _pixels(rows: list[str], colors: dict[str, tuple[int, int, int, int]]) -> NDArray[np.uint8]:
    return np.asarray([[colors[cell] for cell in row] for row in rows], dtype=np.uint8)


_COLORS = {
    ".": (0, 0, 0, 0),
    "r": (255, 0, 0, 255),
    "g": (0, 255, 0, 255),
    "w": (255, 255, 255, 255),
    "b": (0, 0, 0, 255),
    "s": (120, 120, 120, 255),
}


def test_component_connectivity_counts_and_opaque_white() -> None:
    samples = _pixels(["r.w.", ".rw.", "gg.r"], _COLORS)
    metadata = _metadata(4, 3)
    grid = build_grid(samples, metadata, 3)
    report = measure_quality(grid, metadata, samples)
    four = report["components"]["4"]
    eight = report["components"]["8"]
    assert four["size_distribution"] == [{"size": 1, "count": 3}, {"size": 2, "count": 2}]
    assert eight["size_distribution"] == [{"size": 1, "count": 1}, {"size": 2, "count": 3}]
    assert four["singleton_cell_fraction"] == pytest.approx(3 / 7)
    assert eight["two_cell_fraction"] == pytest.approx(6 / 7)
    assert four["mean_component_size"] == pytest.approx(7 / 5)
    assert report["palette"]["used_count"] == 3
    assert report["palette"]["rare_indices"] == [0, 2]  # Green, white, not red.
    assert report["feature_retention"] == {"status": "not_evaluated"}
    assert report["occupancy"]["occupied"] == 7


def test_cie76_reference_values_and_hidden_rgb_exclusion() -> None:
    lab = rgb_to_lab(np.asarray([[0, 0, 0], [255, 255, 255], [255, 0, 0]], dtype=np.uint8))
    assert lab[0] == pytest.approx([0.0, 0.0, 0.0], abs=1e-4)
    assert lab[1] == pytest.approx([100.0, 0.0, 0.0], abs=1e-4)
    assert lab[2] == pytest.approx([53.2408, 80.0925, 67.2032], abs=1e-3)
    metadata = _metadata(3, 1)
    samples = _pixels(["bb."], _COLORS)
    grid = build_grid(samples, metadata, 2)
    reference = _pixels(["bw."], _COLORS)
    reference[0, 2] = (255, 0, 0, 0)
    report = measure_quality(grid, metadata, reference)
    color = report["color_error"]
    assert color["matched_cells"] == 2
    assert color["mean"] == pytest.approx(50, abs=1e-4)
    assert color["p95"] == pytest.approx(100, abs=1e-4)
    assert report["boundaries"]["occupied_unstitched_edges"] == 6


def test_mismatching_occupancy_reporting_without_matched_cells() -> None:
    metadata = _metadata(2, 1)
    samples = _pixels(["b."], _COLORS)
    grid = build_grid(samples, metadata, 1)
    report = measure_quality(grid, metadata, _pixels([".w"], _COLORS))
    assert report["occupancy"]["mismatch_count"] == 2
    assert report["color_error"] == {
        "metric": "CIE76",
        "matched_cells": 0,
        "mean": None,
        "p95": None,
    }


def test_reject_incompatible_reference_and_malformed_grid() -> None:
    metadata = _metadata(2, 1)
    samples = _pixels(["bb"], _COLORS)
    grid = build_grid(samples, metadata, 1)
    reference = _metadata(1, 1)
    with pytest.raises(ValueError, match="incompatible"):
        measure_quality(grid, reference, samples)
    bad_alpha = samples.copy()
    bad_alpha[0, 0, 3] = 127
    with pytest.raises(ValueError, match="binary alpha"):
        measure_quality(grid, metadata, bad_alpha)
    with pytest.raises(ValueError, match="dimensions"):
        measure_quality(grid, metadata, samples[:, :1])
    grid["palette"][0]["count"] = 1
    with pytest.raises(ValueError, match="palette.*count"):
        measure_quality(grid, metadata, samples)


@pytest.mark.parametrize("profile", ["custom", "baseline", "photographic", "graphic", "auto"])
@pytest.mark.parametrize("factor", [1, 2])
@pytest.mark.parametrize("cap", [2, 4])
def test_letter_shadow_and_intentional_accent_benchmark(
    factor: int, cap: int, profile: str
) -> None:
    # A small authored letter O with a counter, shadow fringe and separate dot.
    # Explicit feature expectations are independent of a candidate optimizer.
    authored = _pixels(
        [
            ".........",
            ".bbb.....",
            ".bwb.s...",
            ".bwb.s.b.",
            ".bbb.s...",
            ".........",
        ],
        _COLORS,
    )
    source = np.repeat(np.repeat(authored, 4, axis=0), 4, axis=1)
    metadata = _metadata(9 * factor, 6 * factor, mesh=factor, source_size=(36, 24))
    layout = layout_for((0.0, 0.0, 36.0, 24.0), factor, 9.0)
    sampling, refinement = profile_defaults(profile)
    with Image.fromarray(source) as image:
        samples, selected = sample_raster_pair(image, layout, mode=sampling)
    selected_metadata = {
        **metadata,
        "sampling": {
            **metadata["sampling"],
            "policy": EDGE_POLICY if sampling == "edge-preserving" else AREA_POLICY,
        },
    }
    grid = build_grid(
        selected,
        selected_metadata,
        cap,
        profile=profile,
        refinement=refinement,
        reference_samples=samples,
    )
    report = measure_quality(grid, metadata, samples)
    assert report["occupancy"]["mismatch_count"] == 0
    assert report["palette"]["used_count"] <= cap
    assert report["occupancy"]["occupied"] == 16 * factor**2
    assert report == measure_quality(grid, metadata, samples)
    assert grid["cells"][3 * factor][7 * factor] >= 0  # Intentional dot retained.
    if cap == 4:
        entries = grid["palette"]
        assert entries[grid["cells"][2 * factor][2 * factor]]["rgb"] == "FFFFFF"
        assert entries[grid["cells"][3 * factor][7 * factor]]["rgb"] == "000000"
        if profile in ("custom", "baseline"):
            assert report["color_error"]["mean"] == 0


@pytest.mark.parametrize("profile", ["custom", "baseline", "photographic", "graphic", "auto"])
@pytest.mark.parametrize("mesh", [1, 2])
@pytest.mark.parametrize("cap", [2, 4])
def test_gradient_benchmark_produces_comparable_baseline_metrics(
    mesh: int, cap: int, profile: str
) -> None:
    # Fixed source with smooth tones, opaque right to the page boundary.
    source = np.asarray(
        [[(16 * x, 16 * y, 64, 255) for x in range(16)] for y in range(16)], dtype=np.uint8
    )
    layout = layout_for((0.0, 0.0, 16.0, 16.0), mesh, 4.0)
    metadata = _metadata(4 * mesh, 4 * mesh, mesh, source_size=(16, 16))
    sampling, refinement = profile_defaults(profile)
    with Image.fromarray(source) as image:
        samples, selected = sample_raster_pair(image, layout, mode=sampling)
    selected_metadata = {
        **metadata,
        "sampling": {
            **metadata["sampling"],
            "policy": EDGE_POLICY if sampling == "edge-preserving" else AREA_POLICY,
        },
    }
    grid = build_grid(
        selected,
        selected_metadata,
        cap,
        profile=profile,
        refinement=refinement,
        reference_samples=samples,
    )
    report = measure_quality(grid, metadata, samples)
    assert report["palette"]["used_count"] <= cap
    assert report["occupancy"]["occupied"] == (4 * mesh) ** 2
    assert report["occupancy"]["mismatch_count"] == 0
    assert report["color_error"]["matched_cells"] == (4 * mesh) ** 2
    assert 0 < report["color_error"]["mean"]
    assert report["boundaries"]["occupied_unstitched_edges"] == 16 * mesh
    assert report == measure_quality(grid, metadata, samples)


def test_thread_mapping_merges_centers_and_exports_code_order(tmp_path: Path) -> None:
    path = tmp_path / "thread.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "brand": "Synthetic",
                "version": "1",
                "provenance": "Authored test palette",
                "colors": [
                    {"code": "001", "name": "White", "rgb": "FFFFFF"},
                    {"code": "002", "name": "Dark", "rgb": "000000"},
                ],
            }
        ),
        encoding="utf-8",
    )
    colors = {**_COLORS, "d": (5, 5, 5, 255)}
    samples = _pixels(["bd.w"], colors)
    metadata = _metadata(4, 1)
    baseline = build_grid(samples, metadata, 3)
    assert baseline["palette_source"] == {"mode": "rgb"}
    assert len(baseline["palette"]) == 3
    thread_palette = load_thread_palette(path)
    limited = build_grid(samples, metadata, 1, thread_palette=thread_palette)
    assert len(limited["palette"]) == 1
    assert limited["cells"] == [[0, 0, -1, 0]]
    grid = build_grid(samples, metadata, 3, thread_palette=thread_palette)
    assert grid["palette"] == [
        {"index": 0, "rgb": "FFFFFF", "count": 1, "code": "001", "name": "White"},
        {"index": 1, "rgb": "000000", "count": 2, "code": "002", "name": "Dark"},
    ]
    assert grid["cells"] == [[1, 1, -1, 0]]
    assert grid_pixels(grid).tolist() == [
        [[0, 0, 0, 255], [0, 0, 0, 255], [0, 0, 0, 0], [255, 255, 255, 255]]
    ]
    report = measure_quality(grid, metadata, samples)
    assert report["palette_source"] == grid["palette_source"]
    assert report["color_policy"] == "occupied-rgb-mediancut-no-dither-cie76-thread-v1"
    assert report["occupancy"]["mismatch_count"] == 0
    assert report["palette"]["used_count"] == 2
    assert report["palette"]["entries"][0]["code"] == "001"
    invalid_source = {
        **grid,
        "palette_source": {**grid["palette_source"], "sha256": "invalid"},
    }
    with pytest.raises(ValueError, match="palette digest"):
        grid_pixels(invalid_source)
    grid["palette"][1]["code"] = "001"
    with pytest.raises(ValueError, match="palette.*order"):
        grid_pixels(grid)


def test_conservative_refinement_preserves_grid_authority_and_thread_identity(
    tmp_path: Path,
) -> None:
    colors = {
        "a": (100, 100, 100, 255),
        "b": (103, 103, 103, 255),
        "c": (240, 240, 240, 255),
        ".": (0, 0, 0, 0),
    }
    samples = _pixels(["aaaaa", "abaaa", "aaaaa", "aaaca", "aaaa."], colors)
    metadata = _metadata(5, 5)
    path = tmp_path / "thread.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "brand": "Synthetic",
                "version": "1",
                "provenance": "Authored test palette",
                "colors": [
                    {"code": "001", "name": "Near", "rgb": "676767"},
                    {"code": "002", "name": "Light", "rgb": "F0F0F0"},
                    {"code": "003", "name": "Base", "rgb": "646464"},
                ],
            }
        ),
        encoding="utf-8",
    )
    thread_palette = load_thread_palette(path)
    baseline = build_grid(samples, metadata, 3, thread_palette=thread_palette)
    assert "refinement" not in baseline
    assert (
        build_grid(samples, metadata, 3, thread_palette=thread_palette, refinement="none")
        == baseline
    )
    candidate = build_grid(
        samples, metadata, 3, thread_palette=thread_palette, refinement="conservative"
    )
    assert candidate["palette"] == [
        {"index": 0, "code": "002", "name": "Light", "rgb": "F0F0F0", "count": 1},
        {"index": 1, "code": "003", "name": "Base", "rgb": "646464", "count": 23},
    ]
    assert candidate["palette_source"] == baseline["palette_source"]
    assert candidate["refinement"] == {
        "policy": "conservative-confetti-v1",
        "merged_components": 1,
        "changed_cells": 1,
    }
    expected = _pixels(["aaaaa", "aaaaa", "aaaaa", "aaaca", "aaaa."], colors)
    np.testing.assert_array_equal(grid_pixels(candidate), expected)
    before = measure_quality(baseline, metadata, samples)
    after = measure_quality(candidate, metadata, samples)
    assert after["refinement"] == candidate["refinement"]
    assert before["occupancy"] == after["occupancy"]
    for connectivity in ("4", "8"):
        assert after["components"][connectivity]["component_count"] == (
            before["components"][connectivity]["component_count"] - 1
        )
    assert after["color_error"]["mean"] > before["color_error"]["mean"]
    candidate["refinement"]["changed_cells"] = 3
    with pytest.raises(ValueError, match="refinement counts"):
        grid_pixels(candidate)


@pytest.mark.parametrize(
    ("size", "expected", "reason"),
    [
        (5, "conservative", "merged-within-color-error-budget"),
        (3, "none", "color-error-budget"),
    ],
)
def test_auto_compares_only_one_candidate_to_fixed_area_reference(
    size: int, expected: str, reason: str
) -> None:
    samples = np.full((size, size, 4), (100, 100, 100, 255), dtype=np.uint8)
    samples[size // 2, size // 2, :3] = 102
    metadata = _metadata(size, size)
    baseline = build_grid(samples, metadata, 2)
    candidate = build_grid(samples, metadata, 2, refinement="conservative")
    grid = build_grid(
        samples, metadata, 2, profile="auto", refinement="auto", reference_samples=samples
    )
    decision = grid["refinement_selection"]
    assert decision["selected"] == expected
    assert decision["reason"] == reason
    assert decision["candidate_changed_cells"] == 1
    assert decision["candidate_merged_components"] == 1
    report_baseline = measure_quality(baseline, metadata, samples)
    report_candidate = measure_quality(candidate, metadata, samples)
    assert decision["baseline_mean"] == pytest.approx(
        report_baseline["color_error"]["mean"], abs=1e-10
    )
    assert decision["candidate_mean"] == pytest.approx(
        report_candidate["color_error"]["mean"], abs=1e-10
    )
    assert decision["baseline_p95"] == pytest.approx(
        report_baseline["color_error"]["p95"], abs=1e-10
    )
    assert decision["candidate_p95"] == pytest.approx(
        report_candidate["color_error"]["p95"], abs=1e-10
    )
    np.testing.assert_array_equal(
        grid_pixels(grid), grid_pixels(candidate if expected == "conservative" else baseline)
    )
    report = measure_quality(grid, metadata, samples)
    assert report["refinement_selection"] == decision
    assert report["profile"] == grid["profile"]
    assert report["occupancy"] == report_baseline["occupancy"]
    assert grid == build_grid(
        samples, metadata, 2, profile="auto", refinement="auto", reference_samples=samples
    )
    decision["selected"] = "none" if expected == "conservative" else "conservative"
    with pytest.raises(ValueError, match="automatic refinement selection"):
        grid_pixels(grid)


def test_auto_retains_baseline_when_no_component_qualifies() -> None:
    samples = _pixels(["www", "wbw", "www"], _COLORS)
    metadata = _metadata(3, 3)
    grid = build_grid(
        samples, metadata, 2, refinement="auto", profile="auto", reference_samples=samples
    )
    assert grid["refinement_selection"]["reason"] == "no-eligible-components"
    assert grid["refinement_selection"]["selected"] == "none"
    assert "refinement" not in grid
    np.testing.assert_array_equal(grid_pixels(grid), samples)
    bad_reference = samples.copy()
    bad_reference[1, 1, 3] = 0
    with pytest.raises(ValueError, match="unchanged area occupancy"):
        build_grid(
            samples,
            metadata,
            2,
            refinement="auto",
            profile="auto",
            reference_samples=bad_reference,
        )


def test_auto_requires_reference_even_for_area_mode() -> None:
    samples = _pixels(["www", "wbw", "www"], _COLORS)
    with pytest.raises(ValueError, match="area reference"):
        build_grid(samples, _metadata(3, 3), 2, refinement="auto", profile="auto")
