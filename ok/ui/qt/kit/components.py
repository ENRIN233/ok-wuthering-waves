"""Reusable Apple-style composite widgets for the kit.

Built purely on CPU ``QtWidgets``/``QPainter`` with zero ``QGraphics*Effect``
offscreen buffers and zero lambda signal connections so widgets follow
``theme.changed`` and DPR changes crisply and disconnect cleanly on teardown.
"""

from __future__ import annotations

import shiboken6
from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.icons import ICON_NAMES, icon as kit_icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import RotatingChevron
from ok.ui.qt.kit.theme import FONT_FAMILY, theme

_NOTICE_TONES = ("info", "success", "warning", "danger", "neutral")
_NOTICE_ICON = {
    "info": "info",
    "success": "check",
    "warning": "alert",
    "danger": "alert",
    "neutral": "info",
}
_NOTICE_COLOR = {
    "info": "accent",
    "success": "success",
    "warning": "warning",
    "danger": "danger",
    "neutral": "text_secondary",
}
_NOTICE_ALPHA = {
    # (fill_dark, fill_light, border_dark, border_light)
    "info": (0.11, 0.08, 0.34, 0.28),
    "success": (0.11, 0.09, 0.34, 0.28),
    "warning": (0.12, 0.10, 0.38, 0.32),
    "danger": (0.12, 0.09, 0.42, 0.32),
}
_EMPTY_ICON_FALLBACKS = {
    "inbox": "layers",
}


def _primary_font_family() -> str:
    return FONT_FAMILY.split(",")[0].strip().strip('"').strip("'")


def _resolve_icon_name(name: str | None) -> str:
    if isinstance(name, str) and name in ICON_NAMES:
        return name
    if isinstance(name, str) and name in _EMPTY_ICON_FALLBACKS:
        fb = _EMPTY_ICON_FALLBACKS[name]
        if fb in ICON_NAMES:
            return fb
    return "info" if "info" in ICON_NAMES else ICON_NAMES[0]


def _check_notice_tone(tone: str) -> str:
    if tone not in _NOTICE_TONES:
        raise ValueError(f"unknown notice tone: {tone!r}")
    return tone


