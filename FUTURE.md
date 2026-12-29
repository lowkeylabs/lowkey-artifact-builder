# FUTURE

## Purpose

Preserve longer-term capabilities and design intent for `lowkey-artifact-builder`
(LAB) without turning exploratory ideas into premature implementation plans.

This document is a **parking lot, not a change plan or normative specification**.
It records desired behavior, motivating examples, and important constraints, but
neither commits to a particular architecture nor establishes phase order,
parameter names, Stage ownership, or implementation mechanisms.

`ARCHITECTURE.md` and the applicable Model `DEFINITION.md` files remain normative.
Repository HEAD defines the current implementation. `CHANGEPLAN.md` contains
only actionable, near-term work. Before promoting an item into CHANGEPLAN,
reload HEAD, review the permanent specifications, credit existing capabilities,
resolve the necessary semantic questions, and select a coherent TDD boundary.
Items may be combined, split, revised, or discarded as implementation and
manufacturing experience develops.

## Composition and placement

### Multiple ARTWORK and BANNER instances

****Goal:**** Eventually compose several independently positioned reusable ARTWORK
and BANNER sources into one SHAPE. A quartered coat of arms with different
images, a central crest, and a motto banner is a motivating example.

****Preserve:**** Reusable source Products, independent instance transforms,
explicit clipping where required, deterministic ordering, and dependency
correctness. Existing single-Artwork workflows must remain usable.

****Unresolved:**** Instance configuration, dependency representation, clipping,
registration, and any necessary infrastructure changes. **Do not implement a
full quadrant-placement or generic instance framework prematurely.**

### Standalone BANNER Model

****Goal:**** Create reusable parametric ribbons or scrolls with integrated text,
including suitable curves, folds, typography, and visual regions, for use in
SHAPE and other compositions.

****Preserve:**** BANNER is conceptually a standalone reusable Model, analogous to
ARTWORK—not a replacement for SHAPE-owned top/bottom border labels or ridges.
Its output should participate in composition without special-purpose
manufacturing pipelines.

****Unresolved:**** Geometry and typography contract, parameters, Products,
registration, and integration. No detailed BANNER implementation is planned.
Bounded externally authored scrollwork and flourish SVGs are supported by
SHAPE reusable-decoration instances; do not require a BANNER Model merely
to place existing SVG geometry.

## Representation, color, and manufacturing outputs

### Raster Artwork alongside vector geometry

****Goal:**** Allow a choice of raster, vector or bounded hybrid representation for incorporated
Artwork, supporting photographic or grayscale bitmap engraving and full-color
printing while retaining vector ridges, labels, cut contours, and decorations.

****Preserve:**** Artwork placement, physical size, orientation, registration,
transparency, and intentional clipping across representations. SVG can contain
embedded raster images, but compatibility with a particular importer must be
verified. Do not silently convert a requested raster representation into a
limited-color vector approximation.

Canonical raster/vector SVG contracts and explicit SHAPE consumption are
implemented; Phase 10.5 adds bounded hybrid SVG registration (one PNG plus
native filled paths). Occupied-envelope fitting, intentional boundary
crossing, and bounded planar precedence were implemented and accepted
in Phase 10.6. Further raster processing strategies and importer-specific
behavior remain subject to separate investigation.

### Device-independent design colors

****Goal:**** Support designs with more logical/display colors than the five
physical toolheads of a Prusa XL, including full-color SVG, raster engraving,
and inkjet print-and-cut workflows.

****Preserve:**** The existing distinction between logical Artifact-color identity
and physical printer-color assignment. A device-specific limit must not become
a universal limit on authored geometry. Color appearance, semantic component
identity, and manufacturing operation are separate concerns; SVG fill colors
alone must not determine CUT, SCORE, ENGRAVE, or PRINT operations.

****Unresolved:**** Whether PNG color-count defaults should be decoupled from
`printer_colors` for non-3MF workflows, and how output-specific assignments and
compatibility failures should be expressed. Retain current 3MF behavior unless
an explicit change is justified.

### Catalog-constrained Needlepoint palette optimization

