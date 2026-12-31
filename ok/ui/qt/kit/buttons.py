from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy

from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.spring import SPRING_MICRO, Spring
from ok.ui.qt.kit.theme import set_style_property, theme

VARIANTS = ("secondary", "primary", "tonal", "subtle", "danger")
SIZES = {"normal": (36, 14, 18), "small": (30, 10, 16)}

_ICON_COLOR = {"primary": "on_accent", "danger": "danger"}


class Button(QPushButton):
    """A push button with pointer-down tactile compression, hover sheen, icon and kbd hint.

    ``icon`` is a bundled icon name or a QIcon. Text, icon and hint are laid
    out by the button itself so the hint can sit beside the text.
    """

    def __init__(self, text: str = "", icon=None, variant: str = "secondary", size: str = "normal",
                 hint: str = None, parent=None):
        super().__init__(parent)
        if variant not in VARIANTS:
            raise ValueError(f"unknown button variant: {variant!r}")
        if size not in SIZES:
            raise ValueError(f"unknown button size: {size!r}")
        self._variant = variant
        self._size = size
        self._icon_source = None
        self._press_p = 0.0
        self._hover_p = 0.0
        self._last_pad = None
        self._keyboard_focus = False
        self.setProperty("variant", variant)
        self.setProperty("size", size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)

        self._icon_label = QLabel(self)
        self._icon_label.setObjectName("buttonIcon")
        self._text_label = QLabel(self)
        self._text_label.setObjectName("buttonText")
        self._hint_label = QLabel(self)
        self._hint_label.setProperty("role", "kbd")
        self._hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hint_label.setFixedHeight(20 if size == "normal" else 18)
        for label in (self._icon_label, self._text_label, self._hint_label):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        height, padding, _ = SIZES[size]
        layout = QHBoxLayout(self)
        layout.setContentsMargins(padding, 0, padding, 0)
        layout.setSpacing(5)
        layout.addStretch(1)
        layout.addWidget(self._icon_label)
        layout.addWidget(self._text_label)
        layout.addWidget(self._hint_label, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addStretch(1)
        self.setFixedHeight(height)

        self._press_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_press_step, owner=self)
        self._hover_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_hover_step, owner=self)
        self.pressed.connect(self._on_pressed)
        self.released.connect(lambda: self._press_spring.set_target(0.0))

        self.setText(text)
        self.set_hint(hint)
        self.set_icon(icon)
        theme.changed.connect(self._refresh_icon)

    def _on_pressed(self) -> None:
        if not self.isEnabled():
            return
        # Immediate frame-0 tactile feedback before the first spring tick.
        if self._press_p < 0.55:
            self._press_spring.snap(0.55, notify=False)
            self._press_p = 0.55
            self.update()
        self._press_spring.set_target(1.0)

    def _on_press_step(self, value: float) -> None:
        self._press_p = float(value)
        self.update()

    def _on_hover_step(self, value: float) -> None:
        self._hover_p = float(value)
        self.update()

    def _sync_press_margins(self) -> None:
        icon_only = not self._text_label.text() and self._icon_source is not None
        pad = 0 if icon_only else SIZES[self._size][1]
        if pad != self._last_pad:
            self._last_pad = pad
            self.layout().setContentsMargins(pad, 0, pad, 0)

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

    def setToolTip(self, text: str) -> None:
        super().setToolTip(text)
        if not self._text_label.text() and text and not self.accessibleName():
            self.setAccessibleName(text)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        show_focus = self.hasFocus() and self.focusPolicy() != Qt.FocusPolicy.NoFocus and self._keyboard_focus
        if (not self.isEnabled() or (self._hover_p <= 0.01 and self._press_p <= 0.01)) and not show_focus:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = theme.is_dark()
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = min(15.0, rect.height() / 2.0) if self.property("capsule") else 8.5
        if self.isEnabled():
            hover_mix = self._hover_p * max(0.0, 1.0 - self._press_p)
            if hover_mix > 0.01:
                sheen = QColor(255, 255, 255, round((16 if dark else 26) * hover_mix))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(sheen)
                painter.drawRoundedRect(rect, radius, radius)
            if self._press_p > 0.01:
                clip = QPainterPath()
                clip.addRoundedRect(rect, radius, radius)
                painter.save()
                painter.setClipPath(clip)
                shade = QColor(0, 0, 0, round((46 if dark else 24) * self._press_p))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(shade)
                painter.drawRoundedRect(rect, radius, radius)
                # Paint-time 1px downward depression avoids triggering child layout recalculation.
                if self._press_p >= 0.45:
                    painter.translate(0.0, 1.0)
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.setPen(QPen(QColor(0, 0, 0, round((64 if dark else 28) * self._press_p)), 1.0))
                    painter.drawLine(rect.topLeft(), rect.topRight())
                painter.restore()
        if show_focus:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(theme.accent(), 1.5))
            painter.drawRoundedRect(rect.adjusted(0.75, 0.75, -0.75, -0.75), max(0.0, radius - 0.75), max(0.0, radius - 0.75))

    @property
    def variant(self) -> str:
        return self._variant

    def set_variant(self, variant: str) -> None:
        if variant not in VARIANTS:
            raise ValueError(f"unknown button variant: {variant!r}")
        if variant == self._variant:
            return
        self._variant = variant
        set_style_property(self, "variant", variant)
        for label in (self._text_label, self._hint_label):
            label.style().unpolish(label)
            label.style().polish(label)
        self._refresh_icon()

    def text(self) -> str:
        return self._text_label.text()

    def setText(self, text: str) -> None:
        if text == self._text_label.text() and (not self._text_label.isHidden()) == bool(text):
            return
        self._text_label.setText(text)
        self._text_label.setVisible(bool(text))
        self._update_icon_only()

    def hint(self) -> str:
        return self._hint_label.text()

    def set_hint(self, hint) -> None:
        normalized = hint or ""
        if normalized == self._hint_label.text() and (not self._hint_label.isHidden()) == bool(normalized):
            return
        self._hint_label.setText(normalized)
        self._hint_label.setVisible(bool(normalized))

    def set_icon(self, icon) -> None:
        """Set a bundled icon name, a QIcon, or ``None``."""
        if icon is None and self._icon_source is None:
            if self._icon_label.isHidden():
                return
        elif isinstance(icon, str) and icon == self._icon_source:
            return
        elif isinstance(icon, QIcon) and isinstance(self._icon_source, QIcon) and icon.cacheKey() == self._icon_source.cacheKey():
            return
        self._icon_source = icon
        self._refresh_icon()
        self._update_icon_only()

    def setIcon(self, icon) -> None:
        self.set_icon(icon)

    def _resolved_icon(self) -> QIcon:
        if self._icon_source is None:
            return QIcon()
        if isinstance(self._icon_source, QIcon):
            return self._icon_source
        return kit_icon(self._icon_source, _ICON_COLOR.get(self._variant, "text"))

    def _refresh_icon(self) -> None:
        icon = self._resolved_icon()
        self._icon_label.setVisible(not icon.isNull())
        if icon.isNull():
            return
        side = SIZES[self._size][2]
        mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
        self._icon_label.setPixmap(icon.pixmap(QSize(side, side), self.devicePixelRatioF(), mode))
        self._icon_label.setFixedSize(side, side)

    def _update_icon_only(self) -> None:
        icon_only = not self._text_label.text() and self._icon_source is not None
        if icon_only:
            self.setFixedWidth(self.height())
        else:
            self.setMinimumWidth(0)
            self.setMaximumWidth(16777215)
        self._sync_press_margins()

    def sizeHint(self) -> QSize:
        hint = self.layout().sizeHint()
        return QSize(max(hint.width(), self.height()), self.height())

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (event.Type.EnabledChange, event.Type.DevicePixelRatioChange):
            if event.type() == event.Type.EnabledChange:
                self.setCursor(Qt.CursorShape.PointingHandCursor if self.isEnabled() else Qt.CursorShape.ArrowCursor)
            if not self.isEnabled():
                self._keyboard_focus = False
                self._hover_spring.snap(0.0)
                self._press_spring.snap(0.0)
            self._refresh_icon()
