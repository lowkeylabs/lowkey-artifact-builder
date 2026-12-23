"""Profile defaults resolved through ordinary Model configuration precedence."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import TYPE_CHECKING

from lowkey_artifact_builder.config import ConfigError

from .profiles import profile_defaults

if TYPE_CHECKING:
    from lowkey_artifact_builder.config import Resolver


def _defaults(resolver: Resolver) -> tuple[str, str]:
    """Raise a configuration error even during pre-validation fingerprint resolution."""
    try:
        return profile_defaults(resolver("needlepoint_profile"))
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc


def derive_needlepoint_sampling(resolver: Resolver) -> str:
    return _defaults(resolver)[0]


def derive_needlepoint_refinement(resolver: Resolver) -> str:
    return _defaults(resolver)[1]


DERIVED = {
    "needlepoint_sampling": derive_needlepoint_sampling,
    "needlepoint_refinement": derive_needlepoint_refinement,
}
