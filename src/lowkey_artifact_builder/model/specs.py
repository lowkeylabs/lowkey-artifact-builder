"""
Model subsystem specifications.

The model subsystem defines the declarative structure of an artifact
model.

Models describe what may be built. They do not describe a particular
artifact and they do not perform builds.

A model consists of:

    Model
        A complete artifact model definition.

    Feature
        An optional capability or behavior supported by a model.

    Variant
        A named, Model-scoped sparse parameter override set representing
        a reusable configuration of that Model.

    Stage
        One resumable step in the model workflow.

    Input
        An external filesystem resource consumed by a stage.

    Product
        A persistent filesystem work product produced by a stage.

    Product dependency
        A declarative dependency on a product produced by a model stage.

Artifact content and configuration are separate from model
specifications.

For example, an artifact may contain zero, one, or many artwork
instances. Each artwork instance may have its own source, size,
position, and rotation. Those instances belong to artifact
configuration rather than ModelSpec or FeatureSpec.

Features describe optional model behavior. For example, a circular
model might support features such as:

    ridge
        Adds raised ridge geometry to the artifact.

    labels
        Adds printable lettering to the artifact.

    hanger
        Adds hanger geometry to the artifact.

    magnet
        Adds an internal magnet cavity to the artifact.

    fill
        Adds background geometry around artwork.

A feature may enable a stage, modify the behavior of an existing stage,
or do both.

Variants describe reusable named Model-scoped configurations expressed
as sparse parameter overrides over Model defaults. A Variant identifies
reusable Model configuration; applying that Variant to an Artifact,
with any Artifact-specific customization, produces a Realization.
A Variant does not resolve configuration itself.

Execution, artifact configuration, configuration resolution, filesystem
path resolution, feature interpretation, dependency resolution, stage
validity, and artifact materialization belong to other subsystems.
"""
# File: src/lowkey_artifact_builder/model/specs.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

# =========================================================
# Inputs
# =========================================================


@dataclass(
    frozen=True,
    slots=True,
)
class InputSpec:
    """
    Define an external filesystem resource consumed by a stage.

    An input identifies a filesystem resource whose location originates
    from resolved artifact configuration rather than from a product of
    another stage.

    Name is the execution-facing name by which the stage accesses the
    materialized resource.

    Parameter identifies the resolved artifact configuration value from
    which the build system obtains the external source location.

    Path identifies the location, relative to the artifact working
    directory, at which the build engine materializes the external
    resource for stage execution.

    For example:

        InputSpec(
            name="source",
            parameter="source",
            path="artifact.png",
        )

    declares that the stage consumes an input named "source". Its
    external filesystem location originates from the resolved
    configuration value named "source", and the build engine
    materializes that resource as "artifact.png" in the artifact
    working directory.

    Optional inputs are omitted only for an empty string value. A
    realization-scoped input is materialized under the consuming Model/
    Realization directory rather than the Artifact root.

    InputSpec is declarative. It does not interpret the configuration
    value, resolve relative paths, determine project layout, verify
    filesystem existence, copy files, or otherwise materialize the
    input.

    Those responsibilities belong to planning and execution.

    Products of dependency stages are not declared as InputSpec
    instances. Dependencies already establish those relationships, and
    the build engine makes dependency products available to the
    executing stage through its StageContext.
    """

    name: str

    parameter: str

    path: str

    description: str = ""
    optional: bool = False
    realization_scoped: bool = False


# =========================================================
# Products
# =========================================================


@dataclass(
    frozen=True,
    slots=True,
)
class ProductRef:
    """
    Identify one logical product.

    A product is identified by the artifact, model, realization, stage,
    and product to which it belongs.

    ProductRef is a value object. Equality and hashing are therefore
    structural: two references with the same identity components refer
    to the same logical product.

    ProductRef contains no filesystem information. Mapping a logical
    product reference to a physical location is the responsibility of
    the product resolver.
    """

    artifact: str

    model: str

    realization: str

    stage: str

    product: str

    def __post_init__(
        self,
    ) -> None:
        """
        Validate logical product identity components.
        """

        components = {
            "artifact": self.artifact,
            "model": self.model,
            "realization": self.realization,
            "stage": self.stage,
            "product": self.product,
        }

        for name, value in components.items():
            if not value:
                raise ValueError(f"ProductRef {name} must not be empty.")

            if value != value.strip():
                raise ValueError(
                    f"ProductRef {name} must not contain leading or trailing whitespace."
                )

            if ":" in value:
                raise ValueError(f"ProductRef {name} must not contain ':'.")

            if "/" in value or "\\" in value:
                raise ValueError(f"ProductRef {name} must not contain path separators.")

    @classmethod
    def parse(
        cls,
        value: str,
    ) -> ProductRef:
        """
        Parse a canonical logical product reference.
        """

        components = value.split(":")

        if len(components) != 5:
            raise ValueError("ProductRef must contain exactly five components.")

        artifact, model, realization, stage, product = components

        return cls(
            artifact=artifact,
            model=model,
            realization=realization,
            stage=stage,
            product=product,
        )

    def __str__(
        self,
    ) -> str:
        """
        Return the canonical logical product reference.
        """

        return ":".join(
            (
                self.artifact,
                self.model,
                self.realization,
                self.stage,
                self.product,
            )
        )


