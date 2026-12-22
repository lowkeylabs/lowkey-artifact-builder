# Artwork Model Definition

The `artwork` model interprets source artwork and produces reusable Products according to the representation and processing selected by an Artwork Realization.

Artwork supports source-preserving, vector, and raster representations. Existing color-separated vector geometry remains available for standalone multicolor 3MF manufacturing and consumption by other Models.

This document defines the semantic contract of the Artwork model.

## Purpose

Artwork converts customer-supplied artwork into reusable Products suitable for downstream manufacturing.

Each Artwork Realization independently selects:

- `artwork_representation`, defining the required output representation;
- `artwork_processing`, defining the processing strategy used to produce that representation.

Supported representations are:

- source — register source artwork without intentional image processing, preserving PNG and SVG unchanged and normalizing JPEG to PNG;
- `vector` — produce registered vector artwork;
- `raster` — produce registered raster artwork encoded as PNG.

Supported processing strategies are:

- `none` — perform no image-processing transformation beyond any conversion required by the selected representation;
- `auto` — select the established processing strategy appropriate to the source and requested representation;
- `remove-background` — conservatively remove identifiable exterior raster background while retaining the registered image extent.

The existing color-separated vector workflow remains the default for compatibility with standalone Artwork manufacturing and existing consuming Models.

The Artwork model supports:

- source preservation;
- representation-specific processing;
- reusable registered Products;
- Artwork-envelope derivation where required;
- source-driven color separation for the established vector workflow;
- measured Artifact colors;
- registered raster and vector color layers;
- optional physical dimensionalization;
- physical printer-color assignment during standalone packaging;
- independently buildable canonical raster and vector SVG Products;
- physically dimensioned standalone charm and earring SVG Products;
- multicomponent 3MF manufacturing.

Representation and processing are independent of Realization identity. A named Realization defines a particular effective configuration, and its registered Products remain independently owned and reusable.

Processing strategies may be extended without requiring new representation values or hard-coded Realization names.


## Source

Artwork consumes one source:

```text
source
```

Supported customer source formats are PNG, JPEG (`.jpg`, `.jpeg`), and SVG.

An Artifact owns its original customer-supplied source content and original format in its local `originals/` directory. Its canonical working source alongside `artifact.toml` uses the filename `artifact` with the original file extension (.png, .jpg, .jpeg, or .svg). Neither source is replaced by a normalized representation. Original and working source paths are Artifact-relative regardless of Library membership.

Source format does not establish a separate Artifact identity. An Artifact has at most one registered source, and a new source does not silently replace an existing registration.

CREATE establishes the preserved original and working source before the first build. Artwork Stages consume the working source through the build-engine context rather than depending on its original filesystem location, Library membership, or the operator's current directory. The legacy registration/materialization workflow is a migration concern, not an alternative ARTWORK interpretation path.

The selected `artwork_representation` determines the required registered Product. The selected `artwork_processing` independently determines the processing strategy.

The supported combinations are:

| Representation | Processing | Registered Product behavior |
|---|---|---|
| `source` | `none` | Preserve PNG or SVG unchanged; normalize JPEG to PNG |
| `raster` | `none` | Register PNG artwork from PNG, JPEG or supported SVG-wrapped PNG without intentional image-processing effects |
| `raster` | `remove-background` | Register PNG artwork with conservatively removed exterior background |
| `vector` | `auto` | Produce registered SVG vector geometry using the established source-dependent workflow |
| `hybrid` | `none` | Register a common SVG page containing one embedded PNG and independently preserved native filled vector paths |

For `source + none`, preservation means retaining the source artwork without intentional image-processing transformations. PNG and SVG content remains byte-identical. JPEG is decoded and registered as PNG; its original file remains preserved by the Artifact.

For `raster + none`, PNG content is preserved without unnecessary transformation. JPEG is decoded into PNG without intentional color reduction, tracing, or other image-processing effects. A supported SVG-wrapped PNG is registered as described below. General-purpose SVG-to-PNG rasterization is not supported.

### Embedded PNG in SVG

A supported raster SVG contains exactly one Base64-encoded PNG `image`
element, using either SVG `href` or XLink `href`. The image may be nested
in ordinary SVG groups. Document dimensions, viewBox, image viewport,
preserveAspectRatio, and image/group affine transforms define the registered
page, including transparent margins, image placement and page clipping.
Absolute lengths and numeric user units are supported. Source physical
dimensions establish the page aspect ratio; downstream physical
dimensionalization remains controlled by the selected Realization.

If the embedded PNG fills the page without changing its pixel aspect,
orientation or placement, the raster `none` Product preserves its decoded
PNG bytes exactly. Numeric exporter rounding below a small pixel tolerance
does not cause resampling. Integral pixel placement, clipping and orthogonal
rotation/reflection preserve pixel samples on the registered page. Where
other affine placement requires resampling, render only the validated
single-image document at a page resolution derived from the embedded
image's transformed pixel spacing. Transparent margins and alpha are
preserved; an excessively large derived page is rejected with a diagnostic.

The normalized page is interpreted by existing raster background removal
or vector preparation according to the chosen representation and processing
strategy. Source-preserving Realizations retain the original SVG wrapper
unchanged. The Artifact source and provenance remain the original SVG,
not the extracted PNG.

For raster and vector interpretation of embedded PNG wrappers, external image references, multiple images, mixed image/vector content,
animated or non-PNG image encodings, root transforms, nontrivial CSS
styling, masks, filters, explicit alternate compositing policies and
unsupported relative lengths are outside this initial contract and
must be rejected rather than silently ignored.

For `raster + remove-background`, PNG, JPEG and supported SVG-wrapped PNG are supported. The original
source remains unchanged. This is an explicit opt-in processing strategy,
not a change to `raster + none` or the default `artwork.raster` Variant.

### Hybrid SVG registration

`artwork_representation="hybrid"` and `artwork_processing="none"` explicitly
select the independent `hybrid_source/svg` Product. Hybrid registration is
distinct from vector color separation and raster-only registration; neither
of those workflows automatically falls back to hybrid interpretation.

The initial supported subset is a self-contained SVG with positive absolute
width and height, an explicit congruent viewBox (which may have a nonzero
origin), exactly one single-frame Base64 PNG, and at least one opaque,
closed, solid-filled native path. Ordinary nested groups, presentation
attributes for fill, fill-rule and stroke-none, and positive uniform scale
and translation are supported. Image placement supports centered meet or
explicit stretch. The page and all occupied geometry must remain finite and
inside the registered viewport. Editor metadata may be discarded because it
does not participate in manufacturing.

The canonical SVG preserves the complete page, original PNG payload,
authored vector path data, inherited paint, fill rules, group hierarchy,
relative placement and document painting order. Its longest physical edge
is determined by `artwork_svg_size`. No rasterization, color discovery,
tracing, compositing of pixels, background removal, or independent fitting
of individual elements is performed. There is no implicit shrink-wrap;
transparent margins and overlap are part of the authored page.

Hybrid is SVG-only for this phase; no 3MF or standalone physical Feature
realization is inferred. Multiple images, external links, CSS styling,
arbitrary effects, live text, SVG clipping/masks, vector gradients, strokes,
non-path vector primitives, rotation, reflections, nonuniform transforms
and geometry outside the viewport are unsupported and must be rejected.
Native XS assembly consumes the same SVG Product. Its independent bitmap
and vector records preserve registration and document order, not a
material-removal or masking policy. Processing modes and overlap of laser
operations remain operator decisions.

### Occupied support for registered page fitting

Registered raster and hybrid SVG Products retain their complete page and
original image bytes. A consuming Model may request read-only occupied
support in their registered page coordinates. Every decoded pixel with
nonzero alpha contributes its pixel-area edges (including antialiasing);
an opaque PNG therefore contributes its complete rectangle. Transparent
pixels contribute nothing. For convex containment, per-row extreme
pixel edges suffice; they do not define a filled hull or a mask.

For hybrid SVG, combine this support with the native filled path
boundaries on the authored shared page, applying each registered group or
element translation/positive uniform scale and the actual image viewport
(including centered meet or explicit stretch). The returned coordinates
are relative to the page's viewBox origin. Native path segments use exact
line endpoints and conservative subdivided curve bounds, with a target
bound on excess reach of 0.1% of the longest page edge. Preserve original
paths, fill rules, order and bitmap bytes. An entirely transparent PNG
can participate in a hybrid whose vector geometry supplies occupied
support; an empty raster-only support cannot define an occupied fit.

