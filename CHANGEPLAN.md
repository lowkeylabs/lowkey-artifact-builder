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

Flat Library and standalone Artifact ownership, context-aware commands, copy-first legacy migration, interactive source intake and default inactive CREATE annotation are implemented. Preserve the operator-accepted workflow and its regression coverage. Planar Perimeter registration and independent SVG fill, reusable rectangular geometry, decoration-only blank SVG controls, business-card contact fields and vCard intake, bounded reusable SVG decorations, and the 89 mm circular `shape.coin` Variant are implemented. These development activities are closed; outstanding acceptance checks are recorded separately below. Additional commercial blank Variants and custom outlines are deferred to FUTURE. Native multi-canvas XS assembly is implemented and operator-accepted for representative vector, raster and decorated/perimeter SHAPE Products. `artifact xs` consumes selected current canonical SVG Products at the application boundary, not within Model execution. External applications and operators own equipment, materials, operation assignment and calibration. Phase 10.5 adds explicitly selected hybrid ARTWORK (one embedded PNG with native filled paths) and registered shared placement into SHAPE SVG/XS. The operator authorized its closeout after inspecting the sunset coaster. Consolidated Phase 10.6 is implemented and operator-accepted: occupied-envelope fitting, explicit clipping boundaries and planar precedence for vector, raster and hybrid content preserve the nominal blank and supported XS editability. Phase 12 — SHAPE rectangular name-tag composition is implemented and development is closed: preferred-name resolution, protected upper-name geometry, bounded automatic and explicit lower-band logo/contact/QR layouts, and shared contact data across independent rectangular SVG/XS Products. Preserve the business-card contract and the existing ARTWORK, SHAPE and application-level XS ownership boundaries. Phase 11 — NEEDLEPOINT retains outstanding detailed Product and interoperability verification; Phase 13.1 — configurable SHAPE contact composition is the newly scheduled development slice.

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
| Active (RED) | 13.1 — Configurable SHAPE Contact Composition | Ordered styled contact fields and matched occupied Artwork/contact height |
| Closed | 11.1 — Technical study and normative definition | Source and license review; baseline contracts |
| Closed development | 11.2 — Registered stitch grid and exact PNG | Independently buildable NEEDLEPOINT Realization; remaining acceptance checks retained |
| Closed | 11.3a — Quality metrics and benchmark fixtures | Reproducible baseline and diagnostic comparison |
| Closed | 11.3b — Edge-preserving preprocessing and spatial sampling | Evidence-led detail retention without registration or occupancy changes |
| Closed | 11.3c — Thread palettes and perceptual color matching | Local, provenance-recorded palettes and deterministic matching |
| Closed | 11.3d — Confetti reduction and spatial color optimization | Optional coherence improvements with protected detail |
| Closed | 11.3e — Automatic processing profiles and comparative evaluation | Bounded, reviewable profile selection or a documented decision to retain the baseline |
| Closed development | 11.4 — OXS, sharing preview and acceptance | Independent exports and operator-reported HC Align import; remaining checks retained |
| Closed development | 11.5 — Printable palette PDF | Grid-derived RGB/thread key and stitch counts; detailed print verification retained |

**Dependency policy:** Phase 11 development is implemented; only its
outstanding acceptance remains active. The earlier fitting and precedence
phases (formerly numbered 12 and 13) were consolidated into completed
Phase 10.6, distinct from the now-closed rectangular name-tag Phase 12.
Phase 11 is an independent consumer of registered ARTWORK and does not depend on SHAPE or XS. The former
conditional Phase 14 (hierarchical neutral SVG assembly) remains in FUTURE
until a separate jig, single-workspace or interchange requirement justifies
it. Do not duplicate native XS capabilities.
Independent defects may be corrected earlier without changing Product or dependency
contracts.

---

## Phase 13 — Configurable SHAPE Contact Composition

