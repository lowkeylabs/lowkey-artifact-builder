# Shape Model Definition

The `shape` model constructs manufacturing geometry from parameterized
two-dimensional geometry, for planar manufacturing or physical realization.

A Shape may optionally incorporate registered Artwork produced by
another artifact.

This document defines the semantic contract of the Shape model.

## Purpose

Shape provides structural geometry for objects such as coasters,
ornaments, plaques, and similar primarily two-dimensional objects.

The initial Shape model supports:

- circle, square, regular polygon, and measured rectangular SVG geometry;
- configurable regular-polygon side count and rotation;
- a physical base;
- raised or full-depth inlaid physical dimensionalization;
- an optional integrated or separately printable outer ridge;
- independently assignable base and outer-ridge colors;
- optional registered Artwork;
- an SVG manufacturing Product supporting vector, raster or hybrid Artwork;
- a printable multicomponent 3MF when the composed geometry is extrudable.

Shape owns the physical dimensions and placement of geometry
incorporated into the Shape.

Shape geometry is represented initially in a registered, nonphysical
coordinate space. Structural Shape geometry and incorporated Artwork
remain registered through composition.

Physical dimensionalization occurs after registered composition.

Shape physical Z dimensionalization is controlled by:

```text
shape_raise_style
```

The supported raise styles are:

```text
raised
inlaid
```

The default is:

```text
raised
```

`raised` preserves the existing Shape dimensionalization in which participating
surface components may extend above the Base according to their applicable
raise parameters.

`inlaid` produces a flat, full-depth component partition. Participating
principal-surface components are dimensionalized from `Z = 0` through
`Z = shape_base_raise`, and their occupied regions are removed from the Base.
The resulting physical components are nonoverlapping and together reconstruct
the intended complete Shape volume.

Raise style is physical-dimensionalization policy. It does not change registered
Structure or Compose geometry, Feature participation, semantic component
identity, or Package color policy.

The assembled physical Shape and its partitioning into independently
printable components are distinct concepts.

Two Shape configurations may therefore describe the same assembled
physical geometry while partitioning that geometry into different
printable components.

## Geometry

Shape supports:

```text
circle
square
polygon
```

Geometry is selected by:

```text
shape_geometry
```

Regular polygon geometry is additionally controlled by:

```text
shape_sides
shape_rotation
```

`shape_sides` specifies the number of sides of a regular polygon.

It must be an integer greater than or equal to:

```text
3
```

The default polygon side count is:

```text
8
```

and therefore describes a regular octagon when:

```text
shape_geometry = "polygon"
```

`shape_sides` does not alter circle or square geometry.

`shape_rotation` specifies the counterclockwise rotation of polygon
geometry in degrees.

The default polygon rotation is:

```text
0 degrees
```

The canonical zero-degree polygon orientation places one vertex on the
positive Y axis.

For a regular polygon having:

```text
n = shape_sides
```

a rotation of:

```text
180 / n
```

degrees places the center of one side on the positive Y axis.

For example, an eight-sided polygon uses:

```text
shape_rotation = 0
```

for a vertex-centered top and:

```text
shape_rotation = 22.5
```

for a side-centered top.

`shape_rotation` may represent an arbitrary angular rotation. It is not
limited to vertex-centered or side-centered orientations.

Rotation changes polygon orientation without changing its proportions or
configured physical size.

`shape_rotation` does not alter circle or square geometry.

The parameter:

```text
shape_size
```

defines the overall physical X/Y extent of the dimensionalized Shape.

Its meaning is:

```text
circle   -> diameter
square   -> side length
polygon  -> maximum width or height of the bounding envelope
```

A dimensionalized Shape with:

```text
shape_size = 100
```

therefore has a maximum X/Y extent of 100 mm regardless of the selected
legacy geometry. Rectangle uses independent dimensions instead.

For circle and square geometry, both the width and height are 100 mm.

For polygon geometry, the polygon is uniformly normalized after rotation
so that its greatest X/Y extent is 100 mm. The other extent may be
smaller depending on the polygon side count and rotation.

`shape_size` defines the complete assembled Shape envelope.

Optional Features do not increase this envelope unless their Feature contracts
explicitly define otherwise.

`shape_size` does not determine the coordinate extent of the registered
structural representation.

### Measured rectangular geometry

Select `shape_geometry = "rectangle"` to produce a rectangular SVG Shape.
Its independent physical `shape_width` and `shape_height` are required,
positive finite millimeter values, with width along X and height along Y.
Their defaults of zero indicate that they are unspecified. Swap them to
change landscape/portrait orientation; polygon `shape_rotation` does not
apply. For rectangles only, `shape_size` is ignored and the maximum of
the two dimensions is the physical scale factor.

`shape_corner_radius` specifies a uniform circular corner radius in
millimeters. Zero produces sharp corners. The radius must be finite,
nonnegative, and no larger than half the smaller dimension. Boolean
values are not physical dimensions.

Structure normalizes X, Y and corner radius uniformly by the maximum
dimension, centers the rectangle at the origin, and persists its rectangle
identity and proportions in the registered SVG without assigning physical
dimensions. Compose restores the exact physical width and height using
the shared scale and produces a correspondingly proportioned SVG viewBox.
Unlike the existing square geometry, rectangle identity is preserved even
when the two rectangular dimensions happen to be equal.

Perimeter, Outer Ridge and Inner Ridge use parallel edge offsets relative
to the same physical scale. Each inward offset decreases the circular
corner radius by the offset, floored at zero. Offsets must leave positive
interior width and height. Registered rounded boundaries retain their
radius in the composition manifest. Border Labels are currently circular
only; attempts to compose them on a rectangle are rejected.

Vector, raster and hybrid Artwork use a common uniformly scaled fit of their
selected rectangular bounds, not the legacy circular fitting rule.
For a rounded rectangle, a conservative centered safe rectangle is
inset on each edge by radius × (1 − 1/√2). A fitted bounding box within
this region cannot extend across a rounded corner. QR uses the same
safe rectangular area. Physical placement offsets and uniform
scale adjustments are applied to the common transform; out-of-bounds
placements are rejected. No stretching or silent cropping is permitted.

Rectangle is SVG-only in this slice. Extrude rejects the new registered
geometry, even for equal-width/equal-height rectangles, rather than
interpreting them as legacy squares.

### Canonical SVG presentation controls

`shape_svg_cut_contour` defaults to true and controls only the presence
of the outside CUT path in the canonical SVG. False omits that path;
the registered Shape boundary remains intact for placement and offsets.
`shape_svg_background_fills` defaults to true. False omits both Border Fill
and Artwork Region Fill paths from the canonical SVG, leaving the stock
surface exposed. This does not change the registered composition or
physical fill policy. Perimeter, ridges, Artwork, labels and QR retain
their independent participation and color rules. Both controls are
Boolean Compose parameters. For decorating a preexisting blank, set both
false; a stock-cutting SVG may explicitly enable the CUT path. The
business-card Variant establishes configurable decoration-only defaults below.

### Business-card Variant and contact fields

`shape.business_card` is a sparse SHAPE Variant, not a new Model. Its default
rectangle is 86.36 × 53.34 mm (advertised 3.4 × 2.1 inch stock), with a
provisional 3 mm circular corner radius. Confirm the actual blank before
manufacture. Width, height, radius, CUT and background presentation remain
ordinary overridable parameters. CUT and background fills default false.
Rectangle remains SVG-only. Swapping dimensions changes orientation.

`shape_field_imported` is a contact snapshot table, and `shape_field` is the
operator-authored table. Resolve both through ordinary configuration scopes,
then overlay authored keys on imported keys. An explicitly empty value
suppresses the imported value for that key. A formatted name may fall back to
its structured name components. Reimport replaces only the selected
Realization's snapshot; it never edits the supplied vCard or authored fields.
The build consumes the stored snapshot, not a live external path. Reimport
when the external contact changes. This keeps contact data deterministic and
within ordinary Compose parameter fingerprinting without an optional file
input contract or external network access.

Field vocabulary:

- Identity: `formatted_name`, `family_name`, `given_name`, `additional_name`,
  `honorific_prefix`, `honorific_suffix`, `preferred_name` (strings).
- Organization: `organization` (array of strings), `title`, `role` (strings).
- Address: `address` (array of seven-string ADR arrays in vCard order: PO box,
  extended address, street, locality, region, postal code, country).
- Telephone: `telephone`, `mobile`, `fax` (arrays of strings).
- Electronic: `email`, `website` (arrays of strings).
- Social: `social` (array of strings).
- Custom: `custom` (array of strings, visible only).
- Logo and Photograph: `logo`, `photograph` (URI strings, metadata only in this
  slice; never dereferenced). Use ordinary Artwork for a placed logo or photo.

The importer accepts one UTF-8 vCard 3.0 or 4.0 (`.vcf` or `.vcard`), including
folded lines, escaped text, grouped properties and repeated phone, email, URL,
address and social values in source order. It imports the first nonempty
escaped NICKNAME list item in source order as the single `preferred_name`.
It does not preserve every vCard
property, TYPE/PREF metadata beyond mobile/fax classification, embedded media,
notes or birthdays; unsupported
legacy encodings and multi-contact files are rejected. The generated QR is a
new deterministic vCard 4.0 contact, not a byte-for-byte reproduction. No
remote URI is fetched. Contact data is persisted in artifact.toml and encoded
in the SVG QR; only import and distribute information intended for the card.

`shape_field_layout = "contact"` enables the reusable rectangular text layout;
`"none"` disables visible fields. The business-card Variant selects contact.
The text blocks have independent registered sidecar identities in the Compose
manifest. The layout uses actual font measurements and outline paths, not
live SVG text. It uniformly fits one ordered column into a corner-safe
interior rectangle, excluding the complete QR footprint and occupied Artwork
bounds, with `shape_field_margin` and `shape_field_gap` in millimeters.
`shape_field_font_family`, `shape_field_font_size`, `shape_field_min_font_size`
and `shape_field_color` control shared typography and logical SVG color.
Sizes are CSS em sizes in millimeters; identity is bold at 1.3× the common
size. The column shrinks uniformly only to the configured minimum, otherwise
Compose fails explicitly. No automatic line wrapping, truncation or independent
block positioning is introduced. Existing Artwork offsets and scale can
reserve space for the text column in independent mode. Phase 13.1 adds
optional ordered, styled presentation and coordinated Artwork/contact
height fitting below. Independent Logo and Photograph instances, arbitrary
block positioning and multi-column templates remain future work; they are
not silently substituted by external image retrieval.

`shape_qr_mode` is `custom`, `website` or `vcard`. A nonempty explicit
`shape_qr_payload` always wins. With an empty explicit payload, custom disables
QR, website uses the first nonempty website, and vcard generates a vCard 4.0
from the effective contact fields (no contact data, or only custom/media/preferred-name fields,
disables QR). The generated
contact requires a name or organization. Custom fields, media and preferred
name are not encoded; the formal contact name remains authoritative. The
business-card Variant defaults to vcard, outer-aligned at 90°;
all other QR size, quiet-zone, alignment and color contracts remain unchanged.
Generated contact QR modes and contact text layout require rectangle geometry.
The operator verifies QR contrast, physical module size and actual phone
scanning on the selected stock. No 3MF behavior is added.

### Name-tag Variant and protected name region

`shape.name_tag` is a sparse SHAPE Variant for pre-cut rectangular stock,
using the same 86.36 × 53.34 mm nominal landscape blank and 3 mm provisional
corner radius as business cards. CUT and background fills default false.
`shape_field_layout = "name_tag"` enables a separate full-width upper
preferred-name region and a lower contact column; geometry remains SVG-only.

Resolve the preferred display name from the effective `preferred_name`
(authored override or imported nickname), then `given_name`, then
`formatted_name`. Trim outside whitespace; require a nonempty single line.
An authored empty preferred name suppresses the imported nickname and falls
back to the next field. Never guess a first name by splitting a full name.
Ordinary business-card contact blocks and generated formal vCards do not
substitute the preferred name for the formal contact identity.

Divide the conservative corner-safe registered interior at
`shape_name_tag_name_fraction` (default one third; finite, strictly between
zero and one). Apply the ordinary field margin within each region. Measure
actual bold glyph bounds using the shared field font family and outline
pipeline. Uniformly scale toward `shape_name_tag_max_glyph_height` (14 mm
default), bounded by both width and height; fail below
`shape_name_tag_min_glyph_height` (8 mm default). Both limits are positive
physical glyph heights, minimum no greater than maximum. The preferred-name
outline is horizontally and vertically centered in the usable upper band.
No truncation, horizontal distortion or multiple lines. A small band or long
name may need different dimensions, margin or eligible minimum height.

The lower region uses the independently fitted contact column by default;
its text cannot cause the upper name to shrink, including in matched mode.
An empty lower column is allowed. Each upper/lower block retains an independent registered SVG
sidecar and canonical group; the manifest's existing font_scale refers to
the lower contact column (1 when absent). No live SVG text is introduced.
QR remains disabled by default. The `shape_name_tag_layout` parameter defaults
to `auto` and allocates the lower band using registered regions:

- `auto`: use selected ordinary Artwork as the logo, nonempty contact
  blocks as visible text, and a nonempty resolved QR payload as QR.
- Explicit presets: `none`, `contact`, `logo`, `qr`, `logo-contact`,
  `contact-qr`, `logo-qr`, and `logo-contact-qr`. A preset must match
  selected Artwork and QR participation; it may suppress visible lower
  contact text without changing the shared data or generated vCard. A preset
  requesting contact requires nonempty contact blocks.
- `manual`: retain the prior ordinary explicit Artwork and QR placement,
  requiring occupied foreground to remain outside the protected name band.

Inset the lower band by the existing physical field margin. With other
content present, place the unchanged square QR footprint at the right,
vertically centered. With only QR, center it in the lower band. Reserve a
physical field gap between participating columns. When logo and contact
both participate in independent mode, the logo receives one third of the
remaining width after the gap, and contact receives the other two thirds.
Matched-height mode instead uses the measured pair contract below. A sole
remaining component receives all remaining space. Logo uses the existing common
Artwork transform (vector envelope, raster/hybrid page or occupied support
under the existing fit mode), centered in its slot and preserving aspect
ratio. Existing scale/offset adjustments must remain within that slot;
automatic placement requires reject boundary policy. Manual mode retains
ordinary Artwork clipping and QR position semantics. Automatic QR placement
uses the allocated center rather than the legacy angle/alignment. Lower
contact uses its own available region without a second margin inset.
Existing explicit decorations remain subject to normal collision and upper
band exclusion rules. No extra media source, Model or network retrieval is
introduced.

Use the encoded matrix and established rounded-quiet-zone contract to
calculate the minimum geometric QR footprint. Reject undersized configured
QR sizes with the required minimum in mm, and reject a configured QR that
cannot fit the lower band. Never silently shrink it or invade the name band.
The minimum is a geometric constraint, not a guarantee of physical scan
readability. The existing QR quiet-zone/module encoding is unchanged; the
operator must test on material.

Automatic logo and QR allocations are disjoint, so no SVG Artwork exclusion
mask or corresponding manifest exclusion is emitted. Ordinary SHAPE and
manual placements retain their previous exclusion behavior. Persist the
registered upper, lower, and participating logo/contact/QR slot bounds in
the Compose manifest as `name_tag_regions`, without manufacturing region
outlines or duplicating existing Artwork and QR components. Independent
logo and photograph media instances, arbitrary multi-column templates and
an optional divider are outside this slice.

### Configurable contact presentation and matched Artwork fit (Phase 13.1)

Ordering, per-field typography and matched height are SHAPE Compose policy
for rectangular SVG Products. They do not change contact data, source
interpretation, ARTWORK Product selection, registered structure, physical
blank dimensions or the XS application boundary. No new Variant, Model,
3MF contract or additional source is introduced.

**Display fields.** `shape_field_order` is an array of unique display-field
identifiers. Its default empty array preserves the established display
selection and ordering. The vocabulary, in default order, is
`identity`, `organization`, `title`, `role`, `address`, `telephone`,
`mobile`, `fax`, `email`, `website`, `social`, `custom`.
`identity` is the existing resolved formal name, including its structured
name fallback, not the protected preferred name. Each identifier denotes
only that semantic field; e.g. organization no longer also denotes title
when granular presentation is selected. Preserve repeated values and
address-part ordering within a field, the existing Mobile/Fax prefixes,
and the established omission of empty/whitespace-only lines. A nonempty
order is an exact allowlist and sequence: omit unlisted fields from
drawing, skip listed empty fields, and reject unknown, repeated or
non-string identifiers (including preferred-name and media metadata).
Value-validation diagnostics identify the invalid presentation parameter.
No automatic wrapping or truncation is introduced.

**Typography.** `shape_field_styles` defaults to an empty table. Keys are
the same display-field identifiers; each value is a table optionally
containing `size_scale` (positive finite number, not Boolean) and
`weight` (`normal` or `bold`). Unspecified entries/properties inherit the
established per-field defaults: identity 1.3 and bold, all other fields
1.0 and normal. Reject unsupported keys, types and values. Shared family,
base CSS em size, minimum base em size, color and spacing parameters keep
their meanings. All styled lower/contact fields undergo a common uniform
scale; the effective base em may not fall below its configured minimum.
A larger relative size is not an absolute physical glyph height. The
protected name continues to use its own bold measured glyph-height limits
and is not affected by field ordering or styles. Normal configurations
without order or style overrides retain the legacy grouped sidecars
(identity, organization, address, telephone, electronic, social, custom)
and layout. If either order or styles is nonempty, use granular
field sidecars and canonical `field-<identifier>` groups in display order,
using the default granular sequence when only styles are specified.
Never emit an empty group. Existing field color and outlined geometry
contracts remain unchanged.

Resolve presentation parameters through ordinary configuration precedence
(whole-parameter replacement across scopes, not an implicit table merge).
Presentation never mutates `shape_field`, `shape_field_imported`, structured
identity, vCard serialization or the resolved website/custom QR payload.
An omitted display field may still be present in a vCard. Layout `none`
continues to hide visible contact text; styles and order are not a new
contact data source.

**Independent contact alignment (Phase 13.3).**
`shape_field_horizontal_align` accepts `left` (default), `center`, and
`right`; `shape_field_vertical_align` accepts `top` (default), `middle`,
and `bottom`. These anchors position the measured occupied contact
column as a whole within the free rectangle selected by the established
obstacle-aware fitter, after margin/gap clearance and uniform glyph fitting.
They neither change the selected free rectangle or uniform scale nor
center/right-align individual lines: each line remains internally
left-aligned. For a name tag they affect only the lower contact allocation,
not the protected, centered preferred name. Where no visible contact
participates, valid anchors have no geometric effect. They participate
in Compose fingerprints only and do not modify formal contact data or QR.
Invalid enum values are rejected. Matched-height mode requires the default
contact anchors (left/top); set the existing Artwork anchors to position
the combined matched pair instead. Nondefault independent contact anchors
in matched-height mode are rejected explicitly to avoid conflicting
placement instructions.

**Matched-height Artwork/contact fit.** `shape_field_artwork_fit` defaults
to `independent`, preserving the respective existing placement policies,
including the one-third/two-thirds automatic name-tag allocation. Its
opt-in `matched-height` value coordinates one participating ordinary
Artwork and nonempty visible contact column. It is supported for
automatic name-tag layouts containing both, with or without QR, and
rectangular contact/business-card layouts with both and no resolved QR.
For an automatic name tag, use the existing protected band and lower
interior inset. Reserve the existing unchanged right-side QR footprint
and gap when QR participates. For ordinary contact layout use the
corner-safe interior inset by the contact margin. A physical field gap
separates Artwork on the left from the contact column on the right.

