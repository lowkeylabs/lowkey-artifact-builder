"""Shared SVG fragment and presentation helpers."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET


def namespace_fragment(root: ET.Element, prefix: str) -> None:
    """Qualify local identifiers before merging independently authored fragments."""
    ids = {
        value: f"{prefix}-{value}"
        for element in root.iter()
        if (value := element.get("id")) is not None
    }
    for element in root.iter():
        for key, value in list(element.attrib.items()):
            if key == "id":
                element.set(key, ids[value])
            elif key.rsplit("}", 1)[-1] == "href" and value.startswith("#"):
                element.set(key, "#" + ids.get(value[1:], value[1:]))
            else:
                element.set(
                    key,
                    re.sub(
                        r"url\(\s*(['\"]?)#([^)'\"\s]+)\1\s*\)",
                        lambda match: f"url(#{ids.get(match[2], match[2])})",
                        value,
                    ),
                )


def presentation_dimensions(width: float, height: float, size: float) -> tuple[str, str]:
    """Return physical page dimensions without changing registered coordinates."""
    if not math.isfinite(size) or size <= 0:
        raise ValueError("artwork_svg_size must be positive and finite.")
    scale = size / max(width, height)
    return f"{width * scale:.12g}mm", f"{height * scale:.12g}mm"
