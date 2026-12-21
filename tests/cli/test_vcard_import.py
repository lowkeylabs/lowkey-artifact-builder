"""The config command imports contact data into one selected Realization."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest
from click.testing import CliRunner

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config import get_resolver
from lowkey_artifact_builder.model.models.shape.contact_fields import effective_fields


def test_vcard_import_preserves_manual_fields_and_replaces_only_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    card = tmp_path / "card"
    card.mkdir()
    config = card / "artifact.toml"
    config.write_text(
        '[parameters.shape_field]\nformatted_name = "Custom Name"\n', encoding="utf-8"
    )
    source = tmp_path / "contact.vcf"
    source.write_text(
        "BEGIN:VCARD\nVERSION:4.0\nFN:Imported Name\n"
        "EMAIL:first@example.test\nTEL:555-1234\nEND:VCARD\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(card)
    runner = CliRunner()
    args = ["config", "--realization=shape_business_card", f"--vcard={source}"]
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, (result.output, result.exception)
    resolver = get_resolver("card", realization="shape_business_card", project_root=card)
    fields = effective_fields(resolver)
    assert fields["formatted_name"] == "Custom Name"
    assert fields["email"] == ["first@example.test"]
    assert fields["telephone"] == ["555-1234"]
    source.write_text(
        "BEGIN:VCARD\nVERSION:4.0\nFN:Updated Name\nEMAIL:second@example.test\nEND:VCARD\n",
        encoding="utf-8",
    )
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, (result.output, result.exception)
    resolver = get_resolver("card", realization="shape_business_card", project_root=card)
    fields = effective_fields(resolver)
    assert fields["formatted_name"] == "Custom Name"
    assert fields["email"] == ["second@example.test"]
    assert "telephone" not in fields
    before = config.read_bytes()
    source.write_text("not a card", encoding="utf-8")
    result = runner.invoke(cli, args)
    assert result.exit_code != 0
    assert config.read_bytes() == before


def test_vcard_import_requires_explicit_realization(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    card = tmp_path / "card"
    card.mkdir()
    (card / "artifact.toml").touch()
    source = tmp_path / "contact.vcard"
    source.write_text("BEGIN:VCARD\nVERSION:4.0\nFN:Name\nEND:VCARD\n", encoding="utf-8")
    monkeypatch.chdir(card)
    result = CliRunner().invoke(cli, ["config", f"--vcard={source}"])
    assert result.exit_code != 0
    assert "--realization" in result.output