@dataclass(
    frozen=True,
    slots=True,
)
class ProductSpec:
    """
    Define a persistent filesystem work product produced by a stage.

    The path is relative to the producing stage.

    Product paths do not include the producing stage's directory.
    Filesystem placement of a stage and its products is the
    responsibility of the build planning and path resolution
    subsystems.

    Product filenames are intentionally artifact-independent because
    every artifact receives its own working directory.

    Products describe persistent filesystem outputs that participate in
    determining whether a stage has completed successfully.

    A stage may create additional temporary or diagnostic files that are
    not declared as products.

    Products may include intermediate build results as well as final
    printable geometry. The important distinction is that a declared
    product participates in the resumable build contract of its stage.

    ProductSpec is declarative. The concrete product path for a
    particular artifact is materialized by the build planning
    subsystem.
    """

    name: str

    path: str

    description: str = ""

    manufacturing_format: str | None = None
    manufacturing_representation: str | None = None
    manufacturing_variants: tuple[str, ...] = ()
    incompatible_dependency_representations: tuple[str, ...] = ()
    # Explicit build selection for a canonical-only, non-manufacturing Product.
    diagnostic_selector: str | None = None
    # Explicit selection for a published non-manufacturing Product.
    publication_selector: str | None = None


@dataclass(
    frozen=True,
    slots=True,
)
class ProductDependencySpec:
    """
    Declare a persistent Product dependency consumed by a Stage.

    model, stage, and product identify the producer Product definition.

    variant identifies the producer Model Variant used when planning
    supplies an implicit same-Artifact binding. Variant is Model-scoped
    declarative configuration rather than Artifact-specific producer
    identity.

    name optionally identifies the dependency's semantic role from the
    consumer's perspective. Distinct consumer roles may therefore require
    the same producer Product definition, including different producer
    Variants, without changing producer Product identity.

    When name is omitted, existing producer-qualified dependency semantics
    are preserved.

    ProductDependencySpec belongs to the declarative Model definition and
    contains no Artifact, Realization, or filesystem identity. Those runtime
    concerns belong to ProductDependencyBinding, ProductRef, and planning.
    """

    model: str

    stage: str

    product: str

    name: str | None = None

    variant: str | None = None

    # A stage's declared alternatives with the same nonempty group require
    # exactly one explicit producer binding. No implicit fallback is allowed.
    explicit_group: str | None = None


@dataclass(
    frozen=True,
    slots=True,
)
class ProductDependencyBinding:
    """
    `ProductDependencyBinding` binds one declarative product dependency to a
    concrete producer.

    The dependency supplies definition-level producer identity. Artifact and
    realization identify the configured producer instance.

    A binding activates the declared dependency for a particular artifact
    realization. The bound product and its required dependency closure therefore
    participate in realization planning.

    The absence of a binding means that the declared dependency does not
    participate in that artifact realization.
    """

    dependency: ProductDependencySpec
    artifact: str
    realization: str

    @property
    def product_ref(
        self,
    ) -> ProductRef:
        """
        Return the concrete logical product reference for this binding.
        """

        return ProductRef(
            artifact=self.artifact,
            model=self.dependency.model,
            realization=self.realization,
            stage=self.dependency.stage,
            product=self.dependency.product,
        )


# =========================================================
# Features
# =========================================================


