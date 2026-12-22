"""Hybrid SVG registration refuses unsupported content rather than flattening it."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from lowkey_artifact_builder.model.models.artwork.hybrid_svg import (
    HybridSVGError,
    register_hybrid_svg,
)


def _hybrid() -> tuple[str, str]:
    buffer = BytesIO()
    with Image.new("RGBA", (10, 10), "red") as image:
        image.save(buffer, format="PNG")
    data = base64.b64encode(buffer.getvalue()).decode("ascii")
    bitmap = f'<image width="10" height="10" href="data:image/png;base64,{data}"/>'
    path = '<path fill="#333f49" d="M1 1 H9 V9 H1 Z"/>'
    return bitmap, path


@pytest.mark.parametrize(
    ("case", "diagnostic"),
    [
        ("image-only", "exactly one"),
        ("vector-only", "exactly one"),
        ("two-images", "exactly one"),
        ("external", "self-contained"),
        ("mask", "attribute"),
        ("gradient", "element"),
        ("text", "element"),
        ("open", "closed"),
        ("outside", "beyond"),
        ("rotated", "transforms"),
        ("css", "attribute"),
    ],
)
def test_hybrid_rejects_unsupported_appearance(tmp_path: Path, case: str, diagnostic: str) -> None:
    bitmap, path = _hybrid()
    content = {
        "image-only": bitmap,
        "vector-only": path,
        "two-images": bitmap + bitmap + path,
        "external": '<image href="photo.png" width="10" height="10"/>' + path,
        "mask": bitmap + path.replace("<path", '<path mask="url(#mask)"'),
        "gradient": bitmap + path + "<defs><linearGradient id='color'/></defs>",
        "text": bitmap + path + "<text>live text</text>",
        "open": bitmap + path.replace(" Z", ""),
        "outside": bitmap + path.replace("H9", "H11"),
        "rotated": bitmap.replace("<image ", '<image transform="rotate(15)" ') + path,
        "css": bitmap + path.replace("<path", '<path style="opacity:0.5"'),
    }[case]
    input_svg = tmp_path / "source.svg"
    input_svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" '
        f'viewBox="0 0 10 10">{content}</svg>',
        encoding="utf-8",
    )
    output = tmp_path / "registered.svg"
    with pytest.raises(HybridSVGError, match=diagnostic):
        register_hybrid_svg(input_svg, output, presentation_size=100)
    assert not output.exists()
