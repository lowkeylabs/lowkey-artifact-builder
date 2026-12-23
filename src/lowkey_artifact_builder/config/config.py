"""
Artifact configuration resolution and persistence.

Configuration is resolved through increasingly specific scopes:

    config/parameters.toml
        System-wide parameter defaults and reference data.

    model/models/<model>/parameters.toml
        Model-specific parameter defaults.

    model-defined variant
        Reusable Model-scoped sparse parameter overrides applied over
        Model defaults.

    workspace.toml
        Optional project-level parameter overrides.

    artifact configuration
        Artifact-specific Variant selection and parameter overrides.
        Historical explicit realizations may additionally provide a
        distinct artifact-scoped runtime realization name.

Effective configured parameter precedence is:

    realization
        >
    artifact
        >
    workspace
        >
    variant
        >
    model
        >
    system

Ordinary artifact configuration without explicit realizations uses the
selected Variant's local name as the historical runtime realization
coordinate. When no specialized Variant is selected, the Model's
"default" Variant therefore uses the runtime realization name "default".
Artifact-level configuration continues to occupy the later customization
scope, preserving established configuration precedence.

Models may additionally define derived values in derived.py.

Derived values are evaluated lazily. An explicitly configured value
always takes precedence over a derivation of the same name.

The Resolver presents configured and derived values through a single
interface while retaining provenance information for configuration
inspection and diagnostics. It also exposes artifact, realization,
model, and variant identity.

The system configuration may contain reference data such as the
[colors] catalog. Reference data does not participate in normal
parameter resolution.

Artifact configuration persistence is also owned by this subsystem.
Artifact configuration is stored at:

    artifacts/<artifact_id>/artifact.toml

An artifact may use ordinary single-Model configuration or declare
explicit named realizations. In ordinary configuration, Variant identity
is represented by the Model and the selected Variant's local name, which
also serves as the historical runtime realization coordinate.

Explicit named realizations remain a supported compatibility form.
Their names are artifact-scoped and may remain distinct from the local
name of the Model-scoped Variant they select. They may also provide
realization-specific parameter overrides.

Artifact TOML files are intentionally sparse. Only Artifact-specific
Variant selection, compatibility realization choices, and parameter
overrides need to be persisted.

Artifact TOML files are read and written with tomlkit so that comments,
ordering, whitespace, and other presentation details survive interactive
configuration updates.
"""
# File: src/lowkey_artifact_builder/config/config.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import importlib
import os
import tempfile
import tomllib
from collections.abc import Callable, Mapping, MutableMapping
from pathlib import Path
from typing import Any

import tomlkit
from tomlkit.exceptions import ParseError
from tomlkit.toml_document import TOMLDocument

from lowkey_artifact_builder.model import (
    ProductDependencyBinding,
    ProductDependencySpec,
    build_model_registry,
)

# =========================================================
# Types
# =========================================================


type Derivation = Callable[
    ["Resolver"],
    Any,
]

type Derivations = Mapping[
    str,
    Derivation,
]

# =========================================================
# Exceptions
# =========================================================


class ConfigError(RuntimeError):
    """
    Raised when artifact configuration cannot be resolved or persisted.
    """


# =========================================================
# Resolver
# =========================================================


class Resolver:
    """
    Resolve configured and derived artifact values.

    Configured values have already been merged according to
    configuration precedence before the Resolver is constructed.

    Derived values are evaluated lazily and cached for the lifetime of
    the Resolver.

    If a configured value and a derivation share the same name, the
    configured value wins. This permits derived values to be explicitly
    overridden when necessary.
    """

    def __init__(
        self,
        values: Mapping[str, Any],
        provenance: Mapping[str, str],
        *,
        derivations: Derivations | None = None,
        colors: Mapping[str, Any] | None = None,
        system_values: Mapping[str, Any] | None = None,
    ) -> None:
        """
        Construct a resolver.
        """

        self._values = dict(values)
        self._provenance = dict(provenance)

        self._system_values = dict(system_values or {})

        self._derivations = dict(derivations or {})

        self._colors = dict(colors or {})

        self._derived_cache: dict[
            str,
            Any,
        ] = {}

        self._resolving: list[str] = []

    # =====================================================
    # Resolution
    # =====================================================

    def __call__(
        self,
        name: str,
    ) -> Any:
        """
        Resolve a configuration value by name.
        """

        return self.resolve(
            name,
        )

    def resolve(
        self,
        name: str,
    ) -> Any:
        """
        Resolve a configured or derived value.

        Explicitly configured values always take precedence over
        derivations.
        """

        if name in self._values:
            return self._values[name]

        if name in self._derived_cache:
            return self._derived_cache[name]

        derivation = self._derivations.get(name)

        if derivation is None:
            raise ConfigError(f"Unknown configuration value {name!r}.")

        if name in self._resolving:
            cycle_start = self._resolving.index(name)

            cycle = self._resolving[cycle_start:] + [name]

            raise ConfigError("Derived configuration cycle detected: " + " -> ".join(cycle))

        self._resolving.append(name)

        try:
            value = derivation(self)
        finally:
            self._resolving.pop()

        self._derived_cache[name] = value

        return value

    def system_value(
        self,
        name: str,
    ) -> Any:
        """
        Return the system-configured value of a parameter.

        System values are the unresolved parameter defaults loaded from the
        packaged system configuration. Later configuration scopes do not affect
        this value.
        """

        try:
            return self._system_values[name]

        except KeyError as exc:
            raise ConfigError(f"Unknown system configuration value {name!r}.") from exc

    def with_values(
        self,
        values: Mapping[str, Any],
        *,
        provenance: str,
    ) -> Resolver:
        """
        Return a resolver with explicit values overlaid on this resolver.

        The original resolver is not modified.

        Existing configured values, derivations, and colors remain
        available. Values supplied by the overlay take precedence over
        both configured and derived values.

        The supplied provenance identifies the source of every overlaid
        value.
        """

        resolved_values = dict(
            self._values,
        )

        resolved_values.update(
            values,
        )

        resolved_provenance = dict(
            self._provenance,
        )

        for name in values:
            resolved_provenance[name] = provenance

        return Resolver(
            values=resolved_values,
            provenance=resolved_provenance,
            derivations=self._derivations,
            colors=self._colors,
            system_values=self._system_values,
        )

    # =====================================================
    # Parameter introspection
    # =====================================================

    def has(
        self,
        name: str,
    ) -> bool:
        """
        Return whether a configured or derived value exists.
        """

        return name in self._values or name in self._derivations

    def source(
        self,
        name: str,
    ) -> str:
        """
        Return the provenance of a resolved value.

        Configured values report the scope that supplied them.

        A configured value that also has a derivation reports that the
        configured value overrides the derivation.
        """

        if name in self._values:
            source = self._provenance[name]

            if name in self._derivations:
                return f"{source} (overrides derived)"

            return source

        if name in self._derivations:
            return "derived"

        raise ConfigError(f"Unknown configuration value {name!r}.")

    def names(
        self,
    ) -> tuple[str, ...]:
        """
        Return all configured and derived value names.
        """

        return tuple(sorted(set(self._values) | set(self._derivations)))

    def configured_names(
        self,
    ) -> tuple[str, ...]:
        """
        Return explicitly configured value names.
        """

        return tuple(sorted(self._values))

    def derived_names(
        self,
    ) -> tuple[str, ...]:
        """
        Return names having derivations.
        """

        return tuple(sorted(self._derivations))

    def as_dict(
        self,
    ) -> dict[str, Any]:
        """
        Resolve all known values into a dictionary.

        This is primarily intended for configuration inspection and
        diagnostic consumers requiring the complete resolved value set.
        """

        return {name: self.resolve(name) for name in self.names()}

    # =====================================================
    # Color catalog
    # =====================================================

    @property
    def colors(
        self,
    ) -> Mapping[str, Any]:
        """
        Return the system color catalog.

        Color definitions are reference data and are not part of the
        normal parameter-resolution hierarchy.
        """

        return self._colors

    def has_color(
        self,
        name: str,
    ) -> bool:
        """
        Return whether the color catalog contains a color.
        """

        return name in self._colors

    def color(
        self,
        name: str,
    ) -> Any:
        """
        Return a color catalog entry.
        """

        try:
            return self._colors[name]

        except KeyError as exc:
            raise ConfigError(f"Unknown color {name!r}.") from exc


