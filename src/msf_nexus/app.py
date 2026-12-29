"""Composition root: create the QApplication, wire the window, run the loop."""

from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication

from msf_nexus import APP_NAME, __version__
from msf_nexus.core.logging_setup import LOGGER_NAME
from msf_nexus.core.paths import AppPaths
from msf_nexus.services.system_info import get_system_info
from msf_nexus.ui.main_window import MainWindow
from msf_nexus.ui.theme import apply_dark_theme

__all__ = ["create_main_window", "run"]

log = logging.getLogger(f"{LOGGER_NAME}.app")


def create_main_window(app: QApplication, paths: AppPaths) -> MainWindow:
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("msf-nexus")
    apply_dark_theme(app)

    info = get_system_info()
    log.info(
        "System: %s, %s, %s, Python %s, PySide6 %s, Qt %s",
        info.distribution,
        info.kernel_release,
        info.architecture,
        info.python_version,
        info.pyside6_version,
        info.qt_version,
    )
    return MainWindow(info, paths)


def run(paths: AppPaths) -> int:
    existing = QApplication.instance()
    app = existing if isinstance(existing, QApplication) else QApplication(sys.argv[:1])
    window = create_main_window(app, paths)
    window.show()
    return app.exec()
