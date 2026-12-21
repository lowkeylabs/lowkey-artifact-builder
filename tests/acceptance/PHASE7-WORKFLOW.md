# Phase 7.0.7 — Operator acceptance

**Closed 2026-12-21.** At HEAD `ec713c1`, the operator reported all slow
and non-slow tests, Pyright and Ruff passing, successful manual use of LAB for
ornaments and coasters, and explicitly approved Phase 7.0 closeout. Individual
native-dialog and slicer checklist observations were not separately reported.
The checklist below remains available for regression and troubleshooting; it is
not open Phase 7.0 work.

Baseline: HEAD `a9a1571`, Phase 7.0.6 verified by the operator
(2,936 non-slow tests, Pyright and Ruff green). The verification slice
introduced no new production behavior. The focused acceptance cases execute
the real manufacturing pipeline. They are marked slow and deliberately
excluded from `make test-fast`.

## Automated checks

From the LAB repository root:

```bash
uv run pytest tests/acceptance/test_phase7_artifact_workflow.py -v
make test-fast
uv run pyright
uv run ruff check src tests
```

The focused suite collects eight cases:

- Four combinations of SVG/PNG source and flat Library/standalone
  context: CREATE, default SVG BUILD, focused reuse, scoped CLEAN.
  Source-only active TOML, same canonical and published SVG, physical
  89 mm dimensions, actual vector artwork, no unrelated physical stages.
  One representative rebuild also checks producer reuse.
- Explicit source-preserving raster SVG with authored outer and inner
  ridges and independent top and bottom label glyph geometry; decoded RGBA
  pixels survive, and no vector or physical production is performed.
- Migration of a built legacy coaster alongside a registered but
  unmaterialized Artifact: preview, copy, invalidate completion evidence,
  rebuild and reuse in the destination; legacy Library unchanged.
- An explicit, source-backed standalone Shape 3MF request.
- A focused, cross-Artifact COIN build with two source-less Shape faces;
  dependencies execute automatically, identity is retained and repeat
  BUILD reuses canonical work.

These tests supplement, rather than replace, the existing legacy and
Model-level acceptance suites. If a failure indicates a production defect,
capture the complete traceback and relevant diagnostic; do not weaken the
assertions simply to clear verification.

## Native dialog and manual manufacturing checks

Use disposable private data, outside the LAB repository, existing
customer Libraries and public Studio notebook. The native Windows PowerShell
dialog and WSL path conversion require the real operator environment.

### 1. Library intake with real artwork

From the LAB repository root, create a private temporary working Library:

```bash
repo="$PWD"
scratch="$(mktemp -d)"
mkdir "$scratch/library"
cd "$scratch/library"
artifact init
artifact create --source=downloads --artifact-id=demo
```

Choose a supported PNG or SVG. Verify:

- [ ] Downloads opens in the Windows file dialog; the selected file remains
      in its external location.
- [ ] `demo/originals/` holds the selected original by its exact filename,
      `demo/artifact.svg` or `demo/artifact.png` is the editable copy, and
      `demo/artifact.toml` already contains an inactive reference.
- [ ] There is no Library-level `originals/` or `artifacts/` directory.

Run the Pictures selector and cancel without selecting a file:

```bash
artifact create --source=pictures --artifact-id=cancel-demo
```

- [ ] Pictures opens; cancel returns a diagnostic without creating
      `cancel-demo/` or modifying existing Artifacts.
- [ ] Optionally repeat with an actual selected PNG or SVG from Pictures
      and confirm the same ownership rules.

### 2. Ordinary coaster workflow

```bash
artifact build demo --realization=shape_coaster
cd demo
artifact build --realization=shape_coaster
artifact show --realization=shape_coaster
```

- [ ] First build publishes `demo/shape_coaster.svg`; second build
      reports current `shape_coaster.svg`. No 3MF is produced.
- [ ] Import the SVG in xTool Studio. Verify 89 mm outside dimensions,
      centered and correctly registered Artwork, usable independent
      components, and no unwanted opaque base covering the Artwork.

Edit `artifact.toml` to add the following active Realization table **outside**
the generated reference (do not activate all commented defaults):

```toml
[realizations.shape_coaster]
variant = "shape.coaster"
shape_outer_ridge_width = 2.0
shape_inner_ridge_width = 0.5
shape_border_label_max_glyph_height = 4.0
shape_border_label_font_family = "DejaVu Sans"
shape_top_border_label_text = "RICHMOND"
shape_bottom_border_label_text = "VIRGINIA"
```

```bash
artifact build --realization=shape_coaster --product=svg
```

- [ ] Re-import the modified SVG. Verify outer/inner ridges, both readable
      labels, no clipping or obscured Artwork, and correct dimensions.
      Check that paths remain usable for the intended manufacturing
      operations. xTool Studio owns assignment of material and laser settings.
- [ ] Annotation remains informational; configuration overrides survive
      `artifact config --annotate`.

### 3. Orphan Artifact and physical manufacturing

Use the existing known-good acceptance artwork for a standalone Artifact:

```bash
mkdir "$scratch/standalone"
cd "$scratch/standalone"
artifact create --source="$repo/tests/assets/nydeli-clean.png"
# Confirm standalone initialization when prompted.
artifact build --realization=shape_coaster
artifact build --realization=shape_coaster --product=3mf
```

- [ ] Standalone confirmation does not establish a Library or nested Artifact.
- [ ] Products appear directly beside `artifact.toml`. The explicit
      3MF request produces a usable 3MF without affecting other folders.
- [ ] Inspect the 3MF in the slicer: dimensions, component identity, colors,
      and appropriate physical placement. Verify slicing without relying
      only on a successful ZIP/mesh parse.

The generated COIN case in the automated tests also verifies two
physical faces. If a slicer check of the COIN is needed, retain the
test outputs locally with a **fresh** dedicated pytest base directory
(do not point pytest at an existing folder containing customer data):

```bash
cd "$repo"
acceptance_tmp="$(mktemp -d)"
uv run pytest tests/acceptance/test_phase7_artifact_workflow.py \
  -k flat_coin --basetemp="$acceptance_tmp" -v
find "$acceptance_tmp" -name coin_default.3mf
```

- [ ] Inspect the COIN's two faces, orientation and mating plane in the slicer.

### 4. Cleanup and migration

Within the disposable standalone Artifact:

```bash
cd "$scratch/standalone"
artifact clean --realization=shape_coaster
artifact build --realization=shape_coaster
```

- [ ] CLEAN preserves the original, working source, authored configuration
      and unrelated files while removing the selected realization's generated
      state. Rebuild publishes SVG without generating a new 3MF.

Automated migration uses a disposable representative legacy Library.
For manual migration of real existing Libraries, use a private recovery
copy, a new empty destination path and preview first. Do not delete the
legacy Library after migration merely because Products were copied;
rebuild and inspect them first.

## Completion

Phase 7.0 is accepted and removed from CHANGEPLAN. Retain these tests and
manual scenarios as regression coverage. For future workflow changes, record
focused and applicable regression results, quality checks and relevant actual
manufacturing observations. Investigate newly observed regressions in their
own coherent change slice.
