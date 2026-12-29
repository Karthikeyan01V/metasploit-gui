"""Small reusable widgets shared by the pages.

All text is set as plain text, never rich text, so nothing can inject markup
(THREAT_MODEL: target- and system-supplied data is untrusted).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

__all__ = ["Card", "PageHeader", "plain_label", "status_badge"]


def plain_label(text: str, object_name: str = "fieldValue", selectable: bool = True) -> QLabel:
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setText(text)
    label.setObjectName(object_name)
    label.setWordWrap(True)
    if selectable:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def status_badge(status: str) -> QLabel:
    """A badge for an ARCHITECTURE.md section 11 label (Planned, Prototype...)."""
    badge = plain_label(status, object_name="badge", selectable=False)
    badge.setWordWrap(False)
    badge.setProperty("status", status)
    badge.setAccessibleName(f"Status: {status}")
    return badge


class PageHeader(QWidget):
    def __init__(self, title: str, status: str, subtitle: str, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        row = QHBoxLayout()
        row.setSpacing(12)
        self.title_label = plain_label(title, object_name="pageTitle", selectable=False)
        self.title_label.setWordWrap(False)
        row.addWidget(self.title_label)
        self.badge = status_badge(status)
        row.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addStretch(1)
        layout.addLayout(row)

        layout.addWidget(plain_label(subtitle, object_name="pageSubtitle", selectable=False))


class Card(QFrame):
    """A titled panel holding name/value rows."""

    def __init__(self, title: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("card")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 14, 18, 16)
        outer.setSpacing(10)
        outer.addWidget(plain_label(title, object_name="cardTitle", selectable=False))

        self.form = QFormLayout()
        self.form.setHorizontalSpacing(24)
        self.form.setVerticalSpacing(8)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        outer.addLayout(self.form)
        self._outer = outer
        self._stretched = False
        self._values: dict[str, QLabel] = {}

    def add_widget(self, widget: QWidget) -> None:
        self._outer.addWidget(widget)

    def showEvent(self, event: QShowEvent) -> None:
        # Keep rows top-aligned when a grid stretches cards to equal height.
        if not self._stretched:
            self._outer.addStretch(1)
            self._stretched = True
        super().showEvent(event)

    def add_row(self, name: str, value: str, object_name: str = "fieldValue") -> QLabel:
        value_label = plain_label(value, object_name=object_name)
        value_label.setAccessibleName(name)
        self.form.addRow(plain_label(name, object_name="fieldName", selectable=False), value_label)
        self._values[name] = value_label
        return value_label

    def value(self, name: str) -> str:
        return self._values[name].text()
