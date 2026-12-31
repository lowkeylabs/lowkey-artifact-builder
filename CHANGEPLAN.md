# CHANGEPLAN

## Purpose and baseline

Move customer artwork to correct, manufacturing-ready Products with the
fewest necessary decisions, actions and computations. The ordinary value
chain remains CREATE → Artifact → BUILD → independent Products →
manufacturing application → manufactured object.

This plan begins a new development sequence for depth-map manufacturing.
Numbering resets to **Phase 1** for this sequence. References to phases in
earlier commits, the README, Model definitions and the appendix below are
historical; the reset does not reopen or invalidate prior development.

Baseline: `276d18435a8e350f57e819bbdec653785c08fd89`
(`docs: Restore and freshen README and other documentation`).
The earlier implementation baseline is `4f2f7d4cd851c2ea8516e07fc1d049bee8fc9943`.
The operator reported 3,320 non-slow tests, Pyright and Ruff GREEN after
the earlier physical Artwork sizing slice, and all tests GREEN after
independent contact block alignment. No new test execution is claimed.

Existing ARTWORK, SHAPE, COIN and NEEDLEPOINT Model contracts, flat Library
and standalone Artifact ownership, independent SVG/applicable 3MF Products,
native multi-canvas XS assembly, bounded hybrid SVG, registered composition,
clipping, physical Artwork sizing and contact layout remain implemented.
Outstanding prior acceptance is carried forward separately below and does not
constitute new implementation work.

Follow `prompts/NEW_THREAD.md` and `prompts/TEST_DRIVEN_DEVELOPMENT.md`.
Permanent specifications govern behavior; current HEAD and tests establish
implemented behavior. The assistant inspects HEAD and supplies repository-
relative changes; the operator owns the working tree, execution, manufacturing
acceptance, commits and pushes. Resolve specification conflicts before RED.
Keep this plan actionable and remove completed work as it is accepted. Defer
unselected alternatives to FUTURE; do not promote speculative architecture.

## Phase 1 — Depth-map Artwork and Deep Engraving

**Status: 1.1 feasibility study authorized; no production changes or
implementation RED tests authorized yet.** Slices 1.2 onward are proposed
and contingent on study evidence and operator selection.

### Motivation and scope

Enable deliberate two-dimensional representations of variable material
removal for:

- Relief printmaking plates: retain the intended ink-bearing surface while
  recessing nonprinting regions; verify the result in an actual proof print.
- Intaglio printmaking plates: investigate recessed ink-bearing lines and
  regions and the resulting proof print.
- Deep-engraved challenge coins: produce controlled recessed lettering,
  layered reliefs and, where demonstrated, continuous sculpted surfaces on
  measured coin stock.

The intended deliverable is a reusable registered depth-map Artwork
Product, composable within SHAPE where supported, with a demonstrated
manufacturing handoff. An ordinary photograph, grayscale image, dithering
pattern, height map and material-removal map are distinct representations.
A visually pleasing grayscale image is not by itself a validated depth map.

Do not presume that a single engraving process, material, image convention,
surface finish or depth range is appropriate for both printmaking and coins.
Prioritize deliberately authored maps and deterministic binary and layered
depth representations; photographic depth estimation is a later candidate.

### Architectural boundaries (proposed for study)

- **ARTWORK** owns input interpretation, depth-map generation or symbolic
  depth assignment, representation, registration, provenance and reusable
  canonical Products. Evaluate extension of its existing representation
  and processing contract; do not assume a Realization name is a Variant,
  create a new Model, or add a second build pipeline merely for depth maps.
- **SHAPE** owns stock envelope, physical dimensions, placement, clipping
  and composition of registered inputs. The existing circular
  `shape.coin` Variant is a planar blank, not a material or calibration
  definition. The separate two-face COIN Model remains unchanged. Use
  existing geometry for printing plates when sufficient; new outline
  geometry is not part of initial depth-map scope.
- **Application/export boundary** owns selected neutral Product handoff
  and any demonstrated native XS packaging. No machine settings inferred
  from arbitrary SVG fills, component names or a depth-map pixel value.
