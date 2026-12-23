# NEEDLEPOINT Model

## Status and scope

Normative contract for CHANGEPLAN Phase 11. Initial specification from 11.1;
11.2 implemented at `064e46d02e2faa1bcbddd3568ed7742025c978e8`. This
revision defines the expanded 11.3 quality boundaries and preserves the
implemented baseline. Quality diagnostics and optional edge-preserving sampling were operator-verified in 11.3a/b. Local thread mapping was operator-verified in 11.3c. Optional spatial refinement is delivered in 11.3d for verification.
Local thread matching, spatial refinement and profiles are implemented;
11.3e accepted by the operator. OXS and preview are delivered in 11.4
for local verification, not yet independent editor acceptance. Resolve
candidate policy and Product contracts before corresponding RED.

NEEDLEPOINT converts one registered ARTWORK page into a physically
dimensioned, color-limited rectangular lattice of full-stitch locations.
The lattice is authoritative; exact PNG, OXS and sharing preview are
independent Products of the same grid. An unstitched cell is not a white
stitch. Stitchability and recognizable feature retention are quality
attributes alongside perceptual color fidelity. This is a design for
counted-stitch work, not a simulation of thread or a registered print
aligned to a particular physical canvas.

## Ownership and dependencies

- ARTWORK owns source interpretation/registration; NEEDLEPOINT owns the
  grid, mesh, analysis, preprocessing, sampling, color reduction, optional
  thread matching and spatial refinement, quality diagnostics and export.
  Neither SHAPE nor COIN participates. Do not call another Model's Stages,
  mutate the source or create a separate Artifact for a conversion.
- The registered-input boundary (currently Sample) consumes exactly one
  explicit Product dependency:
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
configuration mode of color assignment, not a separate Model or Variant.
Processing policies may use ordinary Model parameters and Features; see
Processing responsibilities and profiles below.

| Parameter | Type | Default | Contract |
| --- | --- | --- | --- |
| `needlepoint_mesh` | integer | 18 | 1–100 nominal stitch locations per inch, same in both directions |
| `needlepoint_width` | finite real | 5.0 | Requested horizontal design extent in **inches**, strictly positive |
| `needlepoint_color_count` | integer | 12 | Upper bound on distinct stitched colors, 1–256; not a demand to invent colors |
| `needlepoint_profile` | string | "custom" | Named profile supplies derived policy defaults (below) |
| `needlepoint_sampling` | string | derived ("area" in custom) | Area baseline or opt-in "edge-preserving"; explicit value overrides profile |
| `needlepoint_palette` | string | "" | Empty for unrestricted RGB; otherwise Artifact-relative local JSON palette path |
| `needlepoint_refinement` | string | derived ("none" in custom) | "none", "conservative" or bounded "auto"; explicit value overrides profile |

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

## Baseline sampling and unstitched cells

The 11.2 baseline sampling policy remains the default for unchanged
configuration. Sampling precedes all color reduction and thread matching. For each square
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

Persist one provisional baseline sample pixel per stitch in `samples.png` and
`sampling.json`; the chosen sampling policy is separately persisted in
`selected.png` and `selected-sampling.json`. In area mode both pairs are
byte-identical. Neither is the manufacturing PNG. Grid consumes the selected
pair; Quality always consumes the original baseline pair.
Bounds apply before renderer invocation and large allocations. Repeated
builds of identical input and configuration must produce the same grid
on the same supported dependency/renderer versions.

## Canonical color palette and grid

For the baseline policy, only occupied samples participate in color reduction.
If the distinct RGB
count is already within the requested maximum, retain all of those colors.
Otherwise initial policy is Pillow RGB MEDIANCUT on the occupied cell
samples in row-major order, with dithering disabled. Use assigned palette
centers and remove unused centers/duplicate RGB values. Do not diffuse
errors through the grid or change occupancy. Sort final unrestricted
palette entries lexicographically by integer (R,G,B), build zero-based
indices and remap cells. A smaller actual palette is valid.

