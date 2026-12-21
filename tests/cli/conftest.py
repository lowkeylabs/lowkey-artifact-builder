"""Explicit legacy ownership for CLI tests that exercise the old commands."""

# File: tests/cli/conftest.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest


@pytest.fixture
def legacy_cli_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Establish an empty legacy Library without invoking CREATE or the engine."""
    (tmp_path / "originals").mkdir(exist_ok=True)
    (tmp_path / "artifacts").mkdir(exist_ok=True)
    monkeypatch.chdir(tmp_path)
