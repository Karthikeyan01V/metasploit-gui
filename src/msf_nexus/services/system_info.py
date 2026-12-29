"""Use case: describe the local system for the Dashboard."""

from __future__ import annotations

from msf_nexus import __version__
from msf_nexus.domain.system_info import SystemInfo
from msf_nexus.integration.detection.system_probe import probe_system

__all__ = ["get_system_info"]


def get_system_info() -> SystemInfo:
    """Return real local facts. Metasploit is not checked in v0.1."""
    return probe_system(app_version=__version__)
