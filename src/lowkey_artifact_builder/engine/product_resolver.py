"""
Logical product filesystem resolution.

This module centralizes the mapping from logical artifact, model, and
realization identities to canonical filesystem locations.
"""
# File: src/lowkey_artifact_builder/engine/product_resolver.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from lowkey_artifact_builder.config.paths import artifact_directory, artifact_product_path
from lowkey_artifact_builder.model.specs import (
    ProductRef,
    ProductSpec,
    StageSpec,
)


@dataclass(
    frozen=True,
    slots=True,
)
class ProductResolver:
    """
    Resolve logical product identities to canonical filesystem locations.
    """

    project_root: Path

    def artifact_dir(
        self,
        artifact: str,
    ) -> Path:
        """
        Return the canonical directory for an artifact.
        """

        return artifact_directory(self.project_root, artifact)

    def model_dir(
        self,
        *,
        artifact: str,
        model: str,
    ) -> Path:
        """
        Return the canonical directory for a model realization namespace.
        """

        return artifact_product_path(self.project_root, self.artifact_dir(artifact), Path(model))

    def realization_dir(
        self,
        *,
        artifact: str,
        model: str,
        realization: str,
    ) -> Path:
        """
        Return the canonical directory for a model realization.
        """

        return artifact_product_path(
            self.project_root, self.artifact_dir(artifact), Path(model) / realization
        )

    def stage_dir(
        self,
        *,
        artifact: str,
        model: str,
        realization: str,
        stage: StageSpec,
    ) -> Path:
        """
        Return the canonical directory for a stage.
        """

        return artifact_product_path(
            self.project_root,
            self.artifact_dir(artifact),
            Path(model) / realization / f"{stage.id}-{stage.name}",
        )

    def product_path(
        self,
        *,
        artifact: str,
        model: str,
        realization: str,
        stage: StageSpec,
        product: ProductSpec,
    ) -> Path:
        """
        Return the canonical filesystem path for a product.
        """

        return artifact_product_path(
            self.project_root,
            self.artifact_dir(artifact),
            Path(model) / realization / f"{stage.id}-{stage.name}" / product.path,
        )

    def resolve(
        self,
        ref: ProductRef,
        *,
        stage: StageSpec,
        product: ProductSpec,
    ) -> Path:
        """
        Resolve a logical product reference to its canonical filesystem path.
        """

        if ref.stage != stage.name:
            raise ValueError(
                f"ProductRef stage {ref.stage!r} does not match StageSpec {stage.name!r}."
            )

        if ref.product != product.name:
            raise ValueError(
                f"ProductRef product {ref.product!r} does not match ProductSpec {product.name!r}."
            )

        return self.product_path(
            artifact=ref.artifact,
            model=ref.model,
            realization=ref.realization,
            stage=stage,
            product=product,
        )


__all__ = [
    "ProductResolver",
]
