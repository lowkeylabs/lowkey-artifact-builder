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

Flat Library and standalone Artifact ownership, context-aware commands, copy-first legacy migration, interactive source intake and default inactive CREATE annotation are implemented. Preserve the operator-accepted workflow and its regression coverage. Planar Perimeter registration and independent SVG fill, reusable rectangular geometry, decoration-only blank SVG controls, business-card contact fields and vCard intake, bounded reusable SVG decorations, and the 89 mm circular `shape.coin` Variant are implemented. These development activities are closed; outstanding acceptance checks are recorded separately below. Additional commercial blank Variants and custom outlines are deferred to FUTURE. Native XS assembly is the next development priority. Phase 11 adds a NEEDLEPOINT Model consuming registered ARTWORK. External applications and operators own equipment, materials, operation assignment and calibration. XS assembly consumes existing Products at the application boundary, not within Model execution.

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
| 1 | 10 — Native xTool Studio XS Creation and Multi-Canvas Assembly | One valid XS document containing independently selectable manufacturing Products on separate canvases |
| 2 | 11 — NEEDLEPOINT Model and Counted-Stitch Products | Editable OXS and pixel-exact PNG |
| 3 | 12 — SHAPE Clipping and Deterministic Planar Composition | Manufacturing-correct planar clipping and precedence |
| 4 | 13 — Artwork Scaling and Boundary Policies | Explicit enlargement with fixed outer SHAPE boundary |
| Conditional | 14 — Hierarchical SVG Manufacturing Project Assembly | Grouped SVG containing independently manufacturable Products, if still needed after XS acceptance |

**Dependency policy:** Execution order is the table order, not Phase numbering.
Phase 10 assembles neutral Products using the implemented ARTWORK and SHAPE
capabilities; it does not depend on additional blank Variants, general clipping,
or hierarchical SVG assembly. Phase 11 is an independent consumer of registered
ARTWORK and does not require SHAPE or XS. Phase 12 defines clipping and precedence
for existing registered geometry and decorations; Phase 13 reuses those
contracts for Artwork enlargement. Execute Phases 12 and 13 consecutively.
Reassess Phase 14 after actual XS acceptance: a neutral single-workspace SVG
assembly may still be valuable for jigs or interchange, but do not develop it
merely to duplicate native XS capabilities. Independent defects may be corrected
earlier without changing Product or dependency contracts.

---

## Prior Development Closeout — Outstanding Verification

Development scope for Phases 8, 7A, 9.1 and 7B.1 is closed. The operator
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

Retain the following consolidated acceptance checklist until evidence is
reported. These are verification obligations, not additional implementation
phases or prerequisites for starting Phase 10 feasibility. Resolve observed
defects at the appropriate owning boundary; verify any relevant SVG behavior
before relying on it in an XS compatibility claim.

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

## Phase 10 — Native xTool Studio XS Creation and Multi-Canvas Assembly

**Status:** ACTIVE — 10.1 feasibility established for controlled probes;
10.2 contract and initial 10.3 RED/GREEN delivery prepared. Operator tests
and canonical Product acceptance in xTool Studio are pending.

### Feasibility evidence (10.1)

Authentic XTS 1.11.9 empty, single/multi-SVG and X1 project records establish
native directory-format v2, project version 2.0.0/schema 2.1.0. Controlled
89 mm vector and embedded-PNG raster coaster probes opened and saved.
An unbound imported vector could not be assigned a processing mode.
A subsequent project with native import profiles and primary/shadow bindings
allowed cut/engrave/score selection. Operator confirmed laser selection
appears with X1 and disappears when switching to M2 in XTS. Studio owns
device-dependent UI; do not infer selectable lasers from SVG colors.
These observations establish feasibility, not canonical Product acceptance.

### Purpose

Reduce the manual transfer of independently manufacturable SVG Products into
xTool Studio. Create a native `.xs` project containing selected ARTWORK and
SHAPE SVG Products, initially one independently named canvas per selected
Artifact/Realization Product. Support a two-sided cork coaster or several
coaster designs in one project without reinterpreting source artwork or
requiring an extra manufacturing Model.

Example (logical selection; exact CLI syntax is to be specified):

