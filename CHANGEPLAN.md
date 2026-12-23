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

Flat Library and standalone Artifact ownership, context-aware commands, copy-first legacy migration, interactive source intake and default inactive CREATE annotation are implemented. Preserve the operator-accepted workflow and its regression coverage. Planar Perimeter registration and independent SVG fill, reusable rectangular geometry, decoration-only blank SVG controls, business-card contact fields and vCard intake, bounded reusable SVG decorations, and the 89 mm circular `shape.coin` Variant are implemented. These development activities are closed; outstanding acceptance checks are recorded separately below. Additional commercial blank Variants and custom outlines are deferred to FUTURE. Native multi-canvas XS assembly is implemented and operator-accepted for representative vector, raster and decorated/perimeter SHAPE Products. `artifact xs` consumes selected current canonical SVG Products at the application boundary, not within Model execution. External applications and operators own equipment, materials, operation assignment and calibration. Phase 10.5 adds explicitly selected hybrid ARTWORK (one embedded PNG with native filled paths) and registered shared placement into SHAPE SVG/XS. The operator authorized its closeout after inspecting the sunset coaster. Consolidated Phase 10.6 is implemented and operator-accepted: occupied-envelope fitting, explicit clipping boundaries and planar precedence for vector, raster and hybrid content preserve the nominal blank and supported XS editability. Phase 11 — NEEDLEPOINT is now the active development scope.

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

| Order | Slice | Primary result |
| --- | --- | --- |
| Closed | 11.1 — Technical study and normative definition | Source and license review; baseline contracts |
| Closed development | 11.2 — Registered stitch grid and exact PNG | Independently buildable NEEDLEPOINT Realization; remaining acceptance checks retained |
| 1 | 11.3a — Quality metrics and benchmark fixtures | Reproducible baseline and diagnostic comparison |
| 2 | 11.3b — Edge-preserving preprocessing and spatial sampling | Evidence-led detail retention without registration or occupancy changes |
| 3 | 11.3c — Thread palettes and perceptual color matching | Local, provenance-recorded palettes and deterministic matching |
| 4 | 11.3d — Confetti reduction and spatial color optimization | Optional coherence improvements with protected detail |
| 5 | 11.3e — Automatic processing profiles and comparative evaluation | Bounded, reviewable profile selection or a documented decision to retain the baseline |
| 6 | 11.4 — OXS, sharing preview and acceptance | Independent exports and external editor verification |

**Dependency policy:** Execution order is the table order. Former Phases 12
and 13 were consolidated into completed Phase 10.6. Phase 11 is an independent
consumer of registered ARTWORK and does not depend on SHAPE or XS. The former
conditional Phase 14 (hierarchical neutral SVG assembly) remains in FUTURE
until a separate jig, single-workspace or interchange requirement justifies
it. Do not duplicate native XS capabilities.
Independent defects may be corrected earlier without changing Product or dependency
contracts.

---

## Prior Development Closeout — Outstanding Verification

Development scope for Phases 8, 7A, 9.1, 7B.1 and all of Phase 10 is closed.
Earlier operator-reported fast-suite results are retained below for context.
The Phase 10.6c baseline includes the complete slow and non-slow suite.
No additional blank catalog development is scheduled.

| Capability | Operator-reported verification |
| --- | --- |
| Phase 8 — planar Perimeter | 2,960 non-slow tests, Pyright and Ruff at `6017b4d` |
| Slice 7A.1 — rectangular geometry and SVG presentation | 2,980 non-slow tests, Pyright and Ruff at `96c3534` |
| Slice 7A.2 — business card, contact fields and vCard | 3,004 non-slow tests, Pyright and Ruff at `b21f1e2` |
| Slice 9.1 — reusable SVG decorations | 3,029 non-slow tests, Pyright and Ruff at `198bc9d` |
| Slice 7B.1 — circular coin blank | All non-slow tests, Pyright and Ruff pass; committed at `d00f0f76` (count not reported) |
| Phase 10 — native XS assembly, including outlined-label metadata correction | 3,048 non-slow tests, Pyright and Ruff at `63e48edf` |
| Phase 10.5 — hybrid ARTWORK | 3,068 non-slow tests, Pyright and Ruff |
| Phase 10.6 — occupied fitting, boundary policies and vector/raster/hybrid planar precedence | **3,420 tests including slow and non-slow, Pyright and Ruff GREEN; manual tests accepted** at `ade68b258dd5edd91caef06302990d16bbeab630` |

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
of arbitrary SVG compatibility or actual laser manufacturing calibration.

