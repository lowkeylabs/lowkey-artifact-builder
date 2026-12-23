"""Authorized local JSON palette parsing and deterministic CIE76 matching."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import Any

import numpy as np

from .color import rgb_to_lab

MAX_PALETTE_BYTES = 4 * 1024 * 1024
MAX_THREADS = 4096
MATCH_POLICY = "cie76-nearest-code-v1"
THREAD_COLOR_POLICY = "occupied-rgb-mediancut-no-dither-cie76-thread-v1"
_RGB = re.compile(r"[0-9A-Fa-f]{6}")
_SHA = re.compile(r"[0-9a-f]{64}")


def palette_path(value: object) -> str:
    """Validate authored syntax; the existing input planner resolves ownership."""
    if not isinstance(value, str):
        raise ValueError("needlepoint_palette must be empty or a local relative .json path.")
    if value == "":
        return value
    path = Path(value)
    windows = PureWindowsPath(value)
    if (
        not value.strip()
        or path.suffix.lower() != ".json"
        or path.is_absolute()
        or windows.drive
        or windows.root
        or ".." in path.parts
        or ".." in windows.parts
        or ":" in value
        or "\x00" in value
    ):
        raise ValueError("needlepoint_palette must be empty or a local relative .json path.")
    return value


def _nonblank(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Needlepoint thread palette {label} must be a nonblank string.")
    return value


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Needlepoint thread palette contains duplicate JSON fields.")
        result[key] = value
    return result


@dataclass(frozen=True, slots=True)
class ThreadColor:
    code: str
    name: str
    rgb: str


@dataclass(frozen=True, slots=True)
class ThreadPalette:
    brand: str
    version: str
    provenance: str
    sha256: str
    colors: tuple[ThreadColor, ...]

    def source_metadata(self) -> dict[str, str]:
        return {
            "mode": "thread",
            "brand": self.brand,
            "version": self.version,
            "provenance": self.provenance,
            "sha256": self.sha256,
            "matching": MATCH_POLICY,
        }

    def match(self, centers: list[str]) -> dict[str, ThreadColor]:
        """Match reduced RGB centers, not individual source samples."""
        threads = sorted(self.colors, key=lambda color: color.code)
        labs = rgb_to_lab(
            np.asarray([list(bytes.fromhex(thread.rgb)) for thread in threads], dtype=np.uint8)
        )
        center_labs = rgb_to_lab(
            np.asarray([list(bytes.fromhex(center)) for center in centers], dtype=np.uint8)
        )
        result: dict[str, ThreadColor] = {}
        for center, lab in zip(centers, center_labs, strict=True):
            distance = np.sum((labs - lab) ** 2, axis=1)
            # The palette is code-sorted; all distances within absolute
            # tolerance of the minimum are ties, independent of input order.
            minimum = float(distance.min())
            index = int(np.flatnonzero(distance <= minimum + 1e-12)[0])
            result[center] = threads[index]
        return result


def load_thread_palette(path: Path) -> ThreadPalette:
    """Read exact file bytes for provenance and reject invalid palette data."""
    try:
        with path.open("rb") as file:
            raw = file.read(MAX_PALETTE_BYTES + 1)
        if len(raw) > MAX_PALETTE_BYTES:
            raise ValueError("Needlepoint thread palette exceeds the 4 MiB file limit.")
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Cannot read Needlepoint thread palette as UTF-8 JSON.") from exc
    if (
        not isinstance(document, dict)
        or set(document) != {"schema_version", "brand", "version", "provenance", "colors"}
        or type(document.get("schema_version")) is not int
        or document["schema_version"] != 1
    ):
        raise ValueError("Unsupported Needlepoint thread palette schema.")
    brand = _nonblank(document["brand"], "brand")
    version = _nonblank(document["version"], "version")
    provenance = _nonblank(document["provenance"], "provenance")
    entries = document["colors"]
    if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_THREADS:
        raise ValueError("Needlepoint thread palette must contain 1–4096 colors.")
    colors: list[ThreadColor] = []
    codes: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"code", "name", "rgb"}:
            raise ValueError("Invalid Needlepoint thread palette color entry.")
        code = _nonblank(entry["code"], "code")
        name = _nonblank(entry["name"], "name")
        rgb = entry["rgb"]
        if not isinstance(rgb, str) or _RGB.fullmatch(rgb) is None:
            raise ValueError("Needlepoint thread palette RGB must contain six hexadecimal digits.")
        if code in codes:
            raise ValueError(f"Needlepoint thread palette contains duplicate code {code!r}.")
        codes.add(code)
        colors.append(ThreadColor(code, name, rgb.upper()))
    return ThreadPalette(brand, version, provenance, hashlib.sha256(raw).hexdigest(), tuple(colors))


def validate_palette_source(value: object) -> bool:
    """Return whether persisted Grid metadata uses the thread identity contract."""
    if value == {"mode": "rgb"}:
        return False
    if (
        not isinstance(value, dict)
        or set(value) != {"mode", "brand", "version", "provenance", "sha256", "matching"}
        or value.get("mode") != "thread"
        or value.get("matching") != MATCH_POLICY
    ):
        raise ValueError("Unsupported Needlepoint palette source.")
    for key in ("brand", "version", "provenance"):
        _nonblank(value.get(key), key)
    digest = value.get("sha256")
    if not isinstance(digest, str) or _SHA.fullmatch(digest) is None:
        raise ValueError("Invalid Needlepoint thread palette digest.")
    return True
