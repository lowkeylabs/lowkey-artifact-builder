"""Verify real manufacturing through the public CLI in Phase 7 contexts."""

# File: tests/acceptance/test_phase7_artifact_workflow.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import io
import shutil
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from click.testing import CliRunner, Result
from PIL import Image

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.formats.threemf import read

pytestmark = pytest.mark.slow

_SVG_NS = "http://www.w3.org/2000/svg"
_SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" '
    b'viewBox="0 0 100 100">'
    b'<path fill="#000000" d="M10 10H40V90H10Z"/>'
    b'<path fill="#ff0000" d="M60 10H90V90H60Z"/>'
    b"</svg>"
)
_COASTER = "--realization=shape_coaster"


def _invoke(*args: str, input: str | None = None) -> Result:
    result = CliRunner().invoke(cli, list(args), input=input)
    assert result.exit_code == 0, f"{args}:\n{result.output}\n{result.exception!r}"
    return result


def _source(directory: Path, suffix: str) -> Path:
    source = directory / f"customer{suffix}"
    if suffix == ".svg":
        source.write_bytes(_SVG)
    else:
        # Use the existing known-good production acceptance artwork rather
        # than depend on a tiny synthetic bitmap surviving vector tracing.
        fixture = Path(__file__).resolve().parents[1] / "assets" / "nydeli-clean.png"
        shutil.copyfile(fixture, source)
    return source


def _snapshot(directory: Path) -> dict[Path, bytes | None]:
    return {
        path.relative_to(directory): path.read_bytes() if path.is_file() else None
        for path in directory.rglob("*")
    }


def _canonical_mtimes(*directories: Path) -> dict[Path, int]:
    """Observe persistent Stage Products, including their completion evidence."""
    result = {
        path: path.stat().st_mtime_ns
        for directory in directories
        for path in directory.rglob("*")
        if path.is_file()
    }
    assert result
    return result


def _assert_svg(path: Path, *, size: int = 89) -> ET.Element:
    root = ET.parse(path).getroot()
    assert root.tag == f"{{{_SVG_NS}}}svg"
    assert root.get("width") == f"{size}mm"
    assert root.get("height") == f"{size}mm"
    assert root.find(".//*[@id='cut-contour']") is not None
    return root


def _assert_vector_coaster(artifact: Path, *, realization: str = "shape_coaster") -> None:
    shape = artifact / "shape" / realization
    published = artifact / f"{realization}.svg"
    canonical = shape / "20-compose" / "artifact.svg"
    assert published.read_bytes() == canonical.read_bytes()
    root = _assert_svg(published)
    artwork = root.find(".//*[@id='artwork']")
    assert artwork is not None
    assert artwork.findall(f".//{{{_SVG_NS}}}path")
    assert not artwork.findall(f".//{{{_SVG_NS}}}image")
    assert (shape / "10-structure" / "structure.svg").is_file()
    producer = artifact / "artwork" / "artwork_default"
    assert (producer / "30-vector" / "products.json").is_file()
    assert not (producer / "15-raster_source").exists()
    assert not (producer / "40-extrude").exists()
    assert not (producer / "50-package").exists()
    assert not (shape / "30-extrude").exists()
    assert not (shape / "40-package").exists()
    assert not list(artifact.rglob("*.3mf"))