```text
leonard-coasters.xs
├── Canvas: leonard-surfer
│   └── leonard-surfer / shape_coaster / SVG
└── Canvas: leonard-surfcity
    └── leonard-surfcity / shape_coaster / SVG
```

### Architectural boundaries
- ARTWORK and SHAPE own canonical geometry and manufacturing Products; native
  XS assembly consumes them as Products. It must not reconstruct SHAPE
  composition, convert logical identity into machine operations, or add
  XS-specific Stages, Model dependencies or a LASER Model.
- Resolve explicitly selected Artifact/Realization/Product identities within the
  active Library or standalone context. Preserve deterministic canvas naming,
  ordering and duplicate-selection handling without parsing customer identity.
  A standalone Artifact may supply multiple applicable Realizations; no
  implicit discovery or mutation outside its scope.
- Bring only requested applicable Products current through ordinary
  dependency-driven execution when needed; reuse current Products and avoid
  unrelated Extrude or Package execution. Native XS creation is explicit and
  not a side effect of ordinary BUILD of an SVG or 3MF.
- Preserve physical dimensions, source orientation, registration, authored
  logical colors, object/component identity and independently selectable cut
  contours, labels, ridges, Artwork, Perimeter and supported decorations.
  Include the selected content in a self-contained XS output; do not rely on
  private machine paths, missing external resources or customer metadata.
- xTool Studio and the operator own device selection, material, processing
  operation assignments and settings. Do not automatically assign laser power,
  speed, passes, line density, or infer CUT/ENGRAVE/PRINT from colors. Do not
  overwrite original source, authored Product or existing XS output silently.
- Native XS assembly must remain separate from standard SVG and 3MF generation.
  An unsupported XS version, missing optional packaging capability or
  unsupported selected representation must produce an actionable diagnostic,
  not invalidate neutral Products.

### Work and TDD slices
1. **Slice 10.1 — Feasibility and fixtures.** Reload the existing read-only `lowkey_xs`
   investigation in `lowkeylabs/studies`. Examine authentic operator-provided
   single- and multi-canvas XS fixtures, separately selectable object groups
   and SVG/raster content. Establish the actual format/version, object identity,
   coordinate units, embedded resources, required metadata, and safe write/read
   round-trip. Compare template-based assembly with independent generation;
   select a feasible capability before implementation. Do not invent a format
   or claim compatibility merely because an archive can be opened.
2. **Slice 10.2 — Normative packaging and selection contract.** Define the smallest explicit
   CLI/application assembly operation, selected Product references, default and
   explicit canvas names, order, destination/output ownership, overwrite
   behavior, supported XS version and validation. Update permanent architecture
   and CLI specifications before RED. Keep optional format-adapter dependencies
   outside Model execution. Start with canonical SVG; 3MF or other embedded
   manufacturing payloads require a distinct demonstrated contract.
3. **Slice 10.3 — RED / GREEN assembly. Initial supported subset.** Use controlled fixtures to test correct selection,
   one canvas per Product, stable names/order, aspect ratio and dimensions,
   independent registered component identities, supported vector/raster payload
   preservation, embedded resource completeness, incremental input build/reuse,
   no unrelated manufacturing, invalid selection/version, output collision and
   failure without a partial published project. Implement only missing packaging
   behavior using the existing Product resolver and application boundaries.
   The initial writer targets canonical physical SVGs with supported solid
   vector paths, groups, positive uniform placement and vector rotations,
   and embedded PNG resources. Unsupported SVG appearance (especially QR
   Artwork masks, clipping, complex affine transforms, and text/effects)
   fails explicitly. Extend only after actual representative acceptance
   identifies necessary behavior. Native layer-palette normalization and
   resource bucket/chunk behavior for complex Products require verification.
4. **Slice 10.4 — VERIFY.** Operator opens the two-coaster XS in the targeted xTool Studio
   version, switches canvases, verifies each design's physical dimensions
   (including representative 89 mm coasters), position/orientation, independent
   object selection, source colors and expected cut/engrave/print preparation.
   Verify separately a decorated/perimeter SVG and an applicable raster-containing
   SVG if supported. Confirm existing independent SVG and 3MF workflows and run
   focused and non-slow tests, Ruff and Pyright locally. Record actual software
   compatibility; if feasibility or importer verification fails, narrow or defer
   the unsupported case rather than claim native XS completion.

