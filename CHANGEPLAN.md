# CHANGEPLAN

## Purpose

Continue refining `lowkey-artifact-builder` around the manufacturing value chain established by current repository HEAD. The operator's ordinary goal is:

> Move customer artwork to correct, manufacturing-ready Products with the fewest necessary decisions, actions, and computations.

```text
customer artwork
      ↓
artifact create
      ↓
managed Artifact
      ↓
artifact build (requested Realization Products and dependencies)
      ↓
independent manufacturing-ready Products
      ↓
manufacturing applications / share / manufacture
```

`create` and `build` define the ordinary value chain. `show`, `config`, `colors`, and `clean` support discovery, inspection, customization, correction, and maintenance; they must not become mandatory ceremony. A single customer Artwork can support multiple independently configured ARTWORK Realizations and multiple SHAPE Realizations. The operator should not have to manually duplicate Artwork or transfer intermediate files between Realizations.

This CHANGEPLAN contains actionable remaining work, not completed implementation history or speculative capabilities. Credit existing HEAD behavior and remove completed phases. Longer-term ideas belong in `FUTURE.md`, which is not normative. Phase numbers are local to this plan and may change as work is completed.

## Current Implementation Scope

Phases 1–6 established independently buildable ARTWORK and SHAPE SVG and applicable 3MF Products, explicit upstream ARTWORK selection, registered source interpretation and residual Base participation. COIN retains its two-face 3MF contract. Preserve these capabilities and existing physical manufacturing behavior. SVG-only requests must not execute unrelated Extrude or Package Stages.

Realizations are independently configured applications of Model-scoped Variants. Reuse current registered Products through logical dependency references; the planner owns producer selection and minimal execution. Illustrative Realization names are not declarations of catalog Variants.

Flat Library and standalone Artifact ownership, context-aware commands, copy-first legacy migration, interactive source intake and default inactive CREATE annotation are implemented. Preserve the operator-accepted workflow and its regression coverage. Planar Perimeter registration and independent SVG fill, reusable rectangular geometry, decoration-only blank SVG controls, business-card contact fields and vCard intake, bounded reusable SVG decorations, and the 89 mm circular `shape.coin` Variant are implemented. These development activities are closed; outstanding acceptance checks are recorded separately below. Additional commercial blank Variants and custom outlines are deferred to FUTURE. Native multi-canvas XS assembly is implemented and operator-accepted for representative vector, raster and decorated/perimeter SHAPE Products. `artifact xs` consumes selected current canonical SVG Products at the application boundary, not within Model execution. External applications and operators own equipment, materials, operation assignment and calibration. Phase 10.5 adds explicitly selected hybrid ARTWORK (one embedded PNG with native filled paths) and registered shared placement into SHAPE SVG/XS. The operator authorized its closeout after inspecting the sunset coaster. Consolidated Phase 10.6 now takes priority before Phase 11 — NEEDLEPOINT.

Keep broader SHAPE Z-raise, optional Base and physical component partitioning work in FUTURE. Preserve existing residual Base behavior and omission of empty residual Base components. Do not introduce physical extrusion merely to support planar SVG features.

A future depth-map Realization may supply grayscale raster Artwork for existing SHAPE SVG composition. Existing logical fill colors can encode grayscale; depth generation, compatibility validation and calibrated material removal remain deferred.

## Planning and Development Rules

Follow `prompts/NEW_THREAD.md` and `prompts/TEST_DRIVEN_DEVELOPMENT.md`.
Permanent specifications govern behavior; HEAD establishes implemented behavior.
The assistant inspects HEAD and delivers repository-relative changes. The operator
installs changes, runs tests and quality checks locally, performs manufacturing
acceptance, and commits accepted work. Resolve specification conflicts before
implementation. Preserve Model ownership, registration, logical Product identity,
minimal dependency-driven execution, and existing manufacturing compatibility.

Prioritize correctness and reduced operator time to manufacture. Do not introduce
speculative Models, frameworks, XS-specific Model logic, or physical extrusion
semantics merely to support planar SVG features.

## Roadmap and Dependencies

| Order | Phase | Primary result |
| --- | --- | --- |
| 1 | 10.6 — Artwork Fitting, Boundary Policies and Planar Precedence | Occupied-envelope fit, intentional boundary crossing, clipped and independently editable SVG/XS |
| 2 | 11 — NEEDLEPOINT Model and Counted-Stitch Products | Editable OXS and pixel-exact PNG |

