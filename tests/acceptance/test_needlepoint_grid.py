"""Registered counted-stitch Products and independent manufacturing selection."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import json
import re
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from click.testing import CliRunner
from PIL import Image

from lowkey_artifact_builder.cli._main import cli
from lowkey_artifact_builder.config import (
    ConfigError,
    get_realization_names,
    get_resolver,
    write_artifact_config,
)
from lowkey_artifact_builder.config.context import initialize_library
from lowkey_artifact_builder.engine.artifact_build import (
    ManufacturingProductUnavailable,
    create_artifact_build_plans,
    execute_artifact_build,
)
from lowkey_artifact_builder.engine.build import execute_build
from lowkey_artifact_builder.engine.plan import BuildPlanError
from lowkey_artifact_builder.engine.stage import StageExecutionError
from lowkey_artifact_builder.model import build_model_registry

REALIZATION = "needlepoint_default"
ARTIFACT = "design"
ARTWORK = "registered"


def _realizations(
    *,
    role: str = "raster",
    artifact: str = ARTIFACT,
    producer: str = ARTWORK,
    width: float = 3.0,
    mesh: int = 1,
    colors: int = 12,
    **overrides: object,
) -> dict[str, object]:
    representation = {
        "variant": "artwork.default",
        "artwork_representation": role,
        "artwork_processing": "auto" if role == "vector" else "none",
    }
    needlepoint: dict[str, object] = {
        "variant": "needlepoint.default",
        "needlepoint_width": width,
        "needlepoint_mesh": mesh,
        "needlepoint_color_count": colors,
        "product_dependencies": {f"{role}_svg": {"artifact": artifact, "realization": producer}},
    }
    needlepoint.update(overrides)
    return {ARTWORK: representation, REALIZATION: needlepoint}


def _configure(root: Path, source: Path, realizations: dict[str, object] | None = None) -> None:
    write_artifact_config(
        ARTIFACT,
        {"source": str(source), "realizations": realizations or _realizations()},
        project_root=root,
    )


def _image(root: Path, size: tuple[int, int], pixels: list[tuple[int, int, int, int]]) -> Path:
    source = root / "customer.png"
    with Image.new("RGBA", size) as image:
        image.putdata(pixels)
        image.save(source)
    return source


def _build(root: Path, *, artifact: str = ARTIFACT, realization: str = REALIZATION) -> None:
    execute_artifact_build(artifact, realization=realization, product="png", project_root=root)


def _model_dir(root: Path, realization: str = REALIZATION) -> Path:
    return root / "artifacts" / ARTIFACT / "needlepoint" / realization


def _grid(model: Path) -> dict:
    return json.loads((model / "20-grid" / "grid.json").read_text(encoding="utf-8"))


def test_needlepoint_is_discoverable_but_not_automatically_applied(tmp_path: Path) -> None:
    assert build_model_registry().has_model("needlepoint")
    write_artifact_config(ARTIFACT, {"model": "artwork"}, project_root=tmp_path)
    assert "artwork_default" in get_realization_names(ARTIFACT, project_root=tmp_path)
    assert REALIZATION not in get_realization_names(ARTIFACT, project_root=tmp_path)


def test_direct_build_preserves_named_product_dependency_provenance(tmp_path: Path) -> None:
    source = _image(tmp_path, (3, 2), [(10, 20, 30, 255)] * 6)
    _configure(tmp_path, source)
    plan = create_artifact_build_plans(
        ARTIFACT, realization=REALIZATION, product="png", project_root=tmp_path
    )[0]

    execute_build(plan)

    grid = _grid(_model_dir(tmp_path))
    assert grid["source"]["artifact"] == ARTIFACT
    assert grid["source"]["realization"] == ARTWORK
    assert grid["source"]["stage"] == "raster_source"
    assert grid["cells"] == [[0, 0, 0], [0, 0, 0]]


def test_canonical_raster_grid_keeps_opaque_white_and_transparent_holes(tmp_path: Path) -> None:
    white = (255, 255, 255, 255)
    red = (255, 0, 0, 255)
    empty = (99, 211, 63, 0)
    source = _image(tmp_path, (3, 2), [white, empty, red, red, white, empty])
    original = source.read_bytes()
    _configure(tmp_path, source)
    plan = create_artifact_build_plans(
        ARTIFACT, realization=REALIZATION, product="png", project_root=tmp_path
    )[0]
    assert [stage.name for stage in plan.stages] == ["sample", "grid", "png"]
    assert plan.targets is not None and len(plan.targets) == 1
    assert plan.targets[0].stage == "png"
    dependencies = plan.planned_product_dependencies
    assert len(dependencies) == 1
    reference = dependencies[0].product_ref
    assert (reference.model, reference.realization, reference.stage, reference.product) == (
        "artwork",
        ARTWORK,
        "raster_source",
        "svg",
    )

    _build(tmp_path)
    model = _model_dir(tmp_path)
    grid = _grid(model)
    assert (grid["columns"], grid["rows"], grid["mesh"]) == (3, 2, 1)
    assert grid["cells"] == [[1, -1, 0], [0, 1, -1]]
    assert grid["palette"] == [
        {"index": 0, "rgb": "FF0000", "count": 2},
        {"index": 1, "rgb": "FFFFFF", "count": 2},
    ]
    assert grid["source"]["artifact"] == ARTIFACT
    assert grid["source"]["realization"] == ARTWORK
    assert grid["source"]["stage"] == "raster_source"
    canonical = model / "30-png" / "artifact.png"
    with Image.open(canonical) as image:
        assert image.mode == "RGBA"
        assert image.size == (3, 2)
        assert image.tobytes() == bytes(
            component
            for pixel in (white, (0, 0, 0, 0), red, red, white, (0, 0, 0, 0))
            for component in pixel
        )
    assert canonical.read_bytes() == (model.parent.parent / f"{REALIZATION}.png").read_bytes()
    assert source.read_bytes() == original
    producer = dependencies[0].path.parent.parent
    for forbidden in ("prepare", "vector", "extrude", "package"):
        assert not any(path.name.endswith(f"-{forbidden}") for path in producer.iterdir())
    paths = [
        dependencies[0].path,
        model / "10-sample" / "samples.png",
        model / "20-grid" / "grid.json",
        canonical,
    ]
    timestamps = [p.stat().st_mtime_ns for p in paths]
    _build(tmp_path)
    assert [p.stat().st_mtime_ns for p in paths] == timestamps


@pytest.mark.parametrize(
    ("pixels", "expected"),
    [
        (
            [(255, 0, 0, 255), (255, 0, 0, 255), (10, 255, 0, 0), (1, 2, 3, 0)],
            (255, 0, 0, 255),
        ),
        (
            [(255, 0, 0, 255), (255, 0, 0, 255), (0, 0, 255, 128), (255, 255, 255, 0)],
            (204, 0, 51, 255),
        ),
    ],
)
def test_area_alpha_sampling_has_no_white_matte(
    tmp_path: Path, pixels: list[tuple[int, int, int, int]], expected: tuple[int, int, int, int]
) -> None:
    source = _image(tmp_path, (2, 2), pixels)
    _configure(tmp_path, source, _realizations(width=1.0))
    _build(tmp_path)
    with Image.open(_model_dir(tmp_path) / "30-png" / "artifact.png") as image:
        assert image.size == (1, 1)
        assert image.getpixel((0, 0)) == expected


def test_fractional_dimensions_and_uniform_registered_page_fit(tmp_path: Path) -> None:
    source = _image(tmp_path, (3, 2), [(10, 20, 30, 255)] * 6)
    _configure(tmp_path, source, _realizations(width=0.25, mesh=10))
    _build(tmp_path)
    grid = _grid(_model_dir(tmp_path))
    assert (grid["columns"], grid["rows"], grid["mesh"]) == (3, 2, 10)
    assert grid["requested_width_inches"] == 0.25
    assert grid["sampling"]["scale"] == pytest.approx(1.0)

    _configure(tmp_path, source, _realizations(width=0.2, mesh=10))
    _build(tmp_path)
    grid = _grid(_model_dir(tmp_path))
    assert (grid["columns"], grid["rows"]) == (2, 1)
    assert grid["sampling"]["scale"] == pytest.approx(0.5)
    assert grid["sampling"]["offset_x"] == pytest.approx(0.25)
    assert grid["sampling"]["offset_y"] == pytest.approx(0.0)
    assert grid["cells"] == [[0, 0]]


def test_color_limit_changes_only_grid_and_descendants(tmp_path: Path) -> None:
    colors = [(20 * n, 255 - 20 * n, 50, 255) for n in range(12)]
    source = _image(tmp_path, (4, 3), colors)
    _configure(tmp_path, source, _realizations(width=4, colors=12))
    _build(tmp_path)
    model = _model_dir(tmp_path)
    sample = model / "10-sample" / "samples.png"
    original = sample.read_bytes(), sample.stat().st_mtime_ns
    assert len(_grid(model)["palette"]) == 12
    _configure(tmp_path, source, _realizations(width=4, colors=2))
    _build(tmp_path)
    grid = _grid(model)
    assert 1 <= len(grid["palette"]) <= 2
    assert sum(entry["count"] for entry in grid["palette"]) == 12
    assert (sample.read_bytes(), sample.stat().st_mtime_ns) == original
    with Image.open(model / "30-png" / "artifact.png") as image:
        for y, row in enumerate(grid["cells"]):
            for x, index in enumerate(row):
                expected = (*bytes.fromhex(grid["palette"][index]["rgb"]), 255)
                assert image.getpixel((x, y)) == expected


@pytest.mark.parametrize(
    "bindings",
    [
        {},
        {
            "raster_svg": {"artifact": ARTIFACT, "realization": ARTWORK},
            "vector_svg": {"artifact": ARTIFACT, "realization": ARTWORK},
        },
    ],
)
def test_needlepoint_requires_exactly_one_explicit_producer(
    tmp_path: Path, bindings: dict[str, object]
) -> None:
    source = _image(tmp_path, (1, 1), [(1, 2, 3, 255)])
    _configure(tmp_path, source, _realizations(product_dependencies=bindings))
    with pytest.raises(BuildPlanError, match="exactly one explicit"):
        create_artifact_build_plans(
            ARTIFACT, realization=REALIZATION, product="png", project_root=tmp_path
        )


def test_incompatible_artwork_representation_is_rejected(tmp_path: Path) -> None:
    source = _image(tmp_path, (1, 1), [(1, 2, 3, 255)])
    _configure(
        tmp_path,
        source,
        _realizations(
            product_dependencies={"vector_svg": {"artifact": ARTIFACT, "realization": ARTWORK}}
        ),
    )
    with pytest.raises(BuildPlanError, match="Incompatible Artwork SVG producer"):
        create_artifact_build_plans(
            ARTIFACT, realization=REALIZATION, product="png", project_root=tmp_path
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"needlepoint_mesh": True},
        {"needlepoint_width": 0.0},
        {"needlepoint_width": 1025.0},
        {"needlepoint_color_count": 0},
        {"needlepoint_sampling": "unknown"},
        {"needlepoint_refinement": "aggressive"},
        {"needlepoint_profile": "unknown"},
    ],
)
def test_invalid_configuration_is_not_published(
    tmp_path: Path, overrides: dict[str, object]
) -> None:
    source = _image(tmp_path, (1, 1), [(1, 2, 3, 255)])
    realizations = _realizations()
    needlepoint = realizations[REALIZATION]
    assert isinstance(needlepoint, dict)
    needlepoint.update(overrides)
    _configure(tmp_path, source, realizations)
    with pytest.raises((ConfigError, StageExecutionError), match="needlepoint_|Needlepoint"):
        _build(tmp_path)
    assert not (_model_dir(tmp_path).parent.parent / f"{REALIZATION}.png").exists()


def test_blank_or_subthreshold_artwork_cannot_publish_a_grid(tmp_path: Path) -> None:
    source = _image(tmp_path, (2, 2), [(7, 8, 9, 127)] * 4)
    _configure(tmp_path, source, _realizations(width=1.0))
    with pytest.raises(StageExecutionError, match="no occupied stitch"):
        _build(tmp_path)
    assert not (_model_dir(tmp_path) / "20-grid" / "grid.json").exists()


def test_existing_svg_default_does_not_select_png(tmp_path: Path) -> None:
    source = _image(tmp_path, (2, 2), [(1, 2, 3, 255)] * 4)
    _configure(tmp_path, source)
    with pytest.raises(ManufacturingProductUnavailable, match="svg manufacturing Product"):
        create_artifact_build_plans(ARTIFACT, realization=REALIZATION, project_root=tmp_path)
    assert not _model_dir(tmp_path).exists()


def _flat_artifact(directory: Path, source_bytes: bytes | None) -> None:
    directory.mkdir()
    if source_bytes is not None:
        (directory / "artifact.png").write_bytes(source_bytes)
        (directory / "originals").mkdir()
        (directory / "originals" / "customer.png").write_bytes(source_bytes)


@pytest.mark.parametrize("library", [False, True])
def test_cli_png_with_explicit_realization_and_source_safe_clean(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, library: bool
) -> None:
    with BytesIO() as buffer:
        with Image.new("RGBA", (3, 2), (50, 60, 70, 255)) as image:
            image.save(buffer, format="PNG")
        source_bytes = buffer.getvalue()
    if library:
        initialize_library(tmp_path)
    directory = tmp_path / ARTIFACT
    _flat_artifact(directory, source_bytes)
    (directory / "artifact.toml").write_text(
        'source = "artifact.png"\noriginal = "originals/customer.png"\n'
        '[realizations.registered]\nvariant = "artwork.raster"\n'
        '[realizations.needlepoint_default]\nvariant = "needlepoint.default"\n'
        "needlepoint_width = 3\nneedlepoint_mesh = 1\n"
        "[realizations.needlepoint_default.product_dependencies.raster_svg]\n"
        'artifact = "design"\nrealization = "registered"\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path if library else directory)
    runner = CliRunner()
    scope = [ARTIFACT] if library else []
    result = runner.invoke(cli, ["config", *scope, "--annotate"])
    assert result.exit_code == 0, result.output
    assert "# needlepoint_mesh = 18" in (directory / "artifact.toml").read_text()
    args = ["build", *scope, "--realization", REALIZATION, "--product", "png"]
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    published = directory / f"{REALIZATION}.png"
    assert published.is_file()
    with Image.open(published) as image:
        assert image.size == (3, 2)
    assert "needlepoint_default.png" in result.output
    assert (directory / "originals" / "customer.png").read_bytes() == source_bytes

    for selector, filename in (
        ("oxs", f"{REALIZATION}.oxs"),
        ("preview", f"{REALIZATION}-preview.png"),
        ("palette", f"{REALIZATION}-palette.pdf"),
    ):
        result = runner.invoke(cli, [*args[:-1], selector])
        assert result.exit_code == 0, result.output
        assert filename in result.output
        assert (directory / filename).is_file()
    with Image.open(directory / f"{REALIZATION}-preview.png") as image:
        assert image.size == (24, 16)
    assert published.is_file()

    unrelated = directory / "shape_coaster.png"
    unrelated.write_bytes(b"authored")
    clean = runner.invoke(cli, ["clean", *scope, "--realization", REALIZATION])
    assert clean.exit_code == 0, clean.output
    assert not published.exists()
    assert not (directory / f"{REALIZATION}.oxs").exists()
    assert not (directory / f"{REALIZATION}-preview.png").exists()
    assert not (directory / f"{REALIZATION}-palette.pdf").exists()
    assert (directory / "artifact.png").read_bytes() == source_bytes
    assert unrelated.read_bytes() == b"authored"
    assert (directory / "artwork" / ARTWORK).is_dir()


def test_library_producer_is_resolved_without_duplicating_source(tmp_path: Path) -> None:
    initialize_library(tmp_path)
    producer = tmp_path / "producer"
    consumer = tmp_path / ARTIFACT
    with BytesIO() as buffer:
        with Image.new("RGBA", (3, 2), (10, 20, 30, 255)) as image:
            image.save(buffer, format="PNG")
        _flat_artifact(producer, buffer.getvalue())
    _flat_artifact(consumer, None)
    (producer / "artifact.toml").write_text(
        'source = "artifact.png"\noriginal = "originals/customer.png"\n'
        '[realizations.registered]\nvariant = "artwork.raster"\n',
        encoding="utf-8",
    )
    (consumer / "artifact.toml").write_text(
        '[realizations.needlepoint_default]\nvariant = "needlepoint.default"\n'
        "needlepoint_mesh = 1\nneedlepoint_width = 3.0\n"
        "[realizations.needlepoint_default.product_dependencies.raster_svg]\n"
        'artifact = "producer"\nrealization = "registered"\n',
        encoding="utf-8",
    )
    _build(tmp_path)
    grid = _grid(consumer / "needlepoint" / REALIZATION)
    assert grid["source"]["artifact"] == "producer"
    assert not (consumer / "artifact.png").exists()
    assert (consumer / f"{REALIZATION}.png").is_file()


@pytest.mark.slow
@pytest.mark.parametrize("representation", ["vector", "hybrid"])
def test_registered_svg_renders_to_common_grid(tmp_path: Path, representation: str) -> None:
    source = tmp_path / "customer.svg"
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">'
    if representation == "hybrid":
        with BytesIO() as buffer:
            with Image.new("RGBA", (4, 4), (255, 0, 0, 255)) as image:
                image.save(buffer, format="PNG")
            encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        svg += (
            f'<image x="0" y="0" width="50" height="100" preserveAspectRatio="none" '
            f'href="data:image/png;base64,{encoded}"/>'
        )
    else:
        svg += '<path id="left" fill="#ff0000" d="M0 0 H50 V100 H0 Z"/>'
    svg += '<path id="right" fill="#0000ff" d="M50 0 H100 V100 H50 Z"/></svg>'
    source.write_text(svg, encoding="utf-8")
    _configure(tmp_path, source, _realizations(width=4.0, role=representation))
    _build(tmp_path)
    model = _model_dir(tmp_path)
    grid = _grid(model)
    assert grid["source"]["representation"] == representation
    assert grid["sampling"]["supersample"] == 4
    assert grid["sampling"]["renderer"]
    with Image.open(model / "30-png" / "artifact.png") as image:
        assert image.size == (4, 4)
        assert image.getpixel((0, 1)) == (255, 0, 0, 255)
        assert image.getpixel((3, 1)) == (0, 0, 255, 255)
    assert source.read_text(encoding="utf-8") == svg
    sample = model / "10-sample" / "samples.png"
    baseline = sample.read_bytes()
    _configure(
        tmp_path,
        source,
        _realizations(width=4.0, role=representation, needlepoint_sampling="edge-preserving"),
    )
    _build(tmp_path)
    candidate = _grid(model)
    assert [[cell >= 0 for cell in row] for row in candidate["cells"]] == [
        [cell >= 0 for cell in row] for row in grid["cells"]
    ]
    with Image.open(model / "30-png" / "artifact.png") as image:
        assert image.getpixel((0, 1)) == (255, 0, 0, 255)
        assert image.getpixel((3, 1)) == (0, 0, 255, 255)
    assert candidate["source"] == grid["source"]
    assert candidate["sampling"] == {**grid["sampling"], "policy": "edge-preserving-subcell-v1"}
    assert sample.read_bytes() == baseline
    assert source.read_text(encoding="utf-8") == svg


def test_independent_realizations_reuse_one_registered_producer(tmp_path: Path) -> None:
    source = _image(tmp_path, (4, 2), [(10, 20, 30, 255)] * 8)
    realizations = _realizations(width=4.0)
    second = _realizations(width=2.0)[REALIZATION]
    realizations["smaller"] = second
    _configure(tmp_path, source, realizations)
    _build(tmp_path)
    first = _model_dir(tmp_path) / "30-png" / "artifact.png"
    original = first.read_bytes(), first.stat().st_mtime_ns
    plan = create_artifact_build_plans(
        ARTIFACT, realization="smaller", product="png", project_root=tmp_path
    )[0]
    producer = plan.planned_product_dependencies[0].path
    before = producer.stat().st_mtime_ns
    _build(tmp_path, realization="smaller")
    assert (first.read_bytes(), first.stat().st_mtime_ns) == original
    assert producer.stat().st_mtime_ns == before
    with Image.open(_model_dir(tmp_path, "smaller") / "30-png" / "artifact.png") as image:
        assert image.size == (2, 1)


def test_invalid_persisted_counts_are_rejected_before_png_export(tmp_path: Path) -> None:
    # Obtain the grid via ordinary public BUILD before testing the exporter;
    # this keeps the baseline RED at the new Model capability boundary.
    source = _image(tmp_path, (3, 2), [(50, 100, 150, 255)] * 6)
    _configure(tmp_path, source)
    _build(tmp_path)
    document = _grid(_model_dir(tmp_path))
    document["palette"][0]["count"] -= 1
    from lowkey_artifact_builder.model.models.needlepoint.stages.png import grid_pixels

    with pytest.raises(ValueError, match="palette.*count"):
        grid_pixels(document)


def test_quality_is_an_independent_incremental_diagnostic(tmp_path: Path) -> None:
    from hashlib import sha256

    red = (255, 0, 0, 255)
    white = (255, 255, 255, 255)
    green = (0, 255, 0, 255)
    empty = (0, 0, 0, 0)
    source = _image(
        tmp_path,
        (4, 3),
        [red, empty, white, empty, empty, red, white, empty, green, green, empty, red],
    )
    _configure(tmp_path, source, _realizations(width=4.0))
    model = _model_dir(tmp_path)
    plan = create_artifact_build_plans(
        ARTIFACT, realization=REALIZATION, product="quality", project_root=tmp_path
    )[0]
    assert {stage.name for stage in plan.stages} == {"sample", "grid", "quality"}
    assert plan.targets is not None and plan.targets[0].product == "report"

    def diagnostics() -> dict:
        execute_artifact_build(
            ARTIFACT, realization=REALIZATION, product="quality", project_root=tmp_path
        )
        return json.loads((model / "60-quality" / "quality.json").read_text(encoding="utf-8"))

    report = diagnostics()
    report_path = model / "60-quality" / "quality.json"
    grid_path = model / "20-grid" / "grid.json"
    sample_path = model / "10-sample" / "samples.png"
    assert not (model / "30-png").exists()
    assert not (model.parent.parent / f"{REALIZATION}.png").exists()
    assert report["grid"]["sha256"] == sha256(grid_path.read_bytes()).hexdigest()
    assert report["grid"]["realization"] == REALIZATION
    assert report["reference"]["samples"]["sha256"] == sha256(sample_path.read_bytes()).hexdigest()
    assert report["occupancy"] == {
        "total": 12,
        "occupied": 7,
        "unstitched": 5,
        "reference_occupied": 7,
        "mismatch_count": 0,
    }
    assert report["components"]["4"]["component_count"] == 5
    assert report["components"]["8"]["component_count"] == 4
    assert report["boundaries"] == {
        "occupied_color_edges": 2,
        "occupied_unstitched_edges": 20,
    }
    assert report["color_error"]["mean"] == 0
    paths = [grid_path, sample_path, report_path, source]
    before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in paths]
    assert diagnostics() == report
    _build(tmp_path)
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in paths] == before
    assert (model / "30-png" / "artifact.png").is_file()

    _configure(tmp_path, source, _realizations(width=4.0, colors=1))
    changed = diagnostics()
    assert changed["palette"]["used_count"] == 1
    assert changed["color_error"]["mean"] > 0
    assert changed["grid"]["sha256"] != report["grid"]["sha256"]
    assert (sample_path.read_bytes(), sample_path.stat().st_mtime_ns) == before[1]
    assert source.read_bytes() == before[3][0]


@pytest.mark.parametrize("library", [False, True])
def test_cli_selects_canonical_quality_without_png_publication(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, library: bool
) -> None:
    with BytesIO() as buffer:
        with Image.new("RGBA", (3, 2), (50, 60, 70, 255)) as image:
            image.save(buffer, format="PNG")
        source_bytes = buffer.getvalue()
    if library:
        initialize_library(tmp_path)
    directory = tmp_path / ARTIFACT
    _flat_artifact(directory, source_bytes)
    (directory / "artifact.toml").write_text(
        'source = "artifact.png"\noriginal = "originals/customer.png"\n'
        '[realizations.registered]\nvariant = "artwork.raster"\n'
        '[realizations.needlepoint_default]\nvariant = "needlepoint.default"\n'
        "needlepoint_width = 3\nneedlepoint_mesh = 1\n"
        "[realizations.needlepoint_default.product_dependencies.raster_svg]\n"
        'artifact = "design"\nrealization = "registered"\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path if library else directory)
    scope = [ARTIFACT] if library else []
    runner = CliRunner()
    base_args = ["build", *scope, "--realization", REALIZATION]
    png = runner.invoke(cli, [*base_args, "--product", "png"])
    assert png.exit_code == 0, png.output
    model = directory / "needlepoint" / REALIZATION
    report = model / "60-quality" / "quality.json"
    assert not report.exists()
    published = directory / f"{REALIZATION}.png"
    before = published.read_bytes(), published.stat().st_mtime_ns
    result = runner.invoke(cli, [*base_args, "--product", "quality"])
    assert result.exit_code == 0, result.output
    assert "quality.json" in result.output
    assert report.is_file()
    assert not (directory / f"{REALIZATION}.quality").exists()
    assert (published.read_bytes(), published.stat().st_mtime_ns) == before
    clean = runner.invoke(cli, ["clean", *scope, "--realization", REALIZATION])
    assert clean.exit_code == 0, clean.output
    assert not report.exists()
    assert (directory / "artifact.png").read_bytes() == source_bytes


def test_edge_sampling_preserves_reference_and_incremental_boundaries(tmp_path: Path) -> None:
    black = (0, 0, 0, 255)
    white = (255, 255, 255, 255)
    source = _image(tmp_path, (4, 2), [black, white, white, white] * 2)
    _configure(tmp_path, source, _realizations(width=2.0, colors=2))
    _build(tmp_path)
    model = _model_dir(tmp_path)

    def diagnostics() -> dict:
        execute_artifact_build(
            ARTIFACT, realization=REALIZATION, product="quality", project_root=tmp_path
        )
        return json.loads((model / "60-quality" / "quality.json").read_text(encoding="utf-8"))

    area = diagnostics()
    sample = model / "10-sample"
    paths = [
        sample / name
        for name in ("samples.png", "sampling.json", "selected.png", "selected-sampling.json")
    ]
    reference = [p.read_bytes() for p in paths[:2]]
    assert paths[2].read_bytes() == reference[0]
    assert paths[3].read_bytes() == reference[1]
    plan = create_artifact_build_plans(
        ARTIFACT, realization=REALIZATION, product="png", project_root=tmp_path
    )[0]
    producer = plan.planned_product_dependencies[0].path
    before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in (source, producer)]
    assert area["color_error"]["mean"] == 0
    _configure(
        tmp_path,
        source,
        _realizations(width=2.0, colors=2, needlepoint_sampling="edge-preserving"),
    )
    _build(tmp_path)
    candidate = diagnostics()
    assert [p.read_bytes() for p in paths[:2]] == reference
    assert paths[2].read_bytes() != reference[0]
    assert candidate["reference"] == area["reference"]
    assert candidate["reference_sampling"] == area["reference_sampling"]
    assert candidate["sampling"]["policy"] == "edge-preserving-subcell-v1"
    assert candidate["occupancy"] == area["occupancy"]
    assert candidate["color_error"]["mean"] > 0
    with Image.open(model / "30-png" / "artifact.png") as image:
        assert image.getpixel((0, 0)) == black
        assert image.getpixel((1, 0)) == white
    timestamps = [p.stat().st_mtime_ns for p in paths]
    _build(tmp_path)
    assert diagnostics() == candidate
    assert [p.stat().st_mtime_ns for p in paths] == timestamps
    _configure(
        tmp_path,
        source,
        _realizations(width=2.0, colors=1, needlepoint_sampling="edge-preserving"),
    )
    assert diagnostics()["palette"]["used_count"] == 1
    assert [p.stat().st_mtime_ns for p in paths] == timestamps
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in (source, producer)] == before


def _palette_json(rgb: str = "000000") -> str:
    return json.dumps(
        {
            "schema_version": 1,
            "brand": "Synthetic",
            "version": "1",
            "provenance": "Authored local testing data",
            "colors": [{"code": "001", "name": "Thread", "rgb": rgb}],
        }
    )


def test_palette_changes_invalidate_grid_not_sample_or_other_realization(tmp_path: Path) -> None:
    source = _image(tmp_path, (3, 1), [(10, 10, 10, 255), (0, 0, 0, 0), (45, 45, 45, 255)])
    palette = tmp_path / "palette.json"
    palette.write_text(_palette_json(), encoding="utf-8")
    realizations = _realizations(needlepoint_palette="palette.json", colors=2)
    realizations["unrestricted"] = _realizations(colors=2)[REALIZATION]
    _configure(tmp_path, source, realizations)
    _build(tmp_path, realization="unrestricted")
    other = _model_dir(tmp_path, "unrestricted") / "20-grid" / "grid.json"
    prior_other = other.read_bytes(), other.stat().st_mtime_ns
    _build(tmp_path)
    model = _model_dir(tmp_path)
    assert _grid(model)["palette"] == [
        {"index": 0, "rgb": "000000", "count": 2, "code": "001", "name": "Thread"}
    ]

    def report() -> dict:
        execute_artifact_build(
            ARTIFACT, realization=REALIZATION, product="quality", project_root=tmp_path
        )
        return json.loads((model / "60-quality" / "quality.json").read_text(encoding="utf-8"))

    original_report = report()
    sample = model / "10-sample" / "selected.png"
    plan = create_artifact_build_plans(
        ARTIFACT, realization=REALIZATION, product="png", project_root=tmp_path
    )[0]
    producer = plan.planned_product_dependencies[0].path
    upstream = [(p.read_bytes(), p.stat().st_mtime_ns) for p in (source, producer, sample)]
    palette.write_text(_palette_json("F0F0F0"), encoding="utf-8")
    _build(tmp_path)
    updated = report()
    assert updated["palette_source"]["sha256"] != original_report["palette_source"]["sha256"]
    assert updated["occupancy"] == original_report["occupancy"]
    assert updated["reference"] == original_report["reference"]
    with Image.open(model / "30-png" / "artifact.png") as image:
        assert image.getpixel((0, 0)) == (240, 240, 240, 255)
        assert image.getpixel((1, 0)) == (0, 0, 0, 0)
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in (source, producer, sample)] == upstream
    assert (other.read_bytes(), other.stat().st_mtime_ns) == prior_other
    grid_path = model / "20-grid" / "grid.json"
    timestamp = grid_path.stat().st_mtime_ns
    _build(tmp_path)
    assert report() == updated
    assert grid_path.stat().st_mtime_ns == timestamp
    _configure(tmp_path, source, _realizations(colors=2))
    _build(tmp_path)
    assert _grid(model)["palette_source"] == {"mode": "rgb"}
    assert (sample.read_bytes(), sample.stat().st_mtime_ns) == upstream[-1]


@pytest.mark.parametrize("case", ["valid", "missing", "malformed", "escape", "symlink"])
def test_flat_artifact_local_thread_palette(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    with BytesIO() as buffer:
        with Image.new("RGBA", (3, 1), (100, 60, 30, 255)) as image:
            image.save(buffer, format="PNG")
        source_bytes = buffer.getvalue()
    directory = tmp_path / ARTIFACT
    _flat_artifact(directory, source_bytes)
    palette = directory / "palette.json"
    outside = tmp_path / "outside.json"
    outside.write_text(_palette_json(), encoding="utf-8")
    if case in ("valid", "malformed"):
        palette.write_text(_palette_json() if case == "valid" else "invalid", encoding="utf-8")
    elif case == "symlink":
        palette.symlink_to(outside)
    relative = "../outside.json" if case == "escape" else "palette.json"
    (directory / "artifact.toml").write_text(
        'source = "artifact.png"\noriginal = "originals/customer.png"\n'
        '[realizations.registered]\nvariant = "artwork.raster"\n'
        '[realizations.needlepoint_default]\nvariant = "needlepoint.default"\n'
        "needlepoint_width = 3\nneedlepoint_mesh = 1\n"
        f'needlepoint_palette = "{relative}"\n'
        "[realizations.needlepoint_default.product_dependencies.raster_svg]\n"
        'artifact = "design"\nrealization = "registered"\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(directory)
    result = CliRunner().invoke(cli, ["build", "--realization", REALIZATION, "--product", "png"])
    published = directory / f"{REALIZATION}.png"
    if case == "valid":
        assert result.exit_code == 0, result.output
        with Image.open(published) as image:
            assert image.getpixel((0, 0)) == (0, 0, 0, 255)
        assert palette.read_text(encoding="utf-8") == _palette_json()
    else:
        assert result.exit_code != 0
        assert not published.exists()
    assert outside.read_text(encoding="utf-8") == _palette_json()
    assert (directory / "artifact.png").read_bytes() == source_bytes


def test_spatial_refinement_reuses_sample_and_preserves_exact_exports(tmp_path: Path) -> None:
    pixels = [(100, 100, 100, 255)] * 25
    pixels[12] = (103, 103, 103, 255)
    source = _image(tmp_path, (5, 5), pixels)
    _configure(tmp_path, source, _realizations(width=5.0, colors=2))
    _build(tmp_path)
    model = _model_dir(tmp_path)
    grid_path = model / "20-grid" / "grid.json"
    sample = model / "10-sample" / "selected.png"
    png = model / "30-png" / "artifact.png"
    original_grid = grid_path.read_bytes()
    original_png = png.read_bytes()
    plan = create_artifact_build_plans(
        ARTIFACT, realization=REALIZATION, product="png", project_root=tmp_path
    )[0]
    producer = plan.planned_product_dependencies[0].path
    upstream = [(p.read_bytes(), p.stat().st_mtime_ns) for p in (source, producer, sample)]
    assert len(_grid(model)["palette"]) == 2

    def diagnostics() -> dict:
        execute_artifact_build(
            ARTIFACT, realization=REALIZATION, product="quality", project_root=tmp_path
        )
        return json.loads((model / "60-quality" / "quality.json").read_text(encoding="utf-8"))

    baseline_report = diagnostics()
    _configure(
        tmp_path,
        source,
        _realizations(width=5.0, colors=2, needlepoint_refinement="conservative"),
    )
    _build(tmp_path)
    report = diagnostics()
    grid = _grid(model)
    assert grid["palette"] == [{"index": 0, "rgb": "646464", "count": 25}]
    assert grid["refinement"]["changed_cells"] == 1
    assert report["occupancy"] == baseline_report["occupancy"]
    assert report["reference"] == baseline_report["reference"]
    assert report["refinement"] == grid["refinement"]
    with Image.open(png) as image:
        assert image.size == (5, 5)
        assert image.getpixel((2, 2)) == (100, 100, 100, 255)
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in (source, producer, sample)] == upstream
    timestamp = grid_path.stat().st_mtime_ns
    _build(tmp_path)
    assert diagnostics() == report
    assert grid_path.stat().st_mtime_ns == timestamp

    _configure(tmp_path, source, _realizations(width=5.0, colors=2))
    _build(tmp_path)
    assert grid_path.read_bytes() == original_grid
    assert png.read_bytes() == original_png
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in (source, producer, sample)] == upstream


@pytest.mark.parametrize(
    ("profile", "sampling", "refinement"),
    [
        ("custom", "area", "none"),
        ("baseline", "area", "none"),
        ("photographic", "area", "conservative"),
        ("graphic", "edge-preserving", "none"),
        ("auto", "area", "auto"),
    ],
)
def test_named_profiles_resolve_existing_model_parameters(
    tmp_path: Path, profile: str, sampling: str, refinement: str
) -> None:
    source = _image(tmp_path, (1, 1), [(100, 100, 100, 255)])
    _configure(tmp_path, source, _realizations(needlepoint_profile=profile))
    resolver = get_resolver(ARTIFACT, realization=REALIZATION, project_root=tmp_path)
    assert resolver("needlepoint_sampling") == sampling
    assert resolver("needlepoint_refinement") == refinement
    assert resolver.source("needlepoint_sampling") == "derived"
    assert resolver.source("needlepoint_refinement") == "derived"
    _configure(
        tmp_path,
        source,
        _realizations(
            needlepoint_profile=profile,
            needlepoint_sampling="area",
            needlepoint_refinement="none",
        ),
    )
    explicit = get_resolver(ARTIFACT, realization=REALIZATION, project_root=tmp_path)
    assert explicit("needlepoint_sampling") == "area"
    assert explicit("needlepoint_refinement") == "none"
    assert "overrides derived" in explicit.source("needlepoint_refinement")


def test_profile_selection_reuses_unchanged_sampling_and_isolates_realizations(
    tmp_path: Path,
) -> None:
    pixels = [(100, 100, 100, 255)] * 25
    pixels[12] = (102, 102, 102, 255)
    source = _image(tmp_path, (5, 5), pixels)
    fields = _realizations(width=5.0, colors=2)
    fields["other"] = _realizations(width=5.0, colors=2)[REALIZATION]
    _configure(tmp_path, source, fields)
    _build(tmp_path)
    _build(tmp_path, realization="other")
    model = _model_dir(tmp_path)
    sample = model / "10-sample" / "selected.png"
    grid_path = model / "20-grid" / "grid.json"
    png = model / "30-png" / "artifact.png"
    other = _model_dir(tmp_path, "other") / "20-grid" / "grid.json"
    other_before = other.read_bytes(), other.stat().st_mtime_ns
    baseline_grid = grid_path.read_bytes()
    baseline_png = png.read_bytes()
    sample_before = sample.read_bytes(), sample.stat().st_mtime_ns
    assert len(_grid(model)["palette"]) == 2
    assert "profile" not in _grid(model)

    def configure_profile(profile: str, **overrides: object) -> None:
        updated = _realizations(width=5.0, colors=2, needlepoint_profile=profile)
        needlepoint = updated[REALIZATION]
        assert isinstance(needlepoint, dict)
        needlepoint.update(overrides)
        updated["other"] = fields["other"]
        _configure(tmp_path, source, updated)

    configure_profile("photographic")
    _build(tmp_path)
    assert _grid(model)["profile"]["refinement"] == "conservative"
    assert _grid(model)["refinement"]["changed_cells"] == 1
    assert len(_grid(model)["palette"]) == 1
    photographic_png = png.read_bytes()

    configure_profile("auto")
    _build(tmp_path)
    auto = _grid(model)
    assert auto["refinement_selection"]["selected"] == "conservative"
    assert png.read_bytes() == photographic_png
    assert (sample.read_bytes(), sample.stat().st_mtime_ns) == sample_before
    execute_artifact_build(
        ARTIFACT, realization=REALIZATION, product="quality", project_root=tmp_path
    )
    report = json.loads((model / "60-quality" / "quality.json").read_text(encoding="utf-8"))
    assert report["profile"] == auto["profile"]
    assert report["refinement_selection"] == auto["refinement_selection"]
    timestamp = grid_path.stat().st_mtime_ns
    _build(tmp_path)
    assert grid_path.stat().st_mtime_ns == timestamp

    configure_profile("auto", needlepoint_refinement="none")
    _build(tmp_path)
    assert _grid(model)["profile"]["refinement"] == "none"
    assert "refinement_selection" not in _grid(model)
    assert png.read_bytes() == baseline_png
    assert (sample.read_bytes(), sample.stat().st_mtime_ns) == sample_before

    configure_profile("auto", needlepoint_sampling="edge-preserving")
    _build(tmp_path)
    assert _grid(model)["profile"]["sampling"] == "edge-preserving"
    assert _grid(model)["refinement_selection"]["policy"] == "bounded-refinement-selection-v1"
    assert (model / "10-sample" / "samples.png").read_bytes() == sample_before[0]

    configure_profile("graphic")
    _build(tmp_path)
    assert _grid(model)["profile"]["sampling"] == "edge-preserving"
    assert _grid(model)["sampling"]["policy"] == "edge-preserving-subcell-v1"
    assert sample.stat().st_mtime_ns != sample_before[1]
    configure_profile("custom")
    _build(tmp_path)
    assert grid_path.read_bytes() == baseline_grid
    assert png.read_bytes() == baseline_png
    assert (other.read_bytes(), other.stat().st_mtime_ns) == other_before


def test_oxs_and_preview_export_same_asymmetric_grid_independently(tmp_path: Path) -> None:
    white = (255, 255, 255, 255)
    red = (255, 0, 0, 255)
    empty = (99, 211, 63, 0)
    source = _image(tmp_path, (3, 2), [white, empty, red, red, white, empty])
    _configure(tmp_path, source, _realizations(width=3 / 18, mesh=18))

    def build(product: str) -> None:
        plan = create_artifact_build_plans(
            ARTIFACT, realization=REALIZATION, product=product, project_root=tmp_path
        )[0]
        assert [stage.name for stage in plan.stages] == ["sample", "grid", product]
        execute_artifact_build(
            ARTIFACT, realization=REALIZATION, product=product, project_root=tmp_path
        )

    build("oxs")
    model = _model_dir(tmp_path)
    grid = model / "20-grid" / "grid.json"
    oxs = model / "40-oxs" / "artifact.oxs"
    preview = model / "50-preview" / "preview.png"
    exact = model / "30-png" / "artifact.png"
    assert not preview.exists()
    assert not exact.exists()
    assert not (model / "60-quality").exists()
    root = ET.parse(oxs).getroot()
    properties = root.find("properties")
    assert properties is not None
    assert {
        key: properties.get(key)
        for key in (
            "chartwidth",
            "chartheight",
            "stitchesperinch",
            "stitchesperinch_y",
            "palettecount",
        )
    } == {
        "chartwidth": "3",
        "chartheight": "2",
        "stitchesperinch": "18",
        "stitchesperinch_y": "18",
        "palettecount": "2",
    }
    assert [
        (item.get("index"), item.get("color")) for item in root.findall("palette/palette_item")
    ] == [
        ("0", "FFFFFF"),
        ("1", "FF0000"),
        ("2", "FFFFFF"),
    ]
    assert [
        (item.get("x"), item.get("y"), item.get("palindex"))
        for item in root.findall("fullstitches/stitch")
    ] == [("0", "0", "2"), ("2", "0", "1"), ("0", "1", "1"), ("1", "1", "2")]
    backstitches = root.find("backstitches")
    assert backstitches is not None and len(backstitches) == 0

    before = [(path.read_bytes(), path.stat().st_mtime_ns) for path in (grid, oxs)]
    build("preview")
    assert not exact.exists()
    build("png")
    with Image.open(exact) as exact_image, Image.open(preview) as preview_image:
        assert exact_image.size == (3, 2)
        assert preview_image.size == (24, 16)
        assert preview_image.mode == "RGBA"
        with exact_image.resize((24, 16), Image.Resampling.NEAREST) as expected:
            assert expected.tobytes() == preview_image.tobytes()
        assert preview_image.getpixel((0, 0)) == white
        assert preview_image.getpixel((8, 0)) == (0, 0, 0, 0)

    assert [(path.read_bytes(), path.stat().st_mtime_ns) for path in (grid, oxs)] == before
    directory = model.parent.parent
    for canonical, published in (
        (oxs, directory / f"{REALIZATION}.oxs"),
        (preview, directory / f"{REALIZATION}-preview.png"),
        (exact, directory / f"{REALIZATION}.png"),
    ):
        assert canonical.read_bytes() == published.read_bytes()
    previous = preview.read_bytes(), preview.stat().st_mtime_ns
    build("preview")
    assert (preview.read_bytes(), preview.stat().st_mtime_ns) == previous
    oxs.unlink()
    build("oxs")
    assert oxs.read_bytes() == before[1][0]
    assert (preview.read_bytes(), preview.stat().st_mtime_ns) == previous

    _configure(tmp_path, source, _realizations(width=3 / 18, mesh=18, colors=1))
    build("preview")
    with Image.open(preview) as image:
        assert image.getpixel((8, 0)) == (0, 0, 0, 0)
    assert len(_grid(model)["palette"]) == 1
    build("oxs")
    assert len(ET.parse(oxs).findall("palette/palette_item")) == 2


def test_oxs_preserves_thread_identity_and_rejects_invalid_grid(tmp_path: Path) -> None:
    from lowkey_artifact_builder.model.models.needlepoint.stages.oxs import chart_xml

    source = _image(tmp_path, (2, 1), [(0, 0, 0, 255), (0, 0, 0, 0)])
    palette = tmp_path / "palette.json"
    document = json.loads(_palette_json())
    document["brand"] = "Example & Co."
    document["colors"][0]["name"] = 'Black <dark> "01"'
    palette.write_text(json.dumps(document), encoding="utf-8")
    _configure(tmp_path, source, _realizations(width=2.0, needlepoint_palette="palette.json"))
    execute_artifact_build(ARTIFACT, realization=REALIZATION, product="oxs", project_root=tmp_path)
    model = _model_dir(tmp_path)
    root = ET.parse(model / "40-oxs" / "artifact.oxs").getroot()
    item = root.find("palette/palette_item[@index='1']")
    assert item is not None
    assert item.get("number") == "Example & Co. 001"
    assert item.get("name") == 'Black <dark> "01"'
    assert item.get("color") == item.get("printcolor") == "000000"
    assert len(root.findall("fullstitches/stitch")) == 1
    grid = _grid(model)
    grid["palette"][0]["name"] = "invalid\x00"
    with pytest.raises(ValueError, match="invalid XML character"):
        chart_xml(grid)
    grid["palette"][0]["name"] = "Black"
    grid["palette"][0]["count"] += 1
    with pytest.raises(ValueError, match="palette.*count"):
        chart_xml(grid)


@pytest.mark.parametrize(
    "selector,realization", [("preview", REALIZATION), ("png", f"{REALIZATION}-preview")]
)
def test_preview_publication_rejects_ambiguous_realization_names(
    tmp_path: Path, selector: str, realization: str
) -> None:
    source = _image(tmp_path, (2, 1), [(0, 0, 0, 255)] * 2)
    realizations = _realizations(width=2.0)
    realizations[f"{REALIZATION}-preview"] = _realizations(width=2.0)[REALIZATION]
    _configure(tmp_path, source, realizations)
    with pytest.raises(ConfigError, match="Ambiguous preview"):
        execute_artifact_build(
            ARTIFACT, realization=realization, product=selector, project_root=tmp_path
        )
    assert not (_model_dir(tmp_path).parent.parent / f"{REALIZATION}-preview.png").exists()


def test_palette_pdf_is_an_independent_deterministic_grid_product(tmp_path: Path) -> None:
    white = (255, 255, 255, 255)
    red = (255, 0, 0, 255)
    empty = (0, 0, 0, 0)
    source = _image(tmp_path, (3, 2), [white, red, red, red, empty, empty])
    _configure(tmp_path, source, _realizations(width=3 / 18, mesh=18))

    def build() -> None:
        execute_artifact_build(
            ARTIFACT, realization=REALIZATION, product="palette", project_root=tmp_path
        )

    plan = create_artifact_build_plans(
        ARTIFACT, realization=REALIZATION, product="palette", project_root=tmp_path
    )[0]
    assert [stage.name for stage in plan.stages] == ["sample", "grid", "palette"]
    build()
    model = _model_dir(tmp_path)
    pdf = model / "70-palette" / "palette.pdf"
    published = model.parent.parent / f"{REALIZATION}-palette.pdf"
    grid = model / "20-grid" / "grid.json"
    data = pdf.read_bytes()
    assert data.startswith(b"%PDF-")
    assert b"#FF0000" in data and b"#FFFFFF" in data
    assert b"Total occupied stitches: 4" in data
    assert b"Unstitched: 2" in data
    assert b"75.0%" in data and b"25.0%" in data
    assert b"Unrestricted RGB palette" in data
    assert len(re.findall(rb"/Type\s*/Page\b", data)) == 1
    assert published.read_bytes() == data
    for stage in ("30-png", "40-oxs", "50-preview", "60-quality"):
        assert not (model / stage).exists()

    stamps = (grid.stat().st_mtime_ns, pdf.stat().st_mtime_ns)
    build()
    assert (grid.stat().st_mtime_ns, pdf.stat().st_mtime_ns) == stamps
    pdf.unlink()
    build()
    assert pdf.read_bytes() == data
    assert grid.stat().st_mtime_ns == stamps[0]

    _configure(tmp_path, source, _realizations(width=3 / 18, mesh=18, colors=1))
    build()
    assert pdf.read_bytes() != data
    assert len(_grid(model)["palette"]) == 1
    assert b"Total occupied stitches: 4" in pdf.read_bytes()


def test_palette_pdf_handles_thread_codes_and_rejects_invalid_grid(tmp_path: Path) -> None:
    from lowkey_artifact_builder.model.models.needlepoint.stages.palette import palette_pdf

    source = _image(tmp_path, (2, 1), [(0, 0, 0, 255), (0, 0, 0, 0)])
    palette = tmp_path / "palette.json"
    document = json.loads(_palette_json())
    document["brand"] = "Example & Co."
    document["colors"][0]["name"] = "Black <dark>"
    palette.write_text(json.dumps(document), encoding="utf-8")
    _configure(tmp_path, source, _realizations(width=2.0, needlepoint_palette="palette.json"))
    execute_artifact_build(
        ARTIFACT, realization=REALIZATION, product="palette", project_root=tmp_path
    )
    model = _model_dir(tmp_path)
    pdf = (model / "70-palette" / "palette.pdf").read_bytes()
    assert b"Example & Co." in pdf
    # ReportLab may split escaped markup into adjacent text-show operands.
    # This fixture uses simple PDF literals, so concatenate their visible text.
    text = b"".join(re.findall(rb"\(([^()]*)\)\s+Tj\b", pdf))
    assert b"001 / Black <dark>" in text
    assert b"#000000" in pdf
    grid = _grid(model)
    grid["palette"][0]["count"] += 1
    with pytest.raises(ValueError, match="palette.*count"):
        palette_pdf(grid, ARTIFACT)


def test_palette_pdf_paginates_large_palettes(tmp_path: Path) -> None:
    colors = [(index * 5, index * 3, index, 255) for index in range(48)]
    source = _image(tmp_path, (48, 1), colors)
    _configure(tmp_path, source, _realizations(width=48.0, colors=48))
    execute_artifact_build(
        ARTIFACT, realization=REALIZATION, product="palette", project_root=tmp_path
    )
    model = _model_dir(tmp_path)
    grid = _grid(model)
    assert len(grid["palette"]) == 48
    data = (model / "70-palette" / "palette.pdf").read_bytes()
    assert len(re.findall(rb"/Type\s*/Page\b", data)) >= 2
    for entry in grid["palette"]:
        assert f"#{entry['rgb']}".encode() in data
