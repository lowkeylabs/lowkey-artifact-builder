"""Verify conservative raster processing and manufacturing applicability."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import io
import logging
from pathlib import Path

import numpy as np
import pytest
from click.testing import CliRunner
from PIL import Image, ImageDraw

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config import ConfigError, get_resolver
from lowkey_artifact_builder.model.validation import (
    get_named_model_validators,
    validate_configuration,
)

from .test_artwork_svg_manufacturing import ARTIFACT, configure
from .test_raster_background_removal import _build, _config, _source


@pytest.mark.parametrize("alpha", [255, 128])
def test_antialiased_edge_decontamination(tmp_path: Path, alpha: int) -> None:
    source = tmp_path / "edge.png"
    background = np.array([250, 250, 250])
    foreground = np.array([20, 40, 60])
    blended = tuple(int(v) for v in np.rint(background * 0.85 + foreground * 0.15))
    with Image.new("RGBA", (96, 64), (250, 250, 250, 255)) as image:
        draw = ImageDraw.Draw(image)
        draw.rectangle((25, 16, 71, 47), fill=(20, 40, 60, 255))
        draw.line((24, 16, 24, 47), fill=(*blended, alpha))
        image.save(source)
    configure(tmp_path, source, {"clean": _config()})
    _, data, _ = _build(tmp_path, "clean")
    with Image.open(io.BytesIO(data)) as image:
        pixels = np.asarray(image.convert("RGBA"))
        edge = pixels[30, 24].astype(float)
        assert 0 < edge[3] <= alpha
        assert np.linalg.norm(edge[:3] - foreground) < np.linalg.norm(
            np.asarray(blended) - foreground
        )
        assert tuple(pixels[30, 25]) == (20, 40, 60, 255)
        assert pixels[30, 23, 3] == 0
        if alpha == 255:
            # Preserve the appearance when composited on the original background.
            composite = edge[:3] * edge[3] / 255 + background * (1 - edge[3] / 255)
            assert np.max(np.abs(composite - blended)) <= 3


@pytest.mark.parametrize("case", ["uniform", "ambiguous"])
def test_uncertain_background_preserved_with_diagnostic(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, case: str
) -> None:
    source = tmp_path / "uncertain.png"
    with Image.new("RGBA", (96, 64), (250, 250, 250, 255)) as image:
        if case == "ambiguous":
            ImageDraw.Draw(image).rectangle((48, 0, 95, 63), fill=(20, 40, 60, 255))
        image.save(source)
    configure(tmp_path, source, {"clean": _config()})
    with caplog.at_level(logging.WARNING):
        _, data, _ = _build(tmp_path, "clean")
    with Image.open(source) as before, Image.open(io.BytesIO(data)) as after:
        assert before.convert("RGBA").tobytes() == after.convert("RGBA").tobytes()
    assert any(
        "preserv" in message.lower()
        and ("background" in message.lower() or "foreground" in message.lower())
        for message in caplog.messages
    )


def test_secondary_exterior_background_with_transparent_margin(tmp_path: Path) -> None:
    source = tmp_path / "mixed.png"
    with Image.new("RGBA", (96, 64), (0, 0, 0, 0)) as image:
        draw = ImageDraw.Draw(image)
        draw.rectangle((8, 8, 87, 55), fill=(250, 250, 250, 255))
        draw.rectangle((24, 16, 71, 47), fill=(20, 40, 60, 255))
        draw.rectangle((38, 25, 57, 38), fill=(250, 250, 250, 255))
        image.save(source)
    configure(tmp_path, source, {"clean": _config()})
    _, data, _ = _build(tmp_path, "clean")
    with Image.open(io.BytesIO(data)) as image:
        pixels = np.asarray(image.convert("RGBA"))
        assert pixels[0, 0, 3] == 0
        assert pixels[10, 10, 3] == 0
        assert tuple(pixels[20, 30]) == (20, 40, 60, 255)
        assert tuple(pixels[30, 45]) == (250, 250, 250, 255)


@pytest.mark.parametrize("representation", ["source", "vector"])
def test_background_removal_rejects_other_representations(
    tmp_path: Path, representation: str
) -> None:
    resolver = get_resolver("example", model="artwork", project_root=tmp_path).with_values(
        {"artwork_representation": representation, "artwork_processing": "remove-background"},
        provenance="test",
    )
    with pytest.raises(ConfigError, match="artwork_representation|artwork_processing"):
        validate_configuration(resolver, validators=get_named_model_validators("artwork"))


@pytest.mark.parametrize("name", ["clean", "consumer"])
def test_clean_raster_3mf_cli_rejection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    configure(
        tmp_path,
        _source(tmp_path, "uniform-background"),
        {
            "clean": _config(),
            "consumer": {
                "variant": "shape.coaster",
                "product_dependencies": {
                    "raster_svg": {"artifact": ARTIFACT, "realization": "clean"}
                },
            },
        },
    )
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(
        cli, ["build", ARTIFACT, "--realization", name, "--product", "3mf", "--dry-run"]
    )
    assert result.exit_code != 0
    assert "raster" in result.output.lower() and "3mf" in result.output.lower()
    assert "traceback" not in result.output.lower()
    assert result.exception is None or isinstance(result.exception, SystemExit)