**Phase 10.5/10.6 closeout:** The sunset coaster provided the representative
hybrid occupied-fit case. The operator confirmed that the sunset fills the
intended area, border and ridge are unchanged under occupied fit, bitmap and
vector remain separate, and XS survives edit/save/reload (10.6a). The wing
fixture demonstrated precedence across the Inner Ridge, including preservation
of a hole exposing the underlying ridge; XS loaded and round-tripped (10.6b).
Raster/hybrid clipping, protected labels/QR, source preservation, viewport
cropping and concise CLI error reporting completed 10.6c. The operator reported
all manual tests passing and the full 3,420-test suite, Pyright and Ruff GREEN.
Phase 10 is closed; no further fitting or precedence implementation is
scheduled. Preserve the current supported SVG/XS contracts.

The remaining checklist concerns specific stock and importer acceptance not
individually evidenced by the reported suite or representative round-trips.
These are not additional implementation phases or prerequisites for Phase 11.
Resolve observed defects at the appropriate owning boundary.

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

## Phase 11 — NEEDLEPOINT Model and Counted-Stitch Products

**Status:** Slice 11.1 accepted at
`51d96aeace443309f45c299ae4bfbe4c016bcfb7`. Slice 11.2 implementation
committed at `064e46d02e2faa1bcbddd3568ed7742025c978e8`; operator-reported
**3,132 non-slow tests, Pyright and Ruff GREEN**. Development of 11.2 is
closed. The operator approved expanding 11.3 to investigate stitchability
and fine-detail retention as well as thread palettes. Slice 11.3a
quality diagnostics and synthetic fixtures delivered for local
RED/GREEN verification, based on `01346f368351c54b7bd289fc8eb83e2edbcf061b`.
Outstanding slow and manual checks remain part of Phase 11 acceptance.

### Purpose

Convert registered Artwork to a physically dimensioned, color-limited
counted-stitch design for needlepoint canvas preparation and sharing. Optimize
recognizability and stitchability as well as color fidelity; no single metric
is a substitute for operator review. A
5-inch design at 18 mesh has 90 horizontal stitch locations. Exact PNG, OXS
and enlarged preview derive from one canonical grid.

The normative contract for the initial Model is
[`model/models/needlepoint/DEFINITION.md`](src/lowkey_artifact_builder/model/models/needlepoint/DEFINITION.md).
The accompanying
[`TECHNICAL_STUDY.md`](src/lowkey_artifact_builder/model/models/needlepoint/TECHNICAL_STUDY.md)
records the source survey, license decisions, algorithm rationale and local
comparison plan. The source survey is complete; empirical comparison and
interoperability results must be obtained during implementation. Do not
represent those checks as already passed.

### Architectural boundaries

- Normal Model/Variant/Realization, parameters, dependency resolution,
  annotation, Stages, persistence and Product publication.
- ARTWORK interprets the source; NEEDLEPOINT consumes one explicitly selected
  registered raster, vector or hybrid Product. No SHAPE/COIN/XS dependency,
  implicit tracing, printer-color mapping or duplicate source intake.
- One canonical indexed grid and distinct unstitched state. All exports agree
  exactly on positions, counts, palette and orientation. Preview is not the
  pixel-exact manufacturing PNG.
- Local thread palettes only when explicitly selected, with provenance and
  content-based invalidation. No bundled unlicensed manufacturer data.
