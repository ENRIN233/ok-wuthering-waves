from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QRadioButton, QVBoxLayout, QWidget

from ok.ui.qt.kit.feedback import Pill
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.theme import set_style_property, theme


class OptionCard(QFrame):
    """A selectable card with a radio mark, a title and a description."""

    clicked = Signal()

    def __init__(self, title: str, description: str = None, badge: str = None, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setProperty("selected", False)
        self._pressed = False
        self._keyboard_focus = False
        self.radio = QRadioButton(self)
        self.radio.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.radio.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.title_label = Label(title, "strong", self)
        self.title_label.setWordWrap(True)
        self.badge = Pill(badge or "", "success", self)
        self.badge.setVisible(bool(badge))
        self.description_label = Label(description or "", "secondary", self, word_wrap=True)
        self.description_label.setVisible(bool(description))

        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(8)
        title_row.addWidget(self.title_label)
        title_row.addWidget(self.badge)
        title_row.addStretch(1)
        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.setSpacing(2)
        text.addLayout(title_row)
        text.addWidget(self.description_label)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)
        layout.addWidget(self.radio, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(text, 1)

    def is_selected(self) -> bool:
        return bool(self.property("selected"))

    def set_selected(self, selected: bool) -> None:
        self.radio.setChecked(selected)
        set_style_property(self, "selected", selected)

    def set_text(self, title: str, description: str = None) -> None:
        self.title_label.setText(title)
        self.description_label.setText(description or "")
        self.description_label.setVisible(bool(description))
        self.setToolTip(title if not description else f"{title}\n{description}")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._pressed = True
            self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        was_pressed = self._pressed
        self._pressed = False
        self.update()
        if was_pressed and event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()) \
                and self.isEnabled():
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event) -> None:
        if self._pressed:
            self._pressed = False
            self.update()
        super().leaveEvent(event)

    def focusInEvent(self, event) -> None:
        self._keyboard_focus = event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event) -> None:
        self._keyboard_focus = False
        super().focusOutEvent(event)
        self.update()

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.isEnabled():
            self.clicked.emit()
            event.accept()
            return
        parent = self.parentWidget()
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down) and isinstance(parent, OptionGroup):
            parent._move_focus(self, -1 if event.key() == Qt.Key.Key_Up else 1)
            event.accept()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if not self._pressed and not (self.hasFocus() and self._keyboard_focus):
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)
        if self._pressed:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, 32 if theme.is_dark() else 16))
            painter.drawRoundedRect(rect, 9.5, 9.5)
        if self.hasFocus() and self._keyboard_focus:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(theme.accent(), 1.5))
            painter.drawRoundedRect(rect, 9.5, 9.5)


class OptionGroup(QWidget):
    """A vertical list of :class:`OptionCard`; exactly one is selected.

    ``selected`` fires with the index when the user picks a card.
    """

    selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cards = []
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)

    def set_options(self, options, current: int = 0) -> None:
        """``options`` is a list of ``(title, description, badge)`` tuples."""

        while len(self.cards) > len(options):
            card = self.cards.pop()
            card.hide()
            card.setParent(None)
            card.deleteLater()
        for index, (title, description, badge) in enumerate(options):
            if index >= len(self.cards):
                card = OptionCard(title, description, badge, self)
                card.clicked.connect(lambda i=index: self._pick(i))
                self.cards.append(card)
                self._layout.addWidget(card)
                card.show()
            card = self.cards[index]
            card.set_text(title, description)
            card.badge.setText(badge or "")
            card.badge.setVisible(bool(badge))
        self.set_current(current)

    def current(self) -> int:
        for index, card in enumerate(self.cards):
            if card.is_selected():
                return index
        return -1

    def set_current(self, index: int) -> None:
        for i, card in enumerate(self.cards):
            card.set_selected(i == index)

    def _move_focus(self, card: OptionCard, delta: int) -> None:
        if not self.cards or card not in self.cards:
            return
        idx = (self.cards.index(card) + delta) % len(self.cards)
        target = self.cards[idx]
        target._keyboard_focus = True
        target.setFocus(Qt.FocusReason.TabFocusReason)

    def _pick(self, index: int) -> None:
        if index == self.current():
            return
        self.set_current(index)
        self.selected.emit(index)
