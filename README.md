# lowkey-artifact-builder

`lowkey-artifact-builder` is a dependency-driven build system for turning source artwork into reproducible planar and multicolor 2.5D manufacturing Products.

A customer image can be registered as reusable Artwork and incorporated into multiple manufacturing Realizations, including standalone artwork, charms, earrings, ornaments, coasters, plaques, and other Shape variants. Complete packaged Shapes can also be combined into a two-sided Coin.

Independent Realizations permit the same source artwork to be interpreted differently for different manufacturing requirements without modifying the original source.

Conceptually:

```text
customer artwork
       │
       ▼
    ARTWORK
       │
       ├── registered raster ──> canonical SVG
       │          │
       │          └───────────────┐
       │                          ▼
       └── registered vector ──> SHAPE ──> SVG
                  │               │
                  │               └──────> 3MF
                  │                          │
                  ├── canonical SVG          ▼
                  ├── charm / earring SVG   COIN
                  └── charm / earring 3MF    │
                                             ▼
                                            3MF
```

ARTWORK and SHAPE manufacturing Products are independently useful:

- **SVG** supports compatible planar manufacturing workflows, including laser engraving and cutting.
- **3MF** supports additive manufacturing and other compatible three-dimensional manufacturing workflows.

Raster Artwork can preserve the source image or optionally remove a distinguishable exterior background. Vector Artwork provides registered, color-separated geometry suitable for planar and physical manufacturing.

External manufacturing applications own machine and material settings. The build system produces reusable manufacturing geometry rather than machine-specific processing instructions.

The system is designed so that reusable upstream work does not need to be repeated merely because the same Artwork is used in another manufactured object or configuration.

The project is developed by **lowkeylabs** and distributed under the Apache License, Version 2.0.

---

## Status

`lowkey-artifact-builder` is under active development.

The current implementation supports three primary Models:

- **Artwork** — preserves source artwork, registers raster artwork, optionally removes exterior raster backgrounds, and produces registered color-separated vector geometry and standalone manufacturing Products;
- **Shape** — constructs parameterized manufacturing geometry and can incorporate explicitly selected registered raster or vector Artwork;
- **Coin** — composes two complete packaged Shapes into one two-sided physical manufacturing Product.

ARTWORK and SHAPE support independently selectable SVG and 3MF Products where applicable to the selected Realization. COIN produces packaged 3MF Products.

Representative SVG Products have been successfully imported into xTool Studio. Representative 3MF Products have been successfully imported, inspected, and sliced in PrusaSlicer.

The command-line interface and manufacturing workflow continue to evolve as the project develops.

See [`CHANGEPLAN.md`](CHANGEPLAN.md) for the current implementation plan.

---

## Typical Workflow

The intended workflow minimizes per-Artifact configuration, operator intervention, and unnecessary computation.

For routine production, customer artwork files are placed in the project root:

```text
smith-dog.png
jones-cat.png
lee-house.svg
```

Create Artifacts from the intake files:

```bash
artifact create
```

Check the current build state:

```bash
artifact build
```

Bring stale or missing Realizations up to date:

```bash
artifact build --build-all
```

A particular manufacturing Product can also be requested directly.

For example, build a coaster for a compatible planar manufacturing application:

```bash
artifact build smith-dog \
    --realization shape_coaster \
    --product svg
```

Or build the corresponding physical manufacturing Product:

```bash
artifact build smith-dog \
    --realization shape_coaster \
    --product 3mf
```

The requested Product determines the required dependency closure. An SVG request does not require unrelated physical extrusion or 3MF packaging.

Ordinary packaged 3MF Products expose independently printable component identity together with the resolved physical printing color, making normal build output ready for slicing and printing.

A Product must be applicable to its selected Realization. For example, a Shape incorporating registered raster Artwork can produce an SVG without implicitly converting that Artwork into vector geometry for 3MF manufacturing.

When a particular Artifact requires customization, configure only the Realization that differs from its Model-owned Variant:

