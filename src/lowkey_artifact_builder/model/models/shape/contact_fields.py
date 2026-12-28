"""SHAPE contact field normalization, vCard intake and QR payloads."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from lowkey_artifact_builder.model.validation import ConfigurationResolver

type FieldValue = str | list[str] | list[list[str]]
type ContactFields = dict[str, FieldValue]

_SCALARS = frozenset(
    {
        "preferred_name",
        "formatted_name",
        "family_name",
        "given_name",
        "additional_name",
        "honorific_prefix",
        "honorific_suffix",
        "title",
        "role",
        "logo",
        "photograph",
    }
)
_LISTS = frozenset(
    {"organization", "telephone", "mobile", "fax", "email", "website", "social", "custom"}
)
_NAME_PARTS = (
    "family_name",
    "given_name",
    "additional_name",
    "honorific_prefix",
    "honorific_suffix",
)


def _strings(value: object, field: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"shape_field.{field} must be an array of strings.")
    items = cast(list[object], value)
    if not all(isinstance(item, str) for item in items):
        raise ValueError(f"shape_field.{field} must be an array of strings.")
    return [str(item) for item in items]


def normalize_fields(value: object) -> ContactFields:
    """Validate the TOML vocabulary without losing explicit empty overrides."""
    if not isinstance(value, Mapping):
        raise ValueError("shape_field and shape_field_imported must be tables.")
    table = cast(Mapping[object, object], value)
    result: ContactFields = {}
    for key, item in table.items():
        if not isinstance(key, str):
            raise ValueError("Contact field names must be strings.")
        if key in _SCALARS:
            if not isinstance(item, str):
                raise ValueError(f"shape_field.{key} must be a string.")
            result[key] = item
        elif key in _LISTS:
            result[key] = _strings(item, key)
        elif key == "address":
            if not isinstance(item, list):
                raise ValueError("shape_field.address must be an array of seven-part arrays.")
            addresses = [_strings(row, key) for row in cast(list[object], item)]
            if any(len(row) != 7 for row in addresses):
                raise ValueError("Each shape_field.address must contain seven vCard ADR parts.")
            result[key] = addresses
        else:
            raise ValueError(f"Unknown shape_field name: {key!r}.")
    return result


def effective_fields(resolver: ConfigurationResolver) -> ContactFields:
    """Authored TOML fields override imported values, including empty values."""
    return {
        **normalize_fields(resolver("shape_field_imported")),
        **normalize_fields(resolver("shape_field")),
    }


def scalar(fields: ContactFields, key: str) -> str:
    value = fields.get(key, "")
    if not isinstance(value, str):
        raise ValueError(f"shape_field.{key} must be a string.")
    return value


def values(fields: ContactFields, key: str) -> list[str]:
    return _strings(fields.get(key, []), key)


def addresses(fields: ContactFields) -> list[list[str]]:
    value = fields.get("address", [])
    if not isinstance(value, list):
        raise ValueError("shape_field.address must be an array.")
    return [_strings(row, "address") for row in value]


def display_name(fields: ContactFields) -> str:
    return scalar(fields, "formatted_name").strip() or " ".join(
        scalar(fields, key).strip()
        for key in (
            "honorific_prefix",
            "given_name",
            "additional_name",
            "family_name",
            "honorific_suffix",
        )
        if scalar(fields, key).strip()
    )


def preferred_name(fields: ContactFields) -> str:
    """Resolve one display name without guessing from structured full names."""
    name = (
        scalar(fields, "preferred_name").strip()
        or scalar(fields, "given_name").strip()
        or scalar(fields, "formatted_name").strip()
    )
    if not name:
        raise ValueError("Name tag requires a preferred_name, given_name, or formatted_name.")
    if len(name.splitlines()) != 1:
        raise ValueError("Name tag preferred name must be a single line.")
    return name


def _split_escaped(value: str, delimiter: str) -> list[str]:
    parts: list[str] = []
    current: list[str] = []
    escaped = False
    for char in value:
        if escaped:
            current.extend(("\\", char))
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == delimiter:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    if escaped:
        raise ValueError("vCard contains an incomplete escape sequence.")
    parts.append("".join(current))
    return parts


def _unescape(value: str) -> str:
    result: list[str] = []
    escaped = False
    for char in value:
        if escaped:
            result.append("\n" if char in "nN" else char)
            escaped = False
        elif char == "\\":
            escaped = True
        else:
            result.append(char)
    if escaped:
        raise ValueError("vCard contains an incomplete escape sequence.")
    return "".join(result)


def _property(line: str) -> tuple[str, str, str]:
    quoted = False
    for index, char in enumerate(line):
        if char == '"':
            quoted = not quoted
        elif char == ":" and not quoted:
            header = line[:index]
            name = header.split(";", 1)[0].rsplit(".", 1)[-1].upper()
            return name, header.upper(), line[index + 1 :]
    raise ValueError("vCard contains a property without a value separator.")


def parse_vcard(text: str) -> ContactFields:
    """Read one UTF-8 vCard 3.0/4.0; unfold and decode textual properties.

    Unsupported or unrelated properties are ignored. No URI is dereferenced.
    Embedded media, notes, birthdays and other non-card data are not imported.
    """
    lines: list[str] = []
    for line in text.removeprefix("\ufeff").splitlines():
        if line.startswith((" ", "\t")):
            if not lines:
                raise ValueError("vCard begins with a continuation line.")
            lines[-1] += line[1:]
        elif line.strip():
            lines.append(line)
    if (
        len(lines) < 3
        or lines[0].upper() != "BEGIN:VCARD"
        or lines[-1].upper() != "END:VCARD"
        or any(line.upper() in {"BEGIN:VCARD", "END:VCARD"} for line in lines[1:-1])
    ):
        raise ValueError("Expected exactly one complete vCard.")
    properties = [_property(line) for line in lines[1:-1]]
    versions = [value for name, _, value in properties if name == "VERSION"]
    if versions not in (["3.0"], ["4.0"]):
        raise ValueError("Only UTF-8 vCard versions 3.0 and 4.0 are supported.")
    result: ContactFields = {}
    repeated: dict[str, list[str]] = {}
    address_rows: list[list[str]] = []
    scalar_names = {"FN": "formatted_name", "TITLE": "title", "ROLE": "role"}
    list_names = {
        "TEL": "telephone",
        "EMAIL": "email",
        "URL": "website",
        "IMPP": "social",
        "SOCIALPROFILE": "social",
        "X-SOCIALPROFILE": "social",
    }
    for name, header, raw in properties:
        if name in scalar_names or name in list_names or name in {"N", "ORG", "ADR", "NICKNAME"}:
            if "ENCODING=QUOTED-PRINTABLE" in header or (
                "CHARSET=" in header and "CHARSET=UTF-8" not in header
            ):
                raise ValueError("vCard text must be UTF-8 without quoted-printable encoding.")
        if name in scalar_names:
            result.setdefault(scalar_names[name], _unescape(raw))
        elif name == "NICKNAME":
            # vCard allows an ordered comma-separated list; retain the first
            # nonempty nickname as the single preferred display name.
            for part in _split_escaped(raw, ","):
                if nickname := _unescape(part).strip():
                    result.setdefault("preferred_name", nickname)
                    break
        elif name == "N":
            parts = [_unescape(part) for part in _split_escaped(raw, ";")]
            if len(parts) != 5:
                raise ValueError("vCard N must have five structured parts.")
            for key, part in zip(_NAME_PARTS, parts, strict=True):
                result.setdefault(key, part)
        elif name == "ORG":
            result.setdefault(
                "organization", [_unescape(part) for part in _split_escaped(raw, ";")]
            )
        elif name == "ADR":
            parts = [_unescape(part) for part in _split_escaped(raw, ";")]
            if len(parts) != 7:
                raise ValueError("vCard ADR must have seven structured parts.")
            address_rows.append(parts)
        elif name in list_names:
            value = _unescape(raw)
            field = list_names[name]
            if name == "TEL":
                if value.lower().startswith("tel:"):
                    value = value[4:]
                types = {
                    item.strip()
                    for parameter in header.split(";")[1:]
                    if parameter.startswith("TYPE=")
                    for item in parameter[5:].strip('"').split(",")
                }
                if "FAX" in types:
                    field = "fax"
                elif types.intersection({"CELL", "MOBILE"}):
                    field = "mobile"
            if value:
                repeated.setdefault(field, []).append(value)
        elif name in {"LOGO", "PHOTO"} and raw.lower().startswith(("https://", "http://")):
            result.setdefault("logo" if name == "LOGO" else "photograph", raw)
    result.update(repeated)
    if address_rows:
        result["address"] = address_rows
    if not display_name(result) and not any(
        part.strip() for part in values(result, "organization")
    ):
        raise ValueError("vCard requires a name or organization for contact identification.")
    return result


def read_vcard(path: Path) -> ContactFields:
    """Read a supplied file without modifying it or accessing remote resources."""
    if path.suffix.lower() not in {".vcf", ".vcard"}:
        raise ValueError("Contact input must be a .vcf or .vcard file.")
    try:
        return parse_vcard(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Could not read UTF-8 vCard {path.name!r}.") from exc


def _escape(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
    )


def _fold(line: str) -> str:
    """Fold at 75 UTF-8 octets without splitting a Unicode code point."""
    pieces: list[str] = []
    current = ""
    size = 0
    for char in line:
        count = len(char.encode("utf-8"))
        if size + count > 75:
            pieces.append(current)
            current = " "
            size = 1
        current += char
        size += count
    pieces.append(current)
    return "\r\n".join(pieces)


def serialize_vcard(fields: ContactFields) -> str:
    """Generate a deterministic vCard 4.0 from the effective contact data."""
    name = display_name(fields) or next(
        (part.strip() for part in values(fields, "organization") if part.strip()), ""
    )
    if not name:
        raise ValueError("vCard QR requires a contact name or organization.")
    lines = ["BEGIN:VCARD", "VERSION:4.0", f"FN:{_escape(name)}"]
    parts = [scalar(fields, key) for key in _NAME_PARTS]
    if any(parts):
        lines.append("N:" + ";".join(map(_escape, parts)))
    org = values(fields, "organization")
    if any(org):
        lines.append("ORG:" + ";".join(map(_escape, org)))
    for field, prop in (("title", "TITLE"), ("role", "ROLE")):
        if value := scalar(fields, field):
            lines.append(f"{prop}:{_escape(value)}")
    for row in addresses(fields):
        if any(row):
            lines.append("ADR:" + ";".join(map(_escape, row)))
    for field, prop in (
        ("telephone", "TEL;VALUE=text"),
        ("mobile", "TEL;TYPE=cell;VALUE=text"),
        ("fax", "TEL;TYPE=fax;VALUE=text"),
        ("email", "EMAIL"),
        ("website", "URL"),
        ("social", "X-SOCIALPROFILE"),
    ):
        for value in values(fields, field):
            if value:
                # URL is URI-valued in vCard 4.0; reject line injection.
                if field == "website":
                    if "\r" in value or "\n" in value:
                        raise ValueError("vCard website must be a single-line URI.")
                    lines.append(f"{prop}:{value}")
                else:
                    lines.append(f"{prop}:{_escape(value)}")
    lines.append("END:VCARD")
    return "\r\n".join(map(_fold, lines)) + "\r\n"


def qr_payload(resolver: ConfigurationResolver, fields: ContactFields) -> str:
    """Explicit legacy payload wins; otherwise use the selected contact mode."""
    raw = resolver("shape_qr_payload")
    mode = resolver("shape_qr_mode")
    if not isinstance(raw, str):
        raise ValueError("shape_qr_payload must be a string.")
    if mode not in ("custom", "website", "vcard"):
        raise ValueError("shape_qr_mode must be custom, website, or vcard.")
    if raw or mode == "custom":
        return raw
    if mode == "website":
        return next((value for value in values(fields, "website") if value.strip()), "")
    if not any(
        value
        for key, value in fields.items()
        if key not in {"custom", "logo", "photograph", "preferred_name"}
    ):
        return ""
    return serialize_vcard(fields)


def contact_blocks(fields: ContactFields) -> dict[str, list[str]]:
    """Ordered semantic text blocks; omit empty lines and non-text media."""
    blocks = {
        "identity": [display_name(fields)],
        "organization": [
            *values(fields, "organization"),
            scalar(fields, "title"),
            scalar(fields, "role"),
        ],
        "address": [part for row in addresses(fields) for part in row],
        "telephone": [
            *values(fields, "telephone"),
            *(f"Mobile: {value}" for value in values(fields, "mobile") if value.strip()),
            *(f"Fax: {value}" for value in values(fields, "fax") if value.strip()),
        ],
        "electronic": [*values(fields, "email"), *values(fields, "website")],
        "social": values(fields, "social"),
        "custom": values(fields, "custom"),
    }
    return {
        key: lines
        for key, items in blocks.items()
        if (lines := [line.strip() for item in items for line in item.splitlines() if line.strip()])
    }


# Display vocabulary is intentionally distinct from vCard storage.
DISPLAY_FIELDS = (
    "identity",
    "organization",
    "title",
    "role",
    "address",
    "telephone",
    "mobile",
    "fax",
    "email",
    "website",
    "social",
    "custom",
)


@dataclass(frozen=True)
class FieldStyle:
    """Relative em size and weight for a visible semantic field."""

    size_scale: float
    weight: str


def default_field_style(field: str) -> FieldStyle:
    return FieldStyle(1.3, "bold") if field == "identity" else FieldStyle(1.0, "normal")


def presentation_settings(
    resolver: ConfigurationResolver,
) -> tuple[list[str], dict[str, FieldStyle]]:
    """Validate display policy without altering or reserializing contact data."""
    raw_order = resolver("shape_field_order")
    if not isinstance(raw_order, list):
        raise ValueError("shape_field_order must be an array of display-field identifiers.")
    order: list[str] = []
    for value in cast(list[object], raw_order):
        if not isinstance(value, str) or value not in DISPLAY_FIELDS or value in order:
            raise ValueError(
                f"shape_field_order contains an invalid or duplicate field: {value!r}."
            )
        order.append(value)

    raw_styles = resolver("shape_field_styles")
    if not isinstance(raw_styles, Mapping):
        raise ValueError("shape_field_styles must be a table of display-field styles.")
    styles: dict[str, FieldStyle] = {}
    for field, value in cast(Mapping[object, object], raw_styles).items():
        if not isinstance(field, str) or field not in DISPLAY_FIELDS:
            raise ValueError(f"shape_field_styles contains an unknown display field: {field!r}.")
        if not isinstance(value, Mapping):
            raise ValueError(f"shape_field_styles.{field} must be a table.")
        style = cast(Mapping[object, object], value)
        if any(key not in ("size_scale", "weight") for key in style):
            raise ValueError(f"shape_field_styles.{field} contains an unsupported property.")
        default = default_field_style(field)
        size = style.get("size_scale", default.size_scale)
        weight = style.get("weight", default.weight)
        if (
            isinstance(size, bool)
            or not isinstance(size, int | float)
            or not math.isfinite(size)
            or size <= 0
        ):
            raise ValueError(f"shape_field_styles.{field}.size_scale must be positive and finite.")
        if not isinstance(weight, str) or weight not in ("normal", "bold"):
            raise ValueError(f"shape_field_styles.{field}.weight must be normal or bold.")
        styles[field] = FieldStyle(float(size), weight)
    return order, styles


def presentation_blocks(
    fields: ContactFields, order: list[str], styles: dict[str, FieldStyle]
) -> dict[str, list[str]]:
    """Emit the legacy grouped blocks or explicitly selected granular blocks."""
    if not order and not styles:
        return contact_blocks(fields)

    blocks = {
        "identity": [display_name(fields)],
        "organization": values(fields, "organization"),
        "title": [scalar(fields, "title")],
        "role": [scalar(fields, "role")],
        "address": [part for row in addresses(fields) for part in row],
        "telephone": values(fields, "telephone"),
        "mobile": [f"Mobile: {value}" for value in values(fields, "mobile") if value.strip()],
        "fax": [f"Fax: {value}" for value in values(fields, "fax") if value.strip()],
        "email": values(fields, "email"),
        "website": values(fields, "website"),
        "social": values(fields, "social"),
        "custom": values(fields, "custom"),
    }
    return {
        field: lines
        for field in (order or DISPLAY_FIELDS)
        if (
            lines := [
                line.strip() for item in blocks[field] for line in item.splitlines() if line.strip()
            ]
        )
    }
