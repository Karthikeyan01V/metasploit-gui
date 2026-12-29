"""Architecture import-layering rules (ARCHITECTURE.md section 2).

The rules are checked statically with ``ast``, so a violation is caught even
in code that no test executes.
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "msf_nexus"
ROOT = "msf_nexus"

# Which project layers each layer may import. "" means the root package
# (msf_nexus/__init__.py: __version__ and APP_NAME).
ALLOWED: dict[str, set[str]] = {
    "ui": {"ui", "services", "domain", "core", "resources", ""},
    "services": {"services", "domain", "integration", "security", "storage", "core", ""},
    "security": {"security", "domain", "core"},
    "integration": {"integration", "domain", "core"},
    "storage": {"storage", "domain", "core"},
    "domain": {"domain"},
    "core": {"core"},
    "resources": {"resources"},
}

# Third-party imports each layer may NOT use.
FORBIDDEN_EXTERNAL: dict[str, tuple[str, ...]] = {
    "domain": ("PySide6",),
    "core": ("PySide6",),
    "services": ("PySide6.QtWidgets", "PySide6.QtGui"),
    "integration": ("PySide6.QtWidgets", "PySide6.QtGui"),
    "storage": ("PySide6",),
    "security": ("PySide6.QtWidgets", "PySide6.QtGui"),
}

# Modules at the package root that wire everything together.
COMPOSITION_ROOTS = {"__init__", "__main__", "main", "app"}


@dataclass(frozen=True)
class Violation:
    module: str
    imported: str
    reason: str


def imported_names(tree: ast.AST, module: str, is_package: bool = False) -> list[str]:
    """Absolute names of everything ``module`` imports.

    Relative imports resolve against the module's package: the module itself
    for an ``__init__.py`` (``is_package``), otherwise its parent.
    """
    names: list[str] = []
    package = module if is_package else module.rsplit(".", 1)[0]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:  # relative import: resolve against the package
                base = package.split(".")
                if node.level - 1 >= len(base):
                    names.append("<relative import beyond top-level package>")
                    continue
                base = base[: len(base) - node.level + 1]
                names.append(".".join([*base, node.module] if node.module else base))
            elif node.module:
                names.append(node.module)
    return names


def layer_of(module: str) -> str | None:
    parts = module.split(".")
    if len(parts) < 2 or parts[0] != ROOT:
        return None
    return parts[1]


def check_module(module: str, source: str, is_package: bool = False) -> list[Violation]:
    layer = layer_of(module)
    if layer is None or layer in COMPOSITION_ROOTS:
        return []
    if layer not in ALLOWED:
        return [Violation(module, "", f"unknown layer {layer!r}: add it to ARCHITECTURE.md")]

    violations: list[Violation] = []
    for name in imported_names(ast.parse(source), module, is_package):
        if name.startswith("<"):
            violations.append(Violation(module, name, "invalid relative import"))
            continue
        if name == ROOT or name.startswith(ROOT + "."):
            target = layer_of(name) or ""
            if target in COMPOSITION_ROOTS:
                target = f"<{target}>"
            if target not in ALLOWED[layer]:
                violations.append(Violation(module, name, f"{layer} may not import {target}"))
        else:
            for banned in FORBIDDEN_EXTERNAL.get(layer, ()):
                if name == banned or name.startswith(banned + "."):
                    violations.append(Violation(module, name, f"{layer} may not use {banned}"))
            top = name.split(".")[0]
            if layer == "core" and top not in sys.stdlib_module_names:
                violations.append(Violation(module, name, "core is standard library only"))
    return violations


def all_modules() -> list[tuple[str, Path]]:
    """(dotted module name, path) for every source file. ``ui/__init__.py`` -> ``msf_nexus.ui``."""
    result = []
    for path in sorted(SRC.rglob("*.py")):
        rel = path.relative_to(SRC.parent).with_suffix("")
        parts = list(rel.parts)
        if parts[-1] == "__init__" and len(parts) > 1:
            parts = parts[:-1] if len(parts) > 2 else parts
        result.append((".".join(parts), path))
    return result


def test_source_tree_found() -> None:
    modules = [m for m, _ in all_modules()]
    assert "msf_nexus.ui.main_window" in modules
    assert "msf_nexus.domain.system_info" in modules


def test_project_respects_layering() -> None:
    violations: list[Violation] = []
    for module, path in all_modules():
        is_package = path.name == "__init__.py"
        violations.extend(check_module(module, path.read_text(encoding="utf-8"), is_package))
    assert violations == [], "\n".join(f"{v.module}: {v.reason} ({v.imported})" for v in violations)


# ---- failure paths: the checker itself must catch each kind of violation ----


@pytest.mark.parametrize(
    ("module", "source", "reason"),
    [
        ("msf_nexus.ui.bad", "from msf_nexus.integration import detection", "ui may not import"),
        ("msf_nexus.ui.bad", "import msf_nexus.storage.db", "ui may not import storage"),
        ("msf_nexus.domain.bad", "from msf_nexus.core import paths", "domain may not import"),
        ("msf_nexus.domain.bad", "from PySide6 import QtCore", "domain may not use PySide6"),
        ("msf_nexus.services.bad", "from PySide6.QtWidgets import QLabel", "QtWidgets"),
        ("msf_nexus.services.bad", "from PySide6 import QtGui as g\nimport PySide6.QtGui", "QtGui"),
        ("msf_nexus.core.bad", "import yaml", "standard library only"),
        ("msf_nexus.core.bad", "from msf_nexus.ui import theme", "core may not import"),
        ("msf_nexus.integration.bad", "from ..ui import widgets", "integration may not import"),
        ("msf_nexus.integration.bad", "from msf_nexus.app import run", "<app>"),
        ("msf_nexus.newlayer.bad", "import os", "unknown layer"),
    ],
)
def test_checker_detects_violations(module: str, source: str, reason: str) -> None:
    violations = check_module(module, source)
    assert violations, f"expected a violation for {source!r}"
    assert any(reason in v.reason for v in violations), violations


def test_checker_accepts_allowed_imports() -> None:
    ok = (
        "from msf_nexus.services.system_info import get_system_info\nfrom msf_nexus import APP_NAME"
    )
    assert check_module("msf_nexus.ui.ok", ok) == []


# Review finding: relative imports inside a package's __init__.py were resolved
# one level too high, so a forbidden import there could slip through.
@pytest.mark.parametrize(
    ("module", "source", "should_flag"),
    [
        ("msf_nexus.integration.detection", "from ...ui import widgets", True),
        ("msf_nexus.integration.detection", "from .. import backend", False),
        ("msf_nexus.ui", "from . import widgets", False),
        ("msf_nexus.ui", "from ..integration import detection", True),
        ("msf_nexus.domain", "from ..core import paths", True),
        ("msf_nexus.ui", "from ....x import y", True),
    ],
)
def test_relative_imports_in_package_init(module: str, source: str, should_flag: bool) -> None:
    flagged = bool(check_module(module, source, is_package=True))
    assert flagged is should_flag, check_module(module, source, is_package=True)