**Status:** Phase 13.1 RED observed against HEAD
`3f3898c540a4ba4702dfd8e870c6a77b35f3d020`: 43 collected, 42 failed on the
unimplemented presentation contract, one legacy grouping test passed.
The SHAPE-only GREEN implementation is prepared for operator verification;
no complete local GREEN or manufacturing acceptance is claimed.
The operator reported a Pyright invariant-dictionary error in the
Phase 13.1 fingerprint test; the Phase 13.2 delivery fixes the test
by explicitly typing its heterogeneous cases.

### Slice 13.1 — Ordered styled contact and matched Artwork height

The formal contact/vCard remains authoritative. The motivating name tag
requires a prominent preferred name above the maker's mark and six ordered
contact lines, with the full name and organization equally bold and the
Artwork/contact occupied top and bottom edges aligned. Reuse the same
presentation policy for rectangular business cards.

The normative contract is in SHAPE DEFINITION.md. Introduce Compose
parameters `shape_field_order`, `shape_field_styles`, and
`shape_field_artwork_fit`; default settings retain existing behavior.
Implement granular ordered groups only when presentation is explicitly
configured. Joint fitting uses actual measured glyph and occupied Artwork
bounds rather than nominal SVG dimensions or fixed horizontal allocations.
Preserve QR quiet zone and size, optional CUT, source bytes and independent
selectability. Both contact layouts get ordering and typography. Matched
fit is supported for automatic name-tag pairs with optional QR and
ordinary rectangular contact pairs without QR. Explicitly reject infeasible
or conflicting placement and minimum-em requirements; keep manual paired
QR, arbitrary templates and extra media out of scope.

RED files:

- `tests/model/shape/test_contact_presentation.py`: parameter discovery,
  validation, vCard independence and fingerprint behavior.
- `tests/acceptance/test_contact_presentation.py`: actual SVG order,
  typography, legacy compatibility, matched registered bounds and
  supported vector/raster/hybrid and independent XS evidence.

Expected RED: public configuration or Compose rejects/ignores the three
unimplemented parameters, or fails the specified geometry/presentation
assertions. Existing baseline behavior must remain GREEN. A missing
dependency, fixture/typing defect or collection error is not meaningful RED.
After the operator reports the actual failures, implement the smallest
coordinated SHAPE-only GREEN change. No engine, source interpretation,
native XS writer or physical extrusion changes are anticipated.

Local verification:

```sh
uv run pytest tests/model/shape/test_contact_presentation.py tests/acceptance/test_contact_presentation.py
uv run pytest -m "not slow"
uv run pytest
uv run ruff check
uv run pyright
```

- [x] Reload HEAD and establish the normative specification.
- [x] Construct RED behavioral tests; no production source edits.
- [x] Observe RED locally and classify failures (42 failed, one passed).
- [x] Prepare whole-file GREEN delivery; update the existing Compose inventory
  and isolate the padded-page byte-preservation acceptance fixture from the
  established transparent-only viewport crop.
- [ ] Verify focused tests, regression suites, Ruff and Pyright.
- [ ] Open the nominal 86.36 × 53.34 mm maker's-mark name tag and matched
  business-card front in xTool Studio; check full name/company typography,
  fit, independent field/Artwork/CUT selection and save/reopen. Test QR on
  stock where applicable; verify actual dimensions, legibility and no
  unintentional cutting on pre-cut aluminum.
- [ ] Record operator acceptance and close Phase 13.1.

### Slice 13.2 — Physical Artwork sizing and alignment

Operator-approved follow-on to 13.1. Introduce four Compose-only SHAPE
parameters: `shape_artwork_width`, `shape_artwork_height`,
`shape_artwork_horizontal_align` and `shape_artwork_vertical_align`.
See SHAPE DEFINITION.md for normative rules. One exact physical dimension
may be specified in millimeters with unit relative scale. Reuse the
selected registered or occupied fitting bounds, preserve proportions,
and retain existing boundary policies. Rectangular anchors position the
Artwork (or matched-height Artwork/contact pair), followed by existing
physical offsets in independent mode. Exact sizing applies to all
geometry; edge alignment is rectangular only. An exact matched target
must fit both the geometry and the text em constraints. Do not change
Shape Structure, upstream Artwork Products, XS writer or physical blank.