Support bounds are for conservative convex containment and placement only.
They must not be interpreted as occupied filled regions for clipping,
holes, compositing, partitioning or laser-operation precedence. No new
ARTWORK Stage, Product, source-processing strategy, tracing, crop or
rasterization is required. The consuming Model owns its fitting policy.

SHAPE may consume the registered bitmap for explicit pixel-cell clipping,
alpha-aware surface precedence or transparent viewport cropping. These
are consumer-owned operations on the registered page, not additional
ARTWORK processing strategies. The original PNG or hybrid SVG Product
remains unchanged; any derived embedded PNG and its provenance belong
to the consuming canonical Product and manifest.

### Exterior Raster Background Removal

The strategy identifies a confidently distinguishable exterior background
connected to the image boundary. It may remove a uniform or near-uniform
background, including minor color and alpha variations. Color alone is not
sufficient: enclosed regions of matching color must remain intact. Meaningful
Artwork touching the image boundary must not be discarded merely because it
touches that boundary. Existing transparent pixels remain transparent; the
operation must not increase existing alpha. Partially transparent foreground
and antialiased edges must be preserved, with background contamination reduced
where confidently distinguishable. Retained foreground interiors retain their
original pixel values. The output retains the original pixel dimensions,
aspect ratio and registration; no cropping, resampling, tracing or color
quantization is required. Removed exterior pixels become transparent.

If the exterior cannot be confidently distinguished, preserve the decoded
image rather than guess or erase meaningful content, and provide a useful
operator diagnostic. A wholly uniform image without distinguishable Artwork
is not sufficient evidence for removal. Existing transparent backgrounds do
not require additional removal unless a separate exterior background is
confidently identified. Semantic subject extraction, explicit color selection,
complex photographic backgrounds and composable processing pipelines are
outside this initial contract.

The registered PNG, metadata and canonical raster SVG describe the processed
result, including its effective processing strategy, dimensions and applicable
transparency. Provenance retains the original source identity. SHAPE consumes
the selected registered raster without repeating background removal. Processing
changes invalidate affected Products and dependent Realizations, not unrelated
Realizations. No vector pipeline or physical manufacturing stages are required.

The `hybrid_source` Stage registers the bounded mixed SVG page as a single canonical SVG Product, without Prepare, Raster, Vector, Extrude or Package.

For `vector + auto`, PNG, JPEG and supported SVG-wrapped PNG sources use the established raster tracing workflow. Supported native SVG geometry is interpreted without raster retracing. The existing registered vector Artwork contract remains unchanged.

Unsupported representation and processing combinations, source formats, and SVG constructs must fail with actionable errors rather than silently selecting another strategy.

Registered Products retain representation-specific identity, format, provenance, completion state, and freshness. Normalization never overwrites the original Artifact source.

Source-preserving and raster-preserving Products do not require Artifact-color discovery, vector tracing, physical printer-color assignment, extrusion, or packaging merely to become reusable Products.


## Artifact Colors


For raster-interpreted sources (PNG, JPEG and supported SVG-wrapped PNG), Artwork automatically discovers the number of meaningful foreground colors from the interpreted source. Automatic discovery is the default when `artifact_color_count` is not explicitly configured.

Transparent background pixels and incidental antialiasing variations do not introduce additional Artifact colors. Discovery operates on source Artwork within the derived envelope, independently of `printer_colors`, `library_colors`, and the physical color catalog.

An explicitly configured positive integer `artifact_color_count` overrides the automatically discovered count for PNG tracing. The override selects the requested tracing count but does not authorize silent loss, merging, or invention of authored Artifact colors.

For PNG sources, one effective Artifact color uses single-color tracing. Two or more effective Artifact colors use multicolor tracing. Preparation preserves source color information without first quantizing it to physical printer, library, or catalog colors.

For native vector SVG sources, registered Artwork processing depends on supported authored geometry and colors, independently of `artifact_color_count`.

Changing physical printer-color selection without changing the effective PNG tracing count therefore does not change registered Artwork geometry. SVG registered geometry is likewise independent of physical printer-color selection.

For example, a three-color logo may configure:

``` text
artifact_color_count = 3
```

even when five printer colors are available.

### Color-Count Resolution and Logging

Artwork resolves the effective PNG tracing count once per preparation decision and reports the count and its origin through the existing logging infrastructure.

- Automatic discovery logs the discovered count at INFO level.
- An explicit override matching the discovered count logs the selected count at INFO level.
- An explicit override differing from the discovered count logs the discovered and selected counts at WARNING level.
- When reliable automatic discovery is not possible, Artwork reports the ambiguity at WARNING level and requires an explicit count or fails with an actionable error rather than silently selecting an arbitrary count.

Routine color-count resolution does not require operator confirmation. Logging does not change Artifact configuration or registered Artwork geometry.


Those measured RGB representations are the:

``` text
artifact_colors
```

`artifact_colors` describe the colors discovered in the prepared Artwork.

Artifact colors are derived product information rather than configured physical filament identities.

An Artifact color has:

- a stable color-region identity within the prepared Artwork; and
- an RGB representation derived from the interpreted source artwork.

For raster-interpreted sources, RGB representations are measured from the trace. For native vector SVG sources, they are derived from supported authored colors.

Artifact colors are not required to equal the RGB representation of any printer, library, or catalog color.

Physical filament availability does not determine the RGB values of `artifact_colors`.


## Color Availability

Artwork may resolve or compare physical color assignments for its Artifact colors against three distinct physical color-availability scopes:

``` text
printer_colors library_colors color catalog
```

`printer_colors` identifies colors currently available to the printer.

`library_colors` identifies colors physically available from the user's filament library.

The color catalog identifies known physical filament colors and provides their semantic identities and RGB representations.

`printer_colors` and `library_colors` are independent resolved configuration parameters. Neither is required to be a subset of the other.

Every resolved `printer_colors` or `library_colors` entry used by Artwork color assignment must reference a known color-catalog identity.

The complete physical color catalog is distinct from the printer and library availability sets.

Catalog entries explicitly identified as synthetic test colors do not participate in physical catalog-wide assignment.

Physical color assignment does not change:

-   `artifact_colors`;
-   `artifact_color_count`;
-   `printer_colors`;
-   `library_colors`; or
-   the color catalog.

Physical color availability is not part of registered Artwork geometry.

Changing `printer_colors`, `library_colors`, or the color catalog does not change the Artifact-color identities or geometry already established by registered Artwork processing.

## Color Assignment

Artifact colors may be assigned to physical filament colors from three availability scopes.

The resulting assignment sets are:

``` text
printer_assignments library_assignments catalog_assignments
```

`printer_assignments` assigns Artifact colors to distinct colors selected from `printer_colors`.

`library_assignments` assigns Artifact colors to distinct colors selected from `library_colors`.

`catalog_assignments` assigns Artifact colors to distinct physical colors selected from the complete physical color catalog.

Each assignment maps one Artifact color to one physical color and records:

-   the Artifact color identity;
-   the Artifact color RGB representation;
-   the selected physical color semantic identity;
-   the selected physical color RGB representation; and
-   the perceptual distance between the Artifact color and selected physical color.

Assignment uses the generic perceptual color-distance semantics defined by the shared color infrastructure.

Assignments within one scope are determined jointly.

For a scope containing at least as many available physical colors as discovered Artifact colors, Artwork selects a one-to-one assignment between Artifact colors and distinct candidate physical colors that minimizes aggregate perceptual distance.

Two different Artifact colors are not assigned the same physical color within one assignment set.

The aggregate distance of an assignment set is the sum of the individual Artifact-to-physical-color perceptual distances in that assignment.

The aggregate distance therefore measures how closely the selected physical palette represents the complete set of Artifact colors.

Assignment is deterministic for the same Artifact colors, candidate colors, and applicable assignment policy.

Printer and library assignments minimize aggregate perceptual distance.

Catalog assignment first minimizes aggregate perceptual distance. Among catalog assignments having the same minimum aggregate perceptual distance, Artwork prefers an assignment using more colors already present in `library_colors`.

Library preference is strictly secondary. It must not cause a catalog assignment having greater aggregate perceptual distance to replace an assignment having lower aggregate perceptual distance.

This catalog tie-breaking rule is Artwork policy. Generic color-assignment infrastructure may provide a model-independent mechanism for expressing secondary preference, but it does not own printer, library, catalog, or filament-availability semantics.

Physical color assignment is distinct from Artifact-color geometry.

Registered Artwork products preserve Artifact-color identity. They do not embed a physical printer-color assignment into that identity.

For standalone Artwork manufacturing, the physical assignment used by the manufactured artifact is resolved during packaging.

Library and catalog assignments are alternative analyses and do not alter registered Artwork geometry or standalone extrusion products.

