"""Focused placement tests for alpha support, vector union and safe offsets."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import math
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.model.models.artwork.hybrid_svg import (
    RegisteredHybridArtwork,
    hybrid_occupied_support,
    register_hybrid_svg,
)
from lowkey_artifact_builder.model.models.artwork.occupied import (
    OccupiedSupport,
    read_png_support,
)
from lowkey_artifact_builder.model.models.shape.stages import compose
from lowkey_artifact_builder.model.models.shape.validation import VALIDATORS
from lowkey_artifact_builder.model.validation import validate_configuration
from tests.support.model_parameters import model_test_resolver


def _registered_circle(root: Path) -> Path:
    path = root / "composition.svg"
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-0.5 -0.5 1 1">'
        '<circle id="shape-boundary" cx="0" cy="0" r="0.5"/>'
        "</svg>",
        encoding="utf-8",
    )
    return path


def test_raster_fit_uses_pixel_edges_and_asymmetric_alpha_margins(tmp_path: Path) -> None:
    path = tmp_path / "registered.png"
    with Image.new("RGBA", (20, 30), (0, 0, 0, 0)) as image:
        # Include almost transparent antialiasing in occupied geometry.
        image.putpixel((2, 5), (1, 2, 3, 1))
        image.putpixel((7, 14), (90, 80, 70, 255))
        image.save(path)
    original = path.read_bytes()
    raster = compose.RegisteredRasterArtwork(path, width=20, height=30)
    support = OccupiedSupport(read_png_support(path).points)
    assert support.bounds() == (2, 5, 8, 15)
    composition = _registered_circle(tmp_path)
    fitted = compose.fit_registered_raster_to_shape(
        raster, occupied=support, composition=composition, shape_size=100
    )
    # Support is measured from the center of occupied bounds, not the page.
    assert fitted.translate_x + 5 * fitted.scale == pytest.approx(0)
    assert fitted.translate_y + 10 * fitted.scale == pytest.approx(0)
    assert fitted.scale == pytest.approx(0.5 / math.hypot(3, 5))
    # The emitted bitmap still has complete page dimensions.
    assert fitted.width == pytest.approx(20 * fitted.scale)
    assert fitted.height == pytest.approx(30 * fitted.scale)
    assert path.read_bytes() == original

    adjusted = compose.fit_registered_raster_to_shape(
        raster,
        occupied=support,
        composition=composition,
        shape_size=100,
        offset_x=3,
        offset_y=4,
        scale=0.7,
    )
    assert adjusted.translate_x + 5 * adjusted.scale == pytest.approx(0.03)
    assert adjusted.translate_y + 10 * adjusted.scale == pytest.approx(-0.04)
    with pytest.raises(ValueError, match="exceeds"):
        compose.fit_registered_raster_to_shape(
            raster, occupied=support, composition=composition, shape_size=100, scale=1.01
        )


def test_opaque_png_retains_registered_rectangle_fit(tmp_path: Path) -> None:
    path = tmp_path / "registered.png"
    with Image.new("RGB", (23, 11), "blue") as image:
        image.save(path)
    raster = compose.RegisteredRasterArtwork(path, width=23, height=11)
    composition = _registered_circle(tmp_path)
    default = compose.fit_registered_raster_to_shape(
        raster, composition=composition, shape_size=100
    )
    occupied = compose.fit_registered_raster_to_shape(
        raster,
        occupied=OccupiedSupport(read_png_support(path).points),
        composition=composition,
        shape_size=100,
    )
    assert occupied == default


def test_occupied_fit_uses_safe_rounded_rectangle_without_cropping_page(
    tmp_path: Path,
) -> None:
    composition = tmp_path / "rectangle.svg"
    composition.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" data-shape-geometry="rectangle" '
        'viewBox="-0.5 -0.3 1 0.6">'
        '<rect id="shape-boundary" x="-0.5" y="-0.3" width="1" height="0.6" rx="0.1"/>'
        "</svg>",
        encoding="utf-8",
    )
    raster = compose.RegisteredRasterArtwork(tmp_path / "image.png", width=40, height=40)
    support = OccupiedSupport(((4, 5), (24, 5), (4, 15), (24, 15)))
    transform = compose.fit_registered_raster_to_shape(
        raster, occupied=support, composition=composition, shape_size=100
    )
    inset = 0.1 * (1 - 1 / math.sqrt(2))
    assert 20 * transform.scale == pytest.approx(1 - 2 * inset)
    assert transform.width == pytest.approx(40 * transform.scale)
    assert transform.translate_x + 14 * transform.scale == pytest.approx(0)
    assert transform.translate_y + 10 * transform.scale == pytest.approx(0)
    with pytest.raises(ValueError, match="exceeds"):
        compose.fit_registered_raster_to_shape(
            raster, occupied=support, composition=composition, shape_size=100, offset_x=1
        )


def test_hybrid_support_includes_vector_and_centered_meet_image(tmp_path: Path) -> None:
    buffer = BytesIO()
    with Image.new("RGBA", (10, 20), (0, 0, 0, 0)) as image:
        image.putpixel((0, 0), (4, 5, 6, 255))
        image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    source = tmp_path / "source.svg"
    registered = tmp_path / "artwork.svg"
    source.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" '
        'viewBox="-20 -30 100 100">'
        '<g transform="translate(10 5)">'
        '<image x="-20" y="-30" width="40" height="40" '
        f'href="data:image/png;base64,{encoded}"/>'
        '</g><g transform="translate(20 10) scale(2)">'
        '<path d="M10 10 H20 V20 H10 Z"/>'
        "</g></svg>",
        encoding="utf-8",
    )
    register_hybrid_svg(source, registered, presentation_size=100)
    artwork = RegisteredHybridArtwork.load(registered)
    support = hybrid_occupied_support(artwork)
    # Image meet centers a 20x40 bitmap in a 40x40 viewport, then applies
    # parent translation and removes the page origin. Vector extends further.
    assert support.bounds() == (20, 5, 80, 80)


@pytest.mark.parametrize("fit_mode", ["invalid", 4, True])
def test_fit_mode_requires_supported_explicit_value(tmp_path: Path, fit_mode: object) -> None:
    resolver = model_test_resolver(
        "shape", overrides={"shape_artwork_fit_mode": fit_mode}, project_root=tmp_path
    )
    with pytest.raises(ConfigError, match="shape_artwork_fit_mode"):
        validate_configuration(resolver, validators=VALIDATORS)