RED behavioral tests (apply before the production replacement files if
observing RED separately):

- `tests/model/shape/test_artwork_placement.py`: discovery, validation,
  exact dimension/scale conflicts, geometry constraints, Compose fingerprints.
- `tests/acceptance/test_artwork_placement.py`: physical dimensions for
  vector/raster/hybrid and circle/rectangle, offsets, occupied padding,
  matched-height and lower-band anchors, containment and explicit clipping.

The combined RED/GREEN whole-file delivery also includes the Phase 13.1
Pyright test correction and updated exact Compose parameter inventory.

- [x] Agree scope and normative documentation.
- [x] Construct behavioral RED tests and coordinated GREEN source.
- [ ] Observe RED locally against the pre-13.2 source.
- [ ] Verify focused and full pytest, Pyright and Ruff locally.
- [ ] Verify actual SVG/xTool dimensions, placement and independent selection.
- [ ] Record acceptance and close 13.2.

```sh
uv run pytest tests/model/shape/test_artwork_placement.py tests/acceptance/test_artwork_placement.py
uv run pytest tests/model/shape/test_contact_presentation.py tests/acceptance/test_contact_presentation.py
uv run pytest -m "not slow"
uv run pytest
uv run ruff check
uv run pyright
```

### Slice 13.3 — Independent contact block alignment

The operator reported 3,320 non-slow tests, Pyright and Ruff GREEN after
the 13.2 resolver fix. Subsequent SVG previews confirmed the intended
name-tag matched layout and motivated independent vertical centering on
the card front. This does not close unreported slow or manufacturing checks.

Introduce Compose-only `shape_field_horizontal_align` (left/center/right)
and `shape_field_vertical_align` (top/middle/bottom). Defaults left/top
retain the prior occupied contact placement. Reuse the existing maximal
free rectangle, glyph measurement and common scale; align the occupied
contact column within it after margins and obstacle gaps. Internal line
alignment remains left. Lower name-tag contact uses its existing slot;
the preferred-name band remains centered and protected. Matched-height
uses Artwork anchors for the pair and rejects nondefault contact anchors.
No change to formal contact/vCard, QR construction, ARTWORK, Structure, XS
or stock geometry. See SHAPE DEFINITION.md.

RED behavioral files (apply these two before production replacements to
observe RED separately):

- `tests/model/shape/test_contact_alignment.py`: enum discovery, validation,
  matched conflict, QR/data invariance, Compose fingerprints and all nine
  combinations of horizontal/vertical occupied anchors with synthetic
  measured glyphs and obstacle clearance.
- `tests/acceptance/test_contact_alignment.py`: physical SVG vertical
  centering of independently sized Artwork/contact and lower name-tag
  alignment without changes to name, Artwork, typography or CUT.

GREEN whole-file delivery includes updated documentation and exact Compose
parameter inventory. Built against the delivered Phase 13.2 source plus
the resolver correction.

- [x] Agree scope and define contact-anchor behavior.
- [x] Construct RED tests and coordinated GREEN source.
- [ ] Observe RED locally against the pre-13.3 source.
- [ ] Verify focused tests, regression suites, Pyright and Ruff.
- [ ] Inspect card front and independent name-tag SVG/XS on actual stock.
- [ ] Record operator acceptance and close 13.3.

```sh
uv run pytest tests/model/shape/test_contact_alignment.py tests/acceptance/test_contact_alignment.py
uv run pytest -m "not slow"
uv run pytest
uv run pyright
uv run ruff check
```

---

## Prior Development Closeout — Outstanding Verification

