# Phase 10.1 — XS calibration fixtures

These are synthetic, self-contained SVG format probes, not production Artifact
Builder Products and not repository replacements. They mimic the canonical
SHAPE physical-size and normalized-coordinate convention. **Do not run a laser
job from these probes.** Only import, inspect, and save them in xTool Studio.

## Capture native project files

Use the same xTool Studio version and target device intended for the initial
writer (prefer one device, e.g. X1), and report the version/device. Do not set
power, speed or other machining parameters for this experiment.

1. Create a new empty flat-canvas project and save as `10.1-empty.xs`.
2. In that project, title the first canvas `Vector`. Import
   `01-vector-coaster.svg` without resizing, ungrouping or changing colors or
   processing settings. Save As `10.1-vector.xs`.
3. Add a second canvas titled `Raster`; import `02-raster-coaster.svg` without
   resizing, ungrouping or assigning operations. Save As
   `10.1-two-canvas.xs`.
4. Upload the three XS projects. If Studio does not import the embedded PNG,
   report that behavior and still save what was imported. Do not redraw or
   repair the failure. If feasible, optionally send the two original generated
   LAB coaster SVG Products and a manual XS import of them too.

## Observe in Studio

- Can you select the outside contour, blue ring and artwork independently
  (including after ordinary ungrouping, if required)?
- The nominal outside contour is 89 mm in both axes (stroke width 0.1 mm;
  note if the displayed bound includes the stroke).
- The blue ring in Vector has an 86 mm outer diameter, 82 mm inner diameter,
  and a transparent hole. The dark asymmetric marker spans 20 × 10 mm and
  is above/left of center. The small green square is 4 × 4 mm and below/right.
- Raster contains a 16 × 8 pixel embedded PNG placed at 20 × 10 mm, with a
  transparent notch and partially transparent lower rows. It replaces the
  dark marker at the same nominal location. Verify it remains independently
  selectable, unmirrored, and transparent.
- Record observed width/height, orientation, grouping/colors, and whether
  Studio automatically assigned any processing operation. Do not process
  material or change operation parameters. We will use the captured records
  to distinguish importer defaults from mandatory format fields.

These probes are solely for format reverse engineering. Initial XS writer
compatibility still requires a generated-file open/re-save check in Studio.