```bash
artifact config smith-dog \
    --realization shape_ornament \
    --parameters shape_size=110
```

Then build the desired Product:

```bash
artifact build smith-dog \
    --realization shape_ornament \
    --product 3mf
```

The CLI also provides inspection, maintenance, color-analysis, and recoloring operations as the workflow requires them.

See
[`src/lowkey_artifact_builder/cli/README.md`](src/lowkey_artifact_builder/cli/README.md)
for the operator workflow, command responsibilities, Product selection, and common CLI workflows.

Run:

```bash
artifact --help
```

for the command surface available in the installed version.

---

## Core Concepts

Only a small amount of architectural vocabulary is necessary for ordinary use.

### Artifact

An **Artifact** is a named source and configuration context.

For example:

```text
smith-dog
jones-cat
family-2026
```

An Artifact commonly begins with source artwork and may participate in multiple manufacturing Realizations.

The original source remains preserved independently of generated Products.

### Model

A **Model** defines a reusable manufacturing recipe.

The current primary Models are:

```text
artwork
shape
coin
```

Models own their parameters, Features, Variants, Stages, Products, and manufacturing semantics.

### Variant

A **Variant** is a Model-owned reusable configuration.

Examples include:

```text
artwork.default
artwork.raster
artwork.vector
artwork.charm
artwork.earrings
shape.default
shape.coaster
shape.ornament
coin.default
```

Variants provide shared configuration that can be applied consistently across many Artifacts.

### Realization

A **Realization** is the application of a Variant to an Artifact, optionally with Artifact-specific customization.

For example:

```text
Artifact:       smith-dog
Variant:        shape.ornament
Realization:    shape_ornament
```

Realizations are the normal Artifact-scoped execution coordinate used by the CLI.

Every registered Model Variant provides a corresponding canonical Realization without requiring the Realization to be declared explicitly in `artifact.toml`.

Additional named Realizations permit different manufacturing interpretations or configurations of the same Artifact.

For example, one Artifact may have independent Realizations for:

- source-preserving raster Artwork;
- raster Artwork with its exterior background removed;
- registered vector Artwork;
- a laser-engraved coaster;
- a multicolor printed ornament; and
- a standalone charm.

Each Realization retains independent configuration, generated Products, and manufacturing state.

### Product

A **Product** is a persistent output produced by a build Stage.

Products may include:

```text
PNG
SVG
STL
JSON manifests
3MF
```

Products can be consumed by later Stages, other Realizations, other Models, or future builds.

A Product may be independently useful for manufacturing, inspection, sharing, or further composition.

A 3MF is therefore one possible manufacturing Product rather than a privileged architectural "final product."

For the complete terminology, relationships, contracts, and invariants, see [`ARCHITECTURE.md`](ARCHITECTURE.md).

---

## Models

### Artwork

The `artwork` Model interprets source artwork and produces reusable registered Products.

Artwork supports three representations:

- **Source** — preserves source artwork without intentional image-processing transformations.
- **Raster** — registers image pixels without vector tracing or color separation.
- **Vector** — produces registered, color-separated vector geometry using the established source-dependent interpretation workflow.

Independent Artwork Realizations may use different representations and processing strategies while sharing the same original Artifact source.

#### Raster Artwork

The `artwork.raster` Variant registers raster Artwork and provides a canonical SVG containing the registered PNG.

The default raster processing strategy preserves image content. PNG content remains unchanged, while JPEG is decoded into PNG.

Optional exterior background removal is available through an explicitly configured processing strategy:

```toml
[realizations.artwork-clean]
variant = "artwork.raster"
artwork_processing = "remove-background"
```

This strategy conservatively removes distinguishable exterior backgrounds while preserving meaningful foreground, enclosed matching-color regions, and image registration.

The original source and unrelated Realizations remain unchanged.

Exterior background removal is intended for identifiable exterior backgrounds rather than general photographic subject extraction.

#### Vector Artwork

The `artwork.vector` Variant provides registered, color-separated vector geometry and a canonical SVG.

For vector manufacturing, Artwork separates:

- interpretation of the source image;
- discovery of the colors represented by that image;
- assignment of physical filament colors to those discovered colors;
- registered raster and vector geometry; and
- optional physical dimensionalization.

The colors discovered in source Artwork are **Artifact colors**. They are measured from the interpreted source rather than quantized to the colors currently available to the printer.

Artwork can compare those Artifact colors with three physical color scopes:

```text
printer colors
library colors
color catalog
```

The current printer assignment defines the physical semantic colors used when manufacturing physical Artwork Products.

#### Standalone Artwork Products

Canonical raster and vector SVG Products preserve registered Artwork without introducing Shape-specific structural geometry.

The `artwork.charm` and `artwork.earrings` Variants provide standalone manufacturing geometry, including applicable attachment Features, through SVG and 3MF Products.

Representative standalone Artwork manufacturing Products include:

| Variant | SVG | 3MF |
| --- | --- | --- |
| `artwork.raster` | Registered raster Artwork | Not applicable |
| `artwork.vector` | Registered vector Artwork | Physical Artwork |
| `artwork.charm` | Planar charm geometry | Physical charm |
| `artwork.earrings` | Planar earring geometry | Physical earring |

Registered Artwork remains reusable independently of physical dimensionalization. It can be consumed by another Model without repeating source interpretation or requiring unrelated standalone manufacturing Stages.

The normative Artwork specification is:

[`src/lowkey_artifact_builder/model/models/artwork/DEFINITION.md`](src/lowkey_artifact_builder/model/models/artwork/DEFINITION.md)

### Shape

The `shape` Model constructs manufacturing geometry from parameterized two-dimensional structural geometry.

Shape supports objects such as:

```text
coasters
ornaments
plaques
```

and other primarily 2.5D manufactured forms.

Shape owns physical properties such as:

- structural geometry;
- overall physical size;
- base geometry and thickness;
- optional structural Features such as ridges, loops, holes, and Border Labels;
- structural component partitioning;
- structural printing colors; and
- placement and dimensionalization of incorporated registered Artwork.

Shape can consume explicitly selected registered raster or vector Artwork Products, preserving the selected Artwork's registration, representation, and applicable color semantics.

A Shape SVG combines planar structural geometry and incorporated Artwork without requiring physical extrusion.

A Shape 3MF introduces physical dimensionalization and packages independently identifiable structural and Artwork components.

Raster Artwork is applicable to planar Shape manufacturing. Physical Shape manufacturing requiring incorporated Artwork uses registered vector geometry rather than implicitly converting a selected raster Product.

Structural Shape geometry and incorporated Artwork remain registered through composition.

#### Selecting Artwork

A Shape can select an Artwork producer from the same Artifact or another Artifact through an explicit Product dependency.

For example:

```toml
[realizations.artwork-clean]
variant = "artwork.raster"
artwork_processing = "remove-background"

[realizations.coaster-engraved]
variant = "shape.coaster"

[realizations.coaster-engraved.product_dependencies.raster_svg]
artifact = "smith-dog"
realization = "artwork-clean"
```

Build the configured Shape:

```bash
artifact build smith-dog \
    --realization coaster-engraved \
    --product svg
```

The build system automatically realizes the required upstream Products when they are missing or stale.

The operator does not need to build the Artwork producer separately or manually copy its generated Products.

Existing Shape configurations using the canonical default-vector Artwork dependency remain supported.

The normative Shape specification is:

[`src/lowkey_artifact_builder/model/models/shape/DEFINITION.md`](src/lowkey_artifact_builder/model/models/shape/DEFINITION.md)

### Coin

The `coin` Model constructs a two-sided physical object from exactly two complete packaged Shape Products, called Face A and Face B.

```text
Shape Face A ──┐
               ├──> Coin ──> printable 3MF
Shape Face B ──┘
```

The Faces may come from the same Shape Realization, different Realizations of one Artifact, or different Artifacts. Coin preserves the complete source geometry, independently printable components, and resolved physical colors, while giving components `faceA-` and `faceB-` semantic prefixes.