Development scope for Phases 8, 7A, 9.1, 7B.1, all of Phase 10 and
rectangular name-tag Phase 12 is closed. Earlier operator-reported fast-suite
results are retained below for context. Phase 10.6c and Phase 12.3 include
operator-reported complete slow and non-slow suite results.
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
| Phase 12.1 — preferred-name region and QR partition fills | 3,266 non-slow tests, Pyright and Ruff GREEN; manual tests passed at `6cc1c87` |
| Phase 12.2 — bounded lower-band logo/contact/QR composition | 3,279 non-slow tests, Pyright and Ruff GREEN; manual tests passed at `6b2814319052a736784061e6c328a44c96020d03` |
| Phase 12.3 — rectangular identity and multi-canvas XS acceptance | **Full slow and non-slow test suite, Pyright and Ruff GREEN** at `39c78bba3071fd7f095cad16dc1eb763d12a1031` (total count not reported) |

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

**Phase 12 closeout:** The operator accepted 12.1 and 12.2 manual tests
and reported all tests, Pyright and Ruff GREEN for 12.3. The implemented
lower-band presets retain manual fallback, disjoint Artwork/QR geometry
without redundant SVG masks and geometric QR size diagnostics. The final
slice adds
automated hybrid-logo coverage and verifies source-less landscape and portrait
name tags and a business card sharing Artifact-level contact fields, with an
imported nickname in the portrait tag and the formal identity preserved in
the business card. Selected canonical SVGs assemble into independent native
XS canvases without unrelated 3MF execution. The fixture respects ordinary
whole-parameter replacement across configuration scopes. Phase 12.3 required
no production functionality, new parameters, dependencies or Models.
Automated SVG/XS verification is not evidence of an external xTool Studio
round-trip or of actual engraved-stock performance. No further Phase 12
development is scheduled.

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
- [ ] **Name tag (Phase 12):** Verify measured blank width, height and
  corner radius for both orientations; no unintended CUT or background fill
  on pre-cut stock. Check short and long preferred names at conversation
  distance and independence of the name band from lower contact/logo content.
- [ ] **Name tag logo and QR (Phase 12):** Compare vector, raster and hybrid
  logos in actual use; confirm logo and QR remain disjoint from the name band
  and one another, with unchanged embedded bitmap bytes in canonical SVG/XS
  where no preprocessing is required.
- [ ] **Rectangular identity XS (Phase 12):** Open source-less landscape and
  portrait tags and a business card, including a logo/QR layout, in xTool
  Studio. Select independent foreground elements, save and reopen; record
  actual application/version and observed editability.
- [ ] **Engraved rectangular stock (Phase 12):** Scan website and vCard QR
  codes using a phone and verify the expected URL/formal contact, contrast,
  quiet zone and physical module size. Geometric fit alone is not proof
  of scanning or physical readability.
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
quality diagnostics and synthetic fixtures accepted at
`2476677a95a767ffda008194b44ac7227d269e06`; operator-reported tests,
Pyright and Ruff GREEN (test count not reported). Slice 11.3b accepted at
`086f91649c8d2600406758dd79cb9bee5e1a3c63`; operator-reported
**3,155 non-slow tests, Pyright and Ruff GREEN**. Edge-preserving
sampling remains opt-in. Slice 11.3c accepted at
`380f97774982853c51ae97695ecd87b682849d02`; operator-reported
**3,184 non-slow tests, Pyright and Ruff GREEN**; local threads.json
and Artifact generation successful. Slice 11.3d accepted at
`4a68f3f4630ccf4ab427d3a21a758906dd41b4f7`; operator-reported
**3,203 non-slow tests, Pyright and Ruff GREEN**, Cuervo manual
comparison accepted. Slice 11.3e accepted at
`4a906e77cbeac9f46e92c728a278204766aab9a5`; operator-reported
**3,245 non-slow tests, Pyright and Ruff GREEN**, Cuervo auto-profile
manual verification accepted.
Slice 11.4 OXS/preview and 11.5 palette PDF development are also accepted
(see below). The later Phase 12.3 HEAD has operator-reported full slow and
non-slow suites, Pyright and Ruff GREEN. Retain detailed manual verification
and interoperability checks until directly evidenced.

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