Measure actual styled glyph bounds and the registered occupied Artwork
support (vector envelope, or existing nonzero-alpha/hybrid occupied
support, rather than the padded image page). Preserve the original Artwork Product
bytes and common vector/bitmap transform. In the canonical SHAPE SVG, retain
bitmap bytes when the full page fits; the existing transparent-only viewport
crop may derive a registered bitmap without removing occupied pixels. In matched
mode occupied fitting governs the pair without changing the separate
`shape_artwork_fit_mode` behavior in independent mode. With remaining
pair width W, height H, physical gap g and measured width/height ratios
r_a and r_c, the shared occupied height cannot exceed
min(H, (W - g)/(r_a + r_c)). Also bound it by the contact block's
occupied height at the configured base em; it may shrink uniformly,
never enlarge beyond the configured nominal em, and must satisfy its
minimum base em. Choose the largest feasible common height unless an exact Artwork
dimension is supplied (Phase 13.2). An exact height is the common height;
an exact width determines the common height by the occupied Artwork aspect
ratio. The target must satisfy the same width, height, nominal em and
minimum em constraints; reject rather than silently reduce or enlarge it.
Independently scale each component uniformly to that height, preserve all
relative text metrics, align occupied top and bottom edges, and position
the combined pair within its usable region using the Artwork horizontal
and vertical alignment parameters (center/middle by default). The text column is
left-aligned internally. Width allocation follows the actual aspect
ratios, not the legacy fixed fraction. Explicit decorations retain
ordinary containment/collision rules and cannot invade the upper band.

The paired mode requires participating Artwork, nonempty visible contact
fields, rectangle geometry, reject boundary policy, automatic name-tag
placement (not manual) if applicable, and default Artwork scale (1) and
offsets (0). Reject incompatible or infeasible requests explicitly,
including nonempty business-card QR, missing pair participants, and
insufficient width or minimum readable font size. Do not silently
disable matching, shrink QR, clip the pair, distort glyphs or repurpose
the protected name region. Ordinary independent mode preserves the
existing QR modes, manual offsets, clipping and other layout contracts.

Registered SVG sidecars and canonical groups remain independently
selectable, with unique IDs and outlined text. Honor optional CUT
unchanged. Persist actual occupied Artwork and text geometry (existing
manifest conventions); for automatic name tags retain the registered
upper/lower and participating logo/contact/QR region records, now using
the matched allocations when selected. A padded transparent image page
may extend outside its occupied allocation but may not erase other
foreground; retain source bytes and registration. Matching is measured
on occupied geometry, not raster page bounds or nominal font size.

The three presentation parameters participate in Compose fingerprints;
changes must not invalidate Structure or the unrelated upstream ARTWORK
Products. No live text, extra published Product, manufacturing operation,
automatic line wrapping, arbitrary multi-column template, independent
media retrieval, per-field font family/color/rotation or manual paired
QR placement is introduced.

### Coin blank Variant

`shape.coin` describes one face of a commercially available circular coin
blank. The coin in this manufacturing workflow is existing stock to decorate,
not a new material-specific Model or the separate two-sided COIN Model.

The sparse Variant selects existing circle geometry, with `shape_size = 89`
millimeters (the operator-selected default, equal to the coaster diameter).
The size is the outside diameter, not the radius. Override it with the measured
diameter of the actual blank when different; confirm dimensions before
manufacturing. No separate coin-diameter parameter, attachment geometry,
or thickness policy is introduced.

The Variant defaults `shape_svg_cut_contour` and `shape_svg_background_fills`
to false. Ordinary Artwork, independently registered decorations, ridges,
labels and QR retain their existing participation and fit rules. The
registered circular boundary remains authoritative for placement and size,
even when its actionable CUT path is omitted. To manufacture from stock,
explicitly enable CUT; independently enable background fills if desired.
The normal circle SVG and 3MF contracts are unchanged. This Variant's
decoration-only defaults apply to SVG presentation, not extrusion policy.
Use `shape_coin` to build a single face; additional faces may be separate
independently configured SHAPE Realizations. The existing COIN Model's
two-face packaged-Shape composition is unaffected.

### Remaining commercial blank geometry (planned extension)

The commercial blank catalog extends the existing geometry contract without
changing existing circle, square or regular polygon configurations. The target
SHAPE Variants beyond the implemented `business_card`, `name_tag` and `coin` are
`pendant_military`, `necklace_bar`, `necklace_heart`, `keychain` and
`pendant_bone`.

Reuse shared rectangular geometry with independent physical width and height
and optional rounded corners for bar or military pendants, and reusable
closed vector outlines for other planar blanks. Preserve aspect ratio and
authoritative physical dimensions. Existing `shape_size` semantics remain
unchanged for legacy geometries. The reusable rectangular parameter and
fitting contracts are established above. Measured Variant defaults and
other outline validation must be specified before their corresponding
implementation slices.

A pre-existing blank boundary or attachment hole is reference/exclusion
geometry, not automatically an engraving or cutting element. Decoration-only
SVG Products omit reference-only geometry from actionable manufacturing
content while retaining the registration needed for placement. Manufacturing
from stock may explicitly include applicable cut contours. This distinction
must not assign machine operations or change existing physical Base semantics.
Curved ring surfaces and new extrusion behavior are outside this extension.

## Registered Shape Coordinate Space

Shape structural geometry is first produced in a registered, nonphysical
two-dimensional coordinate space.

The complete Shape envelope uses the canonical registered coordinate
extent:

```text
X = -0.5 through +0.5
Y = -0.5 through +0.5
```

The Shape origin is therefore:

```text
X = 0
Y = 0
```

and represents the center of the Shape.

For the supported geometries:

```text
circle   -> diameter 1.0, centered at the origin
square   -> 1.0 × 1.0, centered at the origin
polygon  -> maximum X/Y extent 1.0, centered at the origin
```

Regular polygon geometry is centered at the origin and uniformly
normalized after rotation so that its greatest X/Y extent is:

```text
1.0
```

Normalization does not stretch the polygon or otherwise change its
proportions.

The other X/Y extent may be less than `1.0` depending on polygon side
count and rotation.

The registered coordinate system establishes geometry, registration, and
relative spatial relationships.

It does not assign physical millimeter dimensions.

In particular:

```text
shape_size
```

does not change the registered outer extent of the Shape.

Changing `shape_size` changes the later physical dimensionalization of
the registered geometry rather than changing the registered geometry's
coordinate envelope.

## Structural Geometry

The `structure` stage produces registered structural Shape geometry.

Structural geometry is determined by Shape geometry policy such as:

```text
shape_geometry
shape_sides
shape_rotation
```

`shape_sides` and `shape_rotation` participate in structural geometry
only when:

```text
shape_geometry = "polygon"
```

The structural representation is two-dimensional registered geometry.

Structural geometry describes the complete Shape envelope independently
of how later physical geometry is partitioned into printable components.

The `structure` stage does not produce the final physical Shape,
extruded manufacturing geometry, or a packaged 3MF.

Structural geometry is a persistent product that may be inspected,
resolved, and consumed through the normal product-dependency mechanism.

## Base

Every Shape contains a structural base.

The base follows the selected:

```text
shape_geometry
```

including the configured side count and rotation when polygon geometry
is selected.

The complete Shape outline is established by the registered structural
geometry.

The physical thickness of the base is determined by:

```text
shape_base_raise
```

The dimensionalized base extends from:

```text
Z = 0
```

through:

```text
Z = shape_base_raise
```

Base thickness therefore belongs to physical dimensionalization rather
than to the registered two-dimensional structural representation.

With `shape_raise_style = "raised"`, the complete assembled Base envelope
retains the existing component relationships defined by this document and
participating Feature contracts. Where Surface Regions have distinct colors,
that envelope is partitioned into nonoverlapping Base-colored and Surface
Region material through the Base thickness. Raised foreground components
retain their established placement above the corresponding background.

With `shape_raise_style = "inlaid"`, `shape_base_raise` remains the complete
physical thickness of the Shape. Participating inlaid component regions are
removed from the Base through that complete thickness so that Base material and
inlaid component material do not overlap. The Base and participating inlaid
components together reconstruct the intended complete Shape volume.

## Color

Shape-owned structural and fill components have physical printing-color
assignments applied during Shape Package.

The base color is controlled by:

```text
shape_base_color
```

The default base color is:

```text
white
```

Incorporated Artwork may optionally have Shape-owned fill geometry.

Artwork-fill participation and physical height are controlled by:

```text
shape_artwork_fill_raise
```

Artwork-fill color is controlled independently by:

```text
shape_artwork_fill_color
```

The default Artwork-fill color is the resolved base color:

```text
shape_artwork_fill_color = shape_base_color
```

The fill-color default is therefore derived from the resolved value of
`shape_base_color` rather than being an independent literal color
default.

An explicitly configured Artwork-fill color overrides this derived
default.

`shape_artwork_fill_color` does not determine whether Artwork fill
geometry exists. Fill participation is determined solely by
`shape_artwork_fill_raise`.

Shape-owned component physical colors are
packaging policy. Shape Structure, Compose, and Extrude preserve the
component identity needed for downstream color assignment but do not
assign these physical colors.

Incorporated registered Artwork follows a different color contract. Its
color layers retain logical Artifact-color identity from the consumed
Artwork Vector product through Shape composition and physical extrusion.

Shape Compose and Shape Extrude do not assign physical printer colors to
those incorporated Artwork layers.

Physical printer-color assignment for incorporated Artwork occurs during
Shape Package. The `printer_colors` configuration is used as the
candidate physical printer-color assignment for the logical
Artifact-color layers represented in the incorporated Artwork. Package
resolves the one-to-one assignment and applies the resulting physical
printer colors to the packaged Artwork components.

`shape_artwork_fill_color` does not determine the physical printer
colors of incorporated registered Artwork. It applies only to
Shape-owned fill geometry.

Shape-owned physical color policy and incorporated Artwork
Artifact-color identity are therefore intentionally different concepts.

Shape-owned components receive their physical
colors during Package according to Shape color policy; incorporated
Artwork preserves the logical color identity supplied by Artwork until
Package resolves its physical printer assignment.

Color assignment does not determine structural geometry, component
partitioning, Feature participation, or Artwork-fill participation.

Likewise, structural partitioning and component participation do not
determine color assignment.

A color assigned to geometry that does not produce a corresponding
physical component has no effect on the produced artifact.


### Label Color

SHAPE defines a shared semantic printing color for labels:

```text
shape_label_color
```

The default label color is:

```text
black
```

The default is explicit and independent of `shape_base_color`.

Individual SHAPE label Features may define their own color
parameters. When no label-specific color is explicitly configured,
the effective color is derived from the resolved
`shape_label_color`.

For the existing Border Labels:

```text
shape_top_border_label_color = shape_label_color
shape_bottom_border_label_color = shape_label_color
```

These defaults are derived from the effective shared label color,
not from an independent literal default.

An explicitly configured label-specific color takes precedence
over its derived default through ordinary configuration
resolution.

Consequently:

- Changing `shape_label_color` changes the effective color of
  every label that has not explicitly overridden its color.
- Changing one label-specific color does not affect other labels
  or the shared label color.
- Changing `shape_base_color` does not implicitly change label
  colors.
- Label-color resolution does not determine label participation,
  geometry, typography, or physical dimensions.

All label colors use the existing shared color catalog and
resolution mechanism.

SHAPE owns label-color semantics. Label colors are physical
manufacturing color policy and must preserve existing component
identities and registered geometry.

Downstream manufacturing outputs use the effective resolved
label-specific colors according to their established color
assignment contracts.

Future SHAPE label Features that provide individual color
parameters derive their defaults from `shape_label_color`
unless their normative Feature contract explicitly specifies
otherwise.


## Artwork

Artwork is optional.

A Shape without Artwork is a complete valid artifact.

Shape consumes registered Artwork produced as an intermediate Product
by the `artwork` model. It does not require a completed standalone
Artwork 3MF.

Shape Compose supports registered vector Artwork and source-preserving
raster Artwork.

Vector Artwork retains its registered component geometry and logical
Artifact-color identity.

Raster Artwork retains its original image content, transparency, and
aspect ratio. Shape Compose incorporates raster Artwork into its SVG
representation without tracing, quantization, color separation, or
conversion to vector geometry.

Artwork components remain registered with one another when consumed
by Shape.

Shape Compose does not determine whether incorporated Artwork is
suitable for physical extrusion. That responsibility belongs
exclusively to Shape Extrude.

## Artwork Dependency

Registered Artwork is supplied through the generic Product dependency
mechanism defined in `ARCHITECTURE.md`.

Each Shape Realization independently selects the Artwork producer
Artifact and Realization through its Product dependency binding.

Different Shape Realizations may consume Artwork from different
Artwork Realizations, including Realizations belonging to the same
Artifact or to different Artifacts.

The selected producer must satisfy the declared Artwork Product
contract. Shape does not select a producer by inspecting generated
directories or assuming a particular Artwork Realization name.

Shape depends on the Artwork Product it consumes, not on completion
of the producer's entire Artwork Realization.

SHAPE explicitly selects the canonical ARTWORK raster, vector or hybrid SVG Product
contract and the producer Artifact and Realization through registered dependency
bindings. The vector contract retains the registered manifest, envelope and
color-layer information required for fitting and extrusion; the raster contract
retains registered image metadata. The hybrid contract consumes one canonical
`hybrid_source/svg` Product through the `hybrid_svg` role. The same-Artifact
canonical default producer may supply hybrid Artwork through ordinary implicit
dependency selection when its representation is explicitly configured as hybrid.
Named or cross-Artifact hybrid producers use an explicit `hybrid_svg` binding.
These supporting Products are declared
dependencies where needed, not inferred from paths. No silent fallback or
representation conversion is permitted. Existing implicit default-vector
configurations require a documented compatibility or migration path. SHAPE
without Artwork requires neither dependency.

The required upstream stages are determined by the selected Artwork
representation and its Product dependencies. Consuming source-preserving
raster Artwork does not implicitly require
the Artwork raster, vector, extrude, or package stages.


Artwork stages after the consumed Product are not prerequisites.

The generic dependency engine resolves, validates, and builds the
selected producer's required Products before executing a dependent
Shape Stage.

A current Artwork Product may be reused without reexecuting its
producing Stages.

Shape Compose freshness depends on the selected Artwork Products
and their fingerprints. Changes to an unselected Artwork Realization
do not, by themselves, invalidate the consuming Shape Realization.

Producer selection and dependency freshness are independent for
each Shape Realization.

The Shape model does not implement generic producer resolution,
dependency graph traversal, or cross-Realization freshness policy.
Those responsibilities belong to the generic build infrastructure.


### Representation-Aware Manufacturing Product Selection

Shape declares representation-specific manufacturing Product applicability. The generic build planner uses that applicability to select Products and their required upstream Stages.

The ordinary `artifact build` workflow selects only manufacturing
Products applicable to the Artifact's declared Artwork representation
and requested Realization.

- Vector Artwork may participate in SVG and 3MF manufacturing.
- Source-preserving raster Artwork may participate in SVG manufacturing
  but is not eligible for 3MF extrusion.
- Hybrid Artwork may participate in SVG manufacturing, but is not eligible for 3MF extrusion.
- Shape without Artwork may participate in both manufacturing paths.

An inapplicable manufacturing Product is excluded from the build plan
before execution. Its exclusion is not a manufacturing failure.

The build planner must not schedule upstream stages required exclusively
by an inapplicable Product.

A requested manufacturing Product that is explicitly required but
inapplicable must produce a clear eligibility diagnostic rather than
silently substituting another Product.

Product applicability is distinct from execution success. Applicable
Products remain subject to their ordinary validation and manufacturing
requirements.


## Registered Artwork Coordinate Space

Registered Artwork may use a different coordinate extent from
registered Shape geometry.

Vector Artwork uses the coordinate space defined by its registered
vector Product.

Raster Artwork uses its image dimensions and associated metadata
to establish its authoritative registered page. The default envelope for
fitting is the complete page; occupied support is an explicit alternative.

There is no requirement that one Artwork coordinate unit equal one
Shape registered unit.

The relationship between Artwork coordinates and registered Shape
coordinates is established by the Shape composition transformation.

All components belonging to one Artwork collection share the same
Artwork coordinate system and receive the same transformation into
registered Shape space.

For raster Artwork, the transformation preserves pixel content,
transparency, and aspect ratio without resampling the source image.
Intentional boundary clipping and transparent viewport cropping can
derive a registered PNG without modifying its producer Product.

By default, for hybrid Artwork, the complete registered SVG page is fitted using the
same rectangular-page fit as raster Artwork; the original viewBox origin
is included in the shared placement transform. All images and vectors
receive exactly the same page transform, retaining their authored relative
positions and order. Outside the explicit clipping or transparent viewport
cropping contract, Shape Compose copies the registered fragment without
substituting colors, separating overlapping geometry, or recomputing the
source image.

## Artwork Placement

Registered Artwork is placed within the registered Shape interior
region.

Shape uses one circular Artwork placement rule for circle, square and
regular polygon geometry. Explicit rectangle geometry uses the distinct
bounding-box fitting rule specified in Measured rectangular geometry.

The Artwork placement region is the largest circle centered at the
registered Shape origin that is wholly contained within the available
registered Shape interior region.

The placement circle is computed from the registered interior boundary.

The same computation is used regardless of whether the Shape geometry
is a circle, square, or regular polygon.

By default, registered Artwork is:

- centered within the Artwork placement region;
- uniformly scaled to the largest size at which its authoritative Artwork
  envelope remains contained within the Artwork placement region;
- aspect-ratio preserving;
- not stretched;
- not cropped merely to increase its fitted size.

The authoritative Artwork envelope determines Artwork occupancy for
fitting. Shape does not infer Artwork occupancy from the independent
bounds of its individual color components.

### Fitting mode

`shape_artwork_fit_mode` is one of `registered` (the default) or
`occupied`. The default preserves the existing ARTWORK vector-envelope
and raster/hybrid rectangular-page fit. Vector Artwork always uses its
existing authoritative registered envelope; selecting `occupied` does
not reinterpret its color components.

For raster and hybrid Artwork with `occupied`, derive conservative
occupied support from the already-registered Products as specified by
ARTWORK. Compute the center of its occupied axis-aligned bounds. For
legacy circular/polygonal placement, fit the maximum distance of support
from that center to the established interior placement circle. For
measured rectangles, fit occupied bounds to the same conservative safe
rectangle accounting for rounded corners. Do not fit the rectangular
page or recenter individual components. Reject empty/nonfinite support
and inconsistent raster metadata.

Apply the uniform relative or exact physical scale and applicable
alignment, followed by physical X/Y offsets, then validate the resulting support
against the permitted interior. Transparent margins may overhang it;
occupied geometry may not cross it under the default boundary policy.
Persist the common transform and full page placement, with occupied fit
mode and occupied bounding box in registered Shape coordinates for the
raster/hybrid composition manifest. Use the placed occupied bounds as
conservative foreground clearance for decorations and contact layout;
they do not establish actual clipping or subtraction geometry.

The physical blank, ridges, labels, cut contour, producer image bytes,
original path geometry, and relative image/vector registration are
unchanged by fitting alone. If only transparent image margins overhang
the SVG viewport, crop those margins in whole pixel cells at composition
as specified below. Fitting alone neither clips occupied geometry nor
changes planar precedence.

The Artwork Placement Feature provides relative, exact physical, and alignment adjustments:

```text
shape_artwork_offset_x = 0.0
shape_artwork_offset_y = 0.0
shape_artwork_scale = 1.0
shape_artwork_width = 0.0
shape_artwork_height = 0.0
shape_artwork_horizontal_align = "center"
shape_artwork_vertical_align = "middle"
```

Offsets are physical millimeters in the finished Shape coordinate
system. Positive X moves Artwork right; positive Y moves Artwork toward
the top of the finished Shape.

Scale is a positive, dimensionless multiplier of the automatically
fitted Artwork size.

Exact dimensions are physical millimeters in the finished Shape. Each
must be finite and nonnegative; zero is the automatic-fit sentinel. Set
at most one positive dimension and leave `shape_artwork_scale = 1.0`.
Derive the other dimension proportionally from the same authoritative
fitting bounds; do not stretch or infer a different envelope. Exact
sizing supports every existing SHAPE geometry and Artwork representation.
`registered` dimensions refer to the authoritative vector envelope or
raster/hybrid page; `occupied` dimensions refer to occupied support.
Matched-height always uses occupied Artwork bounds.

For measured rectangles, horizontal alignment is `left`, `center` or
`right`; vertical alignment is `top`, `middle` or `bottom`. Align the
final scaled extent to the conservative available rectangle, or its
allocated automatic name-tag logo slot. In matched-height mode align
the combined Artwork/contact occupied rectangle instead; reserve the
protected name band and QR allocation as before. The existing matched
mode restriction to zero offsets remains. Nondefault anchors on legacy
circle, square or polygon geometry are rejected; their existing centered
placement and containment rules remain unchanged.

