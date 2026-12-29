# Command-Line Interface

This document describes the `artifact` command-line interface from the

operator's perspective.

System terminology, relationships, and invariants are defined by

`ARCHITECTURE.md`. This document does not redefine them.

Flat and standalone ownership, explicit migration, context-aware commands,
interactive Windows source selection and default CREATE annotation are supported.
Existing recognized legacy Library-root workflows remain supported.

## Operator goal

The primary CLI workflow is simple:

> Get the desired manufacturing Product to its destination as quickly and efficiently as possible.

The normal value chain is:

```text

customer artwork (PNG or SVG)

      │

      ▼

artifact create

      │

      ▼

managed Artifact

      │

      ▼

artifact build

      │

      ▼

current manufacturing Product

      │

      ▼

manufacture / share / upload / print

```

`create` and `build` define the ordinary manufacturing path. `show`,

`config`, `colors`, and `clean` support that path when inspection,

customization, color selection, or maintenance is needed. They should

not become mandatory ceremony before routine manufacturing.

## Working directory and contexts

The CLI resolves the current working directory before performing application
operations. It recognizes:

- a Library root identified by a valid `.artifact-library.toml`;
- a Library Artifact root identified by `artifact.toml` and belonging to its
  immediate parent Library;
- a standalone Artifact root identified by `artifact.toml` without a Library
  parent;
- a recognized legacy Library root with the established legacy collections; or
- an unrecognized directory.

A flat Library directly contains Artifact directories (no enclosing `artifacts/`
layer or shared `originals/`). Each Artifact owns `originals/`, its working
source, configuration and generated Products. Paths in `artifact.toml` are
Artifact-relative. The same Artifact layout and manufacturing contracts apply
with or without a Library. Artifact IDs are opaque directory-derived logical
identifiers; naming conventions have no customer or business semantics.

Ordinary commands require a valid context; do not silently create a Library or
Artifact in a source-code repository or an arbitrary directory. Invalid,
conflicting, nested or malformed contexts, and unrecognized legacy layouts,
require an actionable diagnostic. No mutation is allowed outside established
ownership except during explicit INIT or confirmed standalone CREATE.
Legacy layout recognition and explicit migration must preserve existing
Artwork and Products; no implicit rearrangement.

A focused Artifact context is equivalent to selecting that Artifact explicitly
from its Library root. An explicit conflicting ID or a Library-wide selector
in a focused context is rejected rather than expanding the scope.
Output paths must be resolvable from the operator's current directory.

### Intake, migration and compatibility

`artifact init` establishes the version-1 Library marker only. It is idempotent
and rejects conflicting, malformed, nested and legacy contexts. In a Git
working tree it warns and prompts; `artifact init --allow-git` explicitly
acknowledges the warning for noninteractive use.

Flat CREATE supports literal PNG/SVG paths, source-less Library children,
and preflighted Library batch intake. It copies the original with its exact
filename, copies a separate canonical working source, and publishes valid TOML
last. All literal sources remain in place, including files selected from the
Library root; equal bytes do not merge distinct Artifact IDs. Standalone CREATE
requires an explicit affirmative response, and uses the current directory name.
Existing target paths are never adopted or overwritten. Existing recognized
legacy Libraries retain their registration-only literal and batch intake move
semantics. Native-dialog selection copies the file even in a legacy Library;
the legacy registry still uses its canonical Artifact-ID filename.

Configuration, input and Product paths respect flat ownership.
MIGRATE explicitly copies a legacy Library into a new flat Library while
retaining the legacy source as a recovery copy. SHOW, CONFIG, COLORS, BUILD
and CLEAN work at the Library root or directly inside an Artifact. Focused
commands select that Artifact, while build dependencies use the owning Library
scope. Newly initialized flat and standalone Artifacts include inactive
Model parameter references by default.
Read-only diagnostics in unrecognized directories retain compatibility
without establishing ownership.

## Presentation

The CLI presents information needed for operator decisions rather than

exposing implementation mechanics.

Where output is naturally structured as rows and columns, Rich tables

are appropriate for information such as:

-   Artifact inventories;

-   Realization manufacturing state;

-   color analysis and assignments;

-   configuration summaries; and

-   build or batch summaries.

Routine output should remain terse. A short success message, Product

path, warning, prompt, or actionable error should remain simple when a

table would add visual weight without helping the operator.

Operator-facing Product paths should be relative to the invocation directory when practical, or absolute when necessary to unambiguously identify a Product.

Reusable application operations remain independent of terminal

presentation. Rich tables, markup, and other presentation-specific

objects belong to the CLI layer.

## Semantic verbosity and diagnostic logging

Semantic manufacturing messages and Python diagnostic logging are

separate concerns.

Top-level semantic messaging options are:

```text

-v, --verbose

-vv, --very-verbose

--quiet

```

Default BUILD output reports the operator-relevant manufacturing result.

`--verbose` shows manufacturing progress, including Stage completion and

reuse. `--very-verbose` shows richer semantic execution diagnostics,

including Product-state information that explains execution and reuse

decisions. `--quiet` suppresses semantic messaging.

`--quiet`, `--verbose`, and `--very-verbose` are mutually exclusive.

Diagnostic logging is controlled independently with:

```text

--log-level=LEVEL

```

Supported logging levels are:

```text

TRACE

DEBUG

INFO

PROGRESS

SUCCESS

WARNING

ERROR

CRITICAL

```

`--log-level` controls Python diagnostic logging only. It may be

combined with any semantic messaging mode, including `--quiet`.

Semantic output should use operator terminology. For example, an engine

decision to skip execution because a current Product can be reused

should normally be presented to the operator as reuse rather than as an

implementation-level skip.

## Commands

### `artifact init`

INIT establishes the current directory as an explicitly managed Artifact
Library, initially containing its Library identity marker and no Artifacts.
It is idempotent in an already initialized valid Library. It refuses to
initialize within an existing Library or Artifact, or silently adopt a legacy
layout. Warn when the requested location is a software Git working tree; require
explicit acknowledgment of the risk before initializing there. Existing private
Git-managed Libraries remain usable.

```text
artifact init
```

### `artifact migrate`

From the **legacy Library root**, preview a copy-first migration:

```bash
artifact migrate --destination=../my-flat-library
```

The preview is read-only and validates the complete migration inventory and
destination. Review the list of Artifacts, copied files and invalidated
completion records. Apply only after reviewing the preview:

```bash
artifact migrate --destination=../my-flat-library --apply
```

The destination must not already exist and must be outside the legacy Library
and any managed context. Use `--allow-git` only to explicitly acknowledge a
destination in a Git working tree. Close other manufacturing operations during
migration. The original Library remains unchanged and can still be used or
retained as a recovery copy. No automatic deletion or in-place flattening is
performed.

Identified Artifact files, original filenames/bytes, working inputs, authored
TOML/comments, workspace defaults and logical dependency bindings are retained.
Unmaterialized registrations receive valid Artifact TOML and working inputs when
applicable. Unrelated Library files and unregistered directories remain in the
legacy Library. Missing, external, cross-owned or symlinked inputs, ambiguous
identities and shared workspace input paths must be reconciled before migration.
Ordinary workspace parameters remain unchanged.

