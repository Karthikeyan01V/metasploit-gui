"""Main window: launch, navigation, placeholders, Dashboard, Settings, About."""

from __future__ import annotations

import platform
from pathlib import Path

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QLabel
from pytestqt.qtbot import QtBot

from msf_nexus import APP_NAME, __version__
from msf_nexus.app import create_main_window
from msf_nexus.core.paths import AppPaths, resolve_app_paths
from msf_nexus.domain.system_info import METASPLOIT_NOT_CHECKED
from msf_nexus.ui.about_dialog import TRADEMARK_NOTICE, AboutDialog
from msf_nexus.ui.main_window import PAGE_ORDER, MainWindow
from msf_nexus.ui.pages.dashboard import DashboardPage
from msf_nexus.ui.pages.placeholder import PLACEHOLDER_NOTICE, PlaceholderPage
from msf_nexus.ui.pages.settings import RUNTIME_UNAVAILABLE, SettingsPage

EXPECTED_PAGES = [
    "Dashboard",
    "Console",
    "Module Explorer",
    "Payload Browser",
    "Sessions",
    "Jobs",
    "Assessments",
    "Reports",
    "Settings",
    "Security Center",
]
IMPLEMENTED = {"Dashboard", "Settings"}


@pytest.fixture
def paths(isolated_xdg: Path) -> AppPaths:
    return resolve_app_paths()


@pytest.fixture
def window(qtbot: QtBot, qapp: QApplication, paths: AppPaths) -> MainWindow:
    win = create_main_window(qapp, paths)
    qtbot.addWidget(win)
    win.show()
    qtbot.waitExposed(win)
    return win


def test_window_launches_with_name_and_version(window: MainWindow) -> None:
    assert window.isVisible()
    assert window.windowTitle() == f"{APP_NAME} {__version__}"
    assert window.version_label.text() == f"Version {__version__}"


def test_dark_theme_is_applied(qapp: QApplication, window: MainWindow) -> None:
    assert "#sidebar" in qapp.styleSheet()
    assert qapp.palette().window().color().lightness() < 60


def test_all_ten_pages_in_order(window: MainWindow) -> None:
    assert window.page_names() == EXPECTED_PAGES
    assert list(PAGE_ORDER) == EXPECTED_PAGES
    assert window.stack.count() == 10


def test_starts_on_dashboard(window: MainWindow) -> None:
    assert window.current_page_name() == "Dashboard"


def test_clicking_each_sidebar_item_shows_its_page(qtbot: QtBot, window: MainWindow) -> None:
    for row, name in enumerate(EXPECTED_PAGES):
        item = window.nav_list.item(row)
        rect = window.nav_list.visualItemRect(item)
        qtbot.mouseClick(window.nav_list.viewport(), _left(), pos=rect.center())
        assert window.current_page_name() == name


def test_select_page_by_name(window: MainWindow) -> None:
    window.select_page("Jobs")
    assert window.current_page_name() == "Jobs"
    assert window.nav_list.currentItem().text() == "Jobs"


def test_select_unknown_page_fails(window: MainWindow) -> None:
    with pytest.raises(KeyError):
        window.select_page("Exploit Everything")
    assert window.current_page_name() == "Dashboard"


def test_unimplemented_pages_are_clearly_labelled(window: MainWindow) -> None:
    for name in EXPECTED_PAGES:
        page = window.pages[name]
        if name in IMPLEMENTED:
            assert not isinstance(page, PlaceholderPage), name
            assert PLACEHOLDER_NOTICE not in _all_text(page), name
        else:
            assert isinstance(page, PlaceholderPage), name
            assert page.notice_label.text() == "Planned – Not Implemented"
            assert page.status == "Planned"


def test_dashboard_shows_real_facts(window: MainWindow) -> None:
    page = window.pages["Dashboard"]
    assert isinstance(page, DashboardPage)
    assert page.application_card.value("Version") == __version__
    assert page.system_card.value("Operating system") == platform.system()
    assert page.system_card.value("Architecture") == platform.machine()
    assert page.system_card.value("Kernel") == platform.release()
    assert page.runtime_card.value("Python") == platform.python_version()
    assert page.metasploit_card.value("Status") == METASPLOIT_NOT_CHECKED
    assert page.metasploit_card.value("Version") == "Not checked yet – Planned for v0.2"


def test_settings_shows_real_paths(window: MainWindow, paths: AppPaths) -> None:
    page = window.pages["Settings"]
    assert isinstance(page, SettingsPage)
    assert page.storage_card.value("Configuration") == str(paths.config)
    assert page.storage_card.value("State and logs") == str(paths.state)
    assert page.storage_card.value("Runtime") == RUNTIME_UNAVAILABLE
    assert page.logging_card.value("Log file") == str(paths.log_file)


def test_text_is_never_rendered_as_rich_text(qtbot: QtBot, qapp: QApplication) -> None:
    """Hostile values (for example from /etc/os-release) must show literally."""
    from msf_nexus.domain.system_info import SystemInfo

    evil = "<b>bold</b><img src=x>"
    info = SystemInfo(evil, evil, evil, evil, evil, evil, evil, evil)
    page = DashboardPage(info)
    qtbot.addWidget(page)
    assert page.system_card.value("Distribution") == evil
    for label in page.findChildren(QLabel):
        assert label.textFormat().name == "PlainText"


def test_about_dialog_shows_version_and_notice(qtbot: QtBot, window: MainWindow) -> None:
    shown: list[str] = []

    def inspect_and_close() -> None:
        dialog = QApplication.activeModalWidget()
        assert isinstance(dialog, AboutDialog)
        shown.append(_all_text(dialog))
        dialog.done(QDialog.DialogCode.Rejected)

    QTimer.singleShot(0, inspect_and_close)
    qtbot.mouseClick(window.about_button, _left())
    assert shown, "About dialog did not open"
    assert __version__ in shown[0]
    assert TRADEMARK_NOTICE in shown[0]
    assert "BSD 3-Clause" in shown[0]


def _left():  # type: ignore[no-untyped-def]
    from PySide6.QtCore import Qt

    return Qt.MouseButton.LeftButton


def _all_text(widget: object) -> str:
    from PySide6.QtWidgets import QWidget

    assert isinstance(widget, QWidget)
    return "\n".join(label.text() for label in widget.findChildren(QLabel))


def test_sigterm_quits_the_event_loop(qtbot: QtBot, qapp: QApplication) -> None:
    import os
    import signal

    from msf_nexus.app import install_signal_handlers

    old_int = signal.getsignal(signal.SIGINT)
    old_term = signal.getsignal(signal.SIGTERM)
    try:
        install_signal_handlers(qapp)
        QTimer.singleShot(100, lambda: os.kill(os.getpid(), signal.SIGTERM))
        QTimer.singleShot(5000, lambda: qapp.exit(99))  # safety net if the handler fails
        assert qapp.exec() == 0
    finally:
        signal.signal(signal.SIGINT, old_int)
        signal.signal(signal.SIGTERM, old_term)
