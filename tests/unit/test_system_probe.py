"""Local system facts for the Dashboard."""

from __future__ import annotations

import platform
from pathlib import Path

import PySide6

from msf_nexus.domain.system_info import METASPLOIT_NOT_CHECKED, UNKNOWN
from msf_nexus.integration.detection.system_probe import (
    MAX_VALUE_LENGTH,
    parse_os_release,
    probe_system,
    read_os_release,
)

KALI = """\
# comment
PRETTY_NAME="Kali GNU/Linux Rolling"
NAME="Kali GNU/Linux"
VERSION_ID='2026.4'
ID=kali
not a valid line
lowercase=ignored
"""


def test_parse_os_release_handles_quotes_comments_and_junk() -> None:
    data = parse_os_release(KALI)
    assert data["PRETTY_NAME"] == "Kali GNU/Linux Rolling"
    assert data["VERSION_ID"] == "2026.4"
    assert data["ID"] == "kali"
    assert "lowercase" not in data


def test_parse_os_release_strips_control_characters_and_caps_length() -> None:
    hostile = 'PRETTY_NAME="Evil\x1b[31m\x07OS"\nNAME="' + "A" * 5000 + '"\n'
    data = parse_os_release(hostile)
    assert data["PRETTY_NAME"] == "Evil[31mOS"
    assert len(data["NAME"]) == MAX_VALUE_LENGTH


def test_read_os_release_falls_back_to_second_path(tmp_path: Path) -> None:
    second = tmp_path / "usr-lib-os-release"
    second.write_text('PRETTY_NAME="Debian GNU/Linux 13 (trixie)"\n')
    data = read_os_release([tmp_path / "missing", second])
    assert data["PRETTY_NAME"] == "Debian GNU/Linux 13 (trixie)"


def test_missing_os_release_reports_unknown(tmp_path: Path) -> None:
    info = probe_system("9.9.9", os_release_paths=[tmp_path / "missing"])
    assert info.distribution == UNKNOWN


def test_name_and_version_used_without_pretty_name(tmp_path: Path) -> None:
    release = tmp_path / "os-release"
    release.write_text('NAME="Ubuntu"\nVERSION="26.04 LTS"\n')
    info = probe_system("1.0", os_release_paths=[release])
    assert info.distribution == "Ubuntu 26.04 LTS"


def test_probe_reports_real_runtime_facts(tmp_path: Path) -> None:
    release = tmp_path / "os-release"
    release.write_text(KALI)
    info = probe_system("1.2.3", os_release_paths=[release])
    assert info.app_version == "1.2.3"
    assert info.distribution == "Kali GNU/Linux Rolling"
    assert info.python_version == platform.python_version()
    assert info.architecture == platform.machine()
    assert info.os_name == platform.system()
    assert info.pyside6_version == PySide6.__version__
    assert info.metasploit_status == METASPLOIT_NOT_CHECKED