### Completion

The operator can explicitly produce a verified native multi-canvas XS project
from selected current manufacturing Products, including two independent
coaster SVG designs, without manually importing each one. Neutral SVG and 3MF
Products, geometry ownership and machine-setting boundaries remain unchanged.
Advanced XS processing profiles, machine automation, multi-object operation
assignment and unsupported formats remain deferred.

---

## Phase 11 — NEEDLEPOINT Model and Counted-Stitch Products

**Status:** OPEN — Technical study, normative specification, implementation
and interoperability verification pending.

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

## Phase 12 — SHAPE Clipping and Deterministic Planar Composition

**Status:** OPEN — Specification and implementation pending.

### Purpose

Allow a positioned decoration to be restricted to a selected SHAPE region, and define deterministic overlap behavior among decorations, Artwork, ridges, labels, QR codes, and other participating components.

This combines the former clipping and planar-composition phases because clipping and overlap precedence must yield one coherent manufacturing result, not merely the right SVG appearance.

### Architectural Boundaries
- SHAPE remains authoritative for its registered planar geometry, including the Shape boundary, Artwork, Inner Ridge, Outer Ridge, and other participating regions.
- Clipping modifies registered planar geometry, not merely SVG visibility.
- Planar precedence is distinct from physical Z-dimensionalization.
- Preserve common registration, component identity, logical colors, and deterministic planar geometry.
- Do not silently permit prohibited positive-area overlap between distinct vector material partitions. Distinguish raster display layering from 3D color-partition constraints; raster image pixels are not separate SHAPE material partitions.
- Reuse existing planar overlap, subtraction, and partitioning machinery; prefer fixed semantic precedence over configurable ordering unless real use cases demand it.
- Preserve existing default Artwork fitting and SHAPE composition.
- Do not introduce new Extrude behavior or physical Z-partitioning requirements in this phase.

### Work
1. Define selectable clipping regions initially considering Base, Artwork, Inner Ridge, and Outer Ridge.
2. For each region, explicitly define whether it means enclosed area, occupied physical area, or another precise geometric domain.
3. Define absent/empty-region behavior and how clipping interacts with transforms and color-separated components.
4. Review current overlap precedence among existing SHAPE Features before adding decoration-specific behavior.
5. Establish deterministic planar semantics for supported overlaps, distinguishing visible SVG layering, registered component ownership, and deferred physical partitioning.
6. Clip against authoritative registered geometry and preserve resulting component identities.
7. Reject ambiguous or unsupported overlap combinations with actionable diagnostics.
8. Carry the resulting registered geometry into canonical SVG manufacturing, preserving component identities and deterministic planar relationships. Defer new raised/inlaid physical realization behavior.

### TDD Work

**RED:** Boundary-crossing motifs clipped to different regions; missing-region validation; overlaps between decorations and representative SHAPE Features; cases with different logical colors.

**GREEN:** Implement only missing planar clipping, precedence, subtraction, or registration behavior.

**VERIFY:** Confirm that clipping changes registered planar geometry rather than only SVG display. Inspect canonical SVG output, including component boundaries, colors, registration, and overlap behavior. Confirm existing 3MF workflows remain compatible without introducing new extrusion semantics. Run required tests and quality checks.

### Completion

Supported clipping and overlap cases have documented, deterministic planar manufacturing semantics. Canonical SVG preserves intended registered regions and component identities, with no unintended changes to existing SHAPE configurations or existing 3MF behavior.

---

## Phase 13 — Artwork Scaling and Boundary Policies

**Status:** OPEN — Specification and implementation pending.

### Purpose

Permit incorporated Artwork to grow beyond its initial fitting region while preserving a deliberate relationship between Artwork extent, internal SHAPE regions, and the outer manufacturing boundary.

The initial policy is **clip**. More expansive boundary behavior is deferred.