The Grid Stage is the single owner of the authoritative final indexed color
assignment. Upstream candidates may be provisional, never manufacturing
authorities. Its versioned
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
| `profile` | optional versioned named profile and effective requested policies; absent for ordinary custom mode |
| `refinement` | optional applied versioned policy and change counts; absent for unchanged baseline |
| `refinement_selection` | optional two-candidate decision, evidence and outcome for auto refinement |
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

## Local thread palette (11.3c)

The optional palette file is UTF-8 JSON, a regular local Artifact-relative
file under normal managed path and realization input rules (no implicit
download, external URLs, symlink escape or global mutable palette).
Grid declares the optional, Realization-scoped `thread_palette` file input
using `needlepoint_palette`; normal input planning materializes it under
the consuming Realization as `thread-palette.json` and fingerprints the
source bytes. The authored file must not be the generated materialized
copy. A configured missing or nonregular file fails. Require a local
relative .json path; reject traversal, absolute paths and URLs. Flat
Artifact ownership rejects symlinks; legacy workspace path resolution
continues to follow existing engine rules.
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
Reject malformed types, duplicate codes, duplicate JSON fields, unknown
fields or missing fields; the UTF-8 file is bounded at 4 MiB. Duplicate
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
palette identity records `mode = "thread"`, `brand`, `version`,
`provenance`, lowercase hex `sha256` of the exact file bytes, and
`matching = "cie76-nearest-code-v1"`. Unrestricted mode retains exactly
`{"mode": "rgb"}`. Both modes remain schema version 1. Validation of a
persisted Grid requires thread code order and unique identities, nonblank
names, canonical RGB and provenance; exports need no access to the
authored palette to interpret an already validated Grid.
Codes are strings (keep leading zeros), and display RGB comes from the
selected thread. Actual counts and cap apply after merging. No dithering
or deletion of isolated stitches in this baseline mapping operation. This is a baseline perceptual mapping
policy, not a claim of optimal matching. Compare against reference
conversion and assess the need for CIEDE2000 before changing this contract.
Keep optical/material calibration outside the initial Model.

## Processing responsibilities and profiles (11.3)

The logical flow is registered ARTWORK → analysis/preprocessing → spatial
sampling → color reduction/optional thread mapping → optional spatial color
refinement → canonical Grid. Quality diagnostics observe the grid and
appropriate reference inputs. Exports consume only the authoritative Grid.
These are responsibilities, not mandatory new Stage names, ordinals,
or a second orchestration system. Reuse the existing declarative
StageSpec, ProductSpec, parameters, optional InputSpec, Feature
participation and dependency/fingerprint machinery. Persist intermediate
Products only where a meaningful consumption, inspection or reuse boundary
justifies one. Define their exact identities, schemas and invalidation
rules before corresponding RED; do not redesign the engine for NEEDLEPOINT.

### Invariants across processing policies

- Preserve registered page, aspect, origin, uniform fit, grid dimensions,
  orientation and baseline occupancy. For candidate color preprocessing or
  sampling, derive occupancy independently from unchanged source alpha and
  registered physical fit. Color filters cannot create a matte, turn
  transparent into white, delete stitches or change silhouette. Hidden RGB
  must not influence any occupied assignment. Hybrid layers stay registered.
- Operate on derived NEEDLEPOINT data, never rewrite customer originals,
  canonical ARTWORK or another Realization. All color-reduction, thread
  assignment and refinement policies respect the configured color cap and
  allowed palette; the final grid alone defines positions, palette and counts.
- Preserve the exact 11.2 area/alpha and occupied-only MEDIANCUT, no-dither
  path for unchanged configurations. This is the reference, not a guarantee
  of reconstructing source details below stitch resolution.