# =========================================================
# Public factory
# =========================================================


def get_resolver(
    artifact_id: str,
    *,
    model: str | None = None,
    variant: str | None = None,
    realization: str | None = None,
    project_root: Path | str | None = None,
) -> Resolver:
    """
    Construct the resolver for one artifact configuration.

    Every registered Model Variant provides a canonical default
    Realization named:

        <model>_<variant-local-name>

    An additional named Realization may select a qualified Variant:

        <model>.<variant-local-name>

    Artifact-local Model Variant tables, such as [shape.ornament],
    provide sparse overrides shared by all Realizations selecting
    that Model Variant.

    Configuration precedence is:

        system
            <
        model
            <
        registered variant
            <
        workspace
            <
        artifact
            <
        artifact-local variant
            <
        realization

    The current working directory is used as the project root unless
    project_root is explicitly supplied.
    """

    _validate_artifact_id(artifact_id)

    root = _project_root(project_root)

    # -----------------------------------------------------
    # System configuration
    # -----------------------------------------------------

    system_document = _load_system_document()

    system_parameters = _parameters_from_document(
        system_document,
        source="system parameters",
    )

    colors = _colors_from_document(system_document)

    # -----------------------------------------------------
    # Artifact configuration and Model registry
    # -----------------------------------------------------

    artifact_document = load_artifact_config(
        artifact_id,
        project_root=root,
    )

    registry = build_model_registry()

    # Validate all declared artifact-local Model Variant tables,
    # including those not selected by this Realization.

    artifact_variant_tables = _artifact_variant_tables(
        artifact_document,
        registry,
    )

    # -----------------------------------------------------
    # Runtime Realization identity
    # -----------------------------------------------------

    explicit_realizations = "realizations" in artifact_document

    if explicit_realizations:
        configured_artifact_variant = None
    else:
        configured_artifact_variant = _artifact_variant(
            artifact_document,
        )

    requested_realization = realization

    if requested_realization is None and not explicit_realizations:
        if variant is not None:
            requested_realization = variant
        elif configured_artifact_variant is not None:
            requested_realization = configured_artifact_variant

    realization_name = _resolve_realization_name(
        artifact_document,
        requested_realization,
        registry,
    )

    realization_document = _realization_document(
        artifact_document,
        realization_name,
        registry,
    )

    configured_model = _artifact_model(
        realization_document,
    )

    configured_variant = _artifact_variant(
        realization_document,
    )

    # -----------------------------------------------------
    # Default Realization identity
    # -----------------------------------------------------

    default_selection = _default_realization_selection(
        realization_name,
        registry,
    )

    if default_selection is not None:
        configured_model, configured_variant = default_selection

    # -----------------------------------------------------
    # Qualified Variant identity
    # -----------------------------------------------------

    qualified_variant_selection = None

    if configured_variant is not None:
        qualified_variant_selection = _qualified_variant_selection(
            configured_variant,
            registry,
        )

    if qualified_variant_selection is not None:
        qualified_model, local_variant = qualified_variant_selection

        if configured_model is not None and configured_model != qualified_model:
            raise ConfigError(
                f"Realization {realization_name!r} declares model "
                f"{configured_model!r}, but qualified variant "
                f"{configured_variant!r} selects model "
                f"{qualified_model!r}."
            )

        configured_model = qualified_model
        configured_variant = local_variant

    # -----------------------------------------------------
    # Model and Variant selection
    # -----------------------------------------------------

    model_name = _resolve_model_name(
        artifact_id,
        configured_model=configured_model,
        requested_model=model,
    )

    if variant is not None:
        variant_name = variant
    elif configured_variant is not None:
        variant_name = configured_variant
    elif realization is not None and not explicit_realizations:
        variant_name = realization_name
    else:
        variant_name = None

    # -----------------------------------------------------
    # Model configuration
    # -----------------------------------------------------

    model_parameters = _load_model_parameters(
        model_name,
    )

    derivations = _load_model_derivations(
        model_name,
    )

    model_spec = registry.get_model(
        model_name,
    )

    resolved_variant = _resolve_variant(
        model_spec,
        variant_name,
    )

    # -----------------------------------------------------
    # Workspace configuration
    # -----------------------------------------------------

    from .paths import flat_context

    context = flat_context(root)
    workspace_root = (
        context.library_root if context is not None and context.library_root is not None else root
    )
    workspace_document = _load_optional_toml(
        workspace_root / "workspace.toml",
    )

    workspace_parameters = _parameters_from_document(
        workspace_document,
        source="workspace",
    )

    # -----------------------------------------------------
    # Artifact and Realization parameters
    # -----------------------------------------------------

    artifact_parameters = _artifact_parameters(
        artifact_document,
    )

    # Select the Artifact-local overrides for the resolved
    # Model Variant. Other Model Variant tables remain isolated.

    artifact_variant_parameters = artifact_variant_tables.get(
        (model_name, resolved_variant.name),
        {},
    )

    if explicit_realizations:
        realization_parameters = _artifact_parameters(
            realization_document,
        )

        _validate_realization_parameters(
            realization_name,
            realization_parameters,
            model_parameters=model_parameters,
            model_derivations=derivations,
            model_spec=model_spec,
        )
    else:
        realization_parameters = {}

    # -----------------------------------------------------
    # Merge configured values
    # -----------------------------------------------------

    values: dict[str, Any] = {}
    provenance: dict[str, str] = {}

    _merge(
        values,
        provenance,
        system_parameters,
        source="system",
    )

    _merge(
        values,
        provenance,
        model_parameters,
        source="model",
    )

    _merge(
        values,
        provenance,
        resolved_variant.parameters,
        source=f"variant {resolved_variant.name!r}",
    )

    _merge(
        values,
        provenance,
        workspace_parameters,
        source="workspace",
    )

    _merge(
        values,
        provenance,
        artifact_parameters,
        source="artifact",
    )

    _merge(
        values,
        provenance,
        artifact_variant_parameters,
        source=f"artifact variant {model_name}.{resolved_variant.name}",
    )

    if explicit_realizations:
        _merge(
            values,
            provenance,
            realization_parameters,
            source=f"realization {realization_name!r}",
        )

    # -----------------------------------------------------
    # Artifact, Model, Variant, and runtime identity
    # -----------------------------------------------------

    values["artifact_id"] = artifact_id
    provenance["artifact_id"] = "artifact"

    values["realization"] = realization_name

    if explicit_realizations:
        provenance["realization"] = "artifact"
    elif realization is not None or variant is not None:
        provenance["realization"] = "selection"
    elif configured_artifact_variant is not None:
        provenance["realization"] = "artifact"
    else:
        provenance["realization"] = "implicit default"

    values["model"] = model_name

    if default_selection is not None:
        provenance["model"] = f"realization {realization_name!r}"
    elif qualified_variant_selection is not None:
        provenance["model"] = f"realization {realization_name!r}"
    elif configured_model is not None:
        provenance["model"] = (
            f"realization {realization_name!r}" if explicit_realizations else "artifact"
        )
    else:
        provenance["model"] = "setup"

    values["variant"] = resolved_variant.name

    if default_selection is not None:
        provenance["variant"] = f"realization {realization_name!r}"
    elif qualified_variant_selection is not None:
        provenance["variant"] = f"realization {realization_name!r}"
    elif variant is not None:
        provenance["variant"] = "selection"
    elif configured_variant is not None:
        provenance["variant"] = (
            f"realization {realization_name!r}" if explicit_realizations else "artifact"
        )
    elif realization is not None and not explicit_realizations:
        provenance["variant"] = "selection"
    else:
        provenance["variant"] = "default"

    return Resolver(
        values,
        provenance,
        derivations=derivations,
        colors=colors,
        system_values=system_parameters,
    )


