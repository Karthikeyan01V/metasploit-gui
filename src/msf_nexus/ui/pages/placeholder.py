"""Reusable page for features that are designed but not built yet."""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from msf_nexus.ui.pages.base import Page
from msf_nexus.ui.widgets import Card, plain_label

__all__ = ["PLACEHOLDER_NOTICE", "PlaceholderPage"]

PLACEHOLDER_NOTICE = "Planned – Not Implemented"


class PlaceholderPage(Page):
    """Clearly says the feature does not exist yet. It has no controls."""

    def __init__(
        self,
        title: str,
        description: str,
        planned_release: str,
        parent: QWidget | None = None,
    ):
        super().__init__(title, "Planned", description, parent)

        card = Card("Status")
        notice = plain_label(PLACEHOLDER_NOTICE, object_name="placeholderNotice", selectable=False)
        notice.setAccessibleName("Feature status")
        card.add_widget(notice)
        card.add_widget(
            plain_label(
                f"This page is a placeholder. The feature is planned for {planned_release} "
                "and nothing on this page works yet.",
                object_name="placeholderDetail",
                selectable=False,
            )
        )
        self.notice_label = notice
        self.body_layout.addWidget(card)
        self.body_layout.addStretch(1)