- New processing modes initially opt-in and deterministic with bounded
  resource use. Version effective policies and any material implementation
  choices; persist enough provenance to interpret/reproduce a grid on the
  same supported toolchain. No hidden random choice, unbounded iteration,
  silent fallback, implicit cloud service or new mandatory dependencies.
  If metadata contracts change, define compatible reading/versioning
  before changing exporters or validators.

### Preprocessing and sampling

Parameter `needlepoint_sampling` accepts `"area"` (default;
`area-alpha-srgb-v1`) or `"edge-preserving"`
(`edge-preserving-subcell-v1`). Both preserve the baseline grid geometry,
uniform registration, and exact binary occupancy of the original area
sample. ARTWORK remains immutable. The candidate algorithm is:

1. Compute alpha-weighted visible sRGB on a 2C × 2R half-stitch lattice
   by exact raster integration or aggregation of the existing 4C × 4R
   vector/hybrid render. The baseline is computed exactly as before.
2. Smooth visible subcell colors by alpha-weighted 3 × 3 local filtering:
   center weight four, orthogonal two, diagonal one. Include a neighbor
   only if its RGB Euclidean distance is at most 24; never change alpha.
3. Within each stitch, compare the four smoothed subcell colors. Each
   visible subcell anchors a cluster of colors within distance 24.
   If any visible pair differs by more than 48 and the best-supported
   cluster covers at least half of the visible alpha, choose that
   cluster's weighted mean. Otherwise use the smoothed weighted mean
   of all visible subcells. Equal support uses first row-major anchor
   (absolute tolerance 1e-12); this can cause directional tie bias.
4. Round selected sRGB half-up; preserve the baseline alpha and canonical
   transparent black. Do not restore below-threshold strokes, add matte,
   or change page placement.

The subcell lattice is bounded at one million cells (four times the
existing grid cap); the vector/hybrid render limit is unchanged.
No extra renderer pass or new dependency is required. The versioned
sampling-policy string records these fixed rules. Sample mode changes
rebuild Sample and descendants; color-limit changes only rebuild Grid
and its descendants. Existing builds acquire the two new Products on
their next applicable build. Neither stronger text legibility nor lower
confetti is guaranteed; compare against the area baseline with identical
mesh, width and color cap. No automatic profile selection, thread matching,
or post-quantization cleanup is introduced here.

### Spatial color refinement (11.3d)

Parameter `needlepoint_refinement` accepts `"none"` (custom default),
`"conservative"`, or `"auto"` (see Profiles below). Only Grid consumes it after occupied-only color
reduction and optional thread matching. The unchanged configuration
retains the pre-11.3d Grid/PNG schema and bytes. Enabled mode uses a
single bounded synchronous pass over the immutable initial indexed
grid and selected Sample RGB (area or edge-preserving according to the
chosen sampling mode). ARTWORK and Sample remain immutable.

The versioned `conservative-confetti-v1` policy is deliberately narrow:

1. Label all same-index occupied 8-connected components once. Only
   components with one or two cells are candidates. Retain diagonal
   two-cell components, all components with three or more cells, and
   any candidate with a cardinal neighbor outside the lattice or
   unstitched (protect silhouettes and transparent holes/counters).
2. Count each cardinal boundary contact from a candidate to another
   component once. Only a target component of at least three cells
   in the original grid is eligible. A single target must account for
   at least 75% of all candidate boundary contacts and touch every
   candidate cell by a cardinal edge. Prefer greatest contact count,
   then earliest component label (row-major discovery order); the
   75% requirement rules out competing eligible ties.
3. Compare in float64 CIE76 using the shared sRGB-to-Lab conversion.
   The original and target palette colors must be at most 18 apart.
   For each candidate-to-target contact the two selected Sample RGB
   colors must also be at most 18 apart. For every candidate cell,
   the distance from its selected Sample RGB to the target palette
   color minus its distance to the current palette color must not
   exceed four. This bounds additional local error and protects
   stronger sampled-color differences, even under restricted thread
   mapping. Threshold equality is included.