@pytest.mark.parametrize("suffix", [".svg", ".png"])
@pytest.mark.parametrize("library_owned", [True, False], ids=["library", "standalone"])
def test_source_only_coaster_build_and_reuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, suffix: str, library_owned: bool
) -> None:
    """Source-only CREATE is sufficient for a manufacturing SVG, never 3MF."""
    source = _source(tmp_path, suffix)
    source_bytes = source.read_bytes()
    library = tmp_path / "library"
    artifact = library / "design" if library_owned else tmp_path / "design"

    sibling_before: dict[Path, bytes | None] = {}
    if library_owned:
        library.mkdir()
        monkeypatch.chdir(library)
        _invoke("init")
        _invoke("create", f"--source={source}", "--artifact-id=design")
        _invoke("create", "--artifact-id=sibling")
        sibling_before = _snapshot(library / "sibling")
    else:
        artifact.mkdir()
        monkeypatch.chdir(artifact)
        _invoke("create", f"--source={source}", input="y\n")

    config = artifact / "artifact.toml"
    original = artifact / "originals" / source.name
    working = artifact / f"artifact{suffix}"
    config_before = config.read_bytes()
    assert tomllib.loads(config_before.decode("utf-8")) == {
        "source": working.name,
        "original": f"originals/{source.name}",
    }
    assert b"# BEGIN MODEL PARAMETER REFERENCE" in config_before
    assert original.read_bytes() == working.read_bytes() == source_bytes
    assert not (artifact / "shape").exists()
    assert not (artifact / "artwork").exists()

    # No --product and no consumer or producer Realization table.
    args = ("build", "design", _COASTER) if library_owned else ("build", _COASTER)
    built = _invoke(*args)
    expected_path = "design/shape_coaster.svg" if library_owned else "shape_coaster.svg"
    assert f"built {expected_path}" in built.output
    _assert_vector_coaster(artifact)

    canonical = (artifact / "artwork", artifact / "shape")
    before = _canonical_mtimes(*canonical)
    product_before = (artifact / "shape_coaster.svg").read_bytes()

    # Focused invocation must reuse the same logical Products and report
    # paths relative to the Artifact, even when the first build was at root.
    monkeypatch.chdir(artifact)
    reused = _invoke("build", _COASTER, "--product=svg")
    assert "current shape_coaster.svg" in reused.output
    assert _canonical_mtimes(*canonical) == before
    assert (artifact / "shape_coaster.svg").read_bytes() == product_before

    # CLEAN is scoped to the selected consumer, not to its reusable producer.
    producer_before = _canonical_mtimes(artifact / "artwork")
    (artifact / "notes.txt").write_text("keep", encoding="utf-8")
    _invoke("clean", _COASTER)
    assert not (artifact / "shape_coaster.svg").exists()
    assert not (artifact / "shape" / "shape_coaster").exists()
    assert _canonical_mtimes(artifact / "artwork") == producer_before
    assert (artifact / "notes.txt").read_text(encoding="utf-8") == "keep"
    assert config.read_bytes() == config_before
    assert original.read_bytes() == working.read_bytes() == source.read_bytes() == source_bytes
    assert not (artifact / "artifacts").exists()
    if library_owned:
        assert _snapshot(library / "sibling") == sibling_before
        assert not (library / "artifacts").exists()
        assert not (library / "originals").exists()

    # One representative rebuild suffices: the producer should remain current.
    if library_owned and suffix == ".svg":
        rebuilt = _invoke("build", _COASTER)
        assert "built shape_coaster.svg" in rebuilt.output
        _assert_vector_coaster(artifact)
        assert _canonical_mtimes(artifact / "artwork") == producer_before