def get_realization_names(
    artifact_id: str,
    *,
    project_root: Path | str | None = None,
) -> tuple[str, ...]:
    """
    Return the effective Realization names for one Artifact.

    Every automatically applicable registered Model Variant contributes one
    canonical default Realization named:

        <model>_<variant-local-name>

    Models requiring deliberate Artifact-specific wiring can opt out of the
    implicit catalog; their Variants remain discoverable and an explicit
    Realization declaration (or legacy top-level Model selection) enables them.
    Artifact-declared Realizations augment that default catalog.

    When an Artifact declares a Realization having the same name as a
    canonical default Realization, the declaration customizes that existing
    Realization rather than creating a second Realization.

    Additional Artifact-defined Realizations are appended in artifact.toml
    declaration order.
    """

    _validate_artifact_id(artifact_id)

    root = _project_root(project_root)

    artifact_document = load_artifact_config(
        artifact_id,
        project_root=root,
    )

    registry = build_model_registry()

    default_names = tuple(
        f"{model.name}_{variant.name}"
        for model in registry.all_models()
        if model.implicit_realizations or artifact_document.get("model") == model.name
        for variant in model.variants
    )

    realizations = artifact_document.get("realizations")

    if realizations is None:
        return default_names

    if not isinstance(
        realizations,
        Mapping,
    ):
        raise ConfigError("The [realizations] section in artifact.toml must be a TOML table.")

    default_name_set = set(default_names)

    additional_names = tuple(name for name in realizations if name not in default_name_set)

    return default_names + additional_names


def _product_dependency_binding_name(
    dependency: ProductDependencySpec,
) -> str:
    """
    Return the artifact-configuration key for one Product dependency.

    Named dependencies use their consumer-semantic role. Legacy unnamed
    dependencies retain their producer Product name as the configuration key.
    """

    return dependency.name or dependency.product


def has_product_dependency_binding(
    artifact_id: str,
    dependency: ProductDependencySpec,
    *,
    realization: str | None = None,
    project_root: Path | str | None = None,
) -> bool:
    """
    Return whether configuration supplies a binding for one dependency.

    A binding on the selected consumer Realization takes precedence over
    an Artifact-level binding.

    When realization is omitted, preserve the historical Artifact-only
    lookup behavior.

    This function tests presence. Binding contents are validated by
    get_product_dependency_binding().
    """

    _validate_artifact_id(artifact_id)

    root = _project_root(project_root)

    artifact_document = load_artifact_config(
        artifact_id,
        project_root=root,
    )

    dependency_name = _product_dependency_binding_name(dependency)

    if realization is not None:
        realizations = artifact_document.get("realizations", {})

        if not isinstance(realizations, Mapping):
            raise ConfigError("The [realizations] section in artifact.toml must be a TOML table.")

        realization_document = realizations.get(realization, {})

        if not isinstance(realization_document, Mapping):
            raise ConfigError(f"Realization {realization!r} must be a TOML table.")

        realization_dependencies = realization_document.get(
            "product_dependencies",
        )

        if realization_dependencies is not None:
            if not isinstance(realization_dependencies, Mapping):
                raise ConfigError(
                    f"The [product_dependencies] section in "
                    f"realization {realization!r} must be a TOML table."
                )

            if dependency_name in realization_dependencies:
                return True

    product_dependencies = artifact_document.get(
        "product_dependencies",
    )

    if product_dependencies is None:
        return False

    if not isinstance(product_dependencies, Mapping):
        raise ConfigError(
            "The [product_dependencies] section in artifact.toml must be a TOML table."
        )

    return dependency_name in product_dependencies