Existing 11.3c local thread matching quantizes unrestricted RGB first and
maps centers to nearest authorized catalog entries. Future evaluation may
select a bounded set of catalog colors jointly from a complete authorized
manufacturer catalog, with deterministic perceptual and spatial criteria,
versus this baseline. Catalog acquisition and licensing are separate from
offline BUILD; record exact local catalog provenance. No online retrieval
or globally optimized palette is implied by current profiles. Automatic
color-count selection should compare fixed-reference mean/p95 error,
fragmentation, occupancy, actual thread count and feature retention.
Cuervo sweep (18 mesh, 65 x 146, RGB, auto profile) supports 13 colors
as a candidate trade-off: 12 to 13 p95 23.1840 to 21.1379, 4-connected
singletons unchanged at 252; 13 to 14 p95 20.6046, singletons 281.
Higher caps still lower color error, so do not universalize 13 or imply
a globally optimal solution. Consider
recognizable detail, contrast retention, fragmentation and runtime as well
as color error; preserve canonical Grid, registration, occupancy and color
cap. Not required for 11.4 interoperability.

### Physical Needlepoint Canvas Registration and Printing

The NEEDLEPOINT logical grid and exact PNG were implemented in 11.2.
Quality metrics, preprocessing, perceptual palette matching, optional
spatial refinement, profiles, OXS, sharing preview and the printable
palette PDF are implemented; detailed Phase 11 verification remains in
CHANGEPLAN, not in the deferred scanner/printing scope.
Preserve the logical grid independently of any physical canvas scan.
Camera/scanner recognition, local warp, machine/ink calibration, and
physical stitch-specific estimates remain independent future work;
improved logical stitchability does not imply calibrated print alignment.

**Goal:** Register a canonical stitch design to measured mesh intersections
of a real needlepoint canvas, then generate a calibrated raster for direct
inkjet printing.

**Investigate:** Scanner/camera capture resolution and optical distortion,
mesh detection, orientation, correspondence, local warping, physical scale,
print registration, material and ink behavior, and validation against actual
canvas intersections. Use independent manufacturing studies before selecting
a registration or printing architecture. Preserve source Artwork and the
canonical stitch grid; a calibrated output is a derivative, not a replacement
for the logical stitch pattern or an OXS requirement.

Do not introduce scanner, camera, printer or calibration dependencies into
the initial Model. Fractional stitches, technique-specific thread consumption
and additional chart formats remain separate prospective capabilities.

### Advanced xTool Studio XS packaging and manufacturing automation

Native multi-canvas XS creation from selected current ARTWORK and SHAPE SVG
Products is implemented and Phase 10 is closed. Representative canonical vector,
raster and decorated/perimeter Products passed operator-reported XTS round-trip
acceptance; M2/X1 device switching also worked. Preserve the supported native
v2 XS contract in ARCHITECTURE and the CLI README. This is not evidence of
arbitrary SVG import compatibility or manufacturing calibration.

Deferred beyond that initial contract are richer machine/material profiles,
automatic assignment of PRINT/CUT/ENGRAVE/SCORE operations, calibrated
processing settings, additional native payload types (including applicable 3MF
where demonstrated), layout/nesting automation, and broader version or template
support. The operator and external manufacturing applications own these
decisions. Preserve neutral SVG and 3MF outputs, physical dimensions, object
identity, independent cut-contour selection and print/cut registration.

Unsupported SVG representations (including QR Artwork masks, clip paths,
gradients, live text, unsupported affine transforms and effects) remain explicit
format limitations. Extend only for demonstrated Product requirements and
verify actual importer behavior.

### Hierarchical neutral SVG project assembly

**Goal:** If a distinct neutral single-workspace SVG need arises (for example,
jigs, interchange or workflows that cannot consume native multi-canvas XS),
combine existing independently manufacturable SVG Products with independent
placement within a self-contained workspace. This was conditional CHANGEPLAN
Phase 14; native XS acceptance removes its original multi-canvas motivation.
Do not duplicate the accepted XS capability merely to introduce another format.

