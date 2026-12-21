# lowkey-artifact-builder

`lowkey-artifact-builder` is a dependency-driven build system for turning source artwork into reusable, reproducible planar and multicolor 2.5D manufacturing Products. Register customer artwork once and reuse it for coasters, ornaments, plaques, charms, earrings, and other manufactured objects without changing the original source.

The project is developed by **lowkeylabs** and distributed under the Apache License, Version 2.0.

## Status and capabilities

The project is under active development. Three Models provide the current manufacturing capabilities:

| Model | Responsibility | Manufacturing Products |
| --- | --- | --- |
| ARTWORK | Source preservation, registered raster or color-separated vector artwork, standalone charms and earrings | SVG, applicable 3MF |
| SHAPE | Parameterized structural geometry, labels, ridges, attachments and incorporated Artwork | SVG, applicable 3MF |
| COIN | Two complete packaged Shape faces | 3MF |

Representative SVGs have been imported into xTool Studio and representative 3MFs inspected and sliced in PrusaSlicer. External manufacturing applications own machine settings, operation assignment, material selection and slicing. Product generation does not replace manufacturing acceptance.

See [CHANGEPLAN.md](CHANGEPLAN.md) for remaining work and [FUTURE.md](FUTURE.md) for deferred ideas. Proposed capabilities are not necessarily implemented.

## Typical workflow

### Flat Library and standalone Artifacts

LAB uses flat, explicitly initialized Artifact Libraries
and standalone Artifacts with identical internal layouts. Each Artifact owns
its original artwork, working source, annotated configuration and Products.
Keep private manufacturing Libraries separate from the LAB source repository
and public Studio notebook. Within a new Library directory, for example:

```bash
artifact init
artifact create --source=surfer.svg --artifact-id=leonard-surfer
cd leonard-surfer
# Edit artifact.toml beside artifact.svg and originals/
artifact build --realization=shape_coaster --product=svg
```

Flat intake copies the selected bytes and preserves the filename, leaving the
input file intact. Explicitly confirmed standalone CREATE works without a
Library. Context-aware BUILD, SHOW, CONFIG, COLORS and CLEAN operate
directly from an Artifact folder. On Windows or WSL, the following workflow
opens a native file dialog in the Windows Downloads folder (use
`--source=pictures` for Pictures). It requires Windows PowerShell
(`pwsh.exe` or `powershell.exe`), and `wslpath` on WSL. CREATE includes an
inactive Model parameter reference by default in newly initialized Artifacts;
use `--no-annotate` to omit it:

```bash
mkdir leonard-coasters
cd leonard-coasters
artifact init
artifact create --source=downloads --artifact-id=leonard-surfer
cd leonard-surfer
artifact build --realization=shape_coaster --product=svg
```

Edit `artifact.toml` before BUILD when customization is needed. Copy selected
reference assignments into the appropriate configuration scope, replacing
`None` with a valid value rather than activating every default. The reference
shows Model defaults, which can differ from Variant defaults. In a directory
that is not a Library or Artifact, CREATE with a source may instead initialize
a standalone Artifact after explicit confirmation.

### Migrating a legacy Library

Existing legacy Libraries can be previewed and explicitly copied to a new
flat Library from their root:

```bash
artifact migrate --destination=../my-flat-library
artifact migrate --destination=../my-flat-library --apply
```

The source Library is retained unchanged. The destination must be new.
Copied Products have no transferable completion evidence and must be rebuilt
before manufacturing.

### Existing legacy Libraries

An existing recognized legacy manufacturing Library remains supported. Keep
manufacturing Libraries separate from the LAB source repository and public
Studio notebook. Place customer artwork in the legacy Library and register it:

```bash
artifact create --source smith-dog.png
```

Alternatively, assign a specific Artifact ID:

```bash
artifact create --artifact-id smith-dog --source dog.png
```

Inspect the Library and build the required Product:

```bash
artifact build
artifact build smith-dog --realization shape_coaster --product svg
artifact build smith-dog --realization shape_coaster --product 3mf
```

The two Product requests are alternatives according to the manufacturing requirement. A Shape using raster Artwork supports planar SVG manufacturing, not implicit vector conversion for 3MF. SVG-only builds do not require unrelated extrusion or packaging.

Use `artifact build --build-all` to bring all effective Realizations up to date. The CLI also provides inspection, configuration, color analysis, and maintenance commands. See the [CLI README](src/lowkey_artifact_builder/cli/README.md) for command contracts and examples, or run `artifact --help`.

## Core concepts

- **Artifact:** named source and configuration context; the original source is preserved independently of generated Products. A flat-layout Artifact is an independently usable directory.
- **Artifact Library:** optional explicitly initialized flat collection of Artifacts; not a business/customer hierarchy or publication repository.
- **Model:** reusable manufacturing recipe that owns its Features, parameters, Variants, Stages and Products.
- **Variant:** Model-scoped reusable configuration expressed as sparse overrides over Model defaults.
- **Realization:** application of a Variant to an Artifact, optionally customized; each has independent configuration and Product state. Registered Variants provide canonical Realizations without explicit declarations.
- **Product:** persistent Stage output, such as PNG, SVG, STL, JSON manifest or 3MF, independently addressable and reusable.

