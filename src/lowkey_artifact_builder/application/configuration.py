"""
Reusable Realization configuration inspection.

Configuration inspection answers operator-oriented questions about the
construction configuration of an effective Artifact Realization:

    Which Model controls the Realization?
    Which construction parameters does that Model expose?
    What is the effective value of each parameter?
    Which configuration source supplied each effective value?

This module composes existing configuration resolution and Model capabilities.
It does not reconstruct configuration precedence, derivation, or Model
parameter semantics.

Inspection is read-only. It does not materialize Artifacts, write
configuration, manufacture Products, or otherwise mutate the Artifact.
"""

# File: src/lowkey_artifact_builder/application/configuration.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import tomlkit
from tomlkit.exceptions import ParseError
from tomlkit.toml_document import TOMLDocument

from lowkey_artifact_builder.config import (
    ConfigError,
    artifact_config_path,
    get_realization_names,
    get_resolver,
)
from lowkey_artifact_builder.config.config import (
    _load_artifact_document,
    _load_model_parameters,
    _write_artifact_document_atomic,
)
from lowkey_artifact_builder.model import (
    build_model_registry,
)

# =========================================================
# Structured application results
# =========================================================


@dataclass(
    frozen=True,
    slots=True,
)
class ConfigurationParameter:
    """
    Effective value and provenance for one construction parameter.

    name
        Model-defined construction parameter name.

    value
        Effective value resolved through the authoritative Resolver.

    source
        Configuration source reported by the authoritative Resolver.
    """

    name: str
    value: Any
    source: str


@dataclass(
    frozen=True,
    slots=True,
)
class RealizationConfiguration:
    """
    Effective construction configuration for one Artifact Realization.

    artifact_id
        Artifact identity.

    realization
        Effective Artifact Realization identity.

    model
        Model selected by the Realization's effective configuration.

    parameters
        Model-defined construction parameters in Model declaration order,
        with their effective values and provenance.
    """

    artifact_id: str
    realization: str
    model: str
    parameters: tuple[
        ConfigurationParameter,
        ...,
    ]


# =========================================================
# Public inspection operation
# =========================================================


def inspect_realization_configuration(
    artifact_id: str,
    realization: str,
    *,
    project_root: Path | None = None,
) -> RealizationConfiguration:
    """
    Inspect effective construction configuration for one Realization.

    Realization identity is established through the existing configuration
    discovery boundary.

    Effective values and provenance are delegated to the authoritative
    Resolver. The selected Model owns the construction-parameter inventory.

    This operation is read-only and does not persist configuration,
    materialize the Artifact, or execute manufacturing work.
    """

    root = project_root if project_root is not None else Path.cwd()

    realization_names = tuple(
        get_realization_names(
            artifact_id,
            project_root=root,
        )
    )

    if realization not in realization_names:
        raise ConfigError(
            f"Realization {realization!r} is not defined for Artifact {artifact_id!r}."
        )

    resolver = get_resolver(
        artifact_id,
        realization=realization,
        project_root=root,
    )

    model_name = resolver(
        "model",
    )

    if not isinstance(
        model_name,
        str,
    ):
        raise ConfigError(
            f"Model for Realization {realization!r} "
            f"of Artifact {artifact_id!r} must resolve to a string."
        )

    registry = build_model_registry()

    model = registry.get_model(
        model_name,
    )

    parameters = tuple(
        ConfigurationParameter(
            name=name,
            value=resolver(
                name,
            ),
            source=resolver.source(
                name,
            ),
        )
        for name in model.parameters
    )

    return RealizationConfiguration(
        artifact_id=artifact_id,
        realization=realization,
        model=model_name,
        parameters=parameters,
    )


# =========================================================
# Artifact configuration annotation
# =========================================================


_BEGIN_REFERENCE = "# BEGIN MODEL PARAMETER REFERENCE"
_END_REFERENCE = "# END MODEL PARAMETER REFERENCE"
_REFERENCE_GUIDANCE = (
    "# Reference only. Defaults are Model defaults, not effective Variant or workspace values.",
    "# Copy selected assignments into [parameters] or the intended Realization parameter table.",
    "# None means no explicit Model default; replace it with a valid TOML value.",
)
_LEGACY_GUIDANCE = "# Reference only. Uncomment and customize valid TOML values."
_REFERENCE_ASSIGNMENT = re.compile(r"# [A-Za-z0-9_-]+ = .*")