### Architectural Boundaries
- Existing Artwork fitting and registration remain the default.
- Artwork scaling, clipping, nominal SHAPE boundary, and manufactured envelope are separate concepts.
- Preserve aspect ratio, logical color identity, and registration.
- Do not automatically enlarge the authoritative Shape envelope, alter `shape_size`, or change the outer cut contour when Artwork grows.
- Reuse the implemented SHAPE placement contract and the clipping and composition contracts from Phase 12.
- Do not implement `extend` or `expand` without a separate manufacturing specification.

### Work
1. Review existing Artwork fit/scale behavior and the new SHAPE placement and clipping contracts.
2. Define explicit enlargement beyond the initial Artwork fitting region.
3. Establish initial `clip` semantics:

   - Artwork may cross internal SHAPE regions.

   - Artwork beyond the nominal SHAPE boundary is clipped.

   - The authoritative Shape envelope, `shape_size`, and the outer cut contour remain unchanged.
4. Define interactions with ridges, labels, QR codes, and decorations using established planar precedence.
5. Preserve correct registered planar geometry and canonical SVG manufacturing under the `clip` policy. Do not modify raised/inlaid physical realization behavior as part of this phase.
6. Record `extend` and `expand` as deferred possibilities, not automatic consequences of scaling.

### TDD Work

**RED:** Enlarged Artwork crosses an internal boundary and the nominal outer boundary while preserving aspect ratio, registration, component identity, and fixed Shape envelope and outer cut-contour dimensions.

**GREEN:** Extend existing Artwork fitting and clipping rather than introducing an alternate composition path.

**VERIFY:** Check canonical SVG output for enlarged Artwork, clipping, fixed Shape dimensions, registration, and component identity. Confirm unchanged default Artwork fitting and existing 3MF compatibility. Run required tests and quality checks.

### Completion

Explicit Artwork enlargement is manufacturing-correct under the `clip` policy, and existing SHAPE dimensions and default Artwork behavior remain stable.

---

## Phase 14 — Hierarchical SVG Manufacturing Project Assembly

**Status:** CONDITIONAL — Reassess after actual Phase 10 acceptance; proceed
only if a distinct neutral single-workspace SVG assembly need remains.

### Purpose

Combine multiple existing, independently manufacturable Products into one self-contained, hierarchically grouped SVG document for xTool Studio import.

This is a **manufacturing project assembly operation**, not a new ARTWORK or SHAPE interpretation pipeline. It should consume completed Products without rebuilding their geometry.

### Example Project

```text

manufacturing-project.svg

└── project

    ├── coaster-front

    │   ├── engraving

    │   └── cut-outline

    ├── coaster-back

    │   └── engraving

    ├── keychain-front

    │   ├── engraving

    │   └── cut-outline

    ├── keychain-back

    │   └── engraving

    └── sticker-front

        ├── printable-artwork

        └── cut-contour

```

Each product or product face has an independent position within the project workspace.

### Architectural Boundaries
- Prefer application-level assembly of existing manufacturing Products; select the exact boundary after reviewing current Product identity and publication mechanisms.
- Preserve source Products unchanged and avoid retracing, extruding, repackaging 3MF, or reassigning printer colors.
- Keep XTS-specific assumptions outside the generic engine.
- Distinguish SVG grouping and semantic operation identities from XTS processing layers and actual machine settings.
- Do not assume SVG IDs, colors, or groups automatically create XTS processing layers.
- Keep neutral hierarchical SVG output independent of the Phase 10 XS writer and undocumented XTS metadata. Reuse common Product selection/assembly mechanisms where appropriate, but do not require SVG assembly as a prerequisite for XS creation.
- Preserve standalone SVG and 3MF manufacturing behavior.

### Required Behavior
1. Accept multiple existing compatible SVG Products from ARTWORK, SHAPE or other registered producers.
2. Produce one outer project group with each product as an immediate named child group.
3. Preserve meaningful nested manufacturing component groups without unnecessary wrappers.
4. Support native vector geometry and embedded raster content.
5. Preserve physical size, transparency, transforms, orientation, and artwork registration.
6. Support independent positioning of product groups in one workspace.
7. Resolve identifier collisions and references, including SVG definitions and nested coordinate systems.
8. Produce deterministic, self-contained SVG.
9. Preserve source Products and their semantic operation/component identities.
10. Permit independently assigning engraving, cutting, and printing operations in XTS after import.

### Grouping Acceptance Contract