Printer, library, and catalog assignments are independent.

A physical color selected by one assignment scope does not constrain the physical colors selected by another scope.

## Printer Assignments

`printer_assignments` define the physical semantic colors used to manufacture the current Artwork realization.

The number of printer assignments equals the number of discovered Artifact colors.

Printer assignment selects one distinct color from `printer_colors` for each Artifact color, minimizing aggregate perceptual distance.

When more printer colors are available than discovered Artifact colors, unused printer colors remain unused.

For example, three-color Artwork on a printer configured with five colors uses the best three-color assignment and does not create two additional Artifact colors merely to use every configured printer color.

Execution requiring physical printer assignment requires enough distinct printer colors to assign every Artifact color.

Printer assignment is a packaging concern for standalone Artwork.

The registered raster and vector products preserve Artifact-color identity and Artifact RGB representation without assigning physical printer colors.

Standalone extrusion likewise preserves Artifact-color identity while producing physical geometry. It does not establish the physical printer assignment of the extruded components.

During standalone packaging, Artwork resolves the Artifact colors against `printer_colors` and assigns the resulting physical semantic colors to the packaged components.

Changing `printer_colors` without changing upstream material parameters therefore does not require registered rasterization, vectorization, or standalone extrusion to be repeated. It changes the physical printer assignment established by packaging.

## Library Assignments

`library_assignments` describe the best physical realization available from:

``` text
library_colors
```

The assignment selects one distinct library color for each discovered Artifact color, minimizing aggregate perceptual distance across the complete set of Artifact colors.

Library assignment is diagnostic.

It permits comparison between the currently configured printer realization and an alternative realization using filament already present in the user's library.

Library assignment does not alter Artifact-color identity or registered, vectorized, or extruded Artwork geometry.

Library assignment does not automatically:

-   change `printer_colors`;
-   install filament;
-   change Artifact configuration; or
-   change persistent manufacturing products.

## Catalog Assignments

`catalog_assignments` describe the best physical realization available from the complete physical color catalog.

The assignment selects one distinct physical catalog color for each discovered Artifact color, minimizing aggregate perceptual distance across the complete set of Artifact colors.

Catalog assignment is diagnostic.

It permits comparison between:

-   the current printer realization;
-   the best realization using filament already in the user's library;

and

-   the best realization using known physical catalog colors.

Catalog assignment does not alter Artifact-color identity or registered, vectorized, or extruded Artwork geometry.

Catalog assignment does not automatically:

-   purchase filament;
-   change `printer_colors`;
-   change `library_colors`;
-   change Artifact configuration; or
-   change persistent manufacturing products.

## Color Analysis

Artwork color analysis exposes the individual and aggregate perceptual distances associated with:

``` text
printer_assignments library_assignments catalog_assignments
```

Individual assignment distance identifies how closely a selected physical filament color represents one Artifact color.

Aggregate assignment distance identifies how closely an entire selected physical palette represents the complete Artifact color set.

These distances permit evaluation of both:

-   individual Artifact colors that are reproduced poorly; and
-   the relative quality of printer, library, and catalog palette alternatives.

Color analysis operates on persistent Artifact color information derived from prepared Artwork.

Standalone Artwork extrusion and packaging are not prerequisites for analyzing Artifact colors or calculating alternative assignments.

Color analysis may calculate candidate physical assignments without making those assignments material properties of registered Artwork or standalone extrusion products.

The physical printer assignment used by a standalone manufactured Artwork artifact becomes authoritative when that Artwork is packaged.

## Prepare

Preparation interprets the source into prepared Artwork described by:

```text
trace.svg envelope.svg
```


The trace represents the prepared color-separated Artwork. For raster-interpreted sources, it is produced through single-color or multicolor tracing according to the effective Artifact color count. For native vector SVG sources, it is produced through native vector interpretation without raster retracing.

The envelope represents the outer occupied region belonging to the Artwork.

Geometry outside the envelope does not belong to the Artwork.

Artwork envelope derivation is controlled by:

``` text
artwork_envelope_mode
```

Supported envelope modes are:

``` text
alpha shrink-wrap
```

The default envelope mode is:

``` text
shrink-wrap
```

`alpha` derives the Artwork envelope from meaningful source alpha.

`shrink-wrap` derives a conservative outer envelope by distinguishing exterior background from enclosed Artwork.

Shrink-wrap classification depends on whether source regions belong to the exterior background, not merely on their color.

An enclosed Artwork region is not excluded solely because its color also occurs in the exterior background.

Envelope derivation affects interpretation of the source Artwork. It does not alter the registered coordinate system or the semantics of downstream Artwork products.

Meaningful source Artwork may touch any boundary of the source raster.
Envelope derivation must preserve such Artwork without requiring
transparent padding or imposing an inset from the source boundary.

Shrink-wrap does not guarantee semantic subject extraction from
complex opaque backgrounds. When the exterior background cannot
be reliably distinguished from Artwork, preparation warns that the
derived envelope may be inaccurate and recommends removing the
background or replacing it with transparency or a uniform color.

For native vector SVG sources, envelope derivation operates on the supported interpreted vector geometry, including its occupied regions, holes, and transparency. It must preserve the distinction between enclosed Artwork regions and exterior background.

SVG interpretation supports document dimensions, `viewBox`, transforms, paths, fills, and transparency where these can be normalized into the registered Artwork contract.

Supported native vector geometry includes paths, circles, ellipses, rectangles
(including rounded corners), lines, polylines, and polygons. Supported opaque
solid strokes are interpreted as occupied filled regions before registered
color separation. Stroke width is interpreted in local SVG user coordinates
before applying the authored transforms. Numeric user-unit and px lengths,
butt/round/square caps, miter/round/bevel joins and the SVG miter-limit bevel
fallback are supported. The default fill-then-stroke order and explicit
fill/stroke paint order participate in the same document painting-order
contract as other filled geometry. Unfilled shapes retain their transparent
interiors. The interpreted stroke outline remains vector geometry rather than
a raster trace.

Inherited presentation attributes and inline stroke styles are supported
within this opaque geometry contract. Dashed strokes, non-scaling strokes,
markers, percentage or other unsupported stroke-length units, stylesheet
classes, and non-opaque or otherwise unsupported compositing must fail with
actionable diagnostics rather than be silently omitted. Normalize these
constructs into supported solid filled paths before using the native vector
representation. Source-preserving and raster-preserving Realizations remain
governed by their respective representation contracts.

For supported opaque filled SVG geometry (including normalized strokes),
interpretation uses document painting order. Later painted occupied regions subtract covered portions of earlier
regions. Holes and unpainted areas do not occlude earlier geometry. Registered
regions of different Artifact colors must have disjoint interiors; shared
boundaries and same-color overlaps are permitted. Fully occluded regions do
not contribute visible color geometry.

Preserve original source bytes, visible colors, registration, occupied extent
and visible boundaries within manufacturing-appropriate geometric tolerance.
Already disjoint geometry retains its existing behavior. Normalize before
publishing registered color-separated Products, without bitmap retracing.
Unsupported transparency, masking, blending, filters and ambiguous compositing
must fail explicitly rather than silently approximate the authored appearance.

Unsupported SVG constructs must be rejected with actionable errors rather than silently rasterized or interpreted incorrectly. General mixed raster/vector SVG composition is not required for vector + auto; the explicit hybrid contract is separate.

Preparation preserves source color information belonging to the Artwork rather than quantizing it to configured physical filament colors.

For raster-interpreted sources, preparation resolves the effective Artifact color count through automatic source-color discovery or an explicit `artifact_color_count` override. Tracing produces the corresponding Artifact-color regions and assigns an RGB representation to each region.

For native vector SVG sources, preparation preserves supported authored color regions and derives `artifact_colors` from their interpreted colors without multicolor retracing.

The prepared color regions collectively represent the Artwork within the derived envelope.

Physical printer, library, or catalog color assignments do not determine the Artifact colors discovered during preparation.

## Raster

Rasterization converts prepared Artwork into registered, color-separated raster products.

For raster-interpreted sources, Raster consumes the prepared color-separated trace. For native vector SVG sources, Raster derives its registered raster products from the prepared vector-native color regions without retracing the source.

Raster consumes the Artifact colors established during preparation.

Raster products:

-   use one common coordinate system;
-   preserve Artifact color-region identity;
-   preserve the measured Artifact RGB representation associated with each color region;
-   do not assign physical printer-color identity;
-   represent mutually exclusive color regions;
-   collectively cover the Artwork envelope;
-   use `artwork_pixels` as their raster resolution;
-   are described by a raster manifest.

