"""Named processing defaults and bounded, evidence-based refinement selection."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .color import cie76_summary, rgb_to_lab
from .layout import AREA_POLICY, EDGE_POLICY
from .refinement import REFINEMENT_POLICY, refinement_mode, validate_refinement

PROFILE_VERSION = "needlepoint-profiles-v1"
AUTO_POLICY = "bounded-refinement-selection-v1"
_MAX_MEAN_INCREASE = 0.05
_MAX_P95_INCREASE = 0.10
_DEFAULTS = {
    "custom": ("area", "none"),
    "baseline": ("area", "none"),
    "photographic": ("area", "conservative"),
    "graphic": ("edge-preserving", "none"),
    "auto": ("area", "auto"),
}


def profile_name(value: object) -> str:
    if not isinstance(value, str) or value not in _DEFAULTS:
        raise ValueError(
            "needlepoint_profile must be 'custom', 'baseline', 'photographic', 'graphic', or 'auto'."
        )
    return value


def profile_defaults(value: object) -> tuple[str, str]:
    return _DEFAULTS[profile_name(value)]


def profile_metadata(profile: str, sampling: str, refinement: str) -> dict[str, str]:
    return {
        "name": profile_name(profile),
        "version": PROFILE_VERSION,
        "sampling": {AREA_POLICY: "area", EDGE_POLICY: "edge-preserving"}[sampling],
        "refinement": refinement_mode(refinement),
    }


def _decision(
    merged: int, mean: float, p95: float, candidate_mean: float, candidate_p95: float
) -> tuple[str, str]:
    if not merged:
        return "none", "no-eligible-components"
    if candidate_mean > mean + _MAX_MEAN_INCREASE or candidate_p95 > p95 + _MAX_P95_INCREASE:
        return "none", "color-error-budget"
    return "conservative", "merged-within-color-error-budget"


def select_refinement(
    baseline: NDArray[np.int32],
    candidate: NDArray[np.int32],
    palette_rgb: NDArray[np.uint8],
    reference: NDArray[np.uint8],
    candidate_metadata: dict[str, str | int],
) -> dict[str, Any]:
    """Compare two indexed assignments against the same immutable area sample."""
    occupied = baseline >= 0
    if (
        reference.dtype != np.uint8
        or reference.shape != (*baseline.shape, 4)
        or not np.array_equal(reference[..., 3], occupied.astype(np.uint8) * 255)
        or not np.array_equal(candidate >= 0, occupied)
        or not np.any(occupied)
    ):
        raise ValueError("Automatic Needlepoint refinement requires unchanged area occupancy.")
    labs = rgb_to_lab(palette_rgb)
    reference_lab = rgb_to_lab(reference[..., :3][occupied])
    mean, p95 = cie76_summary(labs[baseline[occupied]], reference_lab)
    candidate_mean, candidate_p95 = cie76_summary(labs[candidate[occupied]], reference_lab)
    merged = int(candidate_metadata["merged_components"])
    changed = int(candidate_metadata["changed_cells"])
    selected, reason = _decision(merged, mean, p95, candidate_mean, candidate_p95)
    return {
        "policy": AUTO_POLICY,
        "selected": selected,
        "reason": reason,
        "candidate_merged_components": merged,
        "candidate_changed_cells": changed,
        "baseline_mean": mean,
        "baseline_p95": p95,
        "candidate_mean": candidate_mean,
        "candidate_p95": candidate_p95,
    }


def _nonnegative(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError("Invalid Needlepoint automatic refinement error metric.")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError("Invalid Needlepoint automatic refinement error metric.") from exc
    if not math.isfinite(number) or number < 0:
        raise ValueError("Invalid Needlepoint automatic refinement error metric.")
    return number


def validate_profile_metadata(document: dict[str, Any], occupied: int) -> None:
    """Verify recorded effective policies and automatic decision consistency."""
    if "profile" not in document:
        if "refinement_selection" in document:
            raise ValueError("Needlepoint automatic selection lacks profile provenance.")
        return
    profile = document["profile"]
    if not isinstance(profile, dict) or set(profile) != {
        "name",
        "version",
        "sampling",
        "refinement",
    }:
        raise ValueError("Invalid Needlepoint profile metadata.")
    name = profile_name(profile["name"])
    refinement = refinement_mode(profile["refinement"])
    if profile != profile_metadata(name, document["sampling"]["policy"], refinement):
        raise ValueError("Inconsistent Needlepoint profile metadata.")
    if refinement != "auto":
        if "refinement_selection" in document or (
            ("refinement" in document) != (refinement == "conservative")
        ):
            raise ValueError("Inconsistent Needlepoint profile refinement.")
        return
    selection = document.get("refinement_selection")
    if (
        not isinstance(selection, dict)
        or set(selection)
        != {
            "policy",
            "selected",
            "reason",
            "candidate_merged_components",
            "candidate_changed_cells",
            "baseline_mean",
            "baseline_p95",
            "candidate_mean",
            "candidate_p95",
        }
        or selection["policy"] != AUTO_POLICY
    ):
        raise ValueError("Invalid Needlepoint automatic refinement selection.")
    candidate_metadata = {
        "policy": REFINEMENT_POLICY,
        "merged_components": selection["candidate_merged_components"],
        "changed_cells": selection["candidate_changed_cells"],
    }
    validate_refinement(candidate_metadata, occupied)
    mean, p95, candidate_mean, candidate_p95 = (
        _nonnegative(selection[key])
        for key in ("baseline_mean", "baseline_p95", "candidate_mean", "candidate_p95")
    )
    selected, reason = _decision(
        selection["candidate_merged_components"], mean, p95, candidate_mean, candidate_p95
    )
    if (
        selection["selected"] != selected
        or selection["reason"] != reason
        or (selected == "conservative" and document.get("refinement") != candidate_metadata)
        or (selected == "none" and "refinement" in document)
    ):
        raise ValueError("Inconsistent Needlepoint automatic refinement selection.")