**Preserve:** Keep Product selection at the application boundary and reuse
current canonical Products without retracing, reconstructing SHAPE, extruding,
repackaging or remapping colors. Use an outer project group containing one
named group per Product, with meaningful nested manufacturing components
preserved. Maintain physical dimensions, relative registration, independent
positioning, vector and embedded raster content, transparency, definitions,
internal references and collision-free identifiers. Output should be
deterministic and self-contained. Do not rely on undocumented XS metadata or
infer machine operations from group names or colors.

**Acceptance if promoted:** Evaluate representative coasters, keychains and
stickers, including nested geometry and embedded rasters. Verify the exact
usable group hierarchy in an actual importer: ungroup once to reveal individual
Products, ungroup one Product to reveal its manufacturing components while
others remain intact, then verify independent positioning and processing-mode
assignment. Preserve existing neutral SVG/3MF and native XS workflows. Reject
unsupported representations instead of silently changing geometry. Reassess
whether native multi-object canvas assembly meets the requirement before
promoting this item.

### Additional commercial blank Variants and custom outlines

**Status:** Deferred from Phase 7B; no further commercial blank catalog
implementation is scheduled. Existing circular and rectangular SHAPE
geometry, sparse Variants, Perimeter and ridge offsets, and independent
SVG CUT/background-fill controls provide the reusable foundation. The
business-card and circular coin Variants are implemented; do not repeat
their development.

Candidate offerings, to be prioritized by actual stock and manufacturing
requirements rather than catalog completeness:

- Military pendant and necklace bar (candidate Variant names
  `shape.pendant_military` and `shape.necklace_bar`): measured rectangular
  dimensions, suitable rounded corners and attachment exclusions.
- Heart-shaped necklace pendant, bone-shaped pendant and keychain
  (candidate names `shape.necklace_heart`, `shape.pendant_bone`, and
  `shape.keychain`): use existing geometry when sufficient; otherwise
  establish reusable outline support first.

**Reusable custom outlines are a separate geometric capability.** Before
adding arbitrary-outline Variants, specify closed vector outline validation,
normalization, physical dimensions, placement, registration, attachment
holes and exclusions. Reuse ARTWORK interpretation and established SHAPE
geometry as appropriate. Determine which offset, Perimeter, ridge, label,
decoration and clipping behaviors are actually supported; do not promise
general offsets or extrusion without evidence.

**Manufacturing boundary:** Verify measured stock and registration in actual
xTool Studio use. Preserve independently assignable decoration, exclude
reference-only geometry from manufacturing paths, and distinguish optional
stock-cutting contours from decorating an existing blank. Preserve existing
3MF workflows; new outlines need not support 3MF without a separate
specification. Physical material properties and machine operations are not
implied by a SHAPE Variant.

### Extended business-card and decoration layouts

Bounded name-tag upper/lower registered layout and automatic lower-logo/QR
placement are implemented and Phase 12 development is closed. Automated
identity and multi-canvas XS acceptance passed; outstanding physical stock,
xTool Studio round-trip, readability and engraved QR checks are tracked in
CHANGEPLAN. Do not duplicate that scoped development here. Phase 13 development is
closed: 13.1 implemented ordered contact fields, relative per-field
typography and matched-height Artwork/contact composition; 13.2 implemented
exact physical Artwork sizing and rectangular anchors; 13.3 implemented
independent contact block horizontal and vertical anchors. Remaining
physical acceptance is tracked in CHANGEPLAN. Optional dividers and broader layout
capabilities remain future work.

Independent logo/photo media instances, arbitrary multi-column templates,
independent field fonts/colors/positions, manually positioned matched QR
and additional motif sources or finer placement controls remain possible
extensions beyond Phase 13.3. Existing vCard intake,
contact fields, QR modes, ordinary single Artwork placement and one local
SVG source reused through named decoration instances are implemented.
Introduce extensions only for demonstrated use cases; preserve authored
overrides, source identity, registration, incremental execution and existing
layout/clearance rules. Preserve the bounded clipping and planar precedence
implemented in Phase 10.6 rather than duplicating those capabilities here.

### Coin stock and calibrated deep engraving

