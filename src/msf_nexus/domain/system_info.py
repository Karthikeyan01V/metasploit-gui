"""Facts about the local machine shown on the Dashboard."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["METASPLOIT_NOT_CHECKED", "UNKNOWN", "SystemInfo"]

UNKNOWN = "Unknown"

# v0.1 never looks for Metasploit. Framework detection arrives in v0.2 (M3).
METASPLOIT_NOT_CHECKED = "Not checked yet – Planned for v0.2"


@dataclass(frozen=True)
class SystemInfo:
    app_version: str
    os_name: str
    kernel_release: str
    distribution: str
    architecture: str
    python_version: str
    pyside6_version: str
    qt_version: str
    metasploit_status: str = METASPLOIT_NOT_CHECKED
