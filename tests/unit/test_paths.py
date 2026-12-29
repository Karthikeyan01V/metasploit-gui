"""XDG paths and private permissions."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

import msf_nexus.main as entry
from msf_nexus.core.paths import (
    APP_DIR_NAME,
    InsecurePathError,
    create_private_file,
    ensure_app_dirs,
    ensure_private_dir,
    resolve_app_paths,
)
from msf_nexus.main import EXIT_INSECURE_PATH, main


def mode(path: Path) -> int:
    return stat.S_IMODE(os.lstat(path).st_mode)


def test_defaults_follow_xdg_spec(tmp_path: Path) -> None:
    paths = resolve_app_paths(env={}, home=tmp_path)
    assert paths.config == tmp_path / ".config" / APP_DIR_NAME
    assert paths.data == tmp_path / ".local" / "share" / APP_DIR_NAME
    assert paths.state == tmp_path / ".local" / "state" / APP_DIR_NAME
    assert paths.runtime is None
    assert paths.log_file == paths.state / "msf-nexus.log"


def test_xdg_variables_are_honoured(tmp_path: Path) -> None:
    env = {
        "XDG_CONFIG_HOME": str(tmp_path / "c"),
        "XDG_DATA_HOME": str(tmp_path / "d"),
        "XDG_STATE_HOME": str(tmp_path / "s"),
        "XDG_RUNTIME_DIR": str(tmp_path / "r"),
    }
    paths = resolve_app_paths(env=env, home=tmp_path / "home")
    assert paths.config == tmp_path / "c" / APP_DIR_NAME
    assert paths.data == tmp_path / "d" / APP_DIR_NAME
    assert paths.state == tmp_path / "s" / APP_DIR_NAME
    assert paths.runtime == tmp_path / "r" / APP_DIR_NAME


def test_relative_xdg_values_are_ignored(tmp_path: Path) -> None:
    env = {"XDG_CONFIG_HOME": "relative/dir", "XDG_RUNTIME_DIR": "run"}
    paths = resolve_app_paths(env=env, home=tmp_path)
    assert paths.config == tmp_path / ".config" / APP_DIR_NAME
    assert paths.runtime is None


def test_ensure_private_dir_creates_0700(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b" / APP_DIR_NAME
    ensure_private_dir(target)
    assert target.is_dir()
    assert mode(target) == 0o700


def test_ensure_private_dir_tightens_open_permissions(tmp_path: Path) -> None:
    target = tmp_path / "open"
    target.mkdir()
    os.chmod(target, 0o755)
    ensure_private_dir(target)
    assert mode(target) == 0o700


def test_ensure_private_dir_rejects_symlink(tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real)
    with pytest.raises(InsecurePathError, match="symbolic link"):
        ensure_private_dir(link)


def test_ensure_private_dir_rejects_regular_file(tmp_path: Path) -> None:
    target = tmp_path / "file"
    target.write_text("x")
    with pytest.raises(FileExistsError):
        ensure_private_dir(target)


def test_ensure_private_dir_rejects_other_owner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "theirs"
    target.mkdir(mode=0o700)
    real_uid = os.getuid()
    monkeypatch.setattr(os, "getuid", lambda: real_uid + 1)
    with pytest.raises(InsecurePathError, match="another user"):
        ensure_private_dir(target)


def test_ensure_app_dirs_creates_all_available(tmp_path: Path) -> None:
    env = {"XDG_RUNTIME_DIR": str(tmp_path / "run")}
    paths = resolve_app_paths(env=env, home=tmp_path)
    ensure_app_dirs(paths)
    assert paths.runtime is not None
    for directory in (paths.config, paths.data, paths.state, paths.runtime):
        assert mode(directory) == 0o700


def test_create_private_file_is_0600_even_with_permissive_umask(tmp_path: Path) -> None:
    old = os.umask(0)
    try:
        target = create_private_file(tmp_path / "secret.txt")
    finally:
        os.umask(old)
    assert mode(target) == 0o600


def test_create_private_file_fixes_existing_mode(tmp_path: Path) -> None:
    target = tmp_path / "existing.txt"
    target.write_text("x")
    os.chmod(target, 0o644)
    create_private_file(target)
    assert mode(target) == 0o600
    assert target.read_text() == "x"  # existing content is kept


def test_create_private_file_refuses_symlink(tmp_path: Path) -> None:
    victim = tmp_path / "victim.txt"
    victim.write_text("do not touch")
    os.chmod(victim, 0o644)
    link = tmp_path / "planted"
    link.symlink_to(victim)
    with pytest.raises(InsecurePathError):
        create_private_file(link)
    assert mode(victim) == 0o644


def test_main_reports_insecure_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A symlinked state directory stops start-up with a clear message."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    state_home = tmp_path / "state"
    state_home.mkdir()
    (state_home / APP_DIR_NAME).symlink_to(elsewhere)
    monkeypatch.setenv("XDG_STATE_HOME", str(state_home))
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.setattr(os, "umask", lambda mask: 0o022)
    monkeypatch.setattr(entry, "_launch_gui", lambda paths: 0)

    assert main([]) == EXIT_INSECURE_PATH
    assert "cannot start" in capsys.readouterr().err