A coin blank is manufacturing stock for laser decoration or material removal,
not necessarily a two-sided assembled physical object. As depth-map generation
and deep engraving become supported, distinguish the single-face registered
design and its neutral grayscale/depth representation from the actual coin
stock (material/alloy, surface finish, thickness, usable removal depth and
machine/material calibration). The `shape.coin` Variant defines an ordinary
planar blank envelope and decoration-only SVG defaults; its geometry does not
imply a particular alloy, thickness, removal rate, achievable relief or laser
settings. The separate two-sided COIN Model retains its existing contract.

Investigate calibrated grayscale-to-depth behavior and physical stock limits
during the depth-map/deep-engraving manufacturing study. Preserve the neutral
Product and registered geometry; do not introduce a material-specific Model,
depth-map parameters, calibration data or automatic machining settings in the
commercial blank Variant work.

### Curved blanks and subsurface manufacturing

Investigate ring surface geometry, rotary or curved-surface placement, and
compatible manufacturing workflows before defining a ring Variant. Existing
3MF Products may be imported into compatible xTool Studio inner engraving
workflows; verify actual component and geometry handling before proposing
crystal-specific geometry or additional 3D formats. Do not infer engraving
behavior from printer color assignments.

### Print-and-cut and decal products

****Goal:**** Reuse a composed SHAPE design for full-color inkjet printing on
suitable adhesive media followed by laser contour cutting, as demonstrated in
the xTool M2 workflow. Support future decals, stickers, and printed transfers
without requiring a new design Model.

****Preserve:**** Separation of printable artwork from the nonprinting cut contour;
shared size, origin, and registration; full authored colors and optional raster
content. The SHAPE outside boundary is a natural initial cut contour. Ridges
and labels may be printed rather than physically extruded. Keep existing
working SVG-based workflows functional.

****Unresolved:**** Whether the existing SVG plus improved component separation is
sufficient, or whether output-specific packaging, bleed, safe margins, print
resolution, transparency, and contour-cut options are needed. Non-PVC media
must still be checked for laser-safe coatings, adhesive, and backing.

### Optional SVG overlap diagnostics

Report unsupported compositing or invalid registered partitions with source
object identities and useful intersection information where available. Opaque painting-order
normalization for supported native SVG geometry is implemented; it is not a
deferred feature. Preserve the disjoint registered-color invariant; diagnostics must not
permit invalid geometry. Additional diagnostic detail remains deferred.

## Configuration Authoring and Simplification

### Goal

Extend LAB's basic parameter annotation capability into a comprehensive configuration-authoring workflow that helps operators understand, customize, and simplify Artifact and Realization configuration. Default inactive annotation at CREATE and focused Artifact context are implemented, not deferred capabilities.

### Potential capabilities

- Generate complete, commented configuration snapshots for every available Variant and every effective Realization, including inherited parameter values.
- Provide inactive, configuration-ready Realization templates for available Variants without creating actual Realizations.
- Remove generated annotations through an explicit `--unannotate` operation.
- Simplify active configuration through a `--clean` or `--prune` operation that removes redundant parameter overrides.
- Optionally preview configuration changes before applying them.

### Essential invariants

- Existing Model definitions, Variant definitions, and configuration resolution remain authoritative.
- Generated references do not change active configuration.
- Removing an override is permitted only when its removal preserves current effective configuration.
- Configuration simplification must preserve required declarations, user-authored content, and valid TOML structure.
- Removing redundant overrides deliberately restores inheritance and may change behavior if inherited defaults change later.
- No new configuration precedence or persistence semantics are introduced merely for annotation or cleanup.

### Unresolved questions

- Whether configuration snapshots should include value provenance and explanatory metadata.
- Whether simplification should be called `--clean`, `--prune`, or something else, given the existing `artifact clean` command.
- How to preserve user formatting and comments during configuration rewriting.
- Whether full configuration templates should include all registered Variants or only those relevant to the selected Artifact.

### MCP-Assisted Configuration Discovery

****Goal:**** Allow AI clients to discover and explain LAB's supported configuration parameters, defaults, constraints, and effective values through an optional Model Context Protocol (MCP) interface.