Carry forward: the full slow and non-slow suite was reported GREEN at the
later Phase 12.3 HEAD. Inspect original lossless PNGs and grid counts/parity;
compare registered raster, vector and hybrid at two mesh sizes; confirm
source preservation, producer selection and incremental reuse in representative
operator builds. Do not claim those manual checks or external conversion
benchmarks have already passed.

### Slice 11.3a — Quality metrics and benchmark fixtures (accepted)

Development complete; independent quality Product, baseline reference,
synthetic metric and feature fixtures committed and operator-verified.
Cuervo baseline supplied by the operator: 18 mesh, 3.61 inches, 65 × 146,
six occupied colors (cap six), 7,036 occupied / 2,454 unstitched, zero
occupancy mismatches. Four-connected components: 351 (148 singleton,
41 two-cell); eight-connected: 300 (113 singleton, 29 two-cell). Mean
CIE76 10.9707, p95 30.3516. Full comparative matrix and manual feature
retention are not yet established; see TECHNICAL_STUDY.

### Slice 11.3b — Edge-preserving preprocessing and spatial sampling (accepted)

The optional half-stitch sampling candidate and immutable area reference
are implemented and operator-verified. Cuervo six-color edge-preserving
report (18 mesh, 3.61 inches, 65 × 146): 7,036 occupied / 2,454
unstitched, zero mismatches, 443 four-connected components (191
singletons, 66 two-cell), 362 eight-connected components (131
singletons, 60 two-cell), mean CIE76 12.2022, p95 33.9323.
The six-color area baseline has fewer components and lower color
error; candidate is not promoted to a default. Operator also supplied
14-color area and edge-preserving images; no corresponding quantitative
reports supplied. Preserve the comparison matrix for 11.3d/e.

### Slice 11.3c — Thread palettes and perceptual color matching (accepted)

Optional local thread JSON, file-content fingerprints, CIE76 matching,
code identity, deterministic tie/merge, and exact PNG export implemented
and operator-verified. No commercial palette data or dependency added.
The neutral-axis CIE76/CIEDE2000 comparison is documented; additional
authorized palette comparisons remain part of later acceptance.

### Slice 11.3d — Confetti reduction and spatial color optimization (accepted)

Opt-in one-pass conservative refinement implemented and operator verified.
Validated comparable Cuervo reports: 18 mesh, 3.61 inches, 65 × 146,
unrestricted 14-color area sampling, same area reference digest, 7,036
occupied / 2,454 unstitched, zero occupancy mismatch. Conservative
refinement changed 27 cells and merged 26 components. Four-connected
singletons fell 309 → 281; eight-connected singletons 214 → 189;
mean CIE76 8.2182626 → 8.2168774; p95 20.5722943 → 20.6045668.
PNG comparison and visual lettering acceptance completed. The initial
thresholds remain unchanged; no default change or universal superiority
is claimed.

### Slice 11.3e — Automatic processing profiles and comparative evaluation (accepted)

Model-owned derived defaults for custom, baseline, photographic, graphic
and auto preserve explicit override precedence. Bounded auto compares
one unrefined and one conservative assignment to the same area reference.
Cuervo operator report: 65 × 146 at 18 mesh, width 3.61 inches, 14
unrestricted colors, 7,036 occupied, 2,454 unstitched, zero occupancy
mismatches. Auto selected conservative with reason
`merged-within-color-error-budget`; 27 changed cells, 26 merged
components; four-connected singletons 309 → 281, eight-connected 214 → 189;
mean CIE76 8.2182626 → 8.2168774, p95 20.5722943 → 20.6045668. Matches
prior explicit conservative metrics. No semantic feature recognition or
catalog-constrained palette optimization; operator accepted observed
Cuervo result. Unchanged configurations preserve the baseline; other
representative visual cases remain useful future evaluation.

