"""Serialize registered Artwork without extrusion or printer-color assignment."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from lowkey_artifact_builder.engine import StageContext
from lowkey_artifact_builder.tools.svg import namespace_fragment, presentation_dimensions

from ..attachment import select_attachment_layer
from ..loop import Bounds, create_loop_geometry
from .extrude import _envelope_bounds, _envelope_cardinal_attachment, _load_vector_manifest

NS = "http://www.w3.org/2000/svg"


def write_vector_svg(
    manifest: Path,
    output: Path,
    context: StageContext | None = None,
    *,
    presentation_size: float = 100.0,
) -> None:
    registered = _load_vector_manifest(manifest)
    extent = registered.registered_extent
    root = ET.Element(
        f"{{{NS}}}svg",
        {"viewBox": f"0 0 {extent} {extent}", "width": str(extent), "height": str(extent)},
    )
    group = ET.SubElement(root, f"{{{NS}}}g")
    for layer in registered.layers:
        source = ET.parse(layer.path).getroot()
        namespace_fragment(source, f"layer-{layer.index}")
        component = ET.SubElement(group, f"{{{NS}}}g", {"id": f"artwork-color-{layer.index}"})
        # Preserve registered transforms and presentation attributes.
        for key, value in source.attrib.items():
            if key not in {"id", "width", "height", "viewBox", "version"}:
                component.set(key, value)
        for child in source:
            component.append(child)
    if context is not None:
        x0, y0, x1, y1 = _envelope_bounds(registered.envelope)
        size = float(context.resolver("artwork_size"))
        scale = size / max(x1 - x0, y1 - y0)
        w, h = (x1 - x0) * scale, (y1 - y0) * scale
        group.set(
            "transform",
            f"translate({-(x0 + x1) * scale / 2} {-(y0 + y1) * scale / 2}) scale({scale})",
        )
        left, top, right, bottom = -w / 2, -h / 2, w / 2, h / 2
        diameter = float(context.resolver("loop_inner_diameter"))
        if diameter > 0:
            width = float(context.resolver("loop_width"))
            position = int(context.resolver("loop_position"))
            ax, ay = _envelope_cardinal_attachment(
                registered.envelope,
                registered_extent=extent,
                envelope_bounds=(x0, y0, x1, y1),
                artwork_size=size,
                position=position,
            )
            bounds = Bounds(
                min_x=ax if position == -90 else -w / 2,
                max_x=ax if position == 90 else w / 2,
                min_y=ay if position == 180 else -h / 2,
                max_y=ay if position == 0 else h / 2,
            )
            loop = create_loop_geometry(
                envelope_bounds=bounds, inner_diameter=diameter, width=width, position=position
            )
            cx, cy, r, inner = loop.center_x, -loop.center_y, loop.outer_radius, loop.inner_radius
            color = select_attachment_layer(registered, position=position).artifact_color
            fill = "#{:02x}{:02x}{:02x}".format(*color)

            def circle(radius: float) -> str:
                return f"M {cx - radius} {cy} a {radius} {radius} 0 1 0 {2 * radius} 0 a {radius} {radius} 0 1 0 {-2 * radius} 0 Z"

            ET.SubElement(
                root,
                f"{{{NS}}}path",
                {
                    "id": "attachment",
                    "fill": fill,
                    "fill-rule": "evenodd",
                    "d": circle(r) + " " + circle(inner),
                },
            )
            left, top, right, bottom = (
                min(left, cx - r),
                min(top, cy - r),
                max(right, cx + r),
                max(bottom, cy + r),
            )
        root.set("viewBox", f"{left} {top} {right - left} {bottom - top}")
        root.set("width", f"{right - left}mm")
        root.set("height", f"{bottom - top}mm")
    if context is None:
        width, height = presentation_dimensions(extent, extent, presentation_size)
        root.set("width", width)
        root.set("height", height)
    ET.register_namespace("", NS)
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)


def execute(context: StageContext) -> None:
    write_vector_svg(context.input("vector.manifest"), context.output("artifact"), context)
