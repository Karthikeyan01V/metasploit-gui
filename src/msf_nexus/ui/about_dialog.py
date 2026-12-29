"""About dialog: version, licence and the non-affiliation notice."""

from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QVBoxLayout, QWidget

from msf_nexus import APP_NAME, __version__
from msf_nexus.ui.widgets import plain_label

__all__ = ["LICENCE_TEXT", "TRADEMARK_NOTICE", "AboutDialog"]

TRADEMARK_NOTICE = (
    "MSF Nexus is an independent project. It is not affiliated with, endorsed by or "
    "sponsored by Rapid7. Metasploit is a registered trademark of Rapid7. "
    "Kali Linux is a trademark of OffSec."
)
LICENCE_TEXT = (
    "Released under the BSD 3-Clause License. PySide6 (Qt for Python) is used under the "
    "LGPL-3.0; see THIRD_PARTY_NOTICES.md."
)
PROJECT_URL = "https://github.com/Karthikeyan01V/metasploit-gui"


class AboutDialog(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"About {APP_NAME}")
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(12)
        layout.addWidget(plain_label(APP_NAME, object_name="pageTitle", selectable=False))
        layout.addWidget(plain_label(f"Version {__version__} (pre-alpha)"))
        layout.addWidget(plain_label(LICENCE_TEXT))
        layout.addWidget(plain_label(TRADEMARK_NOTICE, object_name="pageSubtitle"))
        layout.addWidget(plain_label(PROJECT_URL))

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