- **Studio manufacturing studies** own measurement, process suitability,
  stock-specific calibration, print proofing and verification of the selected
  xTool Studio and equipment workflow. A calibration profile, if useful,
  remains evidence outside LAB until its contract and ownership are justified.

Preserve source material, canonical registration, transparency semantics,
physical dimensions, Model-owned stages, explicit Product dependencies,
determinism, freshness and minimal execution. No physical extrusion or
3MF packaging is required merely to build a planar depth map.

### Proposed depth semantics to confirm in 1.1

A candidate neutral convention is normalized removal depth: 0 means the
original surface (white in a grayscale visualization), 1 means the maximum
intended removal within the selected design range (black). Intermediate
values express relative intended removal, **not measured depth in mm** or
laser power, frequency, speed, passes or any other machine parameter.
A height map is complementary only after its reference and range are
defined. Any device-specific polarity or transfer function belongs in a
verified export/calibration boundary rather than changing canonical meaning.

Decide explicitly whether and how to represent a physical target depth
range, the original stock-surface datum, occupancy/no-process regions
versus occupied zero-removal pixels, alpha handling, bit depth, quantization,
physical sample pitch, axis orientation, coordinate registration and
permitted resampling. In particular, absence of coverage must not be
conflated with black, white, zero depth or no engraving. Preserve authored
data and refuse ambiguous transforms instead of silently interpreting
ordinary luminance as geometry. A preview need not be an engraving input.

Do not settle these decisions until the feasibility study identifies
usable formats and semantics. No parameter names, Product selection names,
specific Stage inventory or dependency additions are specified yet.

## Roadmap and dependencies

| Slice | Status | Deliverable / dependency |
| --- | --- | --- |
| 1.1 — Feasibility study and normative specification | **Active: study** | Studio study, source/tool review, reusable evidence library, proposed contracts and go/no-go decision |
| 1.2 — Authored depth maps and registered Products | Proposed | Approved 1.1 contract; explicit authored input, independent depth-map export |
| 1.3 — Binary and layered depth-map generation | Proposed | 1.2; deterministic controlled removal regions derived from masks or vector design |
| 1.4 — Depth-aware SHAPE composition | Proposed | 1.2–1.3; registered plate/coin placement and component compatibility |
| 1.5 — Photographic depth estimation | Conditional | 1.1 evidence and established ARTWORK Product contract; evaluate only if representative needs justify it |
| 1.6 — Manufacturing export and end-to-end acceptance | Proposed | 1.2–1.4; verify actual neutral/native handoff and physical plate/coin results; 1.5 only if selected |

Only 1.1 is active. After the study, revise, reorder, split, combine or
remove the later slices as appropriate. In particular the selected practical
handoff must be exercised early in 1.1; 1.6 does not postpone all
manufacturing validation until the end. Photographic estimation is not a
prerequisite for the first useful manufactured Products. If no practical
path is verified, pause implementation rather than force a depth-map model.

## Slice 1.1 — Feasibility study and normative specification

### Purpose

Establish what depth-map manufacturing actually requires before modifying
LAB. Produce reusable local test assets, experimental measurements,
format evidence, a source/library survey and a decision record that
can be used for subsequent RED tests and manufacturing regression cases.

Work primarily in the lowkeylabs Studio notebook/studies workflow
(`lowkeylabs/lowkeylabs-studio`) and a private local study Library.
Keep the reusable evidence distinct from customer work and from the LAB
software checkout. No source changes to either repository are prescribed in
this planning delivery. Use the Studio study and its reference fixtures as
the technical evidence for the later LAB specification.

### 1.1a — Source, format and tool/library survey

- Identify the exact machine(s), laser modules, approved stock materials,
  xTool Studio version, supported engraving modes and documented input
  representations applicable to the two target manufacturing workflows.
  Start with the available X1/MOPA and examine alternative equipment only
  when the documented process and material support justify it.
- Consult current manufacturer documentation and relevant technical sources
  on relief and intaglio plate preparation, sculpted coin engraving, raster
  depth/height maps and surface measurement. Record source URL, edition,
  date, relevant findings and uncertainty; separate vendor claims from
  observations.