Shape first computes the uniform scale from automatic fit multiplied by
the relative scale, or from the exact requested physical dimension.
Then select the aligned location and apply the physical X/Y translations.
When explicit clipping is selected, size is the pre-clipping extent;
clipping may reduce the visible geometry but must not rescale it.

Physical offsets are converted to registered Shape coordinates using
the effective `shape_size` for legacy geometry, or the maximum of the
physical width and height for a rectangle.

The resulting common transformation applies identically to the
authoritative Artwork envelope and every incorporated Artwork component.

By default the transformed Artwork must remain within the permitted interior
placement region and respect applicable Feature clearances. Invalid
placements are rejected rather than silently cropped, deformed, or
automatically rescaled. Explicit clipping follows the contract below.

Shape Compose persists the authoritative placement transformation for
downstream consumers. No downstream stage independently recomputes
Artwork placement.

Neutral adjustment values preserve existing placement behavior.


### Intentional boundary crossing and planar precedence

`shape_artwork_boundary_policy` is `reject` by default; `clip` is an
explicit SVG-only planar composition policy. It retains the same baseline
fit, common scale and offset rules but allows the adjusted Artwork
to cross the initial placement region. `shape_artwork_clip_region` defaults
to `artwork` and can be selected only with the clip policy:

| Region | Enclosed area, not the ridge band alone |
| --- | --- |
| `artwork` | Existing registered Artwork interior |
| `inner-ridge` | Area through the Inner Ridge outer boundary |
| `border` | Area through the Outer Ridge inner boundary (allows crossing the Inner Ridge into the border) |
| `outer-ridge` | Area through the Outer Ridge outer boundary |
| `base` | Complete nominal Shape boundary |

The selected region is intersected with the actual nominal boundary. A
nonparticipating selected ridge (or border without an Outer Ridge) or
empty region is invalid. Named ridge regions require the ridge to exist;
nothing changes physical Shape dimensions or the independent CUT contour.

Clip the actual opaque filled vector paths, sharing their registered
transforms, fill rules, holes and colors. Intersections are real geometry,
not SVG masks or paint-order occlusion. Foreground occupied paths remove
their occupied area from participating Inner/Outer Ridge, Perimeter,
Border Fill and Artwork Region Fill paths. Untouched regions retain their
paths; fully covered paths are omitted. Reject overlap with actual border
label glyphs, contact fields and the complete QR quiet-zone footprint.
A disjoint QR does not require a presentation mask in clip mode.
Existing conservative bounding-box obstacles for other foreground
placement remain in force; overlapping foreground instances are not a
general layer-order facility.

Reuse ARTWORK's filled-region interpretation and polygon boolean operations.
Straight edges are exact; curved paths participating in clipping or
subtraction use a common polygonal approximation sampled at nominal
0.001 registered-unit curve steps (approximately 0.1 mm on a 100 mm Shape,
minimum 16 subdivisions per curve, reject over 4096 per curve). Both sides
of an interacting boundary use the same resulting polygons; preserve
untouched native curves. Preserve participating component identities and
local transforms, and omit paths wholly outside the selected region.
Reject an entirely empty clipped Artwork or decoration.

The canonical SVG contains the resolved planar paths and is authoritative
for SVG/XS manufacturing; the structural composition remains the
reference nominal boundaries and flags the planar-only policy. The
manifest identifies the canonical geometry, selected regions and
subtracted surface identities, retains the original registered vector
components and common transform for provenance, and does not advertise
an unpartitioned Artwork-fill region as physical geometry in clip mode.
The original producer Products are unchanged. Reject explicit clip mode
for physical extrusion/3MF, even if the requested placement happens not
to overlap; default supported physical configurations remain unchanged.

#### Raster and hybrid pixel-cell clipping

Raster and bounded hybrid Artwork participate in the same clip-region and
precedence policy. Default placement and the occupied-envelope fit establish
the common transform as before. Explicit clipping permits enlargement and
offset beyond the initial interior, then applies the selected region to both
the native vector layer and the registered bitmap.

Resolve the actual rendered image rectangle, including its authored
`preserveAspectRatio` (none or centered meet), positive uniform ancestor
transforms and common page placement. Each source pixel corresponds to its
whole registered rectangular cell. For an explicit clip, retain a nonzero
alpha pixel only if its entire cell lies in the selected convex region.
Discard a cell crossing the boundary (set its alpha to zero); never
resample, shift the remaining cells, scale layers independently, or use an
SVG clip/mask. This intentionally conservative edge rule can remove up to
a pixel of occupied geometry at the boundary. Reject nonconvex regions,
empty remaining bitmap occupancy, unsupported transform/aspect or PNG
resources beyond the registered subset. A derived image uses RGBA with
samples at most eight bits; higher-depth clipping/cropping is unsupported.

For precedence, every retained pixel with alpha greater than zero owns
its entire cell, including partial-alpha antialiasing; fully transparent
cells own nothing. This is a manufacturing-geometry policy, not an
assumption about physical energy or visual alpha compositing. Preserve the
retained pixel's RGB and alpha values. Combine horizontally contiguous
occupied cells into runs and merge identical vertically adjacent runs;
union the resulting rectangles. Do not use the page rectangle,
bounding box or occupied support hull to remove underlying geometry.
Reject more than 100,000 run rectangles rather than silently simplify
fragmented occupancy. Use the union of retained pixel cells and native
filled vector paths to subtract from the lower Shape surface paths and
protect the label, contact and complete QR footprint. Vector color
partition restrictions remain in force. Hybrid internal bitmap/vector
overlap and authored order remain independently editable as previously;
this is not a general layer-compositing or laser-processing suppression
facility, and overlapping authored elements can both be processed in XTS.
Do not reinterpret partial alpha as a laser power or material assignment.

#### Transparent viewport cropping and resource provenance

The canonical SVG physical viewport remains fixed. If the actual rendered
bitmap rectangle extends outside the viewport, crop to the whole source
pixel cells within the viewport. Under the default reject policy this is
permitted only when every discarded cell is transparent; never discard
occupied pixels implicitly. With explicit clipping, discard occupied
cells only according to the selected region and nominal viewport. Adjust
the displayed image origin and dimensions to its cropped pixel window,
keeping the original pixel spacing and ancestor transforms, including a
previously centered meet placement. This preserves co-registration with
untouched vector paths and produces an in-page native bitmap display
without extending the XS adapter's supported input subset.

If neither occupied cells are removed nor viewport cropping is necessary,
embed the exact original PNG bytes. Otherwise embed a derived lossless
PNG in the canonical SVG; retain surviving RGBA samples (ancillary PNG
metadata need not be identical). Preserve the original registered PNG or
hybrid SVG Product and existing local source copies. In the composition
manifest, `artwork.bitmap_resource` records the original and actual
embedded PNG SHA-256, input/output pixel dimensions, half-open
source pixel window [left, top, right, bottom], removed occupied pixel
count, derived flag, registered display bounds and canonical SVG
resource location; it is present for explicit bitmap clipping or required
viewport cropping. The manifest's existing occupied bounds remain
pre-clipping fit/clearance information, not a clipping polygon. The
canonical SVG is the authoritative manufacturing geometry, and XS
consumes the embedded resource without a new independent crop or resize.
Existing QR-mask behavior under the default reject policy is unchanged.

## Reusable SVG Decorations

SHAPE Compose may consume one separately authored local SVG motif and
reuse it as named, independently positioned instances, independent of
the optional ordinary ARTWORK Product dependency. ARTWORK owns native
SVG interpretation helpers; SHAPE owns placement, registration and identity.
Neither invokes another Model's Stages. Decorations are SVG-only.

### Configuration

- `shape_decoration_source`: one local SVG path using normal Artifact
  input conventions (Artifact-relative in the flat layout; project-root
  relative or absolute in legacy layout).
- `shape_decoration_instances`: a table of named instances. Names begin
  with an ASCII letter and contain only letters, digits, underscore or
  hyphen. Require positive finite `size` in millimeters. Optional `x`,
  `y`, `rotation` and `color` default to zero, zero, zero and empty string.
  Optional `clip_region` is empty by default or a region from the
  boundary-crossing contract above.
  Unrecognized keys are invalid.
- Set both parameters together, or leave both empty to disable decorations.
  Multiple distinct source files remain outside the initial contract.

The source is a declared optional Realization-scoped filesystem input.
The engine fingerprints the original bytes and materializes a copy under
the consuming Model/Realization. Source-byte or instance-table changes
invalidate Compose but not Structure. The original remains unchanged.

### Supported source

Reuse ARTWORK native SVG path, primitive, solid stroke and affine geometry
helpers. Accept a self-contained SVG root with groups, paths, circles,
ellipses, rects, polygons, polylines and lines, opaque solid RGB paints,
inherited fill and fill-rule, supported inline paint styles, and affine
transforms. Solid strokes become filled paths through existing ARTWORK
normalization. Preserve the authored filled paths and logical colors;
reject unsupported attributes, linked content, raster images, text, nested
SVGs, gradients, transparency, clipping, filters, malformed geometry,
and different-color positive-area overlap within the motif. Export a
simplified outline SVG when source authoring constructs are unsupported.
A supplied viewBox must contain the conservative occupied bounds; viewport
sizes do not determine physical millimeters.

### Registration and placement

The conservative occupied rectangle combines affine-transformed path
bounds. Its longest dimension becomes `size` millimeters before rotation.
Center it, uniformly scale, rotate clockwise by `rotation` degrees in SVG
visual coordinates, and translate by `x` mm rightward and `y` mm upward
from the Shape center. Use the existing Shape physical-to-registered scale.
Process names in sorted order. An empty color preserves authored RGB;
otherwise resolve the named logical catalog color for all paths in the
instance. No physical printer-color assignment is involved.

Require the rotated axis-aligned occupied rectangle to fit inside the
registered Shape interior (corner-safe rectangle or existing inscribed
placement circle). Reject positive-area bounding-box overlap among
instances, Artwork occupied bounds and QR footprint including quiet zone.
Contact text layout treats decorations as occupied obstacles. Conservative
bounds may reject visually disjoint arrangements. If an instance selects
a clip region, apply its normal transform first and clip its actual filled
paths to that enclosed region. Use resulting occupied bounds for the
existing conservative foreground conflict checks and contact obstacles;
reject missing or empty regions. The instance may cross ridges within
the selected region and subtracts its actual occupied area from lower
surface paths under the same precedence rules as explicit Artwork
clipping. Existing unmodified instances retain their default placement
and SVG presentation behavior. The cut boundary remains unchanged.

Each instance survives as a self-contained independent group named
`decoration-<name>` in registered composition and canonical SVG. The
composition manifest records the name, ID, registered bounds, transform
and optional logical color override and selected clip region. Extrude rejects registered decorations
explicitly rather than silently omitting them from 3MF. Undecorated
Artifacts retain current SVG/3MF behavior.

## Registered Composition

Shape composition operates on registered geometry and incorporated
Artwork representations.

Structural Shape geometry and incorporated Artwork remain registered
through composition.

Composition establishes the spatial relationship between structural
Shape geometry and incorporated Artwork.

When Artwork is present, its coordinate system is transformed into
registered Shape coordinate space.

Vector Artwork contributes registered vector geometry and retains
its semantic component identity and logical Artifact-color separation.

Raster Artwork contributes an embedded image representation, preserving
its original image content, transparency, aspect ratio, and registered
placement.

Composition does not trace, vectorize, extrude, or assign physical
printer colors to incorporated Artwork.

Composition does not assign the final physical X/Y dimensions of
the Shape.

Physical Shape policy may nevertheless be used to derive relative
registered-space relationships required for composition. Participating
Features may define such relationships within their Feature contracts.

Composition retains the semantic identities and placement information
needed by downstream consumers.

Shape Compose does not evaluate extrusion eligibility. The presence
of raster or hybrid Artwork does not invalidate an otherwise valid composed SVG.
The existing QR exclusion mask applies to either, but native XS assembly rejects masked SVGs.


## Physical Dimensionalization

Physical dimensionalization occurs after registered composition.

Shape Extrude converts supported composed vector geometry into
physical manufacturing geometry.

Extrude independently validates whether the composed representation
is suitable for physical dimensionalization.

Raster or hybrid Artwork is not extrudable geometry. When raster or hybrid Artwork is
incorporated, Extrude must reject unsupported extrusion rather than
silently omitting the Artwork or implicitly converting it to vector
geometry.

This constraint belongs to Extrude and does not restrict Shape
Compose or SVG Export.

Conceptually:

```text
registered composition
          |
          v
        extrude
          |
          v
  physical geometry
```

At this boundary:

```text
shape_size
```

determines the overall physical X/Y extent of the Shape.

The canonical registered maximum Shape extent of `1.0` therefore
corresponds to:

```text
shape_size
```

millimeters in physical space.

For example:

```text
shape_size = 100
```

establishes:

```text
1.0 registered Shape unit = 100 mm
```

for dimensionalization.

A registered Artwork component occupying 0.8 Shape units across
therefore occupies 80 mm when incorporated into a 100 mm Shape.

Changing `shape_size` changes the physical size of the composed geometry
without changing its registered spatial relationships.

Physical Z dimensions are introduced at the dimensionalization boundary
according to the semantic role of each component and the resolved
`shape_raise_style`.

With `shape_raise_style = "raised"`, the existing component-specific raise
semantics apply.

With `shape_raise_style = "inlaid"`, participating principal-surface components
are dimensionalized through the complete Base thickness from `Z = 0` through
`Z = shape_base_raise`. Their occupied regions are removed from the Base so that
the resulting physical components are nonoverlapping. The completed Shape is
flat at both `Z = 0` and `Z = shape_base_raise`, and the same component partition
is exposed on both physical faces.

The inlaid dimensionalization policy does not rewrite resolved component raise
configuration. Component raise parameters retain their resolved values and their
raised-style meanings; Extrude interprets the inlaid style as a different
physical Z construction.

These dimensions include:

```text
shape_base_raise
shape_outer_ridge_width
shape_outer_ridge_raise
shape_artwork_raise
```

and the defined Z policy for optional Artwork fill.

Optional Features apply their own dimensionalization and component-partitioning semantics at this boundary as defined by the applicable Feature contract.

Physical dimensionalization does not resolve incorporated Artwork to
physical printer colors. Extruded incorporated Artwork products preserve
logical Artifact-color identity for downstream Package assignment.

## Artwork Dimensionalization

Registered Artwork does not carry a predetermined physical X/Y size into
Shape.

Shape determines the physical size of incorporated Artwork from its
placement within registered Shape space and the later dimensionalization
of that Shape.

The standalone Artwork parameter:

```text
artwork_size
```

does not determine Artwork size within Shape.

For example, if registered Artwork is fitted to occupy 0.8 of the Shape
width and:

```text
shape_size = 100
```

the dimensionalized Artwork width is:

```text
80 mm
```

The same registered composition dimensionalized with:

```text
shape_size = 75
```

produces an Artwork width of:

```text
60 mm
```

without changing the registered Artwork-to-Shape placement.

Shape is therefore responsible for the physical size, placement, and
dimensionalization of Artwork incorporated into the Shape.

Shape also owns the physical Z dimensionalization of incorporated
Artwork.

The physical raise of incorporated Artwork is controlled by:

```text
shape_artwork_raise
```

`shape_artwork_raise` is a physical dimension measured in millimeters.

Its default value is:

```text
1 mm
```

With `shape_raise_style = "raised"`, incorporated Artwork is raised on top of
the Shape Base.

The bottom surface of every incorporated Artwork component is located at:

```text
Z = shape_base_raise
```

and its top surface is located at:

```text
Z = shape_base_raise + shape_artwork_raise
```

With `shape_raise_style = "inlaid"`, every incorporated Artwork component is
instead dimensionalized through the complete Base thickness:

```text
Z = 0 through shape_base_raise
```

The corresponding Artwork regions are removed from the Base so that incorporated
Artwork and Base material do not overlap. `shape_artwork_raise` retains its
resolved value and raised-style meaning but does not determine the physical Z
extent of incorporated Artwork in the inlaid style.

`shape_artwork_raise` must be greater than zero when Artwork is
incorporated.

All incorporated Artwork color components receive the same physical Z
dimensionalization.

The standalone Artwork parameter:

```text
artwork_raise
```

does not determine the physical Z dimensions of Artwork incorporated
into Shape.

Shape may optionally fill the portion of the registered interior region
outside the transformed Artwork envelope.

Artwork-fill existence and physical height are determined solely by:

```text
shape_artwork_fill_raise
```

When:

```text
shape_artwork_fill_raise > 0
```

Artwork fill participates.

When:

```text
shape_artwork_fill_raise <= 0
```

no Artwork fill geometry is produced.

The default Artwork-fill raise is:

```text
0 mm
```

When Artwork fill participates, the registered fill region is:

```text
registered Shape interior region
    minus
transformed registered Artwork envelope
```

The Artwork envelope is therefore the boundary between incorporated
Artwork occupancy and Shape-owned Artwork fill geometry.

Shape does not determine the fill boundary by independently inspecting
the bounds of individual Artwork color components.

With `shape_raise_style = "raised"`, Artwork fill begins on top of the Shape
Base.

Its bottom surface is located at:

```text
Z = shape_base_raise
```

and its top surface is located at:

```text
Z = shape_base_raise + shape_artwork_fill_raise
```

Artwork fill therefore has physical height determined independently from
incorporated Artwork.

With `shape_raise_style = "inlaid"`, participating Artwork fill is instead
dimensionalized through the complete Base thickness:

```text
Z = 0 through shape_base_raise
```

The corresponding fill region is removed from the Base so that Artwork fill and
Base material do not overlap. `shape_artwork_fill_raise` continues to determine
Artwork-fill participation, but its resolved value does not determine the
physical Z extent of participating fill in the inlaid style.

`shape_artwork_fill_color` does not determine Artwork-fill participation
or physical geometry. When Artwork fill participates, its physical color
is assigned during Shape Package and defaults to the resolved
`shape_base_color` when no explicit fill color is configured.

When Artwork fill does not exist, no Artwork-fill component is produced.
With `shape_raise_style = "raised"`, incorporated Artwork may still rise above
the background surface according to `shape_artwork_raise`, and the remainder
of the interior region remains at the Base-top elevation. With
`shape_raise_style = "inlaid"`, incorporated Artwork remains a full-depth
partition while the remainder of the interior region retains its resolved
Artwork Region Fill or Base material through the complete Base thickness.

Artwork fill is a distinct semantic component from the structural base
even when its resolved color is equal to the base color.

## Coordinate-Space Boundaries

Shape distinguishes registered geometry from physical manufacturing
geometry.

Conceptually:

```text
Artwork source / processing space
            │
            ▼
  registered Artwork space
            │
            │ fit / transform
            ▼
    registered Shape space
            │
            │ compose
            ▼
  registered composition
            │
            │ dimensionalize
            ▼
    physical millimeter space
```

The registered Shape coordinate system is the common coordinate system
used to establish spatial relationships between structural Shape
geometry and incorporated Artwork.

Physical parameters may inform relative relationships within registered
Shape space when necessary, including registered-space relationships required by
participating Features.

Such calculations do not make the registered coordinate system physical.

Final physical X/Y dimensionalization occurs only at the downstream
dimensionalization boundary.

## Parameters

The initial Shape model defines:

```text
shape_geometry
shape_sides
shape_rotation
shape_size
shape_width
shape_height
shape_corner_radius
shape_svg_cut_contour
shape_svg_background_fills
shape_decoration_source
shape_decoration_instances
shape_raise_style
shape_base_raise
shape_base_color
shape_label_color
shape_perimeter_fill_color
shape_outer_ridge_width
shape_perimeter_width
shape_outer_ridge_inset
shape_outer_ridge_raise
shape_outer_ridge_style
shape_outer_ridge_color
shape_inner_ridge_width
shape_inner_ridge_raise
shape_inner_to_outer_ridge_dist
shape_inner_ridge_color
shape_artwork_raise
shape_artwork_fill_raise
shape_artwork_fill_color
shape_border_fill_color
shape_artwork_region_fill_color
```

`shape_geometry` selects the structural geometry.

Its supported values are:

```text
circle
square
rectangle
polygon
```

`shape_sides` selects the number of sides when:

```text
shape_geometry = "polygon"
```

Its default is:

```text
8
```