****Preserve:**** Existing Model definitions, configuration resolution, and application operations remain authoritative. MCP is an adapter, not a new Model, required build dependency, or independent configuration system. Parameter discovery and validation should be reusable by the CLI and other interfaces.

****Potential capabilities:**** List Models and parameters; describe individual parameters; inspect effective configuration and provenance; validate proposed changes. Configuration modification and build operations may be considered later.

****Unresolved:**** Whether existing parameter metadata is sufficient for useful descriptions, which reusable application operations are needed, and how an MCP server would be installed and connected to supported clients. Do not implement MCP before establishing a demonstrated need beyond basic annotation.

## Promotion to CHANGEPLAN

Promote an item only when its intended behavior is sufficiently clear to write
meaningful acceptance criteria and a coherent implementation slice. A brief
feasibility investigation may be promoted first when an external format,
importer behavior, or dependency boundary is unknown. Avoid detailed
speculative phase sequences here; re-evaluate priorities after each completed
CHANGEPLAN phase.



## SHAPE Physical Realization — Optional Base and Independent Components

**Status:** Deferred — broader design decisions established; implementation not scheduled.

**Implemented foundation:** Generalized residual Base participation is implemented and verified. A separate Base component is omitted when other participating full-depth structural regions completely consume its residual geometry. The remaining deferred work concerns explicitly configurable absence of Base, broader component participation, revised Z-raise semantics, and additional independent physical realization behavior.

### Purpose

Extend the SHAPE model's physical realization to support optional Base geometry, independent surface components, and consistent Z-height semantics.

This work is deferred while development prioritizes manufacturing-ready SVG output for laser fabrication.

### Architectural Decisions

These sections are labeled numerically for convienence and do not specify an implementation order.

**1. Authoritative Shape Boundary**

`shape_size` and the registered Shape geometry establish the authoritative outer envelope.

All Shape-owned geometry, including the perimeter, outer ridge, border labels, inner ridge, fills, and artwork, must respect that envelope unless an explicit future feature permits extensions.

The Shape boundary exists independently of any physical Base.

**2. Optional Base**

The Base is an optional physical component.

`shape_base_raise = 0.0` permits a Shape without a physical Base. A zero-volume Base must not generate an STL or 3MF object.

The absence of Base does not invalidate the Shape.

**3. Uniform Z-Raise Semantics**

All component raise parameters measure height above the top surface of the Base.

For raised components:

- `z_bottom = shape_base_raise`
- `z_top = shape_base_raise + component_raise`

When `shape_base_raise = 0.0`, raised components begin at Z=0.

Inlaid components may extend below the Base surface and replace Base material. Their raise still measures height above the Base surface; raise and total physical thickness are distinct concepts.

**4. Independent Components**

Ridges, labels, artwork, Border Fill, Artwork Region Fill, and future Perimeter Fill are independently manufacturable components.

A valid 3MF does not require:

- A physical Base.
- A connected assembly.
- A completely filled Shape envelope.
- Connectivity between individual component meshes.

Disconnected lettering or artwork may be printed directly on the build plate.

Positive-volume components must be preserved. Zero-volume components must be omitted.

No artificial connecting geometry should be introduced.

**5. Consistent Fill Semantics**

Border Fill, Artwork Region Fill, and future Perimeter Fill follow the same physical realization rules.

They differ in registered planar geometry, not in fundamental Z-height or Base interaction semantics.

Raised fills sit above Base. Inlaid fills replace participating Base material.

**6. Additional Parameters**

Future configuration work will introduce:

- `shape_border_fill_raise`
- `shape_artwork_region_fill_raise`
- `shape_perimeter_fill_raise`

Parameter defaults, inheritance, and backward compatibility must be established during implementation.

**7. Perimeter Fill**

Perimeter Fill occupies the independently registered planar region between
the authoritative Shape boundary and the inner Perimeter boundary.
First-class planar registration, `shape_perimeter_width`, and
`shape_perimeter_fill_color` for SVG are implemented; physical realization
remains future work. Zero effective Perimeter width leaves no region. The region does
not depend on Outer Ridge participation.

**8. Compose and Extrude Responsibilities**

Compose owns:

