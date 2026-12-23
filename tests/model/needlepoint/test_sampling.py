"""Compare stitch-scale color selection against the immutable area reference."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from lowkey_artifact_builder.model.models.needlepoint.layout import layout_for
from lowkey_artifact_builder.model.models.needlepoint.stages.sample import (
    sample_raster,
    sample_raster_pair,
    sample_rendered_pair,
)


@pytest.mark.parametrize("rendered", [False, True])
def test_high_contrast_half_stitch_stroke_survives_sampling(rendered: bool) -> None:
    layout = layout_for((0, 0, 2, 1), 1, 2.0)
    with Image.new("RGBA", (4, 2), (255, 255, 255, 255)) as image:
        image.paste((0, 0, 0, 255), (0, 0, 1, 2))
        if rendered:
            with image.resize((8, 4), Image.Resampling.NEAREST) as render:
                baseline, selected = sample_rendered_pair(render, layout, mode="edge-preserving")
                area, default = sample_rendered_pair(render, layout, mode="area")
        else:
            baseline, selected = sample_raster_pair(image, layout, mode="edge-preserving")
            area, default = sample_raster_pair(image, layout, mode="area")
            np.testing.assert_array_equal(area, sample_raster(image, layout))
    np.testing.assert_array_equal(baseline, area)
    np.testing.assert_array_equal(default, area)
    assert baseline.tolist() == [[[128, 128, 128, 255], [255, 255, 255, 255]]]
    assert selected.tolist() == [[[0, 0, 0, 255], [255, 255, 255, 255]]]


@pytest.mark.parametrize("mesh", [13, 18])
def test_flat_color_and_hidden_rgb_are_preserved(mesh: int) -> None:
    layout = layout_for((17, -3, 4, 2), mesh, 2 / mesh)
    with Image.new("RGBA", (4, 2), (40, 80, 120, 128)) as image:
        image.paste((255, 255, 255, 0), (2, 0, 4, 2))
        baseline, selected = sample_raster_pair(image, layout, mode="edge-preserving")
        image.paste((255, 0, 255, 0), (2, 0, 4, 2))
        other_baseline, other_selected = sample_raster_pair(
            image, layout, mode="edge-preserving"
        )
    assert baseline.tolist() == [[[40, 80, 120, 255], [0, 0, 0, 0]]]
    np.testing.assert_array_equal(selected, baseline)
    np.testing.assert_array_equal(other_baseline, baseline)
    np.testing.assert_array_equal(other_selected, selected)


def test_similar_color_halo_is_smoothed_without_crossing_strong_edge() -> None:
    layout = layout_for((0, 0, 3, 1), 1, 3.0)
    with Image.new("RGBA", (6, 2), (200, 200, 200, 255)) as image:
        image.paste((10, 10, 10, 255), (0, 0, 2, 2))
        image.paste((20, 20, 20, 255), (2, 0, 4, 2))
        baseline, selected = sample_raster_pair(image, layout, mode="edge-preserving")
        repeated = sample_raster_pair(image, layout, mode="edge-preserving")[1]
    np.testing.assert_array_equal(selected, repeated)
    assert baseline.tolist() == [[[10, 10, 10, 255], [20, 20, 20, 255], [200, 200, 200, 255]]]
    assert selected.tolist() == [[[11, 11, 11, 255], [19, 19, 19, 255], [200, 200, 200, 255]]]


def test_subthreshold_stroke_does_not_invent_occupancy() -> None:
    layout = layout_for((0, 0, 2, 1), 1, 2.0)
    with Image.new("RGBA", (4, 2), (255, 255, 255, 0)) as image:
        image.putpixel((0, 0), (0, 0, 0, 255))
        image.paste((80, 20, 40, 255), (2, 0, 4, 2))
        baseline, selected = sample_raster_pair(image, layout, mode="edge-preserving")
    assert selected.tolist() == baseline.tolist() == [[[0, 0, 0, 0], [80, 20, 40, 255]]]