- Investigate whether the available workflow expects grayscale raster,
  embedded raster SVG, native XS, mesh geometry or another representation.
  Check input polarity, grayscale handling, sample precision and physical
  dimensions in documentation and through controlled probes. Do not assume
  that ordinary bitmap engraving has a variable-depth transfer function.
- Evaluate existing LAB image/geometry dependencies, standalone local
  utilities, and suitable maintained open-source libraries before writing
  a new depth processing facility. Evaluate capabilities separately:
  lossless read/write and bit depth, mask generation, vector sampling,
  registration, interpolation, depth/height conversion, optional image
  estimation and compatibility with the project's Python version.
- If studying photographic depth estimation, compare candidates such as
  Depth Anything V2 Small with a deterministic authored baseline. Assess
  code and model-weight licenses separately for intended commercial use,
  provenance, offline operation, runtime, resource needs, repeatability,
  precision, integration cost and usefulness for our subject matter.
  Do not download models or add production dependencies just because they
  appear in the survey.
- Decide whether (a) current dependencies suffice, (b) an existing library
  is worth adopting, (c) a small reusable utility/library should be
  developed outside LAB and accepted first, or (d) no new tool is yet
  justified. Prefer the simplest supported option. Identify license and
  distribution constraints before relying on third-party code or weights.

### 1.1b — Reference fixtures and digital/import feasibility

Create a small, reusable **synthetic** reference set in the study Library.
Keep lossless originals, generated files, expected values and documented
physical dimensions. Use licensed or operator-owned illustrative artwork
only when leaving the synthetic cases. Suggested fixture families:

| Fixture | Purpose |
| --- | --- |
| Constant depth levels and ordered steps | Establish polarity, number of distinguishable levels, clipping and baseline |
| Continuous ramp and smooth dome/basin | Observe quantization, banding, interpolation and direction |
| Binary mask with holes and asymmetric marker | Confirm orientation, transparent/no-process semantics and relief/intaglio inversion |
| Nested vector regions, lines and lettering | Test deliberate depth levels, boundary registration and fine-feature preservation |
| Bounded plate and circular coin layouts | Verify dimension, positioning, stock margins and independent reference geometry |
| Hybrid/native vector plus raster depth representation | Determine whether component values and raster values can be treated consistently |
| Optional representative authored relief or locally licensed photograph | Establish the need for more complex generation; not a prerequisite for baseline |

Record expected samples, masks, dimensions, orientation and digest for
each original. Generate only variants that help answer a concrete question
(for example grayscale PNG at supported candidate bit depths, grayscale
plus alpha, self-contained SVG with embedded PNG, or supported native XS).
Keep an unmodified reference and avoid lossy chat/viewer conversions.
Do not treat a displayed preview as evidence of preserved image data.

First perform non-machining import probes in the intended application.
Record software and device selection, actual supported file types,
physical size, mirror/rotation, tone handling, independent selection,
transparency/no-process behavior, saved project inspection and reopen
behavior. Record rejection or normalization instead of repairing it silently.
Compare imported/extracted pixels where the format exposes them; state
when that comparison is unavailable.

### 1.1c — Manufacturing feasibility and measurement

Run physical trials only with operator-selected, manufacturer-supported
equipment, compatible known materials, appropriate containment/extraction
and safety controls. Use sacrificial measured stock and validated operator
procedures; do not derive or prescribe machining values from the synthetic
depth fixtures. Avoid processing unknown stock, coatings or adhesives.
Keep cutting or alignment references nonprocessing where cutting is not intended.

Separate three practical questions:

1. Does the selected import/mode preserve the requested map orientation,
   position, size, distinguishable levels and intended no-process regions?
2. For the chosen stock, is there a measurable repeatable relationship
   between controlled input intensity/level and actual removal, or is
   a different representation or process needed?
3. Are the results useful for printing a proof or producing the desired
   coin relief, not merely visually recognizable on the engraved stock?

