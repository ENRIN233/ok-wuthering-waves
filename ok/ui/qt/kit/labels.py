from PySide6.QtCore import QEvent
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel

ROLES = ("display", "title", "subtitle", "metric", "body", "strong", "secondary", "caption", "section", "mono", "kbd", "chip")
_TABULAR_ROLES = {"metric", "mono", "kbd", "chip"}
_TNUM_TAG = QFont.Tag("tnum") if hasattr(QFont, "Tag") else None


def apply_tabular(widget) -> None:
    """Enable OpenType ``tnum`` tabular figures on ``widget``'s font."""

    if widget is None or _TNUM_TAG is None:
        return
    font = QFont(widget.font())
    if hasattr(font, "setFeature"):
        font.setFeature(_TNUM_TAG, 1)
        widget.setFont(font)


class Label(QLabel):
    """A QLabel whose typography and optical metrics come from its ``role``.

    ``section`` labels upper-case ASCII headings (leaving CJK intact). Roles in
    ``_TABULAR_ROLES`` (or ``tabular=True``) activate OpenType ``tnum`` tabular
    figures so live timers, counts and metrics never jitter horizontally.
    """

    def __init__(self, text: str = "", role: str = "body", parent=None, word_wrap: bool = False, *, tabular: bool = False):
        super().__init__(parent)
        if role not in ROLES:
            raise ValueError(f"unknown label role: {role!r}")
        self._role = role
        self._tabular = bool(tabular or role in _TABULAR_ROLES)
        self._applying_tnum = False
        self.setProperty("role", role)
        self.setWordWrap(word_wrap)
        self.setText(text)
        if self._tabular:
            self._sync_tabular_font()

    @property
    def role(self) -> str:
        return self._role

    def _sync_tabular_font(self) -> None:
        if not self._tabular or _TNUM_TAG is None or self._applying_tnum:
            return
        self._applying_tnum = True
        try:
            apply_tabular(self)
        finally:
            self._applying_tnum = False

    def event(self, event) -> bool:
        handled = super().event(event)
        if self._tabular and event.type() in (QEvent.Type.Polish, QEvent.Type.StyleChange, QEvent.Type.FontChange):
            self._sync_tabular_font()
        return handled

    def setText(self, text: str) -> None:
        text = text or ""
        if self._role == "section" and text.isascii():
            text = text.upper()
        super().setText(text)