Every location belonging to the registered Artwork is assigned to exactly one raster color region.

Raster island cleanup may remove insignificant disconnected geometry, but it must preserve complete color assignment of retained Artwork rather than creating unassigned holes within the retained Artwork envelope.

Dynamic raster products are stored relative to their manifest.

Raster island cleanup is controlled by:

``` text
artwork_min_island_area
artwork_island_connectivity
```

Island area is measured in raster pixels.

Raster processing does not depend on physical `artwork_size`.

Raster processing also does not depend on physical printer-color assignment. Changing `printer_colors` without changing the effective upstream Artifact-color configuration does not change registered raster products.

## Vector

Vector produces registered vector color layers from the prepared Artwork.

For raster-interpreted sources, vector geometry is derived from registered raster color layers. For native vector SVG sources, vector geometry preserves the prepared native vector regions without raster retracing.

Both paths produce the same registered vector manifest, color-region identities, envelope registration, and `registered_extent` contract.

All vector layers:

-   use one common coordinate system;
-   remain registered with one another;
-   preserve Artifact color-region identity;
-   preserve the measured Artifact RGB representation associated with each region;
-   do not carry a physical printer-color assignment.

The Artwork envelope uses the same registered coordinate system as the vector color layers and remains registered with them.

The envelope represents the outer occupied region of the registered Artwork.

It is not an independent color layer and does not have physical color identity.

The common coordinate system is described by:

``` text
registered_extent
```

in the vector manifest.

`registered_extent` is dimensionless.

Registered vector geometry has no physical manufacturing size.

Vector processing does not depend on:

``` text
artwork_size
artwork_raise
printer_colors
```

### Bounded reusable SVG motif interpretation

ARTWORK exposes native SVG interpretation helpers independently of Stage
execution. SHAPE may use the bounded motif reader for separately authored
local SVG decorations; it reuses primitive and stroke normalization,
affine interpretation and color-overlap validation without invoking an
ARTWORK Stage or creating an ARTWORK Realization. It returns occupied
bounds and filled paths with effective RGB and fill rule, not a Product.
SHAPE owns its source input and registration; the stricter motif subset
and placement contract are defined in the SHAPE Model definition.

## Registered Artwork

The vector-stage products, together with the registered Artwork envelope, form the reusable registered representation of Artwork.

Registered Artwork consists of:

-   the vector manifest;
-   the color-layer products described by the vector manifest;
-   the Artwork envelope;
-   the common `registered_extent`.

The registered representation provides a downstream consumer with:

-   the Artifact color regions;
-   the vector product associated with each region;
-   the stable Artifact color identity associated with each region;
-   the Artifact RGB representation associated with each region;
-   the Artwork envelope;
-   the common `registered_extent`.

The envelope represents the outer occupied region of the Artwork in the common registered coordinate system.

A consuming model may use the envelope to fit or otherwise place the Artwork within its own registered geometry without independently determining the bounds of individual color layers.

The `registered_extent` defines the common registered coordinate system. The envelope defines the occupied region within that coordinate system.

All transformations that preserve Artwork registration must be applied consistently to the envelope and every registered color layer.

Registered Artwork has no physical manufacturing size or physical Z semantics.

The vector manifest preserves the Artifact color information required by downstream consumers.

Registered Artwork does not carry the physical printer assignment of a standalone Artwork realization.

A downstream consumer receives Artifact-color identity and geometry and is responsible for preserving that logical identity until the physical printer-assignment boundary belonging to the consuming manufacturing model.

Color analysis may use the persistent Artifact color information to calculate printer, library, and catalog assignments without requiring standalone extrusion or packaging.

## Extrude

Extrusion is the physical dimensionalization boundary for standalone Artwork.

Extrusion introduces:

``` text
artwork_size artwork_raise
```

`artwork_size` defines the maximum physical X/Y extent of the occupied Artwork envelope.

If the registered Artwork envelope has width `w` and height `h`, extrusion uniformly scales the registered Artwork so that:

``` text
max(physical envelope width, physical envelope height) = artwork_size
```

while preserving the envelope's aspect ratio.

The `registered_extent` remains the common dimensionless coordinate system.

It does not itself determine the physical size of standalone Artwork.

One common affine X/Y transformation is applied to the registered Artwork.

That transformation:

-   uniformly scales the Artwork according to its occupied envelope;
-   centers the dimensionalized occupied envelope for standalone

Artwork; and

-   is applied identically to the envelope and every registered color

layer.

Individual color layers are not independently fitted, scaled, translated, or centered.

Artwork registration is therefore preserved even when the occupied envelope is non-square or offset within the common registered coordinate system.

Each color layer is extruded to a physical height of:

``` text
artwork_raise
```

The common Z placement of the Artwork proper may be translated by participating standalone Artwork Features. Feature-specific Z semantics are defined exclusively by the applicable Feature subsection.

Extrusion produces independently printable physical geometry described by an extrusion manifest.

Each ordinary Artwork component preserves the Artifact-color identity of the registered Artwork region from which it was produced.

Extrusion does not resolve that Artifact color to a physical printer color.

Standalone Artwork Features likewise preserve the logical Artifact-color attachment required for later color resolution when their color is inherited from Artwork.

Extrusion therefore establishes physical geometry but not final physical printer assignment.

## Package

Packaging combines the dimensionalized Artwork components and any participating standalone Artwork Feature components into:

``` text
artifact.3mf
```

The final standalone Artwork artifact is a multicomponent 3MF.

Packaging is the physical printer-assignment boundary for standalone Artwork.

For ordinary Artwork components, packaging resolves the Artifact colors preserved by extrusion against the effective `printer_colors`.

The resulting one-to-one printer assignment determines the physical semantic color and physical RGB representation of each packaged Artwork component.

Participating standalone Artwork Features may either:

-   inherit the physical printer color assigned to the Artifact color to which the Feature is logically attached; or
-   use an explicitly configured Feature color when the applicable Feature semantics define such an override.

Packaging preserves independently printable component identity while applying these resolved physical color assignments.

Changes to physical printer-color assignment therefore require packaging to be reconsidered but do not, by themselves, change registered Artwork geometry or standalone extrusion geometry.


## SVG Manufacturing Products

ARTWORK publishes self-contained SVG Products independently of extrusion,
packaging and printer-color assignment. The following names describe the
operator-facing Products for the corresponding Realizations; logical Product
identity and Stage-owned paths remain governed by the architecture.

| Variant | SVG Product | 3MF Product |
|---|---|---|
| `artwork.raster` | `artwork-raster.svg` | Inapplicable |
| `artwork.vector` | `artwork-vector.svg` | Where existing vector physical manufacturing is applicable |
| `artwork.charm` | `artwork-charm.svg` | `artwork-charm.3mf` |
| `artwork.earrings` | `artwork-earring.svg` | `artwork-earring.3mf` |

Raster and vector Variants select `raster + none` and `vector + auto`,
respectively. Existing charm and earrings Variant identities and physical
configuration remain unchanged. Product selection, not a format-specific
Variant name, determines the required execution. Existing default vector
manufacturing remains available. Publication names must not replace logical
Product references or cause collisions between Realizations.

Canonical raster and vector SVGs contain only the registered Artwork, with
its intrinsic proportions, coordinate registration and transparency. They
contain no added base, ridge, fill, label, perimeter or attachment geometry.
Internal envelope metadata is retained where required, not rendered as a
manufacturing element. Canonical SVGs use `artwork_svg_size` (default 100 mm) for the longest
physical presentation dimension, preserving the registered viewBox and
intrinsic aspect ratio. This parameter does not control SHAPE fitting or
standalone charm and earring physical geometry.

Raster SVG embeds the registered PNG without resampling or tracing. Under
`none`, PNG input is preserved and JPEG is decoded to PNG; under
`remove-background`, the processed PNG is embedded as specified above. Vector SVG assembles
the registered color layers in their common coordinate system, preserving
Artifact-color identities and RGB values. The existing manifest, envelope and
color-layer Products remain available for consumers requiring them. Neither
SVG requires external images, unresolved fonts or printer-color assignment.
Explicit color reduction must not silently change another Realization's
canonical geometry.

Charm and earring SVGs derive from registered vector Artwork and reuse the
applicable standalone physical geometry and attachment policies, including
physical X/Y dimensions and distinguishable manufacturing contours. They do
not reconstruct geometry from STL or require physical Z dimensionalization.
Existing 3MF geometry, component partitioning and packaging color policy are
unchanged. SVG and 3MF may be consumed by compatible external manufacturing
applications; no machine settings or native project generation are implied.

## Reuse