4. Reassign the entire eligible component to its target index. All
   decisions read the unchanged pre-pass grid, so there is no cascade
   or repeated iteration. Do not create/delete occupied cells, add
   palette entries, alter dimensions, or modify the registered input.
   Remove unused palette entries, preserve the existing order of
   retained identities (RGB or exact thread code), reindex and
   recompute exact counts before persisting the canonical Grid.

The algorithm is linear in the bounded lattice size, with iterative
component traversal and at most eight neighbors per position. A
single pass uses linear storage for labels, counts and selected colors;
no new dependencies, dithering, OCR or semantic detection. The
thresholds are conservative initial engineering choices; low-contrast
intentional marks can still be lost and high-contrast confetti can
remain. No guarantee of optimal stitchability or lower perceptual error.

Enabled Grid JSON includes `refinement` with exactly
`policy = "conservative-confetti-v1"`, `merged_components` and
`changed_cells` (nonnegative integers, including zero when nothing
qualified). Validate counts such that merged_components <= changed_cells
<= 2 × merged_components, and changed_cells <= occupancy. Absence means
the original no-op mode and preserves compatibility with prior schema
version 1 Grids. Quality copies the optional refinement provenance and
continues to compare the resulting Grid against the unchanged area
Sample. Exporters consume only the final Grid, never independently
apply cleanup. Changing refinement mode invalidates Grid and
descendants but not Sample or its ARTWORK producer.

### Quality diagnostics (11.3a)

The operator must be able to compare alternative conversions against a
fixed reference without changing the manufacturing Product. Persist a
versioned, deterministic diagnostic Product using ordinary Stage ownership
and provenance (source and Grid identities/digests, dimensions, color
limit, effective policies, metric version and relevant reference identity).
Diagnostics are independent downstream consumers of the Grid and required
reference data; not prerequisites of PNG, OXS or preview. The diagnostic
Stage `quality` (ID 60) depends directly on `sample`
and `grid`; its Product `report` is canonical `60-quality/quality.json`
within the selected NEEDLEPOINT Realization. `artifact build --realization
needlepoint_default --product quality` plans that closure, does not
request PNG or other exporters, and makes the report current using
ordinary fingerprints. The Product has no Artifact-root convenience
copy. `--stage quality` can independently inspect already available
dependencies. Full Realization rebuilds retain the ordinary full-graph
semantics. CLEAN removes the report with its Realization. No new
configuration parameter or processing mode is introduced.
No wall-clock data or absolute paths in reproducible metrics; timing and
resource observations belong in benchmark records.

At minimum report and test these metric semantics:

| Measurement | Meaning |
| --- | --- |
| Occupancy | C × R, occupied and unstitched counts; mismatch count against the fixed baseline mask when comparing candidates |
| Palette | Actual used identities, counts and cap; per-color population distribution and unused/rare-color observations |
| Components | Per-palette-index connected components over occupied cells, separately for cardinal (4) and cardinal-plus-diagonal (8) neighbors; count and size distribution |
| Orphans / small islands | Singleton components and two-cell components, separately by connectivity; report counts and fractions of occupied cells attributable to these sizes (not all are defects) |
| Fragmentation | Total component count and mean component size (occupied cells / component count), per connectivity |
| Boundaries | Number of horizontal/vertical neighboring occupied unlike-index pairs counted once; report occupied/unstitched transitions separately, including lattice perimeter for silhouette comparison |
| Perceptual error | Compare occupied final palette RGB to a fixed pre-refinement reference (baseline area/alpha sampled RGB on the same lattice); report mean and upper-tail CIE76 distance, with matched-cell count; no unstitched/hidden RGB contribution |
| Feature retention | Explicit synthetic masks or operator-designated crops for strokes, counters, dots and other important structures; compare expected labeled features and record observed legibility, not a claim of semantic OCR |