def test_explicit_raster_coaster_with_authored_ridges_and_labels(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Manual edits after CREATE preserve raster pixels and structural geometry."""
    source = tmp_path / "customer.png"
    with Image.new("RGBA", (19, 13), (0, 0, 0, 0)) as image:
        image.putpixel((0, 0), (23, 67, 201, 255))
        image.putpixel((18, 12), (180, 35, 80, 128))
        image.putpixel((9, 6), (40, 200, 100, 255))
        image.save(source)

    monkeypatch.chdir(tmp_path)
    _invoke("init")
    _invoke("create", "--source=customer.png", "--artifact-id=design")
    artifact = tmp_path / "design"
    config = artifact / "artifact.toml"
    # Use the same explicit representation contract as the existing
    # source-preserving raster acceptance tests. No implicit vector fallback.
    with config.open("a", encoding="utf-8") as stream:
        stream.write(
            '\n[realizations.artwork_raster]\n'
            'variant = "artwork.default"\n'
            'artwork_representation = "raster"\n'
            'artwork_processing = "none"\n'
            '\n[realizations.coaster_print]\n'
            'variant = "shape.coaster"\n'
            'shape_outer_ridge_width = 2.0\n'
            'shape_inner_ridge_width = 0.5\n'
            'shape_border_label_max_glyph_height = 4.0\n'
            'shape_border_label_font_family = "DejaVu Sans"\n'
            'shape_top_border_label_text = "RICHMOND"\n'
            'shape_bottom_border_label_text = "VIRGINIA"\n'
            '\n[realizations.coaster_print.product_dependencies.manifest]\n'
            'artifact = "design"\nrealization = "artwork_raster"\n'
            '\n[realizations.coaster_print.product_dependencies.raster_artwork]\n'
            'artifact = "design"\nrealization = "artwork_raster"\n'
            '\n[realizations.coaster_print.product_dependencies.raster_metadata]\n'
            'artifact = "design"\nrealization = "artwork_raster"\n'
        )
    before = config.read_bytes()
    monkeypatch.chdir(artifact)
    _invoke("build", "--realization=coaster_print", "--product=svg")
    root = _assert_svg(artifact / "coaster_print.svg")
    for name in ("outer-ridge", "inner-ridge", "top-border-label", "bottom-border-label"):
        element = root.find(f".//*[@id='{name}']")
        assert element is not None, name
        if name.endswith("ridge"):
            assert element.get("d")
            assert element.get("fill-rule") == "evenodd"
        else:
            assert element.findall(f".//{{{_SVG_NS}}}path")
            assert not element.findall(f".//{{{_SVG_NS}}}text")
    artwork = root.find(".//*[@id='artwork']")
    assert artwork is not None
    image_element = artwork.find(f"{{{_SVG_NS}}}image")
    assert image_element is not None
    href = image_element.get("href", "")
    assert href.startswith("data:image/png;base64,")
    with (
        Image.open(source) as original,
        Image.open(io.BytesIO(base64.b64decode(href.split(",", 1)[1]))) as embedded,
    ):
        assert embedded.mode == original.mode == "RGBA"
        assert embedded.size == original.size
        assert embedded.tobytes() == original.tobytes()

    producer = artifact / "artwork" / "artwork_raster"
    assert (producer / "15-raster_source" / "artifact.png").is_file()
    assert (producer / "15-raster_source" / "metadata.json").is_file()
    for stage in ("10-prepare", "20-raster", "30-vector", "40-extrude", "50-package"):
        assert not (producer / stage).exists()
    assert not (artifact / "artwork" / "artwork_default").exists()
    shape = artifact / "shape" / "coaster_print"
    assert not (shape / "30-extrude").exists()
    assert not (shape / "40-package").exists()
    assert not list(artifact.rglob("*.3mf"))
    assert config.read_bytes() == before


def test_migrate_real_legacy_coaster_and_rebuild(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Migration copies real Products but does not transfer freshness evidence."""
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    (legacy / "originals").mkdir()
    (legacy / "artifacts").mkdir()
    source = _source(legacy, ".svg")
    monkeypatch.chdir(legacy)
    _invoke("create", f"--source={source.name}", "--artifact-id=design")
    _invoke("build", "design", _COASTER, "--product=svg")
    old = legacy / "artifacts" / "design"
    _assert_vector_coaster(old)
    # A second registered but unmaterialized Artifact is part of this Library.
    _source(legacy, ".svg")
    _invoke("create", "--source=customer.svg", "--artifact-id=queued")
    before = _snapshot(legacy)

    destination = tmp_path / "flat"
    _invoke("migrate", f"--destination={destination}")
    assert not destination.exists()
    assert _snapshot(legacy) == before
    _invoke("migrate", f"--destination={destination}", "--apply")
    assert _snapshot(legacy) == before

    design = destination / "design"
    assert (destination / "queued" / "artifact.svg").read_bytes() == _SVG
    assert (design / "artifact.svg").read_bytes() == _SVG
    assert (design / "originals" / "design.svg").read_bytes() == _SVG
    config = tomllib.loads((design / "artifact.toml").read_text(encoding="utf-8"))
    assert config["source"] == "artifact.svg"
    assert config["original"] == "originals/design.svg"
    assert (design / "shape_coaster.svg").read_bytes() == (old / "shape_coaster.svg").read_bytes()
    assert not list(design.rglob(".completion.json"))

    monkeypatch.chdir(design)
    rebuilt = _invoke("build", _COASTER)
    assert "built shape_coaster.svg" in rebuilt.output
    _assert_vector_coaster(design)
    assert "current shape_coaster.svg" in _invoke("build", _COASTER).output
    assert _snapshot(legacy) == before
    assert not (destination / "artifacts").exists()
    assert not (destination / "originals").exists()


def _assert_meshes(path: Path) -> None:
    components = read(path)
    assert components
    assert all(component.mesh.vertices for component in components)


def test_standalone_explicit_3mf_preserves_artifact_ownership(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Standalone physical manufacturing uses the same package and publication."""
    source = _source(tmp_path, ".svg")
    artifact = tmp_path / "design"
    artifact.mkdir()
    monkeypatch.chdir(artifact)
    _invoke("create", f"--source={source}", input="y\n")
    # Exercise source-backed physical production through an explicitly
    # configured Shape Realization, without a manually bound Artwork producer.
    config = artifact / "artifact.toml"
    with config.open("a", encoding="utf-8") as stream:
        stream.write(
            '\n[realizations.coaster_3d]\nvariant = "shape.coaster"\n'
            'shape_base_color = "test-white"\n'
        )
    result = _invoke("build", "--realization=coaster_3d", "--product=3mf")
    assert "built coaster_3d.3mf" in result.output
    published = artifact / "coaster_3d.3mf"
    canonical = artifact / "shape" / "coaster_3d" / "40-package" / "artifact.3mf"
    assert published.read_bytes() == canonical.read_bytes()
    _assert_meshes(published)
    assert not (tmp_path / "artifacts").exists()
    assert not (artifact / "artifacts").exists()


def test_flat_coin_builds_cross_artifact_faces_from_focused_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only request COIN; SHAPE face packages must build through the Library graph."""
    monkeypatch.chdir(tmp_path)
    _invoke("init")
    for name, color in (("face-a", "test-white"), ("face-b", "test-red")):
        _invoke("create", f"--artifact-id={name}")
        with (tmp_path / name / "artifact.toml").open("a", encoding="utf-8") as stream:
            stream.write(
                '\nmodel = "shape"\n[realizations.shape_default]\n'
                f'shape_base_color = "{color}"\n'
            )
            if name == "face-b":
                stream.write('shape_raise_style = "inlaid"\n')
    _invoke("create", "--artifact-id=coin-example")
    coin = tmp_path / "coin-example"
    with (coin / "artifact.toml").open("a", encoding="utf-8") as stream:
        stream.write(
            '\nmodel = "coin"\n'
            '\n[product_dependencies.faceA]\n'
            'model = "shape"\nstage = "package"\nproduct = "artifact"\n'
            'artifact = "face-a"\nrealization = "shape_default"\n'
            '\n[product_dependencies.faceB]\n'
            'model = "shape"\nstage = "package"\nproduct = "artifact"\n'
            'artifact = "face-b"\nrealization = "shape_default"\n'
        )

    face_a = tmp_path / "face-a" / "shape" / "shape_default"
    face_b = tmp_path / "face-b" / "shape" / "shape_default"
    assert not face_a.exists() and not face_b.exists()
    monkeypatch.chdir(coin)
    result = _invoke("build", "--realization=coin_default", "--product=3mf")
    assert "built coin_default.3mf" in result.output
    published = coin / "coin_default.3mf"
    canonical = coin / "coin" / "coin_default" / "20-package" / "artifact.3mf"
    assert published.read_bytes() == canonical.read_bytes()
    components = read(published)
    names = {component.name for component in components}
    assert all(component.mesh.vertices for component in components)
    expected: set[str] = set()
    for prefix, face in (("faceA", face_a), ("faceB", face_b)):
        face_components = read(face / "40-package" / "artifact.3mf")
        assert face_components
        expected.update(f"{prefix}-{component.name}" for component in face_components)
    assert names == expected
    before = _canonical_mtimes(face_a, face_b, coin / "coin")
    assert "current coin_default.3mf" in _invoke(
        "build", "--realization=coin_default", "--product=3mf"
    ).output
    assert _canonical_mtimes(face_a, face_b, coin / "coin") == before
    assert not (tmp_path / "artifacts").exists()
