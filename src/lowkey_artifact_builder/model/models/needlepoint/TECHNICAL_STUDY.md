# NEEDLEPOINT technical study — Slice 11.1

Non-normative research and decision record, 2026-12-22. LAB baseline
`ade68b258dd5edd91caef06302990d16bbeab630`. The accompanying
DEFINITION.md governs the initial planned contract. The study reviewed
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
additional dependencies. No automatic confetti editing in initial
Phase 11.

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
11.3 verifies palette matching and compares perceptual choices. Where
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
