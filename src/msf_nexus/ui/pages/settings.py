"""Settings: read-only view of where MSF Nexus keeps its files (v0.1)."""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from msf_nexus.core.logging_setup import BACKUP_COUNT, MAX_BYTES
from msf_nexus.core.paths import AppPaths
from msf_nexus.ui.pages.base import Page
from msf_nexus.ui.widgets import Card, plain_label

__all__ = ["RUNTIME_UNAVAILABLE", "SettingsPage"]

RUNTIME_UNAVAILABLE = "Not available (XDG_RUNTIME_DIR is not set)"


class SettingsPage(Page):
    def __init__(self, paths: AppPaths, parent: QWidget | None = None):
        super().__init__(
            "Settings",
            "Prototype",
            "Read-only in v0.1. Editable settings arrive in a later release.",
            parent,
        )

        self.storage_card = Card("Storage locations (mode 0700)")
        self.storage_card.add_row("Configuration", str(paths.config))
        self.storage_card.add_row("Data", str(paths.data))
        self.storage_card.add_row("State and logs", str(paths.state))
        self.storage_card.add_row(
            "Runtime", str(paths.runtime) if paths.runtime else RUNTIME_UNAVAILABLE
        )

        self.logging_card = Card("Logging")
        self.logging_card.add_row("Log file", str(paths.log_file))
        self.logging_card.add_row(
            "Rotation", f"{MAX_BYTES // (1024 * 1024)} MiB per file, {BACKUP_COUNT} backups"
        )
        self.logging_card.add_row("File mode", "0600 (owner read/write only)")
        self.logging_card.add_row("Secret redaction", "On")

        self.appearance_card = Card("Appearance")
        self.appearance_card.add_row("Theme", "Dark")

        privacy = Card("Privacy")
        privacy.add_row("Network connections", "None. v0.1 makes no network connections.")
        privacy.add_row("Telemetry", "None")

        for card in (self.storage_card, self.logging_card, self.appearance_card, privacy):
            self.body_layout.addWidget(card)
        self.body_layout.addWidget(
            plain_label(
                "MSF Nexus never writes to ~/.msf4 or any Metasploit directory.",
                object_name="pageSubtitle",
            )
        )
        self.body_layout.addStretch(1)
