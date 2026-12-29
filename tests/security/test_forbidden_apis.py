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
    "PySide6.QtNetwork",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PyQt5",
    "PyQt6",
    "PySide2",
)
FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__"}
FORBIDDEN_OS_FUNCTIONS = {"system", "popen", "spawnl", "spawnv", "execv", "execve", "fork"}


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
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in FORBIDDEN_CALLS:
                problems.append(f"call to {func.id}()")
            if (
                isinstance(func, ast.Attribute)
                and isinstance(func.value, ast.Name)
                and func.value.id == "os"
                and func.attr in FORBIDDEN_OS_FUNCTIONS
            ):
                problems.append(f"call to os.{func.attr}()")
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
    ],
)
def test_detector_catches_forbidden_code(source: str) -> None:
    assert find_problems(source), source