and its minimum valid value is:

```text
3
```

`shape_rotation` selects the counterclockwise polygon rotation in
degrees.

Its default is:

```text
0 degrees
```

At zero degrees, a polygon has one vertex centered on the positive Y
axis.

`shape_sides` and `shape_rotation` do not alter circle or square
geometry.

The `shape_outer_ridge_*` parameters are Feature parameters. Their participation,
defaults, validation, dimensional semantics, structural style, and color policy are
defined only by the Outer Ridge Feature contract.

The `shape_inner_ridge_*` parameters and
`shape_inner_to_outer_ridge_dist` are Feature parameters. Their
participation, defaults, validation, dimensional semantics, positioning,
and color policy are defined by the Inner Ridge Feature contract.

`shape_raise_style` selects the Shape physical Z dimensionalization policy.

Its supported values are:

```text
raised
inlaid
```

Its default is:

```text
raised
```

`raised` preserves the existing component-specific raise semantics. `inlaid`
dimensionalizes participating principal-surface components through the complete
Base thickness while preserving their semantic component identities.

`shape_raise_style` is dimensionalization policy rather than registered
structural geometry or packaging color policy.

`shape_base_color` selects the base printing color.

Its default is:

```text
white
```

`shape_label_color` selects the color for labels.

Its default is:

```text
black
```

For `shape_raise_style = "raised"`, `shape_artwork_raise` determines the
physical height of Artwork incorporated into Shape above the top surface of the
Shape Base.

For `shape_raise_style = "inlaid"`, incorporated Artwork spans the complete
Base thickness and `shape_artwork_raise` does not determine its manufactured Z
extent.

Its default is:

```text
1 mm
```

`shape_artwork_raise` must be greater than zero when Artwork is
incorporated.

When Artwork is not incorporated, `shape_artwork_raise` does not cause
Artwork geometry to be produced.

`shape_artwork_fill_raise` determines whether Shape-owned Artwork fill
participates. For `shape_raise_style = "raised"`, it also determines the fill's
physical height above the top surface of the Shape Base. For
`shape_raise_style = "inlaid"`, participating fill spans the complete Base
thickness.

Its default is:

```text
0 mm
```

Artwork fill participates when:

```text
shape_artwork_fill_raise > 0
```

and does not participate when:

```text
shape_artwork_fill_raise <= 0
```

`shape_artwork_fill_color` selects the physical printing color for
participating Shape-owned Artwork fill.

Its default is the resolved value of:

```text
shape_base_color
```

An explicitly configured `shape_artwork_fill_color` overrides this
derived default.

`shape_artwork_fill_color` does not determine whether Artwork fill
participates.

`shape_raise_style` is a dimensionless physical-dimensionalization policy.

The dimensional parameters are:

```text
shape_size
shape_base_raise
shape_outer_ridge_width
shape_perimeter_width
shape_outer_ridge_inset
shape_outer_ridge_raise
shape_inner_ridge_width
shape_inner_ridge_raise
shape_inner_to_outer_ridge_dist
shape_artwork_raise
shape_artwork_fill_raise
```

and are physical dimensions measured in millimeters.

`shape_sides` is a dimensionless structural geometry parameter.

`shape_rotation` is an angular structural geometry parameter measured in
degrees.

Physical parameters do not imply that every stage consuming Shape policy
operates in physical coordinate space.

A stage operating on registered geometry may use physical parameters to
derive relative registered-space relationships when those relationships
are required before dimensionalization.

Final physical dimensionalization remains the responsibility of the
Shape dimensionalization boundary.

The packaging parameters are:

```text
printer_colors
shape_base_color
shape_outer_ridge_color
shape_inner_ridge_color
shape_artwork_fill_color
shape_border_fill_color
shape_artwork_region_fill_color
```

`printer_colors` provides the candidate physical printer colors used by
Shape Package to resolve the logical Artifact-color layers of
incorporated Artwork.

`shape_base_color`, `shape_artwork_fill_color`, `shape_border_fill_color`,
and `shape_artwork_region_fill_color` provide model-wide physical color
policy for Shape-owned components.
`shape_outer_ridge_color` and `shape_inner_ridge_color` are Feature
packaging parameters whose semantics are defined by their respective
Feature contracts.

These parameters are packaging policy, not structural, composition, or
extrusion geometry policy. Changing only physical color policy does not
by itself require Shape Structure, Compose, or Extrude geometry to
change.

Artwork dependency binding is not represented by a filesystem-path
parameter.

## Packaging

Physical Shape components are packaged after dimensionalization.

Package is the physical color-assignment boundary for Shape.

Shape-owned Base, Artwork-fill, and Surface Region components retain the
semantic identity needed through dimensionalization. Package applies their
physical printing colors according to `shape_base_color`,
`shape_artwork_fill_color`, `shape_border_fill_color`, and
`shape_artwork_region_fill_color`.

The resolved Artwork-fill and both Surface Region colors default to the
resolved Base color when no corresponding explicit color is configured.

Registered Artwork enters Shape with logical Artifact-color identity,
and that identity is preserved through Compose and Extrude. Package
resolves those logical Artwork colors against `printer_colors` and
applies the selected physical printer colors to the packaged Artwork
components.

Packaging preserves independently printable and independently assignable
components where required by structural or color semantics.

Participating Features preserve any independently printable or independently
colored component identity required by their Feature contracts.

Incorporated Artwork color components likewise remain suitable for
multicolor printing after their logical Artifact-color identities have
been resolved to physical printer colors.

Packaged 3MF component identity preserves both the semantic role of each
physical component and its resolved printing-color identity.

Component names use the form:

```text
<component-role> - <color>
```

For example:

```text
base - cold-white
ridge - red
artwork - black
artwork - gold
```

The packaged component name does not depend on an intermediate component
ordinal when semantic role and color provide sufficient identity.

Component naming does not determine color assignment. The component's
resolved color and RGB representation remain explicit packaging
metadata.

Packaging does not determine Shape geometry, Feature geometry or partitioning,
Artwork-fill participation or height,
Artwork fitting, or physical dimensionalization. Those semantics must
already be established before packaging.

Packaging does determine physical color assignment. For Shape-owned
components, Package applies Shape color policy. For incorporated
Artwork, Package resolves logical Artifact-color identity to physical
printer colors using `printer_colors`.

## Features

Features are optional capabilities of the Shape model.

A Shape realization may participate in zero or more Features according to the
effective parameter values defined by each Feature.

Features are distinct from intrinsic Shape properties. In particular, every Shape
has structural geometry and a Base; those required model properties are not optional
Features.

Each Feature subsection is the authoritative semantic definition of that Feature.
Feature-specific parameters, participation conditions, validation, geometry, physical
dimensions, color and material behavior, interactions with other model behavior, and
product participation are defined within that Feature subsection.

Feature-specific semantics are not duplicated in unrelated model sections. A stage
may operate on participating Features without owning their semantics.


### Artwork Placement

The Artwork Placement Feature adjusts the position and size of
incorporated Artwork without modifying its source geometry.

Its parameters are:

```text
shape_artwork_offset_x
shape_artwork_offset_y
shape_artwork_scale
shape_artwork_width
shape_artwork_height
shape_artwork_horizontal_align
shape_artwork_vertical_align
shape_artwork_fit_mode
shape_artwork_boundary_policy
shape_artwork_clip_region
```

The default offsets are zero millimeters, the default scale is
`1.0`, and the default fit mode is `registered`.

Offsets must be finite. Scale must be finite and greater than zero.
Exact dimensions default to zero; default anchors are center and middle.
The four new parameters participate in Compose fingerprints only.

The Feature participates only when Artwork is incorporated. Its
placement rules, transformation order, containment requirements, and
registration semantics are defined in `Artwork Placement`.

Placement adjustments affect the incorporated Artwork and its
authoritative envelope, including dependent Artwork-fill geometry.
They do not translate or scale Shape structure, ridges, labels,
loops, holes, or other Shape-owned geometry.

Placement changes affect registered composition and its downstream
consumers, but do not require changes to upstream Artwork products
or Shape Structure.


### Surface Regions

Surface Regions are Shape-owned background regions defined by the participating
perimeter boundaries. Their existence does not depend on incorporated Artwork
or Border Label text. They do not create or change ridge participation.

The two independently configurable physical colors are:

```text
shape_border_fill_color
shape_artwork_region_fill_color
```

Each defaults to the resolved `shape_base_color`; an explicit value overrides
that derived default. These are Package-stage physical color assignments,
not registered geometry or Artwork logical-color assignments. Changing only
either color does not change registered composition or extrusion geometry.

#### Region Boundaries

The Border Fill outer reference is the inside boundary of a participating
Outer Ridge, or the complete Shape boundary when no Outer Ridge participates.
The Border Fill inner reference is the outside boundary of a participating
Inner Ridge. If no Inner Ridge participates but Border Labels participate,
the inner reference is the Border Label region's inner boundary. If neither
participates, the Border Fill has no positive-area region.

The Border Fill is the band between these two references, excluding the
physical footprint of any participating ridge. It exists as a geometric
region whenever the references enclose positive area, whether or not labels
are present. A zero-distance pair of references creates no Border Fill
component; it does not create a degenerate printable region.

The Artwork Region Fill is the complete registered Shape interior region
established by the existing Inner Ridge, Border Label, and Outer Ridge
interior-boundary rules. When none of those Features participates, it is the
complete Shape interior. It exists independently of incorporated Artwork.

The two regions are disjoint in their planar interiors. Together with the
participating ridge bands and the exposed Base perimeter, they cover the
Shape surface without unintended gaps. Region boundaries are derived from
existing registered Feature boundaries, not from independent offsets.
A configured geometry that produces crossed boundaries, negative area, or
an impossible nondegenerate region is invalid.

#### Physical Components and Foreground Precedence

Surface Regions represent printable material, not merely SVG paint. In the
raised style, their background material occupies `Z = 0` through
`Z = shape_base_raise` within their respective X/Y regions. Raised Artwork,
Border Labels, QR geometry, and other participating foreground components
retain their existing Z placement above that surface. The assembled Base envelope remains complete, but its material is
partitioned rather than duplicated wherever Surface Regions have distinct
colors. The exposed perimeter outside an inset Outer Ridge remains Base
material wherever it is not occupied by another structural partition.

Base participation is determined by the residual structural material after
all applicable full-depth material partitions and subtractive features have
been accounted for, not by the presence or absence of any individual Feature.
If the residual Base is empty, omit its mesh and manifest entry; the remaining
structural components retain their independent packaging colors. If residual
material exists, manufacture it within the registered boundary. This applies
to combined Artwork Region Fill and Border Fill as well as either region alone,
and to raised and inlaid styles and all supported Shape geometries. Raised
foreground alone does not remove underlying material. Preserve the intended
assembled structural footprint, including intentional Hole subtraction, with
no overlapping full-depth partitions or unintended gaps. Empty residual Base
is a valid geometric outcome, not permission to ignore unrelated rendering
errors. Packaging must accept valid structural partitions without a component
named Base.

In the inlaid style, region material occupies `Z = 0` through
`Z = shape_base_raise`, partitioned from the Base and other inlaid components.
Foreground Artwork, Border Labels, QR dark/light regions, and ridges take
precedence within their own occupied X/Y footprints; their full-depth
material replaces the background there. The same occupied footprints must
not be duplicated as overlapping printable volumes.

In either style, enclosed empty spaces within glyphs and incorporated
Artwork, including counters, remain background-region material rather than
through-holes. The complete background region is defined independently of
foreground participation. A participating Hole remains subtractive across
all intersecting components.

A Surface Region may resolve to the same physical color as the Base or
another adjacent region. Equivalent same-color material may be represented
by shared printable geometry when that preserves required semantic and
manufacturing identity; equal colors must not introduce duplicate volumes.

The existing Artwork Fill controlled by `shape_artwork_fill_raise` and
`shape_artwork_fill_color` remains a separate optional feature. When it
participates, its existing envelope-based X/Y region and raised-style Z
height are preserved. In the raised style, Artwork Fill is layered above the Artwork Region Fill
at `Z = shape_base_raise`; it does not subtract the full-depth background
underneath it. In the inlaid style, its full-depth material replaces the
background over its occupied footprint. Neither style duplicates physical
volumes.
The new Artwork Region Fill neither activates Artwork Fill nor changes its
participation, raise, or color semantics.

Surface Region identities are retained through registered composition and
physical dimensionalization for Package color assignment. The canonical SVG represents their actual planar boundaries and the
foreground footprints needed to distinguish their material partitions,
without treating them as an opaque, unpartitioned solid Base or introducing
extra construction geometry. A raised foreground layered above a Surface
Region does not remove the underlying full-depth region from the 3MF; SVG
may express its visible foreground footprint without implying a physical
through-cut.

### Perimeter

Perimeter is a first-class registered planar Shape region. Its outer
boundary is the authoritative complete Shape boundary; its inner boundary
is the inward offset specified by `shape_perimeter_width` in physical
millimeters. It is independent of Outer Ridge participation. Circle,
square and regular-polygon geometry use the same registered perpendicular
offset convention as Outer Ridge. Compose converts millimeters to
registered coordinates using `shape_size`.

Width must be a finite nonnegative number (not a Boolean). Zero means no
Perimeter component. A positive width must leave a nondegenerate interior;
the combined Perimeter and Outer Ridge widths must also leave an interior.
The complete Shape envelope, `shape_size`, and manufacturing cut contour
are unchanged.

When present, the Outer Ridge begins at the Perimeter inner boundary.
Otherwise, labels, Inner Ridge, Border Fill and Artwork Region Fill use
the Perimeter inner boundary as their available outer reference, subject
to existing precedence for participating inner structural features.
Artwork and QR placement consequently use the remaining registered
interior.

Compose persists the boundary as `perimeter-inner-boundary`, and its
manifest records the `perimeter` region's outer and inner boundaries.
An enabled ridge retains its existing outer-boundary identity at the
same registered coordinates.

`shape_perimeter_fill_color` is an independent logical SVG catalog color.
The default empty string leaves this region unpainted (transparent).
A nonempty value must identify a catalog color; Compose emits a stable
`perimeter` compound path with even-odd fill and no stroke only when the
width is positive and a color is selected. This is not a separate CUT
contour. The fill color does not define geometry or physical material.
Perimeter Z-height, Base partitioning, and independent printable
components remain deferred.

#### Legacy inset compatibility

`shape_outer_ridge_inset` is deprecated but accepted. When no explicit
`shape_perimeter_width` is resolved, the effective width derives from the
old inset if a positive-width Outer Ridge participates; otherwise the
effective width is zero, preserving the previously inactive inset.
The legacy default is zero. When a participating ridge has a nonzero
legacy inset, an explicit unequal effective Perimeter width (including
zero) is rejected as conflicting. Equal values are accepted, and zero
legacy inset is treated as absent. With no ridge, the old inset remains
inactive and an explicit Perimeter width is independent.

Migrate an active inset by replacing its key with `shape_perimeter_width`
at the same configuration scope. Remove an inactive legacy inset rather
than renaming it unless a new, independent Perimeter is intended.
Configurations are not automatically rewritten. Existing active legacy
insets retain the unpainted SVG band and Base material in 3MF.

### Outer Ridge

The Outer Ridge Feature provides an optional perimeter ridge within the complete assembled Shape envelope.

#### Parameters and Participation

A Shape may contain an outer ridge.

The ridge is controlled by:

```text
shape_outer_ridge_width
shape_perimeter_width
shape_outer_ridge_raise
shape_outer_ridge_style
shape_outer_ridge_color
```

The supported ridge styles are:

```text
integrated
separate
```

The ridge follows the boundary of the selected Shape geometry.

For polygon geometry, the ridge follows the configured regular polygon
after its side count, rotation, and registered normalization have been
applied.

Ridge width is measured inward from the Outer Ridge outer boundary.

The Outer Ridge starts at the inner Perimeter boundary, or at the
complete Shape boundary when the Perimeter width is zero. The exposed
Perimeter remains Base material in physical realization. Its SVG fill
is independently configurable as described in Perimeter.

For polygon geometry, both Perimeter and ridge widths are perpendicular
distances between corresponding parallel polygon edges. The ridge outer
boundary is offset from the complete Shape boundary by
`shape_perimeter_width`; its inner boundary is a further
`shape_outer_ridge_width` inward.

The inner ridge boundary therefore consists of edges parallel to the
corresponding outer polygon edges.

The ridge does not increase:

```text
shape_size
```

Ridge existence is determined solely by:

```text
shape_outer_ridge_width
```

An outer ridge exists when:

```text
shape_outer_ridge_width > 0
```

An outer ridge does not exist when:

```text
shape_outer_ridge_width = 0
```

A negative outer-ridge width is invalid.

When the ridge does not exist, ridge inset, raise, style, and color do not
alter the produced ridge geometry.

`shape_outer_ridge_raise` does not determine whether a ridge exists.

The default outer-ridge raise is:

```text
1 mm
```

for both integrated and separate ridge styles.

For `shape_raise_style = "raised"`, ridge raise is measured relative to the top surface of the Base.

Under the raised style, the complete assembled ridge height is therefore:

```text
shape_base_raise + shape_outer_ridge_raise
```

for both ridge styles.

Ridge raise may be positive, zero, or negative.

A positive ridge raise places the ridge top above the base top.

A zero ridge raise places the ridge top flush with the base top.

A negative ridge raise places the ridge top below the base top.

The minimum valid ridge raise is:

```text
-shape_base_raise
```

so that:

```text
shape_base_raise + shape_outer_ridge_raise >= 0
```

A ridge raise less than:

```text
-shape_base_raise
```

is invalid because it would imply a negative physical ridge height.

`shape_outer_ridge_width` and `shape_perimeter_width` are physical
dimensions measured in millimeters. A participating ridge requires a
nondegenerate outer and inner boundary after both offsets. Invalid inset
and width combinations, including those that collapse the interior, are
rejected explicitly.

When ridge geometry must participate in registered composition before
physical dimensionalization, its physical width is converted to a
relative registered-space width using the relationship between:

```text
shape_outer_ridge_width
shape_size
```

For example, a 5 mm ridge with a 2 mm inset on a 100 mm Shape
starts 0.02 registered Shape units inside the Shape boundary and extends
a further 0.05 registered units inward.

For polygon geometry, this registered inset is measured perpendicular to
each polygon edge rather than by subtracting the same value from each
vertex coordinate or circumradius.

This conversion does not assign physical dimensions to the registered
coordinate system. It expresses physical Shape policy as a relative
relationship within registered Shape space.

#### Raise-Style Dimensionalization

With `shape_raise_style = "raised"`, the Outer Ridge uses the raised-style Z
semantics defined by the Integrated and Separate Outer Ridge subsections below.

With `shape_raise_style = "inlaid"`, a participating Outer Ridge is a
full-depth physical partition of the Shape perimeter region:

```text
Z = 0 through shape_base_raise
```

The corresponding Outer-Ridge region is removed from the Base so that Outer
Ridge and Base material do not overlap. Under the inlaid policy, a participating
Outer Ridge therefore remains a distinct semantic and printable component
through the complete Base thickness regardless of whether its resolved
`shape_outer_ridge_style` is `integrated` or `separate`. The style retains its
resolved value and its raised-style semantics, but it does not cause an inlaid
Outer Ridge to extend above or below the flat Shape faces or to overlap Base
material.

`shape_outer_ridge_raise` likewise retains its resolved value and raised-style
meaning but does not determine the physical Z extent of an inlaid Outer Ridge.
Outer-Ridge participation, X/Y boundaries, registered interior geometry,
semantic identity, and Package color policy are unchanged by raise style.

#### Integrated Outer Ridge

With:

```text
shape_outer_ridge_style = integrated
```

the ridge is structurally integrated with the base.

The complete assembled Base envelope retains the Shape X/Y extent;
Base-colored material is limited by any independently colored Surface
Regions. The ridge occupies the perimeter region between:

```text
the inset Outer Ridge outer boundary
```

and:

```text
the ridge inner boundary
```

With `shape_raise_style = "raised"`, the dimensionalized integrated ridge is
partitioned according to its relationship to the top of the Base.

The base material occupies the integrated ridge region from:

```text
Z = 0
```

through the lesser of:

```text
shape_base_raise
```

and:

```text
shape_base_raise + shape_outer_ridge_raise
```

When:

```text
shape_outer_ridge_raise > 0
```

