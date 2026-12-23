"""Conservative spatial reassignment protects intentional counted-stitch features."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import numpy as np
import pytest
from numpy.typing import NDArray

from lowkey_artifact_builder.model.models.needlepoint.refinement import (
    refine_cells,
    refinement_mode,
    validate_refinement,
)


def _gray_palette(*values: int) -> NDArray[np.uint8]:
    return np.asarray([(v, v, v) for v in values], dtype=np.uint8)


def _samples(cells: NDArray[np.int32], palette: NDArray[np.uint8]) -> NDArray[np.uint8]:
    # Explicit transparent black for negative indices.
    samples = np.zeros((*cells.shape, 4), dtype=np.uint8)
    occupied = cells >= 0
    samples[..., :3][occupied] = palette[cells[occupied]]
    samples[..., 3][occupied] = 255
    return samples


def test_singleton_and_cardinal_pair_merge_without_mutating_inputs() -> None:
    cells = np.zeros((7, 7), dtype=np.int32)
    cells[2, 2] = 1
    cells[4, 4:6] = 1
    palette = _gray_palette(100, 103)
    samples = _samples(cells, palette)
    original = cells.copy()
    before = samples.copy()
    result, metadata = refine_cells(cells, samples, palette)
    assert metadata == {
        "policy": "conservative-confetti-v1",
        "merged_components": 2,
        "changed_cells": 3,
    }
    assert np.all(result == 0)
    np.testing.assert_array_equal(cells, original)
    np.testing.assert_array_equal(samples, before)
    repeated, repeat_metadata = refine_cells(cells, samples, palette)
    np.testing.assert_array_equal(repeated, result)
    assert repeat_metadata == metadata


def test_protects_diagonal_stroke_contrast_page_edges_and_counters() -> None:
    cells = np.zeros((9, 9), dtype=np.int32)
    cells[1, 1] = -1
    cells[1, 2] = 1
    cells[4, 3] = cells[5, 4] = 1
    cells[7, 2:5] = 1
    cells[0, 7] = 1
    cells[3, 7] = 2
    palette = _gray_palette(100, 103, 240)
    result, metadata = refine_cells(cells, _samples(cells, palette), palette)
    assert metadata["changed_cells"] == metadata["merged_components"] == 0
    np.testing.assert_array_equal(result, cells)


@pytest.mark.parametrize("contrast", [True, False])
def test_protects_sample_contrast_or_excess_replacement_error(contrast: bool) -> None:
    cells = np.zeros((5, 5), dtype=np.int32)
    cells[2, 2] = 1
    palette = _gray_palette(100, 103 if contrast else 115)
    samples = _samples(cells, palette)
    if contrast:
        # A restricted thread palette may conceal substantial source contrast.
        samples[2, 2, :3] = 230
    result, metadata = refine_cells(cells, samples, palette)
    np.testing.assert_array_equal(result, cells)
    assert metadata["changed_cells"] == 0


def test_competing_regions_do_not_erase_a_boundary_stitch() -> None:
    cells = np.zeros((5, 5), dtype=np.int32)
    cells[3:, :] = 1
    cells[2, 3:] = 1
    cells[2, 2] = 2
    palette = _gray_palette(100, 103, 106)
    result, metadata = refine_cells(cells, _samples(cells, palette), palette)
    np.testing.assert_array_equal(result, cells)
    assert metadata["changed_cells"] == 0


def test_single_synchronous_pass_does_not_cascade() -> None:
    cells = np.zeros((7, 7), dtype=np.int32)
    cells[3, 2:5] = [1, 2, 1]
    palette = _gray_palette(100, 103, 106)
    result, metadata = refine_cells(cells, _samples(cells, palette), palette)
    assert result[3, 2:5].tolist() == [0, 2, 0]
    assert metadata["changed_cells"] == 2
    assert metadata["merged_components"] == 2


@pytest.mark.parametrize("value", ["auto", "aggressive", True, 1, None])
def test_invalid_refinement_policy(value: object) -> None:
    with pytest.raises(ValueError, match="needlepoint_refinement"):
        refinement_mode(value)


@pytest.mark.parametrize(
    "value",
    [
        {},
        {"policy": "unknown", "changed_cells": 1, "merged_components": 1},
        {"policy": "conservative-confetti-v1", "changed_cells": 3, "merged_components": 1},
        {"policy": "conservative-confetti-v1", "changed_cells": True, "merged_components": 1},
        {"policy": "conservative-confetti-v1", "changed_cells": 6, "merged_components": 3},
    ],
)
def test_invalid_refinement_provenance(value: object) -> None:
    with pytest.raises(ValueError, match="Needlepoint refinement"):
        validate_refinement(value, 5)
