"""Windows source selection crosses only the mocked native process boundary."""

# File: tests/application/test_windows_source_selection.py
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

import base64
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from lowkey_artifact_builder.application import windows_dialog
from lowkey_artifact_builder.application.windows_dialog import SourceSelectionError, select_source


def _response(value: object) -> bytes:
    return base64.b64encode(json.dumps(value, ensure_ascii=False).encode("utf-8")) + b"\r\n"


def _host(monkeypatch: pytest.MonkeyPatch, platform: str, *available: str) -> None:
    monkeypatch.setattr(windows_dialog, "sys", SimpleNamespace(platform=platform))
    monkeypatch.setattr(
        windows_dialog.shutil,
        "which",
        lambda command: command if command in available else None,
    )


@pytest.mark.parametrize(
    ("folder", "folder_id"),
    [
        ("downloads", "374DE290-123F-4565-9164-39C4925E467B"),
        ("pictures", "33E28130-4E1E-4676-835A-98395C3BC3BB"),
    ],
)
def test_wsl_source_dialog_uses_host_known_folder_and_converts_selected_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, folder: str, folder_id: str
) -> None:
    _host(monkeypatch, "linux", "pwsh.exe", "wslpath")
    selected = tmp_path / "José's surf design.SVG"
    selected.write_bytes(b"artwork")
    windows_path = r"C:\Users\customer\OneDrive\José's surf design.SVG"
    run = Mock(
        side_effect=[
            subprocess.CompletedProcess([], 0, stdout=_response([windows_path])),
            subprocess.CompletedProcess([], 0, stdout=str(selected) + "\n"),
        ]
    )
    monkeypatch.setattr(windows_dialog.subprocess, "run", run)

    assert select_source(folder) == selected
    first, second = run.call_args_list
    argv = first.args[0]
    assert argv[:5] == ["pwsh.exe", "-NoProfile", "-NonInteractive", "-STA", "-EncodedCommand"]
    script = base64.b64decode(argv[5]).decode("utf-16-le")
    assert folder_id in script
    assert "SHGetKnownFolderPath" in script
    assert "$dialog.Multiselect = $false" in script
    assert "*.png;*.svg" in script
    assert "__FOLDER_ID__" not in script
    assert second.args[0] == ["wslpath", "-u", windows_path]
    assert first.kwargs["check"] and second.kwargs["check"]
    assert second.kwargs["encoding"] == "utf-8"
    assert selected.read_bytes() == b"artwork"


def test_native_windows_host_does_not_require_wslpath(monkeypatch: pytest.MonkeyPatch) -> None:
    _host(monkeypatch, "win32", "powershell.exe")
    run = Mock(return_value=subprocess.CompletedProcess([], 0, stdout=_response([])))
    monkeypatch.setattr(windows_dialog.subprocess, "run", run)
    assert select_source("downloads") is None
    assert run.call_count == 1
    assert run.call_args.args[0][0] == "powershell.exe"


def test_wsl_cancel_does_not_attempt_conversion(monkeypatch: pytest.MonkeyPatch) -> None:
    _host(monkeypatch, "linux", "pwsh.exe", "wslpath")
    run = Mock(return_value=subprocess.CompletedProcess([], 0, stdout=_response([])))
    monkeypatch.setattr(windows_dialog.subprocess, "run", run)
    assert select_source("pictures") is None
    assert run.call_count == 1


@pytest.mark.parametrize(
    ("platform", "available", "diagnostic"),
    [
        ("linux", (), "PowerShell"),
        ("linux", ("pwsh.exe",), "wslpath"),
        ("darwin", ("pwsh.exe", "wslpath"), "Windows or WSL"),
    ],
)
def test_missing_host_capabilities_do_not_launch_dialog(
    monkeypatch: pytest.MonkeyPatch, platform: str, available: tuple[str, ...], diagnostic: str
) -> None:
    _host(monkeypatch, platform, *available)
    run = Mock()
    monkeypatch.setattr(windows_dialog.subprocess, "run", run)
    with pytest.raises(SourceSelectionError, match=diagnostic):
        select_source("downloads")
    run.assert_not_called()


@pytest.mark.parametrize(
    "payload",
    [
        "C:/a.svg",
        {"file": "C:/a.svg"},
        [""],
        [None],
        ["relative.svg"],
        ["C:drive-relative.svg"],
        ["C:/a.svg", "C:/b.svg"],
    ],
)
def test_invalid_dialog_response_cannot_trigger_conversion(
    monkeypatch: pytest.MonkeyPatch, payload: object
) -> None:
    _host(monkeypatch, "linux", "pwsh.exe", "wslpath")
    run = Mock(return_value=subprocess.CompletedProcess([], 0, stdout=_response(payload)))
    monkeypatch.setattr(windows_dialog.subprocess, "run", run)
    with pytest.raises(SourceSelectionError):
        select_source("downloads")
    assert run.call_count == 1


def test_invalid_encoded_dialog_response_is_actionable(monkeypatch: pytest.MonkeyPatch) -> None:
    _host(monkeypatch, "linux", "pwsh.exe", "wslpath")
    run = Mock(return_value=subprocess.CompletedProcess([], 0, stdout=b"unexpected output!"))
    monkeypatch.setattr(windows_dialog.subprocess, "run", run)
    with pytest.raises(SourceSelectionError, match="Invalid Windows file selection response"):
        select_source("downloads")


@pytest.mark.parametrize("during_conversion", [False, True])
def test_host_process_failure_reports_diagnostic(
    monkeypatch: pytest.MonkeyPatch, during_conversion: bool
) -> None:
    _host(monkeypatch, "linux", "pwsh.exe", "wslpath")
    failure = subprocess.CalledProcessError(1, ["command"], stderr=b"native host unavailable")
    responses: list[object] = []
    if during_conversion:
        responses.append(subprocess.CompletedProcess([], 0, stdout=_response(["C:/art.svg"])))
    responses.append(failure)
    monkeypatch.setattr(windows_dialog.subprocess, "run", Mock(side_effect=responses))
    with pytest.raises(SourceSelectionError, match="native host unavailable"):
        select_source("pictures")


@pytest.mark.parametrize("kind", ["relative", "missing", "unsupported", "symlink", "multiline"])
def test_converted_path_must_be_accessible_supported_regular_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    _host(monkeypatch, "linux", "pwsh.exe", "wslpath")
    path = tmp_path / "art.svg"
    if kind == "relative":
        converted = "relative.svg"
    elif kind == "unsupported":
        path = tmp_path / "art.jpg"
        path.write_bytes(b"art")
        converted = str(path)
    elif kind == "symlink":
        original = tmp_path / "original.svg"
        original.write_bytes(b"art")
        path.symlink_to(original)
        converted = str(path)
    elif kind == "multiline":
        converted = str(path) + "\nextra"
    else:
        converted = str(path)
    run = Mock(
        side_effect=[
            subprocess.CompletedProcess([], 0, stdout=_response(["C:/art.svg"])),
            subprocess.CompletedProcess([], 0, stdout=converted + "\n"),
        ]
    )
    monkeypatch.setattr(windows_dialog.subprocess, "run", run)
    with pytest.raises(SourceSelectionError):
        select_source("downloads")
