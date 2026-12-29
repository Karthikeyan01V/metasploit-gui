"""Version handling and ``--version`` behaviour."""

from __future__ import annotations

import re
import subprocess
import sys
from importlib.metadata import version as installed_version

import pytest

import msf_nexus
from msf_nexus.main import main

# PEP 440 public version (release, optional pre/post/dev segments).
PEP440 = re.compile(r"^\d+(\.\d+)*((a|b|rc)\d+)?(\.post\d+)?(\.dev\d+)?$")


def test_version_is_pep440() -> None:
    assert PEP440.match(msf_nexus.__version__), msf_nexus.__version__


def test_version_is_single_sourced() -> None:
    # pyproject.toml reads msf_nexus.__version__, so the installed metadata must agree.
    assert installed_version("msf-nexus") == msf_nexus.__version__


def test_version_flag_prints_one_line_and_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert out == f"msf-nexus {msf_nexus.__version__}\n"


def test_version_flag_works_without_qt_or_side_effects(isolated_xdg: object) -> None:
    """``--version`` must not import Qt or create any directory."""
    code = (
        "import sys\n"
        "from msf_nexus.main import main\n"
        "try:\n"
        "    main(['--version'])\n"
        "except SystemExit as e:\n"
        "    assert e.code == 0\n"
        "print('QT_LOADED' if any(m.startswith('PySide6') for m in sys.modules) else 'QT_FREE')\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=60, check=True
    )
    assert result.stdout.strip().endswith("QT_FREE")
    home = isolated_xdg
    assert not (home / ".local").exists()  # type: ignore[operator]
    assert not (home / ".config").exists()  # type: ignore[operator]


def test_python_dash_m_entry_point() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "msf_nexus", "--version"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == f"msf-nexus {msf_nexus.__version__}"


def test_unknown_option_fails(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--no-such-option"])
    assert exc.value.code == 2
    assert "unrecognized arguments" in capsys.readouterr().err