@dataclass(
    frozen=True,
    slots=True,
)
class FeatureSpec:
    """
    Define an optional capability or behavior supported by a model.

    Features are declarative capabilities. Enabling a feature may alter
    model geometry, enable one or more workflow stages, affect generated
    products, or otherwise change model-specific behavior.

    Features describe model behavior rather than artifact content.

    For example, an artifact containing four artwork instances does not
    contain four artwork features. The artwork instances are artifact
    configuration. Features instead describe optional behaviors such as
    adding a ridge, hanger, magnet cavity, labels, or background fill.

    FeatureSpec does not define how a feature is implemented. That
    behavior belongs to the model implementation.

    A model may be valid with none of its optional features enabled.

    Feature discovery and registration are intentionally outside this
    specification. This allows model implementations to acquire
    additional features through future extension or plugin mechanisms
    without changing the declarative meaning of FeatureSpec.
    """

    name: str

    description: str = ""


# =========================================================
# Variants
# =========================================================


@dataclass(
    frozen=True,
    slots=True,
)
class VariantSpec:
    """
    Define a named parameter preset belonging to a model.

    Variants provide reusable named parameter presets.

    Parameters contain resolved-configuration overrides associated with
    the variant. They describe parameter values rather than filesystem
    locations or execution state.

    VariantSpec is declarative. It does not select a variant for an
    artifact, resolve parameter precedence, create a realization, plan
    stages, resolve products, or manipulate filesystem resources.

    The parameter mapping is copied and made immutable during
    construction so that a VariantSpec behaves as an immutable value
    definition even when constructed from a mutable dictionary.
    """

    name: str

    parameters: Mapping[str, Any] = field(
        default_factory=dict,
    )

    description: str = ""

    def __post_init__(
        self,
    ) -> None:
        """
        Freeze the parameter preset.
        """

        parameters = MappingProxyType(dict(self.parameters))

        object.__setattr__(
            self,
            "parameters",
            parameters,
        )


# =========================================================
# Stages
# =========================================================


@dataclass(
    frozen=True,
    slots=True,
)
class StageSpec:
    """
    Define one resumable stage in a model workflow.

    A stage is the smallest unit of work that the build system may
    independently determine to be current, stale, or incomplete.

    ID is a numeric presentation ordinal used for human presentation and
    filesystem organization.

    The numeric ID does not define the semantic identity of the stage
    and does not determine dependency or execution order. It may change
    when the model's deterministic presentation order changes. The stage
    name is its semantic identity.

    Dependencies identify stages within the same model that must be
    satisfied before this stage may execute.

    Product dependencies identify persistent products produced by model
    stages. Unlike ordinary stage dependencies, a product dependency may
    identify a producer belonging to another model.

    Declarative product dependencies contain model, stage, and product
    identity only. Binding such a dependency to a particular artifact
    and realization belongs to planning and product resolution.

    Products produced by direct same-model dependency stages are made
    available to the executing stage by the build engine. They are
    therefore not repeated as explicit InputSpec declarations.

    Required features identify optional model features that must be
    enabled for this stage to participate in an artifact workflow.

    An empty required-features tuple means that the stage participates
    regardless of which optional features are enabled.

    A feature does not need to appear in requires_features merely
    because it affects the behavior of a stage. For example, a hanger
    feature may modify geometry produced by an always-present base stage
    without being required for that stage.

    Inputs identify external filesystem resources consumed by the stage.
    Their source locations originate from resolved artifact
    configuration. The build engine materializes those resources at
    their declared artifact-local paths before execution.

    Parameters identify resolved non-filesystem values consumed by the
    stage whose values materially affect the products generated by that
    stage.

    Resolved values may be configured directly or derived from other
    configuration values, model geometry, enabled features, or artifact
    content.

    Parameter names refer to the resolved artifact configuration rather
    than to a particular configuration tier or TOML location. A resolved
    value may originate from master defaults, workspace overrides,
    artifact-specific overrides, or derivation performed during
    configuration resolution.

    Stage validity should therefore depend on the resolved inputs and
    values consumed by the stage rather than on where those values
    originated.

    Products describe persistent filesystem outputs whose existence and
    validity participate in determining whether the stage is satisfied.
    """

    id: int

    name: str

    description: str = ""

    dependencies: tuple[str, ...] = ()

    product_dependencies: tuple[ProductDependencySpec, ...] = ()

    requires_features: tuple[str, ...] = ()

    inputs: tuple[InputSpec, ...] = ()

    parameters: tuple[str, ...] = ()

    products: tuple[ProductSpec, ...] = ()


# =========================================================
# Models
# =========================================================


