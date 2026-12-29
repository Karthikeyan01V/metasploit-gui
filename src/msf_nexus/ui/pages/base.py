"""Common page frame: a header and a scrollable body."""

from __future__ import annotations

from PySide6.QtWidgets import QScrollArea, QVBoxLayout, QWidget

from msf_nexus.ui.widgets import PageHeader

__all__ = ["Page"]


class Page(QWidget):
    def __init__(self, title: str, status: str, subtitle: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.title = title
        self.status = status

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        body = QWidget()
        scroll.setWidget(body)
        self.body_layout = QVBoxLayout(body)
        self.body_layout.setContentsMargins(32, 28, 32, 28)
        self.body_layout.setSpacing(18)

        self.header = PageHeader(title, status, subtitle)
        self.body_layout.addWidget(self.header)
