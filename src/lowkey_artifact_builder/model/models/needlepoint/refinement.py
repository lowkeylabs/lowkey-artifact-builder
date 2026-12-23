"""Conservative, one-pass removal of isolated low-contrast color islands."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator

import numpy as np
from numpy.typing import NDArray

from .color import rgb_to_lab

REFINEMENT_POLICY = "conservative-confetti-v1"
_MAX_ISLAND = 2
_MAX_CONTRAST = 18.0
_MAX_ERROR_INCREASE = 4.0
_CARDINAL = ((-1, 0), (0, -1), (0, 1), (1, 0))
_ALL = (*_CARDINAL, (-1, -1), (-1, 1), (1, -1), (1, 1))


def refinement_mode(value: object) -> str:
    if not isinstance(value, str) or value not in ("none", "conservative", "auto"):
        raise ValueError("needlepoint_refinement must be 'none', 'conservative', or 'auto'.")
    return value


def _neighbors(
    position: int,
    width: int,
    height: int,
    offsets: tuple[tuple[int, int], ...],
) -> Iterator[int]:
    y, x = divmod(position, width)
    for dy, dx in offsets:
        ny, nx = y + dy, x + dx
        if 0 <= ny < height and 0 <= nx < width:
            yield ny * width + nx


def _components(
    flat: list[int], width: int, height: int
) -> tuple[list[int], list[int], list[tuple[int, ...]]]:
    """Label same-color 8-connected occupied components in one traversal."""
    labels = [-1] * len(flat)
    sizes: list[int] = []
    small: list[tuple[int, ...]] = []
    for start, color in enumerate(flat):
        if color < 0 or labels[start] >= 0:
            continue
        label = len(sizes)
        labels[start] = label
        stack = [start]
        size = 0
        first: list[int] = []
        while stack:
            position = stack.pop()
            size += 1
            if size <= _MAX_ISLAND:
                first.append(position)
            for neighbor in _neighbors(position, width, height, _ALL):
                if labels[neighbor] < 0 and flat[neighbor] == color:
                    labels[neighbor] = label
                    stack.append(neighbor)
        sizes.append(size)
        if size <= _MAX_ISLAND:
            small.append(tuple(first))
    return labels, sizes, small


def _distance(first: NDArray[np.float64], second: NDArray[np.float64]) -> float:
    return float(np.linalg.norm(first - second))


def refine_cells(
    cells: NDArray[np.int32],
    samples: NDArray[np.uint8],
    palette_rgb: NDArray[np.uint8],
) -> tuple[NDArray[np.int32], dict[str, str | int]]:
    """Reassign eligible whole components using the immutable pre-pass grid.

    Grid owns input validation, palette identities and final reindexing.
    This function changes only occupied indices to already-used indices.
    """
    height, width = cells.shape
    flat: list[int] = cells.ravel().tolist()
    labels, sizes, candidates = _components(flat, width, height)
    palette_lab = rgb_to_lab(palette_rgb)
    sample_lab = rgb_to_lab(samples[..., :3].reshape(-1, 3))
    updated = flat.copy()
    merged = 0
    changed = 0
    for island in candidates:
        # A two-stitch diagonal is coherent evidence, not isolated noise.
        if len(island) == 2 and island[1] not in _neighbors(island[0], width, height, _CARDINAL):
            continue
        source = flat[island[0]]
        label = labels[island[0]]
        contacts: list[tuple[int, int]] = []
        protected = False
        for position in island:
            neighbors = tuple(_neighbors(position, width, height, _CARDINAL))
            if len(neighbors) != 4 or any(flat[n] < 0 for n in neighbors):
                # Preserve color at silhouettes, transparent holes and page edges.
                protected = True
                break
            contacts.extend((position, n) for n in neighbors if labels[n] != label)
        if protected or not contacts:
            continue
        support = Counter(labels[n] for _, n in contacts if sizes[labels[n]] > _MAX_ISLAND)
        if not support:
            continue
        target_label = min((-count, key) for key, count in support.items())[1]
        if 4 * support[target_label] < 3 * len(contacts):
            continue
        target_contacts = [(p, n) for p, n in contacts if labels[n] == target_label]
        if {p for p, _ in target_contacts} != set(island):
            continue
        target = flat[target_contacts[0][1]]
        if _distance(palette_lab[source], palette_lab[target]) > _MAX_CONTRAST:
            continue
        if any(_distance(sample_lab[p], sample_lab[n]) > _MAX_CONTRAST for p, n in target_contacts):
            continue
        if any(
            _distance(sample_lab[p], palette_lab[target])
            - _distance(sample_lab[p], palette_lab[source])
            > _MAX_ERROR_INCREASE
            for p in island
        ):
            continue
        for position in island:
            updated[position] = target
        merged += 1
        changed += len(island)
    result = np.asarray(updated, dtype=np.int32).reshape(cells.shape)
    return result, {
        "policy": REFINEMENT_POLICY,
        "merged_components": merged,
        "changed_cells": changed,
    }


def validate_refinement(value: object, occupied: int) -> None:
    """Validate optional persisted provenance without needing upstream samples."""
    if (
        not isinstance(value, dict)
        or set(value) != {"policy", "merged_components", "changed_cells"}
        or value.get("policy") != REFINEMENT_POLICY
    ):
        raise ValueError("Unsupported Needlepoint refinement metadata.")
    merged = value.get("merged_components")
    changed = value.get("changed_cells")
    if (
        type(merged) is not int
        or type(changed) is not int
        or not 0 <= merged <= changed <= 2 * merged
        or changed > occupied
    ):
        raise ValueError("Invalid Needlepoint refinement counts.")
