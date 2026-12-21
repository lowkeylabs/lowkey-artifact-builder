"""Read-only native Windows source selection, on Windows or through WSL."""

# File: src/lowkey_artifact_builder/application/windows_dialog.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64
import json
import shutil
import subprocess
import sys
from pathlib import Path, PureWindowsPath
from typing import cast

# Windows Known Folder IDs, not assumed paths under USERPROFILE. In particular,
# Pictures and Downloads may be redirected by the operator or organization.
_KNOWN_FOLDERS = {
    "downloads": "374DE290-123F-4565-9164-39C4925E467B",
    "pictures": "33E28130-4E1E-4676-835A-98395C3BC3BB",
}
SOURCE_ALIASES = frozenset(_KNOWN_FOLDERS)


class SourceSelectionError(RuntimeError):
    """A native dialog could not safely return a selected source."""


def _host_commands() -> tuple[str, str | None]:
    """Return the Windows PowerShell executable and optional WSL converter."""
    if sys.platform not in {"win32", "linux"}:
        raise SourceSelectionError("Windows source selection requires Windows or WSL.")

    powershell = shutil.which("pwsh.exe") or shutil.which("powershell.exe")
    if powershell is None:
        raise SourceSelectionError(
            "Windows source selection requires Windows PowerShell (pwsh.exe or powershell.exe)."
        )
    if sys.platform == "win32":
        return powershell, None

    converter = shutil.which("wslpath")
    if converter is None:
        raise SourceSelectionError("Windows source selection on Linux requires WSL and wslpath.")
    return powershell, converter


def _dialog_script(folder: str) -> str:
    """Resolve the host Known Folder and select exactly one supported file."""
    return r"""
$ErrorActionPreference = 'Stop'
try {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class ArtifactKnownFolder {
    [DllImport("shell32.dll")]
    private static extern int SHGetKnownFolderPath(
        ref Guid id, uint flags, IntPtr token, out IntPtr path);
    public static string Get(string value) {
        Guid id = new Guid(value);
        IntPtr path = IntPtr.Zero;
        try {
            int result = SHGetKnownFolderPath(ref id, 0, IntPtr.Zero, out path);
            if (result != 0) Marshal.ThrowExceptionForHR(result);
            return Marshal.PtrToStringUni(path);
        } finally {
            if (path != IntPtr.Zero) Marshal.FreeCoTaskMem(path);
        }
    }
}
'@
    $dir = [ArtifactKnownFolder]::Get('__FOLDER_ID__')
    if (-not [IO.Directory]::Exists($dir)) {
        throw "Windows cannot access the requested source folder: $dir"
    }
    $dialog = New-Object System.Windows.Forms.OpenFileDialog
    try {
        $dialog.InitialDirectory = $dir
        $dialog.Title = 'Select Artifact source artwork'
        $dialog.Multiselect = $false
        $dialog.CheckFileExists = $true
        $dialog.CheckPathExists = $true
        $dialog.RestoreDirectory = $true
        $dialog.Filter = 'Artifact artwork (*.png;*.svg)|*.png;*.svg'
        $files = @()
        if ($dialog.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
            $files = @($dialog.FileName)
        }
        $json = ConvertTo-Json -InputObject $files -Compress
        [Console]::WriteLine([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($json)))
    } finally { $dialog.Dispose() }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
""".replace("__FOLDER_ID__", _KNOWN_FOLDERS[folder])


def _select(powershell: str, folder: str) -> str | None:
    command = base64.b64encode(_dialog_script(folder).encode("utf-16-le")).decode("ascii")
    result = subprocess.run(
        [
            powershell,
            "-NoProfile",
            "-NonInteractive",
            "-STA",
            "-EncodedCommand",
            command,
        ],
        check=True,
        capture_output=True,
    )
    try:
        payload: object = json.loads(
            base64.b64decode(result.stdout.strip(), validate=True).decode("utf-8")
        )
    except ValueError as exc:
        raise SourceSelectionError("Invalid Windows file selection response.") from exc

    if not isinstance(payload, list):
        raise SourceSelectionError("Invalid Windows file selection response.")
    items = cast(list[object], payload)
    if not items:
        return None
    selected = items[0]
    if len(items) != 1 or not isinstance(selected, str):
        raise SourceSelectionError("Windows dialog must return exactly one selected file.")
    if "\0" in selected or not PureWindowsPath(selected).is_absolute():
        raise SourceSelectionError("Windows dialog returned an invalid file path.")
    return selected


def _convert(converter: str, value: str) -> Path:
    result = subprocess.run(
        [converter, "-u", value],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    converted = result.stdout.rstrip("\r\n")
    if not converted or "\0" in converted or "\n" in converted or "\r" in converted:
        raise SourceSelectionError("Invalid WSL path conversion response.")
    return Path(converted)


def select_source(folder: str) -> Path | None:
    """Return one accessible PNG/SVG path; cancellation returns None.

    No files are created, moved, copied or removed in this platform boundary.
    """
    if folder not in SOURCE_ALIASES:
        raise SourceSelectionError(f"Unknown Windows source selector: {folder!r}.")
    powershell, converter = _host_commands()
    try:
        selected = _select(powershell, folder)
        if selected is None:
            return None
        path = _convert(converter, selected) if converter is not None else Path(selected)
        if not path.is_absolute() or path.is_symlink() or not path.is_file():
            raise SourceSelectionError(f"Selected source is not an accessible regular file: {path}")
        if path.suffix.lower() not in {".png", ".svg"}:
            raise SourceSelectionError("Artifact source must be a PNG or SVG file.")
        return path
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr
        if isinstance(detail, bytes):
            detail = detail.decode("utf-8", errors="replace")
        raise SourceSelectionError(f"Windows file selection failed: {detail or exc}") from exc
    except (OSError, UnicodeError) as exc:
        raise SourceSelectionError(f"Windows file selection failed: {exc}") from exc