- Analysis, preprocessing, sampling, color assignment, optional spatial
  refinement, quality diagnostics and export are NEEDLEPOINT responsibilities.
  Use the existing declarative Stage/Product dependency graph and normal
  configuration/Feature participation. These are processing responsibilities,
  not a prescribed set of new Stages. No parallel pipeline framework.
- Preserve the 11.2 baseline for unchanged configurations. No implicit
  dithering, detail deletion, occupancy change or modification of ARTWORK.
  New policies must be opt-in until comparative evidence and explicit
  acceptance justify changing defaults.
- No mandatory GUI, external conversion service, new rendering stack, physical
  canvas calibration or unsupported stitch types. Prefer existing dependencies;
  review any proposed addition separately before implementation.

### Completed foundation — Slices 11.1 and 11.2

The baseline implements the opt-in `needlepoint.default` Realization,
explicit registered raster/vector/hybrid producer binding, area-and-alpha
sampling, occupied-only RGB reduction without dithering, canonical indexed
Grid and independently selectable exact PNG. Preserve existing publication,
parameter annotation and minimal execution contracts. The direct-build
provenance correction is included in accepted HEAD.

The operator successfully built the background-removed `cuervo-gold` raster
at 18 mesh, 5 inches (90 × 202 cells) and 3.61 inches (65 × 146 cells);
the shared image dimensions were verified. At the smaller size, lettering
and shadow/edge variation lose detail and introduce distracting stitches.
This is evidence motivating quality work, not a measured comparison of
alternative algorithms. Chat image copies were WebP, so they do not verify
the original exact PNG's palette count.

Carry forward: run slow vector/hybrid rendering and applicable full suites;
inspect original lossless PNGs and grid counts/parity; compare registered
raster, vector and hybrid at two mesh sizes; verify source preservation,
producer selection and incremental reuse. Do not claim those manual checks
or external conversion benchmarks have already passed.

### Slice 11.3a — Quality metrics and benchmark fixtures

Implementation delivered for verification. Canonical `quality/report`
(`60-quality/quality.json`) is explicitly requested via `--product quality`;
it observes Sample and Grid, does not require/publish PNG, never edits
the Grid and uses ordinary incremental execution. The exact metric schema
is now specified in NEEDLEPOINT DEFINITION. Synthetic fixtures include
component connectivity, alpha/white, letter/counter/shadow/intentional
accent and smooth gradient at multiple target sizes and caps. Real
operator comparison and remaining local verification are still required.

- Establish the baseline using the unchanged 11.2 policy. Create small,
  deterministic synthetic fixtures with isolated noise, diagonal strokes,
  punctuation, narrow lettering/counters, near-color shadow fringes,
  gradients, opaque white, transparent holes and asymmetric registration.
  Add representative operator-supplied photo, architecture, pet, lettering,
  sunset/hybrid and authored pixel-art cases where rights permit.
- Define and test the diagnostic measures in NEEDLEPOINT DEFINITION and
  the comparison protocol in TECHNICAL_STUDY. Measure connected color
  components, isolated stitches, small islands, rare colors, boundaries,
  perceptual error, protected feature retention and occupancy. Persist a
  versioned quality diagnostic Product with grid/source/policy provenance
  using ordinary Stage ownership; do not make diagnostics a required
  predecessor of exact PNG or OXS. Do not edit the stitch grid.
- Establish comparable baselines at fixed mesh/width/color limits; record
  actual values, source identities, exact PNG parity and visual crops.
  RED/VERIFY: exact known metric counts, alpha exclusion, diagonal
  connectivity, zero/invalid cases, deterministic diagnostics,
  independent selection/freshness and unchanged baseline manufacturing.
  The exact diagnostic schema/selection contract is defined in
  NEEDLEPOINT DEFINITION; automatic feature detection is not claimed.
  Test explicit synthetic feature expectations and inspect operator crops.

### Slice 11.3b — Edge-preserving preprocessing and spatial sampling