**Dependency policy:** Execution order is the table order, not Phase numbering.
Former Phases 12 and 13 are consolidated into Phase 10.6. Complete the
coordinated fitting, boundary and precedence work before Phase 11. Phase 11
remains an independent consumer of registered ARTWORK and does not depend on
SHAPE or XS. Native XS assembly is implemented for its supported subset. The former conditional Phase 14 (hierarchical neutral SVG
assembly) is deferred to FUTURE until a separate jig, single-workspace or
interchange requirement justifies it. Do not duplicate native XS capabilities.
Independent defects may be corrected earlier without changing Product or dependency
contracts.

---

## Prior Development Closeout — Outstanding Verification

Development scope for Phases 8, 7A, 9.1, 7B.1 and 10 through 10.5 is closed. The operator
reported the applicable non-slow suite, Pyright and Ruff passing at the
following baselines. This is not evidence of slow-suite or manufacturing
acceptance, and no additional blank catalog development is scheduled.

| Capability | Operator-reported fast verification |
| --- | --- |
| Phase 8 — planar Perimeter | 2,960 non-slow tests, Pyright and Ruff at `6017b4d` |
| Slice 7A.1 — rectangular geometry and SVG presentation | 2,980 non-slow tests, Pyright and Ruff at `96c3534` |
| Slice 7A.2 — business card, contact fields and vCard | 3,004 non-slow tests, Pyright and Ruff at `b21f1e2` |
| Slice 9.1 — reusable SVG decorations | 3,029 non-slow tests, Pyright and Ruff at `198bc9d` |
| Slice 7B.1 — circular coin blank | All non-slow tests, Pyright and Ruff pass; committed at `d00f0f76` (count not reported) |
| Phase 10 — native XS assembly, including outlined-label metadata correction | 3,048 non-slow tests, Pyright and Ruff at `63e48edf` |

**Phase 10 acceptance evidence:** The operator confirmed creation, opening, saving
and reopening of an XS containing the two independent canonical vector coasters
`leonard-surfer:shape_coaster` and `leonard-surfcity:shape_coaster`, with canvases
appearing correct and M2/X1/M2 device switching working. The same round-trip
passed for `cuervo-gold:shape_coaster` containing background-removed raster
Artwork, and for `xs-decoration-test:decorated`. Inspection of the latter XS
confirmed an 89 mm cut contour, 4 mm filled Perimeter and independently grouped
12 × 8 mm and 8 × 12 mm arrow instances, the second rotated 90 degrees.
The XTS 1.11.9 format feasibility probes had previously established editable
processing bindings and device-dependent laser selection. Phase 10 acceptance
covers the supported SVG subset and native XS v2 format; it is not a claim
of arbitrary SVG compatibility, a slow-suite pass or actual laser manufacturing
calibration. Masks, clipping and unsupported effects remain explicitly rejected
unless a bounded canonical Product requirement is implemented in Phase 10.6.

**Phase 10.5 closeout:** The operator approved closing hybrid ARTWORK after
reviewing the generated `leonard-sunset:shape_coaster` image with its gradient
bitmap and slate vector foreground. The gap between its circular visible
Artwork and Inner Ridge is a known limitation of registered rectangular-page
fitting, not a reason to reopen hybrid registration. Address it in 10.6.
The operator subsequently reported 3,068 non-slow tests, Pyright and Ruff
passing GREEN. Hybrid XTS save/reopen evidence was not separately reported;
do not infer that result from approval to close.

Retain the following consolidated prior acceptance checklist until evidence is
reported. These are verification obligations, not additional implementation
phases or prerequisites for starting Phase 10.6. The representative decorated
circular Perimeter XS round-trip above partially addresses the Perimeter and
decoration items; retain the broader SVG, rectangular and stock checks.
Resolve observed defects at the appropriate owning boundary.

- [ ] Record hybrid XS round-trip evidence when available; 10.5 fast tests and
  quality checks have passed. No additional hybrid registration work is
  scheduled unless verification reveals a defect.
- [ ] Run applicable slow tests, including registered SVG builds for Perimeter,
  rectangular/business-card geometry and the circular coin blank; confirm
  existing undecorated SVG and applicable 3MF workflows.
