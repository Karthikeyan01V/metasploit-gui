"""Shared fixtures. Every test runs with private, throw-away XDG directories."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

# Headless by default; an explicit QT_QPA_PLATFORM from the caller wins.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def isolated_xdg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point HOME and every XDG variable into ``tmp_path``.

    No test may ever read or write the real user's directories.
    """
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_RUNTIME_DIR"):
        monkeypatch.delenv(var, raising=False)
    return home
