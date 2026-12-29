"""Main window: navigation sidebar on the left, stacked pages on the right."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from msf_nexus import APP_NAME
from msf_nexus.core.paths import AppPaths
from msf_nexus.domain.system_info import SystemInfo
from msf_nexus.ui.about_dialog import AboutDialog
from msf_nexus.ui.pages.base import Page
from msf_nexus.ui.pages.dashboard import DashboardPage
from msf_nexus.ui.pages.placeholder import PlaceholderPage
from msf_nexus.ui.pages.settings import SettingsPage
from msf_nexus.ui.widgets import plain_label

__all__ = ["PAGE_ORDER", "PLANNED_PAGES", "MainWindow"]


@dataclass(frozen=True)
class PlannedPage:
    title: str
    description: str
    planned_release: str


# Release numbers follow ROADMAP.md "Release overview".
PLANNED_PAGES: dict[str, PlannedPage] = {
    p.title: p
    for p in (
        PlannedPage("Console", "The real msfconsole in an integrated terminal.", "v0.3 (M4)"),
        PlannedPage(
            "Module Explorer", "Browse and search modules read from the framework.", "v0.3 (M4)"
        ),
        PlannedPage("Payload Browser", "Browse payloads read from the framework.", "v0.3 (M4)"),
        PlannedPage("Sessions", "List and interact with framework sessions.", "v0.5 (M6)"),
        PlannedPage("Jobs", "List and stop framework jobs.", "v0.5 (M6)"),
        PlannedPage("Assessments", "Scope, notes and guarded execution.", "v0.6 (M7)"),
        PlannedPage("Reports", "Markdown and HTML reports for an assessment.", "v0.6 (M7)"),
        PlannedPage(
            "Security Center", "Health checks for MSF Nexus and its environment.", "v0.7 (M8)"
        ),
    )
}

PAGE_ORDER: tuple[str, ...] = (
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
)


class MainWindow(QMainWindow):
    def __init__(self, info: SystemInfo, paths: AppPaths, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} {info.app_version}")
        self.resize(1180, 760)
        self.setMinimumSize(QSize(900, 600))

        self.pages: dict[str, Page] = {}
        for name in PAGE_ORDER:
            self.pages[name] = self._build_page(name, info, paths)

        self.stack = QStackedWidget()
        self.stack.setObjectName("pageStack")
        for page in self.pages.values():
            self.stack.addWidget(page)

        self.nav_list = QListWidget()
        self.nav_list.setObjectName("navList")
        self.nav_list.setAccessibleName("Navigation")
        for name in PAGE_ORDER:
            self.nav_list.addItem(QListWidgetItem(name))
        self.nav_list.currentRowChanged.connect(self.stack.setCurrentIndex)

        self.about_button = QPushButton("About")
        self.about_button.setObjectName("aboutButton")
        self.about_button.clicked.connect(self.show_about)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(0)
        side.addWidget(plain_label(APP_NAME, object_name="appName", selectable=False))
        self.version_label = plain_label(
            f"Version {info.app_version}", object_name="appVersion", selectable=False
        )
        side.addWidget(self.version_label)
        side.addWidget(self.nav_list, 1)
        side.addWidget(self.about_button)

        central = QWidget()
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(sidebar)
        row.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self.nav_list.setCurrentRow(0)

    @staticmethod
    def _build_page(name: str, info: SystemInfo, paths: AppPaths) -> Page:
        if name == "Dashboard":
            return DashboardPage(info)
        if name == "Settings":
            return SettingsPage(paths)
        planned = PLANNED_PAGES[name]
        return PlaceholderPage(planned.title, planned.description, planned.planned_release)

    def page_names(self) -> list[str]:
        return [self.nav_list.item(i).text() for i in range(self.nav_list.count())]

    def select_page(self, name: str) -> None:
        """Show the page called ``name``. Raises ``KeyError`` if there is none."""
        if name not in self.pages:
            raise KeyError(f"No page called {name!r}")
        self.nav_list.setCurrentRow(PAGE_ORDER.index(name))

    def current_page_name(self) -> str:
        page = self.stack.currentWidget()
        if not isinstance(page, Page):
            raise RuntimeError("The page stack holds an unexpected widget")
        return page.title

    def show_about(self) -> None:
        AboutDialog(self).exec()