def get_product_dependency_binding(
    artifact_id: str,
    dependency: ProductDependencySpec,
    *,
    realization: str | None = None,
    project_root: Path | str | None = None,
) -> ProductDependencyBinding:
    """
    Resolve one configured Product dependency binding.

    The selected consumer Realization's binding takes precedence over
    the Artifact-level binding. If no Realization binding exists, the
    Artifact-level binding remains the fallback.

    Omitting realization preserves historical Artifact-only behavior.

    Model, stage, and product belong to the declarative dependency.
    Explicitly configured values must match that declaration.

    The declarative producer Variant does not constrain the explicit
    producer Realization selection.
    """

    _validate_artifact_id(artifact_id)

    root = _project_root(project_root)

    artifact_document = load_artifact_config(
        artifact_id,
        project_root=root,
    )

    dependency_name = _product_dependency_binding_name(dependency)

    product_dependencies = artifact_document.get(
        "product_dependencies",
    )

    if product_dependencies is not None and not isinstance(
        product_dependencies,
        Mapping,
    ):
        raise ConfigError(
            "The [product_dependencies] section in artifact.toml must be a TOML table."
        )

    configured = None

    if realization is not None:
        realizations = artifact_document.get("realizations", {})

        if not isinstance(realizations, Mapping):
            raise ConfigError("The [realizations] section in artifact.toml must be a TOML table.")

        realization_document = realizations.get(realization, {})

        if not isinstance(realization_document, Mapping):
            raise ConfigError(f"Realization {realization!r} must be a TOML table.")

        realization_dependencies = realization_document.get(
            "product_dependencies",
        )

        if realization_dependencies is not None:
            if not isinstance(realization_dependencies, Mapping):
                raise ConfigError(
                    f"The [product_dependencies] section in "
                    f"realization {realization!r} must be a TOML table."
                )

            if dependency_name in realization_dependencies:
                configured = realization_dependencies[dependency_name]

    if configured is None and isinstance(product_dependencies, Mapping):
        configured = product_dependencies.get(dependency_name)

    if configured is None:
        raise ConfigError(
            f"Artifact {artifact_id!r} does not configure product dependency {dependency_name!r}."
        )

    if not isinstance(configured, Mapping):
        raise ConfigError(f"Product dependency {dependency_name!r} must be a TOML table.")

    configured_model = configured.get(
        "model",
        dependency.model,
    )

    configured_stage = configured.get(
        "stage",
        dependency.stage,
    )

    configured_product = configured.get(
        "product",
        dependency.product,
    )

    if (
        configured_model != dependency.model
        or configured_stage != dependency.stage
        or configured_product != dependency.product
    ):
        raise ConfigError(
            f"Configured product dependency {dependency_name!r} "
            "does not match its declarative dependency."
        )

    producer_artifact = configured.get("artifact")

    if not isinstance(producer_artifact, str) or not producer_artifact.strip():
        raise ConfigError(
            f"Product dependency {dependency_name!r} must define a non-empty artifact."
        )

    producer_realization = configured.get("realization")

    if not isinstance(producer_realization, str) or not producer_realization.strip():
        raise ConfigError(
            f"Product dependency {dependency_name!r} must define a non-empty realization."
        )

    return ProductDependencyBinding(
        dependency=dependency,
        artifact=producer_artifact,
        realization=producer_realization,
    )


# =========================================================
# Artifact configuration persistence
# =========================================================


def artifact_config_path(
    artifact_id: str,
    *,
    project_root: Path | str | None = None,
) -> Path:
    """
    Return the configuration path through the shared layout resolver.

    Flat Artifacts own artifact.toml; unmarked legacy API roots retain
    artifacts/<artifact_id>/artifact.toml.
    """

    _validate_artifact_id(artifact_id)

    root = _project_root(project_root)

    from .paths import artifact_directory

    return artifact_directory(root, artifact_id) / "artifact.toml"


def load_artifact_config(
    artifact_id: str,
    *,
    project_root: Path | str | None = None,
) -> dict[str, Any]:
    """
    Load an artifact's sparse configuration.

    A missing artifact.toml is valid and returns an empty dictionary.
    This is necessary during initial artifact setup.

    A plain dictionary is returned so callers do not depend on
    tomlkit's document representation.
    """

    path = artifact_config_path(
        artifact_id,
        project_root=project_root,
    )

    if not path.exists():
        return {}

    document = _load_artifact_document(path)

    return document.unwrap()


def write_artifact_config(
    artifact_id: str,
    values: Mapping[str, Any],
    *,
    project_root: Path | str | None = None,
) -> Path:
    """
    Write an artifact configuration exactly as supplied.

    The artifact directory is created when necessary.

    Existing artifact.toml contents are replaced. Use
    update_artifact_config() when editing an existing artifact and
    preserving its comments and formatting is desired.

    The write is atomic.

    Returns the artifact.toml path.
    """

    path = artifact_config_path(
        artifact_id,
        project_root=project_root,
    )

    document_values = dict(values)

    _validate_artifact_document(document_values)
    _validate_configuration_paths(path, document_values, project_root)

    document = tomlkit.document()

    for name, value in document_values.items():
        document[name] = value

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    _write_artifact_document_atomic(
        path,
        document,
    )

    return path


def update_artifact_config(
    artifact_id: str,
    values: Mapping[str, Any],
    *,
    project_root: Path | str | None = None,
) -> Path:
    """
    Update selected values in an artifact configuration.

    Existing values not present in values are preserved.

    Existing artifact.toml formatting, comments, and ordering are
    preserved by tomlkit wherever possible.

    Top-level values are updated at the top level.

    If values contains a "parameters" mapping, those entries are merged
    into the existing [parameters] table rather than replacing the
    complete table.

    If values contains a "product_dependencies" mapping, dependency
    bindings are merged by binding name rather than replacing the
    complete [product_dependencies] table. An updated binding replaces
    that binding as a complete unit.

    If artifact.toml does not yet exist, a new document is created.

    Returns the artifact.toml path.
    """

    path = artifact_config_path(
        artifact_id,
        project_root=project_root,
    )

    if path.exists():
        document = _load_artifact_document(path)
    else:
        document = tomlkit.document()

    for name, value in values.items():
        if name == "parameters" and isinstance(value, Mapping):
            _update_parameters_table(
                document,
                value,
            )

            continue

        if name == "product_dependencies" and isinstance(
            value,
            Mapping,
        ):
            _update_product_dependencies_table(
                document,
                value,
            )

            continue

        document[name] = value

    _validate_artifact_document(
        document.unwrap(),
    )
    _validate_configuration_paths(path, document.unwrap(), project_root)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    _write_artifact_document_atomic(
        path,
        document,
    )

    return path