Copied Stage and published Products are **unverified**. Completion evidence is
not migrated; rebuild from the new Library before using its Products for manufacturing. If migration fails the
legacy Library remains recoverable. Existing destinations are not overwritten.
A repeat migration requires a different new destination.

### `artifact create`

CREATE establishes a complete editable Artifact context, including
`artifact.toml`, the preserved original under the Artifact's `originals/`,
and canonical working source `artifact.<extension>` when a source participates.
It does not manufacture Products.

From a Library root:

```text
artifact create --source lilo.png
artifact create --source logo.svg
artifact create --artifact-id baird-lilo --source lilo.png
artifact create --all-sources
artifact create --artifact-id blank-coaster
```

New Library Artifacts are direct children of the Library. An explicit Artifact
ID selects the child name; otherwise a selected source's filename stem is
the default. Batch intake retains the currently supported source formats and
requires validation of target identities before creating them. Source-less
Artifacts are valid. CREATE with no options inspects intake state, not an
implicit request to register all sources or initialize a directory.

For a standalone Artifact, enter the intended directory first:

```text
artifact create --source lilo.png
```

If the directory is unrecognized, present its absolute path and request explicit
confirmation before any filesystem mutation. Outside a Library, the current
directory name establishes the standalone Artifact ID; a conflicting explicit
ID or a batch selector is rejected. Without an affirmative acknowledgment,
including noninteractive invocations with no supported explicit acknowledgment,
no files or directories are created. A source-selection cancellation also
leaves the directory unchanged. Existing Artifacts are protected from implicit
recreation or source replacement.

For interactive intake, the reserved source selectors:

```text
artifact create --source=downloads --artifact-id=leonard-surfer
artifact create --source=pictures
```

open a Windows file-selection dialog rooted in the user's Downloads or Pictures
folder using the Windows Known Folder API (including redirected folders).
The dialog is limited to one PNG or SVG, using the installed Windows
`pwsh.exe` or `powershell.exe`; WSL also requires `wslpath` for the selected
Windows path. There is no runtime dependency on Studio Builder.
Cancellation returns success with a diagnostic and creates nothing. Missing
host capabilities, inaccessible paths and unsupported formats produce errors.
A selected file goes through the same flat CREATE preflight as a literal path,
preserving its exact original filename and bytes, and is never deleted or
renamed. In a legacy Library, selection copies into the existing canonical
`originals/<artifact-id>.<extension>` registry without materializing the
Artifact; literal and batch legacy intake remain unchanged.

Only the exact bare strings `downloads` and `pictures` are reserved;
use a literal path such as `./downloads/design.svg` to bypass the dialog.
A literal path still needs a supported extension. `--all-sources` cannot be
combined with a source selector. Source format does not establish a second
Artifact identity.

By default CREATE invokes the same inactive parameter annotation mechanism
as CONFIG for newly initialized flat and standalone Artifacts, so the
operator can immediately edit the resulting `artifact.toml`.
`--annotate` explicitly enables the default and `--no-annotate` opts out.
The flags apply only to intake; use CONFIG to refresh an existing Artifact.
Legacy CREATE remains registration-only and does not publish `artifact.toml`;
explicit `--annotate` in that context reports an error with guidance to
migrate or annotate after materialization. No active defaults are duplicated.
Annotation failure or canceled intake must not result in a falsely valid
initialized Artifact.

CREATE owns identity, original preservation and editable working source/config
initialization. BUILD owns Stage execution and Product generation.

### `artifact show`

SHOW answers progressively:

> What Artifacts exist in this project, and what is their manufacturing

> state?

> What can I manufacture from this Artifact, and what already exists?

> What is the manufacturing state of this specific Realization?

SHOW is read-only. It does not materialize missing work or modify

persistent Artifact state.

#### Library inventory

With no Artifact ID:

```text

artifact show

```

SHOW discovers registered Artifacts and presents a manufacturing

summary.

For each Artifact, the summary accounts for its effective Realizations

and their established manufacturing states, including current, stale,

and not built. Valid source-less Artifacts remain visible. During migration, legacy registered but unmaterialized Artifacts must also remain discoverable.

#### Artifact inspection

Given an Artifact:

```text

artifact show baird-lilo

```

SHOW presents the Artifact's effective built-in and custom Realizations,

their manufacturing state, and accessible manufacturing outputs.

The operator should be able to determine whether a desired manufacturing Product can be

used immediately or whether additional work is required.

#### Realization inspection

A specific Realization may be selected:

```text

artifact show baird-lilo --realization shape_ornament

```

This narrows the same manufacturing inspection to one Realization.

SHOW describes manufacturing state and available Products. Effective

construction configuration and provenance belong to CONFIG.

### `artifact config`

CONFIG inspects and changes construction configuration for existing

Artifacts and Realizations.

For one Artifact:

```text

artifact config baird-lilo

```

CONFIG presents the authored Artifact configuration and effective Realization catalog.

To append a commented reference of available Model parameters to an existing Artifact's `artifact.toml`:

```text
artifact config baird-lilo --annotate
```