- Compare stitch-scale-aware, alpha-safe edge-preserving smoothing and
  simplification before averaging. Investigate bilateral/guided or other
  local filters, dominant-color and contrast-aware sampling; use the
  simplest candidate supported by the evidence and existing dependencies.
  Treat superpixel/joint optimization as a research alternative, not a
  mandatory runtime or dependency.
- Registered ARTWORK is immutable. Maintain shared hybrid placement,
  page dimensions, existing occupancy mask and output grid geometry.
  Do not invent opacity, flatten to white, shift, stretch or crop.
  Render/sampling resolution choices for candidate modes must be bounded,
  documented and deterministic. Preserve baseline samples and behavior
  for the existing configuration.
- RED/VERIFY: flat colors, alpha edges, hidden RGB, thin strokes, shadow
  halos, registration at two mesh sizes and source/Realization isolation.
  Compare to the unprocessed baseline at identical dimensions and color
  cap; justify a candidate's detail benefit and any color/complexity cost
  before implementing or promoting a policy.

### Slice 11.3c — Thread palettes and perceptual color matching

- Implement the existing local JSON palette specification, including
  Realization-scoped optional input, identity, provenance, digest and
  validation. Map reduced RGB centers to available thread colors using
  deterministic CIE76 nearest matching and exact-code ties, merge duplicate
  assignments and preserve occupancy and color cap.
- RED/VERIFY: malformed or missing palette, path safety, code/name retention,
  ties and duplicate RGB/code handling, exact PNG/grid parity, unchanged
  unrestricted RGB, cache invalidation on palette byte changes without
  upstream sampling or preprocessing. Use synthetic palette fixtures;
  verified operator-supplied Silk & Ivory or DMC data is optional.
- Compare CIE76 against other perceptual metrics, including CIEDE2000, on
  documented cases; amend the matching contract before adopting an
  alternative. Do not download or fabricate manufacturer color tables.

### Slice 11.3d — Confetti reduction and spatial color optimization

- Investigate opt-in local connected-component analysis and region merging
  after color assignment (including thread mapping when selected). Penalize
  unnecessary fragmentation and near-color edge noise while protecting
  thin lines, lettering, intentional isolated marks and high-contrast
  details. No automatic creation/deletion of occupied cells; reassignment
  uses only allowed palette entries, with deterministic tie rules and
  canonical reindexing/counts. Do not apply unconditional majority or
  morphology to the entire grid.
- Evaluate 4- and 8-neighbor components, local perceptual replacement
  cost, edge evidence and small-region/rare-color tradeoffs. Keep no-op
  baseline policy. Bounds, passes, protection and stopping conditions
  must be specified before RED; no open-ended optimization.
- RED/VERIFY: isolated low-contrast artifact versus intentional dot,
  diagonal strokes, counters, palette cap/membership and transparency,
  deterministic no-op and enabled modes, all-export parity, downstream
  invalidation without unnecessary upstream computation.

### Slice 11.3e — Automatic processing profiles and comparative evaluation

- Evaluate a small set of named, versioned NEEDLEPOINT processing profiles
  (candidate names: exact/baseline, photographic, illustrative, graphic,
  auto). A profile configures existing Model-owned processing policies;
  it is not a new Model, engine, or manufacturer Variant. Names, parameter
  definitions, defaults, selection criteria and override precedence
  require a normative decision before implementation.
- Compare baseline and candidate profiles across the fixed 11.3a fixtures.
  If automatic or region-adaptive selection is justified, bound candidate
  count/runtime/memory, record deterministic selection and provenance,
  preserve geometry/occupancy, retain an explicit baseline override, and
  use operator review of visual/detail crops together with quality metrics.
  Do not claim semantic text recognition or guaranteed superior results.
  No default change without operator acceptance; retaining the baseline
  is a valid outcome for unsupported or inconclusive candidate policies.
- RED/VERIFY: validated profile configuration, deterministic resolution,
  policy fingerprint invalidation and Realization isolation, exact mode
  regression, resource bounds, profiles at equal mesh and color cap,
  protected-detail retention and no silent changes to prior configurations.