- [ ] **Perimeter:** Import representative SVGs into xTool Studio; confirm
  physical size, distinct Perimeter grouping and fill, correct ridge
  placement with and without an Outer Ridge, stable cut contour and legacy
  inset compatibility.
- [ ] **Business card:** Measure actual stock against the advertised
  86.36 × 53.34 mm defaults and provisional 3 mm radius. Import both
  orientations; confirm registration, independent text/QR/Artwork content,
  decoration-only behavior, optional CUT, logical colors, QR contrast and
  phone scanning. Confirm Artwork plus contact text with explicit Artwork
  scale and offset.
- [ ] **Reusable decorations:** Import repeated bounded scrollwork on a circle
  and rectangle; confirm independent group selection and processing assignments,
  physical dimensions, authored/overridden colors and unchanged cut contour.
  Confirm source edit/rebuild and undecorated SVG/3MF regression.
- [ ] **Circular coin blank:** Verify the 89 mm default (same as coaster) and
  actual measured stock dimensions, preserved registration, independently
  selectable QR or Artwork, decoration-only defaults and optional CUT in
  xTool Studio. Confirm the separate two-sided COIN workflow is unchanged.
- [ ] Record the applicable test results, observed importer/software
  compatibility and manufacturing acceptance evidence; remove this section
  once all remaining checks are resolved.

---

## Phase 10.6 — Artwork Fitting, Boundary Policies and Planar Precedence

**Status:** NEXT — Consolidates former Phases 12 and 13; complete before Phase 11.

### Purpose

Permit Artwork to fit its intended visible region and intentionally cross
internal SHAPE boundaries while preserving the nominal manufactured Shape.
Establish deterministic planar precedence and clipping for Artwork, decorations,
ridges, labels, QR codes and other participating components. This is a planar
manufacturing capability, not a new 3D relief or depth-map workflow.

### Demonstrated acceptance cases

1. **Sunset coaster (hybrid Artwork).** The source is a square registered SVG
   page with a circular gradient PNG and native vector foreground. Current
   rectangular-page fitting inscribes the square inside the Inner Ridge, so
   the visible circle is only approximately 70.7% of the available diameter.
   Permit the transparent corners of the page to extend outside the Artwork
   region while the visible circle fits it. The bitmap and vector foreground
   must remain co-registered; transparent corners must not erase ridges or
   background geometry. Preserve original PNG bytes when placement alone
   suffices. The blank remains the same 89 mm coaster.
2. **Angel coin design (precedence).** An angel occupies the center, with wings
   reaching across the Inner Ridge into the border. Treat the wings as
   foreground Artwork: the Inner Ridge is interrupted where it is occupied by
   the wings, while the remaining ridge retains its geometry and identity.
   Evaluate intentional crossing of the Outer Ridge separately; the nominal
   blank envelope and outside CUT contour remain authoritative and unchanged.
   The reference illustrates planar foreground precedence, not a requirement
   to reproduce its design, material, relief height or engraving process.

### Architectural boundaries

- Distinguish the registered page/coordinate bounding box, occupied Artwork
  envelope, initial fitting region, selected clipping region, nominal Shape
  boundary and manufactured envelope. They are not interchangeable. Do not
  infer occupation from a transparent image's rectangular page.
- ARTWORK owns its source interpretation and registered geometry. Reuse
  existing vector envelopes, actual raster alpha support and hybrid
  registration on their common coordinate system. SHAPE owns placement,
  fitting, regional constraints and precedence. Never refit components
  individually or change authored vector geometry simply to place them.
- Preserve existing default fitting, scale, offset and composition behavior
  for unmodified configurations. Add only the explicit policy/control
  needed to choose occupied-envelope fitting and allow intentional crossings.
  Resolve parameter names and defaults in the normative definitions first.
- Initially support a fixed nominal Shape with **clip** at the outside
  manufacturing boundary. Internal crossings are deliberate, not failures
  of bounding-box validation. The Shape size, blank geometry and optional
  outer CUT contour must not grow, shift, or be clipped as a consequence of
  Artwork placement. Do not implement the deferred `extend` or `expand`
  policies that would retain out-of-blank geometry or enlarge the blank.