- Authoritative planar Shape geometry.
- Registered component boundaries.
- Component placement.
- SVG composition and output.

Extrude owns:

- Z-height realization.
- Physical component volumes.
- Raised and inlaid construction.
- Base subtraction where applicable.
- Omission of zero-volume components.
- Packaging independently printable components.

The existing Compose geometry supports most of these decisions without modification.

Perimeter Fill requires additional planar registration in Compose. This capability may be introduced independently for SVG manufacturing before its physical extrusion behavior is implemented.

### Deferred Implementation

When this work resumes:

1. Establish acceptance tests for optional Base and independent components.
2. Introduce and validate fill raise parameters.
3. Implement uniform raised and inlaid Z semantics.
4. Evaluate remaining separate Outer Ridge/Base partitioning gaps, preserving implemented residual Base behavior.
5. Generalize zero-volume component omission beyond existing supported residual Base behavior where required.
6. Register and implement Perimeter Fill.
7. Verify circle, square, and polygon geometry.
8. Preserve existing manufacturing behavior through regression tests.

### Current Priority

Do not implement these changes as part of the accepted SVG development
scope or the remaining Phase 11 and prior manufacturing verification.
Promote only a demonstrated new physical realization requirement through
`CHANGEPLAN.md`.


## ARTWORK — Deferred Representation Processing Strategies

### Context

The initial ARTWORK representation architecture supports independently selected `artwork_representation` and `artwork_processing` parameters.

The implementation establishes source-preserving, raster-preserving, vector-processing and bounded hybrid-preserving capabilities without implementing every possible processing strategy.

The following capabilities are deferred pending specific manufacturing requirements, normative specifications, and independent TDD implementation slices.

### Candidate Processing Strategies

- **Grayscale conversion:** Convert color raster Artwork to grayscale, with an explicit alpha and background-handling policy.
- **Raster dithering:** Support Jarvis, Floyd–Steinberg, and other raster dithering strategies.
- **Explicit vector tracing:** Support color tracing, mask tracing, and pixel-boundary tracing as independently selectable strategies.
- **Vector optimization:** Provide configurable simplification, smoothing, optimization, and intentional color reduction.
- **Ordered processing pipelines:** Consider composable processing operations when individual processing strategies prove insufficient.
- **Depth-map generation:** Support depth-map generation and depth-specific semantics under a separate specification and manufacturing validation.
- **SVG rasterization:** Extend SVG-to-raster support beyond the currently specified source interpretation contract.

### Architectural Guidance

These capabilities may extend `artwork_processing` without changing the meaning of `artwork_representation` or requiring special Realization names.

Preserve the distinction between:

- Representation — the required registered output.
- Processing — the strategy used to produce that representation.
- Realization — an independently configured application of the ARTWORK Model.

Do not introduce a general-purpose processing pipeline framework without a demonstrated manufacturing requirement.

### Manufacturing Motivation

Grayscale raster output remains an intended manufacturing capability, particularly for laser engraving and ablation workflows.

It is not required for completion of the initial `none` and `auto` processing implementation.

Individual capabilities should move from this document into `CHANGEPLAN.md` when selected for active implementation.


### Subsurface Crystal Engraving — Manufacturing Compatibility

**Status:** Deferred — manufacturing investigation required.

Investigate whether existing ARTWORK and SHAPE 3MF Products can be consumed by compatible subsurface crystal engraving applications.

Initial investigation belongs in the lowkeylabs manufacturing studies repository and should establish:

- Supported equipment, materials, software, and input formats.
- Interpretation of solid meshes, surfaces, and independent components.
- Coordinate systems, physical dimensions, and orientation.
- Conversion of geometry into engraving points.
- Relationships between geometry, point density, engraving depth, and manufacturing quality.
- Applicability of existing ARTWORK and SHAPE manufacturing Products.

Do not assume that additive manufacturing geometry is directly suitable for subsurface engraving.

Introduce Artifact Builder changes only when demonstrated manufacturing requirements justify them. Prefer existing neutral manufacturing Products where suitable.

This investigation is not a prerequisite for existing SVG or 3MF manufacturing acceptance.