### Slice 11.4 — OXS, sharing preview and acceptance

- Add independent OXS and oversized nearest-neighbor preview Products from the
  canonical grid, extending normal BUILD selection and publication only as
  needed. Document supported Products, explicit selection and examples in the
  CLI README. Ensure preview does not overwrite the exact-grid PNG.
- RED/VERIFY: OXS XML and palette/cloth indices, top-left coordinates,
  rectangular dimensions and mesh, code/color and full-stitch count parity,
  transparent holes versus white stitched cells, deterministic exact PNG and
  preview, independent Product selection and freshness, unsupported data
  rejection, no partial publication. Verify Library and standalone contexts.
- Open exported OXS in an independent compatible editor, preferably
  Embroiderly, and compare with the authoritative grid and exact PNG
  (including the asymmetric boundary fixture). Record application/version,
  observed orientation, physical dimensions, colors, thread identifiers,
  unstitched cells and any import limitations. Test palette mapping with a
  verified local manufacturer palette if available; do not claim one without
  evidence.
- Complete carried-forward 11.2 checks and 11.3 comparison/quality review.
  Run applicable slow/non-slow tests, Ruff and Pyright locally, confirm
  incremental reuse and unchanged existing manufacturing paths. Record
  actual acceptance evidence and close Phase 11 only when the initial
  Product contract is met.

### Completion

The operator can use normal BUILD selection to obtain a sized,
color-limited, stitchable needlepoint chart with measured quality and explicit
processing choices, without manually transferring intermediate
files, using a GUI converter or uploading customer Artwork. An independently
verified OXS chart, exact PNG and enlarged preview agree with one grid.
Scanner/camera registration, actual canvas intersection geometry, image
warping and calibrated printing remain independent future work.

---

## Deferred Work and Explicit Non-Goals

These are not additional active phases. Revisit them only when a real manufacturing requirement justifies a separate specification and plan:
- **Depth-map generation** using a future `artwork_depth` Realization (potentially Depth Anything V2 Small), including model selection, source masking, normalization, depth-map provenance, and licensing review.
- **Depth-map grayscale compatibility validation:** compare an ARTWORK depth map's actual minimum/maximum grayscale values with existing SHAPE component fills (for example `shape_outer_ridge_color`, `shape_border_fill_color`, and `shape_label_color`), warn about or reject specifically defined incompatible depth relationships, and preserve intended component heights. Do not add depth-specific SHAPE parameters by default.
- **Depth-map xTool manufacturing calibration:** verify whether xTool Studio treats vector SVG grayscale fills and embedded grayscale rasters consistently, including the relationship between luminance, power, passes, and physical material removal. A grayscale value does not itself guarantee a particular removal depth.
- Native height-field-to-mesh or 3MF relief generation, if future manufacturing needs it. Ordinary raster-preserving SHAPE SVG composition must not depend on it.
- Advanced XS processing-profile assignment, machine automation, additional native payloads, and unsupported SVG representations (including arbitrary masks/clips, gradients, text and arbitrary effects) remain deferred. The implemented bounded canonical planar clipping and placement support does not authorize arbitrary SVG effects; preserve explicit rejection of other unsupported representations.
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

## Next Action — Verify Slice 11.3a

Install the coordinated source and tests. Run focused quality and needlepoint
acceptance tests, applicable full non-slow and slow suites, Pyright and Ruff.
Verify independent diagnostic/PNG selection, freshness, canonical paths,
metric counts, provenance and unchanged conversion. Build the Cuervo cases
at the documented mesh, widths and color caps and inspect lossless reports,
samples and lettering crops; record actual baseline measurements before
selecting preprocessing candidates in 11.3b. Keep outstanding 11.2 checks
in the acceptance record. Do not introduce new defaults, dependencies or
unverified empirical claims. After accepted 11.3a, reload HEAD for 11.3b.