the assembled Base envelope, including its Surface Region material
partitions, retains the complete Shape X/Y extent through:

```text
Z = shape_base_raise
```

and the portion of the ridge above the base occupies:

```text
Z = shape_base_raise
```

through:

```text
Z = shape_base_raise + shape_outer_ridge_raise
```

Only this portion above the base is represented using the independently
assigned outer-ridge color.

Conceptually, for:

```text
shape_base_raise = 2
shape_outer_ridge_raise = 1
```

the integrated structure has:

```text
base -> Z = 0 through 2
ridge color -> perimeter from Z = 2 through 3
```

When:

```text
shape_outer_ridge_raise = 0
```

the ridge top is flush with the top of the base.

The ridge's registered X/Y region continues to exist, but there is no
physical ridge-color volume above the base. The complete dimensionalized ridge structure is therefore background
material (Base color or the applicable Surface Region color) through:

```text
Z = shape_base_raise
```

When:

```text
shape_outer_ridge_raise < 0
```

the ridge top lies below the top surface of the base while the ridge's
registered X/Y region continues to exist.

The integrated perimeter then occupies base material from:

```text
Z = 0
```

through:

```text
Z = shape_base_raise + shape_outer_ridge_raise
```

while the interior base continues through:

```text
Z = shape_base_raise
```

No independently colored ridge volume is produced because no portion of
the integrated ridge extends above the base top.

Conceptually, for:

```text
shape_base_raise = 2
shape_outer_ridge_raise = -0.5
```

the integrated structure has:

```text
interior base -> Z = 0 through 2
perimeter base -> Z = 0 through 1.5
ridge-color volume -> none
```

The base and integrated ridge belong to the same assembled structural
geometry.

Their color assignments remain independent semantic properties. An
integrated ridge may therefore be assigned a color different from the
base, but that ridge color applies only to physical ridge geometry above
the base top.

#### Separate Outer Ridge

With:

```text
shape_outer_ridge_style = separate
```

the ridge is an independently printable structural component.

The ridge retains its own outer boundary inset from the complete Shape
boundary by `shape_perimeter_width`. The exposed outer perimeter remains
Base material.

Its inner boundary is inset from the ridge outer boundary by:

```text
shape_outer_ridge_width
```

The assembled Base envelope occupies the exposed outer perimeter and the region
inside the ridge inner boundary, with Surface Region material partitions
inside that boundary. The separate ridge occupies the intervening band.
The Base and separate ridge therefore occupy complementary, nonoverlapping
X/Y regions; with a nonzero inset the Base may have disconnected X/Y
regions but retains the complete assembled Shape envelope.

With `shape_raise_style = "raised"`, the separately printable Base occupies:

```text
Z = 0
```

through:

```text
Z = shape_base_raise
```

and the separately printable ridge occupies:

```text
Z = 0
```

through:

```text
Z = shape_base_raise + shape_outer_ridge_raise
```

The separate ridge therefore uses the same complete assembled ridge
height as the corresponding integrated ridge.

Conceptually, for:

```text
shape_base_raise = 2
shape_outer_ridge_raise = 1
```

the separate structure has:

```text
base   -> Z = 0 through 2
ridge  -> Z = 0 through 3
```

For:

```text
shape_base_raise = 2
shape_outer_ridge_raise = 0
```

the separate structure has:

```text
base   -> Z = 0 through 2
ridge  -> Z = 0 through 2
```

For:

```text
shape_base_raise = 2
shape_outer_ridge_raise = -0.5
```

the separate structure has:

```text
base   -> Z = 0 through 2
ridge  -> Z = 0 through 1.5
```

At the minimum valid raise:

```text
shape_outer_ridge_raise = -shape_base_raise
```

the separate ridge has zero physical height.

The ridge remains semantically defined by its nonzero width even though
its dimensionalized physical volume is zero.

The separate ridge may be assigned a printing color independently from
the base.

Its default color is the base color.

#### Ridge Equivalence

For otherwise identical Shape parameters, including the same inset, changing:

```text
shape_outer_ridge_style
```

between:

```text
integrated
separate
```

does not change:

- the complete Shape outer envelope;
- the ridge outer boundary;
- the ridge inner boundary;
- the registered interior region;
- the complete assembled ridge height;
- the intended complete assembled physical geometry.

It changes the partitioning of that geometry into structural regions and
independently printable components.

For example, for a 100 mm square with:

```text
shape_outer_ridge_width = 5
```

both ridge styles at zero inset have:

```text
complete outer envelope = 100 mm × 100 mm
ridge inner envelope    = 90 mm × 90 mm
```

With an integrated ridge:

```text
base outer envelope = 100 mm × 100 mm
```

because the ridge region is integrated with the full-envelope base.

With a separate ridge:

```text
base outer envelope = 90 mm × 90 mm
```

because the independently printable ridge occupies the surrounding 5 mm
perimeter region. With a positive inset, the Base additionally retains the
exposed outer perimeter; the ridge no longer reaches the Shape boundary.

The union of the separate base and separate ridge corresponds to the
same intended assembled structural geometry as the integrated
construction for the same dimensional parameters.

#### Ridge Color

The outer ridge has a color assignment independent from its structural
style.

The ridge color is controlled by:

```text
shape_outer_ridge_color
```

The default outer-ridge color is the base color.

A ridge may be assigned a color different from the base regardless of
whether its style is:

```text
integrated
```

or:

```text
separate
```

Ridge style therefore describes structural partitioning and does not
determine color.

Likewise, color does not determine whether a ridge is structurally
integrated or separate.

When the ridge does not exist because:

```text
shape_outer_ridge_width = 0
```

its color has no effect on produced ridge geometry.

#### Interior Region

When the Outer Ridge participates, its inside boundary is available as a
registered Shape interior boundary.

Outer-Ridge raise and structural style do not change this registered boundary.

Other participating Features may define a more interior boundary according to
their own Feature contracts.

The resulting registered interior region provides the Shape coordinate space
into which registered Artwork is fitted.

Ridge existence for purposes of determining the interior region depends
only on:

```text
shape_outer_ridge_width > 0
```

The same ridge inner boundary is used for integrated and separate ridge
styles.

Changing ridge style therefore does not change the registered area
available for Artwork.

Changing ridge raise likewise does not change the registered area
available for Artwork.

An outer ridge reduces the registered area available for Artwork without
changing the registered outer Shape envelope or the physical value of:

```text
shape_size
```

The registered interior region provides the common Shape coordinate
space into which registered Artwork is fitted.

#### Interaction With Base

Without a separately printable Outer Ridge, the assembled Base envelope
occupies the complete Shape X/Y extent. Its Base-colored material excludes
any differently colored Surface Region partitions.

With a separately printable Outer Ridge, the assembled Base envelope occupies
the region inside the ridge's inner boundary and, when inset is positive,
the exposed outer perimeter. The latter remains Base-colored; the former
is partitioned by participating Surface Regions.
The separately printable ridge partitions the Base without reducing the
complete assembled Shape envelope.

The Base may be assigned a printing color. The Outer Ridge defaults to the Base color but may be assigned a different color independently.

#### Outer Ridge Invariants

A conforming Outer Ridge Feature satisfies the following:

1. An Outer Ridge follows the selected Shape boundary.
2. Outer-Ridge inset is measured inward from the complete Shape boundary to the ridge outer boundary; ridge width is measured inward from that ridge outer boundary.
3. For polygon geometry, both inset and width are perpendicular distances between corresponding polygon edges.
4. The Outer Ridge lies within the Shape boundary and does not increase `shape_size`.
5. Outer-Ridge existence is determined solely by `shape_outer_ridge_width`.
6. Zero Outer-Ridge width disables the Outer Ridge.
7. Positive Outer-Ridge width defines an Outer Ridge regardless of `shape_outer_ridge_raise`.
8. Negative Outer-Ridge width is invalid.
9. The default Outer-Ridge raise is 1 mm for both ridge styles.
10. With shape_raise_style = "raised", Outer-Ridge raise is measured relative to the top of the Base.
11. With `shape_raise_style = "raised"`, the complete assembled ridge height is `shape_base_raise + shape_outer_ridge_raise` for both ridge styles.
12. Outer-Ridge raise may be zero.
13. Outer-Ridge raise may be negative down to `-shape_base_raise`.
14. With shape_raise_style = "raised", Outer-Ridge raise less than `-shape_base_raise` is invalid.
15. An existing Outer Ridge may be integrated with the Base or partitioned as a separately printable structural component.
16. With an integrated Outer Ridge, the assembled Base envelope retains the complete Shape X/Y extent, with nonoverlapping Surface Region material partitions where applicable.
17. With a separate Outer Ridge, its outer boundary is inset from the Shape boundary and the assembled Base envelope occupies both the region inside its inner boundary and any exposed outer perimeter, subject to Surface Region material partitions.
18. A separate Outer Ridge and its Base occupy complementary, nonoverlapping X/Y regions.
19. With `shape_raise_style = "raised"`, a separate Outer Ridge occupies Z from zero through `shape_base_raise + shape_outer_ridge_raise`.
20. Integrated and separate ridge styles preserve the same complete Shape envelope, ridge boundaries, registered interior region, and intended assembled ridge height for otherwise identical Shape parameters.
21. The innermost existing ridge boundary defines the available registered interior region; when no ridge exists, the registered Shape boundary defines the interior region.
22. Ridge raise does not change the registered ridge inner boundary or registered interior region.
23. The default Outer-Ridge color is the resolved Base color.
24. An explicitly configured Outer-Ridge color overrides its derived Base-color default.
25. Outer-Ridge color is independent from Outer-Ridge structural style.
26. An integrated Outer Ridge may have a color different from the Base.
27. A separate Outer Ridge may have a color different from the Base.
28. Outer-Ridge style does not change the physical Z origin or raise of incorporated Artwork or Artwork fill.
29. Shape Extrude does not assign physical color to Outer-Ridge components.
30. Shape Package applies the Outer Ridge's physical color policy.
31. Changing only `shape_outer_ridge_color` does not by itself change Shape Structure, Compose, or Extrude geometry.
32. With `shape_raise_style = "inlaid"`, a participating Outer Ridge spans `Z = 0` through `Z = shape_base_raise`.
33. Inlaid Outer-Ridge material occupies a nonoverlapping physical partition of the Shape rather than layering on or overlapping the Base.
34. An inlaid Outer Ridge remains a distinct printable component through the complete Base thickness regardless of whether `shape_outer_ridge_style` resolves to `integrated` or `separate`.
35. `shape_outer_ridge_raise` and `shape_outer_ridge_style` retain their resolved values and raised-style meanings but do not change the full-depth Z extent or nonoverlapping Base partition of an inlaid Outer Ridge.
36. The effective Perimeter width defaults to the legacy active inset or zero.
37. A positive Perimeter width reserves the outer region without changing the complete Shape envelope; physical material remains Base.
38. Zero ridge width disables the ridge regardless of inset.
39. Invalid inset and ridge-width combinations are rejected rather than producing collapsed or overlapping regions.

### Inner Ridge

The Inner Ridge Feature provides an optional ridge inset from the perimeter of the Shape.

The Inner Ridge is a Shape-owned component. With `shape_raise_style = "raised"`, it layers on top of the Base. With `shape_raise_style = "inlaid"`, its X/Y region becomes a full-depth physical partition of the Shape. Unlike a separate Outer Ridge, Inner-Ridge participation does not change the registered X/Y extent of the Base.

#### Parameters and Participation

The Inner Ridge is controlled by:

```text
shape_inner_ridge_width
shape_inner_ridge_raise
shape_inner_to_outer_ridge_dist
shape_inner_ridge_color
```

Inner-Ridge existence is determined solely by:

```text
shape_inner_ridge_width
```

An Inner Ridge exists when:

```text
shape_inner_ridge_width > 0
```

The default is:

```text
0
```

 The Inner Ridge does not participate by default.


An Inner Ridge does not exist when:

```text
shape_inner_ridge_width = 0
```

A negative Inner-Ridge width is invalid.

When the Inner Ridge does not exist, its raise, position, and color do not cause Inner-Ridge geometry to be produced.

`shape_inner_ridge_raise` does not determine whether an Inner Ridge exists.

The Inner Ridge may participate whether or not an Outer Ridge exists.

#### Geometry

The Inner Ridge follows the boundary of the selected Shape geometry.

For circle geometry, the Inner Ridge is a concentric circular band.

For square geometry, the Inner Ridge follows the corresponding inset square boundary.

For polygon geometry, the Inner Ridge follows the configured regular polygon after its side count, rotation, and registered normalization have been applied.

Inner-Ridge width is measured inward from the outer boundary of the Inner Ridge.

For polygon geometry, Inner-Ridge width is the perpendicular distance from each outer Inner-Ridge edge to its corresponding inner Inner-Ridge edge.

The inner and outer boundaries of the Inner Ridge therefore follow the same Shape geometry and remain registered with the Shape.

`shape_inner_ridge_width` is a physical dimension measured in millimeters.

When Inner-Ridge geometry must participate in registered composition before physical dimensionalization, its physical dimensions are converted to relative registered-space relationships using `shape_size`.

This conversion does not assign physical dimensions to the registered coordinate system. It expresses physical Shape policy as relative relationships within registered Shape space.

#### Position

The position of the Inner Ridge is controlled by:

```text
shape_inner_to_outer_ridge_dist
```

`shape_inner_to_outer_ridge_dist` is a physical dimension measured in millimeters.

It must be greater than or equal to:

```text
0
```

The default value is:

```text
10
```

A negative `shape_inner_to_outer_ridge_dist` is invalid.

The reference boundary used to position the Inner Ridge depends on whether an Outer Ridge participates.

When an Outer Ridge exists, `shape_inner_to_outer_ridge_dist` is measured inward from:

```text
the inside boundary of the Outer Ridge
```

to:

```text
the outside boundary of the Inner Ridge
```

Conceptually:

```text
Shape boundary
│
│<-- Outer Ridge -->│
                    │<-- distance -->│
                                      │<-- Inner Ridge -->│
                    ↑                 ↑
             inside boundary    outside boundary
              of Outer Ridge     of Inner Ridge
```

When no Outer Ridge exists, `shape_inner_to_outer_ridge_dist` is measured inward from:

```text
the outside boundary of the Base
```

to:

```text
the outside boundary of the Inner Ridge
```

Conceptually:

```text
Shape/Base boundary
│
│<------ distance ------>│
                          │<-- Inner Ridge -->│
↑                         ↑
outside boundary     outside boundary
    of Base           of Inner Ridge
```

The Inner Ridge may therefore participate independently of Outer-Ridge participation.

A distance of zero is valid.

When an Outer Ridge exists and:

```text
shape_inner_to_outer_ridge_dist = 0
```

the outside boundary of the Inner Ridge is adjacent to the inside boundary of the Outer Ridge.

When no Outer Ridge exists and:

```text
shape_inner_to_outer_ridge_dist = 0
```

the outside boundary of the Inner Ridge coincides with the outside boundary of the Base.

A zero distance permits boundary adjacency but does not permit geometric overlap.

#### Raise

The physical raise of the Inner Ridge is controlled by:

```text
shape_inner_ridge_raise
```

`shape_inner_ridge_raise` is a physical dimension measured in millimeters relative to the top surface of the Base.

It must be greater than or equal to:

```text
0
```

The default value is:

```text
1
```


A negative Inner-Ridge raise is invalid.

A positive Inner-Ridge raise places the Inner-Ridge top above the Base top.

A zero Inner-Ridge raise places the Inner-Ridge top flush with the Base top.

With `shape_raise_style = "raised"`, a participating Inner Ridge has complete assembled height:

```text
shape_base_raise + shape_inner_ridge_raise
```

With `shape_raise_style = "raised"`, the Inner Ridge layers on top of the Base.

The assembled background remains present beneath the Inner Ridge and retains its complete X/Y extent, partitioned into Base and Surface Region material as applicable.

The Inner Ridge therefore behaves structurally like an integrated ridge rather than partitioning a separate X/Y region from the Base.

With `shape_raise_style = "inlaid"`, a participating Inner Ridge instead spans:

```text
Z = 0 through shape_base_raise
```

The corresponding Inner-Ridge region is removed from the Base so that the
Inner-Ridge component and Base material do not overlap.
`shape_inner_ridge_raise` retains its resolved value and raised-style meaning but
does not determine the physical Z extent of an inlaid Inner Ridge.

With shape_raise_style = "raised", for:

```text
shape_inner_ridge_raise > 0
```

the Base occupies:

```text
Z = 0
```

through:

```text
Z = shape_base_raise
```

and the Inner-Ridge component occupies its registered X/Y region above the Base from:

```text
Z = shape_base_raise
```

through:

```text
Z = shape_base_raise + shape_inner_ridge_raise
```

For:

```text
shape_inner_ridge_raise = 0
```

the Inner Ridge remains semantically defined by its positive width even though it contributes no physical volume above the Base.

#### Interior Region

The Inner Ridge participates in determining the registered interior region available for incorporated Artwork.

The innermost participating ridge boundary defines the available registered Shape interior region.

When an Inner Ridge exists, the interior region is bounded by:

```text
the inside boundary of the Inner Ridge
```

When no Inner Ridge exists but an Outer Ridge exists, the interior region is bounded by:

```text
the inside boundary of the Outer Ridge
```

When neither an Inner Ridge nor an Outer Ridge exists, the interior region is bounded by:

```text
the outside boundary of the Base
```

Conceptually:

```text
if Inner Ridge exists:
    interior boundary = inside boundary of Inner Ridge
elif Outer Ridge exists:
    interior boundary = inside boundary of Outer Ridge
else:
    interior boundary = outside boundary of Base
```

Inner-Ridge raise does not change the registered Inner-Ridge boundaries or the registered interior region.

The resulting registered interior region provides the Shape coordinate space into which registered Artwork is fitted.

#### Ridge Color

The Inner Ridge has a physical printing-color assignment independent from its geometry.

The Inner-Ridge color is controlled by:

```text
shape_inner_ridge_color
```

The default Inner-Ridge color is the resolved Base color:

```text
shape_inner_ridge_color = shape_base_color
```

The default is derived from the resolved value of `shape_base_color` rather than being an independent literal color default.

An explicitly configured `shape_inner_ridge_color` overrides this derived default.

When the Inner Ridge does not participate because:

```text
shape_inner_ridge_width = 0
```

its color has no effect on the produced artifact.

Inner-Ridge color is packaging policy.

Shape Structure, Compose, and Extrude preserve the semantic component identity required for downstream Inner-Ridge color assignment but do not assign its physical printing color.

Shape Package applies the resolved Inner-Ridge physical color.

Changing only `shape_inner_ridge_color` does not by itself change Shape Structure, Compose, or Extrude geometry.

#### Interaction With Outer Ridge

Inner-Ridge participation is independent of Outer-Ridge participation.

An Inner Ridge may therefore exist:

- with an integrated Outer Ridge;
- with a separate Outer Ridge;
- without an Outer Ridge.

When an Outer Ridge participates, its inside boundary is the reference boundary from which `shape_inner_to_outer_ridge_dist` positions the outside boundary of the Inner Ridge.

The Outer-Ridge structural style does not change this positioning rule because integrated and separate Outer Ridges preserve the same Outer-Ridge boundaries for otherwise identical Shape parameters.

The Inner Ridge does not alter the Outer Ridge's outer boundary, inner boundary, width, raise, structural style, or color policy.

The Inner Ridge and Outer Ridge remain distinct semantic components.

#### Interaction With Base

With `shape_raise_style = "raised"`, the Inner Ridge layers on top of the Base.
It does not remove, partition, or reduce the Base X/Y geometry, and the Base
remains present beneath the Inner Ridge.

With `shape_raise_style = "inlaid"`, the Inner-Ridge X/Y region is removed from
the Base through the complete Base thickness and occupied by the distinct
Inner-Ridge component.

The Inner Ridge may have a physical printing color different from the Base under either raise style. Raise style changes physical dimensionalization, not Inner-Ridge color policy.

#### Interaction With Artwork

When the Inner Ridge participates, its inside boundary becomes the available registered interior boundary used for Artwork placement.

The existing Shape Artwork-placement policy then operates within that reduced registered interior region.

The Inner Ridge does not otherwise alter the Artwork fitting algorithm, Artwork registration, Artwork physical raise, or Artwork-fill dimensionalization.