The intended interaction is:
1. Import the combined SVG as one grouped manufacturing project.
2. Ungroup once to expose individual product groups.
3. Ungroup an individual product to expose its immediate manufacturing components.
4. Leave other product groups intact.
5. Assign processing settings to intended components without unintentionally affecting unrelated Products.

**XTS behavior must be observed, not inferred.** If XTS changes the authored hierarchy, document the observed behavior and revise the export contract before considering the phase complete.

### TDD Work

**RED**
- Assemble multiple representative coaster, keychain, and sticker Products.
- Verify exact group depth and stable, unique IDs.
- Preserve physical dimensions, independent placement, and nested component identities.
- Preserve embedded raster data, SVG definitions, and internal references.
- Verify deterministic output and unchanged source Products.
- Reject unsupported or incompatible Product representations clearly.

**GREEN**

Implement the smallest reusable assembly operation using established Product, SVG, coordinate, and registration mechanisms. Do not add a new Model, Stage, or generalized project framework without a demonstrated architectural need.

**VERIFY**

Import representative assemblies into xTool Studio and verify grouping, ungrouping, dimensions, raster/vector registration, and independent processing assignments. Run required tests and quality checks.

### Completion

Multiple existing Products can be imported as one manufacturing SVG, remain independently identifiable and positionable, and retain usable component grouping and registration in XTS.

---

## Deferred Work and Explicit Non-Goals

These are not additional active phases. Revisit them only when a real manufacturing requirement justifies a separate specification and plan:
- **Depth-map generation** using a future `artwork_depth` Realization (potentially Depth Anything V2 Small), including model selection, source masking, normalization, depth-map provenance, and licensing review.
- **Depth-map grayscale compatibility validation:** compare an ARTWORK depth map's actual minimum/maximum grayscale values with existing SHAPE component fills (for example `shape_outer_ridge_color`, `shape_border_fill_color`, and `shape_label_color`), warn about or reject specifically defined incompatible depth relationships, and preserve intended component heights. Do not add depth-specific SHAPE parameters by default.
- **Depth-map xTool manufacturing calibration:** verify whether xTool Studio treats vector SVG grayscale fills and embedded grayscale rasters consistently, including the relationship between luminance, power, passes, and physical material removal. A grayscale value does not itself guarantee a particular removal depth.
- Native height-field-to-mesh or 3MF relief generation, if future manufacturing needs it. Ordinary raster-preserving SHAPE SVG composition must not depend on it.
- Advanced XS processing-profile assignment, machine automation and unsupported native payloads remain deferred beyond Phase 10.
- Physical needlepoint canvas scanning, mesh registration, image warping and calibrated direct printing (see FUTURE.md); fractional stitches and additional chart formats beyond the initial Phase 11 contract.
- Additional commercial blank Variants, reusable closed custom outlines and attachment exclusions, richer contact layouts, independent logo/photo instances and expanded decoration catalogs (see FUTURE.md).
- Ring and curved-surface manufacturing; additional 3D formats or crystal-specific geometry unless a demonstrated requirement justifies them.
- A generalized component-instance framework or new BANNER Model.
- Multiple embedded raster images, mixed image/vector SVG input, external image links, or arbitrary SVG rendering beyond the supported ARTWORK source interpretation contract.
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

## Next Action — Slices 10.3 / 10.4

Install the combined RED/GREEN delivery on the verified HEAD. Run the focused
`tests/formats/test_xs.py` and `tests/cli/test_xs.py`, then the non-slow suite,
Ruff and Pyright. Confirm two independent 89 mm canonical coaster SVGs in
one XS (vector and raster), preserved geometry and registration, selectable
components, operation switching and source Product reuse. Test M2 and X1
initial device selection and verify laser choices remain Studio-dependent.
Inspect a decorated/perimeter Product and a larger vector-resource Product.
Open, edit, save, and reopen in xTool Studio 1.11.9. Report any unsupported
canonical geometry or native compatibility issues before extending scope.

Do not close Phase 10 until the scoped native assembly is accepted. Keep
unsupported SVG/XS behavior explicit, especially mask/clip handling.

Deliver complete repository-relative files in one ZIP per requested coherent
slice. The operator runs all tests and quality checks locally and owns commits.