Coin places the two Faces on opposite sides of their common mating plane. Face B must use inlaid Shape dimensionalization. Relative orientation is configurable as `aligned` (the default) or `inverted`.

Coin consumes packaged Shape Products through ordinary Product dependencies. Requesting a Coin automatically realizes missing or stale Shape dependencies; Coin does not reconstruct or re-dimensionalize its source Shapes.

The normative Coin specification is:

[`src/lowkey_artifact_builder/model/models/coin/DEFINITION.md`](src/lowkey_artifact_builder/model/models/coin/DEFINITION.md)

For configuring the two Face dependencies and building a Coin, see the
[CLI operator guide](src/lowkey_artifact_builder/cli/README.md).

---

## Manufacturing Workflows

The system supports multiple manufacturing workflows from the same customer artwork.

### Planar Manufacturing

SVG Products provide reusable geometry for compatible planar manufacturing applications, including laser engraving and cutting.

Depending on the selected Model and Realization, an SVG may contain:

- embedded registered raster Artwork;
- registered vector Artwork;
- distinguishable structural geometry;
- cutting contours;
- Border Labels; and
- applicable attachment geometry.

SVG Products can be imported into compatible manufacturing applications such as xTool Studio.

The operator remains responsible for assigning appropriate manufacturing operations and machine-specific settings.

### Additive Manufacturing

3MF Products provide physically dimensionalized geometry suitable for compatible additive manufacturing applications.

Depending on the selected Model and Realization, a 3MF may contain independently identifiable components representing:

- Artwork colors;
- Base material;
- structural Fill regions;
- Ridges;
- Border Labels;
- attachment Features; and
- Coin Face components.

Packaged Products retain the resolved physical color semantics of their independently printable components.

3MF Products can be imported into compatible slicing applications such as PrusaSlicer.

### Reusing Customer Artwork

A single Artifact may provide Products for several related manufacturing requirements.

For example:

```text
customer pet artwork
        │
        ├── raster SVG ──────> laser-engraved keepsake
        ├── vector SVG ──────> planar vector engraving
        ├── Shape SVG ───────> personalized coaster
        ├── Shape 3MF ───────> multicolor ornament
        └── Artwork 3MF ─────> standalone charm
```

These Products can share registered upstream Artwork where appropriate while retaining independent Realization configuration and manufacturing state.

The operator selects the representation and Product appropriate to the manufacturing requirement rather than performing unnecessary conversions between manufacturing formats.

### Manufacturing Application Responsibilities

The build system owns reusable manufacturing geometry, Product identity, configuration, dependencies, and freshness.

External manufacturing applications own machine-specific processing decisions, including:

- machine and material selection;
- laser power, speed, frequency, and processing operations;
- printer and filament assignments;
- slicing parameters;
- machine-specific positioning; and
- manufacturing execution.

SVG grouping and component identity do not imply automatic assignment of laser processing operations.

Successful Product generation does not eliminate the need to verify manufacturing suitability in the destination application.

---

## Dependency-Driven Builds

`lowkey-artifact-builder` is a dependency-driven build system rather than a fixed sequential pipeline.

Conceptually:

```text
requested Product
       │
       ▼
dependency planning
       │
       ▼
required Products
       │
       ▼
required Stages
       │
       ▼
current manufacturing state
```

Dependencies determine what must execute.

Successfully generated Products are persistent manufacturing assets and can be reused when still current.

The planner therefore builds the dependency closure necessary for the requested work rather than assuming that every Stage of every Model must run.

This permits registered Artwork, for example, to be reused by a Shape without requiring standalone Artwork extrusion or packaging. It also permits Coin to reuse complete packaged Shape Products from independent Realizations.

### Product Dependencies

Products may be consumed within the originating Realization or through dependencies on other Realizations.

Explicit Product dependencies identify the selected producer Artifact and Realization.

For example:

```text
Artifact: smith-dog

    artwork-clean
          │
          ├── coaster-engraved
          └── plaque-engraved

    artwork-vector
          │
          ├── coaster-printed
          └── ornament-printed
```

The consuming Model defines the required Product contract. The producer Realization supplies the selected Product.

The operator does not need to manually transfer intermediate files between Models or Realizations.

### Freshness and Reuse

Generated Products remain reusable while their effective inputs remain current.

Changes affecting a selected producer participate in the freshness evaluation of dependent Products.

Independent Realizations retain independent Product namespaces and manufacturing state. Changing one Realization does not unnecessarily invalidate unrelated Realizations.

The complete build-system architecture is documented in
[`ARCHITECTURE.md`](ARCHITECTURE.md).

---

## Configuration

Configuration is layered so that common behavior can be defined once and Artifact-specific configuration can remain sparse.

Conceptually:

```text
system configuration
        ↓
Model defaults
        ↓
Variant overrides
        ↓
workspace configuration
        ↓
Artifact customization
        ↓
Realization customization
        ↓
effective configuration
```

Model defaults define ordinary Model behavior.

Variants contain reusable overrides rather than complete duplicated configurations.

Artifact and Realization configuration should therefore normally contain only values that actually differ for that Artifact.

A newly created Artifact can use canonical Realizations without explicitly declaring them in `artifact.toml`.

Additional named Realizations provide independent customization when the same Artifact participates in multiple manufacturing requirements.

For example:

```toml
[realizations.coaster-printed]
variant = "shape.coaster"
shape_size = 89.0

[realizations.ornament-printed]
variant = "shape.ornament"
shape_size = 75.0
```

Both Realizations reuse the applicable Model-owned Variant configuration while overriding only the required parameters.

For complete configuration semantics and precedence rules, see
[`ARCHITECTURE.md`](ARCHITECTURE.md) and the applicable Model
`DEFINITION.md`.

---

## Color Workflow

Artwork distinguishes between the colors discovered in source artwork and the physical filament colors available to manufacture it.

The three physical availability scopes are:

```text
printer
    colors currently available to the printer

library
    colors physically available in the filament library

catalog
    known physical filament colors
```

Artwork determines globally optimized one-to-one assignments between its Artifact colors and the applicable physical palette.

Printer assignments define the physical semantic colors used by the current Artwork manufacturing Realization.

Library and catalog assignments permit comparison with alternative palettes without changing the current manufacturing configuration.

Canonical Artwork SVG Products preserve the applicable registered Artwork colors without requiring physical printer-color assignment.

Shape structural components have their own Model-owned semantic printing colors. Incorporated Artwork retains the color semantics supplied by Artwork.

Packaged 3MF Products preserve these semantic printing-color identities so independently printable components can be identified by both component identity and intended physical color.

Coin preserves the resolved physical colors of its packaged Shape Faces without reassigning them during composition.

Detailed color-assignment and preservation semantics are defined by the applicable Artwork, Shape, and Coin Model definitions.

---

## Project Structure

The principal repository areas are:

```text
lowkey-artifact-builder/
├── ARCHITECTURE.md
├── CHANGEPLAN.md
├── CONTRIBUTING.md
├── FUTURE.md
├── README.md
├── SETUP.md
├── prompts/
├── src/
│   └── lowkey_artifact_builder/
│       ├── cli/
│       ├── config/
│       ├── engine/
│       └── model/
│           └── models/
│               ├── artwork/
│               │   └── DEFINITION.md
│               ├── shape/
│               │   └── DEFINITION.md
│               └── coin/
│                   └── DEFINITION.md
├── tests/
├── site-src/
└── docs/
```

The generic engine is intended to remain Model-independent.

Model-specific manufacturing policy belongs to the applicable Model package, while reusable Model-independent mechanics may be implemented as shared operations or infrastructure.

---

## Development

Development setup is documented in:

[`SETUP.md`](SETUP.md)

For a new checkout, the basic development setup is:

```bash
git clone https://github.com/lowkeylabs/lowkey-artifact-builder.git
cd lowkey-artifact-builder

uv sync
source .venv/bin/activate
pre-commit install

make check
```