def _reference_parameter_order(
    defaults: dict[str, Any], consumed: tuple[str, ...], variant_names: tuple[str, ...]
) -> tuple[str, ...]:
    """Keep authored Model default order; locate optional overrides near their peers."""
    names = list(defaults)
    for name in (*consumed, *variant_names):
        if name in names:
            continue
        # Names are supplied by the Model, not a parallel parameter catalog.
        # E.g. top-label typography overrides follow top-label defaults.
        prefix = name.rpartition("_")[0]
        while "_" in prefix:
            peers = [
                index for index, existing in enumerate(names) if existing.startswith(f"{prefix}_")
            ]
            if peers:
                names.insert(peers[-1] + 1, name)
                break
            prefix = prefix.rpartition("_")[0]
        else:
            names.append(name)
    return tuple(names)


def render_model_parameter_reference() -> str:
    """Build the inactive reference once from registered Model declarations."""
    lines = [_BEGIN_REFERENCE, *_REFERENCE_GUIDANCE]
    registry = build_model_registry()

    try:
        for model in registry.all_models():
            defaults = _load_model_parameters(model.name)
            variant_names = tuple(name for variant in model.variants for name in variant.parameters)
            names = _reference_parameter_order(defaults, model.parameters, variant_names)
            lines.extend(("", f"# Model: {model.name}"))

            for name in names:
                value = defaults.get(name)
                if isinstance(value, dict) and not value:
                    rendered = "{}"
                else:
                    rendered = (
                        "None"
                        if value is None
                        else tomlkit.dumps({"value": value}).partition("=")[2].strip()
                    )
                # Even a multiline TOML default is strictly an inactive comment.
                parts = rendered.splitlines() or [""]
                lines.append(f"# {name} = {parts[0]}")
                lines.extend(f"# | {part}" for part in parts[1:])
                lines.extend(f"# | {note}" for note in model.parameter_reference.get(name, ()))
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"Unable to render Model parameter reference: {exc}") from exc

    lines.extend(("", _END_REFERENCE))
    return "\n".join(lines) + "\n"


def _generated_reference_line(line: str) -> bool:
    """Recognize the generated comment grammar, including older references."""
    text = line.rstrip("\r\n")
    return (
        text in (*_REFERENCE_GUIDANCE, _LEGACY_GUIDANCE)
        or text.startswith(("# Model: ", "# | "))
        or _REFERENCE_ASSIGNMENT.fullmatch(text) is not None
    )


def apply_model_parameter_reference(document: TOMLDocument, reference: str) -> TOMLDocument:
    """Refresh the generated comments without changing authored TOML semantics."""
    original = tomlkit.dumps(document)
    lines = original.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == _BEGIN_REFERENCE]
    ends = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == _END_REFERENCE]
    if starts or ends:
        if len(starts) != 1 or len(ends) != 1 or ends[0] <= starts[0]:
            raise ConfigError(
                "Artifact configuration contains an incomplete or invalid generated Model parameter reference."
            )
        begin, end = starts[0], ends[0]
        # Retain authored active assignments and notes, even if the operator
        # placed them inside the previous generated region. Comments shaped
        # like reference assignments belong to the generated region itself.
        retained = [line for line in lines[begin + 1 : end] if not _generated_reference_line(line)]
        while retained and not retained[0].strip():
            retained.pop(0)
        while retained and not retained[-1].strip():
            retained.pop()

        prefix = lines[:begin]
        while prefix and not prefix[-1].strip():
            prefix.pop()
        if retained and prefix:
            prefix.append("\n")
        lines = [*prefix, *retained, *lines[end + 1 :]]

    # Normalize only trailing blank lines so repeated refresh is stable.
    while lines and not lines[-1].strip():
        lines.pop()
    authored = "".join(lines).rstrip("\r\n")
    text = (authored + "\n\n" if authored else "") + reference
    try:
        annotated = tomlkit.parse(text)
    except ParseError as exc:
        raise ConfigError("Unable to refresh Model parameter reference safely.") from exc

    # In particular, refuse to alter multiline TOML values that may contain
    # text resembling generated markers or comments.
    if annotated.unwrap() != document.unwrap():
        raise ConfigError("Model parameter annotation would change active Artifact configuration.")
    return annotated


def annotate_artifact_configuration(
    artifact_id: str,
    *,
    project_root: Path | None = None,
) -> Path:
    """Append or refresh the same inactive reference used by CREATE.

    The reference records Model declarations, not effective configuration.
    Existing active configuration and authored notes remain intact.
    """
    root = project_root if project_root is not None else Path.cwd()
    path = artifact_config_path(artifact_id, project_root=root)
    if not path.is_file():
        raise ConfigError(f"Artifact {artifact_id!r} is not defined.")

    document = _load_artifact_document(path)
    annotated = apply_model_parameter_reference(document, render_model_parameter_reference())
    _write_artifact_document_atomic(path, annotated)
    return path


# =========================================================
# Exports
# =========================================================

__all__ = [
    "ConfigurationParameter",
    "RealizationConfiguration",
    "annotate_artifact_configuration",
    "apply_model_parameter_reference",
    "inspect_realization_configuration",
    "render_model_parameter_reference",
]
