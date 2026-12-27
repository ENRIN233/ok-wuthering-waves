from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.theme import set_style_property

CONTROL_COLUMN = 240
SUB_ROW_INDENT = 20


class Card(QFrame):
    """A rounded surface. ``look="inset"`` is the lighter card used inside pages."""

    def __init__(self, parent=None, look: str = "default"):
        super().__init__(parent)
        self.setProperty("look", look)


class SettingRow(QWidget):
    """Title and optional description on the left, a control on the right.

    The control sits in a right-aligned column of ``control_width`` pixels so
    controls line up across rows. ``indent`` marks a row that depends on the
    row above it.
    """

    def __init__(self, title: str, description: str = None, control: QWidget = None,
                 control_width: int = CONTROL_COLUMN, indent: bool = False, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setProperty("first", True)
        # Children get their parent up front: setVisible(True) on a parentless
        # widget shows it as a top-level window, which flashes on screen.
        self.title_label = Label(title, "strong", self, word_wrap=True)
        self.description_label = Label(description or "", "secondary", self, word_wrap=True)
        self.description_label.setVisible(bool(description))
        self.description_label.setMaximumWidth(560)

        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.setSpacing(3)
        text.addWidget(self.title_label)
        text.addWidget(self.description_label)

        self._control_box = QHBoxLayout()
        self._control_box.setContentsMargins(0, 0, 0, 0)
        self._control_box.addStretch(1)

        self._row_layout = QHBoxLayout(self)
        self._row_layout.setSpacing(24)
        self._row_layout.addLayout(text, 1)
        self._row_layout.addLayout(self._control_box)
        self.set_indent(indent)
        self._control_width = control_width
        self._control_expands = False
        self._last_ctrl_w = None
        self._last_hfw_sig = None
        self.control = None
        if control is not None:
            self.set_control(control)

    def _effective_control_width(self) -> int:
        if not self.isVisible() or self.width() <= 0:
            return self._control_width
        cap = max(120, int(self.width() * 0.48))
        return min(self._control_width, cap)

    def set_control(self, control: QWidget | None) -> None:
        if self.control is not None:
            self._control_box.removeWidget(self.control)
            self.control.setParent(None)
        self.control = control
        if control is None:
            self._control_expands = False
            self._last_ctrl_w = None
            return
        expands = control.sizePolicy().horizontalPolicy() not in (
            control.sizePolicy().Policy.Fixed, control.sizePolicy().Policy.Maximum)
        self._control_expands = expands
        if expands:
            control.setMinimumWidth(0)
            want_w = self._effective_control_width()
            self._last_ctrl_w = want_w
            control.setMaximumWidth(want_w)
            control.setMinimumWidth(min(want_w, 120))
        self._control_box.addWidget(control, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def set_first(self, first: bool) -> None:
        set_style_property(self, "first", first)

    def set_indent(self, indent: bool) -> None:
        """Indent a row that depends on the row above it."""

        self._row_layout.setContentsMargins(18 + (SUB_ROW_INDENT if indent else 0), 14, 18, 14)

    def event(self, event: QEvent) -> bool:
        handled = super().event(event)
        # Scroll areas need the wrapped height in the row's minimum. A layout
        # request also updates it when content changes at the same width.
        etype = event.type()
        if etype == QEvent.Type.Resize and self.control is not None and self._control_expands:
            want_w = self._effective_control_width()
            if want_w != self._last_ctrl_w:
                self._last_ctrl_w = want_w
                self.control.setMaximumWidth(want_w)
                self.control.setMinimumWidth(min(want_w, 120))
        if etype in (QEvent.Type.Resize, QEvent.Type.LayoutRequest) and self.hasHeightForWidth():
            sig = (self.width(), self.title_label.text(), self.description_label.text(),
                   not self.description_label.isHidden())
            if etype == QEvent.Type.Resize and sig == self._last_hfw_sig:
                return handled
            self._last_hfw_sig = sig
            height = self.heightForWidth(self.width())
            if self.minimumHeight() != height:
                self.setMinimumHeight(height)
                # The row can grow during its resize event without another
                # resize event to lay out its children at the new height.
                self._row_layout.setGeometry(self.contentsRect())
        return handled


class SettingGroup(QWidget):
    """A section label above an inset card of :class:`SettingRow` items."""

    def __init__(self, title: str = None, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.title_label = Label(title or "", "section", self)
        self.title_label.setVisible(bool(title))
        layout.addWidget(self.title_label)
        self.card = Card(look="inset")
        self._rows = QVBoxLayout(self.card)
        self._rows.setContentsMargins(0, 0, 0, 0)
        self._rows.setSpacing(0)
        layout.addWidget(self.card)
        self.rows = []

    def add_row(self, row: SettingRow) -> SettingRow:
        row.set_first(not self.rows)
        self.rows.append(row)
        self._rows.addWidget(row)
        return row
