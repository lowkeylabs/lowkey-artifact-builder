"""Registered, outline-only contact text layout for rectangular SHAPE SVGs."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from lowkey_artifact_builder.model.models.shape.border_labels import _validate_font_glyphs
from lowkey_artifact_builder.model.models.shape.contact_fields import (
    FieldStyle,
    default_field_style,
)
from lowkey_artifact_builder.tools.inkscape import export_text_to_path, query_all

SVG = "http://www.w3.org/2000/svg"


@dataclass(frozen=True)
class FieldBox:
    """Axis-aligned box in registered coordinates (or consistent local units)."""

    x: float
    y: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    def inset(self, distance: float) -> FieldBox:
        return FieldBox(
            self.x + distance,
            self.y + distance,
            self.width - 2 * distance,
            self.height - 2 * distance,
        )

    def overlaps(self, other: FieldBox) -> bool:
        return (
            self.x < other.right - 1e-10
            and self.right > other.x + 1e-10
            and self.y < other.bottom - 1e-10
            and self.bottom > other.y + 1e-10
        )


NAME_TAG_LAYOUTS = (
    "auto",
    "manual",
    "none",
    "contact",
    "logo",
    "logo-contact",
    "contact-qr",
    "logo-qr",
    "logo-contact-qr",
    "qr",
)


@dataclass(frozen=True)
class NameTagRegions:
    """Independent registered allocation; no geometry is manufactured here."""

    upper: FieldBox
    lower: FieldBox
    logo: FieldBox | None = None
    contact: FieldBox | None = None
    qr: FieldBox | None = None


def name_tag_bands(interior: FieldBox, fraction: float) -> tuple[FieldBox, FieldBox]:
    height = interior.height * fraction
    upper = FieldBox(interior.x, interior.y, interior.width, height)
    lower = FieldBox(interior.x, upper.bottom, interior.width, interior.height - height)
    return upper, lower


def plan_name_tag_regions(
    interior: FieldBox,
    *,
    fraction: float,
    margin: float,
    gap: float,
    layout: str,
    has_logo: bool,
    has_contact: bool,
    qr_size: float | None,
) -> NameTagRegions:
    """Allocate lower-band contents in registered units, without shrinking QR.

    Presets may omit visible contact text, but must agree with selected
    Artwork and nonempty QR payload. Auto uses exactly the active content.
    The QR footprint is centered vertically, at right when other content
    participates. Logo receives one third of the remaining width when
    contact is also present, otherwise all the remaining width.
    """
    if layout not in NAME_TAG_LAYOUTS or layout == "manual":
        raise ValueError("Automatic name tag region planning requires a supported layout.")
    if (
        not all(math.isfinite(value) for value in (fraction, margin, gap))
        or not 0 < fraction < 1
        or margin < 0
        or gap < 0
    ):
        raise ValueError("Name tag region dimensions are invalid.")
    if qr_size is not None and (not math.isfinite(qr_size) or qr_size <= 0):
        raise ValueError("Name tag QR footprint must be positive and finite.")
    if layout != "auto":
        requested = set(layout.split("-")) if layout != "none" else set()
        if ("logo" in requested) != has_logo or ("qr" in requested) != (qr_size is not None):
            raise ValueError(
                "Name tag layout preset requires matching Artwork and QR participation."
            )
        if "contact" in requested and not has_contact:
            raise ValueError("Name tag layout preset requires visible contact fields.")
        has_contact = "contact" in requested

    upper, lower = name_tag_bands(interior, fraction)
    if not has_logo and not has_contact and qr_size is None:
        return NameTagRegions(upper, lower)

    usable = lower.inset(margin)
    if min(usable.width, usable.height) <= 0:
        raise ValueError("No usable lower name tag region remains after margins.")
    qr = None
    remaining = usable
    if qr_size is not None:
        if qr_size > min(usable.width, usable.height) + 1e-10:
            raise ValueError("Configured QR footprint cannot fit in the lower name tag region.")
        other = has_logo or has_contact
        qr = FieldBox(
            usable.right - qr_size if other else usable.x + (usable.width - qr_size) / 2,
            usable.y + (usable.height - qr_size) / 2,
            qr_size,
            qr_size,
        )
        if other:
            remaining = FieldBox(usable.x, usable.y, usable.width - qr_size - gap, usable.height)

    logo = contact = None
    if has_logo or has_contact:
        if remaining.width <= 0:
            raise ValueError("No lower name tag width remains beside the QR footprint.")
        if has_logo and has_contact:
            width = remaining.width - gap
            if width <= 0:
                raise ValueError("No lower name tag width remains for logo and contact.")
            logo_width = width / 3
            logo = FieldBox(remaining.x, remaining.y, logo_width, remaining.height)
            contact = FieldBox(logo.right + gap, remaining.y, width - logo_width, remaining.height)
        elif has_logo:
            logo = remaining
        else:
            contact = remaining
    return NameTagRegions(upper, lower, logo, contact, qr)


@dataclass(frozen=True)
class RegisteredFieldLayout:
    """Independent registered SVG block sidecars and the occupied text box."""

    components: dict[str, Path]
    bounds: FieldBox
    font_scale: float


def available_boxes(interior: FieldBox, obstacles: tuple[FieldBox, ...]) -> list[FieldBox]:
    """Enumerate empty rectangles using interior and obstacle edge coordinates."""
    if interior.width <= 0 or interior.height <= 0:
        return []
    xs = {interior.x, interior.right}
    ys = {interior.y, interior.bottom}
    for box in obstacles:
        for x in (box.x, box.right):
            if interior.x < x < interior.right:
                xs.add(x)
        for y in (box.y, box.bottom):
            if interior.y < y < interior.bottom:
                ys.add(y)
    result: list[FieldBox] = []
    for x in sorted(xs):
        for right in sorted(xs):
            for y in sorted(ys):
                for bottom in sorted(ys):
                    if right <= x or bottom <= y:
                        continue
                    candidate = FieldBox(x, y, right - x, bottom - y)
                    if not any(candidate.overlaps(box) for box in obstacles):
                        result.append(candidate)
    return result


def fit_field_box(
    interior: FieldBox,
    obstacles: tuple[FieldBox, ...],
    *,
    width_mm: float,
    height_mm: float,
    shape_size: float,
) -> tuple[FieldBox, float]:
    """Choose the largest feasible uniform text scale, preferring top/left ties."""
    if not all(math.isfinite(v) and v > 0 for v in (width_mm, height_mm, shape_size)):
        raise ValueError("Contact text requires positive finite measured dimensions.")
    candidates = available_boxes(interior, obstacles)
    if not candidates:
        raise ValueError("No free rectangle remains for contact fields; adjust Artwork or QR.")

    def factor(box: FieldBox) -> float:
        return min(1.0, box.width * shape_size / width_mm, box.height * shape_size / height_mm)

    box = max(
        candidates, key=lambda item: (factor(item), -item.y, -item.x, item.width * item.height)
    )
    return box, factor(box)


def _bounds_union(boxes: list[FieldBox]) -> FieldBox:
    x = min(box.x for box in boxes)
    y = min(box.y for box in boxes)
    return FieldBox(x, y, max(box.right for box in boxes) - x, max(box.bottom for box in boxes) - y)


@dataclass(frozen=True)
class MeasuredFields:
    """One nominal-size contact column with actual measured glyph bounds."""

    bounds_mm: FieldBox
    outlines: ET.Element
    block_names: tuple[str, ...]


def measure_fields(
    blocks: dict[str, list[str]],
    *,
    font_family: str,
    font_size: float,
    styles: dict[str, FieldStyle] | None = None,
    prominent: bool = False,
) -> MeasuredFields:
    """Measure and outline once, before choosing the registered placement."""
    if not blocks or not math.isfinite(font_size) or font_size <= 0:
        raise ValueError("Contact field measurement requires text and a positive font size.")
    # Use a physical measurement document whose user units are millimeters.
    # All output blocks reuse this exact document coordinate system.
    page_size = 1000.0
    root = ET.Element(
        f"{{{SVG}}}svg",
        {
            "width": f"{page_size:g}mm",
            "height": f"{page_size:g}mm",
            "viewBox": f"0 0 {page_size:g} {page_size:g}",
        },
    )
    y = 10.0
    line_ids: list[str] = []
    for block, lines in blocks.items():
        group = ET.SubElement(root, f"{{{SVG}}}g", {"id": f"field-block-{block}"})
        for line in lines:
            style = (styles or {}).get(block, default_field_style(block))
            size = font_size * style.size_scale
            if not math.isfinite(size) or size <= 0:
                raise ValueError("Contact field font size must be positive and finite.")
            weight = "bold" if prominent else style.weight
            _validate_font_glyphs(text=line, font_family=font_family, font_weight=weight)
            y += size
            line_id = f"field-line-{len(line_ids)}"
            line_ids.append(line_id)
            node = ET.SubElement(
                group,
                f"{{{SVG}}}text",
                {
                    "id": line_id,
                    "x": "10",
                    "y": f"{y:.12g}",
                    "font-family": font_family,
                    "font-size": f"{size:.12g}",
                    "font-weight": weight,
                },
            )
            node.text = line
            y += size * 0.4
        y += font_size * 0.25

    ET.register_namespace("", SVG)
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "fields-source.svg"
        outlines = Path(directory) / "fields-outlines.svg"
        ET.ElementTree(root).write(source, encoding="utf-8", xml_declaration=True)
        measurements = query_all(source)
        try:
            boxes = [FieldBox(**measurements[line_id]) for line_id in line_ids]
        except KeyError as exc:
            raise ValueError("Inkscape did not measure every contact field line.") from exc
        if any(box.width <= 0 or box.height <= 0 for box in boxes):
            raise ValueError("Contact field text has empty glyph geometry.")
        # Reject overlap caused by an unusual font rather than silently engraving it.
        if any(first.overlaps(second) for first, second in zip(boxes, boxes[1:], strict=False)):
            raise ValueError("Contact field font has overlapping lines; choose another font.")
        measured = _bounds_union(boxes)
        export_text_to_path(source, outlines)
        outlined = ET.parse(outlines).getroot()
        viewbox = outlined.get("viewBox", "").replace(",", " ").split()
        if [float(value) for value in viewbox] != [0.0, 0.0, page_size, page_size]:
            raise ValueError("Inkscape changed the contact field measurement coordinate system.")

    return MeasuredFields(measured, outlined, tuple(blocks))


def alignment_offset(slack: float, alignment: str) -> float:
    """Return the displacement of an occupied extent within an allocation."""
    if alignment in ("left", "top"):
        return 0.0
    if alignment in ("center", "middle"):
        return slack / 2
    if alignment in ("right", "bottom"):
        return slack
    raise ValueError(f"Unsupported Artwork alignment: {alignment!r}.")


def matched_field_regions(
    available: FieldBox,
    *,
    artwork_ratio: float,
    measurement: MeasuredFields,
    shape_size: float,
    font_size: float,
    min_font_size: float,
    gap: float,
    target_height_mm: float = 0.0,
    horizontal_align: str = "center",
    vertical_align: str = "middle",
) -> tuple[FieldBox, FieldBox]:
    """Fit an exact or maximal common occupied height within the remaining area."""
    text = measurement.bounds_mm
    if (
        not all(
            math.isfinite(value) and value > 0
            for value in (
                artwork_ratio,
                text.width,
                text.height,
                shape_size,
                font_size,
                min_font_size,
            )
        )
        or not math.isfinite(gap)
        or gap < 0
    ):
        raise ValueError(
            "matched-height requires positive measured Artwork and contact dimensions."
        )
    text_ratio = text.width / text.height
    separation = gap / shape_size
    maximum_height = min(
        available.height,
        (available.width - separation) / (artwork_ratio + text_ratio),
        text.height / shape_size,
    )
    if not math.isfinite(target_height_mm) or target_height_mm < 0:
        raise ValueError("matched-height requires a finite nonnegative target height.")
    height = target_height_mm / shape_size if target_height_mm else maximum_height
    if target_height_mm and height > maximum_height + 1e-9:
        raise ValueError(
            "matched-height exact Artwork size exceeds available space or nominal font size."
        )
    if height <= 0 or font_size * height * shape_size / text.height < min_font_size - 1e-9:
        raise ValueError(
            "matched-height contact fields cannot fit at shape_field_min_font_size; "
            "increase available space or adjust typography."
        )
    artwork_width = height * artwork_ratio
    text_width = height * text_ratio
    x = available.x + alignment_offset(
        available.width - artwork_width - separation - text_width, horizontal_align
    )
    y = available.y + alignment_offset(available.height - height, vertical_align)
    return (
        FieldBox(x, y, artwork_width, height),
        FieldBox(x + artwork_width + separation, y, text_width, height),
    )


def compose_fields(
    output_directory: Path,
    *,
    blocks: dict[str, list[str]],
    interior: FieldBox,
    obstacles: tuple[FieldBox, ...],
    shape_size: float,
    font_family: str,
    font_size: float,
    min_font_size: float,
    margin: float,
    gap: float,
    glyph_heights: tuple[float, float] | None = None,
    styles: dict[str, FieldStyle] | None = None,
    measurement: MeasuredFields | None = None,
    horizontal_align: str = "left",
    vertical_align: str = "top",
) -> RegisteredFieldLayout:
    """Measure real glyphs, fit one contact column, and persist outline blocks.

    Font sizes, margin and gap are physical millimeters. The same uniform
    transform is applied to every block. A single preferred-name block may
    instead specify measured glyph-height limits and center the scaled outlines.
    Anchor the independent block within the selected free rectangle without
    changing glyph sizes, internal left alignment or the free-rectangle search.
    Matched allocations and the preferred-name band retain their own anchors.
    No live SVG text is manufactured.
    """
    if horizontal_align not in ("left", "center", "right"):
        raise ValueError("Contact horizontal alignment must be left, center, or right.")
    if vertical_align not in ("top", "middle", "bottom"):
        raise ValueError("Contact vertical alignment must be top, middle, or bottom.")
    if measurement is not None and (horizontal_align != "left" or vertical_align != "top"):
        raise ValueError("matched-height contact alignment is controlled by Artwork anchors.")
    if not blocks:
        raise ValueError("Contact field composition requires participating text.")
    if glyph_heights is not None and (
        len(blocks) != 1
        or len(next(iter(blocks.values()))) != 1
        or not all(math.isfinite(value) for value in glyph_heights)
        or not 0 < glyph_heights[0] <= glyph_heights[1]
    ):
        raise ValueError("Measured glyph fitting requires one line and valid height limits.")
    if not all(math.isfinite(v) for v in (font_size, min_font_size, margin, gap, shape_size)):
        raise ValueError("Contact field dimensions must be finite.")
    if not 0 < min_font_size <= font_size or margin < 0 or gap < 0 or shape_size <= 0:
        raise ValueError("Invalid contact field size, margin or gap.")
    output_directory.mkdir(parents=True, exist_ok=True)
    measured_fields = measurement or measure_fields(
        blocks,
        font_family=font_family,
        font_size=font_size,
        styles=styles,
        prominent=glyph_heights is not None,
    )
    if tuple(blocks) != measured_fields.block_names:
        raise ValueError("Measured contact fields do not match the requested block order.")
    measured = measured_fields.bounds_mm
    outlined = measured_fields.outlines
    desired_scale = glyph_heights[1] / measured.height if glyph_heights else 1.0
    free, fit = fit_field_box(
        interior.inset(margin / shape_size),
        tuple(box.inset(-gap / shape_size) for box in obstacles),
        width_mm=measured.width * desired_scale,
        height_mm=measured.height * desired_scale,
        shape_size=shape_size,
    )
    scale = fit * desired_scale
    if glyph_heights is not None and measured.height * scale < glyph_heights[0] - 1e-9:
        raise ValueError("Preferred name cannot fit at shape_name_tag_min_glyph_height.")
    if glyph_heights is None and font_size * scale < min_font_size - 1e-9:
        raise ValueError(
            "Contact fields cannot fit at shape_field_min_font_size; reduce data or adjust layout."
        )

    occupied = FieldBox(
        free.x, free.y, measured.width * scale / shape_size, measured.height * scale / shape_size
    )
    if measurement is not None and any(
        abs(actual - expected) > 1e-9
        for actual, expected in (
            (occupied.x, interior.x),
            (occupied.y, interior.y),
            (occupied.width, interior.width),
            (occupied.height, interior.height),
        )
    ):
        raise ValueError("matched-height contact allocation conflicts with other foreground.")
    # Preferred-name glyphs always center in their protected band. Matched
    # contact occupies its exact region; only independent contact is anchored.
    if glyph_heights is not None:
        horizontal_align, vertical_align = "center", "middle"
    if measurement is None:
        occupied = FieldBox(
            free.x + alignment_offset(free.width - occupied.width, horizontal_align),
            free.y + alignment_offset(free.height - occupied.height, vertical_align),
            occupied.width,
            occupied.height,
        )
    transform = (
        f"translate({occupied.x:.12g} {occupied.y:.12g}) "
        f"scale({scale / shape_size:.12g}) "
        f"translate({-measured.x:.12g} {-measured.y:.12g})"
    )
    components: dict[str, Path] = {}
    for block in blocks:
        original = outlined.find(f".//*[@id='field-block-{block}']")
        if original is None or any(node.tag == f"{{{SVG}}}text" for node in original.iter()):
            raise ValueError(f"Inkscape did not outline contact block {block!r}.")
        if not any(node.tag == f"{{{SVG}}}path" and node.get("d") for node in original.iter()):
            raise ValueError(f"Contact block {block!r} has no outline paths.")
        # The source block is a direct child, with no ancestor transforms.
        if original not in list(outlined):
            raise ValueError("Inkscape changed the contact block hierarchy.")
        registered = ET.Element(f"{{{SVG}}}svg", {"viewBox": "-0.5 -0.5 1 1"})
        wrapper = ET.SubElement(registered, f"{{{SVG}}}g", {"transform": transform})
        wrapper.append(original)
        path = output_directory / f"field-{block}.svg"
        ET.register_namespace("", SVG)
        ET.ElementTree(registered).write(path, encoding="utf-8", xml_declaration=True)
        components[block] = path
    return RegisteredFieldLayout(components, occupied, scale)


def compose_name_tag_fields(
    output_directory: Path,
    *,
    name: str,
    blocks: dict[str, list[str]],
    interior: FieldBox,
    obstacles: tuple[FieldBox, ...],
    shape_size: float,
    font_family: str,
    font_size: float,
    min_font_size: float,
    margin: float,
    gap: float,
    name_fraction: float,
    glyph_heights: tuple[float, float],
    contact_region: FieldBox | None = None,
    styles: dict[str, FieldStyle] | None = None,
    measurement: MeasuredFields | None = None,
    horizontal_align: str = "left",
    vertical_align: str = "top",
) -> RegisteredFieldLayout:
    """Reserve a protected full-width name band; fit lower text independently."""
    upper, lower = name_tag_bands(interior, name_fraction)
    if any(upper.overlaps(box) for box in obstacles):
        raise ValueError("Name tag foreground overlaps the protected preferred-name region.")
    prominent = compose_fields(
        output_directory,
        blocks={"preferred-name": [name]},
        interior=upper,
        obstacles=(),
        shape_size=shape_size,
        font_family=font_family,
        font_size=font_size,
        min_font_size=min_font_size,
        margin=margin,
        gap=gap,
        glyph_heights=glyph_heights,
    )
    if not blocks:
        return RegisteredFieldLayout(prominent.components, prominent.bounds, 1.0)
    contact = compose_fields(
        output_directory,
        blocks=blocks,
        interior=contact_region if contact_region is not None else lower,
        obstacles=obstacles,
        shape_size=shape_size,
        font_family=font_family,
        font_size=font_size,
        min_font_size=min_font_size,
        margin=0.0 if contact_region is not None else margin,
        gap=gap,
        styles=styles,
        measurement=measurement,
        horizontal_align=horizontal_align,
        vertical_align=vertical_align,
    )
    return RegisteredFieldLayout(
        {**prominent.components, **contact.components},
        _bounds_union([prominent.bounds, contact.bounds]),
        contact.font_scale,
    )