Use simple steps first; then ramps, line/mask fixtures and representative
plate/coin targets. Select safe ranges and repeat counts from documented
equipment/material limitations and actual pilot measurements; do not
assume linearity, monotonicity, identical material response or achievable
resolution. Record any nonmonotonic response, reversal, saturation,
unprocessed regions, edge behavior, surface finish or material distortion.
If depth cannot be measured reliably with available instruments, report
the limitation and obtain suitable measurement evidence before claiming a
calibrated depth-transfer function. Define acceptance tolerances in
advance for each chosen manufacturing experiment based on its use and
measurement uncertainty.

For each physical trial retain at least:

- Study/fixture ID, source asset digest and intended physical dimensions.
- Stock material/grade, coating or finish, measured dimensions, available
  removal allowance and initial surface reference.
- Machine/laser module, relevant accessory, software/firmware version,
  selected process and actual operator-managed settings (as recorded,
  not as portable defaults).
- Observed depth measurements with units, method, uncertainty and
  repeated observations where feasible; note profiles or surface
  inspection, definition of zero and any unmeasured intervals.
- Photos or representative scans with scale; original input and outputs
  including native project where available.
- Relief/intaglio proof print (ink, paper or other relevant conditions,
  print orientation, legibility, background clearing or retained detail).
  Verify required mirroring at the printing handoff, not by automatically
  reversing all canonical maps.
- For coin cases, measured relief/recess, boundary preservation, readable
  positive and negative features, surface quality and remaining stock.
  Record accept/reject and the reason rather than inferring success from
  the XTS preview.

A pilot need not achieve every future capability. A well-documented
negative or limited result is valid study evidence. Do not generalize a
transfer curve between materials, lasers, modes or stock batches.

### 1.1d — Reusable study and utility library

Use a stable, versioned **study library** to retain experimental data and
the fixtures used to obtain it. The study notebook describes results and
links to originals at an appropriate private/public boundary; sample
large or proprietary native projects can remain private. An illustrative
organization (not a new LAB filesystem contract) is:

```text
depth-map-study/
  README.md
  sources/              # citations, tool versions, license/provenance
  fixtures/             # exact authored PNG/SVG/masks and expected data
  generated/            # lossless variants and test metadata
  trials/               # measured stock, settings, observations, native files
  proofs/               # plate proof prints and coin/surface documentation
  results/              # comparison tables, limitations and decision record
  utilities/            # optional small reusable scripts or prototype library
```

Choose actual storage and notebook paths within the existing Studio
workflow after examining it. The tree is a proposed organizational pattern,
not required new software or global storage.

If a reusable processing library is justified by the survey and probes,
develop/retain a thin deterministic prototype with documented inputs,
outputs, provenance, supported formats, mask/depth convention, dependency
versions and license. Keep it independent of LAB Models, CLI and machine
control. Supply small repeatable tests for polarity, numeric precision,
alpha, orientation and known fixtures as appropriate. No duplicate
production engine, generalized processing framework or mandatory
third-party library is authorized. A transfer to LAB is a separate,
operator-approved decision after 1.1 acceptance. Where possible, retain
only minimal redistributable test fixtures in LAB and reference the wider
study rather than committing the entire trial data set or customer artwork.

### 1.1e — Findings, specification and gate

Deliver a technical study with:

- Research sources, candidate library/tool matrix, license and evidence.
- A digital format compatibility/limitations matrix and identification of
  the neutral representation and practical first manufacturing handoff.
- Recorded physical trials, proof-print and coin acceptance evidence (or
  explicit limitations preventing acceptance).
- An index of reusable fixture inputs, expected values, observations,
  scripts or prototype utilities and their provenance.
- A recommended canonical depth convention, explicit mask/alpha policy,
  bit-depth and precision policy, orientation, sample pitch/registration,
  scaling/physical range and separation from machine-calibration metadata.
- A proposed minimum ARTWORK Product/processing contract and SHAPE
  consumption boundary, grounded in current Model definitions, including
  compatibility failures, no-modification of existing Artifacts,
  independent Product selection and provenance/freshness.
- A recommendation of which use case and capabilities to implement first,
  which dependencies (if any) to adopt, and which slices to revise or
  defer. If the study cannot validate a practical handoff, identify the
  next specific investigation or recommend stopping.
- After operator approval, revise permanent specifications and the active
  plan before constructing RED tests for the first production slice.
  Do not treat candidate parameter names or trial files as normative.