[ARCHITECTURE.md](ARCHITECTURE.md) defines these concepts and their permanent contracts.

## Manufacturing workflows

### ARTWORK

ARTWORK supports source-preserving, raster and vector representations. `artwork.raster` registers image pixels without tracing; PNG is preserved and JPEG decoded into PNG. Exterior background removal is opt-in and conservative, not general photographic subject extraction. `artwork.vector` provides registered color-separated geometry and a canonical SVG. Supported native SVG geometry is interpreted without bitmap retracing. `artwork.charm` and `artwork.earrings` provide standalone SVG and 3MF manufacturing geometry with applicable attachments.

Artifact colors are discovered from interpreted source content, independently of physical printer, library and catalog palettes. Physical printer assignments determine the colors of physical manufacturing components, not the source color partitions.

### SHAPE

SHAPE owns structure, physical dimensions, fitting and placement, Base, ridges, loops, holes, Border Labels and structural colors. A Shape can consume explicitly selected registered raster or vector Artwork from the same Artifact or another Artifact.

For example, add the following Realizations to an existing Artifact's configuration to produce a planar coaster using background-removed raster Artwork:

```toml
[realizations.artwork-clean]
variant = "artwork.raster"
artwork_processing = "remove-background"

[realizations.coaster-engraved]
variant = "shape.coaster"
shape_size = 89.0

[realizations.coaster-engraved.product_dependencies.raster_svg]
artifact = "smith-dog"
realization = "artwork-clean"
```

```bash
artifact build smith-dog --realization coaster-engraved --product svg
```

The selected producer is built automatically when required. No manual transfer of intermediate Products is necessary. Existing canonical default-vector dependencies remain supported as documented in the CLI and Model specifications.

### COIN

COIN consumes two complete packaged Shape Products, from the same or different Artifacts or Realizations. It preserves geometry and resolved physical colors, gives components `faceA-` and `faceB-` identities, and positions the faces on opposite sides of a common mating plane. Face B must use inlaid dimensionalization; relative orientation may be `aligned` or `inverted`.

## Dependency-driven builds and configuration

The requested Product determines the minimum dependency closure. Current upstream Products are reused; stale or missing prerequisites are realized automatically. Changes to selected producer inputs participate in dependent Product freshness without unnecessarily invalidating unrelated Realizations.

Use sparse Artifact and Realization configuration rather than duplicating Model defaults. For example:

```bash
artifact config smith-dog --realization shape_ornament --parameters shape_size=110
artifact build smith-dog --realization shape_ornament --product 3mf
```

Reusable catalog configurations belong in Variants; independent applications of those configurations belong in Realizations. The architecture and Model definitions govern configuration precedence, dependency selection, registration and Product identity.

## Development

See [SETUP.md](SETUP.md) for environment setup and [CONTRIBUTING.md](CONTRIBUTING.md) for contribution practices.

```bash
git clone https://github.com/lowkeylabs/lowkey-artifact-builder.git
cd lowkey-artifact-builder
uv sync
source .venv/bin/activate
pre-commit install
```

Development is specification-led and test-driven. The AI-assisted workflow is operator-managed: the assistant inspects GitHub HEAD and supplies scoped repository-relative changes; the operator installs changes, runs RED, GREEN and VERIFY locally, performs manufacturing acceptance, and commits accepted work. The assistant does not run project tests, install project dependencies or push changes. See [NEW_THREAD.md](prompts/NEW_THREAD.md) and [TEST_DRIVEN_DEVELOPMENT.md](prompts/TEST_DRIVEN_DEVELOPMENT.md).

## Documentation

| Document | Responsibility |
| --- | --- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Normative system-wide contracts |
| [ARTWORK definition](src/lowkey_artifact_builder/model/models/artwork/DEFINITION.md) | Normative ARTWORK semantics |
| [SHAPE definition](src/lowkey_artifact_builder/model/models/shape/DEFINITION.md) | Normative SHAPE semantics |
| [COIN definition](src/lowkey_artifact_builder/model/models/coin/DEFINITION.md) | Normative COIN semantics |
| [CLI README](src/lowkey_artifact_builder/cli/README.md) | Normative operator-facing command contracts |
| [prompts/](prompts/) | Development and verification methodology |
| [CHANGEPLAN.md](CHANGEPLAN.md) | Remaining actionable implementation work |
| [FUTURE.md](FUTURE.md) | Deferred capabilities and unresolved design intent |

HEAD establishes implemented behavior; tests provide evidence of conformance, not an independent normative specification. Resolve discrepancies explicitly before changing behavior.

## Website

Website source is maintained under `site-src/`; generated GitHub Pages content is under `docs/`. Generated site content is not authoritative for architecture or Model semantics.

## Contributing

Contributions are welcome. Review [CONTRIBUTING.md](CONTRIBUTING.md), the architecture, and applicable Model definitions before submitting changes.

## License and citation

Licensed under Apache License, Version 2.0. See [LICENSE](LICENSE), [NOTICE](NOTICE), [COPYRIGHT](COPYRIGHT), and [COMMERCIAL.md](COMMERCIAL.md) for applicable commercial licensing information. Citation metadata is in [CITATION.cff](CITATION.cff).