def update_realization_config(
    artifact_id: str,
    realization: str,
    values: Mapping[str, Any],
    *,
    project_root: Path | str | None = None,
) -> Path:
    """
    Update selected values in a Realization configuration.

    Existing Artifact values, other Realizations, and Realization values not
    present in values are preserved.

    A canonical default Realization may be materialized as a sparse
    Realization-specific customization when it is not already declared in
    artifact.toml. Arbitrary undeclared Realizations are not created.

    Existing artifact.toml formatting, comments, and ordering are preserved
    by tomlkit wherever possible.

    Returns the artifact.toml path.
    """

    path = artifact_config_path(
        artifact_id,
        project_root=project_root,
    )

    if path.exists():
        document = _load_artifact_document(path)
    else:
        document = tomlkit.document()

    realizations = document.get(
        "realizations",
    )

    if realizations is None:
        registry = build_model_registry()

        if (
            _default_realization_selection(
                realization,
                registry,
            )
            is None
        ):
            raise ConfigError(f"Artifact does not define Realization {realization!r}.")

        realizations = tomlkit.table()
        document["realizations"] = realizations

    elif not isinstance(
        realizations,
        MutableMapping,
    ):
        raise ConfigError("The [realizations] section in artifact.toml must be a TOML table.")

    realization_document = realizations.get(
        realization,
    )

    if realization_document is None:
        registry = build_model_registry()

        if (
            _default_realization_selection(
                realization,
                registry,
            )
            is None
        ):
            raise ConfigError(f"Artifact does not define Realization {realization!r}.")

        realization_document = tomlkit.table()
        realizations[realization] = realization_document

    elif not isinstance(
        realization_document,
        MutableMapping,
    ):
        raise ConfigError(f"Realization {realization!r} must be a TOML table.")

    for name, value in values.items():
        realization_document[name] = value

    _validate_artifact_document(
        document.unwrap(),
    )
    _validate_configuration_paths(path, document.unwrap(), project_root)

    _write_artifact_document_atomic(
        path,
        document,
    )

    return path


# =========================================================
# Artifact validation
# =========================================================


def _validate_configuration_paths(
    path: Path, document: Mapping[str, Any], project_root: Path | str | None
) -> None:
    from .paths import flat_context, validate_artifact_paths

    if flat_context(_project_root(project_root)) is not None:
        validate_artifact_paths(path.parent, document)


def _validate_artifact_id(
    artifact_id: str,
) -> None:
    """
    Validate an artifact identifier.

    Artifact IDs identify a single directory immediately below
    ./artifacts and therefore may not contain path separators or
    represent special filesystem names.
    """

    if not isinstance(
        artifact_id,
        str,
    ):
        raise ConfigError("Artifact ID must be a string.")

    if not artifact_id:
        raise ConfigError("Artifact ID cannot be empty.")

    if artifact_id in {
        ".",
        "..",
    }:
        raise ConfigError(f"Invalid artifact ID {artifact_id!r}.")

    if "/" in artifact_id or "\\" in artifact_id:
        raise ConfigError("Artifact ID cannot contain path separators.")


def _validate_artifact_document(
    document: Mapping[str, Any],
) -> None:
    """
    Validate structural requirements of artifact.toml.

    Initial setup may write a partial document, so a model is not
    required here. When present, however, identity fields must be valid.
    """

    model = document.get("model")

    if model is not None:
        if not isinstance(
            model,
            str,
        ):
            raise ConfigError("Artifact model must be a string.")

        if not model.strip():
            raise ConfigError("Artifact model cannot be empty.")

    variant = document.get("variant")

    if variant is not None:
        if not isinstance(
            variant,
            str,
        ):
            raise ConfigError("Artifact variant must be a string.")

        if not variant.strip():
            raise ConfigError("Artifact variant cannot be empty.")

    parameters = document.get("parameters")

    if parameters is not None and not isinstance(
        parameters,
        Mapping,
    ):
        raise ConfigError("The [parameters] section in artifact.toml must be a TOML table.")

    realizations = document.get("realizations")

    if realizations is not None:
        if not isinstance(
            realizations,
            Mapping,
        ):
            raise ConfigError("The [realizations] section in artifact.toml must be a TOML table.")

        for name, realization in realizations.items():
            if (
                not isinstance(
                    name,
                    str,
                )
                or not name.strip()
            ):
                raise ConfigError("Realization names must be non-empty strings.")

            if not isinstance(
                realization,
                Mapping,
            ):
                raise ConfigError(f"Realization {name!r} must be a TOML table.")

            _validate_realization_document(
                name,
                realization,
            )


def _validate_realization_document(
    name: str,
    document: Mapping[str, Any],
) -> None:
    """
    Validate one realization configuration.

    Product dependency bindings are Realization configuration metadata,
    not Model parameter overrides. Their individual producer identities
    are validated when the bindings are resolved.
    """

    model = document.get("model")

    if model is not None:
        if not isinstance(model, str):
            raise ConfigError(f"Realization {name!r} model must be a string.")

        if not model.strip():
            raise ConfigError(f"Realization {name!r} model cannot be empty.")

    variant = document.get("variant")

    if variant is not None:
        if not isinstance(variant, str):
            raise ConfigError(f"Realization {name!r} variant must be a string.")

        if not variant.strip():
            raise ConfigError(f"Realization {name!r} variant cannot be empty.")

    parameters = document.get("parameters")

    if parameters is not None and not isinstance(
        parameters,
        Mapping,
    ):
        raise ConfigError(f"The [parameters] section in realization {name!r} must be a TOML table.")

    product_dependencies = document.get("product_dependencies")

    if product_dependencies is not None and not isinstance(
        product_dependencies,
        Mapping,
    ):
        raise ConfigError(
            f"The [product_dependencies] section in realization {name!r} must be a TOML table."
        )


# =========================================================
# Artifact TOML
# =========================================================


def _load_artifact_document(
    path: Path,
) -> TOMLDocument:
    """
    Load artifact.toml as a tomlkit document.

    The document representation is retained internally so updates can
    preserve comments, whitespace, ordering, and formatting.
    """

    if not path.is_file():
        raise ConfigError(f"Artifact configuration path is not a file: {path}")

    try:
        text = path.read_text(
            encoding="utf-8",
        )

        return tomlkit.parse(text)

    except ParseError as exc:
        raise ConfigError(f"Invalid TOML in {path}: {exc}") from exc

    except OSError as exc:
        raise ConfigError(f"Unable to read artifact configuration {path}: {exc}") from exc


def _update_parameters_table(
    document: TOMLDocument,
    values: Mapping[str, Any],
) -> None:
    """
    Merge values into the artifact [parameters] table.

    Existing formatting and comments within the table are retained.
    """

    existing = document.get("parameters")

    if existing is None:
        parameters = tomlkit.table()

        document["parameters"] = parameters

    else:
        if not isinstance(
            existing,
            MutableMapping,
        ):
            raise ConfigError(
                "The existing [parameters] section in artifact.toml must be a TOML table."
            )

        parameters = existing

    for name, value in values.items():
        parameters[name] = value


def _update_product_dependencies_table(
    document: TOMLDocument,
    values: Mapping[str, Any],
) -> None:
    """
    Merge bindings into the artifact [product_dependencies] table.

    Existing bindings not named by the update are preserved.

    Each supplied binding replaces the complete binding having the same
    name. Binding contents are intentionally not recursively merged.
    """

    existing = document.get(
        "product_dependencies",
    )

    if existing is None:
        product_dependencies = tomlkit.table()

        document["product_dependencies"] = product_dependencies

    else:
        if not isinstance(
            existing,
            MutableMapping,
        ):
            raise ConfigError(
                "The existing [product_dependencies] section in artifact.toml must be a TOML table."
            )

        product_dependencies = existing

    for name, value in values.items():
        product_dependencies[name] = value