Use raw counts and normalized fractions with explicit denominators; for
a zero denominator emit a documented unavailable result rather than an
invented ratio. Reject incompatible page/dimension comparisons; flag any
occupancy mismatch, compare only jointly occupied cells for color error.
Version any thresholds or metric changes; the same metric definitions
apply to baseline and candidate. No single metric establishes visual
quality, and reducing component count is not sufficient acceptance.
Diagnostic failure must not silently mutate a valid Grid.

#### Report schema version 1

The deterministic JSON report uses `metric_version = "stitch-quality-v1"`.
Top-level fields and meanings:

| Field | Contents |
| --- | --- |
| `schema_version`, `metric_version` | Schema integer 1 and metric policy string |
| `columns`, `rows`, `mesh`, `requested_width_inches` | Same as validated Grid |
| `source`, `sampling`, `reference_sampling` | Grid and baseline Sample's registered source/placement/policy metadata |
| `grid` | Logical identity (Artifact, Model, Realization, Stage, Product) and SHA-256 of consumed Grid JSON |
| `reference.samples`, `reference.metadata` | Logical identities and SHA-256 of consumed Sample PNG and metadata JSON |
| `color_policy`, `color_count_limit`, `palette_source` | Baseline occupied-RGB MEDIANCUT/no-dither policy or `occupied-rgb-mediancut-no-dither-cie76-thread-v1`, configured cap and Grid palette provenance |
| `profile`, `refinement_selection` | Optional Grid named profile, effective requested policies and bounded automatic decision evidence |
| `refinement` | Optional Grid applied refinement policy and merged component / changed cell counts; absent in baseline |
| `occupancy` | Total, occupied, unstitched, reference_occupied, mismatch_count (exclusive-or of masks) |
| `palette` | Used_count, unused_count (always zero for a valid Grid), rare_max_stitches (2), rare_indices and canonical entries plus fraction of occupied cells |
| `components.4`, `components.8` | Component_count, mean_component_size, size_distribution (ascending size/count pairs), singleton_components, singleton_cell_fraction, two_cell_components, two_cell_fraction, and by_palette (canonical index order with count and distribution) |
| `boundaries` | Occupied_color_edges and occupied_unstitched_edges, undirected cardinal boundaries counted once; the region outside the lattice is unstitched |
| `color_error` | Metric CIE76, matched_cells, mean, p95 (nearest rank: sorted distance at ceil(0.95 × matched_cells), 1-based); null mean/p95 if no matched cells |
| `feature_retention` | Status not_evaluated unless explicit feature evidence is available; 11.3a verifies synthetic labeled features in benchmarks and records visual operator review separately |

Component fractions have occupied-cell denominators: singleton count
divided by occupancy, or twice the two-cell component count divided
by occupancy. Mean component size is occupancy divided by component
count. Rare colors mean one or two stitches across the whole Grid,
not a prescription to remove them. Component analysis uses an iterative
bounded traversal; transparent cells never connect colors. Validate
Grid and Sample metadata, dimensions, registered source and layout
compatibility before comparison. Sample alpha must be binary with at
least one occupied cell; ignore RGB at zero alpha when measuring
error. The reference is the unchanged 11.2 sample until later policies
explicitly provide a separate baseline Product. CIE76 uses float64
sRGB linearization, D65 white, 2-degree observer and Euclidean Lab
distance. Exact agreement has zero error. The report is descriptive,
not a quality score or a cleanup command. No automatic text analysis,
feature detection or inferred legibility is claimed.

### Profiles and decision policy (11.3e)

`needlepoint_profile` is an ordinary Model parameter. Profiles provide
derived defaults for the existing sampling/refinement parameters using the
Model's `derived.py` registry and existing Resolver precedence. Any
explicit value from an applicable configuration layer wins over the
derived default, including explicitly choosing area or none. Do not merge
profile overrides into authored TOML or add separate Variants or Stages.