Registered Artwork may be consumed by another Realization, including a Realization belonging to another Model or Artifact, without requiring standalone Artwork extrusion or packaging.

Each Artwork Realization owns its registered Products independently. Different Artwork Realizations may interpret the same Artifact source using different effective representations and processing strategies.

A consuming Realization selects its producer through the generic Product dependency binding mechanism defined in `ARCHITECTURE.md`. Artwork does not determine which producer Realization a consumer selects.

The selected producer Realization identifies the requested Artwork configuration. Its registered Product identifies the representation actually produced.

A consumer must receive a Product compatible with its required representation. An incompatible Product must be rejected rather than silently converted or substituted.

The established registered vector Products remain unchanged in contract and continue to support existing consumers and standalone 3MF manufacturing.

Source-preserving and raster-preserving Products retain their original or normalized image content, representation identity, dimensions, and applicable transparency information. They do not acquire Artifact-color separation or physical printer-color assignment merely through registration.

A consuming Model is responsible for the physical size, placement, and manufacturing interpretation of the selected registered Artwork.

The consuming Model must not independently repeat processing already completed by the selected Artwork Realization.

Registered Products may be reused without executing their producing Stages again. Products belonging to different Artwork Realizations retain independent ownership, completion state, and freshness.

Changes to a Realization's effective representation or processing configuration must participate in Product freshness determination so that incompatible or obsolete Products are not silently reused.

Standalone Artwork extrusion and packaging are required only when manufacturing a standalone Artwork Product that uses those capabilities.

For the existing vector workflow, registered Artwork retains its common envelope, color-layer registration, Artifact-color identities, and dimensionless coordinate system. The consuming Model preserves these relationships and resolves physical printer assignments at its own appropriate manufacturing boundary.

## Features

Features are optional capabilities of the Artwork model.

An Artwork realization may participate in zero or more Features according to the effective parameter values defined by each Feature.

Features are distinct from intrinsic Artwork properties. Registered vector Artwork has an envelope; `artwork_envelope_mode` controls its derivation. Raster Artwork retains its registered image extent without requiring vector envelope derivation. Neither canonical SVG renders an added envelope outline.

Each Feature subsection is the authoritative semantic definition of that Feature. Feature-specific parameters, participation conditions, validation, geometry, physical dimensions, color and material behavior, interactions with other Features, and product participation are defined within that Feature subsection.

Feature-specific semantics are not duplicated in unrelated model sections. A stage may operate on participating Features without owning their semantics.

Features described here apply when Artwork is physically dimensionalized as standalone Artwork unless the Feature explicitly states otherwise.

Registered Artwork remains reusable, dimensionless Artwork geometry and does not acquire standalone physical Feature geometry merely because another model consumes it.

### Base

The Base Feature provides optional structural geometry beneath standalone Artwork.

#### Parameters

The Base Feature defines:

``` text
artwork_base_raise artwork_base_color
```

`artwork_base_raise` controls Base participation and physical height.

`artwork_base_color` controls the physical semantic color of the Base and may be explicitly configured or derived as described below.

#### Participation

The Base participates when:

``` text
artwork_base_raise > 0
```

An effective `artwork_base_raise` of zero means that no Artwork Base participates.

A negative `artwork_base_raise` is invalid.

The Base is a standalone Artwork Feature. It is not part of registered Artwork supplied to another model.

When registered Artwork is consumed by Shape, Shape owns any supporting base used by the Shape realization. The Artwork Base Feature is not incorporated into the consumed registered Artwork.

#### Geometry

The Base conforms in X/Y to the dimensionalized Artwork envelope.

The Base does not enlarge or shrink the size-controlled Artwork envelope. Its planar occupied region is the Artwork envelope after the common standalone Artwork dimensional transformation has been applied.

#### Z Placement

When the Base participates, it occupies:

``` text
Z = 0 .. artwork_base_raise
```

and the Artwork proper rests on top of the Base.

The dimensionalized Artwork color components therefore occupy:

``` text
Z = artwork_base_raise .. artwork_base_raise + artwork_raise
```

When the Base does not participate, the Artwork color components retain their ordinary standalone placement:

``` text
Z = 0 .. artwork_raise
```

#### Color

The Base is logically attached to an Artifact color during standalone extrusion.

When `artwork_base_color` is explicitly configured, that value is the authoritative physical semantic color override for the Base during packaging.

When `artwork_base_color` is not explicitly configured, the Base inherits the physical printer color assigned during packaging to the Artifact color to which the Base is logically attached.

The extrusion product therefore preserves the Base's logical Artifact-color attachment rather than resolving a physical printer color.

Packaging resolves the final Base physical color.

#### Product Participation

The Base participates only in standalone physical dimensionalization and packaging when enabled.

It is not part of registered raster or vector Artwork and is not required by a consumer of registered Artwork.

### Outer Ridge

The Outer Ridge Feature provides an optional physical perimeter around standalone Artwork.

The Outer Ridge follows the Artwork envelope and participates in the physical dimensionalization of standalone Artwork.

#### Parameters

The Outer Ridge Feature defines:

``` text
artwork_outer_ridge_width artwork_outer_ridge_raise artwork_outer_ridge_color
```

`artwork_outer_ridge_width` controls Outer Ridge participation and the physical width of the ridge around the Artwork perimeter.

`artwork_outer_ridge_raise` controls the physical Z height of the Outer Ridge.

`artwork_outer_ridge_color` controls the physical semantic color of the Outer Ridge and may be explicitly configured or derived as described below.

#### Participation

`artwork_outer_ridge_width` alone determines whether the Outer Ridge participates.

An effective value of:

``` text
artwork_outer_ridge_width = 0
```

means that no Outer Ridge participates.

A positive `artwork_outer_ridge_width` causes the Outer Ridge to participate.

A negative `artwork_outer_ridge_width` is invalid.

Outer Ridge participation does not require Base or Loop participation.

The Outer Ridge is a standalone Artwork Feature. It is not part of registered Artwork supplied to another model.

#### Geometry

The Outer Ridge follows the perimeter of the dimensionalized Artwork envelope.

`artwork_size` continues to define the maximum physical X/Y extent of the standalone Artwork including the Outer Ridge.

When the Outer Ridge participates, a perimeter having physical width:

``` text
artwork_outer_ridge_width
```

is reserved within that size-controlled extent.

The registered Artwork is uniformly scaled in X/Y so that its dimensionalized envelope fits within the region remaining inside the reserved Outer Ridge perimeter.

The Artwork envelope is not geometrically inset, clipped, or independently reshaped to produce the reduced Artwork region.

Instead, one common uniform scaling transformation is applied to the registered Artwork envelope and every registered Artwork color layer. The aspect ratio of the registered Artwork and registration among all Artwork components are therefore preserved.

The outer boundary of the Outer Ridge is the Artwork envelope dimensionalized at the full `artwork_size`. The inner boundary corresponds to the same Artwork envelope after the uniform scaling applied to the Artwork proper.

The Outer Ridge occupies the region between those two corresponding envelope boundaries.

The resulting relationship is:

``` text
maximum outer extent including Outer Ridge = artwork_size maximum Artwork extent inside Outer Ridge = artwork_size - 2 * artwork_outer_ridge_width
```

where the maximum extent refers to the size-controlling X or Y dimension of the Artwork envelope.

The same uniform scale factor is applied to both X and Y. The non-size-controlling dimension is therefore determined by the original Artwork aspect ratio rather than independently reduced by `2 * artwork_outer_ridge_width`.

The Outer Ridge does not increase the size-controlled physical extent of the standalone Artwork. This differs from attachment geometry such as the Loop, which may extend beyond that extent.

#### Raise

`artwork_outer_ridge_raise` defines the physical Z height of the Outer Ridge.

When `artwork_outer_ridge_raise` is not explicitly configured, it is derived from:

``` text
artwork_raise
```

so that the ordinary Outer Ridge has the same physical height as the Artwork proper.

An explicitly configured `artwork_outer_ridge_raise` may override that derived value.

The Outer Ridge begins at the same supporting Z plane as the Artwork proper.

The Outer Ridge does not rest on top of the Artwork proper.

`artwork_outer_ridge_raise` is the complete height of the Outer Ridge measured from their common supporting plane rather than an additional height above `artwork_raise`.

When no Base participates:

``` text
Artwork:

Z = 0 .. artwork_raise Outer Ridge:

Z = 0 .. artwork_outer_ridge_raise
```

When the Base Feature participates, the Base translates the common supporting plane of both the Artwork proper and Outer Ridge upward by `artwork_base_raise`.

Their resulting physical placements are:

``` text
Artwork:

Z = artwork_base_raise .. artwork_base_raise + artwork_raise Outer Ridge:

Z = artwork_base_raise .. artwork_base_raise + artwork_outer_ridge_raise
```

#### Color

The Outer Ridge is logically attached to an Artifact color during standalone extrusion.

When `artwork_outer_ridge_color` is explicitly configured, that value is the authoritative physical semantic color override for the Outer Ridge during packaging.

When `artwork_outer_ridge_color` is not explicitly configured, the Outer Ridge inherits the physical printer color assigned during packaging to its attached Artifact color.

The extrusion product preserves the logical Artifact-color attachment rather than resolving a physical printer color.

Packaging resolves the final Outer Ridge physical color.

#### Interaction With Loop

Outer Ridge and Loop are independent optional Features.

When both participate, the Loop attaches to the outer perimeter of the size-controlled Artwork object after Outer Ridge geometry has been applied.

Loop and Outer Ridge preserve their respective logical Artifact-color attachments through extrusion.

Their final physical colors are independently resolved during packaging according to their explicit Feature overrides, when present, and otherwise their attached Artifact-color printer assignments.

Loop participation does not require Outer Ridge participation, and Outer Ridge participation does not require Loop participation.

#### Interaction With Base

Outer Ridge and Base are independent optional Features.

When both participate, the Outer Ridge and Artwork proper rest on top of the Base and share the same supporting Z plane.

Base participation translates the Outer Ridge and Artwork proper equally in Z.

It does not change `artwork_outer_ridge_raise`.

An explicitly configured `artwork_base_color` remains authoritative.

Any Base color derived through the resolved Loop color retains the color relationships defined by the participating Features without requiring the Base to independently resolve Outer Ridge color.

Outer Ridge participation does not require Base participation.

#### Product Participation

The Outer Ridge participates only in standalone physical dimensionalization and packaging when enabled.

A participating Outer Ridge is produced as independently printable physical geometry while preserving the logical Artifact-color attachment required for packaging-time physical color resolution.

When `artwork_outer_ridge_width` is zero, no Outer Ridge physical component is produced.

A participating Outer Ridge must leave a positive physical extent for the Artwork proper. Therefore:

``` text
2 * artwork_outer_ridge_width < artwork_size
```

must hold whenever artwork_outer_ridge_width is positive.

A value for which:

``` text
2 * artwork_outer_ridge_width >= artwork_size
```

is invalid.

The Outer Ridge is not added to prepared, raster, or vector registered Artwork.

A consumer of registered Artwork does not receive Outer Ridge geometry and does not require standalone Outer Ridge dimensionalization.

When registered Artwork is consumed by another model, that consuming model remains responsible for any perimeter, ridge, border, or other supporting physical geometry belonging to its own realization.

### Hole

The Hole Feature provides an optional circular through-hole in standalone Artwork.

The Hole is subtractive geometry. It removes material from the standalone Artwork object rather than producing an independently printable physical component.

#### Parameters

The Hole Feature defines:

``` text
artwork_hole_diameter artwork_hole_position artwork_hole_edge_distance
```

`artwork_hole_diameter` controls Hole participation and the physical diameter of the circular opening.

`artwork_hole_position` selects the cardinal position of the Hole.

`artwork_hole_edge_distance` defines the physical material distance between the nearest edge of the Hole and the outer boundary of the finished size-controlled Artwork object along the selected cardinal axis.

#### Participation

`artwork_hole_diameter` alone determines whether the Hole participates.

An effective value of:

``` text
artwork_hole_diameter = 0
```

means that no Hole participates.

A positive `artwork_hole_diameter` causes the Hole to participate.

A negative `artwork_hole_diameter` is invalid.

Hole participation does not require Base, Outer Ridge, or Loop participation.

The Hole is a standalone Artwork Feature. It is not part of registered Artwork supplied to another model.

#### Position

`artwork_hole_position` selects one of four cardinal positions measured from the top of the Artwork:

``` text
0     top 90     right 180     bottom -90     left
```

The Artwork origin is the center used by standalone Artwork dimensionalization.

Each position defines a cardinal axis through `(0, 0)`:

``` text
0 +Y | | -90  -X ------+------ +X  90 | | -Y 180
```

The Hole center lies on the selected cardinal axis.

#### Geometry

The Hole is circular in the X/Y plane.

Let:

``` text
r_hole = artwork_hole_diameter / 2 d_edge = artwork_hole_edge_distance
```

For the selected `artwork_hole_position`, Artwork determines the point at which the selected outward cardinal ray from `(0, 0)` intersects the outer boundary of the finished size-controlled Artwork object.

The Hole center is placed:

``` text
r_hole + d_edge
```

inward from that boundary point along the same cardinal axis.

The nearest edge of the Hole is therefore exactly:

``` text
artwork_hole_edge_distance
```

from the applicable outer boundary along the selected cardinal axis.

The Hole is contained within the size-controlled Artwork extent. Hole participation does not increase that extent and does not cause the Artwork proper to be scaled larger or smaller.

#### Minimum Remaining Material

A participating Hole must leave at least:

``` text
0.4 mm
```

of material between the nearest Hole edge and the applicable outer boundary.

Therefore, whenever the Hole participates:

``` text
artwork_hole_edge_distance >= 0.4 mm
```

must hold.

Values less than `0.4 mm` are invalid for a participating Hole.

Hole-specific placement requirements do not apply when `artwork_hole_diameter` is zero.

#### Subtractive Geometry

The Hole removes material throughout the complete Z extent of every participating standalone Artwork physical component occupying the Hole's X/Y region.

The same circular X/Y opening is therefore subtracted from all intersecting physical geometry.

The resulting opening passes completely through the standalone manufactured Artwork object.

The Hole does not define its own Z height or raise. Its Z extent is determined by the physical components from which material is removed.

#### Color

The Hole has no physical semantic color.

Because the Hole represents removed material rather than manufactured material, it does not participate in Artwork color assignment, attachment-color selection, or Feature color derivation.

The Hole does not produce an independently printable color component.

#### Interaction With Base

Hole and Base are independent optional Features.

When both participate, the Hole removes material from the Base wherever the Hole's X/Y region intersects the Base.

The same Hole remains registered through the Base and Artwork proper so that Base participation does not interrupt the through-hole.

Base participation and the resulting Z translation of the Artwork proper do not change the Hole's X/Y center or diameter.

Hole participation does not affect Base color.

#### Interaction With Outer Ridge

Hole and Outer Ridge are independent optional Features.

When no Outer Ridge participates, the boundary used for Hole placement is the outer boundary of the dimensionalized Artwork envelope.

When the Outer Ridge participates, the boundary used for Hole placement is the outer boundary of the Outer Ridge.

Because the Outer Ridge remains within the size-controlled Artwork extent, Hole placement continues to be measured from the outer boundary of that same size-controlled object.

The nearest Hole edge remains exactly:

``` text
artwork_hole_edge_distance
```

from that outer boundary.

When the Hole's X/Y region intersects Outer Ridge material, the Hole removes that material throughout the complete Z extent of the intersecting Outer Ridge.

Outer Ridge participation does not otherwise change the Hole's diameter or cardinal-axis placement.

Hole participation does not affect Outer Ridge color.

#### Interaction With Loop

Hole and Loop are independent optional Features.

`artwork_hole_position` and `loop_position` are independent configuration parameters.

Loop participation does not change the size-controlled outer boundary used for Hole placement.

In particular, Loop attachment geometry outside the size-controlled Artwork extent does not become the boundary from which `artwork_hole_edge_distance` is measured.

Hole participation does not change Loop geometry, attachment placement, or color derivation.

The Hole does not participate in Loop attachment-color selection.

#### Product Participation

The Hole participates only in standalone physical dimensionalization and packaging when enabled.

A participating Hole is represented by the removal of material from intersecting standalone Artwork physical components. It does not produce an independent physical product or independently printable component.

The Hole is not added to prepared, raster, or vector registered Artwork.

A consumer of registered Artwork does not receive Hole geometry and does not require standalone Hole dimensionalization.

When registered Artwork is consumed by another model, that consuming model remains responsible for any hole, opening, cutout, or other subtractive physical geometry belonging to its own realization.

### Loop

The Loop Feature provides an optional annular attachment for standalone Artwork, including hanging applications such as charms and earrings.

#### Parameters

The Loop Feature defines:

``` text
loop_inner_diameter loop_width loop_position loop_raise loop_color
```

The loop outer diameter is derived geometry rather than an independent configuration parameter:

``` text
loop_outer_diameter = loop_inner_diameter + 2 * loop_width
```