**Acceptance gate:** the operator reviews the technical study. Approve
1.2 only if a concrete first Product contract has a supported import path
and manufacturing evidence for at least one target application, a clear
depth/coverage convention, testable limits and a repeatable verification
fixture. Record separate results for printmaking and coin manufacturing;
a successful proof of one does not validate the other. A scoped go for one
application and a hold on the other is acceptable. An inconclusive or
negative study closes only the investigated hypotheses, not the proposed
production slices.

- [ ] Complete source/tool/library review and candidate decision matrix.
- [ ] Create reusable reference fixture set and record expected values.
- [ ] Perform digital/import probes and capture actual limitations.
- [ ] Perform stock-appropriate physical trials and proof/coin inspection,
  or document blockers honestly.
- [ ] Organize the reusable study library and optional utility evidence.
- [ ] Summarize findings and normative contract proposal.
- [ ] Obtain operator decision: go, scoped go, revise study, or no-go.
- [ ] Update applicable permanent specifications and CHANGEPLAN after
  acceptance; schedule only the next selected production slice.

## Conditional production slices

The following are outcome-oriented and intentionally not a fixed list of
parameters or Stages. When selected, reload HEAD, revisit the 1.1 evidence,
resolve semantics, and write the applicable Model definition before RED.

### 1.2 — Authored depth maps and registered Products

Enable explicit intake of an authored, supported depth representation
without converting ordinary photographs to depth by default. Preserve
source and independent composition opportunities, expected sampled values,
valid coverage, orientation and registration. Define lossless publication
and supported neutral output(s) according to 1.1. Ensure that a request for
the depth Product does not trigger unrelated vector conversion, extrusion,
packaging or image inference.

Behavioral verification: constant/ramp/asymmetric golden fixtures,
supported precision and dimensions, explicit rejection of unsupported or
ambiguous inputs, source preservation, deterministic output, logical
producer/reference identity, incremental reuse, and a known importer path.
Maintain ordinary raster, vector, hybrid, SVG, applicable 3MF and
NEEDLEPOINT workflows unchanged.

### 1.3 — Binary and layered depth-map generation

Generate depth information from explicitly designated masks or native
registered regions. Support controlled discrete levels, retained/recessed
regions, inversion only by intent and deterministic coverage/edge rules.
A two-level map and multiple explicitly assigned levels should be
independently useful without photographic inference. Determine whether
region assignment requires additional processing options or can reuse
registered color geometry without treating logical color identity as depth.

Verify reference fixtures, holes/overlaps, intentional boundaries, removal
ordering, monotonic level encoding, precision and appropriate output
polarity. Demonstrate a plate proof or engraved layered specimen
against the 1.1 process.

### 1.4 — Depth-aware SHAPE composition

Select registered depth Artwork explicitly as a dependency. Reuse
applicable registered placement, physical dimensions, occupied bounds,
clipping and existing structural geometry. Define composition of intended
depth and no-process regions across Artwork, structural fills, ridges,
labels and other supported components. Compare actual depth extrema or
overlap relationships under a normative policy; reject contradictory
assignments or unsupported mixtures rather than silently producing a
visually plausible but semantically ambiguous engraving.

Use existing rectangular/circular geometry and `shape.coin` where
appropriate; preserve nominal stock geometry and separate cut contours.
Do not add calibration settings, imply material removal from ordinary
logical colors, or change existing physical SHAPE/COIN behavior.
Use known synthetic plate and coin references covering registration,
precedence, depth compatibility, size and source preservation. Any native
XS export must remain at the application boundary.

### 1.5 — Optional photographic depth estimation

Proceed only after an approved use case and useful evidence against
authored/deterministic alternatives. Select an appropriate licensed local
method and record algorithm/model/version, weights provenance, deterministic
options and failure behavior. Normalize image-relative inferred depth with
an explicit polarity, coverage/background policy and defined limitations;
do not represent monocular estimation as measurement of absolute physical
geometry or as automatically suitable for printmaking. Compare asymmetric
known-depth fixtures, representative portraits/architecture, visual relief
and operator-judged manufacturability. Do not make model weights, network
access or inference prerequisites for authored maps or ordinary BUILD.
Keep dependencies optional where justified and consistent with project
distribution and local execution.

