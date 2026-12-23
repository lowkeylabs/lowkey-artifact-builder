# NEEDLEPOINT technical study — baseline and expanded Phase 11

Non-normative research and decision record, 2026-12-22. LAB baseline
`ade68b258dd5edd91caef06302990d16bbeab630`. The accompanying
DEFINITION.md governs the normative contract, including the later 11.3
quality expansion. The following initial source survey is retained as a
historical record; the extension below distinguishes observed results
from untested alternatives. The study reviewed
actual candidate source files, declared dependencies and licenses, not
just README feature lists. Source review is not execution: algorithms
have not yet been benchmarked against operator artwork, Python 3.14
runtime compatibility has not been tested, and no editor import is
claimed. The comparison protocol below is part of the subsequent
operator-managed verification.

## 1. Candidate implementation review

### trifun-stitch-cli — preferred baseline for grid and color reduction

Repository: [Zine1993/trifun-stitch-cli](https://github.com/Zine1993/trifun-stitch-cli).
License: MIT, copyright (c) 2026 trifun. Inspected files (Git blob IDs
identify reviewed content independently of moving branches):

| File | Blob |
| --- | --- |
| `src/trifun_stitch/core.py` | `2d6546d7964679f6c200aeeb8f862f10b4383727` |
| `src/trifun_stitch/export.py` | `55e944e7d9d6f1d3beeb4f005ce18d06763c4935` |
| `PROVENANCE.md` | `32c035c3ce6f962582c09fd84089851f9c054c64` |
| `pyproject.toml` | `e63a900ea00964f1d3fe900fea0a004f1b4df506` |

Actual implementation observations:

- Separately averages the alpha mask with BOX, classifies alpha 128 and
  above as occupied, quantizes only retained cells using Pillow
  MEDIANCUT without dithering, sorts reduced colors and uses a separate
  unstitched value. Grid and legend/counts are explicit.
- An optional custom JSON thread palette maps reduced colors by
  Euclidean Lab distance and merges duplicate thread selections.
- Exact PNG and a nearest-neighbor 8× preview are separate outputs.
  The PDF renderer is not necessary for LAB.
- RGB conversion composites the image against white before LANCZOS
  resizing. This can produce lighter color at semi-transparent edges,
  even when the cell's visible artwork was a saturated color.
  Its resizing/physical width conventions and global Pillow image
  limit management are not LAB contracts.
- The declared package uses Pillow 12.1.0 and fpdf2; the project
  provenance records independent code and no original proprietary
  website or manufacturer palette data.

Recommendation: use this implementation as the primary behavioral
reference, especially its occupied-only quantization, deterministic
indexed results, custom palette and separate exact PNG. Implement the
LAB contract in ordinary Stages; correct alpha-edge behavior and
preserve registered source placement rather than transplanting CLI,
image intake, PDF, dependency pins or resource-limit behavior.
Do not require this package at runtime.

### StitchIt — reference for perceptual matching and cleanup

Repository: [girdeux31/StitchIt](https://github.com/girdeux31/StitchIt).
License: MIT, copyright (c) 2018 Paul Makes Stuff.

| File | Blob |
| --- | --- |
| `src/stitchit/image.py` | `f7f9d1c7718b19e2a26783fc83f7201b31a0e30e` |
| `src/stitchit/pattern.py` | `4b8d746c4d105b19b794843927bc434282da0704` |
| `src/stitchit/chart.py` | `7131f36a4baba72249d81c2b92e05c81e01de37d` |

The implementation reduces an image using predominant colors and a
thread palette, uses palette-based quantization, and has a perceptual
CIEDE2000 path using scientific image tools. Pattern work includes
background inference from borders, isolated-stitch/confetti cleanup
and optional backstitch/chart concepts. These address useful
needlework concerns but are not equivalent to a source-preserving
registered alpha mask. Guessing background from a border could turn
authored white into bare cloth; eliminating islands could remove
intentional fine detail. Manufacturer palette provenance requires a
separate determination beyond the source license.

Recommendation: use as a comparison for mapping quality and isolated
stitch diagnostics. Do not adopt inferred background removal, mandatory
cleanup, backstitch logic, chart runtime, bundled thread data or
additional dependencies in the baseline. The revised roadmap evaluates
opt-in, detail-protected confetti editing during 11.3d; this is not a
recommendation to transplant the existing cleanup implementation.

### CrossStitchApp — comparison for area sampling and clustering

Repository: [Katze-Schwarz/CrossStitchApp](https://github.com/Katze-Schwarz/CrossStitchApp).
License: MIT, copyright (c) 2025 Katze Schwarz.

| File | Blob |
| --- | --- |
| `src/cross_stitch_generator.py` | `e18c512432b6808affc1d285352acf86f16826d5` |

Code uses OpenCV area resizing, MiniBatchKMeans with a fixed random
state, Lab conversion and CIEDE2000 matching to a reference palette.
This is a relevant alternative to histogram/median-cut reduction,
especially with gradients. The conventional OpenCV color image read
does not preserve the alpha channel in that path; the generated
clustered image and matched thread list are distinct, so color parity
between all exports would need attention. OpenCV, scikit-learn,
scikit-image and Qt GUI would substantially broaden LAB's stack.

Recommendation: compare area-resampling/clustering outcomes; do not
make these dependencies or a GUI necessary. Preserve alpha, common
registration, deterministic counts and one authoritative palette/grid
in LAB. No decision to adopt a clustering algorithm or any palette
dataset from this repository.

### Embroiderly — interoperability target only

Repository: [embroidery-space/embroiderly](https://github.com/embroidery-space/embroiderly).
GPL-3.0-or-later source; use an independent installed compatible
application for OXS import testing. Do not incorporate or translate
its implementation into LAB. It is an external editor, not a Python
runtime dependency. Record the actual application build/version,
supported format and platform during 11.4.

Ursa Software's [published OXS format specification](https://www.ursasoftware.com/OXSFormat/)
was reviewed for the UTF-8 chart structure, dimensions and stitches
per inch, palette/cloth distinction, full stitches and XML attribute
names. The LAB definition deliberately implements only the basic
full-location subset. Use the asymmetric 3 × 2 fixture in DEFINITION.md
to verify the chosen zero-based top-left convention against the real
importer, not merely against LAB's own XML reader. The published
examples alone do not establish successful interchange with every
possible coordinate convention or editor.

## 2. Fit with current LAB

HEAD's `pyproject.toml` requires Python 3.14+, Pillow 12.3+,
NumPy 2.5.2+ and SciPy 1.18+. LAB already has an external Inkscape
wrapper and registered canonical SVG generation. The initial plan
does not require new Python dependencies or any third-party needlework
package; use the established local renderer for supported vector/hybrid
pages. No claim that candidate packages can be installed in LAB's
environment. The operator must verify the actual implementation in
the existing toolchain.

Relevant HEAD architecture and code reviewed:

- ARTWORK definition and Model: `raster_source/svg`, `vector/svg`,
  `hybrid_source/svg` provide the canonical registered inputs.
  Embedded normalized bitmap and native vector paths have shared page
  coordinates; do not normalize the vector and PNG separately. Raster
  Source does not promise generic SVG-to-bitmap interpretation.
- Model specs/validation: ordinary Model, Variant, Product, Input and
  Stage declarations with persistent output identity.
- Planner has representation-specific ARTWORK dependency selection
  and SHAPE companion Products; explicit selection of one canonical
  producer for NEEDLEPOINT may require a small general adaptation.
  Do not import SHAPE geometry or request its manifest companions.
- `cli/cmd_build.py` and `engine/artifact_build.py` currently expose
  explicit SVG/3MF selection and publication. New formats need
  coordinated generic selection, planning, publication and tests.
  Do not add a rival conversion command or change existing default.
- Fingerprint planning already provides the mechanism to scope
  invalidation: Sample owns upstream geometry and physical grid
  dimensions; Grid owns color cap and optional palette bytes;
  each exporter owns only its own Product.
- Existing normal source intake, managed Artifact ownership, Library
  producer selection, reporting and annotation should be reused.

## 3. Decisions for initial implementation

| Concern | Initial policy | Reason/trade-off |
| --- | --- | --- |
| Dimensions | Width in inches, integer mesh, decimal half-up rounding; centered uniform fit of the entire registered page | Needlepoint mesh is per inch; square cells; tiny padding may result from integral dimensions |
| Occupancy | Area-weighted alpha, threshold 50%, including equality | Explicit transparent/stitched distinction; thin detail below threshold may be lost at coarse mesh |
| Sample color | Alpha-weighted mean of visible sRGB channels; fixed transparent supersampling for vector/hybrid | Avoid white matte and hidden-color contamination; deterministic, preserve flat colors; not physically calibrated |
| Unrestricted RGB | Occupied cells only; preserve existing distinct RGB within cap; otherwise MEDIANCUT without dithering | Robust with current Pillow; low complexity; stable grid on same supported toolchain |
| Thread mapping | Quantize then nearest local palette in CIE Lab (CIE76), deterministic tie and duplicate merge | Simple reproducible baseline; not a claim of best perceptual fit; compare more complex metric before adopting |
| Isolated stitches | Preserve; measure during comparisons | Intentional marks must not be removed silently |
| Persistence | Sample intermediate and one versioned authoritative indexed Grid | Palette changes do not rerender; all exports share exact positions and colors |
| Product separation | Exact pixel PNG, OXS basic full stitches, nearest-neighbor sharing preview | No lost physical design extent or ambiguity between native and enlarged image |
| Dependencies | Existing Pillow, NumPy, Inkscape and standard-library XML/JSON | Avoid mandatory package or GUI, heavy ML stack, or cloud upload |

The default 18 mesh, 5-inch width, 12-color upper bound, fixed coverage
threshold, 4× supersampling and grid limits are proposed engineering
defaults, not measured user requirements. They are explicit and reviewable
in DEFINITION.md. If a comparison changes the policy or defaults, revise
the definition before changing tests/code. CIEDE2000 and constrained
palette optimization remain alternatives, not additional configuration
knobs until warranted.

## 4. Source and palette provenance

All three reviewed Python implementations have permissive MIT source
licenses. The selected approach is behavioral reuse; this slice copies
no third-party source and ships no palette data. If a subsequent slice
adapts actual source, identify the repository, revision/blob, path,
function and adapted sections, retain the applicable copyright and full
license notice in the distributed files or documented third-party
notices, and review transitive dependencies. Do not assume an
independent application's GPL terms apply to the file interchange
format itself; do not copy its code into LAB.

The license of a software repository is not evidence of the origin or
accuracy of any commercial color table. A manufacturer palette is a
separate operator-supplied asset with brand, version, provenance and
content digest. Synthetic fixture labels must clearly identify
synthetic data. Do not invent DMC/Silk & Ivory codes or RGB values
or claim their calibration. Private input artwork and palette data
stay local; no uploading to a reference conversion service.

## 5. Required comparison and local verification

This is a test plan, not a table of fabricated benchmark results.
Maintain repeatable fixtures, mesh and color limits; record versions,
dimensions, retained occupancy, palette, isolated-cell counts,
repeatability, time and resource observations where helpful. Compare
semantic results, not PNG compression bytes across library versions.

| Case | What to compare or prove |
| --- | --- |
| Asymmetric opaque two-color PNG with corner marks | Orientation, edge cells, actual C/M and R/M, no stretching, preservation below color cap |
| Transparent raster with opaque white and alpha-zero colored pixels | Bare cloth vs white stitch; exact cutoff including half coverage; no hidden RGB/matte halo; compare trifun's white-composite approach |
| Fine strokes, single-dot accents and transparent margins | Coverage at two mesh sizes; record isolated-cell count, intentional detail retention, centered page instead of shrink-wrapped region |
| Canonical native-vector SVG | Transparent Inkscape rendering; co-registered position/sizing; exact-grid agreement with equivalent raster fixture and meaningful tolerance for edge antialiasing |
| Registered hybrid sunset or equivalent synthetic fixture | Shared raster and vector placement, transparency, no per-layer fit or implicit tracing |
| Gradient/photo, e.g. background-removed raster | Occupied-only color limit at 6/12 colors, compare observed visual quality to reference median-cut or clustering result; deterministic occupancy |
| Synthetic palette with ties and shared RGB | Repeatable nearest mapping, code/name retained, merge counts and actual limit; compare known CIE76 distances; inspect potential benefit of CIEDE2000 |
| Authorized local palette (if available) | Actual manufacturer codes and approximate colors, matching quality; provenance and digest; edit changes Grid, not Sample |
| Asymmetric 3 × 2 OXS fixture | Exact dimensions/mesh, four stitches, two colors including opaque white, transparent holes and edge coordinates in an independent OXS editor |
| Large, invalid and empty cases | Clear diagnostics, resource bounds, no partial publication, source and other Realizations unchanged |

11.2 verifies sampling, grid and exact PNG using current tooling.
11.3a–11.3e extend the comparison to measured quality, preprocessing,
perceptual palette matching, spatial cleanup and profiles (see below). Where
a reference package is not installed, operator can compare small
fixtures by known expected values and visually inspect converted
artwork; record which empirical external comparisons remain unavailable
rather than claiming performance or quality superiority. 11.4 verifies
the published OXS subset with actual independent editor import, preview
parity and ordinary CLI selection/incremental behavior.

Use application/importer version and platform, sample dimensions,
mesh, palette identity, observed color/position/count agreement,
known limitations and operator acceptance in the closeout record.
External import success is mandatory for initial OXS acceptance,
but no physical scanner or printer registration is claimed.
No package installation, local project tests or benchmark execution
was performed by the assistant in 11.1.


## 6. Expanded quality study — operator-approved after Slice 11.2

Baseline: LAB `064e46d02e2faa1bcbddd3568ed7742025c978e8`. The operator
reported 3,132 non-slow tests and Pyright/Ruff GREEN. The raster example
`cuervo-gold` at 18 mesh produced displayed 90 × 202 cells (5 inches)
and 65 × 146 cells (3.61 inches). The operator observed degraded lettering
and shadow/edge noise at coarse resolution. The shared WebP copies
provided dimension evidence but cannot establish exact PNG color counts.
Slow vector/hybrid verification and independent original PNG/grid parity
remain outstanding.

The goal is not to reproduce every photographic variation in thread.
Image contrast, neighboring region coherence and feature retention also
matter. The registered source must remain reusable and unchanged.
Averaging 486 source pixels across only 65 cells gives about 7.48 source
pixels per cell horizontally for the displayed bottle; this explains why
fine strokes and shadow fringes can compete for the same cell. More colors
alone cannot recover detail already lost through spatial reduction.
Compare the original source, provisional samples, reduced RGB grid and
mapped/refined grid separately to isolate where detail is lost.

### Research directions and reference material

The following references inform candidate selection; no new third-party
implementation has been incorporated, executed or licensed for reuse in
this planning revision:

- Gerstner et al. (2012), [Pixelated Image Abstraction](https://gfx.cs.princeton.edu/gfx/pubs/Gerstner_2012_PIA/index.php).
  Investigate jointly representing image regions and a limited palette
  rather than relying only on resize-then-quantize. Superpixel-based
  optimization is a comparison candidate, not a mandatory implementation.
- [Pixelated Image Abstraction with Integrated User Constraints](https://cragl.cs.gmu.edu/pixelate/journal.html)
  (2013 journal extension). Consider how reference feature masks or
  operator review can express important details; no interactive editor
  dependency is proposed.
- [Embroiderly image import documentation](https://docs.embroiderly.niusia.me/guide/importing-images)
  and [Thread Bare: size, color, sharpening and dithering](https://www.thread-bare.com/blog/size-color-sharpening-and-dithering-for-custom-cross-stitch-chart-design)
  provide practical comparison contexts for counted-stitch conversion.
  Existing source review of trifun-stitch-cli, StitchIt and CrossStitchApp
  above remains relevant. Source or web documentation is not proof of
  comparative quality.

| Candidate | Intended benefit | Principal risk / comparison |
| --- | --- | --- |
| Baseline area/alpha + MEDIANCUT | Repeatable reference, no new noise from dithering | Transitional colors, loss of thin detail |
| Bilateral or guided filtering | Smooth nearby similar colors while preserving strong boundaries | May blunt narrow strokes/low-contrast features or retain unwanted shadow edges |
| Median filtering or local simplification | Remove small source artifacts | May delete isolated intentional details |
| Mean-shift or region abstraction | More coherent color areas | Region boundaries may move; more computation |
| Dominant-color / contrast-aware sampling | Retain distinguishing local shades or strokes | Minority features may disappear, or high-frequency texture may be amplified |
| Superpixel/joint palette optimization | Represent significant structure with limited colors | Complexity, resource use and license/dependency review |
| Perceptual thread matching | Improve color assignment in an available palette | Near shades can merge; limited palette may obscure lettering |
| Local connected-component/region merging | Reduce scattered near-color stitches | Punctuation, diagonals and line crossings may be damaged |

Prioritize small, controlled comparisons with existing Pillow, NumPy
and SciPy where suitable. scikit-image and OpenCV are research options,
not accepted runtime dependencies. Before proposing either, verify
Python 3.14 compatibility, licenses, transitive dependency impact,
resource cost and demonstrated quality benefit. No packages are added
in this document-only revision. Do not blindly use morphology, blur or
sharpening across alpha or apply any algorithm to canonical ARTWORK.
Error-diffusion and ordered dithering may create unnecessary stitch
fragmentation; keep dithering off in the supported baseline. Any
selective-dithering experiment is non-production until separately justified.

### Benchmark matrix (11.3a first)

Record every fixture's source origin/license, registered Product identity
and digest, effective configuration, renderer/dependency versions and
lossless source/reference images. Reuse synthetic and authorized local
operator material; never require public redistribution of customer art.
Synthetic cases must have exact expected counts and explicit feature
expectations independent of a particular candidate algorithm.

| Fixture | Purpose |
| --- | --- |
| Flat asymmetric colored grid with opaque white and transparent holes | Registration, exact palette/counts and occupancy, no invented pixels |
| Single low-contrast orphan, intentional dot, two-cell island, diagonal line | Known 4/8 connectivity, confetti distinction and detail protection |
| Narrow light/dark letters, counters and adjacent shadow fringes | Legibility and preservation of significant edges versus fringe noise |
| Smooth gradient and texture, including a sunset hybrid | Color fidelity, banding, region fragmentation, common registered placement |
| Authored pixel art with distinct flat colors within cap | No unnecessary changes, exact baseline reference |
| Cuervo bottle, architectural photo, pet portrait, logo with lettering | Representative local visual review at multiple stitch resolutions |
| Synthetic palette with duplicates, ties and leading-zero codes | Color identity, deterministic mapping, exact exports |
| Asymmetric OXS fixture and resource-bound/invalid cases | Interchange, documented failure behavior, bounds |

At minimum compare two target lattice resolutions and at least two color
caps for representative images. Include the bottle's 65 × 146 and
90 × 202 cases and a 14-color limit; compare alternatives at the same
source, registered bounds, dimensions, cap and optional palette.
Keep a baseline run at each configuration; if comparing thread mapping,
hold sampled RGB and thread palette constant. Compare original generated
PNG files (or grid JSON), not recompressed chat previews. Retain enlarged
nearest-neighbor crops for visual review without altering the grid.

Use the metric definitions in DEFINITION.md. Record raw component counts
and size distributions using both connectivities, occupied and unoccupied
locations, boundaries, used palette size, per-color counts, perceptual
error against the fixed pre-refinement baseline samples, and explicit
feature checks. Record runtime/resource observations separately from
deterministic metric Products. Ratios must have defined denominators.
Evaluate relative differences, not fabricated thresholds or a universal
weighted quality score; saving isolated stitches is not automatically
an improvement if meaningful strokes disappear. Benchmark records should
identify the operator's chosen result and tradeoffs.

### Comparison and decision sequence

1. **11.3a:** establish baseline quality diagnostics and exact synthetic
   tests without changing conversion. Record repeatability and output parity.
2. **11.3b:** compare preprocessing/sampling options at fixed lattice and
   cap, protecting unchanged source alpha, registration, flat colors and
   significant features. Prefer the smallest demonstrated improvement.
3. **11.3c:** implement and compare deterministic CIE76 local thread
   matching against known expected assignments; evaluate CIEDE2000 only
   if a meaningful comparison justifies its extra cost. No unverified
   manufacturer data.
4. **11.3d:** compare optional, bounded spatial reassignment using local
   perceptual and edge support. Protect intentional details and immutable
   occupancy, record before/after component and color errors.
5. **11.3e:** compare a small set of profile candidates under identical
   constraints. If automated selection has clear merit, define deterministic
   policy/precedence, bounded candidate budget and reproducible decision
   provenance; retain baseline override. Leave uncertain policies deferred
   rather than creating arbitrary knobs or new defaults.

The existing Model graph supports these operations and intermediate
Products; the comparison study does not require a separate optimizer
framework or prescribed Stage count. No benchmarks or external editor import have been executed by the
assistant for the expanded plan. All empirical results and dependency
decisions remain operator-managed.

### 11.3a implementation delivery and local comparison procedure

The diagnostic Product records versioned, reproducible metrics against
baseline samples without changing color assignment. The synthetic tests
use exact asymmetric components and transparent/white cases, known
CIE76 distances, a letter with a counter/shadow/intentional dot and a
smooth gradient at two resolutions and two color caps. They test
metric semantics and feature expectations rather than asserting that
fragmentation always indicates bad conversion. These fixtures are local
synthetic data, not manufacturer or customer datasets.

For representative authorized operator artwork, build exact PNG and
the quality Product at each documented configuration:

```sh
artifact build --realization needlepoint_default --product png
artifact build --realization needlepoint_default --product quality
```

Record the canonical quality JSON, Grid JSON and lossless PNG together
with source/parameter identities and feature crops. For the bottle,
inspect letter counters, main label and thin shadow fringes at 65 × 146
and 90 × 202 with the same 14-color cap, then compare a second cap.
No operator benchmark measurements, RED/GREEN or rendering results
are claimed by this implementation delivery. The synthetic fixtures
and full local comparison precede candidate selection in 11.3b.


### 11.3b candidate and comparison record

11.3a operator-reported tests, Pyright and Ruff GREEN at
`2476677a95a767ffda008194b44ac7227d269e06` (test count not provided).
The supplied Cuervo area-sampling diagnostic is a partial baseline:

| Configuration or observation | Recorded value |
| --- | --- |
| Mesh, requested width | 18, 3.61 inches |
| Lattice | 65 × 146 |
| Requested cap / used colors | 6 / 6 |
| Occupied / unstitched / occupancy mismatches | 7,036 / 2,454 / 0 |
| Four-connected components / singleton / two-cell | 351 / 148 / 41 |
| Eight-connected components / singleton / two-cell | 300 / 113 / 29 |
| Mean / p95 CIE76 | 10.9707 / 30.3516 |

These measurements motivate reducing mixed edge colors and subtle halos,
but do not classify each singleton as noise. The candidate uses the
existing NumPy and Pillow dependencies, conditional local similarity
filtering and dominant local color evidence on half-stitch subcells.
It does not perform OCR, delineate semantic objects, alter occupancy,
or use a global denoising/contrast operation. High-contrast majority
selection may preserve a half-stitch stroke that area averaging would
turn gray; a narrower minority feature may still disappear. Ties are
directional; visually assess both horizontal and vertical lettering.
The exact thresholds and bounded kernel are versioned in DEFINITION.
This is an experimental opt-in, not a claim of measured quality benefit.

Compare area and edge-preserving for the same registered Product at
18 mesh, 3.61 inches, cap six, then repeat both at cap fourteen. Keep
both reports and PNGs before switching modes or use independent
Realizations bound to the same producer. Record component metrics,
mean/p95 CIE76 (always against the identical area reference), palette
counts, occupancy parity and label/counter/halo crops. A sharper
intentional stroke may increase CIE76; do not use this metric alone to
promote or discard a candidate. Include the synthetic fixtures and
other mesh sizes in the comparison. Candidate Cuervo values and
manual legibility review are pending operator verification.


### 11.3b operator comparison record

Accepted at `086f91649c8d2600406758dd79cb9bee5e1a3c63` with 3,155
non-slow tests, Pyright and Ruff GREEN. The same Cuervo lattice, mesh,
width and six-color cap yielded:

| Metric | Area | Edge-preserving |
| --- | ---: | ---: |
| Occupied stitches | 7036 | 7036 |
| Unstitched | 2454 | 2454 |
| Occupancy mismatches | 0 | 0 |
| Four-connected components | 351 | 443 |
| Four-connected singleton components | 148 | 191 |
| Four-connected two-cell components | 41 | 66 |
| Eight-connected components | 300 | 362 |
| Eight-connected singleton components | 113 | 131 |
| Eight-connected two-cell components | 29 | 60 |
| Mean CIE76 | 10.9707 | 12.2022 |
| p95 CIE76 | 30.3516 | 33.9323 |

The operator supplied the 14-color area and edge-preserving image outputs,
but no corresponding quality reports. The six-color candidate introduces
additional fragmentation and color error, not necessarily less visual
detail; retain area as default. Compare protected lettering and actual
stitch burden during spatial refinement and profile evaluation.

### 11.3c — local thread color matching and metric comparison

Use the existing occupied-only MEDIANCUT centers and map at most 256
unique centers to at most 4096 authorized local palette entries. Each
center is matched against all palette colors with float64 CIE76; the
per-center loop bounds temporary allocation by palette size. Code order
breaks ties, and counts are recomputed after merging. Shared Lab
conversion is also used for the unchanged CIE76 quality metric.
No commercial data or extra runtime dependency is shipped.

A reproducible synthetic comparison on the neutral Lab axis illustrates
why the choice of metric can change assignments. For neutral colors
(a*=b*=0), CIE76 is absolute lightness difference; with unit parametric
weights, CIEDE2000 additionally scales it by the lightness weighting
function. Using Sharma, Wu and Dalal (2005), equations 18 and 22,
[implementation notes](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/ciede2000noteCRNA.pdf),
let z = (mean lightness - 50)^2, and compute CIEDE2000 =
absolute lightness difference / (1 + 0.015 z / sqrt(20 + z)).
The following values are analytical examples, not measured thread data:

| Target L* | Candidate L* | CIE76 | CIEDE2000 |
| ---: | ---: | ---: | ---: |
| 20 | 9.7 | 10.3 | 6.7628 |
| 20 | 30 | 10.0 | 7.3039 |
| 50 | 40 | 10.0 | 9.4706 |
| 50 | 60 | 10.0 | 9.4706 |
| 80 | 70 | 10.0 | 7.3039 |
| 80 | 90.3 | 10.3 | 6.7628 |

The metrics disagree on nearest choice for the dark and light examples,
while both tie at the midpoint. This is not evidence that one produces
better stitched artwork. CIE76 remains the normative baseline; a
complete CIEDE2000 implementation or default change would require
separate tests against published reference pairs, representative
authorized palette colors, visual comparison and a versioned policy.
Physical thread color and display RGB are not interchangeable calibrated
measurements.


### 11.3d candidate — conservative local component merge

11.3c was accepted at `380f97774982853c51ae97695ecd87b682849d02`:
3,184 non-slow tests, Pyright and Ruff GREEN; operator-created
threads.json and Artifact generation succeeded. Commercial thread
data accuracy and perceptual superiority have not been established.

The 11.3b measurements show higher fragmentation after six-color
edge-preserving sampling. Unconditional majority filtering risks
erasing punctuation, diagonal lines and character counters; a
connected-component approach limits edits to isolated components
and preserves all original occupied locations.

The experimental `conservative` policy uses a single simultaneous
pass, 8-connectivity to protect coherent diagonal/longer structures,
cardinal boundary support of 75% for a stable target component
(at least three cells), 18 CIE76 maximum palette and sampled
contact contrast, and four CIE76 maximum additional local color
error per cell. Only one/two-cell components are eligible and
diagonal pairs, page edges and transparent boundaries are protected.
The exact contract is in DEFINITION. Thresholds are not measured
optima. The restrictive guards intentionally permit a no-change
outcome on a photograph with a sparse palette or larger islands.

Synthetic verification covers an isolated low-contrast singleton
and cardinal pair, near-color diagonal/longer line, opaque and
transparent boundaries, high-contrast details, competing regions,
restricted-palette source contrast, replacement-error protection,
no cascading, exact PNG and thread reindexing, and unchanged
upstream sampling. Comparing before/after quality is necessary:
even a deliberately merged near-color island can increase CIE76.

Compare real Cuervo with refinement disabled/enabled at identical
registered source, sampling mode, 18 mesh, 3.61 inches and both
six- and fourteen-color caps. Retain lossless crops of the main
numerals and small labels, and report changed cells, merged
components, counts in both connectivities, mean/p95 CIE76,
occupancy and palette size; if available repeat with an authorized
local thread palette. No empirical improvement or default change
is claimed prior to the operator's comparison. Leave stronger,
iterative or globally optimized candidate policies for separate
justified work.


### 11.3e — accepted Cuervo evidence and named profile comparison

Operator acceptance of 11.3d: 3,203 non-slow tests, Pyright and Ruff
GREEN at `4a68f3f4630ccf4ab427d3a21a758906dd41b4f7`. The current
lossless PNGs and corresponding quality reports agree for the
unrestricted 14-color Cuervo area comparison, 18 mesh, width 3.61
inches, 65 × 146, identical registered source and area reference SHA-256
`f382845488affd1048cc72349a92b57f56f7db5655427db504be32e0fe9db911`.

| Metric | None | Conservative |
| --- | ---: | ---: |
| Used colors | 14 | 14 |
| Occupied / unstitched | 7036 / 2454 | 7036 / 2454 |
| Occupancy mismatch | 0 | 0 |
| 4-connected components | 710 | 679 |
| 4-connected singletons / two-cell | 309 / 104 | 281 / 103 |
| 8-connected components | 580 | 554 |
| 8-connected singletons / two-cell | 214 / 91 | 189 / 90 |
| Occupied color boundaries | 4786 | 4698 |
| Mean CIE76 | 8.2182626 | 8.2168774 |
| p95 CIE76 | 20.5722943 | 20.6045668 |

27 changed stitches, 26 merged components, 11.68% fewer 8-connected
singletons; operator visually confirmed principal lettering retention.
The earlier three-color synthetic thread experiments are not an
unrestricted six/fourteen-color comparison. Palette distances exceed
the conservative merge threshold, so no merges are expected there.
Do not use lossy WebP or stale quality reports for exact counts.

Profile rationale: custom/baseline retain area and none; photographic
uses area and conservative based on the accepted Cuervo evidence;
graphic uses edge-preserving and none based on synthetic half-stitch
contrast retention, but photo evidence is mixed. Illustrative is
deferred. No data-driven choice between sampling modes is justified.

The optional auto profile evaluates only unrefined vs conservative
on the chosen sampling lattice, with the fixed area reference. Require
at least one merged component, mean increase <= 0.05 and p95 increase
<= 0.10 CIE76. Cuervo's reported mean delta -0.0013852 and p95 delta
+0.0322725 satisfy these budgets, so the expected auto choice for that
same configuration is conservative; this is a predicted choice,
not a new observed run. Explicit per-policy overrides are honored
through ordinary Model derivations. No semantic feature detection,
manufacturer selection or new runtime is introduced.

Evaluate all profiles on the existing synthetic lettering/counter and
gradient fixtures at two meshes/caps. Separate auto tests cover accepted
candidate, rejected error budget, no eligible merges, invalid mask,
override/freshness and recorded decision. Operator comparison should
build both PNG and quality after each profile change, preserve reports,
inspect actual selection and compare lettering crops. Broader image-class
and palette benchmarks remain open; no automatic policy or new default
is promoted solely from this Cuervo example.
