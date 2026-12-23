# NEEDLEPOINT Model

## Status and scope

Normative initial contract for CHANGEPLAN Phase 11, specified in Slice 11.1
against LAB HEAD `ade68b258dd5edd91caef06302990d16bbeab630`.
This document defines intended behavior. Slice 11.2 delivers registration,
sampling, unrestricted Grid and exact PNG for operator verification; thread
palettes arrive in 11.3; OXS and sharing preview arrive in 11.4. Amend this definition
before RED if operator review or comparison evidence changes the contract.

NEEDLEPOINT converts one registered ARTWORK page into a physically
dimensioned, color-limited rectangular lattice of full-stitch locations.
The lattice is authoritative; exact PNG, OXS and sharing preview are
independent Products of the same grid. An unstitched cell is not a white
stitch. This is a design for counted-stitch work, not a simulation of
thread or a registered print aligned to a particular physical canvas.

## Ownership and dependencies

- ARTWORK owns source interpretation/registration; NEEDLEPOINT owns the
  grid, mesh, color reduction, optional thread matching and export.
  Neither SHAPE nor COIN participates. Do not call another Model's Stages,
  mutate the source or create a separate Artifact for a conversion.
- The Sample Stage consumes exactly one explicit Product dependency:
  `raster_svg` = ARTWORK `raster_source/svg`; `vector_svg` =
  ARTWORK `vector/svg`; or `hybrid_svg` = ARTWORK `hybrid_source/svg`.
  These are canonical registered Products, not raw inputs, physical SVGs,
  or intermediate convenience copies. Use existing logical identity and
  Realization-scoped binding rules, including Library producers. Reject
  missing, conflicting or representation-incompatible bindings. Do not
  silently select a producer, change its representation, or request
  unrelated vector tracing for raster artwork.
- Preserve the entire registered page (including intentional empty
  margins), its aspect ratio and common raster/vector placement. For a
  normalized raster SVG page decode its validated embedded bitmap with
  the registered placement. For vector/hybrid interpret the supported
  canonical SVG through the existing Inkscape rendering mechanism on a
  transparent canvas. Never independently normalize hybrid layers.
  Unresolved external assets, unsupported source constructs, invalid
  registration, and malformed/empty input are errors. No extension of
  ARTWORK's source language or XS capabilities is required.
- Reuse existing Model registration, ParameterSpec, InputSpec,
  VariantSpec, StageSpec, ProductSpec, dependency planner, fingerprints
  and publication. Where existing selection assumes SHAPE companion
  Products, generalize only the necessary declaration-driven selection;
  do not require those companions for NEEDLEPOINT.
- No physical printer-color resolution or machine material settings.
  RGB is approximate sRGB design/display color, not ink or thread
  calibration.

## Model, Variant, Features and parameter defaults

Model identifier: `needlepoint`. Initial Variant: `needlepoint.default`,
with no overrides of the Model defaults. This Model is opt-in because an
explicit ARTWORK dependency is mandatory; author a Realization (or explicitly
select the legacy top-level Model). Its Variants remain discoverable without
adding an unconfigured default Realization to every Artifact. No stitch technique, manufacturer
or canvas stock Variants are needed. Sampling and full-stitch grid generation
are inherent Model behavior; there are no separate optional Feature
declarations initially. Explicit thread palette selection is an optional
configuration mode of Grid, not a separate Stage pipeline or Variant.

| Parameter | Type | Default | Contract |
| --- | --- | --- | --- |
| `needlepoint_mesh` | integer | 18 | 1–100 nominal stitch locations per inch, same in both directions |
| `needlepoint_width` | finite real | 5.0 | Requested horizontal design extent in **inches**, strictly positive |
| `needlepoint_color_count` | integer | 12 | Upper bound on distinct stitched colors, 1–256; not a demand to invent colors |
| `needlepoint_palette` | string | "" | Empty for unrestricted RGB; otherwise Artifact-relative local JSON palette path (introduced in 11.3) |

Reject Boolean numeric values, invalid/nonfinite numbers, unsupported
parameters, and sizes outside the bounds below. Use normal resolution and
annotation; no duplicate parameter reference. The requested extent includes
the registered page's empty margins, not only its opaque pixels. Mesh is
sample locations/inch, not DPI metadata or thread strand count. Width is
deliberately specified in inches to match standard mesh notation.

Illustrative complete binding in an Artifact named `design`, with existing
registered source:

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