def _write_artifact_document_atomic(
    path: Path,
    document: TOMLDocument,
) -> None:
    """
    Atomically write an artifact TOML document.

    tomlkit renders the original document representation, preserving
    comments and formatting retained by the parser.

    The temporary file is created in the destination directory so
    os.replace() remains an atomic filesystem operation.
    """

    temporary_path: Path | None = None

    try:
        text = tomlkit.dumps(document)

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            prefix=f".{path.name}.",
            suffix=".tmp",
            dir=path.parent,
            delete=False,
        ) as stream:
            temporary_path = Path(stream.name)

            stream.write(text)

            stream.flush()

            os.fsync(stream.fileno())

        os.replace(
            temporary_path,
            path,
        )

    except (OSError, TypeError, ValueError) as exc:
        if temporary_path is not None and temporary_path.exists():
            try:
                temporary_path.unlink()

            except OSError:
                pass

        raise ConfigError(f"Unable to write artifact configuration {path}: {exc}") from exc


# =========================================================
# Realization resolution
# =========================================================


def _default_realization_selection(
    realization_name: str,
    registry,
) -> tuple[str, str] | None:
    """
    Return the Model and Variant selected by a default Realization.

    Default Realization identity is derived from the authoritative
    registered Model/Variant catalog rather than parsed from the
    realization name.

    Returns None when the supplied name is not the canonical default
    Realization name of any registered Variant.
    """

    for model in registry.all_models():
        for variant in model.variants:
            if realization_name == f"{model.name}_{variant.name}":
                return model.name, variant.name

    return None


def _resolve_realization_name(
    artifact_document: Mapping[str, Any],
    requested_realization: str | None,
    registry,
) -> str:
    """
    Resolve the runtime Realization name for an Artifact.

    Ordinary single-Model Artifact configuration retains its historical
    local-Variant-name behavior.

    When [realizations] is present, explicitly declared Realizations and
    canonical default Realizations derived from the registered Model/Variant
    catalog are both valid selections.
    """

    if requested_realization is not None:
        requested_realization = requested_realization.strip()

        if not requested_realization:
            raise ConfigError("Requested realization cannot be empty.")

    realizations = artifact_document.get("realizations")

    if realizations is None:
        return requested_realization if requested_realization is not None else "default"

    if not isinstance(
        realizations,
        Mapping,
    ):
        raise ConfigError("The [realizations] section in artifact.toml must be a TOML table.")

    if requested_realization is None:
        if "default" in realizations:
            return "default"

        raise ConfigError("Artifact defines explicit realizations; a realization must be selected.")

    if requested_realization in realizations:
        return requested_realization

    if (
        _default_realization_selection(
            requested_realization,
            registry,
        )
        is not None
    ):
        return requested_realization

    raise ConfigError(f"unknown realization {requested_realization!r}.")


def _realization_document(
    artifact_document: Mapping[str, Any],
    realization_name: str,
    registry,
) -> Mapping[str, Any]:
    """
    Return the configuration document associated with runtime selection.

    Ordinary single-Model Artifact configuration uses the Artifact document
    regardless of the selected local Variant name.

    An explicitly declared Realization contributes its Artifact-specific
    configuration.

    A canonical default Realization exists independently of artifact.toml.
    When it has no corresponding [realizations.<name>] table, it contributes
    no Realization-specific configuration.
    """

    realizations = artifact_document.get("realizations")

    if realizations is None:
        return artifact_document

    if not isinstance(
        realizations,
        Mapping,
    ):
        raise ConfigError("The [realizations] section in artifact.toml must be a TOML table.")

    realization = realizations.get(realization_name)

    if realization is not None:
        if not isinstance(
            realization,
            Mapping,
        ):
            raise ConfigError(f"Realization {realization_name!r} must be a TOML table.")

        return realization

    if (
        _default_realization_selection(
            realization_name,
            registry,
        )
        is not None
    ):
        return {}

    raise ConfigError(f"unknown realization {realization_name!r}.")


# =========================================================
# Model resolution
# =========================================================


def _artifact_model(
    document: Mapping[str, Any],
) -> str | None:
    """
    Return the model declared by artifact.toml.

    model is artifact identity rather than an ordinary inherited
    parameter. It therefore lives at the document's top level.
    """

    value = document.get("model")

    if value is None:
        return None

    if not isinstance(
        value,
        str,
    ):
        raise ConfigError("Artifact model must be a string.")

    value = value.strip()

    if not value:
        raise ConfigError("Artifact model cannot be empty.")

    return value


def _artifact_variant(
    document: Mapping[str, Any],
) -> str | None:
    """
    Return the variant declared by artifact.toml.

    Variant selection is artifact identity rather than an ordinary
    inherited parameter. It therefore lives at the document's top
    level.

    A missing variant selects the model's default variant.
    """

    value = document.get("variant")

    if value is None:
        return None

    if not isinstance(
        value,
        str,
    ):
        raise ConfigError("Artifact variant must be a string.")

    value = value.strip()

    if not value:
        raise ConfigError("Artifact variant cannot be empty.")

    return value


def _qualified_variant_selection(
    variant_name: str,
    registry,
) -> tuple[str, str] | None:
    """
    Return the Model and local Variant selected by a qualified Variant.

    Qualified Variant identity has the form:

        <model>.<variant-local-name>

    Identity is resolved against the authoritative registered Model/Variant
    catalog rather than inferred solely by splitting the supplied string.

    Returns None when the supplied value is not the qualified identity of a
    registered Variant.
    """

    for model in registry.all_models():
        for variant in model.variants:
            if variant_name == f"{model.name}.{variant.name}":
                return model.name, variant.name

    return None


def _resolve_variant(
    model,
    configured_variant: str | None,
):
    """
    Resolve the selected variant within one model.

    Variant names are model-scoped. A missing artifact variant selects
    the model's default variant.
    """

    variant_name = configured_variant if configured_variant is not None else "default"

    for variant in model.variants:
        if variant.name == variant_name:
            return variant

    raise ConfigError(f"unknown variant {variant_name!r} for model {model.name!r}.")


def _resolve_model_name(
    artifact_id: str,
    *,
    configured_model: str | None,
    requested_model: str | None,
) -> str:
    """
    Determine the model used to resolve an artifact.
    """

    if requested_model is not None:
        requested_model = requested_model.strip()

        if not requested_model:
            raise ConfigError("Requested model cannot be empty.")

    if (
        configured_model is not None
        and requested_model is not None
        and configured_model != requested_model
    ):
        raise ConfigError(
            f"Artifact {artifact_id!r} declares model "
            f"{configured_model!r}, but model "
            f"{requested_model!r} was requested."
        )

    if configured_model is not None:
        return configured_model

    if requested_model is not None:
        return requested_model

    raise ConfigError(
        f"Artifact {artifact_id!r} does not define a model. "
        "Supply model= during initial artifact setup."
    )


