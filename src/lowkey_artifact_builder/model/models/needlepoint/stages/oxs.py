"""Export a validated counted-stitch grid as basic OXS XML."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import Any
from xml.etree import ElementTree as ET

from lowkey_artifact_builder.engine import StageContext

from .grid import read_document, validate_grid


def _xml_text(value: str) -> str:
    """Reject characters that cannot be represented in XML 1.0."""
    if any(
        not (
            ord(char) in (9, 10, 13)
            or 0x20 <= ord(char) <= 0xD7FF
            or 0xE000 <= ord(char) <= 0xFFFD
            or 0x10000 <= ord(char) <= 0x10FFFF
        )
        for char in value
    ):
        raise ValueError("Needlepoint thread identity contains an invalid XML character.")
    return value


def chart_xml(document: dict[str, Any]) -> bytes:
    """Encode one full stitch per occupied cell, with separate cloth index zero."""
    layout = validate_grid(document)
    chart = ET.Element("chart")
    ET.SubElement(
        chart,
        "properties",
        {
            "software": "lowkey-artifact-builder",
            "chartwidth": str(layout.columns),
            "chartheight": str(layout.rows),
            "stitchesperinch": str(layout.mesh),
            "stitchesperinch_y": str(layout.mesh),
            "palettecount": str(len(document["palette"])),
        },
    )
    palette = ET.SubElement(chart, "palette")
    ET.SubElement(
        palette,
        "palette_item",
        index="0",
        number="cloth",
        name="cloth",
        color="FFFFFF",
        printcolor="FFFFFF",
    )
    source = document["palette_source"]
    for index, entry in enumerate(document["palette"], start=1):
        rgb = entry["rgb"]
        number = f"{source['brand']} {entry['code']}" if source["mode"] == "thread" else rgb
        name = entry["name"] if source["mode"] == "thread" else rgb
        ET.SubElement(
            palette,
            "palette_item",
            index=str(index),
            number=_xml_text(number),
            name=_xml_text(name),
            color=rgb,
            printcolor=rgb,
        )
    fullstitches = ET.SubElement(chart, "fullstitches")
    for y, row in enumerate(document["cells"]):
        for x, cell in enumerate(row):
            if cell != -1:
                ET.SubElement(fullstitches, "stitch", x=str(x), y=str(y), palindex=str(cell + 1))
    ET.SubElement(chart, "backstitches")
    return ET.tostring(chart, encoding="utf-8", xml_declaration=True)


def execute(context: StageContext) -> None:
    data = chart_xml(read_document(context.input("grid.grid")))
    output = context.output("artifact")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
