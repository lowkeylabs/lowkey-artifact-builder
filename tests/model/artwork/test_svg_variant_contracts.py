"""Phase 4: representation presets resolve through ordinary configuration."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest

from lowkey_artifact_builder.config import get_resolver, write_artifact_config


@pytest.mark.parametrize(
    ("variant", "representation", "processing"),
    [("raster", "raster", "none"), ("vector", "vector", "auto")],
)
def test_representation_variant_defaults(
    tmp_path: Path, variant: str, representation: str, processing: str
) -> None:
    resolver = get_resolver("example", model="artwork", variant=variant, project_root=tmp_path)
    assert resolver("artwork_representation") == representation
    assert resolver("artwork_processing") == processing


def test_named_representation_realizations_preserve_override_precedence(tmp_path: Path) -> None:
    write_artifact_config(
        "example",
        {
            "realizations": {
                "preview": {"model": "artwork", "variant": "artwork.raster"},
                "engraving": {"model": "artwork", "variant": "artwork.vector"},
                "alternate": {
                    "model": "artwork",
                    "variant": "artwork.vector",
                    "artwork_representation": "raster",
                    "artwork_processing": "none",
                },
            }
        },
        project_root=tmp_path,
    )
    for name, expected in (
        ("preview", ("raster", "none")),
        ("engraving", ("vector", "auto")),
        ("alternate", ("raster", "none")),
    ):
        resolver = get_resolver("example", realization=name, project_root=tmp_path)
        assert (resolver("artwork_representation"), resolver("artwork_processing")) == expected