The normal development cycle is:

```bash
make format
make check
```

Contribution guidelines, testing expectations, and pull-request practices are documented in:

[`CONTRIBUTING.md`](CONTRIBUTING.md)

Development follows a specification-driven, test-driven approach.

Permanent specifications define intended behavior. Tests provide executable evidence of conformance. Implementation changes should establish the required behavior without introducing unnecessary abstractions, configuration, or dependencies.

Manufacturing capabilities should also be evaluated through representative Product generation and acceptance in the intended destination applications.

---

## Documentation

Project documentation is divided by responsibility.

| Document | Purpose |
| --- | --- |
| [`README.md`](README.md) | Project introduction, normal usage, and documentation entry point |
| [`src/lowkey_artifact_builder/cli/README.md`](src/lowkey_artifact_builder/cli/README.md) | CLI operator workflow, command responsibilities, and usage |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Normative system-wide terminology, relationships, contracts, and invariants |
| [Artwork `DEFINITION.md`](src/lowkey_artifact_builder/model/models/artwork/DEFINITION.md) | Normative Artwork Model semantics and invariants |
| [Shape `DEFINITION.md`](src/lowkey_artifact_builder/model/models/shape/DEFINITION.md) | Normative Shape Model semantics and invariants |
| [Coin `DEFINITION.md`](src/lowkey_artifact_builder/model/models/coin/DEFINITION.md) | Normative Coin Model semantics and invariants |
| [`SETUP.md`](SETUP.md) | Development environment and tool setup |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Contribution, testing, and development practices |
| [`prompts/`](prompts/) | Structured development and LLM-assisted workflows |
| [`CHANGEPLAN.md`](CHANGEPLAN.md) | Temporary implementation plan for the current change |
| [`FUTURE.md`](FUTURE.md) | Deferred capabilities and potential future development |
| [`site-src/`](site-src/) | Authoritative project website source |
| [`docs/`](docs/) | Generated GitHub Pages output |

### Development Prompts

The [`prompts/`](prompts/) directory contains reusable instructions for structured development work, including procedures for starting a new development thread and following the project's test-driven development process.

These prompts guide the development process. They do not define system or Model semantics.

When evaluating intended behavior, the authority is:

```text
ARCHITECTURE.md
        │
        ├── artwork/DEFINITION.md
        ├── shape/DEFINITION.md
        └── coin/DEFINITION.md
```

`CHANGEPLAN.md` is derived from comparison of those permanent specifications with the current repository. It is an implementation plan rather than a normative specification.

`FUTURE.md` records deferred capabilities and potential development directions. Its contents do not establish current implementation requirements.

Tests provide executable evidence of conformance but do not replace the permanent specifications.

---

## Website

Project website source is maintained under:

```text
site-src/
```

Generated GitHub Pages content is written beneath:

```text
docs/
```

The generated site should not be treated as the authoritative source for system architecture or Model semantics.

---

## Contributing

Contributions are welcome.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) before submitting changes.

Architectural changes should be evaluated against `ARCHITECTURE.md`.

Model-specific semantic changes should be evaluated against and, when appropriate, accompanied by changes to the applicable Model
`DEFINITION.md`.

---

## License

`lowkey-artifact-builder` is licensed under the Apache License, Version 2.0.

See:

- [`LICENSE`](LICENSE)
- [`NOTICE`](NOTICE)
- [`COPYRIGHT`](COPYRIGHT)

for details.

Commercial licensing and related information, when applicable, is documented in [`COMMERCIAL.md`](COMMERCIAL.md).

---

## Citation

Citation metadata for the project is provided in:

[`CITATION.cff`](CITATION.cff)

---

## About

`lowkey-artifact-builder` is developed by **lowkeylabs**.

The project explores reproducible, dependency-driven workflows for converting source artwork into reusable registered Products for planar manufacturing, laser engraving and cutting, multicolor additive manufacturing, and other compatible manufacturing applications.