- Define selectable clip regions initially considering Base, Artwork,
  Inner Ridge and Outer Ridge. Specify enclosed area versus occupied region,
  absent/empty-region behavior and interaction with shared transforms.
  The reference to Base does not require generating a solid physical Base
  in canonical SVG.
- Precedence means registered occupied geometry, not rectangular bounding
  boxes or arbitrary document paint order. For an explicitly enabled
  Artwork-over-ridge crossing, subtract the Artwork's occupied geometry
  from the lower-precedence ridge instead of hiding it under visible SVG
  paint. Preserve holes and transparent/unoccupied regions. The Inner Ridge
  crossing is the required initial case; specify conditions for optional
  Outer Ridge crossing. Protect QR/quiet-zone, contact labels and boundary
  roles from unintended overlap; define additional Feature and decoration
  precedence explicitly rather than inventing a universal z-order parameter.
- Preserve component/instance identities, logical colors, common registration,
  aspect ratio and deterministic planar geometry. Reuse existing boolean
  geometry, envelope and partition machinery. Do not silently permit
  prohibited positive-area overlap of vector material partitions; raster
  alpha and display pixels are not separate physical material partitions.
- Clipping must change actual manufacturable geometry, not only visibility.
  For supported vector overlaps, persist clipped/subtracted paths. For
  raster/hybrid overlap, define alpha occupancy, antialiasing, holes and
  partial opacity; reject ambiguous cases or apply explicitly specified
  compositing rules. Do not pretend that a pixel covered in SVG will not
  receive laser processing in XS.
- Preserve source Artwork and original registered PNG resources. If actual
  clipping or transparent-only cropping is needed for a finite XS viewport,
  use a derived, registered resource with the appropriate placement and
  documented provenance; do not modify the producer Product. Avoid pixel
  resampling where possible. Unclipped images must remain byte-preserved.
- The existing XS writer rejects arbitrary SVG masks/clips and out-of-page
  display bounds. Prefer explicit final paths and embedded PNGs it already
  supports. Extend the adapter only where a concrete canonical Product cannot
  otherwise be faithfully represented, and verify all independent editable
  components after import. No machine settings or processing modes are inferred.
- Distinguish planar precedence from physical Z-dimensionalization. No new
  Extrude behavior, raised/inlaid partitions, relief, material calibration or
  3MF semantics are introduced. Preserve existing supported 3MF configurations;
  explicitly reject unsupported newly overlapping physical realizations.

### Work and TDD slices

#### 10.6a — Occupied-envelope fitting and placement

**Status:** CLOSED. Operator reported all manual acceptance criteria met:
the sunset fills the Artwork area, border and ridge remain unchanged,
bitmap and vector remain separate and editable, and XS survives edit,
save and reload. 10.6a committed to main at `4639df4`; automated counts
were not separately reported in this thread.

Review existing vector, raster and hybrid bounds, fitting and validation.
Establish a shared registered coordinate contract for occupied extent.
Use an opt-in occupied-envelope fit (or equally explicit placement policy)
that permits transparent page corners beyond the initial Artwork area.
A page-only overhang is not occupied-geometry crossing; preserve existing
default fitting. Define safe explicit enlargement/offset semantics and prepare
the shared placement-to-clipping boundary for the next slice.

**RED:** A synthetic circular transparent PNG in a square SVG with a
co-registered vector layer, as in the sunset coaster, retains its baseline
fit by default but can fill the intended circular space under the new fit
policy. Include nonzero viewBox origins, asymmetric content, opaque rectangles,
transparent holes and empty/invalid occupied geometry. Assert one shared
transform, original PNG bytes, unchanged source/blank/cut contour, relevant
freshness, and no unintended overlap in this fitting-only slice.

**GREEN:** Reuse registered envelopes where applicable, derive occupied
raster/hybrid support without color tracing, and extend existing placement
rather than adding another build workflow.

**Delivered contract:** `shape_artwork_fit_mode="occupied"` is an opt-in
SHAPE Realization parameter, default `registered`. Raster/hybrid support
uses nonzero alpha pixel edges and conservative vector support in shared
page coordinates. The fit is centered on occupied bounds, preserves
the full original PNG and all registered vector paths, and validates
occupied geometry against the initial interior. Default fitting remains
unchanged. The manifest records placed occupied bounds for clearance;
these bounds/support are not a polygon for subtraction. A transparent
image-page overhang beyond the physical SVG viewport remains an explicit
XS limitation pending the bounded work in 10.6c.

