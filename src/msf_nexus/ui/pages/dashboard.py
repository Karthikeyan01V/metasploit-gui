"""Dashboard: real local facts only. Metasploit is not checked in v0.1."""

from __future__ import annotations

from PySide6.QtWidgets import QGridLayout, QWidget

from msf_nexus import APP_NAME
from msf_nexus.domain.system_info import SystemInfo
from msf_nexus.ui.pages.base import Page
from msf_nexus.ui.widgets import Card

__all__ = ["DashboardPage"]


class DashboardPage(Page):
    def __init__(self, info: SystemInfo, parent: QWidget | None = None):
        super().__init__(
            "Dashboard",
            "Prototype",
            "Facts read from this machine. Nothing here is estimated or made up.",
            parent,
        )

        self.application_card = Card("Application")
        self.application_card.add_row("Name", APP_NAME)
        self.application_card.add_row("Version", info.app_version)

        self.system_card = Card("System")
        self.system_card.add_row("Operating system", info.os_name)
        self.system_card.add_row("Kernel", info.kernel_release)
        self.system_card.add_row("Distribution", info.distribution)
        self.system_card.add_row("Architecture", info.architecture)

        self.runtime_card = Card("Runtime")
        self.runtime_card.add_row("Python", info.python_version)
        self.runtime_card.add_row("PySide6", info.pyside6_version)
        self.runtime_card.add_row("Qt", info.qt_version)

        self.metasploit_card = Card("Metasploit Framework")
        self.metasploit_card.add_row("Status", info.metasploit_status, "pendingValue")
        self.metasploit_card.add_row("Version", info.metasploit_status, "pendingValue")

        grid = QGridLayout()
        grid.setSpacing(18)
        grid.addWidget(self.application_card, 0, 0)
        grid.addWidget(self.runtime_card, 0, 1)
        grid.addWidget(self.system_card, 1, 0)
        grid.addWidget(self.metasploit_card, 1, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        self.body_layout.addLayout(grid)
        self.body_layout.addStretch(1)