# =========================================================
# Model configuration
# =========================================================


def _model_package_name(
    model: str,
) -> str:
    """
    Return the implementation package for a model.
    """

    return f"lowkey_artifact_builder.model.models.{model}"


def _load_model_parameters(
    model: str,
) -> dict[str, Any]:
    """
    Load model-specific parameter defaults.
    """

    module = _import_model_package(model)

    module_file = getattr(
        module,
        "__file__",
        None,
    )

    if module_file is None:
        raise ConfigError(f"Unable to locate model package {model!r}.")

    path = Path(module_file).resolve().parent / "parameters.toml"

    if not path.exists():
        return {}

    document = _load_toml(path)

    return _parameters_from_document(
        document,
        source=f"model {model!r}",
    )


def _load_model_derivations(
    model: str,
) -> dict[str, Derivation]:
    """
    Load a model's derived-value registry.

    A model may omit derived.py when it has no derived values.
    """

    package_name = _model_package_name(model)

    module_name = f"{package_name}.derived"

    try:
        module = importlib.import_module(module_name)

    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            return {}

        raise ConfigError(f"Unable to load derived values for model {model!r}: {exc}") from exc

    registry = getattr(
        module,
        "DERIVED",
        None,
    )

    if registry is None:
        return {}

    if not isinstance(
        registry,
        Mapping,
    ):
        raise ConfigError(f"{module_name}.DERIVED must be a mapping.")

    derivations: dict[
        str,
        Derivation,
    ] = {}

    for name, function in registry.items():
        if not isinstance(
            name,
            str,
        ):
            raise ConfigError(f"{module_name}.DERIVED contains a non-string name.")

        if not callable(function):
            raise ConfigError(f"Derived value {name!r} for model {model!r} is not callable.")

        derivations[name] = function

    return derivations


def _import_model_package(
    model: str,
):
    """
    Import a model implementation package.
    """

    module_name = _model_package_name(model)

    try:
        return importlib.import_module(module_name)

    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            raise ConfigError(f"Unknown artifact model {model!r}.") from exc

        raise ConfigError(f"Unable to load artifact model {model!r}: {exc}") from exc


# =========================================================
# System configuration
# =========================================================


def _system_parameters_path() -> Path:
    """
    Return the packaged system parameters path.
    """

    return Path(__file__).resolve().parent / "parameters.toml"


def _load_system_document() -> dict[str, Any]:
    """
    Load the system parameters document.
    """

    path = _system_parameters_path()

    if not path.is_file():
        raise ConfigError(f"System configuration file does not exist: {path}")

    return _load_toml(path)


# =========================================================
# Document interpretation
# =========================================================


def _parameters_from_document(
    document: Mapping[str, Any],
    *,
    source: str,
) -> dict[str, Any]:
    """
    Extract the [parameters] table from a configuration document.

    Missing [parameters] is valid and contributes no values.
    """

    parameters = document.get("parameters", {})

    if not isinstance(
        parameters,
        Mapping,
    ):
        raise ConfigError(f"The [parameters] section in {source} must be a TOML table.")

    return dict(parameters)


def _colors_from_document(
    document: Mapping[str, Any],
) -> dict[str, Any]:
    """
    Extract the system [colors] catalog.
    """

    colors = document.get("colors", {})

    if not isinstance(
        colors,
        Mapping,
    ):
        raise ConfigError("The [colors] section in system configuration must be a TOML table.")

    return dict(colors)


def _validate_realization_parameters(
    realization_name: str,
    parameters: Mapping[str, Any],
    *,
    model_parameters: Mapping[str, Any],
    model_derivations: Mapping[str, Derivation],
    model_spec,
) -> None:
    """
    Validate Model parameter overrides supplied by a Realization.

    Model-defined derived values are part of the Model parameter vocabulary
    because an explicitly configured value may override a derivation.

    Reserved Artifact/Realization configuration is not part of the Model
    parameter vocabulary.
    """

    recognized = set(model_parameters)
    recognized.update(model_derivations)
    recognized.update(model_spec.parameters)

    for variant in model_spec.variants:
        recognized.update(variant.parameters)

    reserved = {
        "source",
    }

    unknown = tuple(name for name in parameters if name not in recognized and name not in reserved)

    if not unknown:
        return

    names = ", ".join(repr(name) for name in unknown)

    raise ConfigError(
        f"Realization {realization_name!r} configures "
        f"unknown parameter(s) for model {model_spec.name!r}: "
        f"{names}."
    )


def _artifact_variant_tables(
    document: Mapping[str, Any],
    registry,
) -> dict[tuple[str, str], dict[str, Any]]:
    """
    Extract and validate Artifact-local Model Variant overrides.

    Artifact configuration may contain tables such as:

        [shape.ornament]
        shape_size = 75

    These tables customize a registered Model Variant for this
    Artifact only. They do not modify the registered VariantSpec.

    All declared tables are validated, including those belonging
    to Models or Variants not selected by the current Realization.

    Returns mappings keyed by (model_name, variant_name).
    """

    tables: dict[tuple[str, str], dict[str, Any]] = {}

    for model_spec in registry.all_models():
        model_name = model_spec.name

        if model_name not in document:
            continue

        model_document = document[model_name]

        if not isinstance(model_document, Mapping):
            raise ConfigError(f"Artifact Model configuration {model_name!r} must be a TOML table.")

        variant_names = {variant.name for variant in model_spec.variants}

        model_parameters = _load_model_parameters(
            model_name,
        )

        derivations = _load_model_derivations(
            model_name,
        )

        for variant_name, variant_document in model_document.items():
            if variant_name not in variant_names:
                raise ConfigError(
                    f"Unknown Artifact-local Variant "
                    f"{model_name}.{variant_name!s}: "
                    f"variant {variant_name!r} is not registered "
                    f"for model {model_name!r}."
                )

            if not isinstance(variant_document, Mapping):
                raise ConfigError(
                    f"Artifact-local Variant {model_name}.{variant_name} must be a TOML table."
                )

            # Model and Variant identity is supplied by the table
            # path, not by fields inside the table.

            reserved = {
                "model",
                "variant",
                "realizations",
            }

            invalid_identity = reserved.intersection(
                variant_document,
            )

            if invalid_identity:
                names = ", ".join(repr(name) for name in sorted(invalid_identity))

                raise ConfigError(
                    f"Artifact-local Variant "
                    f"{model_name}.{variant_name} "
                    f"must not declare identity field(s): {names}."
                )

            parameters = _artifact_parameters(
                variant_document,
            )

            _validate_realization_parameters(
                f"{model_name}.{variant_name}",
                parameters,
                model_parameters=model_parameters,
                model_derivations=derivations,
                model_spec=model_spec,
            )

            tables[(model_name, variant_name)] = parameters

    return tables