class _ClearButton(QAbstractButton):
    """Compact circular clear affordance painted directly for SearchInput."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setFixedSize(20, 20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip(self.tr("Clear"))
        self.setAccessibleName(self.tr("Clear"))
        self._hovered = False

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self.isDown():
            fill = theme.color("control_pressed")
        elif self._hovered:
            fill = theme.color("control_hover")
        else:
            fill = QColor(theme.color("text_tertiary"))
            fill.setAlpha(46 if theme.is_dark() else 36)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
        painter.drawEllipse(rect)
        dpr = max(1.0, float(self.devicePixelRatioF()))
        color = "text" if self._hovered or self.isDown() else "text_secondary"
        pix = kit_icon("x", color, 2.2).pixmap(QSize(10, 10), dpr)
        painter.drawPixmap(QRectF((self.width() - 10.0) / 2.0, (self.height() - 10.0) / 2.0, 10.0, 10.0),
                           pix, QRectF(pix.rect()))


class SearchInput(QWidget):
    """Apple-style search box with leading icon, clear button, kbd hint, and debounced signal."""

    query_changed = Signal(str)

    def __init__(self, placeholder: str = "", debounce_ms: int = 150, parent=None):
        super().__init__(parent)
        self._debounce_ms = max(0, int(debounce_ms))
        self._hint_text = ""
        self._hovered = False
        self._focused = False
        self._clearing = False
        self._last_emitted = ""
        self.setFixedHeight(34)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._icon_label = QLabel(self)
        self._icon_label.setFixedSize(16, 16)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._edit = QLineEdit(self)
        self._edit.setObjectName("searchInputEdit")
        self._edit.setFrame(False)
        self._edit.setPlaceholderText(placeholder or "")
        self._edit.setStyleSheet(
            "QLineEdit#searchInputEdit { background: transparent; border: 0; padding: 0; min-height: 0; }"
        )
        self._edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._edit.installEventFilter(self)
        self.setFocusProxy(self._edit)

        self._hint_label = Label("", "kbd", self)
        self._hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hint_label.setFixedHeight(20)
        self._hint_label.hide()

        self._clear_btn = _ClearButton(self)
        self._clear_btn.hide()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 7, 0)
        layout.setSpacing(6)
        layout.addWidget(self._icon_label, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._edit, 1, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._hint_label, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._clear_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._emit_query)

        self._edit.textChanged.connect(self._on_text_changed)
        self._clear_btn.clicked.connect(self.clear)
        theme.changed.connect(self._on_theme_changed)

        self._apply_palette()
        self._refresh_icon()
        self._sync_accessories()

    @property
    def line_edit(self) -> QLineEdit:
        return self._edit

    def text(self) -> str:
        return self._edit.text()

    def setText(self, text: str) -> None:
        self._edit.setText(text or "")

    def setPlaceholderText(self, text: str) -> None:
        self._edit.setPlaceholderText(text or "")

    def clear(self) -> None:
        had_text = bool(self._edit.text())
        had_pending = self._timer.isActive()
        self._timer.stop()
        self._clearing = True
        try:
            self._edit.clear()
        finally:
            self._clearing = False
        self._sync_accessories()
        if had_text or had_pending or self._last_emitted != "":
            self._last_emitted = ""
            self.query_changed.emit("")

    def set_hint(self, text: str) -> None:
        self._hint_text = text or ""
        self._hint_label.setText(self._hint_text)
        self._sync_accessories()

    def _sync_accessories(self) -> None:
        has_text = bool(self._edit.text())
        self._clear_btn.setVisible(has_text)
        self._hint_label.setVisible(bool(self._hint_text) and not has_text)

    def _on_text_changed(self, _text: str) -> None:
        self._sync_accessories()
        if self._clearing:
            return
        if self._debounce_ms <= 0:
            self._timer.stop()
            self._emit_query()
        else:
            self._timer.start(self._debounce_ms)

    def _emit_query(self) -> None:
        if not shiboken6.isValid(self) or not shiboken6.isValid(self._edit):
            return
        value = self._edit.text()
        self._last_emitted = value
        self.query_changed.emit(value)

    def _apply_palette(self) -> None:
        if not shiboken6.isValid(self._edit):
            return
        pal = QPalette(self._edit.palette())
        pal.setColor(QPalette.ColorRole.Text, theme.color("text"))
        pal.setColor(QPalette.ColorRole.PlaceholderText, theme.color("text_tertiary"))
        pal.setColor(QPalette.ColorRole.Highlight, theme.accent())
        pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, theme.color("text_disabled"))
        self._edit.setPalette(pal)

    def _refresh_icon(self) -> None:
        if not shiboken6.isValid(self._icon_label):
            return
        mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
        token = "text_secondary" if self._focused else "text_tertiary"
        pix = kit_icon("search", token, 1.85).pixmap(QSize(15, 15), self.devicePixelRatioF(), mode)
        self._icon_label.setPixmap(pix)

    def _on_theme_changed(self) -> None:
        if not shiboken6.isValid(self):
            return
        self._apply_palette()
        self._refresh_icon()
        if shiboken6.isValid(self._clear_btn):
            self._clear_btn.update()
        self.update()

    def eventFilter(self, watched, event) -> bool:
        if watched is self._edit:
            etype = event.type()
            if etype == QEvent.Type.FocusIn:
                self._focused = True
                self._refresh_icon()
                self.update()
            elif etype == QEvent.Type.FocusOut:
                self._focused = False
                self._refresh_icon()
                self.update()
            elif etype == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape and self._edit.text():
                self.clear()
                return True
        return super().eventFilter(watched, event)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.Type.DevicePixelRatioChange, QEvent.Type.EnabledChange):
            self._refresh_icon()
            if shiboken6.isValid(self._clear_btn):
                self._clear_btn.update()
            self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 8.5
        if self.isEnabled():
            fill = theme.color("control")
            if self._focused:
                border = theme.accent()
                pen_w = 1.4
                rect = rect.adjusted(0.2, 0.2, -0.2, -0.2)
            elif self._hovered:
                border = theme.color("text_tertiary")
                pen_w = 1.0
            else:
                border = theme.color("border_strong")
                pen_w = 1.0
        else:
            fill = QColor(0, 0, 0, 0)
            border = theme.color("border")
            pen_w = 1.0
        painter.setBrush(fill)
        painter.setPen(QPen(border, pen_w))
        painter.drawRoundedRect(rect, radius, radius)

    def sizeHint(self) -> QSize:
        return QSize(220, 34)

    def minimumSizeHint(self) -> QSize:
        return QSize(120, 34)


class _EmptyIconBadge(QWidget):
    """Centered rounded-square icon host for EmptyState."""

    SIDE = 52
    ICON_SIDE = 24

    def __init__(self, icon_name: str, parent: QWidget):
        super().__init__(parent)
        self.setFixedSize(self.SIDE, self.SIDE)
        self._icon_name = _resolve_icon_name(icon_name)
        self._pixmap = None
        self.refresh()

    def set_icon_name(self, icon_name: str) -> None:
        self._icon_name = _resolve_icon_name(icon_name)
        self.refresh()

    def refresh(self) -> None:
        dpr = max(1.0, float(self.devicePixelRatioF()))
        self._pixmap = kit_icon(self._icon_name, "text_tertiary", 1.65).pixmap(
            QSize(self.ICON_SIDE, self.ICON_SIDE), dpr
        )
        self.update()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.DevicePixelRatioChange:
            self.refresh()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        fill = theme.color("control" if theme.is_dark() else "surface_alt")
        border = theme.color("border")
        painter.setBrush(fill)
        painter.setPen(QPen(border, 1.0))
        painter.drawRoundedRect(rect, 14.0, 14.0)
        if self._pixmap is not None and not self._pixmap.isNull():
            pos = (self.SIDE - self.ICON_SIDE) / 2.0
            painter.drawPixmap(QRectF(pos, pos, self.ICON_SIDE, self.ICON_SIDE),
                               self._pixmap, QRectF(self._pixmap.rect()))


class EmptyState(QWidget):
    """Centered empty-state placeholder with adaptive icon, title, subtitle, and actions."""

    def __init__(self, icon_name: str = "inbox", title: str = "", subtitle: str = "", parent=None):
        super().__init__(parent)
        self._icon_name = _resolve_icon_name(icon_name)

        self._badge = _EmptyIconBadge(self._icon_name, self)

        self.title_label = Label(title or "", "subtitle", self, word_wrap=True)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont(self.title_label.font())
        title_font.setWeight(QFont.Weight.DemiBold)
        self.title_label.setFont(title_font)
        self.title_label.setVisible(bool(title))

        self.subtitle_label = Label(subtitle or "", "secondary", self, word_wrap=True)
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setMaximumWidth(380)
        self.subtitle_label.setVisible(bool(subtitle))

        self._actions_host = QWidget(self)
        self._actions_layout = QHBoxLayout(self._actions_host)
        self._actions_layout.setContentsMargins(0, 8, 0, 0)
        self._actions_layout.setSpacing(8)
        self._actions_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._actions_host.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 36, 28, 36)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._badge, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(4)
        layout.addWidget(self.title_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.subtitle_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self._actions_host, 0, Qt.AlignmentFlag.AlignHCenter)

        theme.changed.connect(self._on_theme_changed)

    def add_action(self, widget: QWidget) -> QWidget:
        self._actions_layout.addWidget(widget)
        self._actions_host.show()
        return widget

    def set_icon(self, icon_name: str) -> None:
        self._icon_name = _resolve_icon_name(icon_name)
        self._badge.set_icon_name(self._icon_name)

    def set_title(self, title: str) -> None:
        self.title_label.setText(title or "")
        self.title_label.setVisible(bool(title))

    def set_subtitle(self, subtitle: str) -> None:
        self.subtitle_label.setText(subtitle or "")
        self.subtitle_label.setVisible(bool(subtitle))

    def _on_theme_changed(self) -> None:
        if not shiboken6.isValid(self):
            return
        if shiboken6.isValid(self._badge):
            self._badge.refresh()
        self.update()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.DevicePixelRatioChange and shiboken6.isValid(self._badge):
            self._badge.refresh()


class NoticeBanner(QFrame):
    """Inline semantic banner with tinted background, hairline border, and optional action."""

    def __init__(self, tone: str = "info", text: str = "", parent=None):
        super().__init__(parent)
        self._tone = _check_notice_tone(tone)
        self._action_callback = None
        self._action_button: Button | None = None
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)

        self._icon_label = QLabel(self)
        self._icon_label.setFixedSize(16, 16)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.text_label = Label(text or "", "body", self, word_wrap=True)
        self.text_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(12, 10, 12, 10)
        self._layout.setSpacing(10)
        self._layout.addWidget(self._icon_label, 0, Qt.AlignmentFlag.AlignVCenter)
        self._layout.addWidget(self.text_label, 1, Qt.AlignmentFlag.AlignVCenter)

        theme.changed.connect(self._on_theme_changed)
        self._refresh_visuals()

    @property
    def tone(self) -> str:
        return self._tone

    def text(self) -> str:
        return self.text_label.text()

    def set_text(self, text: str) -> None:
        self.text_label.setText(text or "")

    def set_tone(self, tone: str) -> None:
        new_tone = _check_notice_tone(tone)
        if new_tone == self._tone:
            return
        self._tone = new_tone
        self._refresh_visuals()

    def set_action(self, text: str | None, callback=None) -> Button | None:
        self._action_callback = callback
        if not text:
            if self._action_button is not None:
                self._action_button.hide()
            return None
        if self._action_button is None:
            self._action_button = Button(text, variant="secondary", size="small", parent=self)
            self._action_button.clicked.connect(self._on_action_clicked)
            self._layout.addWidget(self._action_button, 0, Qt.AlignmentFlag.AlignVCenter)
        else:
            self._action_button.setText(text)
            self._action_button.show()
        return self._action_button

    def _on_action_clicked(self) -> None:
        cb = self._action_callback
        if cb is not None:
            cb()

    def _refresh_visuals(self) -> None:
        if shiboken6.isValid(self._icon_label):
            icon_name = _resolve_icon_name(_NOTICE_ICON[self._tone])
            color_token = _NOTICE_COLOR[self._tone]
            pix = kit_icon(icon_name, color_token, 2.0).pixmap(QSize(16, 16), self.devicePixelRatioF())
            self._icon_label.setPixmap(pix)
        self.update()

    def _on_theme_changed(self) -> None:
        if not shiboken6.isValid(self):
            return
        self._refresh_visuals()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.DevicePixelRatioChange:
            self._refresh_visuals()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = theme.is_dark()
        if self._tone == "neutral":
            fill = theme.color("control" if dark else "surface_alt")
            outline = theme.color("border_strong")
        else:
            base = theme.color(_NOTICE_COLOR[self._tone])
            fd, fl, bd, bl = _NOTICE_ALPHA[self._tone]
            fill = QColor(base)
            fill.setAlphaF(fd if dark else fl)
            outline = QColor(base)
            outline.setAlphaF(bd if dark else bl)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setBrush(fill)
        painter.setPen(QPen(outline, 1.0))
        painter.drawRoundedRect(rect, 10.0, 10.0)


class _CountBadge(Label):
    """Tabular-figure count badge rendered cleanly with or without root QSS."""

    def __init__(self, count: int, parent: QWidget):
        super().__init__(str(count), "chip", parent, tabular=True)
        self.setObjectName("sectionCountBadge")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(
            "QLabel#sectionCountBadge { background: transparent; border: 0; padding: 1px 7px; }"
        )
        font = QFont(self.font())
        font.setWeight(QFont.Weight.DemiBold)
        font.setPixelSize(11)
        self.setFont(font)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        fill = theme.color("control_hover")
        outline = theme.color("border")
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setBrush(fill)
        painter.setPen(QPen(outline, 1.0))
        painter.drawRoundedRect(rect, 6.0, 6.0)
        painter.end()
        super().paintEvent(event)


class _HeaderToggle(QAbstractButton):
    """Clickable left region for collapsible SectionHeader (keeps right slot independent)."""

    def __init__(self, collapsible: bool, parent: QWidget):
        super().__init__(parent)
        self._collapsible = bool(collapsible)
        self._hovered = False
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        self._sync_interactive()

    def _sync_interactive(self) -> None:
        self.setEnabled(True)
        if self._collapsible:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def enterEvent(self, event) -> None:
        if self._collapsible:
            self._hovered = True
            self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        if self._hovered:
            self._hovered = False
            self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event) -> None:
        if not self._collapsible or (not self._hovered and not self.isDown()):
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        fill = theme.color("control_pressed" if self.isDown() else "control_hover")
        fill.setAlpha(150 if theme.is_dark() else 180)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        painter.drawRoundedRect(QRectF(self.rect()), 7.0, 7.0)

    def sizeHint(self) -> QSize:
        lay = self.layout()
        return lay.sizeHint() if lay is not None else super().sizeHint()

    def minimumSizeHint(self) -> QSize:
        lay = self.layout()
        return lay.minimumSize() if lay is not None else super().minimumSizeHint()


class SectionHeader(QWidget):
    """Section heading with optional tnum count badge, collapsible chevron, and right slot."""

    toggled = Signal(bool)

    def __init__(self, title: str = "", count: int | None = None, collapsible: bool = False, parent=None):
        super().__init__(parent)
        self._collapsible = bool(collapsible)
        self._expanded = True
        self.setMinimumHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._toggle = _HeaderToggle(self._collapsible, self)
        toggle_layout = QHBoxLayout(self._toggle)
        toggle_layout.setContentsMargins(4 if self._collapsible else 0, 2, 6 if self._collapsible else 0, 2)
        toggle_layout.setSpacing(6)

        self._chevron: RotatingChevron | None = None
        if self._collapsible:
            self._chevron = RotatingChevron(
                expanded=True,
                parent=self._toggle,
                collapsed_angle=-90.0,
                expanded_angle=0.0,
            )
            toggle_layout.addWidget(self._chevron, 0, Qt.AlignmentFlag.AlignVCenter)

        self.title_label = Label(title or "", "section", self._toggle)
        title_font = QFont(self.title_label.font())
        if not title_font.family():
            title_font.setFamily(_primary_font_family())
        title_font.setWeight(QFont.Weight.DemiBold)
        self.title_label.setFont(title_font)
        toggle_layout.addWidget(self.title_label, 0, Qt.AlignmentFlag.AlignVCenter)

        self.count_label = _CountBadge(0 if count is None else count, self._toggle)
        self.count_label.setVisible(count is not None)
        toggle_layout.addWidget(self.count_label, 0, Qt.AlignmentFlag.AlignVCenter)

        self._right_layout = QHBoxLayout()
        self._right_layout.setContentsMargins(0, 0, 0, 0)
        self._right_layout.setSpacing(6)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(8)
        layout.addWidget(self._toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addStretch(1)
        layout.addLayout(self._right_layout)

        if self._collapsible:
            self._toggle.clicked.connect(self._on_toggle_clicked)
        theme.changed.connect(self._on_theme_changed)

    def is_expanded(self) -> bool:
        return self._expanded

    def set_expanded(self, expanded: bool, *, animate: bool = True, emit: bool = False) -> None:
        expanded = bool(expanded)
        if expanded == self._expanded:
            return
        self._expanded = expanded
        if self._chevron is not None and shiboken6.isValid(self._chevron):
            self._chevron.set_expanded(expanded, animate=animate)
        if emit:
            self.toggled.emit(expanded)

    def set_title(self, title: str) -> None:
        self.title_label.setText(title or "")

    def set_count(self, count: int | None) -> None:
        if count is None:
            self.count_label.hide()
            return
        self.count_label.setText(str(count))
        self.count_label.show()

    def add_right(self, widget: QWidget) -> QWidget:
        self._right_layout.addWidget(widget)
        return widget

    def _on_toggle_clicked(self) -> None:
        if not self._collapsible:
            return
        self.set_expanded(not self._expanded, animate=True, emit=True)

    def _on_theme_changed(self) -> None:
        if not shiboken6.isValid(self):
            return
        if shiboken6.isValid(self.count_label):
            self.count_label.update()
        if shiboken6.isValid(self._toggle):
            self._toggle.update()
        self.update()