Inner-Ridge raise does not alter Artwork placement because Artwork placement is determined from the registered Inner-Ridge boundary rather than its physical Z height.

#### Product Participation

A participating Inner Ridge contributes Shape-owned geometry to the dimensionalized Shape.

The Inner Ridge remains a separate semantic component from the Base through Shape Extrude and Package.

Shape Extrude establishes its physical geometry and preserves its component identity but does not assign its physical printing color.

Shape Package applies the resolved `shape_inner_ridge_color`.

The Inner Ridge participates in the final packaged 3MF when its dimensionalized geometry has physical volume.

#### Inner Ridge Invariants

A conforming Inner Ridge Feature satisfies the following:

1. An Inner Ridge follows the selected Shape geometry.
2. Inner-Ridge participation is determined solely by `shape_inner_ridge_width`.
3. Zero Inner-Ridge width disables the Inner Ridge.
4. Positive Inner-Ridge width defines an Inner Ridge regardless of `shape_inner_ridge_raise`.
5. Negative Inner-Ridge width is invalid.
6. Inner-Ridge width is measured inward from the outside boundary of the Inner Ridge.
7. For polygon geometry, Inner-Ridge width is the perpendicular distance between corresponding outer and inner Inner-Ridge edges.
8. An Inner Ridge may participate whether or not an Outer Ridge participates.
9. `shape_inner_to_outer_ridge_dist` positions the outside boundary of the Inner Ridge.
10. When an Outer Ridge participates, `shape_inner_to_outer_ridge_dist` is measured from the inside boundary of the Outer Ridge to the outside boundary of the Inner Ridge.
11. When no Outer Ridge participates, `shape_inner_to_outer_ridge_dist` is measured from the outside boundary of the Base to the outside boundary of the Inner Ridge.
12. `shape_inner_to_outer_ridge_dist` must be greater than or equal to zero.
13. A zero `shape_inner_to_outer_ridge_dist` permits boundary adjacency but not geometric overlap.
14. `shape_inner_ridge_raise` is measured relative to the top of the Base.
15. `shape_inner_ridge_raise` must be greater than or equal to zero.
16. A zero Inner-Ridge raise is valid.
17. A negative Inner-Ridge raise is invalid.
18. With `shape_raise_style = "raised"`, the complete assembled Inner-Ridge height is `shape_base_raise + shape_inner_ridge_raise`.
19. With `shape_raise_style = "raised"`, the Inner Ridge layers on top of the Base and does not partition or reduce the Base X/Y geometry.
20. When an Inner Ridge participates, its inside boundary defines the available registered interior region.
21. When no Inner Ridge participates but an Outer Ridge participates, the Outer Ridge's inside boundary defines the available registered interior region.
22. When neither ridge participates, the outside boundary of the Base defines the available registered interior region.
23. Inner-Ridge raise does not change the registered Inner-Ridge boundaries or registered interior region.
24. The default Inner-Ridge color is the resolved Base color.
25. An explicitly configured `shape_inner_ridge_color` overrides its derived Base-color default.
26. Inner-Ridge color does not determine Inner-Ridge participation or geometry.
27. Shape Extrude does not assign physical color to Inner-Ridge geometry.
28. Shape Package applies the Inner Ridge's physical color policy.
29. Changing only `shape_inner_ridge_color` does not by itself change Shape Structure, Compose, or Extrude geometry.
30. The Inner Ridge and Outer Ridge remain distinct semantic components when both participate.
31. Outer-Ridge style does not change the Inner-Ridge positioning reference when an Outer Ridge participates.
32. Inner-Ridge participation does not otherwise change the existing Artwork fitting algorithm, Artwork registration, Artwork physical raise, or Artwork-fill dimensionalization.
33. With `shape_raise_style = "inlaid"`, a participating Inner Ridge spans `Z = 0` through `Z = shape_base_raise`.
34. Inlaid Inner-Ridge material occupies a nonoverlapping physical partition of the Shape rather than layering on or overlapping the Base.
35. `shape_inner_ridge_raise` retains its resolved value but does not determine the physical Z extent of an inlaid Inner Ridge.

### Border Labels

Border Labels are optional Shape-owned Features that place text along the perimeter of the Shape.

The Feature provides two independently participating components:

- `top_border_label`
- `bottom_border_label`

The two labels occupy the same physical lettering band and share the geometric constraints and fitting process defined below, while permitting independently resolved font families and maximum arc spans.

Each participating label remains a distinct semantic component through Shape composition, extrusion, and packaging. The two labels may therefore have independent extrusion dimensions and independent packaged colors.

Border Labels do not cause any other Shape Feature to participate.

In particular, Border Labels do not cause the Inner Ridge to participate. Inner Ridge participation remains determined solely by `shape_inner_ridge_width`.


#### Parameters

Border Labels use shared parameters for the physical geometry of their
common lettering band and for typography defaults.

The shared parameters are:

```text
shape_border_label_width
shape_border_label_max_glyph_height
shape_border_label_arc_degrees
shape_border_label_end_margin
shape_border_label_font_family
```

The Top Border Label additionally uses:

```text
shape_top_border_label_text
shape_top_border_label_font_family
shape_top_border_label_arc_degrees
shape_top_border_label_raise
shape_top_border_label_color
```

The Bottom Border Label additionally uses:

```text
shape_bottom_border_label_text
shape_bottom_border_label_font_family
shape_bottom_border_label_arc_degrees
shape_bottom_border_label_raise
shape_bottom_border_label_color
```

The shared font-family and arc-span parameters provide defaults for both
labels. The corresponding position-specific parameters are optional
overrides.

For each label, an explicitly configured position-specific value takes
precedence over the resolved shared value. When no position-specific
override is configured, that label inherits the resolved shared value.

An absent position-specific override is not an independent Model default
that masks an Artifact-level or Realization-level shared setting.

Each parameter otherwise follows the normal Model, Artifact, and
Realization configuration precedence.

The resolved common glyph height is derived from the configured maximum
glyph height and the text-fitting rules below. It is not independently
configured.



#### Defaults

The Shape Model configuration defines the default values for Border Label
width, maximum glyph height, shared arc span, end margin, shared font
family, label text, and label raises.

The position-specific font-family and arc-span parameters have no
independent effective defaults. In the absence of explicit overrides,
they inherit their corresponding resolved shared values.

Consequently, changing a shared font-family or arc-span setting at the
Artifact or Realization level also changes the effective value for each
label that does not have a position-specific override.

The default Top and Bottom Border Label texts are empty, so neither
Border Label participates by default.

The default Top and Bottom Border Label colors are derived from
the resolved shared label color:

```text
shape_top_border_label_color = shape_label_color
shape_bottom_border_label_color = shape_label_color
```

The position-specific label colors have no independent literal
defaults. In the absence of explicit overrides, both inherit the
resolved `shape_label_color`, whose Model default is `black`.

An explicitly configured `shape_top_border_label_color` or
`shape_bottom_border_label_color` overrides the corresponding
derived shared-label-color default.

Changing `shape_base_color` does not implicitly change either
Border Label color.

Configurable literal Model defaults are authoritative in the Model
configuration, not duplicated in this Feature contract.


#### Participation

The Top Border Label participates when `shape_top_border_label_text` contains non-whitespace text.

The Bottom Border Label participates when `shape_bottom_border_label_text` contains non-whitespace text.

The labels participate independently.

An absent Top Border Label does not prevent the Bottom Border Label from participating.

An absent Bottom Border Label does not prevent the Top Border Label from participating.

When neither label participates, Border Labels have no effect on Shape geometry or products.

#### Reference Boundary

Both Border Labels are positioned relative to the same outer reference boundary.

The reference boundary is:

```text
if Outer Ridge participates:
    inside boundary of Outer Ridge
else:
    outside boundary of Base
```

This rule is independent of `shape_outer_ridge_style`.

For otherwise identical Shape parameters, integrated and separate Outer Ridge styles preserve the same relevant ridge boundaries and therefore produce the same Border Label reference boundary.

#### Border Width

`shape_border_label_width` is a physical distance in millimeters.

It defines the clear border on both sides of the common lettering band.

It must be greater than or equal to zero.

The outer border extends inward from the reference boundary to the Bottom Border Label baseline.

The inner border extends inward from the Top Border Label baseline toward the Shape interior.


#### Common Glyph Height

The Top Border Label and Bottom Border Label share one resolved physical
glyph-height allocation, even when they use different font families.

`shape_border_label_max_glyph_height` defines the maximum physical
glyph-height allocation permitted for the common lettering band.

It must be greater than zero when either Border Label participates.

The resolved common glyph height must not exceed
`shape_border_label_max_glyph_height`.

Each participating label is measured using its own resolved font family
and expanded text.

A candidate common glyph height determines the physical lettering-band
geometry and the baseline paths for both labels.

For each participating label, the font size needed to render its glyphs
at that candidate physical height is derived from that label's measured
font metrics.

Different font families or text strings may therefore require different
intermediate font-size values for the same physical glyph-height
allocation.

The candidate common glyph height is accepted only when every
participating label fits its own permitted baseline path, including its
effective maximum arc span and the shared end margins.

If all participating labels fit at the configured maximum glyph height,
that maximum is used.

Otherwise, the common glyph height is reduced until every participating
label fits.

The more constrained participating label therefore determines the
common fitted height.

A shorter label is not stretched to consume its complete available path.

When only one Border Label participates, the common glyph height is
fitted using that participating label.

Rendered glyph bounds may differ between the labels because their text
and font metrics may differ. Both labels nevertheless fit within the
same physical glyph-height allocation.

Independent font families do not create independent lettering bands,
baseline offsets, Inner Ridge positions, or Artwork-fitting boundaries.


#### Baseline Paths

The Top and Bottom Border Labels occupy the same physical lettering band but use different baseline paths.

Moving inward from the reference boundary:

```text
reference boundary
    ↓ shape_border_label_width
bottom_border_label baseline
    ↓ resolved common glyph height
top_border_label baseline
    ↓ shape_border_label_width
inner boundary of Border Labels
```

Therefore:

```text
bottom_border_label baseline
    =
    reference boundary
    - shape_border_label_width
```

and:

```text
top_border_label baseline
    =
    reference boundary
    - shape_border_label_width
    - resolved common glyph height
```

These expressions describe inward geometric offsets from the applicable Shape boundary rather than arithmetic on a particular coordinate representation.

The two baseline paths follow the literal Shape perimeter at their respective inward offsets.

For a circular Shape, the paths are concentric circular arcs.

For a square Shape, the paths follow the corresponding inset square perimeter.

For a polygon Shape, the paths follow the corresponding inset polygon perimeter after the configured polygon sides, rotation, and Shape normalization have been applied.

The initial implementation may focus on circular Shapes, but the normative geometry is defined in terms of literal Shape-perimeter offsets rather than an inherently circular representation.

#### Top Border Label Path

The Top Border Label is centered on the top axis of the Shape.

For a circular Shape, top-dead-center is zero degrees.

The Top Border Label path traverses from the upper-left toward the upper-right so that the text reads normally from left to right.

The rendered glyphs extend inward from the Top Border Label baseline into the common lettering band.

#### Bottom Border Label Path

The Bottom Border Label is centered on the bottom axis of the Shape.

For a circular Shape, bottom-dead-center is 180 degrees.

The Bottom Border Label path traverses in the opposite direction from the Top Border Label path so that the text remains upright and reads normally from left to right.

The rendered glyphs extend outward from the Bottom Border Label baseline into the same common lettering band occupied by the Top Border Label.


#### Font Measurement

Border Label fitting uses rendered font measurements rather than
assuming that an SVG or CSS font size is equal to physical glyph height.

Each participating label is measured using its resolved font family and
its text after supported symbolic commands have been expanded.

Text measurement produces scale-independent font metrics sufficient to
determine:

- rendered text width;
- rendered glyph height;
- the relationship between font size and rendered glyph height;
- glyph extent above the text baseline;
- glyph extent below the text baseline.

These metrics may be measured once for each participating label and
subsequently scaled arithmetically while fitting.

Baseline-relative glyph measurements are used to place rendered glyph
bounds correctly within the common lettering band.

Different participating labels may have different intermediate font-size
values because their resolved fonts and measured glyph metrics may
differ.

Font-size values used by an SVG or other intermediate representation
are implementation details and are not Shape physical parameters.

A participating label must use a font that can render its expanded text.
Missing required glyphs or an unavailable font must produce an explicit
error rather than silently substituting characters or font families.


#### Maximum Label Span

The maximum permitted span of each Border Label is independently
resolved.

The shared parameter:

```text
shape_border_label_arc_degrees
```

provides the default maximum span for both labels.

The position-specific parameters:

```text
shape_top_border_label_arc_degrees
shape_bottom_border_label_arc_degrees
```

optionally override that span for their respective labels.

When a position-specific override is absent, the corresponding label
uses the resolved shared arc span.

Each participating label's effective arc span must be greater than zero
and less than 180 degrees.

For a circular Shape, the Top Border Label's permitted path is centered
on top-dead-center, and the Bottom Border Label's permitted path is
centered on bottom-dead-center.

Each permitted path extends symmetrically by half of that label's
effective arc span on either side of its center axis.

For example, an effective arc span of 140 degrees permits a path
extending 70 degrees to either side of the corresponding center axis.

The Top and Bottom Border Labels may have different effective arc spans.

A label's arc-span override affects only that label's permitted path.
It does not directly change the other label's maximum span.

Because both labels share one fitted glyph-height allocation, a more
restrictive span for either participating label may indirectly reduce
the common fitted glyph height.

The same conceptual maximum-span constraint applies to non-circular
Shape perimeters. The exact mapping of that span onto square and
polygon perimeter paths may be implemented by the geometry-specific
path representation while preserving the literal Shape-perimeter
requirement.



#### End Margin

`shape_border_label_end_margin` reserves unused physical path length at
both ends of each participating label's maximum permitted path.

It must be greater than or equal to zero.

The same resolved end margin applies to both labels, regardless of their
effective arc spans or font families.

For a circular Shape, each participating label has usable path length:

```text
baseline radius
× radians(effective arc span for that label)
- 2 × shape_border_label_end_margin
```

The effective arc span is resolved independently for the Top and Bottom
Border Labels.

The equivalent physical end-margin constraint applies to non-circular
Shape paths.

End margins constrain fitting but are not included in the angular or
path extent occupied by the rendered text itself.



#### Symbolic Text Commands

Border Label text supports a limited set of symbolic commands for
incorporating typographic symbols into curved labels.

Symbolic commands are expanded deterministically into Unicode characters
before font measurement, text fitting, or glyph geometry generation.

Initially, the following command is supported:

| Command | Expansion | Description |
|---|---|---|
| `\bullet` | U+2022 (`•`) | Typographic bullet |

For example, `FIRST \bullet SECOND` expands to `FIRST • SECOND`.

Symbolic text processing follows these rules:

1. Commands are recognized in both top and bottom Border Label text.
2. Each supported command expands to its corresponding Unicode character.
3. Expansion does not introduce or remove surrounding whitespace. Operators
   control spacing explicitly in the authored text.
4. Expanded characters use the effective font family of their respective
   Border Label and participate in ordinary font measurement, text fitting,
   and glyph geometry generation.
5. Symbols are positioned using the same baseline and curved-text placement
   rules as ordinary characters. No independent symbol scaling, alignment,
   or positioning is introduced.
6. Unsupported symbolic commands are rejected explicitly rather than
   rendered literally or silently ignored.
7. Missing glyphs in the effective font are reported explicitly. Font
   substitution or fallback is not permitted.
8. A doubled backslash (`\\`) represents a literal backslash rather than
   the beginning of a symbolic command.

Symbolic commands do not constitute a general-purpose LaTeX interpreter,
markup language, or mathematical typesetting system.

The initial implementation uses typographic glyphs exclusively. Future
extensions may support independently defined vector symbols, including
SVG geometry, within Border Labels. Such extensions must preserve the
existing participation, fitting, baseline, and component-identity contracts.
SVG resource handling, sizing, alignment, and placement semantics are
outside the scope of this phase.


#### Text Fitting

Each participating label must fit within the usable length of its own
baseline path.

The fitting process:

1. Expands supported symbolic commands in each participating label's
   text and rejects unsupported commands.
2. Resolves each participating label's effective font family and
   maximum arc span.
3. Measures each expanded text string using its resolved font family
   and verifies that the required glyphs are available.
4. Selects a candidate common physical glyph-height allocation, not
   exceeding `shape_border_label_max_glyph_height`.
5. Derives the Top and Bottom baseline paths for that candidate common
   height.
6. Determines each participating label's usable path length from its
   effective maximum arc span and the shared end margin.
7. Determines the intermediate font size and rendered path length
   required by each participating label at the candidate physical
   glyph height.
8. Accepts the candidate only when every participating label fits its
   own permitted path.

The configured maximum glyph height is preferred whenever it fits.

Otherwise, the fitting process reduces the common glyph height until
all participating labels fit.

Each label is scaled uniformly according to its own measured font
metrics. Fitting does not horizontally stretch, compress, or otherwise
distort either label to fill its available path.

The labels may use different intermediate font sizes while sharing the
same physical glyph-height allocation.

A configuration that cannot produce a positive usable glyph height is
invalid.

When both labels inherit the shared font family and arc span, their
effective configuration and fitting behavior preserve the existing
shared-parameter semantics.


#### Relationship to Inner Ridge

Border Labels and Inner Ridge are independent Features.

Border Labels do not determine whether Inner Ridge participates.

Inner Ridge participation remains:

```text
shape_inner_ridge_width == 0:
    Inner Ridge does not participate

shape_inner_ridge_width > 0:
    Inner Ridge participates
```

When the Inner Ridge participates, its outside boundary follows the inner border of the Border Label region.

For a participating Border Label region, the distance from the Border Label reference boundary to the outside boundary of the Inner Ridge is therefore:

```text
2 × shape_border_label_width
+ resolved common glyph height
```

When the Inner Ridge does not participate, the Border Label geometry remains valid and the inner boundary of the Border Label region remains available as a Shape interior boundary.

Border Labels do not implicitly create an Inner Ridge.

#### Interior Region

When Border Labels participate, their inner boundary contributes to determining the Shape region available for incorporated Artwork.

Moving inward from the Border Label reference boundary:

```text
outer border
lettering band
inner border
optional Inner Ridge
Artwork region
```

If the Inner Ridge participates, its inside boundary remains the boundary of the region available to incorporated Artwork.

If Border Labels participate and the Inner Ridge does not participate, the inner boundary of the Border Label region defines the region available to incorporated Artwork.

If neither Border Labels nor Inner Ridge participate, the existing Outer Ridge/Base interior-boundary rules apply.

#### Extrusion

The Top Border Label and Bottom Border Label are distinct Shape-owned extrusion components.

`shape_top_border_label_raise` controls the physical extrusion of the Top Border Label.

`shape_bottom_border_label_raise` controls the physical extrusion of the Bottom Border Label.

The two raises are independent.

With `shape_raise_style = "raised"`, Border Label extrusion layers on the Base
and does not remove or partition the Base in X/Y. The applicable Base or Border Fill background material remains underneath
the complete Border Label region.

With `shape_raise_style = "inlaid"`, each participating Border Label is
dimensionalized through the complete Base thickness:

```text
Z = 0 through shape_base_raise
```

Each participating label region is removed from the Base so that Border Label
and Base material do not overlap. The configured Top and Bottom Border Label
raise values retain their resolved values and raised-style meanings but do not
determine the manufactured Z extent of inlaid labels.

Extrusion owns Border Label physical Z geometry but does not assign physical color.


#### Packaging and Color

The Top Border Label and Bottom Border Label remain distinct
components through Package.

Their physical printing colors are controlled by:

```text
shape_top_border_label_color
shape_bottom_border_label_color
```

Each color defaults to the resolved `shape_label_color` unless
explicitly overridden by its position-specific color parameter.

The two effective colors are resolved independently. Overriding
one Border Label color does not change the other Border Label
color or the shared `shape_label_color`.

Physical color is a Package-stage concern.

Structure, Compose, and Extrude preserve the semantic identity
of each Border Label component without assigning its packaged
physical color.

Changing only `shape_label_color` or either position-specific
Border Label color must not invalidate or recompute earlier
Border Label geometry or extrusion products.

#### Feature Interactions