#### 10.6b — Boundary crossing, regional clipping and planar precedence

**Status:** CLOSED. Operator inspected the SVG with black ridges, verified
the intended vector interruptions and surviving hole, and confirmed
the XS creation, load and save/reload round trip in xTool Studio.
The implementation and corrections are committed to main at `d397232`.
Automated test counts for this commit were not separately reported.

**Delivered contract:** `shape_artwork_boundary_policy="clip"` (default
`reject`) enables vector-only explicit clipping. `shape_artwork_clip_region`
selects the enclosed `artwork` (default), `inner-ridge`, `border`,
`outer-ridge` or `base` region. `border` permits wings through the
Inner Ridge but not the Outer Ridge; the last two explicitly permit
Outer Ridge crossing. Decoration instances may choose an independent
`clip_region`. Resolve actual occupied filled geometry and subtract it
from lower surface components. Preserve holes, logical colors, shared
transforms and the nominal CUT contour. Reject protected label/contact/QR
overlap, empty/missing regions and physical extrusion in the explicit
clip policy. Existing default configurations and vector/raster/hybrid
fitting remain unchanged. Curves participating in boolean operations use
the common registered polygonal sampling documented in SHAPE DEFINITION;
the canonical SVG stores the resolved paths. Raster/hybrid clipping is
10.6c.


Resolve the initial `clip` policy and region contracts, first for actual
vector geometry. Enable explicit enlargement beyond the initial Artwork
region. Support the required angel-wing/Inner Ridge intersection
with foreground Artwork ownership; define opt-in Outer Ridge interactions
without changing the outside CUT contour. Implement bounded decoration
clipping and relevant overlap cases, using established precedence for
other SHAPE Features or rejecting conflicts not yet supported.

**RED:** Synthetic wing-like paths overlap the Inner Ridge, leaving it
intact elsewhere; transparent/unoccupied gaps do not erase it. Cover
intentional Outer Ridge crossing, out-of-blank clipping, different logical
colors, decoration instances restricted to different regions, missing/empty
regions, protected-label/QR conflicts and unchanged default configurations.
Verify actual resulting registered paths, not only SVG appearance.

**GREEN:** Reuse registered geometry and boolean operations; resolve overlap
once at composition and publish the resulting geometry with component
identities intact.

#### 10.6c — Raster/hybrid clipping and native XS acceptance

**Status:** Combined RED/GREEN delivery prepared; local verification and
XTS acceptance pending.

**Delivered contract:** Extend existing `clip` policy and regions to
raster and bounded hybrid Artwork, retaining the established baseline
fitting behavior. Explicit clipping retains only whole occupied PNG
pixel cells contained in the selected convex region. Nonzero alpha
(including partial alpha) reserves the actual cell against lower Shape
surface geometry, not the image page/hull; fully transparent cells leave
lower paths intact. Native paths participate using the established
vector boolean contract. Maintain authored bitmap/vector registration
and order, independently editable XS displays and unchanged nominal
CUT geometry; no internal hybrid compositing or machine setting
inference. Reject protected-label/contact/QR intersections, empty bitmap
results, unsupported higher-bit-depth derived resources and excessive
fragmentation. Preserve original producer Products and exact embedded
PNG bytes whenever neither occupied clipping nor viewport cropping is
needed. Whole-pixel transparent-only cropping within the canonical
viewport is allowed even with ordinary reject containment and records
derived resource provenance. No XS adapter extension or physical
extrusion behavior is introduced.

**RED/GREEN:** Verify alpha-aware clipping and lower-precedence vector
subtraction when actual occupied raster/hybrid Artwork crosses a ridge;
preserve transparent holes, co-registration and untouched resources.
Clip occupied pixels using the selected region, with derived registered
PNG data only when needed. Check native XS records, actual clipped
geometry, PNG provenance, component identity and dimensions. Preserve
partial-alpha samples without introducing internal hybrid compositing.

### Verification and completion

