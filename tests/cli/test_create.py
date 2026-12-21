"""
Tests for the artifact create command.

CREATE owns source ingestion into the project's preserved-original registry.
It does not materialize Artifact workspaces or realize Products.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from click.testing import CliRunner

import lowkey_artifact_builder.cli.cmd_create as cmd_create
from lowkey_artifact_builder.cli._main import cli


def _invoke(*args: str, input: str | None = None) -> Any:
    """
    Invoke the artifact create command.
    """
    runner = CliRunner()
    return runner.invoke(cli, ["create", *args], input=input)


def _preserve_original(project_root: Path, artifact_id: str, *, content: bytes) -> Path:
    """
    Establish one already-ingested Artifact source directly in originals/.
    """
    originals = project_root / "originals"
    originals.mkdir(parents=True, exist_ok=True)
    original = originals / f"{artifact_id}.png"
    original.write_bytes(content)
    return original


def test_create_is_a_top_level_command() -> None:
    """
    Artifact source ingestion is exposed as a distinct lifecycle operation.
    """
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "create" in result.output


def test_create_rejects_multiple_explicit_artifact_ids() -> None:
    """
    Explicit creation addresses at most one named Artifact.

    Multiple positional Artifact IDs do not become an alternate batch syntax;
    bare create owns batch intake.
    """
    result = _invoke("skippy", "scooby")
    assert result.exit_code != 0


def test_create_explicit_artifacts_with_identical_content_remain_distinct(
    legacy_cli_root: None, monkeypatch, tmp_path: Path
) -> None:
    """
    Explicit Artifact identity is authoritative.

    Equal source content does not collapse two explicitly named Artifacts into
    one identity.
    """
    monkeypatch.chdir(tmp_path)
    first_source = tmp_path / "first.png"
    second_source = tmp_path / "second.png"
    first_source.write_bytes(b"shared artwork")
    second_source.write_bytes(b"shared artwork")
    first = _invoke("--artifact-id=dog", "--source=first.png")
    second = _invoke("--artifact-id=smith-dog", "--source=second.png")
    assert first.exit_code == 0
    assert second.exit_code == 0
    assert (tmp_path / "originals" / "dog.png").read_bytes() == b"shared artwork"
    assert (tmp_path / "originals" / "smith-dog.png").read_bytes() == b"shared artwork"
    assert not first_source.exists()
    assert not second_source.exists()
    assert not list((tmp_path / "artifacts").iterdir())


def test_create_batch_recognizes_verified_duplicate_from_originals(
    monkeypatch, tmp_path: Path
) -> None:
    """
    Bare intake recognizes content already preserved for one ingested Artifact.

    Duplicate classification depends on originals/, not on materialized
    Artifact state.
    """
    monkeypatch.chdir(tmp_path)
    original = _preserve_original(tmp_path, "smith-cat", content=b"cat artwork")
    duplicate = tmp_path / "smith-cat.png"
    duplicate.write_bytes(b"cat artwork")
    result = _invoke("--all-sources", input="\n")
    assert result.exit_code == 0
    assert "duplicate" in result.output.lower()
    assert "smith-cat" in result.output.lower()
    assert duplicate.read_bytes() == b"cat artwork"
    assert original.read_bytes() == b"cat artwork"
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_recognizes_duplicate_under_different_filename(
    monkeypatch, tmp_path: Path
) -> None:
    """
    A unique fingerprint match may identify an existing ingested Artifact even
    when the incoming filename proposes a different Artifact ID.
    """
    monkeypatch.chdir(tmp_path)
    original = _preserve_original(tmp_path, "smith-cat", content=b"cat artwork")
    incoming = tmp_path / "customer-cat.png"
    incoming.write_bytes(b"cat artwork")
    result = _invoke("--all-sources", input="\n")
    assert result.exit_code == 0
    assert "duplicate" in result.output.lower()
    assert "smith-cat" in result.output.lower()
    assert incoming.read_bytes() == b"cat artwork"
    assert original.read_bytes() == b"cat artwork"
    assert not (tmp_path / "originals" / "customer-cat.png").exists()
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_duplicate_does_not_block_new_intake(monkeypatch, tmp_path: Path) -> None:
    """
    A verified duplicate does not prevent independent NEW intake from being
    processed when duplicate cleanup is declined.
    """
    monkeypatch.chdir(tmp_path)
    _preserve_original(tmp_path, "smith-cat", content=b"cat artwork")
    duplicate = tmp_path / "smith-cat.png"
    new_source = tmp_path / "jones-dog.png"
    duplicate.write_bytes(b"cat artwork")
    new_source.write_bytes(b"dog artwork")
    result = _invoke("--all-sources", input="\n")
    assert result.exit_code == 0
    assert "duplicate" in result.output.lower()
    assert duplicate.read_bytes() == b"cat artwork"
    assert not new_source.exists()
    assert (tmp_path / "originals" / "jones-dog.png").read_bytes() == b"dog artwork"
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_rejects_conflicting_original_identity(monkeypatch, tmp_path: Path) -> None:
    """
    Bare intake cannot replace an existing Artifact original with new content.
    """
    monkeypatch.chdir(tmp_path)
    original = _preserve_original(tmp_path, "smith-cat", content=b"existing artwork")
    incoming = tmp_path / "smith-cat.png"
    incoming.write_bytes(b"different artwork")
    result = _invoke("--all-sources")
    assert result.exit_code != 0
    assert "smith-cat" in result.output.lower()
    assert original.read_bytes() == b"existing artwork"
    assert incoming.read_bytes() == b"different artwork"
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_rejects_case_insensitive_original_identity_collision(
    monkeypatch, tmp_path: Path
) -> None:
    """
    Preserved Artifact identities collide case-insensitively.

    Different incoming content must not overwrite or establish another spelling
    of an already-ingested Artifact identity.
    """
    monkeypatch.chdir(tmp_path)
    original = _preserve_original(tmp_path, "smith-cat", content=b"existing artwork")
    incoming = tmp_path / "SMITH-CAT.png"
    incoming.write_bytes(b"different artwork")
    result = _invoke("--all-sources")
    assert result.exit_code != 0
    assert "smith-cat" in result.output.lower()
    assert original.read_bytes() == b"existing artwork"
    assert incoming.read_bytes() == b"different artwork"
    assert not (tmp_path / "originals" / "SMITH-CAT.png").exists()
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_rejects_case_insensitive_conflict_between_intake_ids(
    monkeypatch, tmp_path: Path
) -> None:
    """
    The root intake queue may not propose two Artifact IDs differing only by
    case.
    """
    monkeypatch.chdir(tmp_path)
    first = tmp_path / "dog.png"
    second = tmp_path / "DOG.PNG"
    first.write_bytes(b"first artwork")
    second.write_bytes(b"second artwork")
    result = _invoke("--all-sources")
    assert result.exit_code != 0
    assert "dog" in result.output.lower()
    assert first.read_bytes() == b"first artwork"
    assert second.read_bytes() == b"second artwork"
    assert not (tmp_path / "originals").exists()
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_preflights_conflict_before_mutation(monkeypatch, tmp_path: Path) -> None:
    """
    A predictable registry conflict aborts the complete intake batch before
    unrelated sources are mutated.
    """
    monkeypatch.chdir(tmp_path)
    original = _preserve_original(tmp_path, "smith-cat", content=b"existing cat")
    new_source = tmp_path / "jones-dog.png"
    conflicting_source = tmp_path / "smith-cat.png"
    new_source.write_bytes(b"new dog")
    conflicting_source.write_bytes(b"different cat")
    result = _invoke("--all-sources")
    assert result.exit_code != 0
    assert "smith-cat" in result.output.lower()
    assert new_source.read_bytes() == b"new dog"
    assert conflicting_source.read_bytes() == b"different cat"
    assert original.read_bytes() == b"existing cat"
    assert not (tmp_path / "originals" / "jones-dog.png").exists()
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_retains_intake_matching_multiple_originals(
    monkeypatch, tmp_path: Path
) -> None:
    """
    Matching multiple preserved originals is ambiguous.

    Equal content does not collapse distinct Artifact identities, so bare
    intake cannot infer which existing Artifact owns the incoming PNG.
    """
    monkeypatch.chdir(tmp_path)
    _preserve_original(tmp_path, "dog", content=b"shared artwork")
    _preserve_original(tmp_path, "smith-dog", content=b"shared artwork")
    incoming = tmp_path / "customer-dog.png"
    incoming.write_bytes(b"shared artwork")
    result = _invoke("--all-sources")
    assert result.exit_code != 0
    assert "ambiguous" in result.output.lower()
    assert "dog" in result.output.lower()
    assert "smith-dog" in result.output.lower()
    assert incoming.read_bytes() == b"shared artwork"
    assert (tmp_path / "originals" / "dog.png").read_bytes() == b"shared artwork"
    assert (tmp_path / "originals" / "smith-dog.png").read_bytes() == b"shared artwork"
    assert not (tmp_path / "originals" / "customer-dog.png").exists()
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_same_identity_is_not_ambiguous_when_content_is_shared(
    monkeypatch, tmp_path: Path
) -> None:
    """
    Exact Artifact identity is stronger evidence than fingerprint inference.

    If an incoming filename names an existing Artifact and has the same bytes
    as that Artifact's original, it is that Artifact's duplicate even when
    another preserved Artifact happens to contain the same bytes.
    """
    monkeypatch.chdir(tmp_path)
    _preserve_original(tmp_path, "dog", content=b"shared artwork")
    _preserve_original(tmp_path, "smith-dog", content=b"shared artwork")
    incoming = tmp_path / "dog.png"
    incoming.write_bytes(b"shared artwork")
    result = _invoke("--all-sources", input="\n")
    assert result.exit_code == 0
    assert "duplicate" in result.output.lower()
    assert "dog" in result.output.lower()
    assert incoming.read_bytes() == b"shared artwork"
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_rejects_case_insensitive_conflict_inside_originals_registry(
    monkeypatch, tmp_path: Path
) -> None:
    """
    originals/ itself may not define two Artifact identities differing only by
    case.
    """
    monkeypatch.chdir(tmp_path)
    originals = tmp_path / "originals"
    originals.mkdir()
    lower = originals / "dog.png"
    upper = originals / "DOG.PNG"
    lower.write_bytes(b"lower artwork")
    upper.write_bytes(b"upper artwork")
    incoming = tmp_path / "cat.png"
    incoming.write_bytes(b"cat artwork")
    result = _invoke("--all-sources")
    assert result.exit_code != 0
    assert "dog" in result.output.lower()
    assert lower.read_bytes() == b"lower artwork"
    assert upper.read_bytes() == b"upper artwork"
    assert incoming.read_bytes() == b"cat artwork"
    assert not (originals / "cat.png").exists()
    assert not (tmp_path / "artifacts").exists()


def test_create_batch_preserves_intake_source_when_original_preservation_fails(
    legacy_cli_root: None, monkeypatch, tmp_path: Path
) -> None:
    """
    A runtime failure while preserving an original must not destroy the
    batch-owned intake PNG.
    """
    source = tmp_path / "dog.png"
    content = b"dog artwork"
    source.write_bytes(content)
    monkeypatch.chdir(tmp_path)

    def fail_move(src: Path, dst: Path) -> None:
        raise OSError("simulated preservation failure")

    monkeypatch.setattr(cmd_create.shutil, "move", fail_move)
    result = _invoke("--all-sources")
    assert result.exit_code != 0
    assert "dog.png" in result.output
    assert "simulated preservation failure" in result.output
    assert source.read_bytes() == content
    assert not (tmp_path / "originals" / "dog.png").exists()
    assert not list((tmp_path / "artifacts").iterdir())


def test_create_svg_source_preserves_native_format_through_materialization(
    legacy_cli_root: None,
    monkeypatch,
    tmp_path: Path,
) -> None:
    """
    SVG is a native Artwork source, not a PNG conversion.

    CREATE registers the Artifact and preserves the original source.
    Materialization retains the SVG format and records the ordinary
    Artifact source/original relationship without realizing Products.
    """
    from lowkey_artifact_builder.config import (
        discover_artifacts,
        load_artifact_config,
        materialize_artifact,
    )

    monkeypatch.chdir(tmp_path)

    source = tmp_path / "customer-design.svg"
    content = (
        b'<svg xmlns="http://www.w3.org/2000/svg" '
        b'width="100" height="100" viewBox="0 0 100 100">'
        b'<path d="M 10 10 H 90 V 90 H 10 Z" '
        b'fill="#ff0000"/>'
        b"</svg>"
    )
    source.write_bytes(content)

    result = _invoke(
        "--artifact-id=ornament",
        "--source=customer-design.svg",
    )

    assert result.exit_code == 0, result.output

    original = tmp_path / "originals" / "ornament.svg"

    assert original.read_bytes() == content
    assert not source.exists()
    assert not (tmp_path / "originals" / "ornament.png").exists()
    assert not list((tmp_path / "artifacts").iterdir())

    artifacts = discover_artifacts(project_root=tmp_path)
    registered = next(artifact for artifact in artifacts if artifact.artifact_id == "ornament")

    assert registered.original_path == original
    assert not registered.materialized

    materialize_artifact(
        "ornament",
        project_root=tmp_path,
    )

    managed_source = tmp_path / "artifacts" / "ornament" / "artifact.svg"

    assert managed_source.read_bytes() == content
    assert not (tmp_path / "artifacts" / "ornament" / "artifact.png").exists()

    config = load_artifact_config(
        "ornament",
        project_root=tmp_path,
    )

    assert config["source"] == "artifacts/ornament/artifact.svg"
    assert config["original"] == "originals/ornament.svg"

    assert not (tmp_path / "artifacts" / "ornament" / "products").exists()


def test_create_rejects_source_format_conflict_for_registered_artifact(
    monkeypatch,
    tmp_path: Path,
) -> None:
    """An SVG cannot replace an existing PNG registration for the same Artifact."""
    monkeypatch.chdir(tmp_path)

    original = _preserve_original(
        tmp_path,
        "ornament",
        content=b"existing PNG artwork",
    )
    source = tmp_path / "ornament.svg"
    source.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"/>',
        encoding="utf-8",
    )

    result = _invoke("--artifact-id=ornament", "--source=ornament.svg")

    assert result.exit_code != 0
    assert "ornament" in result.output.lower()
    assert original.read_bytes() == b"existing PNG artwork"
    assert source.exists()
    assert not (tmp_path / "originals" / "ornament.svg").exists()
    assert not (tmp_path / "artifacts").exists()