#### Participation

`loop_inner_diameter` alone determines whether the Loop participates.

An effective value of:

``` text
loop_inner_diameter = 0
```

means that no Loop participates.

A participating Loop requires:

``` text
loop_inner_diameter >= 0.5 mm
```

Values greater than zero but less than `0.5 mm` are invalid. Negative values are invalid.

When the Loop participates, `loop_width` must be greater than zero.

#### Position

`loop_position` selects one of four cardinal attachment positions measured from the top of the Artwork:

``` text
0     top 90     right 180     bottom -90     left
```

The Artwork origin is the center used by standalone Artwork dimensionalization.

Each position defines a cardinal axis through `(0, 0)`:

``` text
0 +Y | | -90  -X ------+------ +X  90 | | -Y 180
```

The Loop center lies on the selected cardinal axis.

#### Attachment Geometry

For the selected `loop_position`, Artwork determines the point at which the selected outward cardinal ray from `(0, 0)` intersects the outer edge of the dimensionalized Artwork envelope.

Let:

``` text
r_inner = loop_inner_diameter / 2 r_outer = r_inner + loop_width
```

The Loop center is placed `r_inner` farther outward from that Artwork-boundary point along the same cardinal axis.

The inward-facing point of the Loop's inner circle therefore coincides with the Artwork boundary on the selected axis.

The annular material extends inward from that boundary by exactly `loop_width`, producing `loop_width` of radial overlap between the Loop and Artwork at the attachment location.

For a top Loop, the Loop center and the topmost point of the inner opening lie on `x = 0`. This provides a geometrically centered suspension point relative to the Artwork origin. The same rule is rotated to the other supported cardinal positions.

This geometric rule does not assert that an asymmetric Artwork object will have its physical center of mass at the Artwork origin.

#### Physical Extent

`artwork_size` continues to control the maximum physical X/Y extent of the Artwork envelope itself.

The Loop is attachment geometry outside that size-controlled envelope. A participating Loop therefore increases the overall physical extent of the standalone manufactured object rather than causing the Artwork proper to be scaled smaller.

#### Raise

`loop_raise` defines the physical Z height of the Loop.

When `loop_raise` is not explicitly configured, it is derived from:

``` text
artwork_raise
```

so that the ordinary Loop has the same physical height as the Artwork proper.

An explicitly configured `loop_raise` may override that derived value.

The Loop begins at the same supporting Z plane as the Artwork proper.

When the Base Feature participates, the Loop rests on top of the Base with the Artwork proper. When the Base does not participate, the Loop begins at `Z = 0`.

#### Artifact-Color Attachment

Artwork defines a deterministic Artifact-color attachment operation for a cardinal position.

At the selected attachment position, Artwork identifies the Artifact color at the cardinal-axis attachment point. If that exact boundary point is color-ambiguous, Artwork selects the nearest occupied Artifact color immediately inward from the attachment point along the same cardinal axis.

The result is the Artifact color to which attachment geometry is logically attached.

This operation establishes logical Artifact-color identity. It does not resolve that Artifact color to a physical printer color.

The logical attachment is preserved through extrusion so that packaging can apply the physical printer assignment associated with the attached Artifact color.

#### Color

When `loop_color` is explicitly configured, that value is the authoritative physical semantic color override for the Loop during packaging.

When `loop_color` is not explicitly configured, the Loop inherits the physical printer color assigned during packaging to the Artifact color to which the Loop is logically attached.

Extrusion therefore does not resolve the Loop to a physical printer color. It preserves the Loop's logical Artifact-color attachment.

Packaging resolves the final Loop physical color.

#### Interaction With Base

Base and Loop are independent optional Features.

When both participate:

-   the Loop and Artwork proper rest on top of the Base;
-   the Base preserves its own logical Artifact-color attachment;
-   the Loop preserves its own logical Artifact-color attachment;
-   explicit Base and Loop physical-color overrides remain independent.

Their final physical colors are resolved during packaging.

Loop participation does not itself require Base participation.

#### Product Participation

The Loop participates only in standalone physical dimensionalization and packaging when enabled.

It is not part of registered raster or vector Artwork and is not required by a consumer of registered Artwork.


## Stages

Artwork supports three representation-specific execution paths:

```text
materialized source
        |
        +---- source + none
        |          |
        |          v
        |        source
        |          |
        |          v
        |    registered source Product
        |
        +---- raster + none / remove-background
        |          |
        |          v
        |     raster_source
        |          |
        |          v
        |    registered PNG Product
        |
        +---- vector + auto
                   |
                   v
                prepare
                   |
             +-----+-----+
             |           |
             v           |
           raster        |
             |           |
             +-----+-----+
                   |
                   v
                 vector
                   |
             +-----+-----+
             |           |
             v           v
          consumer     extrude
                         |
                         v
                       package
                         |
                         v
                        3MF
```

The established vector manufacturing Stages retain their identities:

```text
10 prepare
20 raster
30 vector
40 extrude
50 package
```

The independent `source`, `raster_source` and `hybrid_source` Stages register reusable Products without executing the vector manufacturing pipeline.

The `source` Stage preserves PNG and SVG content unchanged. JPEG input is normalized to a PNG Product while the original materialized JPEG remains unchanged.

The `raster_source` Stage registers preserved or background-processed PNG content according to the selected raster processing strategy, without vector tracing or Artifact-color discovery.

The `hybrid_source` Stage registers the bounded mixed SVG page as a single canonical SVG Product, without Prepare, Raster, Vector, Extrude or Package.

For `vector + auto`, PNG, JPEG and supported SVG-wrapped PNG sources follow the existing raster tracing workflow. Native vector SVG sources follow native vector interpretation through Prepare and Vector without raster retracing.

Registered vector Products remain available to consuming Models without standalone extrusion or packaging.

The dependency planner determines the minimum required Stage closure for the requested Product. Realization names do not determine processing algorithms.

The vector manufacturing path retains the established Artifact-color lifecycle:

```text
prepare
    discover Artifact colors
        |
        v
raster
    registered Artifact-color raster geometry
        |
        v
vector
    registered Artifact-color vector geometry
        |
        v
extrude
    physical geometry retaining Artifact-color identity
        |
        v
package
    physical printer-color assignment and final 3MF
```

`printer_colors` is material to standalone packaging, not to registered raster, registered vector, or extrusion geometry.

Feature physical-color overrides such as `loop_color`, `artwork_base_color`, and `artwork_outer_ridge_color` are likewise packaging concerns. Feature geometry produced during extrusion retains the logical Artifact-color attachment required to apply inherited physical color during packaging.

The principal existing declared Products include:

```text
source/artifact
source/metadata

raster_source/artifact
raster_source/metadata

prepare/trace.svg
prepare/envelope.svg

raster/products.json
vector/products.json
extrude/products.json

package/artifact.3mf
```

The SVG manufacturing Products defined above are additional registered outputs of the appropriate representation or planar physical geometry path. Their precise Stage ownership follows the dependency contract; no new extrusion prerequisite is introduced.

Source-preserving and raster-preserving metadata records the selected representation, processing strategy, source provenance, and applicable format and image information.

Product paths are local to their producing Stages. Each Realization independently owns its registered Products and completion state.

Effective configuration and source changes participate in Product fingerprinting and invalidation. Unchanged Products may be reused without re-executing their producing Stages.

Artifact-color analysis and alternative physical color assignment consume persistent Artwork color information. They do not introduce additional Artwork manufacturing Stages.


## Dynamic Products

Raster, vector, and extrusion stages may produce a variable number of color-specific products.

The number of color-specific products is determined by the prepared Artifact color regions rather than by the total number of physical colors available in the printer, library, or catalog.

Dynamic raster, vector, and extrusion product identity is based on Artifact colors rather than the physical printer colors later assigned during packaging.

These dynamic products are described by the declared stage manifest.

Consumers use the manifest to discover dynamic products rather than scanning stage directories.

Dynamic-product paths recorded by a manifest are relative to that manifest's stage-local product location.

## Model Invariants

The following are model-wide invariants. Feature-specific invariants are defined only within the applicable Feature subsection and are not repeated here.

A conforming Artwork implementation satisfies the following:

1. Artwork consumes one materialized PNG, JPEG, or SVG source. The Artifact preserves the original source bytes and format under its canonical filename, independently of registered Artwork Products.
2.  Prepared Artwork is limited to its derived Artwork envelope.
3.  Artwork envelope derivation is controlled by `artwork_envelope_mode`.
4.  `artwork_envelope_mode` defaults to `shrink-wrap`.
5.  `alpha` envelope derivation determines meaningful source foreground from source alpha.
6.  `shrink-wrap` envelope derivation produces a conservative outer envelope by distinguishing exterior background from enclosed Artwork.
7.  Shrink-wrap does not exclude an enclosed Artwork region solely because its color also occurs in the exterior background.
8. For PNG sources, the effective Artifact color count determines whether preparation uses single-color or multicolor tracing. SVG color regions are derived from supported authored colors independently of `artifact_color_count`.
9. Automatic discovery of meaningful source foreground colors is the default for PNG sources when `artifact_color_count` is not explicitly configured. Discovery is independent of physical printer-color availability.
10. An explicitly configured positive integer `artifact_color_count` overrides the automatically discovered PNG tracing count. Preparation logs automatic or matching explicit selection at INFO level, mismatching explicit selection at WARNING level, and unresolved discovery ambiguity at WARNING level. An override does not authorize silent loss, merging, or invention of authored colors.
11. Artwork does not create additional Artifact colors merely to use all available printer colors.
12. Preparation preserves source color information within the Artwork envelope.
13. Preparation does not quantize source Artwork to printer, library, or catalog filament RGB values.
14. PNG multicolor tracing assigns RGB representations to traced color regions; SVG interpretation derives RGB representations from authored color regions.
15. The RGB representations and stable identities of the color regions discovered during preparation form `artifact_colors`. The number of discovered Artifact colors determines the number of registered color regions and the physical colors required for one-to-one assignment.
16. Artifact colors are derived product information and are not required to correspond exactly to any physical catalog color.
17. Physical filament availability does not determine the RGB values assigned to Artifact colors.
18. The prepared color regions collectively represent the Artwork within its envelope.
19. `printer_assignments` map Artifact colors one-to-one to distinct selected `printer_colors`.
20. `library_assignments` map Artifact colors one-to-one to distinct selected `library_colors`.
21. `catalog_assignments` map Artifact colors one-to-one to distinct selected physical catalog colors.
22. Each physical color assignment preserves the Artifact color identity, Artifact RGB representation, selected physical semantic identity, selected physical RGB representation, and perceptual distance.
23. Physical color assignment uses the shared generic perceptual color-distance semantics.
24. Each assignment scope minimizes aggregate perceptual distance across the complete set of Artifact colors.
25. Aggregate assignment distance is the sum of the individual perceptual distances in that assignment.
26. Different Artifact colors receive distinct physical color identities within one assignment scope.
27. Assignment is deterministic for the same ordered Artifact colors and ordered candidate colors.
28. Printer, library, and catalog assignments are independent.
29. `printer_assignments` establish the physical semantic color identities used when packaging the current standalone Artwork manufacturing realization.
30. When more printer colors are available than Artifact colors, unused printer colors remain unused.
31. Execution requiring printer assignment requires enough distinct `printer_colors` to assign every Artifact color.
32. Library and catalog assignments are diagnostic and do not automatically modify printer, library, catalog, or Artifact configuration.
33. Physical catalog-wide assignment excludes catalog entries explicitly identified as synthetic test colors.
34. Raster color layers use one common registered coordinate system.
35. Raster color regions are mutually exclusive.
36. Registered raster color regions collectively cover retained Artwork within the registered Artwork envelope.
37. Every retained Artwork location belongs to exactly one registered raster color region.
38. Raster island cleanup is defined in raster pixel space rather than physical space.
39. Raster island cleanup does not create unassigned retained Artwork merely by removing an insignificant color island.
40. Raster processing is independent of physical `artwork_size`.
41. Registered vector color layers use one common coordinate system regardless of source format.
42. Vector processing is independent of physical `artwork_size`.
43. The vector manifest records the common `registered_extent`.
44. The Artwork envelope uses the same registered coordinate system as the vector color layers.
45. The Artwork envelope represents the outer occupied region of registered Artwork.
46. The `registered_extent` defines the common registered coordinate system; the envelope defines the occupied region within that coordinate system.
47. All registration-preserving transformations are applied consistently to the Artwork envelope and every registered color layer.
48. A consumer may determine Artwork containment from the registered envelope without independently determining the bounds of individual color layers.
49. Registered vector Artwork has no predetermined physical manufacturing size.
50. Artifact color-region identity and Artifact RGB representation are preserved through registered raster and vector products without requiring physical printer-color assignment.
51. Registered vector Artwork is a reusable intermediate product.
52. Standalone physical dimensionalization begins at extrusion.
53. Standalone extrusion uniformly scales the occupied Artwork envelope so that its maximum physical X/Y extent equals `artwork_size`, while applying the same registration-preserving transformation to the envelope and every registered color layer.
54. All color layers receive the same dimensional transformation and remain registered.
55. Standalone extrusion uses `artwork_raise` as the physical Z height.
56. Standalone extrusion preserves Artifact-color identity for ordinary Artwork components and logical Artifact-color attachment for participating Feature components without resolving their final physical printer colors.
57. Standalone packaging is the physical printer-assignment boundary for Artwork and produces a multicomponent printable 3MF.
58. Standalone packaging resolves ordinary Artifact-color components against `printer_colors` and applies explicit or inherited physical colors to participating Feature components.
59. Artwork does not intrinsically provide an underlying structural base. An optional base may be provided by an Artwork Feature.
60. Artwork does not define a fill color for geometry outside the Artwork envelope.
61. Geometry belonging to a consuming model outside the registered Artwork envelope is the responsibility of that consuming model.
62. Another model can consume registered vector Artwork without requiring standalone Artwork extrusion or packaging.
63. Artifact color analysis operates on persistent Artwork color information without requiring standalone Artwork extrusion or packaging.
64. Individual assignment distances describe the quality of physical reproduction of individual Artifact colors.
65. Aggregate assignment distance describes the quality of a complete physical color assignment.
66. Color analysis and alternative assignments do not modify persistent Artwork manufacturing products.
67. Changing `printer_colors` without changing effective upstream Artifact-color configuration does not change registered raster, registered vector, or standalone extrusion geometry.
68. Registered Artwork supplied to another model carries Artifact-color identity rather than the standalone Artwork realization's physical printer assignment.
69. A consuming model is responsible for resolving physical printer assignment at the packaging boundary of its own manufactured artifact.
70. An Artwork Feature without an explicit physical-color override inherits the packaged physical printer color of its logically attached Artifact color.
71. An explicit Feature physical-color override takes precedence over inherited Artifact-color printer assignment.
72. `artwork_representation` defines the required output representation independently of the source format.
73. `artwork_processing` defines the processing strategy independently of the Artwork Realization name.
74. Supported initial representations are `source`, `vector`, and `raster`.
75. Supported processing strategies are `none`, `auto`, and
    `remove-background`, subject to the supported representation and
    processing combinations defined above.
76. The existing registered vector workflow remains the default until explicitly migrated.
77. Source-preserving Artwork retains PNG and SVG content and format unchanged. JPEG input is normalized to a registered PNG Product without intentional image-processing transformation. The original materialized source is never overwritten.
78. Raster-preserving Artwork produces PNG content without requiring vector tracing or Artifact-color quantization.
79. Unsupported representation and processing combinations fail explicitly.
80. A consuming Realization selects its Artwork producer through generic Product dependency binding and validates the selected Product's representation.
81. Artwork Realizations independently own their registered Products, and changes to effective processing configuration invalidate affected Products.

## Scope

The Artwork model includes:

-   raster source interpretation (including SVG-wrapped PNG) and native SVG vector source interpretation;
-   Artwork-envelope derivation;
-   source-driven multicolor separation;
-   Artifact color measurement;
-   standalone packaging-time printer color assignment;
-   library color assignment;
-   physical-catalog color assignment;
-   individual and aggregate color-distance analysis;
-   registered raster geometry;
-   registered vector geometry;
-   standalone dimensionalization;
-   standalone multicomponent 3MF packaging;
-   reusable registered vector Artwork;
-   optional standalone Artwork Features.
-   preservation of Artifact-color identity through registered geometry and standalone extrusion;
-   logical Artifact-color attachment for standalone Feature geometry;
-   packaging-time Feature color inheritance and explicit Feature color overrides;

Artwork does not define:

-   circles, squares, octagons, or other supporting Shape geometry;

-   supporting shape ridges;

-   labels or text belonging to another object;

-   placement of Artwork within another model;

-   physical sizing of Artwork when consumed by another model;

-   fill color for geometry belonging to a consuming model outside the Artwork envelope;

-   automatic mutation of printer or library color configuration;

-   automatic filament installation or purchasing decisions.

Those responsibilities belong to the consuming model, configuration layer, or explicit user action as appropriate.
