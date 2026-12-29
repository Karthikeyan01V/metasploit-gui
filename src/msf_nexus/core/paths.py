"""XDG base-directory handling with private permissions.

Locations follow ARCHITECTURE.md section 10 and the XDG Base Directory
Specification:

* config  -> ``$XDG_CONFIG_HOME/msf-nexus`` (default ``~/.config/msf-nexus``)
* data    -> ``$XDG_DATA_HOME/msf-nexus``   (default ``~/.local/share/msf-nexus``)
* state   -> ``$XDG_STATE_HOME/msf-nexus``  (default ``~/.local/state/msf-nexus``)
* runtime -> ``$XDG_RUNTIME_DIR/msf-nexus`` (no default; ``None`` if unset)

Directories are created with mode 0700 and sensitive files with mode 0600.
Per the specification, an XDG variable that holds a relative path is invalid
and is ignored.

Standard library only (``core`` layer).
"""

from __future__ import annotations

import os
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "APP_DIR_NAME",
    "PRIVATE_DIR_MODE",
    "PRIVATE_FILE_MODE",
    "AppPaths",
    "InsecurePathError",
    "create_private_file",
    "ensure_app_dirs",
    "ensure_private_dir",
    "resolve_app_paths",
]

APP_DIR_NAME = "msf-nexus"
PRIVATE_DIR_MODE = 0o700
PRIVATE_FILE_MODE = 0o600


class InsecurePathError(RuntimeError):
    """A path cannot be used safely (wrong owner, symlink, wrong type)."""


@dataclass(frozen=True)
class AppPaths:
    """Resolved application directories. Nothing is created on disk."""

    config: Path
    data: Path
    state: Path
    runtime: Path | None

    @property
    def log_file(self) -> Path:
        return self.state / "msf-nexus.log"


def _xdg_dir(env: Mapping[str, str], var: str, default: Path) -> Path:
    value = env.get(var, "")
    if value and os.path.isabs(value):
        return Path(value)
    return default


def resolve_app_paths(
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> AppPaths:
    """Work out the application directories from the environment.

    ``env`` and ``home`` exist so tests can inject values; they default to
    ``os.environ`` and the user's home directory.
    """
    environ: Mapping[str, str] = os.environ if env is None else env
    home_dir = Path.home() if home is None else home

    config = _xdg_dir(environ, "XDG_CONFIG_HOME", home_dir / ".config")
    data = _xdg_dir(environ, "XDG_DATA_HOME", home_dir / ".local" / "share")
    state = _xdg_dir(environ, "XDG_STATE_HOME", home_dir / ".local" / "state")

    runtime_base = environ.get("XDG_RUNTIME_DIR", "")
    runtime = (
        Path(runtime_base) / APP_DIR_NAME if runtime_base and os.path.isabs(runtime_base) else None
    )

    return AppPaths(
        config=config / APP_DIR_NAME,
        data=data / APP_DIR_NAME,
        state=state / APP_DIR_NAME,
        runtime=runtime,
    )


def ensure_private_dir(path: Path) -> Path:
    """Create ``path`` (and parents) and make sure only the owner can use it.

    Raises :class:`InsecurePathError` if the path is a symlink, is not a
    directory, or belongs to another user. A directory we own whose mode is
    too open is tightened to 0700.
    """
    path.mkdir(mode=PRIVATE_DIR_MODE, parents=True, exist_ok=True)

    info = os.lstat(path)
    if stat.S_ISLNK(info.st_mode):
        raise InsecurePathError(f"Refusing to use {path}: it is a symbolic link.")
    if not stat.S_ISDIR(info.st_mode):
        raise InsecurePathError(f"Refusing to use {path}: it is not a directory.")
    if info.st_uid != os.getuid():
        raise InsecurePathError(f"Refusing to use {path}: it is owned by another user.")
    if stat.S_IMODE(info.st_mode) != PRIVATE_DIR_MODE:
        os.chmod(path, PRIVATE_DIR_MODE)
    return path


def ensure_app_dirs(paths: AppPaths) -> None:
    """Create every available application directory with mode 0700."""
    for directory in (paths.config, paths.data, paths.state, paths.runtime):
        if directory is not None:
            ensure_private_dir(directory)


def create_private_file(path: Path) -> Path:
    """Create ``path`` if needed and force mode 0600.

    Symbolic links are never followed, so a planted link cannot redirect the
    write to another file.
    """
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(path, flags, PRIVATE_FILE_MODE)
    except OSError as exc:
        raise InsecurePathError(f"Refusing to use {path}: {exc.strerror}.") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise InsecurePathError(f"Refusing to use {path}: it is not a regular file.")
        if info.st_uid != os.getuid():
            raise InsecurePathError(f"Refusing to use {path}: it is owned by another user.")
        os.fchmod(fd, PRIVATE_FILE_MODE)
    finally:
        os.close(fd)
    return path