A vector or hybrid producer uses its appropriate Realization and replaces
the binding name, not adds a second one. An explicit raster producer
bypasses source-color discovery/trace. Independently configured needlepoint
Realizations may share a producer.

## Physical grid and fitting

Let `M` be mesh, `W` requested width in inches, and `Pw, Ph` the
finite positive registered page dimensions in the same coordinate units.

1. Columns `C = round_half_up(W * M)` using decimal input semantics.
   Reject `C = 0`. Rows `R = max(1, round_half_up(C * Ph / Pw))`.
   A tie rounds upward (not ties-to-even).
2. Require 1–1024 columns and rows and at most 250,000 cells. Reject
   oversized inputs before allocating the grid or supersampled canvas;
   retain existing safe source decode/render bounds, with a 64,000,000-pixel
   limit for registered raster sampling.
3. The actual design extent is exactly `C/M` by `R/M` inches. Persist
   integer grid dimensions and mesh so these extents can be derived without
   loss; display actual dimensions rather than implying arbitrary precision
   from the requested width.
4. Use a uniform scale `min(C/Pw, R/Ph)` and center the registered page
   in the grid's rectangle. Any fractional leftover band is equally
   distributed between opposite edges. Honor a nonzero registered page
   origin. Never stretch axes independently, crop artwork to make it fit,
   or re-center content based on alpha.
5. Origin is top-left: column x increases rightward, row y downward.
   The cell at (x,y) covers [x,x+1) × [y,y+1) in grid units.
   A cell represents exactly one stitch location irrespective of preview
   scale. Store rows in increasing y, columns in increasing x.

Example: 5 inches × 18 = 90 columns; a two-to-one landscape page yields
45 rows. Requested 5.025 inches at mesh 20 yields 101 columns (5.05 inches
actual). An asymmetric input must retain orientation including edge cells.

## Sampling and unstitched cells

Sampling precedes all color reduction and thread matching. For each square
cell integrate intersecting source pixel footprints (raster) or the
fixed supersampled transparent rendering (vector/hybrid). Area outside the
registered page contributes zero alpha. Raster pixels are piecewise
constant across their footprints; compute coverage by overlap area with
the mapped grid cell, not by nearest-center-only sampling. Vector/hybrid
render at a fixed four pixels per grid unit (4C × 4R transparent canvas),
with the same uniform placement, then aggregate the 4 × 4 samples per cell.
Record sampling policy/version and, for rendering, renderer version.
Do not add a matte, flatten onto white, or stretch the page to quantize it.

Normalize alpha to [0,1]. For cell coverage, sum area-weighted alpha
relative to the whole cell area. A cell is occupied if coverage is at
least 0.5 (including exactly half, using 1e-12 absolute numerical tolerance);
otherwise it is unstitched. For an
occupied cell, compute the area-and-alpha-weighted mean of the source's
sRGB-encoded R/G/B channels, normalized by its total alpha weight, then
round channels half-up to 8-bit integers. Alpha-zero RGB is irrelevant.
This is an explicit design-color sampling policy; it is not linear-light
colorimetry or material simulation. Flat opaque color is preserved.
Unstitched cells have RGBA (0,0,0,0); occupied cells have alpha 255 even
when the contributing artwork had partial alpha. Fully opaque white is
a stitch. A grid with no occupied cell is an error.

Persist one provisional sample pixel per stitch in `samples.png` and
sampling metadata; this intermediate is not the manufacturing PNG.
Bounds apply before renderer invocation and large allocations. Repeated
builds of identical input and configuration must produce the same grid
on the same supported dependency/renderer versions.

## Canonical color palette and grid

Only occupied samples participate in color reduction. If the distinct RGB
count is already within the requested maximum, retain all of those colors.
Otherwise initial policy is Pillow RGB MEDIANCUT on the occupied cell
samples in row-major order, with dithering disabled. Use assigned palette
centers and remove unused centers/duplicate RGB values. Do not diffuse
errors through the grid or change occupancy. Sort final unrestricted
palette entries lexicographically by integer (R,G,B), build zero-based
indices and remap cells. A smaller actual palette is valid.

The Grid Stage is the single owner of color assignment. Its versioned
`grid.json` contains the following fields (schema version 1):