Build the sunset coaster with its existing defaults and with the new
fit policy. Confirm that only the intended occupied envelope fills the
Artwork region, without independently scaling its layers. Build an
operator-owned angel-like test fixture with wings crossing the Inner Ridge
and verify actual interruptions in the ridge, then verify the explicitly
supported Outer Ridge/boundary and decoration cases. Open canonical SVG/XS
in xTool Studio, verify locations, independent processing assignment and
the unchanged cut contour and physical size; save and reopen. Confirm
registered geometry, incremental source and policy changes, no unintended
3MF execution, existing non-overlap 3MF compatibility, and explicit
diagnostics for unsupported physical composition. Run focused and all
applicable non-slow tests, Ruff and Pyright. Record operator-reported
results before closeout and return to Phase 11.

---

## Phase 11 — NEEDLEPOINT Model and Counted-Stitch Products

**Status:** QUEUED after Phase 10.6 — Begin Slice 11.1 (technical study and specification).
Implementation and interoperability verification pending.

### Purpose

Convert existing PNG or SVG Artwork into a physically dimensioned,
color-limited counted-stitch design suitable for needlepoint canvas preparation
and sharing. Produce an editable Open Cross Stitch (OXS) pattern and a
pixel-exact PNG from the same canonical registered stitch grid. A 5-inch
design on 18-mesh canvas has 90 horizontal stitch locations; preserve the
intended aspect ratio and specify how fractional dimensions are rounded.

### Architectural boundaries
- Register NEEDLEPOINT as a Model only after its normative definition specifies
  Features, parameters, Variants, Stages, Products and ARTWORK dependencies.
  Use normal Realization selection, annotation, Product resolution, Stage
  persistence and freshness; no dedicated engine or mandatory external editor.
- ARTWORK owns source interpretation; NEEDLEPOINT owns stitch-grid fitting,
  physical mesh/dimensions, color reduction, thread selection and exports.
  Consume an explicitly resolved registered ARTWORK Product from the same
  Artifact or a supported Library producer. Reuse rasterization/interpretation
  mechanisms without directly invoking another Model's Stage. Do not silently
  trace raster Artwork or quantize to physical printer colors.
- Keep one canonical indexed grid, with a distinct unstitched state and ordered
  palette. Each location is one full stitch for interchange; count and position
  must agree across every Product. Do not independently resample or remap
  colors in exporters. Define row/column orientation, origin, transparency,
  fitting, maximum color count and actual physical dimensions.
- Support unrestricted design RGB and user-supplied thread palettes, including
  a verified Silk & Ivory or DMC palette where available. Manufacturer codes,
  names and approximate display RGB are distinct from printer assignments.
  Record palette identity, content/version and provenance; do not bundle
  unlicensed datasets. A local palette change must invalidate affected grids
  and Products without changing source Artwork or unrelated Realizations.
- Output OXS and lossless PNG as independently requestable Products. PNG grid
  has exactly one pixel per stitch location, preserving unstitched transparency.
  A separate enlarged color preview is for sharing; optional printable symbol
  PDF/legend, CSV schedule or color-only SVG are follow-on Products, not
  prerequisites for the initial contract.
- OXS represents a logical counted-stitch chart, not a physical stitch technique
  or a registered image warped to actual canvas fibers. Physical scanner/camera
  registration, calibration and direct inkjet printing are deferred to FUTURE.

