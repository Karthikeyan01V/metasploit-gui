"""Composition root: create the QApplication, wire the window, run the loop."""

from __future__ import annotations

import logging
import signal
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from msf_nexus import APP_NAME, __version__
from msf_nexus.core.logging_setup import LOGGER_NAME
from msf_nexus.core.paths import AppPaths
from msf_nexus.services.system_info import get_system_info
from msf_nexus.ui.main_window import MainWindow
from msf_nexus.ui.theme import apply_dark_theme

__all__ = ["create_main_window", "install_signal_handlers", "run"]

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


def install_signal_handlers(app: QApplication) -> QTimer:
    """Let Ctrl+C (SIGINT) and SIGTERM close the window cleanly.

    Python only runs signal handlers between bytecodes, and Qt's event loop is
    native code, so a short timer hands control back to Python regularly.
    """

    def request_quit(signum: int, _frame: object) -> None:
        log.info("Received %s, quitting", signal.Signals(signum).name)
        app.quit()

    signal.signal(signal.SIGINT, request_quit)
    signal.signal(signal.SIGTERM, request_quit)
    timer = QTimer(app)
    timer.timeout.connect(lambda: None)
    timer.start(250)
    return timer


def run(paths: AppPaths) -> int:
    existing = QApplication.instance()
    app = existing if isinstance(existing, QApplication) else QApplication(sys.argv[:1])
    window = create_main_window(app, paths)
    install_signal_handlers(app)
    window.show()
    return app.exec()
