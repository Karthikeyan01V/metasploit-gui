"""v0.1 makes no network connections and starts no subprocesses.

Also bans eval/exec/pickle and ``shell=True`` anywhere in the application.
Ruff's ``S`` rules cover some of this too; this test makes the rule explicit
and independent of linter configuration.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "msf_nexus"

# Modules that would let v0.1 spawn processes, open sockets or load code unsafely.
FORBIDDEN_MODULES = (
    "subprocess",
    "socket",
    "ssl",
    "http",
    "urllib",
    "ftplib",
    "smtplib",
    "asyncio",
    "requests",
    "httpx",
    "pickle",
    "marshal",
    "shelve",
    "ctypes",
    "multiprocessing",
    "pty",
    "webbrowser",  # launches an external browser process
    "PySide6.QtCore.QProcess",  # QtCore, so not covered by the QtNetwork ban
    "PySide6.QtGui.QDesktopServices",  # openUrl() spawns xdg-open
    "PySide6.QtNetwork",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PyQt5",
    "PyQt6",
    "PySide2",
)
FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__", "import_module"}
# Any os function that runs a program or forks.
FORBIDDEN_OS_PREFIXES = ("exec", "spawn", "posix_spawn")
FORBIDDEN_OS_FUNCTIONS = {"system", "popen", "fork", "forkpty", "startfile"}
# Attribute access that reaches a forbidden Qt class without importing it by name.
FORBIDDEN_ATTRIBUTES = {"QProcess", "QDesktopServices"}


def _is_forbidden_os_name(name: str) -> bool:
    return name in FORBIDDEN_OS_FUNCTIONS or name.startswith(FORBIDDEN_OS_PREFIXES)


def find_problems(source: str) -> list[str]:
    problems: list[str] = []
    for node in ast.walk(ast.parse(source)):
        names: list[str] = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
        for name in names:
            for banned in FORBIDDEN_MODULES:
                if name == banned or name.startswith(banned + "."):
                    problems.append(f"import of {name}")
        if isinstance(node, ast.ImportFrom) and node.module == "os":
            problems.extend(
                f"import of os.{a.name}" for a in node.names if _is_forbidden_os_name(a.name)
            )
        if isinstance(node, ast.ImportFrom) and node.module == "importlib":
            problems.extend(
                f"import of importlib.{a.name}" for a in node.names if a.name == "import_module"
            )
        if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRIBUTES:
            problems.append(f"use of {node.attr}")
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in FORBIDDEN_CALLS:
                problems.append(f"call to {func.id}()")
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                if func.value.id == "os" and _is_forbidden_os_name(func.attr):
                    problems.append(f"call to os.{func.attr}()")
                if func.value.id == "importlib" and func.attr == "import_module":
                    problems.append("call to importlib.import_module()")
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value:
                    problems.append("shell=True")
    return problems


def test_application_source_is_clean() -> None:
    problems = {
        str(path.relative_to(SRC)): found
        for path in sorted(SRC.rglob("*.py"))
        if (found := find_problems(path.read_text(encoding="utf-8")))
    }
    assert problems == {}


@pytest.mark.parametrize(
    "source",
    [
        "import subprocess",
        "from socket import socket",
        "import urllib.request",
        "from PySide6 import QtNetwork",
        "from PySide6.QtNetwork import QTcpSocket",
        "import PyQt6.QtWidgets",
        "import pickle",
        "eval('1')",
        "exec('x = 1')",
        "import os\nos.system('id')",
        "run(['ls'], shell=True)",
        # Review findings: these were not caught before.
        "from PySide6.QtCore import QProcess",
        "from PySide6 import QtCore\nQtCore.QProcess.startDetached('id')",
        "from PySide6.QtGui import QDesktopServices",
        "import webbrowser",
        "import pty",
        "import os\nos.posix_spawn('/bin/id', ['id'], {})",
        "import os\nos.execl('/bin/id', 'id')",
        "import os\nos.forkpty()",
        "from os import system",
        "from os import execvp",
        "import importlib\nimportlib.import_module('subprocess')",
        "from importlib import import_module",
    ],
)
def test_detector_catches_forbidden_code(source: str) -> None:
    assert find_problems(source), source


@pytest.mark.parametrize(
    "source",
    [
        "from importlib.resources import files",  # used by ui/theme.py
        "import os\nos.umask(0o077)",
        "import os\nos.geteuid()",
        "from PySide6.QtCore import QTimer",
        "from os import path",
    ],
)
def test_detector_allows_safe_code(source: str) -> None:
    assert find_problems(source) == [], source
