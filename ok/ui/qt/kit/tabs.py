import math

from PySide6.QtCore import QEvent, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QFontMetricsF, QIcon, QPainter, QPen
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy

from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.motion import SlidingIndicator, paint_rounded
from ok.ui.qt.kit.spring import SPRING_MICRO, Spring
from ok.ui.qt.kit.theme import set_style_property, theme

LOOKS = ("pill", "underline")
UNDERLINE_HEIGHT = 2
QWIDGETSIZE_MAX = (1 << 24) - 1  # Qt's maximum widget size; PySide6 does not export it


class _TabText(QLabel):
    """A label sized for its selected (semibold) text, so selecting a tab never
    changes its width and shifts its neighbors. Given less room than that, as
    in a strip too narrow for all its tabs, it elides the text and shows the
    full text as a tooltip, instead of cutting the glyphs off."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self._full_text = text

    def full_text(self) -> str:
        return self._full_text

    def _selected_font(self) -> QFont:
        font = QFont(self.font())
        font.setWeight(QFont.Weight.DemiBold)
        return font

    def _text_width(self, text: str) -> int:
        # Measured like QLabel measures its own text, plus the fractional advance.
        font = self._selected_font()
        bounds = QFontMetrics(font).boundingRect(QRect(0, 0, 4000, 4000), int(self.alignment()), text)
        margins = self.contentsMargins()
        return (max(bounds.width(), math.ceil(QFontMetricsF(font).horizontalAdvance(text)))
                + margins.left() + margins.right())

    def sizeHint(self) -> QSize:
        return QSize(self._text_width(self._full_text), super().sizeHint().height())

    def minimumSizeHint(self) -> QSize:
        # Room for the first character and an ellipsis.
        shortest = self._full_text[:1] + "\u2026" if len(self._full_text) > 1 else self._full_text
        return QSize(min(self._text_width(shortest), self.sizeHint().width()), super().minimumSizeHint().height())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._elide()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self.updateGeometry()
            self._elide()

    def _elide(self) -> None:
        margins = self.contentsMargins()
        available = self.width() - margins.left() - margins.right()
        if self._text_width(self._full_text) <= self.width():
            text = self._full_text
        else:
            # Elided in the font it is drawn in, so regular-weight text fills its room.
            text = self.fontMetrics().elidedText(self._full_text, Qt.TextElideMode.ElideRight, available)
        if text != self.text():
            self.setText(text)
        tooltip = "" if text == self._full_text else self._full_text
        parent = self.parentWidget()
        if parent is not None and parent.toolTip() != tooltip:
            parent.setToolTip(tooltip)


class TabItem(QPushButton):
    """One tab: optional icon, text and count badge."""

    def __init__(self, key: str, text: str, count=None, icon=None, look: str = "pill", parent=None):
        super().__init__(parent)
        self.key = key
        self._look = look
        self._icon_source = icon
        self._press_p = 0.0
        self._hover_p = 0.0
        self._keyboard_focus = False
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("look", look)
        if look == "pill":
            # Concentric inside TabStrip (10px outer - 1px border - 3px inset = 6px).
            self.setStyleSheet("TabItem { border-radius: 6px; }")
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(30 if look == "pill" else 40)

        self.icon_label = QLabel(self)
        self.text_label = _TabText(text, self)
        self.text_label.setObjectName("tabText")
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.count_label = QLabel(self)
        self.count_label.setObjectName("tabCount")
        if hasattr(QFont, "Tag") and hasattr(self.count_label.font(), "setFeature"):
            cf = QFont(self.count_label.font())
            cf.setFeature(QFont.Tag("tnum"), 1)
            self.count_label.setFont(cf)
        for label in (self.icon_label, self.text_label, self.count_label):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12 if look == "pill" else 10, 0, 12 if look == "pill" else 10, 0)
        layout.setSpacing(8)
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label)
        layout.addWidget(self.count_label, 0, Qt.AlignmentFlag.AlignVCenter)

        self._press_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_press_step, owner=self)
        self._hover_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_hover_step, owner=self)
        self.pressed.connect(self._on_pressed)
        self.released.connect(lambda: self._press_spring.set_target(0.0))

        self.set_count(count)
        self._refresh_icon()
        self.toggled.connect(self._on_toggled)
        theme.changed.connect(self._refresh_icon)

    def _on_pressed(self) -> None:
        if not self.isEnabled():
            return
        if self._press_p < 0.5:
            self._press_spring.snap(0.5, notify=False)
            self._press_p = 0.5
            self.update()
        self._press_spring.set_target(1.0)

    def _on_press_step(self, value: float) -> None:
        self._press_p = float(value)
        self.update()

    def _on_hover_step(self, value: float) -> None:
        self._hover_p = float(value)
        self.update()

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        if self.isEnabled():
            self._hover_spring.set_target(1.0)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._hover_spring.set_target(0.0)
        if not self.isDown():
            self._press_spring.set_target(0.0)

    def mousePressEvent(self, event) -> None:
        if self._keyboard_focus:
            self._keyboard_focus = False
            self.update()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._press_spring.set_target(1.0 if self.hitButton(event.position().toPoint()) else 0.0)

    def focusInEvent(self, event) -> None:
        self._keyboard_focus = event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event) -> None:
        self._keyboard_focus = False
        super().focusOutEvent(event)
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        show_focus = self.hasFocus() and self.focusPolicy() != Qt.FocusPolicy.NoFocus and self._keyboard_focus
        if (not self.isEnabled() or (self._hover_p <= 0.01 and self._press_p <= 0.01)) and not show_focus:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = theme.is_dark()
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        is_pill = self._look == "pill"
        radius = 6.0 if is_pill else 4.0
        fb_rect = rect if is_pill else rect.adjusted(1.5, 3.5, -1.5, -3.5)
        if self.isEnabled():
            hover_mix = self._hover_p * max(0.0, 1.0 - self._press_p)
            if hover_mix > 0.01:
                alpha = (12 if dark else 16) if not self.isChecked() else (8 if dark else 10)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(255, 255, 255, round(alpha * hover_mix)) if dark else QColor(0, 0, 0, round(alpha * hover_mix)))
                painter.drawRoundedRect(fb_rect, radius, radius)
            if self._press_p > 0.01:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(0, 0, 0, round((36 if dark else 18) * self._press_p)))
                painter.drawRoundedRect(fb_rect, radius, radius)
        if show_focus:
            ring_rect = fb_rect.adjusted(0.75, 0.75, -0.75, -0.75)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(theme.accent(), 1.5))
            painter.drawRoundedRect(ring_rect, max(0.0, radius - 0.75), max(0.0, radius - 0.75))

    def text(self) -> str:
        return self.text_label.full_text()

    def set_count(self, count) -> None:
        self.count_label.setText("" if count is None else str(count))
        self.count_label.setVisible(count is not None)

    def _refresh_icon(self) -> None:
        source = self._icon_source
        if source is None:
            self.icon_label.hide()
            return
        icon = source if isinstance(source, QIcon) else kit_icon(source, "text" if self.isChecked() else "text_secondary")
        size = 20 if isinstance(source, QIcon) else 16
        self.icon_label.setPixmap(icon.pixmap(QSize(size, size), self.devicePixelRatioF()))
        self.icon_label.setFixedSize(size, size)
        self.icon_label.show()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.DevicePixelRatioChange:
            self._refresh_icon()
        elif event.type() == QEvent.Type.EnabledChange and not self.isEnabled():
            self._keyboard_focus = False
            self._hover_spring.snap(0.0)
            self._press_spring.snap(0.0)

    def keyPressEvent(self, event) -> None:
        parent = self.parentWidget()
        if isinstance(parent, TabStrip) and event.key() in (
            Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Home, Qt.Key.Key_End
        ):
            parent._handle_key_nav(self, event.key())
            event.accept()
            return
        super().keyPressEvent(event)

    def _on_toggled(self, checked: bool) -> None:
        set_style_property(self.text_label, "selected", checked)
        set_style_property(self.count_label, "selected", checked)
        self._refresh_icon()

    def _chrome_width(self) -> int:
        """Margins, spacing, icon and count: everything but the text."""
        layout = self.layout()
        margins = layout.contentsMargins()
        parts = [label.sizeHint().width() for label in (self.icon_label, self.count_label) if not label.isHidden()]
        return margins.left() + margins.right() + sum(parts) + layout.spacing() * len(parts)

    def natural_width(self) -> int:
        """The width with the full text, whatever cap the strip set on the label."""
        return self._chrome_width() + self.text_label.sizeHint().width()

    def sizeHint(self) -> QSize:
        label = self.text_label
        return QSize(self._chrome_width() + min(label.sizeHint().width(), label.maximumWidth()), self.height())

    def minimumSizeHint(self) -> QSize:
        # The text elides, so a strip short of room shrinks its tabs instead of clipping them.
        return QSize(self._chrome_width() + self.text_label.minimumSizeHint().width(), self.height())


class TabStrip(QFrame):
    """A row of mutually exclusive tabs.

    ``look="pill"`` is the segmented filter style; ``look="underline"`` is
    the page-tab style. ``current_changed`` carries the selected key.
    """

    current_changed = Signal(str)

    def __init__(self, look: str = "pill", parent=None):
        super().__init__(parent)
        if look not in LOOKS:
            raise ValueError(f"unknown tab look: {look!r}")
        self._look = look
        self.setProperty("look", look)
        # The underline strip spans its row so the bottom border runs full width.
        horizontal = QSizePolicy.Policy.Maximum if look == "pill" else QSizePolicy.Policy.Preferred
        self.setSizePolicy(horizontal, QSizePolicy.Policy.Fixed)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._items = {}
        layout = QHBoxLayout(self)
        margin = 3 if look == "pill" else 0
        layout.setContentsMargins(margin, margin, margin, margin)
        layout.setSpacing(4 if look == "pill" else 6)
        if look == "underline":
            layout.addStretch(1)
        self._group.buttonToggled.connect(self._on_toggled)
        self._indicator = SlidingIndicator(self, self._indicator_rect)
        theme.changed.connect(self.update)

    def _natural_width(self) -> int:
        """The width the tabs take with their full text."""
        layout = self.layout()
        margins = layout.contentsMargins()
        widths = []
        for index in range(layout.count()):
            entry = layout.itemAt(index)
            widget = entry.widget()
            if widget is None or widget.isHidden():
                continue
            if isinstance(widget, TabItem):
                widths.append(widget.natural_width())
            else:
                # The layout item bounds the hint by the widget's fixed size, as a separator has.
                widths.append(entry.sizeHint().width())
        frame = self.contentsMargins()  # A QFrame's border, inside which the layout runs
        return (frame.left() + frame.right() + margins.left() + margins.right() + sum(widths)
                + layout.spacing() * max(0, len(widths) - 1))

    def sizeHint(self) -> QSize:
        # As wide as the tabs with their full text, so a parent with room gives it back.
        return QSize(self._natural_width(), super().sizeHint().height())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_labels()

    def event(self, event) -> bool:
        result = super().event(event)
        # Tabs added, removed or re-measured without the strip changing size.
        if event.type() == QEvent.Type.LayoutRequest:
            self._fit_labels()
        return result

    def _fit_labels(self) -> None:
        """Short of room, cap the longest labels at one width so they elide and the
        short ones keep their full text, instead of every tab shrinking."""
        items = [item for item in self._items.values() if not item.isHidden()]
        labels = [item.text_label for item in items]
        hints = [label.sizeHint().width() for label in labels]
        room = self.width() - (self._natural_width() - sum(hints))
        cap = None
        if sum(hints) > room:
            # The largest cap at which the capped labels fit the room.
            remaining, count = room, len(hints)
            for hint in sorted(hints):
                share = remaining // count
                if hint > share:
                    cap = share
                    break
                remaining -= hint
                count -= 1
        changed = False
        for label, hint in zip(labels, hints):
            limit = QWIDGETSIZE_MAX if cap is None or hint <= cap else max(cap, label.minimumSizeHint().width())
            if label.maximumWidth() != limit:
                label.setMaximumWidth(limit)
                changed = True
        if changed:
            # The layout placed the tabs for the old caps before this resize event ran.
            for item in items:
                item.layout().invalidate()
            self.layout().invalidate()
            self.layout().activate()
            for item in items:
                item.layout().activate()

    def _indicator_rect(self, item) -> QRectF:
        rect = QRectF(item.geometry())
        if self._look == "underline":
            return QRectF(rect.left(), rect.bottom() + 1 - UNDERLINE_HEIGHT, rect.width(), UNDERLINE_HEIGHT)
        return rect

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        rect = self._indicator.rect()
        if rect is None:
            return
        fill = QColor(theme.color("accent"))
        if self._look == "underline":
            paint_rounded(self, rect, 1, fill)
        else:
            dark = theme.is_dark()
            fill.setAlphaF(0.20 if dark else 0.14)
            border = QColor(theme.color("accent"))
            border.setAlphaF(0.42 if dark else 0.30)
            paint_rounded(self, rect, 6, fill, border, specular=0.14 if dark else 0.55)

    def eventFilter(self, watched, event) -> bool:
        if event.type() in (QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.Hide):
            if watched is self._indicator.item():
                self.update()
        return super().eventFilter(watched, event)

    def _insert(self, widget, alignment=Qt.AlignmentFlag(0)) -> None:
        layout = self.layout()
        index = layout.count() - 1 if self._look == "underline" else layout.count()
        layout.insertWidget(index, widget, 0, alignment)

    def add_tab(self, key: str, text: str, count=None, icon=None) -> TabItem:
        if key in self._items:
            raise ValueError(f"duplicate tab key: {key!r}")
        item = TabItem(key, text, count, icon, self._look, self)
        self._items[key] = item
        self._group.addButton(item)
        item.installEventFilter(self)
        self._insert(item)
        if len(self._items) == 1:
            item.setChecked(True)
        return item

    def add_separator(self) -> None:
        line = QFrame(self)
        line.setObjectName("tabSeparator")
        line.setFixedSize(1, 18)
        self._insert(line, Qt.AlignmentFlag.AlignVCenter)

    def clear(self) -> None:
        """Remove every tab and separator."""

        for item in self._items.values():
            self._group.removeButton(item)
        self._items.clear()
        # Rebuilt tabs start at their selection rather than flying in.
        self._indicator.set_item(None, animate=False)
        layout = self.layout()
        for index in reversed(range(layout.count())):
            widget = layout.itemAt(index).widget()
            if widget is not None:
                layout.takeAt(index)
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def item(self, key: str) -> TabItem:
        return self._items[key]

    def keys(self) -> list:
        return list(self._items)

    def set_count(self, key: str, count) -> None:
        self._items[key].set_count(count)

    def current_key(self):
        button = self._group.checkedButton()
        return button.key if button else None

    def set_current(self, key: str) -> None:
        self._items[key].setChecked(True)

    def _handle_key_nav(self, current: TabItem, key) -> None:
        visible = [item for item in self._items.values() if not item.isHidden() and item.isEnabled()]
        if not visible or current not in visible:
            return
        if key == Qt.Key.Key_Home:
            target = visible[0]
        elif key == Qt.Key.Key_End:
            target = visible[-1]
        else:
            step = -1 if key == Qt.Key.Key_Left else 1
            target = visible[(visible.index(current) + step) % len(visible)]
        target.setChecked(True)
        target.setFocus(Qt.FocusReason.TabFocusReason)
        target.update()

    def _on_toggled(self, button, checked: bool) -> None:
        if checked:
            self._indicator.set_item(button)
            self.current_changed.emit(button.key)
