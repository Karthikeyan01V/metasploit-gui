"""Command-line entry point: argument parsing, root guard, logging bootstrap.

Order matters:

1. Parse arguments. ``--version`` prints and exits here, before Qt is
   imported, so it works on a machine without a display.
2. Refuse to run as root unless ``--allow-root`` is given, before anything is
   written to disk (root-owned files in a user's home would break later runs).
3. Tighten the umask, create the private XDG directories and start logging.
4. Import Qt and open the window.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from collections.abc import Sequence
from typing import TextIO

from msf_nexus import APP_NAME, __version__
from msf_nexus.core.logging_setup import setup_logging
from msf_nexus.core.paths import AppPaths, InsecurePathError, ensure_app_dirs, resolve_app_paths

__all__ = ["EXIT_INSECURE_PATH", "EXIT_ROOT_REFUSED", "build_parser", "check_root", "main"]

EXIT_ROOT_REFUSED = 77  # EX_NOPERM from sysexits.h
EXIT_INSECURE_PATH = 73  # EX_CANTCREAT from sysexits.h

ROOT_REFUSAL_MESSAGE = (
    f"{APP_NAME} refuses to run as root.\n"
    "Running a GUI as root exposes the whole system to any bug in the GUI, its\n"
    "toolkit or the data it displays, and leaves root-owned files in your home\n"
    "directory. Start it as your normal user instead.\n"
    "If you understand the risk and really need root, pass --allow-root."
)

ROOT_OVERRIDE_WARNING = (
    f"WARNING: {APP_NAME} is running as root because --allow-root was given. "
    "This is not recommended."
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="msf-nexus",
        description=f"{APP_NAME}: desktop GUI for the Metasploit Framework.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"msf-nexus {__version__}",
        help="print the version and exit",
    )
    parser.add_argument(
        "--allow-root",
        action="store_true",
        help="allow running as root (not recommended)",
    )
    return parser


def check_root(allow_root: bool, euid: int, stderr: TextIO) -> int | None:
    """Apply the root policy.

    Returns an exit code if the program must stop, or ``None`` to continue.
    """
    if euid != 0:
        return None
    if not allow_root:
        print(ROOT_REFUSAL_MESSAGE, file=stderr)
        return EXIT_ROOT_REFUSED
    print(ROOT_OVERRIDE_WARNING, file=stderr)
    return None


def _launch_gui(paths: AppPaths) -> int:
    # Imported here so that --version and the root guard never load Qt.
    from msf_nexus.app import run

    return run(paths)


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    euid = os.geteuid()
    refused = check_root(args.allow_root, euid, sys.stderr)
    if refused is not None:
        return refused

    os.umask(0o077)
    paths = resolve_app_paths()
    try:
        ensure_app_dirs(paths)
        logger = setup_logging(paths.log_file)
    except (InsecurePathError, OSError) as exc:
        print(f"{APP_NAME} cannot start: {exc}", file=sys.stderr)
        return EXIT_INSECURE_PATH

    logger.info("Starting %s %s", APP_NAME, __version__)
    if euid == 0:
        logger.warning("Running as root because --allow-root was given")

    try:
        return _launch_gui(paths)
    finally:
        logger.info("%s exited", APP_NAME)
        logging.shutdown()
