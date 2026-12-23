"""Local thread identity, perceptual assignment and strict input validation."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from lowkey_artifact_builder.model.models.needlepoint.thread_palette import (
    load_thread_palette,
    palette_path,
)


def _document() -> dict:
    return {
        "schema_version": 1,
        "brand": "Synthetic",
        "version": "2026-1",
        "provenance": "Authored test colors; not commercial thread data",
        "colors": [
            {"code": "02", "name": "Second dark", "rgb": "252525"},
            {"code": "001", "name": "First dark", "rgb": "252525"},
            {"code": "Blue", "name": "Blue", "rgb": "0000ff"},
        ],
    }


def test_duplicate_display_rgb_ties_use_exact_code_and_file_digest(tmp_path: Path) -> None:
    path = tmp_path / "thread.json"
    document = _document()
    raw = json.dumps(document).encode("utf-8")
    path.write_bytes(raw)
    palette = load_thread_palette(path)
    assert palette.source_metadata() == {
        "mode": "thread",
        "brand": document["brand"],
        "version": document["version"],
        "provenance": document["provenance"],
        "sha256": hashlib.sha256(raw).hexdigest(),
        "matching": "cie76-nearest-code-v1",
    }
    matches = palette.match(["222222", "252525", "0000EE"])
    assert matches["222222"].code == matches["252525"].code == "001"
    assert matches["252525"].name == "First dark"
    assert matches["0000EE"].rgb == "0000FF"
    document["colors"].reverse()
    path.write_text(json.dumps(document), encoding="utf-8")
    assert load_thread_palette(path).match(list(matches)) == matches


def test_matching_is_perceptual_not_rgb_distance(tmp_path: Path) -> None:
    # Use a neutral center and two neutral candidates to isolate the
    # nonlinear lightness part of the conversion.
    path = tmp_path / "thread.json"
    doc = _document()
    doc["colors"] = [
        {"code": "z-dark", "name": "Dark", "rgb": "000000"},
        {"code": "a-light", "name": "Light", "rgb": "646464"},
    ]
    path.write_text(json.dumps(doc), encoding="utf-8")
    # RGB distance ties at 50 (code order would choose a-light);
    # Lab distance favors the darker candidate.
    assert load_thread_palette(path).match(["323232"])["323232"].code == "z-dark"


@pytest.mark.parametrize(
    "change",
    [
        {"schema_version": True},
        {"brand": ""},
        {"version": 1},
        {"provenance": "   "},
        {"colors": []},
        {"colors": [{"code": "01", "name": "A", "rgb": "#FFFFFF"}]},
        {"colors": [{"code": 1, "name": "A", "rgb": "FFFFFF"}]},
        {"colors": [{"code": "01", "name": "", "rgb": "FFFFFF"}]},
        {"colors": [{"code": "01", "name": "A", "rgb": "FFFFFF"}] * 2},
        {"colors": [{"code": str(i), "name": "A", "rgb": "FFFFFF"} for i in range(4097)]},
    ],
)
def test_reject_invalid_thread_palette(tmp_path: Path, change: dict) -> None:
    path = tmp_path / "thread.json"
    path.write_text(json.dumps({**_document(), **change}), encoding="utf-8")
    with pytest.raises(ValueError, match="Needlepoint thread palette"):
        load_thread_palette(path)


@pytest.mark.parametrize("raw", [b"not json", b"\xff", b'{"brand":"A","brand":"B"}'])
def test_reject_malformed_or_ambiguous_json(tmp_path: Path, raw: bytes) -> None:
    path = tmp_path / "thread.json"
    path.write_bytes(raw)
    with pytest.raises(ValueError, match="Needlepoint thread palette"):
        load_thread_palette(path)


@pytest.mark.parametrize(
    "value",
    [
        True,
        " ",
        "/tmp/palette.json",
        "../palette.json",
        "C:\\palette.json",
        "https://example.test/palette.json",
        "palette.svg",
    ],
)
def test_palette_path_must_be_local_relative_json(value: object) -> None:
    with pytest.raises(ValueError, match="needlepoint_palette"):
        palette_path(value)