def _artifact_parameters(
    document: Mapping[str, Any],
) -> dict[str, Any]:
    """
    Extract configurable values from artifact.toml.

    Artifact identity, Product dependency bindings, and other configuration
    structure do not participate in normal Model parameter resolution.

    Ordinary Artifact parameter overrides may be stored directly at the
    top level or in a [parameters] table.

    Registered Model tables, such as [shape.ornament], are
    configuration structure and are not ordinary parameters.

    Values in [parameters] override equivalent top-level values.
    """

    registry = build_model_registry()

    model_names = {model.name for model in registry.all_models()}

    reserved = {
        "model",
        "variant",
        "original",
        "parameters",
        "realizations",
        "product_dependencies",
    }

    reserved.update(model_names)

    parameters: dict[str, Any] = {}

    for name, value in document.items():
        if name in reserved:
            continue

        parameters[name] = value

    nested = document.get(
        "parameters",
        {},
    )

    if not isinstance(nested, Mapping):
        raise ConfigError("The [parameters] section in artifact.toml must be a TOML table.")

    parameters.update(nested)

    return parameters


# =========================================================
# Generic TOML loading
# =========================================================


def _load_optional_toml(
    path: Path,
) -> dict[str, Any]:
    """
    Load a TOML document when present.

    Missing workspace configuration is valid.
    """

    if not path.exists():
        return {}

    if not path.is_file():
        raise ConfigError(f"Configuration path is not a file: {path}")

    return _load_toml(path)


def _load_toml(
    path: Path,
) -> dict[str, Any]:
    """
    Load a read-only TOML document.

    System, model, and workspace configuration use the standard-library
    TOML parser because their formatting does not need to be retained
    for artifact editing.
    """

    try:
        with path.open("rb") as stream:
            data = tomllib.load(stream)

    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Invalid TOML in {path}: {exc}") from exc

    except OSError as exc:
        raise ConfigError(f"Unable to read configuration file {path}: {exc}") from exc

    return data


# =========================================================
# Parameter merging
# =========================================================


def _merge(
    values: dict[str, Any],
    provenance: dict[str, str],
    incoming: Mapping[str, Any],
    *,
    source: str,
) -> None:
    """
    Merge one configuration scope.

    Later scopes replace values supplied by earlier scopes.
    """

    for name, value in incoming.items():
        values[name] = value
        provenance[name] = source


# =========================================================
# Paths
# =========================================================


def _project_root(
    project_root: Path | str | None,
) -> Path:
    """
    Resolve the project root.

    The current working directory is the default project root.
    """

    if project_root is None:
        return Path.cwd().resolve()

    return Path(project_root).resolve()


# =========================================================
# Removals / resets
# =========================================================


def remove_all_realization_config_values(
    artifact_id: str,
    name: str,
    *,
    project_root: Path | str | None = None,
) -> Path:
    """
    Remove one value from every explicit Realization customization.

    Artifact-level configuration and all other Realization-specific values
    are preserved.

    Returns the artifact.toml path.
    """

    path = artifact_config_path(
        artifact_id,
        project_root=project_root,
    )

    if not path.exists():
        return path

    document = _load_artifact_document(
        path,
    )

    realizations = document.get(
        "realizations",
    )

    if not isinstance(
        realizations,
        MutableMapping,
    ):
        return path

    for realization_document in realizations.values():
        if isinstance(
            realization_document,
            MutableMapping,
        ):
            realization_document.pop(
                name,
                None,
            )

    _validate_artifact_document(
        document.unwrap(),
    )
    _validate_configuration_paths(path, document.unwrap(), project_root)

    _write_artifact_document_atomic(
        path,
        document,
    )

    return path


def remove_artifact_config_value(
    artifact_id: str,
    name: str,
    *,
    project_root: Path | str | None = None,
) -> Path:
    """
    Remove one value from Artifact-specific configuration.

    Other Artifact values and Realization-specific configuration are
    preserved.

    Existing artifact.toml formatting, comments, and ordering are preserved
    by tomlkit wherever possible.

    Returns the artifact.toml path.
    """

    path = artifact_config_path(
        artifact_id,
        project_root=project_root,
    )

    if path.exists():
        document = _load_artifact_document(path)
    else:
        document = tomlkit.document()

    document.pop(
        name,
        None,
    )

    _validate_artifact_document(
        document.unwrap(),
    )
    _validate_configuration_paths(path, document.unwrap(), project_root)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    _write_artifact_document_atomic(
        path,
        document,
    )

    return path


def remove_realization_config_value(
    artifact_id: str,
    realization: str,
    name: str,
    *,
    project_root: Path | str | None = None,
) -> Path:
    """
    Remove one value from an explicit Realization configuration.

    Artifact values, sibling Realizations, and other values in the selected
    Realization are preserved.

    Returns the artifact.toml path.
    """

    path = artifact_config_path(
        artifact_id,
        project_root=project_root,
    )

    if not path.exists():
        return path

    document = _load_artifact_document(
        path,
    )

    realizations = document.get(
        "realizations",
    )

    if not isinstance(
        realizations,
        MutableMapping,
    ):
        return path

    realization_document = realizations.get(
        realization,
    )

    if not isinstance(
        realization_document,
        MutableMapping,
    ):
        return path

    realization_document.pop(
        name,
        None,
    )

    _validate_artifact_document(
        document.unwrap(),
    )
    _validate_configuration_paths(path, document.unwrap(), project_root)

    _write_artifact_document_atomic(
        path,
        document,
    )

    return path


def get_realization_configurations_with_value(
    artifact_id: str,
    name: str,
    *,
    project_root: Path | str | None = None,
) -> tuple[str, ...]:
    """
    Return explicit Realization customizations containing one value.

    Only values explicitly present in materialized Realization configuration
    are considered. Inherited values and unmaterialized canonical Realizations
    are not included.
    """

    path = artifact_config_path(
        artifact_id,
        project_root=project_root,
    )

    if not path.exists():
        return ()

    document = _load_artifact_document(
        path,
    )

    realizations = document.get(
        "realizations",
    )

    if not isinstance(
        realizations,
        MutableMapping,
    ):
        return ()

    return tuple(
        realization
        for realization, realization_document in realizations.items()
        if (
            isinstance(
                realization_document,
                MutableMapping,
            )
            and name in realization_document
        )
    )


# =========================================================
# Exports
# =========================================================

__all__ = [
    "ConfigError",
    "Derivation",
    "Derivations",
    "Resolver",
    "artifact_config_path",
    "get_product_dependency_binding",
    "get_realization_configurations_with_value",
    "get_realization_names",
    "get_resolver",
    "load_artifact_config",
    "remove_all_realization_config_values",
    "remove_artifact_config_value",
    "remove_realization_config_value",
    "update_artifact_config",
    "write_artifact_config",
]
