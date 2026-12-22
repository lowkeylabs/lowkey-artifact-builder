"""Write native xTool Studio directory-format XS projects from SVG Products."""

# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import hashlib
import json
import os
import tempfile
import time
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from .xs_defaults import (
    CANVAS,
    COVER_BASE64,
    COVER_METADATA,
    DEVICES,
    PERSISTENCE_METADATA,
    PROJECT,
)
from .xs_svg import SVGDisplays, read_svg_displays


class XSError(ValueError):
    """An invalid or unsupported XS assembly request."""


@dataclass(frozen=True)
class XSCanvas:
    """One named physical SVG Product to include in the project."""

    name: str
    svg: Path


def validate_xs_destination(output: Path) -> None:
    """Never replace an existing output (including dangling symlinks)."""
    if output.suffix.lower() != ".xs":
        raise XSError("XS output must have the .xs extension.")
    if output.exists() or output.is_symlink():
        raise XSError(f"XS output already exists: {output}")
    if not output.parent.is_dir():
        raise XSError(f"XS output directory does not exist: {output.parent}")


def _json(archive: ZipFile, name: str, data: object) -> None:
    archive.writestr(name, json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2))


def _binding_id() -> str:
    return "binding:" + uuid4().hex[:12]


def _processing(
    cid: str, displays: list[dict[str, Any]], defaults: dict[str, Any]
) -> dict[str, Any]:
    """Construct editable import bindings, not a manufacturing recipe."""
    profiles = defaults["profiles"]
    ids = {record["processingType"]: key for key, record in profiles.items()}
    groups: dict[str, list[str]] = {}
    for display in displays:
        if display["type"] == "BITMAP":
            op = "BITMAP_ENGRAVING"
        elif display["isFill"]:
            op = "FILL_VECTOR_ENGRAVING"
        else:
            op = "VECTOR_ENGRAVING"
        groups.setdefault(op, []).append(display["id"])
    bindings: list[dict[str, Any]] = []
    for op, display_ids in groups.items():
        primary = _binding_id()
        bindings.append(
            {
                "bindingId": primary,
                "canvasId": cid,
                "mode": "LASER_PLANE",
                "baseProfileId": ids[op],
                "displayIds": display_ids,
            }
        )
        alternatives = (
            ("INK_PRINT",)
            if op == "BITMAP_ENGRAVING"
            else ("VECTOR_ENGRAVING", "FILL_VECTOR_ENGRAVING", "VECTOR_CUTTING", "INK_PRINT")
        )
        for alternative in alternatives:
            if alternative == op or alternative not in ids:
                continue
            bindings.append(
                {
                    "bindingId": _binding_id(),
                    "canvasId": cid,
                    "mode": "LASER_PLANE",
                    "baseProfileId": ids[alternative],
                    "displayIds": [],
                    "shadowOf": primary,
                }
            )
    return {
        "id": cid,
        "activeMode": "LASER_PLANE",
        "modes": {
            "LASER_PLANE": {
                "ignoredDisplayIds": [],
                "data": deepcopy(defaults["mode_data"]),
                "profileRefs": list(dict.fromkeys(b["baseProfileId"] for b in bindings)),
                "patches": {},
                "bindings": bindings,
            }
        },
    }