| Field | Value |
| --- | --- |
| `schema_version` | integer 1 |
| `columns`, `rows`, `mesh` | integer dimensions and mesh |
| `requested_width_inches` | requested positive finite width |
| `source` | logical Artifact/Model/Realization/Stage/Product identity, representation and SHA-256 of consumed registered Product |
| `sampling` | registered page bounds, uniform placement, sampling policy and renderer version where applicable |
| `color_count_limit` | requested upper bound |
| `palette_source` | mode `rgb` or `thread`, with thread identity, provenance, version and content SHA-256 when mapped |
| `palette` | ordered entries: `index`, six-digit uppercase `rgb`, `count`, and mapped `code` and `name` when applicable |
| `cells` | array of R row arrays each of C integers |

Derived actual extents are C/mesh and R/mesh. The RGB string has no leading
hash. The cell value -1 is unstitched, never a palette index. Other values
are valid contiguous zero-based palette indices. Every palette entry must
be used; its count equals its occurrences. Counts sum to occupied cells.
Validate dimensions and bounds, counts, unique palette identities, color
cap and required provenance before export; malformed grids fail rather
than being repaired by exporters. Use deterministic UTF-8 JSON, stable
ordering and no wall-clock data, absolute local paths or process-specific
values.

## Local thread palette (11.3)

The optional palette file is UTF-8 JSON, a regular local Artifact-relative
file under normal managed path and realization input rules (no implicit
download, external URLs, symlink escape or global mutable palette).
Declare it as an optional, Realization-scoped file input of Grid and
fingerprint its bytes. A configured path that does not exist fails.
Default empty means unrestricted palette and no file required.

Version 1 has these fields:

```json
{
  "schema_version": 1,
  "brand": "Example (synthetic)",
  "version": "1",
  "provenance": "Synthetic demonstration data, not a manufacturer palette",
  "colors": [
    {"code": "A01", "name": "Red", "rgb": "D02030"},
    {"code": "B02", "name": "Blue", "rgb": "3050A0"}
  ]
}
```

Require nonempty brand/version/provenance, a nonempty color list with at
most 4096 entries, unique nonblank case-sensitive thread codes, nonblank
names and six-digit RGB hexadecimal strings (normalize to uppercase).
Reject malformed types, duplicate codes or missing fields. Duplicate
display RGB across different codes is permitted; it does not imply
different colors need be chosen. The operator supplies authorized data
and identifies its source/license in provenance. LAB does not certify
manufacturer accuracy, infer license from a code repository, bundle
manufacturer colors or download data. A local edit affects the Grid and
its dependent Products, not Sample or ARTWORK.

Reduce sample RGB colors as above, then convert centers and palette RGB
to CIE L*a*b* (sRGB, D65 reference white, standard 2-degree observer)
and choose minimum squared Euclidean Lab distance (CIE76). At equal
distance choose the lexicographically first exact code; compare in
float64 with absolute squared-distance tolerance 1e-12 for ties.
Merge multiple centers mapped to the same code; remove unused entries,
sort final palette by exact code and remap assigned cells. Thread
palette identity records brand, version, provenance and file digest.
Codes are strings (keep leading zeros), and display RGB comes from the
selected thread. Actual counts and cap apply after merging. No dithering
or deletion of isolated stitches. This is a baseline perceptual mapping
policy, not a claim of optimal matching. Compare against reference
conversion and assess the need for CIEDE2000 before changing this contract.
Keep optical/material calibration outside the initial Model.

## Stages and Products

Stage names and dependencies below are logical identities, not an
instruction that the engine must execute all of them for every request.

| ID | Stage | Dependencies / direct configuration | Products |
| --- | --- | --- | --- |
| 10 | `sample` | selected ARTWORK Product; mesh and width | `samples` (`samples.png`), `metadata` (`sampling.json`) |
| 20 | `grid` | sample; color count; optional palette path and content (11.3) | `grid` (`grid.json`) |
| 30 | `png` | grid | `artifact` (`artifact.png`), format `png` |
| 40 | `oxs` | grid (11.4) | `artifact` (`artifact.oxs`), format `oxs` |
| 50 | `preview` | grid (11.4) | `preview` (`preview.png`), selection `preview` |

Selection is explicit using existing BUILD syntax:
```sh
artifact build --realization needlepoint_default --product png
artifact build --realization needlepoint_default --product oxs
artifact build --realization needlepoint_default --product preview
```
Only PNG is available after 11.2; OXS and preview follow in 11.4. Maintain
the existing SVG default and existing SVG/3MF semantics; requesting an
unavailable format gives a concise selection error. Do not make OXS or
preview mandatory for a PNG request. Generalize supported explicit
selection and publication minimally: Product declaration and resolved
Realization govern format, not Model-specific CLI branches.