| Profile name | Default sampling | Default refinement | Intent |
| --- | --- | --- | --- |
| custom (default) | area | none | Preserve existing default and manually selected policies |
| baseline | area | none | Named reference for comparisons |
| photographic | area | conservative | Gentle small-island cleanup |
| graphic | edge-preserving | none | Try to retain coherent high-contrast edges, without cleanup |
| auto | area | auto | Compare unrefined assignment and one conservative candidate |

Profiles do not choose mesh, width, color count, a thread palette,
background processing or source representation. `illustrative` is
deferred because a stronger distinct policy is not yet validated.
Graphic and photographic are opt-in intentions, not semantic
classification. Changing profile with identical effective sampling
rebuilds Grid and descendants for profile provenance without invalidating
Sample; changing effective sampling rebuilds Sample and descendants.
All existing explicitly authored sampling/refinement values remain
valid. To reproduce original conversion, use custom or baseline and
remove any explicit overrides (or set area and none explicitly).

#### Bounded automatic refinement

Effective `needlepoint_refinement = "auto"` (whether supplied by
profile or directly) evaluates only two indexed assignments: the
initial Grid assignment after color reduction/thread mapping, and the
existing single-pass conservative candidate. Quantization and thread
matching run once; no alternate sampling modes, palette search,
semantic analysis, or new iteration. The chosen sampling policy is
not changed by auto.

Both assignments must preserve the area reference occupancy. Read
the fixed baseline Sample from the same registered Product and matching
layout, validate its metadata, canonical alpha and dimensions. Compute
mean and nearest-rank p95 CIE76 against this reference for both
assignments through the same color summary as Quality.
Choose the conservative candidate only if it merges at least one
component and its mean increases by at most 0.05 and its p95 increases
by at most 0.10 CIE76 units. Otherwise retain the initial assignment.
The thresholds are absolute, inclusive, versioned engineering choices
motivated by the accepted Cuervo comparison; not empirically optimal.
The candidate's existing per-cell contrast, occupancy, component-size
and error protections remain in force. The process uses the bounded
existing grid, at most one extra refinement candidate and two color
summaries; no second renderer or dependency build. Only the final Grid
is persisted; no intermediate candidate Products.

Grid schema version 1 remains backward compatible. For named profiles
(and custom mode with explicit auto), add `profile` containing
`name`, `version = "needlepoint-profiles-v1"`, and effective
`sampling` and requested `refinement` policy strings. For auto,
add `refinement_selection` containing exactly:
`policy = "bounded-refinement-selection-v1"`, `selected` (none or
conservative), `reason` (no-eligible-components, color-error-budget,
or merged-within-color-error-budget), `candidate_merged_components`,
`candidate_changed_cells`, `baseline_mean`, `baseline_p95`,
`candidate_mean`, and `candidate_p95`. The applied `refinement`
metadata is present only if the conservative candidate is selected
(or explicitly requested). Validate policy consistency, numeric bounds,
candidate counts, decision reason, and applied refinement counts.
Quality reproduces the optional provenance fields, with its unchanged
area-reference metrics. Custom mode without auto adds no profile
fields and preserves old default/custom Grid bytes. No automatic
semantic or feature-importance guarantee; compare lossless crops,
component counts, and color error before preferring any profile.

## Stages and Products

Stage names and dependencies below are the implemented baseline and
planned export boundaries, not an instruction that the engine must execute
all of them for every request. 11.3 may add or refine declared dependencies
at demonstrated reuse boundaries; preserve canonical Grid identity and
export dependency semantics.

| ID | Stage | Dependencies / direct configuration | Products |
| --- | --- | --- | --- |
| 10 | `sample` | selected ARTWORK Product; mesh, width, sampling mode | `samples` (`samples.png`), `metadata` (`sampling.json`), `selected` (`selected.png`), `selected_metadata` (`selected-sampling.json`) |
| 20 | `grid` | sample; color count; optional palette path and content; effective refinement mode and profile provenance | `grid` (`grid.json`) |
| 30 | `png` | grid | `artifact` (`artifact.png`), format `png` |
| 40 | `oxs` | grid | `artifact` (`artifact.oxs`), format `oxs` |
| 50 | `preview` | grid | `preview` (`preview.png`), selection `preview` |
| 60 | `quality` | sample and grid | `report` (`quality.json`), diagnostic selection `quality` |
| 70 | `palette` | grid | `palette` (`palette.pdf`), publication selection `palette` |