def _write_project(
    archive: ZipFile, canvases: Sequence[XSCanvas], output: Path, device_name: str
) -> None:
    defaults = DEVICES[device_name]
    device = deepcopy(defaults["device"])
    device["processing"] = {}
    canvas_ids: list[str] = []
    images_written: set[str] = set()
    vectors: dict[str, str] = {}
    for selected in canvases:
        converted: SVGDisplays = read_svg_displays(selected.svg, selected.name)
        cid = str(uuid4())
        canvas_ids.append(cid)
        for resource, pixels in converted.images.items():
            if resource in images_written:
                continue
            archive.writestr(resource, pixels)
            _json(
                archive,
                resource + ".meta.json",
                {
                    "ref": resource,
                    "metadata": {
                        "kind": "image",
                        "source": {"type": "workspace", "value": Path(resource).name},
                    },
                },
            )
            images_written.add(resource)
        for display in converted.displays:
            if "dPath" not in display:
                continue
            data = display["dPath"]
            encoded = data.encode("utf-8")
            # Observed native SVG bucket record form; inline small paths.
            if len(encoded) >= 4096:
                digest = hashlib.sha256(encoded).hexdigest()
                vectors[digest] = data
                del display["dPath"]
                display["vectorRef"] = {
                    "vectorHash": digest,
                    "bucketType": "svg",
                    "originalField": "dPath",
                }
        canvas = deepcopy(CANVAS)
        canvas.update(
            id=cid,
            title=selected.name,
            layerData=converted.layers,
            groupData=converted.groups,
            chunkLayout={
                "displayCount": len(converted.displays),
                "chunkCount": 1,
                "chunkIndexes": [0],
            },
        )
        _json(archive, f"canvases/{cid}.json", canvas)
        _json(
            archive,
            f"canvases/{cid}/displays-0.json",
            {
                "canvasId": cid,
                "chunkIndex": 0,
                "displays": list(reversed(converted.displays)),
            },
        )
        device["processing"][cid] = _processing(cid, converted.displays, defaults)
    if vectors:
        _json(
            archive,
            "vectors/svg/index.json",
            {
                "bucketType": "svg",
                "version": "1.0",
                "entryCount": len(vectors),
                "entries": {
                    key: {"hash": key, "size": len(d.encode("utf-8"))} for key, d in vectors.items()
                },
            },
        )
        _json(
            archive,
            "vectors/svg/data-0.json",
            {
                "bucketType": "svg",
                "chunkIndex": 0,
                "entries": vectors,
            },
        )
    project = deepcopy(PROJECT)
    pid = str(uuid4())
    now = time.time_ns() // 1_000_000
    project.update(
        projectId=pid,
        projectTraceID=pid,
        projectName=output.stem,
        created=now,
        modify=now,
        activeCanvasId=canvas_ids[0],
        activeDeviceId=device["id"],
        modules={"canvases": canvas_ids, "devices": [device["id"]]},
        customProjectData={"projectTraceID": pid},
    )
    project["schemaMeta"]["migratedAt"] = now
    project["versionInfo"]["savedAt"] = now
    archive.writestr(".format", b"v2")
    _json(archive, "project.json", project)
    _json(archive, f"devices/device-{device['id']}.json", device)
    _json(archive, "profiles.json", {"profiles": defaults["profiles"]})
    _json(archive, "meta/persistence-meta.json", PERSISTENCE_METADATA)
    _json(archive, "resources/project-cover.png.meta.json", COVER_METADATA)
    archive.writestr("resources/project-cover.png", base64.b64decode(COVER_BASE64))


def write_xs(
    output: Path, canvases: Sequence[XSCanvas], *, device: str, version: str = "2.0.0"
) -> None:
    """Publish a self-contained native project exclusively, only on success."""
    validate_xs_destination(output)
    if version != "2.0.0":
        raise XSError(f"Unsupported XS version {version!r}; supported version is 2.0.0.")
    if device not in DEVICES:
        raise XSError(f"Unsupported XS device {device!r}; select m2 or x1.")
    names = [canvas.name.casefold() for canvas in canvases]
    if not names or any(not name.strip() for name in names) or len(set(names)) != len(names):
        raise XSError("XS requires nonempty, unique canvas names.")
    # Temporary archive in the destination directory. An exclusive hard link
    # publishes the completed file without any check-then-overwrite race.
    # On a filesystem without hard links, fail instead of risking overwrite.
    fd, filename = tempfile.mkstemp(prefix=".xs-", suffix=".tmp", dir=output.parent)
    temp = Path(filename)
    try:
        os.close(fd)
        with ZipFile(temp, "w", compression=ZIP_DEFLATED) as archive:
            _write_project(archive, canvases, output, device)
        try:
            os.link(temp, output)
        except FileExistsError as exc:
            raise XSError(f"XS output already exists: {output}") from exc
        except OSError as exc:
            raise XSError(f"Could not publish XS exclusively to {output}: {exc}") from exc
    finally:
        temp.unlink(missing_ok=True)
