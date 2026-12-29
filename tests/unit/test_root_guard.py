"""Root execution protection."""

from __future__ import annotations

import io
import os
from pathlib import Path

import pytest

import msf_nexus.main as entry
from msf_nexus.core.paths import AppPaths
from msf_nexus.main import EXIT_ROOT_REFUSED, check_root, main


def test_normal_user_is_allowed() -> None:
    err = io.StringIO()
    assert check_root(allow_root=False, euid=1000, stderr=err) is None
    assert err.getvalue() == ""


def test_root_is_refused_by_default() -> None:
    err = io.StringIO()
    assert check_root(allow_root=False, euid=0, stderr=err) == EXIT_ROOT_REFUSED
    message = err.getvalue()
    assert "refuses to run as root" in message
    assert "--allow-root" in message  # tells the user how to override, and why not to


def test_root_with_override_continues_with_warning() -> None:
    err = io.StringIO()
    assert check_root(allow_root=True, euid=0, stderr=err) is None
    assert "WARNING" in err.getvalue()


def test_main_refuses_root_before_touching_disk_or_qt(
    monkeypatch: pytest.MonkeyPatch, isolated_xdg: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(os, "geteuid", lambda: 0)

    def must_not_run(paths: AppPaths) -> int:
        raise AssertionError("the GUI must not start as root without --allow-root")

    monkeypatch.setattr(entry, "_launch_gui", must_not_run)

    assert main([]) == EXIT_ROOT_REFUSED
    assert "refuses to run as root" in capsys.readouterr().err
    # Nothing was created in the (fake) home directory.
    assert list(isolated_xdg.iterdir()) == []


def test_main_allows_root_only_with_explicit_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    launched: list[AppPaths] = []

    def fake_launch(paths: AppPaths) -> int:
        launched.append(paths)
        return 0

    monkeypatch.setattr(entry, "_launch_gui", fake_launch)
    monkeypatch.setattr(os, "umask", lambda mask: 0o022)  # keep the test process umask

    assert main(["--allow-root"]) == 0
    assert len(launched) == 1
    assert "WARNING" in capsys.readouterr().err
    log_text = launched[0].log_file.read_text(encoding="utf-8")
    assert "Running as root because --allow-root was given" in log_text


def test_main_starts_for_normal_user(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.setattr(os, "umask", lambda mask: 0o022)
    monkeypatch.setattr(entry, "_launch_gui", lambda paths: 0)
    assert main([]) == 0
