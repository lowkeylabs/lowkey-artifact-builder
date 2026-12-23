"""Model-owned configuration invariants."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from lowkey_artifact_builder.config import ConfigError
from lowkey_artifact_builder.model.validation import ConfigurationResolver, ConfigurationValidator

from .layout import _columns, color_limit, mesh_value, sampling_mode, width_value
from .profiles import profile_name
from .refinement import refinement_mode
from .thread_palette import palette_path


def _dimensions(resolver: ConfigurationResolver) -> None:
    try:
        _columns(
            mesh_value(resolver("needlepoint_mesh")),
            width_value(resolver("needlepoint_width")),
        )
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc


def _colors(resolver: ConfigurationResolver) -> None:
    try:
        color_limit(resolver("needlepoint_color_count"))
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc


def _sampling(resolver: ConfigurationResolver) -> None:
    try:
        sampling_mode(resolver("needlepoint_sampling"))
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc


def _palette(resolver: ConfigurationResolver) -> None:
    try:
        palette_path(resolver("needlepoint_palette"))
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc


def _refinement(resolver: ConfigurationResolver) -> None:
    try:
        refinement_mode(resolver("needlepoint_refinement"))
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc


def _profile(resolver: ConfigurationResolver) -> None:
    try:
        profile_name(resolver("needlepoint_profile"))
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc


VALIDATORS = (
    ConfigurationValidator(("needlepoint_mesh", "needlepoint_width"), _dimensions),
    ConfigurationValidator(("needlepoint_color_count",), _colors),
    ConfigurationValidator(("needlepoint_profile",), _profile),
    ConfigurationValidator(("needlepoint_sampling", "needlepoint_profile"), _sampling),
    ConfigurationValidator(("needlepoint_palette",), _palette),
    ConfigurationValidator(("needlepoint_refinement", "needlepoint_profile"), _refinement),
)
