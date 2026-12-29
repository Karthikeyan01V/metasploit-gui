"""Collect real facts about the local machine.

Sources: :mod:`platform`, ``/etc/os-release`` (falling back to
``/usr/lib/os-release``) and the installed PySide6. Nothing is spawned and
nothing touches the network. File contents are treated as untrusted text:
size-capped, control characters stripped.
"""

from __future__ import annotations

import platform
import re
from collections.abc import Sequence
from pathlib import Path

import PySide6
from PySide6 import QtCore

from msf_nexus.domain.system_info import UNKNOWN, SystemInfo

__all__ = ["OS_RELEASE_PATHS", "parse_os_release", "probe_system", "read_os_release"]

OS_RELEASE_PATHS: tuple[Path, ...] = (Path("/etc/os-release"), Path("/usr/lib/os-release"))
MAX_OS_RELEASE_BYTES = 64 * 1024
MAX_VALUE_LENGTH = 200

_KEY = re.compile(r"^[A-Z][A-Z0-9_]*$")
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def _clean(value: str) -> str:
    return _CONTROL.sub("", value).strip()[:MAX_VALUE_LENGTH]


def parse_os_release(text: str) -> dict[str, str]:
    """Parse os-release(5) ``KEY=value`` lines. Malformed lines are skipped."""
    result: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if not _KEY.match(key):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        result[key] = _clean(value)
    return result


def read_os_release(paths: Sequence[Path] = OS_RELEASE_PATHS) -> dict[str, str]:
    """Return the first readable os-release file, parsed. Empty if none."""
    for path in paths:
        try:
            with path.open("rb") as handle:
                data = handle.read(MAX_OS_RELEASE_BYTES)
        except OSError:
            continue
        return parse_os_release(data.decode("utf-8", errors="replace"))
    return {}


def _distribution_name(os_release: dict[str, str]) -> str:
    pretty = os_release.get("PRETTY_NAME")
    if pretty:
        return pretty
    name = os_release.get("NAME")
    if name:
        version = os_release.get("VERSION", "")
        return f"{name} {version}".strip()
    return UNKNOWN


def probe_system(
    app_version: str,
    os_release_paths: Sequence[Path] = OS_RELEASE_PATHS,
) -> SystemInfo:
    """Gather the Dashboard facts. Unknown values are reported as ``Unknown``."""
    return SystemInfo(
        app_version=app_version,
        os_name=_clean(platform.system()) or UNKNOWN,
        kernel_release=_clean(platform.release()) or UNKNOWN,
        distribution=_distribution_name(read_os_release(os_release_paths)),
        architecture=_clean(platform.machine()) or UNKNOWN,
        python_version=platform.python_version(),
        pyside6_version=str(PySide6.__version__),
        qt_version=QtCore.qVersion(),
    )