@dataclass(
    frozen=True,
    slots=True,
)
class ModelSpec:
    """
    Define an artifact model.

    A model describes a reusable manufacturing recipe consisting of
    features, variants, stages, dependencies, parameters, and persistent
    products.

    Declared products are first-class build targets. A model does not
    define its workflow in terms of one privileged final product.

    A model describes a kind of artifact rather than a particular
    artifact instance.

    Artifact-specific content belongs to artifact configuration. For
    example, configuration may describe zero, one, or many artwork
    instances and the placement, size, and rotation of each instance.

    Features identify optional capabilities or behaviors supported by
    the model.

    Variants identify reusable named parameter presets supported by the
    model. Variant names are scoped to their model.

    Every model has a default variant. When a model does not explicitly
    declare one, an empty default variant is inserted automatically.
    This preserves simple-model behavior while giving all models a
    uniform variant identity.

    Stages define the model's complete potential workflow. Individual
    artifact workflows may contain only a subset of those stages when
    stages depend on optional features that are not enabled.

    Variant names, stage IDs, and stage names must each be unique within
    a model.

    ModelSpec is declarative. It does not execute stages, describe
    individual artwork instances, interpret feature behavior, select
    variants, resolve configuration, create realizations, resolve
    filesystem paths, determine stage validity, or manipulate artifact
    files.

    Model construction and feature discovery are separate concerns.
    This permits future model extension mechanisms to contribute
    features and stages while preserving ModelSpec as the completed
    declarative representation consumed by the rest of the system.
    """

    name: str

    title: str

    description: str = ""

    features: tuple[FeatureSpec, ...] = field(
        default_factory=tuple,
    )

    variants: tuple[VariantSpec, ...] = field(
        default_factory=tuple,
    )

    stages: tuple[StageSpec, ...] = field(
        default_factory=tuple,
    )

    defined_in: str | None = None

    # Optional Model-owned inactive reference notes for structured parameters.
    # They are presentation metadata, not configuration defaults.
    parameter_reference: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    # Models that require deliberate Artifact-specific wiring may opt out of
    # automatic effective Realization enumeration. Their Variants remain
    # discoverable and may be explicitly applied by the operator.
    implicit_realizations: bool = True

    def __post_init__(
        self,
    ) -> None:
        """
        Normalize variants and validate model-level invariants.
        """

        object.__setattr__(
            self,
            "parameter_reference",
            MappingProxyType(
                {name: tuple(notes) for name, notes in self.parameter_reference.items()}
            ),
        )
        variants = self.variants

        if not any(variant.name == "default" for variant in variants):
            variants = (
                VariantSpec(
                    name="default",
                ),
                *variants,
            )

        variant_names: set[str] = set()

        for variant in variants:
            if variant.name in variant_names:
                raise ValueError(f"Duplicate variant name {variant.name!r} in model {self.name!r}.")

            variant_names.add(variant.name)

        object.__setattr__(
            self,
            "variants",
            variants,
        )

        stage_ids: set[int] = set()
        stage_names: set[str] = set()

        for stage in self.stages:
            if stage.id in stage_ids:
                raise ValueError(f"Duplicate stage ID {stage.id!r} in model {self.name!r}.")

            stage_ids.add(stage.id)

            if stage.name in stage_names:
                raise ValueError(f"Duplicate stage name {stage.name!r} in model {self.name!r}.")

            stage_names.add(stage.name)

    @property
    def parameters(
        self,
    ) -> tuple[str, ...]:
        """
        Return all resolved configuration values consumed by this model.

        Values are collected from both stage inputs and stage parameters
        in stage order.

        For an input, its parameter identifies the resolved
        configuration value from which its external filesystem resource
        is located.

        Duplicate names are removed while preserving the position of
        their first occurrence.

        This represents the complete set of resolved configuration
        values consumed by the model's potential workflow. Whether a
        particular value is needed by an artifact depends on which
        stages participate in that artifact's workflow.

        Whether a value is configured directly, inherited from a
        configuration tier, or derived is the responsibility of the
        configuration subsystem.
        """

        seen: set[str] = set()
        parameters: list[str] = []

        for stage in self.stages:
            for input_spec in stage.inputs:
                parameter = input_spec.parameter

                if parameter in seen:
                    continue

                seen.add(parameter)

                parameters.append(parameter)

            for parameter in stage.parameters:
                if parameter in seen:
                    continue

                seen.add(parameter)

                parameters.append(parameter)

        return tuple(parameters)


__all__ = [
    "FeatureSpec",
    "InputSpec",
    "ModelSpec",
    "ProductDependencyBinding",
    "ProductDependencySpec",
    "ProductRef",
    "ProductSpec",
    "StageSpec",
    "VariantSpec",
]