### Work and TDD slices
1. **Technical study and specification.** Review current source and licenses of
   [StitchIt](https://github.com/girdeux31/StitchIt) (MIT: perceptual matching,
   confetti cleanup); [trifun-stitch-cli](https://github.com/Zine1993/trifun-stitch-cli)
   (MIT: exact grid and custom palettes); and
   [CrossStitchApp](https://github.com/Katze-Schwarz/CrossStitchApp)
   (MIT: area resampling, clustering and CSV palettes). Review
   [Embroiderly](https://github.com/embroidery-space/embroiderly)
   as an independent OXS interoperability/reference application, not a source
   of GPL code for LAB. Study the published OXS format. Compare candidate
   algorithms on representative operator-provided artwork and evaluate
   dependency/Python compatibility, deterministic results, code and palette
   provenance before selecting reusable code or dependencies. Document required
   notices. Do not introduce a mandatory CLI wrapper or GUI runtime.
2. **Registered grid and dimension contract.** Define physical size, mesh
   (stitch locations per inch), rounding, aspect-preserving fit, transparent
   versus opaque background, valid bounds and canonical grid persistence.
   Test asymmetric PNG and supported SVG sources, exact grid dimensions,
   registration, no unintended stretching, explicit producer selection,
   invalid parameters and minimal execution. Resolve parameter and Product
   names, defaults and any necessary ARTWORK rasterization contract before RED.
3. **Color reduction and thread selection.** Compare quantize-then-match
   with palette-constrained selection; use perceptual distance where justified
   (e.g. CIEDE2000). Ensure at most the requested number of distinct stitched
   colors, deterministic stable palette indices, correct treatment of duplicate
   mapped colors and explicit unstitched locations. Evaluate optional isolated
   stitch/confetti cleanup without silently erasing authored small details.
   Test unrestricted RGB, local custom palettes, invalid/missing palette data,
   ties, transparency, repeatability and cache invalidation; do not require a
   specific algorithm until evaluation establishes it.
4. **Products and dependency contracts.** Implement independently selectable
   exact-grid PNG, OXS and separate enlarged sharing preview from the same
   grid. Specify OXS units/mesh metadata, supported stitch representation,
   palette entries and coordinate convention against the published format.
   Validate dimensions, palette codes/colors, cell coordinates including
   asymmetric and transparent fixtures, no extra stitches, deterministic
   output, independent Product selection and reuse, and rejection of unsupported
   data without publishing partial Products. Keep preview grid lines or
   interpolation out of the pixel-exact PNG.
5. **VERIFY and closeout.** Operator builds representative PNG and SVG sources
   in Library and standalone Artifact contexts at several mesh sizes and color
   limits. Compare with reference conversions; open the OXS in an independent
   compatible application and verify stitch positions, orientation, dimensions,
   colors, thread codes and unstitched areas against PNG and canonical grid.
   Verify a custom Silk & Ivory palette if available with appropriate provenance.
   Confirm incremental reuse, independent Realizations, annotation, unchanged
   originals and existing ARTWORK/SHAPE/COIN contracts. Run applicable focused
   and non-slow tests, Ruff and Pyright locally; record actual interoperability
   evidence and any unsupported cases.

### Completion

An operator can build a sized, color-limited needlepoint pattern from an
existing Artifact using normal BUILD selection, without copying intermediate
files or uploading private customer artwork. Pixel-exact PNG, sharing preview
and an independently verified OXS chart agree with one canonical stitch grid.
Physical canvas registration and printing remain separate future work.

---

## Deferred Work and Explicit Non-Goals

These are not additional active phases. Revisit them only when a real manufacturing requirement justifies a separate specification and plan:
- **Depth-map generation** using a future `artwork_depth` Realization (potentially Depth Anything V2 Small), including model selection, source masking, normalization, depth-map provenance, and licensing review.
- **Depth-map grayscale compatibility validation:** compare an ARTWORK depth map's actual minimum/maximum grayscale values with existing SHAPE component fills (for example `shape_outer_ridge_color`, `shape_border_fill_color`, and `shape_label_color`), warn about or reject specifically defined incompatible depth relationships, and preserve intended component heights. Do not add depth-specific SHAPE parameters by default.
- **Depth-map xTool manufacturing calibration:** verify whether xTool Studio treats vector SVG grayscale fills and embedded grayscale rasters consistently, including the relationship between luminance, power, passes, and physical material removal. A grayscale value does not itself guarantee a particular removal depth.
- Native height-field-to-mesh or 3MF relief generation, if future manufacturing needs it. Ordinary raster-preserving SHAPE SVG composition must not depend on it.
- Advanced XS processing-profile assignment, machine automation, additional native payloads, and unsupported SVG representations (including arbitrary masks/clips, gradients, text and arbitrary effects) remain deferred. Phase 10.6 may address only the bounded canonical Product requirements arising from actual planar clipping and placement; preserve explicit rejection of other unsupported representations.
- Hierarchical neutral single-workspace SVG project assembly (former conditional Phase 14) remains in FUTURE; revisit only for a distinct demonstrated need.
- Physical needlepoint canvas scanning, mesh registration, image warping and calibrated direct printing (see FUTURE.md); fractional stitches and additional chart formats beyond the initial Phase 11 contract.
- Additional commercial blank Variants, reusable closed custom outlines and attachment exclusions, richer contact layouts, independent logo/photo instances and expanded decoration catalogs (see FUTURE.md).
- Ring and curved-surface manufacturing; additional 3D formats or crystal-specific geometry unless a demonstrated requirement justifies them.
- A generalized component-instance framework or new BANNER Model.
- Multiple embedded raster images, external image links, or arbitrary mixed SVG rendering beyond the bounded hybrid ARTWORK source interpretation contract.
- Artwork boundary `extend` or `expand` policies.
- Configurable general-purpose layer ordering when fixed semantic precedence suffices.
- Automatic assignment of xTool processing parameters from arbitrary SVG groups or colors.
- Broader project management, nesting optimization, or machine-specific manufacturing orchestration.
- Broader SHAPE physical realization changes, including explicitly configurable absence of Base, generalized zero-volume component omission beyond existing behavior, uniform Z-raise semantics, revised raised/inlaid component partitioning, and additional independent 3MF objects. Preserve implemented residual Base participation and agreed future design considerations in `FUTURE.md`.
- Physical extrusion of new reusable decorations, clipping behaviors, and enlarged Artwork beyond existing supported 3MF capabilities.
- Perimeter physical realization, including `shape_perimeter_fill_raise`, physical Base partitioning, and independent 3MF geometry. First-class planar Perimeter registration, `shape_perimeter_width`, and `shape_perimeter_fill_color` are implemented.

## Phase Execution Checklist

For each coherent capability, including consolidated related slices:
- [ ] Reload HEAD and inspect relevant permanent specifications, implementation, and tests.
- [ ] Confirm reproductions and existing capabilities before editing.
- [ ] Resolve open semantic decisions; revise normative documentation first.
- [ ] Define meaningful behavioral test boundaries, observe RED against unchanged production code, and evaluate ownership and separation of concerns before GREEN.
- [ ] Reconcile justified specification and test refinements.
- [ ] Implement the smallest coordinated GREEN change.
- [ ] Run focused tests, applicable non-slow tests, Ruff, and Pyright.
- [ ] Perform manufacturing acceptance when the contract requires it.
- [ ] Update documentation, record completion evidence, and identify the next slice.
- [ ] Commit only the verified, scoped change.

## Next Action — Verify Slice 10.6c (Raster/hybrid clipping and precedence)

Run focused raster-clipping and occupied-fit tests, existing vector
precedence tests, applicable non-slow tests, Ruff and Pyright locally.
Rebuild the sunset hybrid coaster using its established occupied fit and
an enlarged clip Realization (`shape_artwork_boundary_policy="clip"`,
`shape_artwork_clip_region="border"`, scale multiplier approximately
1.25). Check actual interruptions in the Inner Ridge, preserved
transparent gaps, unchanged Outer Ridge and CUT contour, registered
layout, separate bitmap and vector processing, and XS save/reload.
Verify explicit `base` clipping and transparent-only viewport cropping
with a large transparent-margin raster or hybrid source (the tests
provide synthetic fixtures). Compare original/derived PNG hashes,
pixel window and dimensions in the composition manifest; source
Products remain unchanged. Close Phase 10.6 only after recording
local test and manual verification evidence. Then proceed with 11.1.

### Subsequent action — Slice 11.1 (NEEDLEPOINT technical study and specification)

Reload HEAD and review the repository instructions, the registered ARTWORK
Product/Realization contracts, and the Phase 11 boundaries above. Examine the
current reference implementations and their licenses (StitchIt,
trifun-stitch-cli, CrossStitchApp, and Embroiderly as an independent importer)
and the published OXS interchange specification. Compare representative
source-preserving raster and native-vector inputs, deterministic sampling,
perceptual color reduction/matching, unstitched transparency, grid rounding,
thread palette provenance and interoperability. Identify existing LAB machinery
that can be reused without invoking another Model's Stages.

Deliver the technical assessment and proposed normative NEEDLEPOINT definition
before RED. Resolve the initial grid, mesh, dimension, palette, fitting,
coordinate and Product contracts, including the intended OXS compatibility
target and a local verification plan. Keep physical canvas scanning,
registration, warping and direct printing in FUTURE. Do not begin an
implementation or select dependencies until the study and contract justify them.

Deliver complete repository-relative files in one ZIP per requested coherent
slice. The operator runs all tests and quality checks locally and owns commits.