Persistent Stage paths use existing model/realization ownership.
At Artifact root publish `<realization>.png`,
`<realization>.oxs` and `<realization>-preview.png` respectively.
The preview selection denotes a distinct Product purpose, not a
filename extension; both exact and preview are PNG-encoded. Selection,
publication and path safety must preserve existing SVG and 3MF
compatibility and reject ambiguous bindings/collisions. If a generic
declaration needs additional naming metadata, define it at the Product
boundary and test it. Update ARCHITECTURE and CLI README alongside
implemented publication support, not as a claim here of existing behavior.

Dependency fingerprints ensure mesh/width/source changes invalidate
Sample and descendants; color count or palette edits invalidate Grid
and descendants only; a single export request never executes sibling
exporters. Missing/stale Products use ordinary incremental realization.
Retain authoritative inputs and prior valid Products per existing
failure semantics; do not publish an incomplete or invalid new Product.

### Exact PNG

Lossless RGBA PNG, dimensions exactly C × R; each occupied index becomes
its palette RGB with alpha 255, unstitched becomes (0,0,0,0). No
interpolation, symbols, grid lines, scale-up, selected cloth background
or printer color transform. Physical size is defined by grid metadata
and mesh, not a PNG viewer's default DPI. Do not rely on optional PNG
resolution metadata for alignment or manufacture.

### Sharing preview

An independent RGBA PNG at exactly 8C × 8R produced by integer
nearest-neighbor replication of each authoritative color/alpha cell
(8 × 8 pixels). No cell lines, text, symbols, separate palette mapping,
cropping or resizing. This is for visual inspection and sharing;
never substitute it for the exact-grid Product.

### Open Cross Stitch (OXS)

Target the published [OXS v1.0 basic XML
format](https://www.ursasoftware.com/OXSFormat/), limited to full-stitch
locations. Emit a UTF-8 XML chart with properties, palette, fullstitches
and empty backstitches. Use a standard-library XML writer for escaping.
Set chartwidth=C, chartheight=R, stitchesperinch=M, stitchesperinch_y=M,
palettecount=actual number of stitched colors. Include LAB software
identity; do not invent author or copyright. Palette indices start at
one for stitches: internal index i translates to i+1. Palette index 0
represents white cloth for display only and is not counted as a stitch
color. Include matching six-character RGB and printcolor. For mapped
entries use brand + space + exact code as number and thread name as
name; for unrestricted RGB use the six-character code for number and
name. Emit exactly one `stitch` per occupied cell in row-major order
inside `fullstitches`; x=column, y=row, palindex=i+1. Use zero-based
top-left coordinates as LAB's initial convention; establish successful
independent-editor interchange with the boundary fixture before accepting
11.4. Never emit a stitch for a transparent cell or index zero. No
backstitch, partial stitch, bead, symbol-font or technique-specific
extension. Do not claim compatibility with every editor.

Asymmetric schema/coordinate acceptance fixture, 3 columns × 2 rows
at 18 mesh: palette index 0 = red (FF0000), index 1 = white (FFFFFF), in sorted RGB order. Internal rows
`[[1, -1, 0], [0, 1, -1]]`. The exact PNG has an opaque white upper-left
pixel and two transparent cells. Expected OXS fullstitch triples
(x,y,palindex), in order: (0,0,2), (2,0,1), (0,1,1), (1,1,2).
The chart is not transposed or mirrored and contains four stitches, color
counts 2 and 2, and two unstitched cells. White cloth may be rendered
visually as white; it remains different from a white stitch. Verify the
distinction using selection/counts in an independent editor.

## Verification and non-goals

Follow the repository RED/GREEN/VERIFY workflow and the slice boundaries
in CHANGEPLAN. Verify new behavior in ordinary standalone and Library
contexts, including independent Realizations, selective builds,
parameter annotations, fingerprint invalidation, invalid-input diagnostics,
unchanged originals and prior ARTWORK/SHAPE/COIN workflows. Use the
comparison cases in TECHNICAL_STUDY before claiming conversion quality.
The operator must independently open OXS and compare against the grid
and exact PNG, recording application/version and limitations.

Physical fidelity to a scanned canvas, camera/scanner registration,
actual mesh intersection detection, compensation/warping, direct inkjet
calibration, thread consumption, half/tent-specific pattern metadata,
symbol charts/PDF, CSV schedules, additional chart formats, and optional
automatic confetti cleanup are not in the initial contract. An
interchange full stitch denotes a logical cell, not a required physical
cross-stitch technique. Preserve the grid as an input to future
calibrated manufacturing derivatives.
