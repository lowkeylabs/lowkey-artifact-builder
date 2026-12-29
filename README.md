# lowkey-artifact-builder

**Reproducible manufacturing Products from reusable artwork.**

lowkey-artifact-builder (LAB) is a model-driven digital fabrication tool
developed by [lowkeylabs](https://lowkeylabs.com). It turns customer artwork
and authored configuration into independently buildable manufacturing
Products for laser fabrication, 3D printing, and counted-stitch design.

The goal is to move from an idea or incoming image to a correct, reusable
manufacturing Product with as few manual steps as possible. LAB preserves
source material, registers geometry, manages dependencies, and rebuilds
only what has changed. It complements manufacturing applications rather
than replacing their equipment control or material calibration.

## Capabilities

| Model | Purpose | Products |
| --- | --- | --- |
| [ARTWORK](src/lowkey_artifact_builder/model/models/artwork/DEFINITION.md) | Interpret, register and prepare vector, raster or bounded hybrid artwork; create applicable charms and earrings | SVG; applicable 3MF |
| [SHAPE](src/lowkey_artifact_builder/model/models/shape/DEFINITION.md) | Adapt registered artwork to stock geometry, including coasters, ornaments, rectangular business cards, name tags and circular coin blanks | SVG; applicable 3MF |
| [COIN](src/lowkey_artifact_builder/model/models/coin/DEFINITION.md) | Compose two-sided physical coins from independently selected faces | 3MF |
| [NEEDLEPOINT](src/lowkey_artifact_builder/model/models/needlepoint/DEFINITION.md) | Convert registered artwork into a counted-stitch grid with controlled color reduction, optional thread mapping and quality diagnostics | Exact PNG, OXS chart, sharing PNG, palette PDF; quality report |

The SHAPE Model includes physical sizing and placement, occupied-envelope
fitting, bounded clipping, planar precedence, reusable decorations,
contact/vCard data, QR codes, ordered contact fields, per-field typography,
matched-height artwork/contact layouts and independent alignment. Name tags
support a protected preferred-name band.

The application-level `artifact xs` command assembles selected current
canonical SVG Products into a native multi-canvas xTool Studio project for
M2 or X1. This preserves supported vector and raster representations
without requiring 3MF generation. Machine settings and manufacturing
operations must be selected and verified in xTool Studio.

Not every Variant supports every Product. Request an applicable format;
consult the Model definitions for exact requirements and boundaries.

## Install

Requirements: Git, Python 3.14 or later, and [uv](https://docs.astral.sh/uv/).
In a development checkout:

```sh
git clone https://github.com/lowkeylabs/lowkey-artifact-builder.git
cd lowkey-artifact-builder
uv sync
source .venv/bin/activate
artifact --help
```

See [SETUP.md](SETUP.md) for environment setup and development checks.
Keep manufacturing data outside the source-code checkout.

## Start a manufacturing Library

With the environment active, create a private workspace and initialize it:

```sh
mkdir -p ~/manufacturing/lab-library
cd ~/manufacturing/lab-library
artifact init
```

Place a PNG or SVG source in this directory, for example
`design.svg`, then run:

```sh
artifact create --artifact-id design --source design.svg
artifact build design --realization shape_coaster --product svg
```

The original file is retained, and the Artifact owns original and working
copies, its `artifact.toml`, and its generated Products. Open the published
`design/shape_coaster.svg` in the desired manufacturing application.

You can also work directly inside the Artifact:

```sh
cd design
artifact show
artifact build --realization shape_coaster --product svg
```

For a compatible SVG Product, assemble an editable xTool Studio project:

```sh
artifact xs --device x1 --output coaster.xs Front=shape_coaster
```

From the Library root, use explicit Artifact and Realization identities,
for example `Front=design:shape_coaster`. Multiple selections create
multiple named canvases. Verify geometry, machine, material, operations,
and settings before manufacturing. The XS file is not a calibrated job.

## How LAB works

- A **Library** is an explicitly initialized workspace that contains
  Artifact directories. LAB also supports standalone Artifacts.
- An **Artifact** owns source material, configuration, published Products,
  and generated Stage state. Recognized legacy Library layouts remain
  supported; explicit migration copies to a new flat Library.
- A **Model** owns a manufacturing transformation and its declared Stages,
  dependencies and Products.
- A **Variant** is a Model-scoped reusable configuration pattern.
- A **Realization** is a named, independently configured application of a
  Variant within an Artifact.
- A **Product** is a declared output of a Stage; applicable published
  Products can be selected independently. Logical dependency references
  connect Realizations without manual intermediate-file transfer.

A typical flat Library after intake and an SVG build has this structure
(some paths are illustrative):

```text
lab-library/
  .artifact-library.toml
  design/
    originals/
      design.svg
    artifact.toml
    shape_coaster.svg
    artwork/
      ...
    shape/
      ...
```

The Artifact also owns its canonical working source. Generated Stage state
is organized beneath each Model and Realization; an SVG-only request does
not run unrelated extrusion or packaging Stages.

### Configure a Realization

Edit the Artifact's `artifact.toml` or use `artifact config`. Explicit,
sparse configuration overrides the defaults; inactive parameter references
in newly created configurations are there for discovery.

For example, on a source-backed business-card Artifact, the following
Realization settings order the contact fields and independently center a
22 mm tall maker's mark and the contact column:

```toml
[realizations.card_front]
variant = "shape.business_card"

[realizations.card_front.parameters]
shape_field_layout = "contact"
shape_field_order = ["identity", "title", "organization", "mobile", "email", "website"]
shape_field_font_family = "Arial"
shape_field_font_size = 3.2
shape_field_min_font_size = 2.0
shape_field_margin = 2.5
shape_field_gap = 5.0
shape_field_artwork_fit = "independent"
shape_field_vertical_align = "middle"
shape_artwork_height = 22.0
shape_artwork_scale = 1.0
shape_artwork_horizontal_align = "left"
shape_artwork_vertical_align = "middle"
shape_artwork_offset_x = 2.5
shape_qr_mode = "custom"
shape_qr_payload = ""
```

Supply the actual contact data through shared or Realization-scoped fields,
or import a vCard. Build from the Artifact directory:

```sh
artifact config --realization=card_front --vcard=/path/contact.vcf
artifact build --realization=card_front --product=svg
```

For name tags with matching occupied Artwork and contact height use
`shape_field_artwork_fit = "matched-height"` and the matching policy in
the [SHAPE definition](src/lowkey_artifact_builder/model/models/shape/DEFINITION.md).
Matched mode uses Artwork anchors for the pair, default contact anchors,
and zero Artwork offsets. The configured dimensions, text minima and
stock geometry must permit a fit.

NEEDLEPOINT is opt-in through an explicitly configured Realization with
a bound registered ARTWORK producer. See the CLI guide for a complete
configuration and independent PNG, OXS, preview, palette and diagnostic
build commands.

## Command reference

| Command | Purpose |
| --- | --- |
| `artifact init` | Establish a flat Library |
| `artifact create` | Register source artwork or create a source-less Artifact |
| `artifact show` | Inspect Artifacts and Realizations |
| `artifact config` | Inspect or change configuration, including vCard import |
| `artifact colors` | Inspect and configure applicable colors |
| `artifact build` | Incrementally build applicable selected Products |
| `artifact xs` | Assemble selected canonical SVG Products into an XS project |
| `artifact clean` | Remove selected owned generated state |
| `artifact migrate` | Explicit copy-first migration of legacy Libraries |

Bare BUILD at a Library root reports status; use `--build-all` to
explicitly build all effective Realizations. Focused Artifact commands
implicitly select that Artifact. See the
[CLI guide](src/lowkey_artifact_builder/cli/README.md) for command
contracts, selectors, workflow examples and migration instructions.

## Documentation

- [Architecture](ARCHITECTURE.md): permanent system terminology, ownership,
  dependency and Product contracts.
- [Model definitions](src/lowkey_artifact_builder/model/models/): normative
  Model-specific behavior; the table above links to each definition.
- [CLI guide](src/lowkey_artifact_builder/cli/README.md): operating
  instructions, configuration examples and manufacturing handoff.
- [Setup](SETUP.md) and [Contributing](CONTRIBUTING.md): development workflow.
- [Change plan](CHANGEPLAN.md): current verification and implementation
  status, including outstanding acceptance checks.
- [Future](FUTURE.md): deferred and speculative capabilities, not current
  requirements.
- [New-thread workflow](prompts/NEW_THREAD.md) and
  [test-driven development](prompts/TEST_DRIVEN_DEVELOPMENT.md): project
  collaboration and RED/GREEN practices.

## Development and status

LAB is an alpha-stage project under active development. Use the architecture
and Model definitions as the durable specifications. Run local validation
before committing changes:

```sh
uv sync
uv run pytest -m "not slow"
uv run pytest
uv run pyright
uv run ruff check
```

Phase 13 contact presentation, exact physical Artwork placement, and
independent contact block alignment are implemented. See CHANGEPLAN for
the reported verification evidence and remaining physical/interoperability
checks. Passing automated tests is not a substitute for stock-specific
manufacturing acceptance.

## License and citation

LAB is open source under the [Apache License 2.0](LICENSE).
See [NOTICE](NOTICE), [COPYRIGHT](COPYRIGHT) and
[COMMERCIAL.md](COMMERCIAL.md) for related information and
[CITATION.cff](CITATION.cff) for citation metadata.

Developed by [lowkeylabs LLC](https://lowkeylabs.com).