Border Labels may participate:

- with or without an Outer Ridge;
- with either Outer Ridge style;
- with or without an Inner Ridge;
- with or without incorporated Artwork;
- with only the Top Border Label;
- with only the Bottom Border Label;
- with both Border Labels.

Outer Ridge participation determines the Border Label reference boundary but does not otherwise alter Border Label typography or fitting rules.

Inner Ridge participation does not determine Border Label participation.

Border Label participation does not determine Inner Ridge participation.

Border Labels must preserve distinct component identity through Extrude and Package.


#### Border Label Invariants

A conforming Border Label Feature satisfies the following:

1. The Top Border Label and Bottom Border Label are distinct Shape-owned components.
2. Each Border Label participates independently according to whether its text is present.
3. Border Labels do not cause Outer Ridge or Inner Ridge to participate.
4. Both labels use the same outer reference boundary.
5. The reference boundary is the inside boundary of a participating Outer Ridge, otherwise the outside boundary of Base.
6. Both labels share one border width.
7. Both labels share one fitted physical glyph-height allocation.
8. Each label resolves its font family independently, inheriting the resolved shared font family when no position-specific override is configured.
9. Each label resolves its maximum arc span independently, inheriting the resolved shared arc span when no position-specific override is configured.
10. Position-specific font-family and arc-span overrides affect only their corresponding labels, except for indirect effects through common glyph-height fitting.
11. The common glyph height never exceeds the configured maximum.
12. The common glyph height is reduced when necessary until every participating label fits.
13. A shorter label is not stretched to fill its available path.
14. Different participating labels may use different intermediate font sizes while sharing the same physical glyph-height allocation.
15. The Bottom Border Label baseline is one border width inward from the reference boundary.
16. The Top Border Label baseline is one border width plus the resolved common glyph height inward from the reference boundary.
17. The two baseline paths bound the same physical lettering band.
18. The Top Border Label and Bottom Border Label traverse their paths in opposite directions so both read normally from left to right.
19. Border Label paths follow the literal Shape perimeter.
20. Circular Border Label paths are concentric circular arcs.
21. Square and polygon Border Label paths follow their corresponding inset Shape perimeters.
22. Font fitting uses rendered font metrics rather than treating font size as physical glyph height.
23. Baseline-relative glyph measurements are preserved when positioning rendered text.
24. Each label's effective maximum span constrains its available path.
25. Physical end margins are reserved at both ends of each label's maximum permitted path.
26. Border Label fitting does not horizontally stretch or compress text.
27. Supported symbolic commands are expanded before measurement, fitting, and rendering.
28. Unknown symbolic commands and missing required glyphs produce explicit errors.
29. Symbolic text processing is limited to the defined commands and does not provide general LaTeX or markup interpretation.
30. Border Labels remain distinct semantic components through Extrude and Package.
31. Top and Bottom Border Label raises are independently controlled by Extrude-stage parameters.
32. Top and Bottom Border Label colors are independently controlled
    by Package-stage parameters and default to the resolved
    `shape_label_color` unless explicitly overridden.
33. Changing only `shape_label_color` or either position-specific
    Border Label color does not require recomputing earlier geometry.
34. Border Labels do not determine Inner Ridge participation.
35. When Inner Ridge participates, its inside boundary determines the incorporated Artwork region.
36. When Border Labels participate without Inner Ridge, the inner Border Label boundary determines the incorporated Artwork region.
37. With `shape_raise_style = "raised"`, Border Labels layer on Base without reducing the Base X/Y footprint.
38. With `shape_raise_style = "inlaid"`, participating Border Labels span `Z = 0` through `Z = shape_base_raise` and occupy nonoverlapping physical partitions removed from the Base.
39. Border Label raise parameters retain their resolved values but do not determine the physical Z extent of inlaid Border Labels.
40. When neither Border Label participates, Border Labels do not alter existing Shape geometry or products.
41. With no position-specific font-family or arc-span overrides, the existing shared-parameter behavior is preserved.


### Loop

The Loop Feature provides optional additive geometry extending outward from the complete assembled Shape envelope.

A Loop may be used for hanging, attachment, handling, or other purposes. Its semantic definition is geometric and does not depend on a particular intended use.

#### Parameters and Participation

The Loop is controlled by:

```text
shape_loop_inner_diameter
shape_loop_width
shape_loop_position
shape_loop_raise
shape_loop_color
```

Loop participation is determined solely by:

```text
shape_loop_inner_diameter
```

A Loop participates when:

```text
shape_loop_inner_diameter > 0
```

The default is:

```text
0 mm
```

The Loop therefore does not participate by default.

A Loop does not participate when:

```text
shape_loop_inner_diameter = 0
```

A negative `shape_loop_inner_diameter` is invalid.

When the Loop does not participate, its width, position, raise, and color do not cause Loop geometry to be produced.

`shape_loop_width`, `shape_loop_position`, `shape_loop_raise`, and `shape_loop_color` do not determine whether the Loop participates.

#### Geometry

The Loop is annular additive geometry having an inner opening and an outer boundary.

Its inner radius is:

```text
shape_loop_inner_diameter / 2
```

Its outer radius is:

```text
shape_loop_inner_diameter / 2
+ shape_loop_width
```

The Loop outer diameter is therefore:

```text
shape_loop_inner_diameter
+ 2 × shape_loop_width
```

`shape_loop_width` is a physical dimension measured in millimeters.

The default Loop width is:

```text
1 mm
```

When the Loop participates, `shape_loop_width` must be greater than zero.

The Loop is constructed relative to the complete assembled Shape envelope defined by:

```text
shape_size
```

The Loop extends outside that envelope as explicitly defined by this Feature contract.

Loop participation does not change the meaning or configured value of `shape_size`.

#### Position

The Loop position is controlled by:

```text
shape_loop_position
```

The supported positions are the four cardinal directions:

```text
0 degrees      -> top
90 degrees     -> right
180 degrees    -> bottom
-90 degrees    -> left
```

The default position is:

```text
0 degrees
```

A participating Loop must use one of the supported cardinal positions.

The Loop is centered on the corresponding cardinal axis of the dimensionalized Shape.

Its inner opening is externally tangent to the complete assembled Shape envelope at the selected cardinal position.

For a circular Shape, for example, a top Loop has:

```text
shape radius = shape_size / 2
inner radius = shape_loop_inner_diameter / 2

Loop center X = 0
Loop center Y = shape radius + inner radius
```

The inward-facing point of the Loop inner opening therefore lies exactly on the Shape envelope.

The equivalent geometric rule applies to square and polygon Shapes: the Loop inner opening is externally tangent to the dimensionalized Shape boundary at the selected cardinal position.

Loop positioning is determined from the complete assembled Shape envelope, not from optional Outer Ridge, Inner Ridge, Border Label, Artwork, or other Feature geometry.

#### Raise-Style Dimensionalization

The physical raise of the Loop is controlled by:

```text
shape_loop_raise
```

`shape_loop_raise` is a physical dimension measured in millimeters.

The default Loop raise is the resolved Base raise:

```text
shape_loop_raise = shape_base_raise
```

The default is therefore derived from the resolved value of `shape_base_raise` rather than being an independent literal dimensional default.

An explicitly configured `shape_loop_raise` overrides this derived Base-raise default.

When the Loop participates, `shape_loop_raise` must be greater than zero.

With:

```text
shape_raise_style = "raised"
```

the dimensionalized Loop occupies:

```text
Z = 0 through shape_loop_raise
```

The default raised behavior therefore produces a Loop having the same complete physical height as the Base.

An explicitly configured `shape_loop_raise` may produce a raised-style Loop having a complete physical height different from the Base.

With:

```text
shape_raise_style = "inlaid"
```

a participating Loop instead occupies:

```text
Z = 0 through shape_base_raise
```

The inlaid Loop therefore has the same complete physical thickness as the inlaid Shape.

`shape_loop_raise` retains its resolved value and raised-style meaning under the inlaid policy, but it does not determine the manufactured Z extent of the Loop.

Unlike principal-surface inlaid components, the Loop extends outside the complete Shape envelope and is additive geometry rather than a region partitioned from the Base. Its inlaid dimensionalization therefore does not require a corresponding Loop region to be removed from the Base.

Raise style changes the Loop's physical Z dimensionalization without changing its participation, X/Y geometry, position, semantic component identity, or Package color policy.

#### Component Identity

A participating Loop is a distinct Shape-owned physical component.

The Loop retains its semantic component identity through Shape Extrude and Package.

The Loop may geometrically contact or overlap other assembled Shape material at its attachment region. Such contact does not remove the Loop's semantic component identity.

Shape Extrude establishes the Loop's physical geometry and physical Z dimensions but does not assign its physical printing color.

#### Loop Color

The Loop physical printing color is controlled by:

```text
shape_loop_color
```

The default Loop color is the resolved Base color:

```text
shape_loop_color = shape_base_color
```

The default is derived from the resolved value of `shape_base_color` rather than being an independent literal color default.

An explicitly configured `shape_loop_color` overrides this derived Base-color default.

Loop color is packaging policy.

Shape Structure, Compose, and Extrude preserve the semantic component identity required for downstream Loop color assignment but do not assign its physical printing color.

Shape Package applies the resolved Loop physical color.

Changing only `shape_loop_color` does not by itself change Shape Structure, Compose, or Extrude geometry.

When the Loop does not participate, its color has no effect on the produced artifact.

#### Interaction With Other Features

Loop participation is independent of all other optional Shape Features.

A Loop may therefore participate with or without:

- an Outer Ridge;
- an Inner Ridge;
- Border Labels;
- incorporated Artwork;
- Artwork fill;
- a Hole.

Other optional Features do not change the Shape envelope used to position the Loop.

The Loop does not change the registered interior region used for incorporated Artwork placement.

The Loop does not cause any other Feature to participate.

When a Hole intersects Loop material, the Hole's subtractive contract applies and the intersecting Loop material is removed.

#### Product Participation

A participating Loop contributes Shape-owned additive geometry to the dimensionalized Shape.

The Loop remains a distinct semantic component through Shape Extrude and Package.

Shape Extrude establishes its physical geometry and preserves its component identity but does not assign its physical printing color.

Shape Package applies the resolved `shape_loop_color`.

The Loop participates in the final packaged 3MF when its dimensionalized geometry has physical volume.

#### Loop Invariants

A conforming Loop Feature satisfies the following:

1. Loop is additive Shape-owned geometry.
2. Loop participation is determined solely by `shape_loop_inner_diameter`.
3. Zero `shape_loop_inner_diameter` disables the Loop.
4. Positive `shape_loop_inner_diameter` causes the Loop to participate.
5. Negative `shape_loop_inner_diameter` is invalid.
6. `shape_loop_width` defines the radial material width surrounding the Loop opening.
7. A participating Loop must have positive `shape_loop_width`.
8. The default Loop width is 1 mm.
9. Loop position is one of the four supported cardinal positions.
10. The default Loop position is zero degrees at the top of the Shape.
11. The Loop inner opening is externally tangent to the complete assembled Shape envelope at the selected cardinal position.
12. Loop positioning is derived from the Shape envelope defined by `shape_size`, not from optional Feature geometry.
13. The Loop explicitly extends beyond the Shape envelope without changing the meaning or configured value of `shape_size`.
14. The default Loop raise is the resolved `shape_base_raise`.
15. An explicitly configured Loop raise overrides its derived Base-raise default.
16. A participating Loop must have a positive resolved `shape_loop_raise`.
17. With `shape_raise_style = "raised"`, `shape_loop_raise` determines the complete physical Loop height from `Z = 0`.
18. With `shape_raise_style = "inlaid"`, a participating Loop spans `Z = 0` through `Z = shape_base_raise`.
19. `shape_loop_raise` retains its resolved value and raised-style meaning but does not determine the manufactured Z extent of an inlaid Loop.
20. An inlaid Loop is additive full-depth geometry and does not require a corresponding region to be removed from the Base.
21. Raise style does not change Loop participation, X/Y geometry, position, semantic component identity, or Package color policy.
22. A participating Loop is a distinct Shape-owned physical component.
23. The default Loop color is the resolved Base color.
24. An explicitly configured Loop color overrides its derived Base-color default.
25. Loop color does not determine Loop participation or geometry.
26. Shape Extrude does not assign physical color to Loop geometry.
27. Shape Package applies the Loop's physical color policy.
28. Changing only `shape_loop_color` does not by itself change Shape Structure, Compose, or Extrude geometry.
29. Loop participation does not change the registered interior region used for incorporated Artwork.
30. Loop participation does not cause another optional Shape Feature to participate.
31. A participating Hole removes any Loop material intersecting the Hole.

### Hole

The Hole Feature provides an optional subtractive opening through the complete manufactured Shape.

A Hole is subtractive geometry rather than a physical component.

#### Parameters and Participation

The Hole is controlled by:

```text
shape_hole_diameter
shape_hole_position
shape_hole_edge_distance
```

Hole participation is determined solely by:

```text
shape_hole_diameter
```

A Hole participates when:

```text
shape_hole_diameter > 0
```

The default is:

```text
0 mm
```

The Hole therefore does not participate by default.

A Hole does not participate when:

```text
shape_hole_diameter = 0
```

A negative `shape_hole_diameter` is invalid.

When the Hole does not participate, its position and edge distance do not cause Hole geometry to be produced.

`shape_hole_position` and `shape_hole_edge_distance` do not determine whether the Hole participates.

#### Geometry

The Hole is a circular subtractive opening having physical diameter:

```text
shape_hole_diameter
```

Its radius is:

```text
shape_hole_diameter / 2
```

`shape_hole_diameter` is a physical dimension measured in millimeters.

The Hole is positioned inward from the complete assembled Shape envelope defined by:

```text
shape_size
```

The Hole does not alter that envelope or change the meaning or configured value of `shape_size`.

#### Position

The Hole position is controlled by:

```text
shape_hole_position
```

The supported positions are the four cardinal directions:

```text
0 degrees      -> top
90 degrees     -> right
180 degrees    -> bottom
-90 degrees    -> left
```

The default position is:

```text
0 degrees
```

A participating Hole must use one of the supported cardinal positions.

The Hole is centered on the corresponding cardinal axis of the dimensionalized Shape.

Its nearest edge is inset from the complete assembled Shape boundary by:

```text
shape_hole_edge_distance
```

The default Hole edge distance is:

```text
0.4 mm
```

When the Hole participates, `shape_hole_edge_distance` must be greater than or equal to:

```text
0.4 mm
```

For a circular Shape, for example, a top Hole has:

```text
shape radius = shape_size / 2
hole radius = shape_hole_diameter / 2
inset = hole radius + shape_hole_edge_distance

Hole center X = 0
Hole center Y = shape radius - inset
```

The equivalent geometric rule applies to square and polygon Shapes: the nearest edge of the Hole is inset from the dimensionalized Shape boundary by `shape_hole_edge_distance` at the selected cardinal position.

Hole positioning is determined from the complete assembled Shape envelope defined by `shape_size`, not from optional Outer Ridge, Inner Ridge, Border Label, Artwork, or other Feature geometry.

#### Subtraction

A participating Hole is subtracted from the complete manufactured Shape.

Any physical material intersecting the Hole is removed regardless of which Shape Feature or component owns that material.

This includes, when intersected:

- Base;
- Outer Ridge;
- Inner Ridge;
- Border Labels;
- Artwork fill;
- incorporated Artwork components;
- Loop;
- other physical Shape components.

The Hole passes through the complete physical Z extent of every intersecting component.

The Hole does not itself produce a physical component.

Subtraction does not change the semantic or color identity of the remaining portions of intersected components.

#### Interaction With Registered Geometry

The Hole is physical subtractive geometry applied during Shape dimensionalization.

It does not alter the registered Shape interior region or the registered geometry used for incorporated Artwork placement.

Hole participation therefore does not change Artwork fitting, registration, or registered composition.

#### Product Participation

A Hole does not contribute a component to the dimensionalized Shape or packaged 3MF.

Shape Extrude applies the Hole subtraction to all intersecting physical components.

Shape Package packages the resulting components without Hole-specific geometry or color policy.

#### Hole Invariants

A conforming Hole Feature satisfies the following:

1. Hole is subtractive Shape-owned geometry and is not a physical component.
2. Hole participation is determined solely by `shape_hole_diameter`.
3. Zero `shape_hole_diameter` disables the Hole.
4. Negative `shape_hole_diameter` is invalid.
5. Hole position is one of the four supported cardinal positions.
6. The default Hole position is zero degrees at the top of the Shape.
7. The nearest Hole edge is inset from the complete assembled Shape boundary by `shape_hole_edge_distance`.
8. The default Hole edge distance is 0.4 mm.
9. A participating Hole requires `shape_hole_edge_distance >= 0.4 mm`.
10. Hole positioning is derived from the Shape envelope defined by `shape_size`, not from optional Feature geometry.
11. Hole participation does not change the meaning or configured value of `shape_size`.
12. A participating Hole removes every intersecting physical material regardless of component ownership.
13. Hole subtraction passes through the complete physical Z extent of every intersecting component.
14. Hole subtraction preserves the semantic and color identity of remaining component material.
15. Hole participation does not change the registered interior region or incorporated Artwork fitting.
16. A Hole does not have independent raise or color policy.
17. A Hole does not produce an independent Extrude or Package component.
18. A participating Hole removes any Loop material intersecting the Hole.

### QR Code

The QR Code Feature provides an optional Shape-owned machine-readable code generated from a configured payload.

A QR Code is generated directly as registered Shape geometry. It is not incorporated Artwork and does not require an Artwork source, Artwork dependency, or standalone QR artifact.

A QR Code may participate with or without incorporated Artwork.

#### Parameters and Participation

The QR Code is controlled by:

```text
shape_qr_payload
shape_qr_mode
shape_qr_size
shape_qr_alignment
shape_qr_position
shape_qr_raise
shape_qr_dark_color
shape_qr_light_color
```

QR Code participation is determined by the nonempty effective payload.
For legacy geometry and custom mode this is `shape_qr_payload`. Rectangular
SVG also supports generated website and vCard modes as specified in
Business-card Variant and contact fields. An explicit nonempty payload
always takes precedence. Ordinary Model defaults do not participate.

When the QR Code does not participate, its size, alignment, position, raise, and colors do not cause QR geometry to be produced.

#### QR Encoding

The effective QR payload is encoded according to the QR encoding policy implemented by the Shape model.

Encoding produces a two-dimensional matrix of dark and light modules.

The generated QR Code includes the quiet zone required by the QR encoding policy.

The QR module matrix and its quiet zone together define the complete QR footprint.

The QR footprint is square.

QR encoding is Shape-owned source geometry generation. It does not require a raster image and does not pass through the Artwork model.

#### Size

`shape_qr_size` determines the physical width and height of the complete QR footprint, including its quiet zone.

`shape_qr_size` is a physical dimension measured in millimeters.

When QR geometry participates in registered composition, its physical size is converted to a relative registered-space size using the relationship between:

```text
shape_qr_size
shape_size
```

This conversion does not assign physical dimensions to registered Shape space. It expresses physical Shape policy as a relative relationship within registered Shape space.

Every QR module is uniformly scaled by the same amount.

QR scaling preserves the square module grid and does not independently stretch, shrink, round, simplify, or otherwise distort individual modules.

#### Alignment

QR placement is controlled by:

```text
shape_qr_alignment
```

The supported alignments are:

```text
centered
inner-aligned
outer-aligned
```

`centered` places the center of the QR footprint at the center of the available registered Shape interior region.

`inner-aligned` places the QR footprint along the radial direction selected by `shape_qr_position`, with the inward-facing edge of the QR footprint aligned through the center of the available registered Shape interior region.

`outer-aligned` translates the QR footprint outward along the radial direction selected by `shape_qr_position` to the outermost position at which the complete QR footprint remains contained within the available registered Shape interior region.

The complete QR footprint, including its quiet zone, is used when determining containment and alignment.

The QR module grid remains registered with the Shape coordinate system. Changing QR position does not rotate or otherwise reorient the QR module grid.

#### Position

For `inner-aligned` and `outer-aligned` placement, radial position is controlled by:

```text
shape_qr_position
```

`shape_qr_position` is an angular position about the center of the available registered Shape interior region.

Its angular convention is consistent with other angular Shape Feature positioning:

```text
0 degrees      -> top
90 degrees     -> right
180 degrees    -> bottom
-90 degrees    -> left
```