### Slice 11.4 — OXS, sharing preview and acceptance (development accepted)

Operator-reported **3,249 non-slow tests, Pyright and Ruff GREEN** at
`fab67caf965d0d70fa54a11f197d7d2e81d34011`. OXS opened successfully
in HC Align. The operator has not reported the editor version or detailed
orientation, counts, mesh and thread identity comparisons; retain these
as outstanding checks. Independent Stage 40 OXS and Stage 50 preview,
Artifact-root publication, CLEAN and exact-PNG collision rejection are
implemented. No dependency changes to Sample or Grid.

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
  Confirm incremental reuse and unchanged existing manufacturing paths.
  The full test suite, Ruff and Pyright were subsequently reported GREEN
  at Phase 12.3 HEAD; rerun applicable checks following any implementation
  changes. Record actual acceptance evidence and close Phase 11 only when
  the initial Product contract is met.

### Slice 11.5 — Printable palette PDF (development accepted)

Operator-requested printable key of selected RGB swatches, stitch counts
and shares, including catalog code/name when applicable. Derive directly
from validated Grid, without quality or exporter dependencies. Select
`--product palette`; canonical `70-palette/palette.pdf` and published
`<realization>-palette.pdf`. ReportLab is the sole new runtime dependency
for this slice; its dependency and package entries are present in HEAD
`uv.lock`. Deterministic US Letter document,
repeated table headers for multi-page palettes, vector swatches, selectable
text; no thread-length estimate, symbol chart or color calibration.
RED/VERIFY: independent incremental closure/publication/CLEAN, counts
including white vs unstitched, catalog identity, multi-page palettes,
changed Grid invalidation, invalid data rejection, and manual printable
palette review. The operator subsequently reported 3,252 non-slow tests,
Pyright and Ruff GREEN and correct palette PDF generation. Retain any
unconfirmed detailed print and interoperability checks.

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
- Additional commercial blank Variants, reusable closed custom outlines and attachment exclusions, richer contact layouts beyond Phase 13.1, independent logo/photo instances and expanded decoration catalogs (see FUTURE.md).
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

## Remaining Independent Action — Complete Phase 11 outstanding verification

Development of the initial NEEDLEPOINT scope is accepted. No additional
production change is proposed without a demonstrated defect or a new
operator-selected requirement. The later Phase 12.3 HEAD has reported full
slow/non-slow regression, Pyright and Ruff GREEN; do not mark unreported
manual checks passed. Record acceptance against the actual tested revision.

- [ ] Compare registered raster, vector and hybrid source cases at two mesh
  sizes, inspect original exact PNGs against the canonical Grid, and confirm
  counts, source preservation, producer selection and incremental reuse
  (11.2).
- [ ] Retain the accepted Cuervo comparisons and document any additional
  representative profile/detail/fragmentation comparisons needed to
  establish the supported quality claims (11.3).
- [ ] HC Align OXS import was reported successful. Record an independent
  editor/version and compare asymmetric orientation, physical dimensions,
  mesh, palette/thread identity, stitch/unstitched counts and import limits
  with the canonical Grid, exact PNG and preview (11.4).
- [ ] Palette PDF generation was reported correct. Compare printed/viewed
  Cuervo swatches, catalog names where configured, counts and shares
  against its canonical Grid; verify pagination and print readability
  (11.5).
- [ ] Record the actual manual results and close Phase 11 when its initial
  Product contract is satisfied. Resolve any observed defect at its owning
  boundary and run applicable regression checks if implementation changes.

Automatic color-count selection, catalog-constrained palette optimization,
additional commercial blank layouts and physical canvas registration remain
deferred unless explicitly selected for a new development phase.