The reference groups parameters by Model, using Model default declaration
order and grouping additional Stage-consumed and Variant-declared parameters
near related defaults. The reference shows explicit Model defaults, not
effective Variant or Library values. Parameters without explicit defaults
are shown as `None`, which must be replaced with a valid TOML value before
use. Copy only selected assignments into the intended configuration scope
(e.g. `[parameters]` or a Realization's parameter table). Running
`--annotate` again refreshes the reference without duplicating it. Generated
parameter-shaped comments between the markers are managed by annotation;
keep custom commented assignments outside the generated reference. Active
assignments and free-form authored notes are retained on refresh. Annotation
does not execute manufacturing work.


For one selected Realization:

```text

artifact config baird-lilo --realization shape_ornament

```

CONFIG presents the controlling Model construction parameters, their

effective values, and the source responsible for each value.

Provenance may include system, Model, Variant, workspace, derived,

Artifact, or Realization configuration. Provenance answers why an

effective value has its current value; it does not identify the normal

operator mutation target.

Normal operator parameter changes are persisted as sparse Realization

overrides in the Artifact's `artifact.toml`:

```text

artifact config baird-lilo --realization shape_ornament \\

    --parameters shape_size=200

```

The change does not modify an upstream system, workspace, Model, or

Variant source merely because that source supplied the previous

effective value.

CONFIG can also create an additional named Realization. The source

Variant is supplied explicitly through the parameter bindings:

```text

artifact config baird-lilo --realization large-ornament --create \\

    --parameters variant=shape.ornament \\

    --parameters shape_size=125

```

Realization configuration and creation may also be applied across all

existing Artifacts by omitting the Artifact ID:

```text

artifact config --realization shape_ornament \\

    --parameters shape_size=110

```

Bulk operations validate their applicable scope before mutation.

CONFIG is not a substitute for SHOW. CONFIG explains construction

configuration; SHOW describes manufacturing state and accessible

manufacturing Products.

### `artifact colors`

COLORS analyzes physical color requirements and manages operator

printer-color assignments.

Analyze an Artifact:

```text

artifact colors baird-lilo

```

Analyze a selected Realization:

```text

artifact colors baird-lilo --realization shape_ornament

```

Color analysis consumes existing manufacturing Products. It does not

execute BUILD stages to manufacture or refresh missing prerequisites.

When required manufacturing state is unavailable, BUILD remains

responsible for creating it.

COLORS also supports explicit recoloring operations:

```text

artifact colors baird-lilo --recolor printer

artifact colors baird-lilo --recolor library

artifact colors baird-lilo --recolor reset

artifact colors baird-lilo --recolor reset-all-realizations

```

A selected Realization may be combined with recoloring modes where that

scope is meaningful:

```text

artifact colors baird-lilo --realization shape_ornament --recolor printer

```

Recoloring persists printer-color configuration at the selected Artifact

or Realization scope and updates applicable existing final 3MF color

assignments without manufacturing missing geometry. Recoloring therefore

requires the existing manufacturing Products needed by the operation.

`reset` removes the selected `printer_colors` override so normal

configuration inheritance resumes. `reset-all-realizations` removes

Realization-specific `printer_colors` overrides in the selected Artifact

scope and cannot be combined with `--realization`.

Catalog colors are advisory and are not a recoloring target.

Color analysis and recoloring are support operations. They are not

mandatory steps before every build or print.

### `artifact build`

BUILD makes requested manufacturing Products current using

dependency-driven incremental execution.

Bare BUILD at a Library root is a read-only Library-status operation:

```text

artifact build

```

To build one selected Realization:

```text

artifact build baird-lilo --realization shape_ornament

```

Without `--realization`, explicitly selected Artifacts (including the implicit
current Artifact in a focused context) are built across their effective applicable
Realizations:

```text

artifact build baird-lilo

```

To incrementally build every effective Realization of every Library

Artifact:

```text

artifact build --build-all

```

Already-current Products are reused. BUILD executes only work required

to make the requested manufacturing Products current.

To clean and rebuild one selected Artifact Realization:

```text

artifact build baird-lilo --realization shape_ornament --rebuild

```

To clean and rebuild every effective Realization of every Library

Artifact:

```text

artifact build --rebuild-all

```

`--dry-run` displays normal build planning without performing

manufacturing work.

From the operator's perspective, the important BUILD result is a current

manufacturing Product in the requested applicable format. ARTWORK and SHAPE

support independent SVG and 3MF Product contracts; COIN retains its 3MF contract.
NEEDLEPOINT supports explicitly requested exact PNG, OXS, sharing preview,
printable palette PDF and diagnostic quality Products.

Select an applicable Product explicitly, for example:

```text
artifact build baird-lilo --realization shape_ornament --product svg
artifact build baird-lilo --realization shape_ornament --product 3mf
```

An SVG-only request must not execute unrelated extrusion or packaging. An

explicitly requested inapplicable Product produces an actionable diagnostic.
When BUILD selects all effective Realizations, a Realization without a declared
Product in the requested format is skipped with a diagnostic. Invalid configuration,
dependency failures and execution errors are still reported.

For SHAPE incorporating Artwork, configuration identifies the required raster

or vector SVG dependency and its producer Artifact and Realization. Preserve

ordinary configuration precedence and a documented migration path for legacy

default-vector configurations. Do not require manual copying of generated files.

For opt-in exterior raster background removal, the ARTWORK configuration
contract is:

```toml
[realizations.artwork-clean]
variant = "artwork.raster"
artwork_processing = "remove-background"
```

Build the selected Realization with `artifact build baird-lilo --realization
artwork-clean --product svg`. A SHAPE raster dependency can select this
Realization using the ordinary producer binding. The original source and
other Realizations remain unchanged. The default raster strategy remains
`none`. Background removal conservatively removes distinguishable exterior
backgrounds while preserving enclosed matching-color regions and image
registration. If removal is uncertain, the image is preserved with a
diagnostic. This is not general photographic subject extraction.

The expanded blank catalog is planned in CHANGEPLAN.md; discovery must reflect actual available Products,

not advertise unimplemented offerings. Manufacturing application settings and

native XS generation are outside the CLI contract.

#### Independent Stage execution

BUILD also exposes an advanced developer capability for executing

exactly one declared Stage independently:

```text

artifact build baird-lilo --stage vector

```

A Realization may be selected when needed:

```text

artifact build baird-lilo --stage vector --realization artwork_default

```

Independent Stage execution may bind declared inputs, parameters, and

outputs explicitly:

```text

artifact build baird-lilo --stage vector \\

    --input raster.manifest=external/raster.json \\

    --parameter artwork_size=90 \\

    --output manifest=external/vector.json

```

`--input`, `--parameter`, and `--output` belong only to independent

Stage execution. Independent Stage execution accepts exactly one

Artifact and is separate from normal dependency-driven Artifact

manufacturing.

This capability is intended for development, diagnostics, and

exceptional low-level execution. It is not part of the ordinary

source-to-manufacturing-Product workflow.

### `artifact clean`

CLEAN removes only known generated Products and managed build state while preserving persistent Artifact configuration, preserved originals, working source inputs, unrelated files, and the Library marker.

Clean generated Products for one Artifact:

```text

artifact clean baird-lilo

```

Clean one Realization of one Artifact:

```text

artifact clean baird-lilo --realization shape_ornament

```

Clean one Realization across all existing Artifacts:

```text

artifact clean --realization shape_ornament

```

At a Library root, with no Artifact ID or Realization, CLEAN targets all
existing Artifacts and asks for confirmation. At an Artifact root the same bare
command is scoped only to that Artifact:

```text

artifact clean

```

For unattended Library-wide cleaning:

```text

artifact clean --force

```

In flat Artifacts, CLEAN refuses generated coordinates that overlap authored
source/original paths or ownership markers, or that traverse symlinks. This
also protects generated-directory removal during REBUILD.

Cleaning is a maintenance operation rather than part of the normal path

from source image to a manufacturing Product.

## Scope

All ordinary commands use context resolution before selection and mutation.

| Invocation | Library root | Artifact root |
| --- | --- | --- |
| `artifact show` | Library inventory | Current Artifact |
| `artifact config` | Existing Library discovery/scoping | Current Artifact |
| `artifact colors` | Existing Library discovery/scoping | Current Artifact |
| `artifact build` | Read-only status | Build current Artifact's applicable Realizations |
| `artifact clean` | All Artifacts, with confirmation | Current Artifact |
| `COMMAND --realization NAME` | Existing Library-wide semantics where supported | Current Artifact, selected Realization |
| `COMMAND ID --realization NAME` | Explicit Artifact/Realization | Same current Artifact only; differing ID is an error |

Existing Library-root scope and confirmation semantics remain intact unless
explicitly changed here. Bulk selectors such as `--build-all`, `--rebuild-all`
and intake `--all-sources` are Library-root operations; they must not expand
a focused or standalone context. Explicit dependency resolution may build
required siblings within the Library; it does not grant broad command scope.
A standalone Artifact must not discover or mutate sibling Artifacts outside
its own scope. Read-only inspection and `--dry-run` must not create state.

## Empty Libraries and errors

Broad discovery over an initialized empty Library is normally successful. For

example:

```text

artifact show

```

may report that no Artifacts exist without producing an error or

traceback.

The absence of Artifact children is not an error. An unrecognized context is not an empty Library and must not be silently initialized.

An explicitly requested Artifact or Realization that does not exist is

an operator error and should produce a concise CLI error. Malformed or

inconsistent persistent Artifact state is also an error and should be

reported clearly rather than silently treated as an empty project.

Expected operator, configuration, planning, and manufacturing errors

should cross the CLI boundary as concise actionable messages without

Python tracebacks. Unexpected invariant or programming failures should

not be indiscriminately converted into ordinary operator errors.

BUILD, rebuild and XS assembly report missing Stage inputs and a Stage's
explicit value/configuration rejection as a concise diagnostic retaining
the Stage, Artifact and cause, with a nonzero exit status. Independent
BUILD and rebuild selections continue after these expected failures.
Other Stage failures, such as an implementation bug or missing declared
Product, retain their exception and traceback.

## Common workflows

### New customer artwork (PNG or SVG)

For a Library, initialize once with `artifact init` and run CREATE from its root.
For a standalone Artifact, navigate to the intended directory and explicitly
confirm CREATE. In either case the annotated configuration is available before
BUILD.

For a specific incoming image:

```text

artifact create --artifact-id baird-lilo --source lilo.png

artifact show baird-lilo

artifact build baird-lilo --realization shape_ornament

```

If the desired Realization is already known, SHOW is optional; CREATE

followed directly by BUILD is the normal short manufacturing path.

For a batch of root-level PNG and SVG files:

```text

artifact create --all-sources

artifact show

artifact build --build-all

```

### Two-sided Coin

A Coin combines two complete packaged Shape Products as opposite Faces

of one printable object. The Face dependencies are persistent Artifact

configuration rather than ordinary Coin parameters.

For example, a Coin Artifact may bind its Faces in `artifact.toml`:

```toml

model = "coin"

[product_dependencies.faceA]

artifact = "front"

model = "shape"

realization = "shape_default"

stage = "package"

product = "artifact"

[product_dependencies.faceB]

artifact = "back"

model = "shape"

realization = "shape_default"

stage = "package"

product = "artifact"

```

`faceA` and `faceB` are independent Product dependencies. They may refer

to the same packaged Shape Product, different Shape Realizations of one

Artifact, or packaged Shape Products from different Artifacts.

Face B must be a Shape whose resolved raise style is `inlaid`. Coin

validates that requirement from the packaged Shape Product.

Coin orientation is controlled by the `coin_orientation` parameter:

-   `aligned` is the default. When each outward Face is viewed directly,

    the semantic tops of Face A and Face B appear at the same physical

    end.

-   `inverted` places Face B's semantic top opposite Face A.

When the default `aligned` orientation is appropriate, no Coin parameter

override is required. To select `inverted`:

```text

artifact config coin-example --realization coin_default \

    --parameters coin_orientation=inverted

```

Build the Coin through the ordinary dependency-driven workflow:

```text

artifact build coin-example --realization coin_default

```

The operator does not need to build Face A and Face B manually first.

BUILD realizes missing or stale packaged Shape dependencies as required,

reuses current dependency Products, composes the two Faces, and produces

the Coin 3MF.

The current CONFIG command edits Realization parameters such as

`coin_orientation`; it does not author `product_dependencies`. Face

bindings are therefore configured in the Coin Artifact's

`artifact.toml`.

### Existing current Realization

```text

artifact show baird-lilo

        │

        ▼

shape_ornament is current

        │

        ▼

use the existing shape_ornament.3mf

```

No build or additional inspection is necessary.

### Missing or stale Realization

```text

artifact show baird-lilo

        │

        ▼

shape_ornament is stale or not built

        │

        ▼

artifact build baird-lilo --realization shape_ornament

        │

        ▼

use the resulting shape_ornament.3mf

```

### Configuration exception

Inspect the effective construction configuration:

```text

artifact config baird-lilo --realization shape_ornament

```

Apply only the required sparse override:

```text

artifact config baird-lilo --realization shape_ornament \\

    --parameters shape_size=110

```

Then build the affected Realization:

```text

artifact build baird-lilo --realization shape_ornament

```

Dependency-driven execution determines which manufacturing work must

actually be repeated.

### Color exception

Inspect the relevant physical color state:

```text

artifact colors baird-lilo --realization shape_ornament

```

If an operator color assignment is required:

```text

artifact colors baird-lilo --realization shape_ornament --recolor printer

```

COLORS does not manufacture missing geometry. If required manufacturing

Products do not yet exist or are not usable for the requested color

operation, BUILD must bring them current.

### Regenerate selected generated work

Clean only the affected Realization:

```text

artifact clean baird-lilo --realization shape_ornament

```

Then rebuild it:

```text

artifact build baird-lilo --realization shape_ornament

```

BUILD regenerates the required dependency-driven work and produces the

current requested manufacturing Product.

## Guiding principle

Commands are not independent utilities. Together they support the

shortest practical path from incoming PNG or SVG artwork to a usable manufacturing

Product.

When designing or changing the CLI, prefer workflows that let the

operator:

1.  register incoming artwork with minimal ceremony;

2.  discover effective Realizations and their manufacturing state when

    needed;

3.  reuse an existing current manufacturing Product whenever possible;

4.  make only necessary configuration or color decisions;

5.  build only missing or stale work; and

6.  retrieve the resulting manufacturing Product for sharing, uploading, or

    printing.

The ordinary path should remain:

```text

artifact create

      ↓

artifact build

      ↓

manufacturing Product

```

Inspection, customization, developer Stage execution, and maintenance

remain available when they answer a specific operator or developer need.

## Import a business-card contact

For an existing Artifact, use the canonical `shape_business_card` Realization:

```bash
artifact config customer --realization=shape_business_card --vcard=/path/contact.vcf
artifact build customer --realization=shape_business_card --product=svg
```

From the focused Artifact directory, omit `customer`. `.vcard` is also accepted.
The command imports one UTF-8 vCard 3.0/4.0 into the selected Realization's
`shape_field_imported` snapshot. It can be repeated to replace the snapshot;
manual `shape_field` overrides remain separate. No live file dependency or
network fetch is created. A malformed input fails before configuration mutation.
A named Realization may be created with `--create`,
`--parameters=variant=shape.business_card`, and `--vcard=...` together.
The option requires exactly one Artifact and one SHAPE Realization.

For example, override selected fields in artifact.toml:

```toml
[realizations.shape_business_card.parameters.shape_field]
formatted_name = "Jane Example"
telephone = []
email = ["jane@example.test"]
```

An empty array suppresses an imported repeated field. Use
`--parameters=shape_qr_mode=website` for a website QR, or
`--parameters=shape_qr_mode=custom` with `--parameters=shape_qr_payload=...`
for an explicit QR. A nonempty explicit payload takes precedence in every mode.
To omit QR, set custom mode and an empty payload. The Variant omits CUT and
background fills by default; explicitly enable `shape_svg_cut_contour` only
when cutting stock. Confirm dimensions and QR readability in xTool Studio
and on the actual material before manufacturing.


## Build a name tag

From a Library root, `artifact create --artifact-id name-tag` establishes a
source-less Artifact. In its directory, configure shared contact fields and
choose the new SHAPE Variant:

```toml
[parameters.shape_field]
preferred_name = "Bob"
given_name = "Robert"
family_name = "Example"
formatted_name = "Robert Example"
organization = ["Example Studio"]

[realizations.shape_name_tag]
variant = "shape.name_tag"

[realizations.shape_name_tag.parameters]
shape_name_tag_name_fraction = 0.3333333333333333
shape_name_tag_max_glyph_height = 14.0
shape_name_tag_min_glyph_height = 8.0

[realizations.shape_business_card]
variant = "shape.business_card"
```

```sh
artifact build --realization=shape_name_tag --product=svg
artifact xs --device x1 --output name-tag.xs Front=shape_name_tag
```

The upper band fits one centered bold name by actual glyph height. The
lower contact text fits independently. A vCard may be imported into the
selected Realization as for business cards; NICKNAME supplies the preferred
name unless overridden. QR is disabled by the name-tag Variant. To add an
ordinary logo and QR, create an Artifact from a logo SVG using
`artifact create --artifact-id name-tag-logo --source logo.svg`, then
configure the normal ARTWORK Realization and name-tag Realization:

```toml
source = "artifact.svg"

[parameters.shape_field]
preferred_name = "Bob"
formatted_name = "Robert Example"
organization = ["Example Studio"]
website = ["https://example.test"]

[realizations.artwork_default]
variant = "artwork.default"

[realizations.shape_name_tag]
variant = "shape.name_tag"

[realizations.shape_name_tag.parameters]
shape_name_tag_layout = "logo-contact-qr"
shape_qr_mode = "website"
shape_qr_size = 22.0
```

Preserve any other generated source metadata in artifact.toml. Use the same
BUILD and XS commands. Default `auto` selects the participating logo,
contact and QR regions; explicit presets are `none`, `contact`, `logo`,
`qr`, `logo-contact`, `contact-qr`, `logo-qr`, `logo-contact-qr`.
Presets must agree with selected Artwork and QR participation. A preset
without contact omits lower text without changing the contact itself.
`manual` selects the previous explicit placement contract. Automatic
logo scale and offsets are relative to its allocated slot. QR uses its
exact configured footprint; the error reports its minimum geometric size
if the encoded payload needs more space. To fit a dense vCard, adjust
`shape_qr_size`, field margin, name fraction or physical blank dimensions,
or use a shorter website QR. Never assume an undersized QR will scan.
Measure the actual blank and confirm both name readability at conversation
distance and actual QR scanning on the finished stock. The nominal blank
dimensions are a starting point; SVG geometry and a valid XS file do not
establish readability or scanning on a specific laser/material combination.
For multiple Realizations of a source-less identity Artifact, create one
native project using explicit selections, for example:

```sh
artifact xs --device x1 --output identity.xs Name=shape_name_tag Card=shape_business_card
```

Open the native project in xTool Studio, confirm both canvases and independent
objects, choose processing settings for the actual material, then save and
reopen before manufacturing. Scan any QR on the finished blank, checking the
expected URL or formal contact information. No machine settings are implied
by the Variant.

## Configure contact presentation and matched height (Phase 13.1)

These options extend both rectangular identity Variants; the empty/default
parameters preserve the Phase 12 layout. Use ordinary shared or
Realization-scoped contact data and configure presentation independently.
These are Compose-only SHAPE presentation parameters; omitted settings retain
legacy contact placement and grouping.

```toml
[realizations.shape_name_tag]
variant = "shape.name_tag"

[realizations.shape_name_tag.parameters]
shape_name_tag_layout = "logo-contact"
shape_field_artwork_fit = "matched-height"
shape_field_order = ["identity", "title", "mobile", "email", "website", "organization"]
shape_field_font_family = "Arial"
shape_field_font_size = 3.2
shape_field_min_font_size = 2.0
shape_field_margin = 2.0
shape_field_gap = 1.5
shape_qr_mode = "custom"
shape_qr_payload = ""
shape_svg_cut_contour = true
shape_svg_background_fills = false

[realizations.shape_name_tag.parameters.shape_field_styles]
identity = { size_scale = 1.3, weight = "bold" }
organization = { size_scale = 1.3, weight = "bold" }
```

A nonempty order is the visible allowlist and sequence, not a replacement
contact table. Missing values are skipped; omitted fields remain available
to the vCard. Empty order retains the default sequence. Styles use positive
relative em multipliers and normal/bold weight. Existing identity styling
is inherited unless overridden; the prominent preferred name is unaffected.
A nonempty order or styles exposes granular SVG contact-field groups.
To retain all legacy grouped elements and typography, omit both options.

Matched height uses actual occupied glyph and Artwork bounds, aligns both
top and bottom edges without distortion, reserves the configured gap and
keeps the pair centered by default in the available region. It does not enlarge text
above the configured nominal base em or reduce it below the minimum.
Use default Artwork scale and offsets, reject boundary policy, and both
Artwork and visible fields. Automatic name-tag QR can participate unchanged
if space permits. Ordinary rectangular contact/business-card matching
requires QR disabled; set `shape_qr_mode = "custom"` and an empty explicit
payload. Independent mode retains the existing independent layout and
manual placement. If fitting fails, change dimensions, margin, gap or
eligible typography rather than accepting a silently distorted result.

Build and assemble as before:

```sh
artifact build --realization=shape_name_tag --product=svg
artifact xs --device x1 --output name-tag.xs Name=shape_name_tag
```

When CUT is enabled as an alignment reference for pre-cut stock, delete it
or disable its processing before engraving; no machine operation is
assigned by the Model. Verify the measured blank, independent grouping,
legibility and any QR scanning in actual xTool Studio and on stock.

## Set exact Artwork dimensions and alignment (Phase 13.2)

Example: a 20 mm tall maker's mark near the upper left of a business card.

```toml
[realizations.shape_business_card.parameters]
shape_artwork_height = 20.0
shape_artwork_scale = 1.0
shape_artwork_horizontal_align = "left"
shape_artwork_vertical_align = "top"
shape_artwork_offset_x = 2.0
shape_artwork_offset_y = -2.0
shape_artwork_fit_mode = "occupied"
shape_qr_mode = "custom"
shape_qr_payload = ""
```

Either `shape_artwork_width` or `shape_artwork_height` specifies one exact
physical dimension in mm. Leave the other at zero, and keep scale at 1.0.
Both zero retain the relative scale and automatic fitting behavior.
Proportions are preserved. With `registered`, size refers to the vector
envelope or complete raster/hybrid page; with `occupied`, transparent
padding is not counted in size. Exact dimensions apply to all existing
SHAPE geometries. Nondefault anchors require rectangle geometry. The
available alignment region accounts for corner radius and automatic
name-tag reservations; offsets follow alignment (positive Y is upward).

With `shape_field_artwork_fit = "matched-height"`, the exact dimension
determines the common height of the Artwork and contact column, and
alignment governs the combined pair. Keep both offsets zero, the boundary
policy `reject`, and the previous matched-mode participation constraints.
An infeasible exact dimension fails explicitly instead of changing the
artwork size or violating nominal/minimum text sizing. In independent
mode explicit clipping, if enabled, retains the requested pre-clip size.

## Align the independent contact block (Phase 13.3)

To center the maker's mark and the contact column vertically on a
business card without imposing equal heights:

```toml
[realizations.card_front.parameters]
shape_field_artwork_fit = "independent"
shape_artwork_vertical_align = "middle"
shape_artwork_offset_y = 0.0
shape_field_vertical_align = "middle"
shape_field_horizontal_align = "left"
```

Keep any existing dimensions, horizontal Artwork placement, contact
data, field ordering, typography and margin/gap. Contact anchors position
the whole occupied column in its selected free rectangle. Horizontal
values are `left`, `center`, and `right`; vertical values are `top`,
`middle`, and `bottom`. The defaults left/top preserve prior placement.
Neither alignment changes the internal left alignment of the lines or
their measured sizes. On a name tag, they apply only to the lower
contact column. The prominent preferred name remains centered in its
protected band. For matched-height use the Artwork anchors for the
entire pair and leave contact anchors at their defaults.

## Reuse a decorative SVG motif

Put a self-contained SVG motif (vector outlines or supported solid
strokes) beside the Artifact's artifact.toml. In the flat layout,
configure a Realization with an Artifact-relative source and instances:

```toml
[realizations.decorated]
variant = "shape.coaster"

[realizations.decorated.parameters]
shape_decoration_source = "scrollwork.svg"
shape_artwork_scale = 0.5

[realizations.decorated.parameters.shape_decoration_instances.left]
size = 12.0
x = -28.0

[realizations.decorated.parameters.shape_decoration_instances.right]
size = 12.0
x = 28.0
rotation = 180.0
color = "black"
```

```bash
artifact build --realization=decorated --product=svg
```

The size is the longest occupied source dimension before rotation, in
millimeters. X/Y are millimeters right/up from the Shape center; rotation
is clockwise. Omit color to keep authored fills. The same source is
reused without creating separate ARTWORK Realizations. Keep conservative
occupied bounds inside the registered interior and clear of Artwork,
other decorations and QR. Select SVG explicitly; decorated 3MF is
unsupported. Clear both parameters to disable decorations. In xTool
Studio verify imported size, group identities and separate editability.


## Decorate a circular coin blank

A pre-cut circular coin is manufacturing stock. For one face, use the
canonical SHAPE coin Realization and request its SVG:

```bash
artifact build customer --realization=shape_coin --product=svg
```

From the focused Artifact directory, omit `customer`. The Variant is a
circle with an 89 mm outside diameter, the same default as the coaster.
It omits the outside CUT path and background fills by default. Artwork,
ridges, labels, QR and reusable decorations are independently configurable
as usual. For a blank with a different measured diameter, override
`shape_size` in millimeters:

```bash
artifact config customer --realization=shape_coin --parameters=shape_size=50.8
artifact build customer --realization=shape_coin --product=svg
```

For cutting a design from stock rather than decorating an existing blank,
explicitly set `--parameters=shape_svg_cut_contour=true`; enable background
fills independently when wanted. Confirm the actual diameter and processing
assignments before manufacture. A second face can be configured as another
SHAPE Realization; the separate COIN Model retains its two-sided 3MF contract.


## Hybrid artwork — SVG and XS

To retain an authored SVG containing a photographic/gradient PNG layer and
closed filled vector paths, configure the ARTWORK producer explicitly:

```toml
[realizations.artwork_default]
variant = "artwork.default"
artwork_representation = "hybrid"
artwork_processing = "none"

[realizations.shape_coaster]
variant = "shape.coaster"

[realizations.shape_coaster.product_dependencies.hybrid_svg]
artifact = "leonard-sunset"
realization = "artwork_default"
```

Merge these settings into the existing Realizations rather than defining
duplicate TOML tables. Replace the Artifact and Realization names as needed.
The explicit binding can be omitted for an Artifact-owned source with the
canonical `artwork_default` producer configured as hybrid.

```sh
artifact build leonard-sunset --realization artwork_default --product svg
artifact build leonard-sunset --realization shape_coaster --product svg
artifact xs --device x1 --output sunset.xs Sunset=leonard-sunset:shape_coaster
```

Only the final command is needed to request and assemble the current SHAPE
SVG automatically. The other commands are useful for inspecting the
intermediate canonical Products.

Hybrid does not trace or remove background from the bitmap. By default, it fits
the whole authored page and preserves the original PNG bytes and the vector
foreground in native form. The initial subset accepts one embedded PNG
and closed solid-filled paths, ordinary groups, congruent absolute page
dimensions and viewBox, and positive uniform scale and translation.
Unsupported constructs fail explicitly. Hybrid is not eligible for 3MF.
In Studio inspect and assign operations separately; document painting order
is not a guarantee that engraving operations will subtract overlapping
regions. The existing QR mask/XS limitation remains.

### Occupied Artwork fitting

For a circular or asymmetric raster/hybrid image on a transparent
rectangular page (for example the sunset coaster), opt into fitting its
occupied support instead of all page corners. Add the following assignment
inside the existing SHAPE Realization parameter table:

```toml
[realizations.shape_coaster.parameters]
shape_artwork_fit_mode = "occupied"
```

The default `registered` keeps prior behavior. The new mode counts every
nonzero-alpha pixel and the native hybrid paths, preserves their common
transform and complete original PNG resource, and permits transparent
corners to overhang the inner Artwork region. Opaque images and existing
vector envelopes retain their fitting rules. With the default boundary policy,
scale and offset may not move occupied geometry across the interior boundary. The physical
size, inner/outer ridges and CUT contour are unchanged.

Rebuild the chosen SHAPE SVG or assemble it directly with `artifact xs`.
If a bitmap rectangle itself extends outside the nominal SVG viewport
only because of transparent margins, SHAPE crops those margins to whole
pixel cells with unchanged pixel placement. The canonical SVG embeds a
derived PNG only when necessary, and the resulting display fits XS.
Under ordinary containment, no occupied pixel is discarded.

### Intentional artwork crossing

Set these on a SHAPE Realization, not on the ARTWORK producer:

```toml
shape_artwork_boundary_policy = "clip"
shape_artwork_clip_region = "border"
shape_artwork_scale = 1.25
```

This example permits wings or other foreground details (vector, raster
or hybrid) to cross the Inner Ridge into the border, without interrupting
the Outer Ridge. Both
ridges must be configured if both are desired. Artwork keeps its common
transform; the underlying ridge is actually interrupted in the occupied
areas, and holes leave the ridge intact.

Clip-region choices describe enclosed areas: `artwork` (default), through
the `inner-ridge` outer edge, `border` (inside Outer Ridge), through the
`outer-ridge` outer edge, or the entire `base`. Select the latter two
explicitly to permit Outer Ridge overlap. A named absent ridge/region,
empty clipping result, or overlap with protected border text or QR/quiet
zone is an error. In a decoration instance table, set
`clip_region = "border"` (or another supported region) to opt that named
instance into the same clipping and precedence rules. Default instances
retain previous containment. The blank size and outside CUT path never
change. Explicit clipping supports SVG/XS only; use the default
`reject` policy for existing 3MF Realizations.

For photographic/transparent raster or hybrid Artwork, also consider
`shape_artwork_fit_mode = "occupied"` before applying the multiplier.
All nonzero-alpha pixels, even partially transparent edge pixels, take
precedence over lower Shape paths; fully transparent holes preserve the
ridge. Pixels are retained at their original scale and position, and
whole cells crossing the selected boundary are cleared rather than
resampled. Unclipped in-page images retain their original PNG bytes.
Derived PNGs stay embedded in the canonical SVG with source/resource
hashes and pixel-window provenance in the composition manifest. Hybrid
bitmap and native vector elements remain independently selectable; the
policy does not suppress authored overlap between those two elements
or infer any machine settings.

## Counted-stitch Needlepoint PNG

NEEDLEPOINT is opt-in: add a named Realization to the Artifact configuration
and explicitly bind one registered ARTWORK SVG producer. It does not
silently add a grid to every Artifact or change the default BUILD format.
For a source-backed Artifact called `design`, for example:

```toml
[realizations.artwork_raster]
variant = "artwork.raster"

[realizations.needlepoint_default]
variant = "needlepoint.default"
needlepoint_mesh = 18
needlepoint_width = 5.0
needlepoint_color_count = 12

[realizations.needlepoint_default.product_dependencies.raster_svg]
artifact = "design"
realization = "artwork_raster"
```

From the Artifact directory:

```sh
artifact build --realization needlepoint_default --product png
```

From a Library root, supply the Artifact ID `design`. Alternatively bind
`vector_svg` or `hybrid_svg` to the corresponding registered ARTWORK
Realization, replacing (not combining with) the raster binding. An explicit
binding may target a producer in the same Library. The existing registered
page, including its margins and aspect, is authoritative; a native vector
ARTWORK page may be square because of its existing registration policy.

The example requests 90 horizontal stitch locations. The height is derived
from the page aspect ratio, with square stitch cells and centered uniform
fit. The generated `needlepoint_default.png` has precisely one RGBA pixel
per cell; transparency means unstitched, including at the boundary. Opaque
white means a stitch. See `needlepoint/DEFINITION.md` for rounding,
coverage, limits and palette semantics. The canonical Grid Stage
`grid.json` records actual mesh and counts. Repeated builds reuse current
Products; changing only the color limit does not resample the source.

At the 11.2 baseline, the sampling policy uses area/alpha-weighted
color averages and the Grid reduces occupied colors without dithering.
To distinguish sampling loss from color-reduction loss, inspect the
canonical Sample Product (`samples.png`) before comparing it with the
exact PNG and `grid.json`. Inspect lossless generated files, not chat
or viewer recompressions, when verifying the color cap. A higher mesh or
width increases stitch resolution; a higher color cap cannot recover a
feature already lost in sampling.

### Needlepoint detail-preserving sampling

The default is `needlepoint_sampling = "area"`. To try the optional
half-stitch, edge-preserving color sampling candidate, add to the existing
Needlepoint Realization table:

```toml
needlepoint_sampling = "edge-preserving"
```

Then build the PNG and diagnostics:

```sh
artifact build --realization needlepoint_default --product png
artifact build --realization needlepoint_default --product quality
```

The baseline `10-sample/samples.png` remains unchanged; inspect
`10-sample/selected.png` to see the candidate before palette reduction.
The `selected-sampling.json` and Grid metadata record the chosen policy.
Return to `"area"` for the original conversion. Mesh, dimensions and
occupied stitch locations do not change. Save each comparison before
switching modes or use separate Realizations bound to the same registered
ARTWORK. Compare at identical width, mesh and color limit; stronger
contrast is not guaranteed to improve every image.

### Optional local thread palette

Place an authorized local JSON file, for example `threads.json`, in the
Artifact directory. This synthetic example is only a format illustration,
not manufacturer data:

```json
{
  "schema_version": 1,
  "brand": "Example (synthetic)",
  "version": "1",
  "provenance": "Authored demonstration colors",
  "colors": [
    {"code": "001", "name": "Dark red", "rgb": "A02030"},
    {"code": "002", "name": "Gold", "rgb": "D0A030"}
  ]
}
```

Add to the existing Needlepoint Realization:

```toml
needlepoint_palette = "threads.json"
```

The configured color cap still applies. The Grid maps reduced colors to
nearest available threads using CIE76, merges repeated assignments, and
records exact thread codes, names, display RGB and the palette identity
and content digest. The PNG depicts the canonical assigned RGB colors;
the code and name remain in Grid JSON and the optional quality report.
Editing the file rebuilds Grid and descendants without resampling the
registered ARTWORK. Missing or malformed configured files fail; the
builder never fetches a commercial palette. Set `needlepoint_palette = ""`
to return to unrestricted RGB.

### Optional conservative confetti reduction

To try removing isolated, near-color stitches without changing the
physical lattice or the occupied-cell mask, add to the existing
Needlepoint Realization:

```toml
needlepoint_refinement = "conservative"
```

This experimental single pass merges eligible one- or two-cell color
islands into a strongly supported larger neighboring component.
It protects coherent diagonal pairs, longer components, transparent
boundaries, high-contrast candidates and excessive local color error.
It uses only the colors already assigned by Grid, including selected
thread colors, and removes unused entries and recomputes counts.
The optional `refinement` section of Grid JSON and quality.json records
the policy, changed stitch count and merged component count.

Build and inspect exact PNG and the diagnostic:

```sh
artifact build --realization needlepoint_default --product png
artifact build --realization needlepoint_default --product quality
```

Compare with `needlepoint_refinement = "none"` (the unchanged default)
using the same source, sampling mode, mesh, width, color cap and thread
palette. A singleton can be intentional; the policy cannot recognize
text or promise that all confetti disappears. Changing refinement mode
only rebuilds Grid and its descendants.

### Needlepoint processing profiles

Set a named profile in the existing Needlepoint Realization, for example:

```toml
needlepoint_profile = "auto"
```

| Profile | Sampling default | Refinement default |
| --- | --- | --- |
| custom (default) | area | none |
| baseline | area | none |
| photographic | area | conservative |
| graphic | edge-preserving | none |
| auto | area | auto |

Explicit `needlepoint_sampling` or `needlepoint_refinement` values
(including values inherited from applicable configuration layers)
override profile-derived defaults. Remove earlier explicit assignments
when trying a profile alone. The profile never changes dimensions,
mesh, color cap, ARTWORK processing or thread palette. The annotated
configuration reference shows derived policy parameters as None because
they have no constant Model default; use the documented string values.

Auto compares the original indexed assignment with at most one
conservative refinement candidate using the unchanged area reference.
It selects cleanup only if there are eligible merges and mean/p95
CIE76 error increases do not exceed 0.05/0.10. Otherwise it retains
the unrefined assignment. Auto does not classify the image or switch
sampling automatically; graphic is an explicit experimental option.

```sh
artifact build --realization needlepoint_default --product png
artifact build --realization needlepoint_default --product quality
```

Inspect `profile` and (when effective refinement is auto)
`refinement_selection` in Grid JSON and quality.json, including the
chosen mode and both candidates' error metrics. If auto rejects the
candidate, the applied refinement field is absent. Restore the
original conversion with profile custom or baseline, sampling area,
and refinement none. Save the current diagnostic for each comparison
before changing configuration. Existing custom settings remain
unchanged by default.

### Needlepoint quality diagnostics

Request a diagnostic independently of exact PNG:

```sh
artifact build --realization needlepoint_default --product quality
```

The dependency planner makes the Sample and Grid current; the PNG exporter
is not required. BUILD prints the canonical report location
`needlepoint/needlepoint_default/60-quality/quality.json` beneath the Artifact
directory. No Artifact-root duplicate is published. Repeat the same command
to reuse a current report, or change the color cap to rebuild Grid and the
report without resampling. An explicit PNG request does not request the
report. CLEAN removes diagnostics with the selected Realization.

Inspect 4- and 8-connected component counts, singleton/two-cell fractions,
rare colors, boundary counts, occupancy and mean/p95 CIE76 error against
baseline samples. A singleton may be intentional punctuation, not noise.
The report makes no automatic legibility judgement and does not edit any
cell. For comparison, keep the registered source, mesh, width and palette
constraints fixed; use lossless PNGs or enlarged nearest-neighbor viewing.

Further comparative evaluation, OXS and enlarged sharing preview
are still planned.
No change to conversion defaults is implied by the diagnostic. Do not use the
PNG viewer's assumed DPI for physical canvas calibration.

## Needlepoint chart interchange and sharing (11.4)

```sh
artifact build --realization needlepoint_default --product oxs
artifact build --realization needlepoint_default --product preview
artifact build --realization needlepoint_default --product png
```

The OXS and preview exporters each consume the canonical Grid independently;
no sibling exporter or quality report is a prerequisite. The Artifact-root
`needlepoint_default.oxs` is a basic full-stitch XML chart (cloth index zero,
occupied indices one and higher; zero-based top-left cells). Thread identity
is retained when an authorized palette is configured. Unrestricted RGB uses
RGB identifiers. Empty cells are omitted, including when display cloth
is white. An HC Align import was reported successful; confirm orientation, mesh,
palette and counts in the intended editor before relying on the chart.
Detailed independent parity verification remains tracked in CHANGEPLAN.

`needlepoint_default-preview.png` is exactly eight times the Grid width and
height in pixels, preserving each cell's RGBA value in an 8 × 8 block.
Use it for sharing, never as the exact manufacturing PNG. The canonical files
are `40-oxs/artifact.oxs` and `50-preview/preview.png` in the NEEDLEPOINT
Realization, separate from `30-png/artifact.png`. CLEAN removes owned
convenience files and canonical Stages, not source files. A publication
collision with another applicable Realization's PNG/preview is rejected.


## Printable Needlepoint palette key (11.5)

```sh
artifact build --realization needlepoint_default --product palette
```

From a Library root add the Artifact ID in the ordinary way. The output
`needlepoint_default-palette.pdf` is a printable US Letter palette key,
with RGB swatches, canonical indices, counts and share of occupied
stitches. Catalog mode includes thread brand/version, code and name.
The canonical Product is `70-palette/palette.pdf` below the NEEDLEPOINT
Realization. It depends only on Grid, not on PNG, OXS, preview or quality.
It is a color/count key, not a symbol chart, calibrated color proof,
or thread length estimate. CLEAN removes this owned convenience file.

## XS — native xTool Studio project assembly

Explicitly assemble selected current canonical SVG Products, one named canvas
per selection:

```sh
artifact xs --device m2 --output coasters.xs \
  Front=leonard-surfer:shape_coaster \
  Back=leonard-surfcity:shape_coaster
```

- Syntax: `artifact xs --device m2|x1 --output PATH.xs [NAME=]ARTIFACT:REALIZATION ...`.
  The device is required; `m2` selects the observed M2 20W defaults and `x1`
  selects the observed X1 defaults. The format compatibility target is xTool
  Studio 1.11.9, native directory-format v2 (project 2.0.0).
- A Library root requires explicit Artifact and Realization identities.
  In a focused Library Artifact or standalone Artifact, the Artifact may
  be omitted: `Front=shape_coaster`. Selection of siblings from a focused
  Artifact is rejected. Materialized legacy Library Artifacts are supported.
  The separators `=` and `:` are reserved in selection syntax.
- Explicit names are optional; otherwise the canvas title is
  `ARTIFACT/REALIZATION`. Quote selection arguments with spaces. Selections
  are ordered as supplied; duplicate Product selections and case-insensitive
  duplicate canvas names are errors. No wildcard or implicit all selection.
- The destination is relative to the invocation directory unless absolute.
  It must end in `.xs` and its parent must already exist. Existing files and
  symlinks are never overwritten; choose a new output path. The filesystem
  must support exclusive hard-link publication; no partial XS is published.
- The normal incremental SVG build is requested for each selected
  Realization (including its declared dependencies). It brings only requested
  SVG Products current, not their unrelated 3MF Products. Ordinary
  Realization-named SVG publication remains unchanged.
- Initial supported representations: physically dimensioned canonical SVG
  with uniform coordinate scaling, nested groups, uniform scale/translation
  and vector rotation, closed filled paths or stroke-only paths, basic
  vector primitives, solid RGB colors, and self-contained PNG images with
  centered meet or explicit stretch placement. The original PNG bytes are
  retained. Each viewport starts at a common 10 mm margin. No automatic
  bed fit, jig positioning, or multi-object canvas layout.
- Masks (including the QR-over-Artwork exclusion), clip paths, gradients,
  external resources, text, arbitrary effects, nonuniform/skew transforms,
  rotated raster content, and mixed fill/stroke paths are not supported by
  this initial writer. Unsupported SVGs fail without creating an XS.
  No arbitrary SVG renderer or automatic rasterization is invoked.
- The initial device's native import defaults enable editable processing
  in Studio. These values are **not** manufacturing settings. No material is
  selected, cutting is not activated, and no settings are inferred from
  colors or component names. Select the appropriate machine/laser, material,
  processing mode and parameters in xTool Studio before manufacturing.
- Inspect each canvas in Studio. Representative canonical vector, raster,
  and decorated/perimeter SHAPE Products passed operator-reported open/save/reopen
  acceptance, including M2/X1 device switching. This does not establish
  compatibility for every possible SVG or Studio version. XTS may normalize
  layer colors or path bounds during import; verify actual geometry and
  processing assignments before manufacturing.