### 1.6 — Manufacturing export and end-to-end acceptance

Select only formats and supported device/application paths validated by
earlier studies; define independent publication and native XS extension
only if needed. Preserve neutral depth Product, sample precision,
registration, geometry and selection semantics. Test import/save/reopen
and document any importer transformations, export polarity adaptation,
or limits. No automatic power, pass count, frequency, speed or material
profile assignment is implied.

Build representative printmaking plates and challenge coin designs, prove
the selected physical handoff, compare known levels/feature geometry and
record actual plate prints or coin relief. Accept each application only
within its observed stock/process envelope; retain outstanding cases
separately. Close Phase 1 development after accepted scoped contract,
applicable automated regression and relevant manufacturing results.

## Non-goals and safeguards

- No automatic machine control, universal grayscale-to-depth conversion,
  material-independent removal calibration or implicit engraving parameters.
- No new physical extrusion, redesigned 3MF assembly, standalone depth Model,
  new COIN behavior or crystal-specific formats absent separate requirements.
- No general-purpose processing pipeline, arbitrary SVG renderer, arbitrary
  template framework, new blank catalog or expanded stock geometry.
- No photographic inference required to manufacture intentionally authored
  plate or coin depth maps.
- Native height-field/mesh generation, calibrated physical material
  simulation, arbitrary surface reconstruction and unsupported native
  payloads remain deferred unless expressly promoted later.
- Preserve all prior Model and Product contracts and regression coverage.
  The relevant output remains independently buildable; do not force every
  Artifact into depth-map processing. Other ideas remain in FUTURE.md.
  The depth-map study is now selected; production capabilities described
  as deferred in FUTURE remain deferred until the relevant gate passes.

## Verification and execution discipline

For selected production slices after 1.1:

1. Reload HEAD and inspect normative definitions, implementation and
   representative existing tests. Credit implemented behavior.
2. Approve the narrowly scoped behavioral contract and update applicable
   permanent documentation before RED.
3. Construct focused tests for positive, negative, boundary and
   compatibility behavior. Observe RED against unchanged production code
   when a separate RED checkpoint is requested; classify actual failures.
4. Deliver the smallest coherent GREEN changes as complete repository-
   relative files. Reuse existing ownership, graph and persistence
   mechanisms rather than building an independent engine.
5. The operator runs applicable focused tests, non-slow and full suites,
   Ruff and Pyright locally. The assistant does not install dependencies
   or execute project tests remotely. Log actual reported results and
   tested revision, not claims of unperformed verification.
6. Perform actual importer and manufacturing acceptance as required;
   compare expected and observed evidence. Record unverified cases.
7. Reconcile documentation, remove completed work, and commit accepted
   changes. Choose the next slice explicitly.

## Appendix — Outstanding acceptance from the previous development sequence

All prior implementation slices are closed. Historical detailed
implementation and acceptance evidence is retained in the prior
CHANGEPLAN at `276d18435a8e350f57e819bbdec653785c08fd89`. The following
carry-forward items are unchanged in intent and may be resolved during
normal studio operations. They are not depth-map implementation slices,
do not reopen prior development and are not prerequisites for 1.1.
Record actual tested revisions and address demonstrated defects at their
owning boundary.

### Prior Phase 13 — Contact presentation and alignment

- [ ] Inspect the final independently centered card front and matched-height
  name tag in xTool Studio; confirm ordered fields, full-name and organization
  typography, occupied alignment, logo dimensions and actual margins/gap.
- [ ] Confirm the nominal 86.36 × 53.34 mm stock geometry, independent
  Artwork/contact/CUT selection and SVG/XS open/save/reopen behavior.
- [ ] Verify legibility and any enabled QR on the actual stock; disable or
  delete the optional CUT contour before engraving pre-cut blanks.
- [ ] Record stock-specific manufacturing acceptance and any final
  verification results not previously reported.

### Prior planar geometry, blank, decoration and identity acceptance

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

### Prior Phase 11 — NEEDLEPOINT acceptance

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
