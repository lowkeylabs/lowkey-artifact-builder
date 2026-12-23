"""Printable palette/key generated only from the validated canonical Grid."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from html import escape
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Flowable, LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

from lowkey_artifact_builder.engine import StageContext

from .grid import read_document, validate_grid


def _text(value: str, style: ParagraphStyle) -> Paragraph:
    """Preserve unsupported characters visibly rather than substituting glyphs."""
    printable = "".join(char if char.isprintable() else ascii(char)[1:-1] for char in value)
    display = printable.encode("cp1252", errors="backslashreplace").decode("cp1252")
    return Paragraph(escape(display), style)


def palette_pdf(document: dict[str, Any], artifact_id: str) -> bytes:
    """Create a deterministic, printable key in canonical index order."""
    layout = validate_grid(document)
    palette = document["palette"]
    source = document["palette_source"]
    occupied = sum(entry["count"] for entry in palette)
    unstitched = layout.columns * layout.rows - occupied
    mapped = source["mode"] == "thread"

    title = ParagraphStyle(
        "PaletteTitle", fontName="Helvetica-Bold", fontSize=20, leading=24
    )
    body = ParagraphStyle("PaletteBody", fontName="Helvetica", fontSize=10, leading=13)
    header = ParagraphStyle(
        "PaletteHeader",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=colors.white,
    )
    right = ParagraphStyle("PaletteCount", parent=body, alignment=2)
    muted = ParagraphStyle("PaletteNote", parent=body, textColor=colors.HexColor("#475569"))
    story: list[Flowable] = [
        _text("Needlepoint palette", title),
        Spacer(1, 8),
        _text(f"Artifact: {artifact_id}", body),
        _text(
            f"{layout.columns} x {layout.rows} stitches | {layout.mesh} mesh | "
            f"{layout.columns / layout.mesh:.2f} x {layout.rows / layout.mesh:.2f} in",
            body,
        ),
        _text(
            f"{len(palette)} colors | Total occupied stitches: {occupied:,} | "
            f"Unstitched: {unstitched:,}",
            body,
        ),
        _text(
            f"Thread catalog: {source['brand']} ({source['version']})"
            if mapped
            else "Unrestricted RGB palette - no manufacturer thread assignment.",
            muted,
        ),
        Spacer(1, 14),
    ]

    labels = (
        ("Index", "Swatch", "RGB", "Thread code / name", "Stitches", "Share")
        if mapped
        else ("Index", "Swatch", "RGB", "Stitches", "Share")
    )
    widths = (40, 56, 86, 210, 76, 56) if mapped else (54, 120, 160, 110, 80)
    rows: list[list[str | Paragraph]] = [[_text(label, header) for label in labels]]
    for entry in palette:
        row: list[str | Paragraph] = [
            _text(str(entry["index"]), body),
            "",
            _text(f"#{entry['rgb']}", body),
        ]
        if mapped:
            row.append(_text(f"{entry['code']} / {entry['name']}", body))
        row.extend(
            (
                _text(f"{entry['count']:,}", right),
                _text(f"{entry['count'] / occupied:.1%}", right),
            )
        )
        rows.append(row)

    table = LongTable(
        rows, colWidths=widths, repeatRows=1, splitInRow=1, hAlign="LEFT"
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263342")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#CBD5E1")),
                ("BOX", (1, 1), (1, -1), 0.4, colors.HexColor("#94A3B8")),
                *[
                    ("BACKGROUND", (1, index), (1, index), colors.HexColor(f"#{entry['rgb']}"))
                    for index, entry in enumerate(palette, 1)
                ],
            ]
        )
    )
    story.extend((table, Spacer(1, 10)))
    story.append(
        _text(
            "Share is the fraction of occupied stitches. RGB swatches are display colors; "
            "printed colors depend on printer and paper. Counts are not thread-length estimates.",
            muted,
        )
    )

    buffer = BytesIO()
    pdf = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=38,
        rightMargin=38,
        topMargin=36,
        bottomMargin=36,
        title="Needlepoint palette",
        author="lowkey-artifact-builder",
        invariant=1,
        pageCompression=0,
    )
    pdf.build(story)
    return buffer.getvalue()


def execute(context: StageContext) -> None:
    data = palette_pdf(read_document(context.input("grid.grid")), context.artifact_id)
    output = context.output("palette")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