Intermediate angular positions are permitted.

`shape_qr_position` determines the direction in which the QR footprint is positioned. It does not rotate the QR Code itself.

For `shape_qr_alignment = "centered"`, `shape_qr_position` has no effect on QR geometry.

#### Registered Composition

QR generation, placement, and interaction with incorporated Artwork occur during registered Shape composition before physical dimensionalization.

The generated dark and light QR regions remain registered with one another and with the Shape.

The complete QR footprint is occupied by complementary QR dark and light geometry.

The light geometry includes the QR quiet zone.

Together, the dark and light QR regions cover the complete QR footprint without gaps or overlap.

When incorporated Artwork intersects the QR footprint, the QR Code takes geometric precedence within that footprint.

Only the portions of incorporated Artwork geometrically covered by the QR footprint are removed.

All portions of incorporated Artwork outside the QR footprint are preserved with their existing registration and logical Artifact-color identity.

Conceptually:

```text
remaining Artwork
    =
incorporated Artwork
    minus
QR footprint
```

The QR dark and light geometry then occupy the reserved QR footprint.

QR composition does not alter incorporated Artwork outside the QR footprint.

A QR Code may therefore overlay a portion of incorporated Artwork without discarding the uncovered portions of the Artwork.

#### Quiet Zone

The QR quiet zone is part of the QR Code geometry rather than empty or transparent space.

The quiet zone is represented by QR light geometry.

Underlying Artwork does not remain visible through the quiet zone.

The quiet zone is included in `shape_qr_size`, placement, alignment, containment, and Artwork-overlay calculations.

The quiet zone uses the same light-color component as the light modules within the encoded QR matrix.

#### Raise-Style Dimensionalization

The physical raise of the QR Code is controlled by:

```text
shape_qr_raise
```

`shape_qr_raise` is a physical dimension measured in millimeters.

The same resolved QR raise applies to every dark and light region of the QR Code.

Dark and light QR regions cannot have independent raises.

With:

```text
shape_raise_style = "raised"
```

the complete QR surface is dimensionalized at one common physical height above the Base.

Both dark and light QR components occupy their respective registered X/Y regions from:

```text
Z = shape_base_raise
```

through:

```text
Z = shape_base_raise + shape_qr_raise
```

The resulting QR surface is therefore physically level across both dark and light regions.

With:

```text
shape_raise_style = "inlaid"
```

both QR components instead span:

```text
Z = 0 through shape_base_raise
```

The corresponding QR regions are removed from the Base so that QR material and Base material do not overlap.

`shape_qr_raise` retains its resolved value and raised-style meaning under the inlaid policy but does not determine the manufactured Z extent of the inlaid QR Code.

Raise style does not change QR encoding, registered X/Y geometry, alignment, position, dark/light partitioning, or Package color policy.

#### QR Colors

The QR Code has two independently configurable logical printing colors:

```text
shape_qr_dark_color
shape_qr_light_color
```

`shape_qr_dark_color` applies to the dark modules of the encoded QR matrix.

`shape_qr_light_color` applies to the complementary light modules and the complete quiet zone.

Dark and light QR geometry remain distinct semantic components through Shape Extrude and Package.

QR color is packaging policy.

Shape Compose and Shape Extrude preserve the semantic component identity required for downstream dark/light color assignment but do not assign physical printing colors.

Shape Package applies the resolved QR dark and light physical colors.

Changing only either QR color does not by itself change QR encoding, registered geometry, placement, or extrusion geometry.

The QR Feature requires distinct light and dark semantic color roles. The configured colors are responsible for providing sufficient physical contrast for the intended QR Code use.

#### Interaction With Artwork

QR Code participation is independent of incorporated Artwork.

A QR Code may participate when no Artwork is incorporated.

When both participate, QR geometry takes precedence over Artwork only within the complete QR footprint.

Artwork intersecting the QR footprint is geometrically clipped to the QR footprint boundary during registered composition.

The remaining Artwork outside the QR footprint is preserved.

The QR dark and light regions replace the removed Artwork geometry within the footprint.

QR composition does not change Artwork fitting or the transformation used to register Artwork within Shape. Artwork is first registered according to the existing Shape Artwork-placement contract; QR precedence is then resolved within the common registered Shape coordinate space.

QR clipping preserves the semantic and logical color identity of every remaining Artwork region.

#### Interaction With Other Features

QR Code participation does not cause another optional Shape Feature to participate.

The QR Code is positioned within the available registered Shape interior region established by the participating perimeter Features.

QR Code participation does not itself change that interior region.

The QR Code does not alter Outer-Ridge, Inner-Ridge, Border-Label, Loop, or Hole participation.

A participating Hole remains subtractive through every physical component it intersects, including QR dark and light components.

#### Component Identity

A participating QR Code contributes two Shape-owned semantic components:

```text
qr-dark
qr-light
```

The two components together represent one QR Code Feature.

They share encoding, size, alignment, position, quiet-zone policy, and physical raise.

Their distinct component identities exist to preserve the required dark/light physical color distinction.

Shape Extrude establishes their physical geometry and Z dimensionalization but does not assign their physical printing colors.

Shape Package applies their respective QR color policies.

#### Product Participation

QR geometry is generated and composed within the Shape model.

The QR Code does not produce an independently materialized QR product and does not define a standalone QR artifact.

A Shape containing a QR Code may be produced without incorporated Artwork.

For geometry supporting physical extrusion, a participating QR Code contributes its dark and light physical components to the final packaged Shape 3MF. Rectangle remains SVG-only.

#### QR Code Invariants

A conforming QR Code Feature satisfies the following:

1. QR Code is an optional Shape-owned Feature.
2. QR Code participation is determined solely by the nonempty effective payload; legacy geometry uses `shape_qr_payload`.
3. QR Code participation does not require Artwork.
4. QR Code generation does not require a raster source or the Artwork model.
5. The configured payload determines the encoded QR module matrix.
6. The QR Code includes its required quiet zone.
7. The module matrix and quiet zone together define the complete square QR footprint.
8. `shape_qr_size` defines the physical width and height of the complete QR footprint, including its quiet zone.
9. QR scaling preserves a uniform square module grid.
10. QR modules are not independently stretched, rounded, simplified, or otherwise distorted.
11. QR alignment is `centered`, `inner-aligned`, or `outer-aligned`.
12. `centered` places the QR footprint at the center of the available registered Shape interior region.
13. `inner-aligned` and `outer-aligned` use `shape_qr_position` as a radial clock-angle position.
14. Zero degrees is the top of the Shape, 90 degrees is right, 180 degrees is bottom, and -90 degrees is left.
15. Intermediate QR positions are permitted.
16. QR position changes placement but does not rotate the QR module grid.
17. `outer-aligned` places the complete QR footprint as far outward as possible along the selected radial direction while keeping it contained within the available registered Shape interior region.
18. QR generation and Artwork precedence are resolved in registered Shape space before physical dimensionalization.
19. The QR dark and light regions are complementary and together occupy the complete QR footprint.
20. The QR quiet zone is light QR geometry rather than transparent space.
21. Underlying Artwork is removed wherever it intersects the complete QR footprint.
22. Incorporated Artwork outside the QR footprint is preserved.
23. QR clipping preserves the registration and logical Artifact-color identity of remaining Artwork.
24. QR Code participation does not change the existing Artwork fitting transformation.
25. All QR dark and light regions share one resolved `shape_qr_raise`.
26. Dark and light QR regions cannot have independent physical raises.
27. With `shape_raise_style = "raised"`, the complete QR surface is level and both QR components extend from `Z = shape_base_raise` through `Z = shape_base_raise + shape_qr_raise`.
28. With `shape_raise_style = "inlaid"`, both QR components span `Z = 0` through `Z = shape_base_raise` as nonoverlapping physical partitions.
29. `shape_qr_raise` retains its resolved value but does not determine the physical Z extent of an inlaid QR Code.
30. QR dark and light geometry retain distinct semantic component identities through Extrude and Package.
31. `shape_qr_dark_color` determines the packaged physical color of dark QR geometry.
32. `shape_qr_light_color` determines the packaged physical color of light QR geometry, including the quiet zone.
33. QR colors are Package policy and do not determine QR geometry.
34. Changing only QR colors does not require recomputing QR encoding, composition, or extrusion geometry.
35. QR Code participation does not cause another optional Shape Feature to participate.
36. QR Code participation does not change the registered Shape interior region.
37. A participating Hole removes any QR material intersecting the Hole.
38. QR Code does not produce an independently materialized QR product or standalone QR artifact.
39. A Shape containing a QR Code remains valid without incorporated Artwork.



### SVG Export

The SVG Export Feature optionally produces a two-dimensional
manufacturing Product representing the registered SHAPE composition.

It is controlled by:

```text
shape_svg_enabled = true
```

The parameter is Boolean and follows the normal Model, Artifact,
and Realization configuration precedence. An Artifact-level setting
applies to its SHAPE Realizations unless overridden by an individual
Realization.

When enabled, SHAPE publishes an additional Product:

```text
<realization>.svg
```

alongside the existing:

```text
<realization>.3mf
```

SVG Export uses authoritative registered SHAPE Compose Products.
It does not reconstruct geometry from STL or 3MF, introduce
independent Artwork placement, or alter the physical 3MF.

The exported SVG:

- combines participating registered Artwork, ridges, border labels,
  and applicable planar Shape Features;
- excludes an opaque, unpartitioned solid Shape Base while permitting
  explicit structural boundary outlines and planar geometry for the
  independently colored Surface Regions;
- preserves registered placement, orientation, semantic component
  identity, and logical Artwork-color separation;
- uses physical millimeter dimensions derived from `shape_size`;
- contains portable vector geometry and, when raster Artwork
  participates, embedded source-preserving raster image data;
- requires no external image resources, unresolved fonts, or
  editor-specific dependencies;
- avoids construction geometry, unintended opaque backgrounds,
  duplicate filled regions, and oversized default strokes; the visible
  foreground footprints do not imply full-depth subtraction of raised-style
  background material.

Raster Artwork is embedded directly in the SVG Product, preserving
its original image bytes and transparency. Raster Artwork uses the
same Shape Artwork-placement contract as vector Artwork.

SVG Export does not require raster Artwork to be extrudable and does
not depend on successful Shape Extrude or Package.

Structural outlines use explicit physical stroke widths.

SVG Export consumes authoritative registered SHAPE Compose Products
and produces a declared SVG manufacturing Product.

The export implementation does not duplicate or independently
reconstruct SHAPE composition geometry.

SVG generation does not depend on successful Shape Extrude or Package.
Publication exposes the SVG as the realization-named manufacturing
Product without duplicating composition logic.

When SVG Export is disabled, the SVG is not required for successful
SHAPE manufacturing.

Enabling or disabling SVG Export does not change registered Shape
geometry, physical dimensionalization, printer-color assignment, or
the existing 3MF Product.

SVG freshness and publication are tracked independently of unrelated
extrusion and 3MF packaging changes.

SVG Export provides a direct planar representation of SHAPE.

## Final Product

Shape supports independently buildable SVG and 3MF manufacturing Products.
Neither format uniquely determines the manufacturing process. Compatible 3MF
Products may be imported for additive manufacturing or subsurface engraving;
actual importer behavior must be verified.

The SVG manufacturing Product is defined by the SVG Export Feature
and may incorporate registered vector or source-preserving raster
Artwork.

The 3MF manufacturing Product requires successful Shape Extrude and
Package processing. Extrusion eligibility is determined by Extrude,
independently of Compose.

A Shape containing raster Artwork may produce a valid SVG Product
without producing a 3MF Product.

When SVG Export is enabled, Shape publishes the SVG manufacturing
Product defined by that Feature.

When extrusion succeeds, the packaged 3MF contains the dimensionalized
structural Shape geometry and participating physical components.

Participating Features contribute physical geometry and component
partitioning according to their Feature contracts.

Incorporated vector Artwork retains its logical Artifact-color
identity through composition and extrusion. Package resolves that
identity to physical printer colors for multicolor manufacturing.

Incorporated raster Artwork retains its source image content and
transparency in the SVG manufacturing Product without requiring
physical printer-color assignment.

A Shape without Artwork remains a complete valid artifact.

## Model Invariants

The following are model-wide invariants. Feature-specific invariants are defined only
within the applicable Feature subsection and are not repeated here.

A conforming initial Shape implementation satisfies the following:

1. Shape can produce circle, square, regular polygon, and rectangular SVG geometry.
2. Regular polygon geometry is determined by `shape_sides` and `shape_rotation`.
3. `shape_sides` is an integer greater than or equal to 3.
4. The default polygon side count is 8.
5. Polygon rotation is measured counterclockwise in degrees.
6. At zero rotation, a regular polygon has one vertex centered on the positive Y axis.
7. For a regular polygon having `n` sides, rotation by `180 / n` degrees places the center of one side on the positive Y axis.
8. Polygon rotation preserves polygon proportions and configured Shape size.
9. Registered structural Shape geometry uses a canonical maximum extent of 1.0 centered at the origin.
10. Registered polygon geometry is uniformly normalized after rotation so that its greatest X/Y extent is 1.0.
11. Registered structural Shape geometry remains nonphysical until the Shape dimensionalization boundary.
12. `shape_size` has consistent physical overall-envelope semantics for legacy geometry; measured rectangle uses its independent physical width and height.
13. `shape_size` does not determine the coordinate extent of registered structural Shape geometry.
14. Every Shape contains a base with physical thickness determined by `shape_base_raise`.
15. Shape can produce a complete artifact without Artwork.
16. Physical Shape policy may be converted into relative registered-space relationships when required for composition without assigning final physical dimensions to the registered coordinate system.
17. Every Shape has a base color determined by `shape_base_color` and applied during Shape Package.
18. The default base color is `white`.
19. Shape Compose can incorporate registered vector Artwork or
    source-preserving raster Artwork.
20. Consuming registered Artwork does not require standalone Artwork extrusion or packaging.
21. Incorporated Artwork uses the explicitly selected canonical SVG Product
    and required registered supporting Products. Dynamic vector membership
    is obtained from its manifest, not filesystem scanning.
22. Registered Artwork and registered structural Shape geometry are composed before final physical X/Y dimensionalization.
23. Shape determines the physical size and placement of incorporated Artwork.
24. Shape uses one geometry-independent Artwork placement computation for circle, square, and regular polygon geometry. The Artwork placement region is the largest circle centered at the registered Shape origin that is wholly contained within the available registered Shape interior region, and incorporated Artwork is centered and uniformly scaled to the largest size at which its authoritative envelope remains contained within that placement region.
25. Artwork aspect ratio and registration between color components are preserved.
26. All components of one registered Artwork collection receive the same transformation from Artwork registered space into Shape registered space.
27. Physical X/Y dimensionalization is determined by `shape_size` for legacy geometry and independent width and height for rectangular SVG.
28. Physical Z dimensions are introduced according to component semantics during downstream dimensionalization.
29. Separately printable structural components retain their identity through dimensionalization and packaging.
30. Required color distinctions remain representable through dimensionalization and packaging.
31. Packaged 3MF component names preserve semantic component role and resolved printing-color identity without relying on intermediate component ordinals.
32. Packaging occurs after physical dimensionalization.
33. Shape Extrude independently validates whether composed geometry can
    produce a valid 3MF. Raster Artwork is not extrudable, and its presence
    does not invalidate SVG composition or export.
34. `shape_raise_style` supports `raised` and `inlaid`, with `raised` as the default.
35. `shape_raise_style` changes physical Z dimensionalization without changing registered Shape geometry, registered interior geometry, or Artwork fitting.
36. With `shape_raise_style = "raised"`, incorporated Artwork begins at the top surface of the Shape Base at `Z = shape_base_raise`.
37. With `shape_raise_style = "raised"`, incorporated Artwork has physical height determined by `shape_artwork_raise`.
38. The default `shape_artwork_raise` is 1 mm.
39. `shape_artwork_raise` must be greater than zero when Artwork is incorporated.
40. With `shape_raise_style = "inlaid"`, incorporated Artwork spans `Z = 0` through `Z = shape_base_raise`, regardless of its resolved `shape_artwork_raise`.
41. All incorporated Artwork components receive the same raise-style physical Z dimensionalization.
42. Standalone `artwork_raise` does not determine incorporated Artwork Z dimensionalization.
43. Artwork-fill participation is determined solely by `shape_artwork_fill_raise`.
44. Artwork fill participates when `shape_artwork_fill_raise > 0` and does not participate when `shape_artwork_fill_raise <= 0`.
45. The default `shape_artwork_fill_raise` is 0 mm.
46. When Artwork fill exists, its registered geometry is the registered Shape interior region minus the transformed registered Artwork envelope.
47. With `shape_raise_style = "raised"`, Artwork fill begins at the top surface of the Shape Base at `Z = shape_base_raise` and has physical height determined by `shape_artwork_fill_raise`.
48. With `shape_raise_style = "inlaid"`, participating Artwork fill spans `Z = 0` through `Z = shape_base_raise`, regardless of its resolved `shape_artwork_fill_raise`.
49. Inlaid principal-surface components occupy nonoverlapping physical partitions removed from the Base through the complete Base thickness.
50. The union of the inlaid Base and participating inlaid components reconstructs the intended complete Shape volume and is flat at both physical faces.
51. Component raise parameters retain their resolved values when `shape_raise_style = "inlaid"`; the inlaid policy changes manufactured Z dimensionalization rather than resolved configuration.
52. Artwork fill remains semantically distinct from the structural Base even when both resolve to the same printing color.
53. The default Artwork-fill color is the resolved Base color; an explicitly configured `shape_artwork_fill_color` overrides that derived default.
54. `shape_artwork_fill_color` does not determine Artwork-fill participation or geometry.
55. Incorporated vector Artwork preserves logical Artifact-color
    identity through Shape Compose and Shape Extrude. Raster Artwork
    preserves its source image content and transparency through
    Shape Compose and SVG Export.
56. Shape Compose and Shape Extrude do not assign physical printer colors to incorporated Artwork.
57. Shape Extrude owns physical geometry and component participation and does not assign physical colors to Shape-owned components.
58. Shape Package applies physical color policy for Shape-owned components.
59. Shape Package resolves incorporated vector Artwork Artifact-color
    identity to physical printer colors using `printer_colors`.
    Raster Artwork does not require printer-color resolution.
60. Changing only `printer_colors`, `shape_base_color`, `shape_artwork_fill_color`, `shape_border_fill_color`, `shape_artwork_region_fill_color`, or Feature-specific packaging color parameters does not by itself change Shape Structure, Compose, or Extrude geometry.
61. Changing `shape_artwork_fill_raise` changes Artwork-fill participation and therefore affects Shape Extrude and downstream Package; with raised style it also changes fill physical height.
62. The initial inlaid Shape contract applies to incorporated Artwork, Artwork fill, Outer Ridge, Inner Ridge, Border Labels, and Loop.
63. Hole remains subtractive through every intersecting physical component under either raise style.
64. Border Fill and Artwork Region Fill have independent physical colors derived by default from the resolved Base color.
65. Surface Regions are complete background regions independent of Artwork and Border Label participation; participating foreground material replaces, rather than removes without replacement, the applicable inlaid background.
66. A zero Outer Ridge inset preserves established geometry; positive inset exposes Base material without changing the Shape envelope.

## Scope

The Shape model defines primarily two-dimensional structural objects that are composed in registered Shape space and subsequently dimensionalized into physical manufacturing geometry.

Shape owns:

- its structural geometry and physical dimensions;
- the registered Shape coordinate space;
- placement and dimensionalization of incorporated registered Artwork;
- Shape-owned physical components and Features;
- preservation of component identity required for downstream manufacturing;
- packaging of the resulting physical components into a printable artifact.

Optional Shape capabilities are defined as Features.

Each Feature subsection in this document defines that Feature's participation, geometry, dimensional behavior, interactions, component semantics, and other applicable policy. The presence or absence of a Feature in a particular realization is determined by that Feature's contract rather than by this Scope section.

The Shape model does not provide arbitrary free-form modeling or placement. Capabilities outside the structural, registered-composition, dimensionalization, Feature, and packaging contracts defined by this document require an explicit extension of the Shape model.

New Shape capabilities must be introduced deliberately through the appropriate model or Feature contract rather than inferred from implementation behavior.