Selection is explicit using existing BUILD syntax:
```sh
artifact build --realization needlepoint_default --product png
artifact build --realization needlepoint_default --product quality
artifact build --realization needlepoint_default --product oxs
artifact build --realization needlepoint_default --product preview
artifact build --realization needlepoint_default --product palette
```
PNG is available after 11.2, quality diagnostics after 11.3a; 11.4 adds OXS and preview. Maintain
the existing SVG default and existing SVG/3MF semantics; requesting an
unavailable format gives a concise selection error. Do not make OXS or
preview mandatory for a PNG request. Generalize supported explicit
selection and publication minimally: Product declaration and resolved
Realization govern format, not Model-specific CLI branches.

Persistent Stage paths use existing model/realization ownership.
At Artifact root publish `<realization>.png`,
`<realization>.oxs`, `<realization>-preview.png` and
`<realization>-palette.pdf` respectively.
The preview selection denotes a distinct Product purpose, not a
filename extension; both exact and preview are PNG-encoded. Selection,
publication and path safety must preserve existing SVG and 3MF
compatibility and reject ambiguous bindings/collisions. OXS uses manufacturing format `oxs`; preview uses ProductSpec's
non-manufacturing `publication_selector` so it is selected independently
of exact PNG. BUILD rejects ambiguous PNG/preview publication names when
two applicable Realizations would claim the same file. CLEAN removes
these convenience files only for owning Models. Explicit Product builds
publish their selected convenience file; a complete Realization rebuild
retains existing PNG convenience publication and realizes all canonical
Stages. Existing SVG/3MF defaults are unchanged.

Dependency fingerprints ensure mesh/width/source changes invalidate
Sample and descendants; color count or palette edits invalidate color
assignment and descendants, not registered ARTWORK or color-independent
sampling/preprocessing. Profile or policy changes invalidate the earliest
consuming operation and its dependent Products. Quality diagnostics
are not mandatory for export; a single export request never executes
sibling exporters. Missing/stale Products use ordinary incremental realization.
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

### Printable palette key (11.5)

The independent `palette` Stage reads and validates Grid only. It publishes
a US Letter PDF with vector RGB swatches, zero-based canonical palette
indices, RGB hex, occupied stitch counts and fraction of occupied stitches
(displayed as rounded percentage). Catalog mode includes brand/version
and exact code/name as printable text; characters outside WinAnsi or
nonprintable characters are displayed as visible escapes rather than
silently substituted. Unrestricted RGB is explicitly identified as not
assigned to manufacturer threads. Include actual lattice dimensions, mesh,
physical extent, used count, total occupied and unstitched cells. White
stitches count normally; unstitched cells are excluded from palette entries.
Long palettes paginate and repeat headers. Use ReportLab with invariant
metadata; no wall-clock dependency, no independent palette mapping or
thread length estimate. PDF swatches encode the source display RGB and
do not imply calibrated printer or thread color. PDF symbols/charting
remain separate future capabilities.

`--product palette` uses the same Product publication selector mechanism
as preview. No new parameter, no change to existing Grid schema,
sampling, exact PNG, OXS, preview or quality metrics. CLEAN removes owned
palette convenience files; a normal full rebuild realizes all canonical
Stages and retains the prior exact PNG convenience behavior.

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
symbol charts/PDF, CSV schedules and additional chart formats are outside
Phase 11. Optional evidence-led confetti reduction is active 11.3d scope;
mandatory or unconditional cleanup is not. An
interchange full stitch denotes a logical cell, not a required physical
cross-stitch technique. Preserve the grid as an input to future
calibrated manufacturing derivatives.
