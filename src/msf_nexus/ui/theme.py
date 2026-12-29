"""Dark theme: Fusion style, a dark palette and the bundled stylesheet."""

from __future__ import annotations

from importlib.resources import files

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

__all__ = ["apply_dark_theme", "load_stylesheet"]


def load_stylesheet() -> str:
    return files("msf_nexus.resources").joinpath("dark.qss").read_text(encoding="utf-8")


def apply_dark_theme(app: QApplication) -> None:
    app.setStyle("Fusion")

    palette = QPalette()
    colours = {
        QPalette.ColorRole.Window: "#11151c",
        QPalette.ColorRole.WindowText: "#e6e9ef",
        QPalette.ColorRole.Base: "#0b0e13",
        QPalette.ColorRole.AlternateBase: "#171c25",
        QPalette.ColorRole.Text: "#e6e9ef",
        QPalette.ColorRole.Button: "#1f2632",
        QPalette.ColorRole.ButtonText: "#e6e9ef",
        QPalette.ColorRole.Highlight: "#1f3a5f",
        QPalette.ColorRole.HighlightedText: "#ffffff",
        QPalette.ColorRole.ToolTipBase: "#171c25",
        QPalette.ColorRole.ToolTipText: "#e6e9ef",
        QPalette.ColorRole.PlaceholderText: "#8a94a6",
        QPalette.ColorRole.Link: "#7cc4fa",
    }
    for role, colour in colours.items():
        palette.setColor(role, QColor(colour))
    app.setPalette(palette)
    app.setStyleSheet(load_stylesheet())
