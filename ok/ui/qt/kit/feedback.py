import math
import time

import shiboken6
from PySide6.QtCore import QEvent, QObject, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.popover import _FloatingShadow
from ok.ui.qt.kit.spring import (
    SPRING_FLUID, SPRING_SNAPPY, Spring, frame_clock, project_momentum, rubberband, should_skip_motion,
)
from ok.ui.qt.kit.theme import set_style_property, theme

TONES = ("neutral", "accent", "success", "warning", "danger")
_TONE_COLOR = {"neutral": "text_tertiary", "accent": "accent", "success": "success", "warning": "warning",
               "danger": "danger"}
_TONE_ICON = {"neutral": "info", "accent": "info", "success": "check", "warning": "alert", "danger": "alert"}


def _check_tone(tone: str) -> str:
    if tone not in TONES:
        raise ValueError(f"unknown tone: {tone!r}")
    return tone


class Pill(QLabel):
    """A small rounded status label, e.g. "Running" or "Succeeded"."""

    def __init__(self, text: str = "", tone: str = "neutral", parent=None, *, tabular: bool = False):
        super().__init__(text, parent)
        self.setProperty("tone", _check_tone(tone))
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self._tabular = bool(tabular)
        if self._tabular and hasattr(QFont, "Tag") and hasattr(self.font(), "setFeature"):
            f = QFont(self.font())
            f.setFeature(QFont.Tag("tnum"), 1)
            self.setFont(f)
        theme.changed.connect(self.update)

    def set_tone(self, tone: str) -> None:
        set_style_property(self, "tone", _check_tone(tone))

    def paintEvent(self, event) -> None:
        tone = self.property("tone")
        if tone == "neutral":
            fill, outline = theme.color("control"), theme.color("border_strong")
        else:
            color = theme.color(_TONE_COLOR[tone])
            fill, outline = QColor(color), QColor(color)
            fill_alpha, line_alpha = {
                "accent": (0.15, 0.58), "success": (0.12, 0.34),
                "warning": (0.13, 0.38), "danger": (0.13, 0.46),
            }[tone]
            fill.setAlphaF(fill_alpha)
            outline.setAlphaF(line_alpha)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(fill)
        painter.setPen(QPen(outline, 1))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6.0, 6.0)
        painter.end()
        super().paintEvent(event)


class _ClockTicker:
    """Lightweight continuous ticker registered on the shared ``frame_clock``."""

    def __init__(self, owner: QWidget, callback):
        self._owner = owner
        self._callback = callback
        self._running = False

    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        if not self._running:
            self._running = True
            frame_clock.add(self)

    def stop(self) -> None:
        if self._running:
            self._running = False
            frame_clock.remove(self)

    def _advance(self, dt: float) -> bool:
        if not self._running or not shiboken6.isValid(self._owner):
            self._running = False
            return False
        keep = bool(self._callback(dt))
        if not keep:
            self._running = False
        return keep


class StatusDot(QWidget):
    """A colored dot with a soft halo and optional live breathing pulse on shared ``frame_clock``."""

    def __init__(self, tone: str = "neutral", parent=None, *, pulsing: bool = False):
        super().__init__(parent)
        self._tone = _check_tone(tone)
        self._pulsing = bool(pulsing)
        self._phase = 0.0
        self._watched_win = None
        self.setFixedSize(16, 16)
        self._ticker = _ClockTicker(self, self._step_pulse)
        theme.changed.connect(self._on_theme_changed)
        self._sync_pulse()

    @property
    def tone(self) -> str:
        return self._tone

    def set_tone(self, tone: str) -> None:
        new_tone = _check_tone(tone)
        if new_tone != self._tone:
            self._tone = new_tone
            self.update()

    def set_pulsing(self, pulsing: bool) -> None:
        pulsing = bool(pulsing)
        if pulsing != self._pulsing:
            self._pulsing = pulsing
            self._sync_pulse()
            self.update()

    def _on_theme_changed(self) -> None:
        self._sync_pulse()
        self.update()

    def _watch_window(self, attach: bool) -> None:
        win = self.window() if attach else self._watched_win
        if attach and win is not self._watched_win:
            self._watch_window(False)
            if win is not None and win is not self and shiboken6.isValid(win):
                win.installEventFilter(self)
                self._watched_win = win
        elif not attach and self._watched_win is not None:
            if shiboken6.isValid(self._watched_win):
                self._watched_win.removeEventFilter(self)
            self._watched_win = None

    def eventFilter(self, watched, event) -> bool:
        if watched is self._watched_win and event.type() in (
            QEvent.Type.WindowStateChange, QEvent.Type.ActivationChange
        ):
            self._sync_pulse()
        return super().eventFilter(watched, event)

    def _sync_pulse(self) -> None:
        if self._pulsing and self.isVisible() and not should_skip_motion(self):
            win = self.window()
            if win is not None and shiboken6.isValid(win) and (win.isMinimized() or not win.isActiveWindow()):
                self._ticker.stop()
                return
            self._ticker.start()
        else:
            self._ticker.stop()
            if not self._pulsing or theme.reduced_motion():
                self._phase = 0.0

    def _step_pulse(self, dt: float) -> bool:
        if not self.isVisible() or not self._pulsing or theme.reduced_motion():
            self._phase = 0.0
            return False
        win = self.window()
        if win is not None and shiboken6.isValid(win) and (win.isMinimized() or not win.isActiveWindow()):
            return False
        if should_skip_motion(self):
            return False
        self._phase = (self._phase + dt * 3.3) % (2.0 * math.pi)
        self.update()
        return True

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._watch_window(True)
        self._sync_pulse()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._watch_window(False)
        self._ticker.stop()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = theme.color(_TONE_COLOR[self._tone])
        wave = 0.5 + 0.5 * math.sin(self._phase) if self._pulsing else 0.35
        halo = QColor(color)
        halo.setAlphaF(0.14 + 0.18 * wave)
        halo_pad = 1.6 * (1.0 - wave)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(halo)
        painter.drawEllipse(QRectF(halo_pad, halo_pad, 16.0 - 2 * halo_pad, 16.0 - 2 * halo_pad))
        painter.setBrush(color)
        painter.drawEllipse(QRectF(4.0, 4.0, 8.0, 8.0))


class ProgressRing(QWidget):
    """A spinner driven by the shared ``frame_clock``; set ``value`` (0-100) for a determinate ring."""

    def __init__(self, size: int = 20, value=None, parent=None):
        super().__init__(parent)
        self._value = value
        self._angle = 0.0
        self._watched_win = None
        self.setFixedSize(size, size)
        self._ticker = _ClockTicker(self, self._step_angle)
        theme.changed.connect(self._on_theme_changed)
        self._sync()

    def value(self):
        return self._value

    def set_value(self, value) -> None:
        self._value = None if value is None else max(0, min(100, value))
        self._sync()
        self.update()

    def is_spinning(self) -> bool:
        return self._ticker.is_running()

    def _on_theme_changed(self) -> None:
        self._sync()
        self.update()

    def _watch_window(self, attach: bool) -> None:
        if attach:
            win = self.window()
            if win is not self._watched_win:
                self._watch_window(False)
                if win is not None and win is not self and shiboken6.isValid(win):
                    win.installEventFilter(self)
                    self._watched_win = win
        elif self._watched_win is not None:
            if shiboken6.isValid(self._watched_win):
                self._watched_win.removeEventFilter(self)
            self._watched_win = None

    def eventFilter(self, watched, event) -> bool:
        if watched is self._watched_win and event.type() in (
            QEvent.Type.WindowStateChange, QEvent.Type.ActivationChange
        ):
            self._sync()
        return super().eventFilter(watched, event)

    def _sync(self) -> None:
        if self._value is None and self.isVisible() and not should_skip_motion(self):
            win = self.window()
            if win is not None and shiboken6.isValid(win) and (win.isMinimized() or not win.isActiveWindow()):
                self._ticker.stop()
                return
            self._ticker.start()
        else:
            self._ticker.stop()

    def _step_angle(self, dt: float) -> bool:
        if self._value is not None or not self.isVisible() or theme.reduced_motion():
            return False
        win = self.window()
        if win is not None and shiboken6.isValid(win) and (win.isMinimized() or not win.isActiveWindow()):
            return False
        if should_skip_motion(self):
            return False
        self._angle = (self._angle + dt * 360.0) % 360.0
        self.update()
        return True

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._watch_window(True)
        self._sync()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._watch_window(False)
        self._ticker.stop()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width = max(2.0, self.width() / 9)
        rect = QRectF(width / 2, width / 2, self.width() - width, self.height() - width)
        painter.setPen(QPen(theme.color("border_strong"), width))
        painter.drawEllipse(rect)
        pen = QPen(theme.accent(), width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        if self._value is None:
            painter.drawArc(rect, int(-self._angle * 16), 100 * 16)
        else:
            painter.drawArc(rect, 90 * 16, int(-self._value * 3.6 * 16))


class Toast(QWidget):
    """A floating glass notification card supporting hover-pause and upward flick-to-dismiss."""

    WIDTH = 560
    drag_changed = Signal()

    def __init__(self, message: str, title: str = None, tone: str = "neutral", action: tuple = None, parent=None,
                 actions: list = None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.tone = _check_tone(tone)
        self.setFixedWidth(self.WIDTH)
        self._drag_y = 0.0
        self._dragging = False
        self._dismissing = False
        self._press_global_y = 0.0
        self._history = []
        self._drag_spring = Spring(
            0.0, SPRING_SNAPPY, on_update=self._on_drag_step, on_rest=self._on_drag_rest, owner=self
        )
        self._auto_timer: QTimer | None = None
        self._remaining_ms = 0
        self._timer_started_at = 0.0

        self._icon_label = QLabel(self)
        self._icon_label.setFixedSize(18, 18)
        self._refresh_icon()
        theme.changed.connect(self._refresh_icon)
        self.title_label = Label(title or "", "strong", self, word_wrap=True)
        self.title_label.setVisible(bool(title))
        self.message_label = Label(message, "secondary" if title else "body", self, word_wrap=True)
        self.close_button = Button(icon="x", variant="subtle", size="small")
        self.close_button.setToolTip(self.tr("Close"))
        self.close_button.setAccessibleName(self.tr("Close"))
        self.close_button.clicked.connect(self.close)

        text = QVBoxLayout()
        text.setSpacing(3)
        text.setContentsMargins(0, 0, 0, 0)
        text.addWidget(self.title_label)
        text.addWidget(self.message_label)
        self.action_button = None
        if action is not None:
            action_text, callback = action
            self.action_button = Button(action_text, size="small")
            self.action_button.clicked.connect(callback)
            text.addSpacing(6)
            text.addWidget(self.action_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.action_buttons = []
        if actions:
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)
            for item in actions:
                action_text, callback, variant = (tuple(item) + ("secondary",))[:3]
                button = Button(action_text, variant=variant, size="small")
                button.clicked.connect(lambda _checked=False, callback=callback: self._run_action(callback))
                self.action_buttons.append(button)
                row.addWidget(button)
            row.addStretch(1)
            text.addSpacing(6)
            text.addLayout(row)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 8, 12)
        layout.setSpacing(12)
        layout.addWidget(self._icon_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(text, 1)
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignTop)

    def _refresh_icon(self) -> None:
        if shiboken6.isValid(self._icon_label):
            self._icon_label.setPixmap(
                kit_icon(_TONE_ICON[self.tone], _TONE_COLOR[self.tone], 2).pixmap(
                    QSize(18, 18), self.devicePixelRatioF()
                )
            )

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.DevicePixelRatioChange:
            self._refresh_icon()

    def start_auto_close(self, duration_ms: int) -> None:
        if self._auto_timer is not None:
            self._auto_timer.stop()
            self._auto_timer.deleteLater()
            self._auto_timer = None
        if duration_ms <= 0:
            return
        self._remaining_ms = int(duration_ms)
        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.timeout.connect(self.close)
        self._timer_started_at = time.monotonic()
        self._auto_timer.start(self._remaining_ms)

    def _on_drag_step(self, value: float) -> None:
        self._drag_y = float(value)
        self.drag_changed.emit()

    def _on_drag_rest(self) -> None:
        if self._dismissing:
            self._dismissing = False
            self.close()

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        if self._auto_timer is not None and self._auto_timer.isActive():
            elapsed = int((time.monotonic() - self._timer_started_at) * 1000)
            self._remaining_ms = max(600, self._remaining_ms - elapsed)
            self._auto_timer.stop()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        if self._auto_timer is not None and self._remaining_ms > 0 and not self._dragging and not self._dismissing:
            self._timer_started_at = time.monotonic()
            self._auto_timer.start(self._remaining_ms)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self._dismissing = False
            self._drag_spring.stop()
            self._press_global_y = event.globalPosition().y() - self._drag_y
            self._history = [(time.perf_counter(), self._drag_y)]
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            dy = event.globalPosition().y() - self._press_global_y
            if not self._dragging and abs(dy - self._drag_y) >= 4.0:
                self._dragging = True
            if self._dragging:
                # Upward moves 1:1; downward resists with Apple rubber-band
                self._drag_y = dy if dy <= 0 else rubberband(dy, 22.0, 0.45)
                now = time.perf_counter()
                self._history.append((now, self._drag_y))
                if len(self._history) > 6:
                    self._history.pop(0)
                self.drag_changed.emit()
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            self._dragging = False
            vy = 0.0
            if len(self._history) >= 2:
                t0, y0 = self._history[0]
                t1, y1 = self._history[-1]
                vy = (y1 - y0) / max(1e-3, t1 - t0)
            projected = project_momentum(self._drag_y, vy, 0.994)
            self._drag_spring.snap(self._drag_y, notify=False)
            if projected < -26.0 or self._drag_y < -28.0:
                self._dismissing = True
                if self._auto_timer is not None:
                    self._auto_timer.stop()
                target_y = -float(max(64, self.height() + 36))
                self._drag_spring.set_spec(SPRING_SNAPPY)
                self._drag_spring.set_target(target_y, velocity=min(vy, -120.0))
                if not self._drag_spring.is_running() and self._dismissing:
                    self._dismissing = False
                    self.close()
            else:
                self._drag_spring.set_spec(SPRING_SNAPPY)
                self._drag_spring.set_target(0.0, velocity=vy)
                if (
                    self._auto_timer is not None
                    and self._remaining_ms > 0
                    and not self.underMouse()
                ):
                    self._timer_started_at = time.monotonic()
                    self._auto_timer.start(self._remaining_ms)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _run_action(self, callback) -> None:
        try:
            if callback is not None:
                callback()
        finally:
            self.close()


class _ToastHost(QObject):
    """Stacks toasts down from a window's top center with fluid spring re-stacking."""

    SPACING = 8
    MARGIN = 16
    ANCHOR_GAP = 6

    def __init__(self, window: QWidget):
        super().__init__(window)
        self.window = window
        self.toasts: list[Toast] = []
        self._springs: dict[Toast, Spring] = {}
        self._shadows: dict[Toast, _FloatingShadow] = {}
        self.anchor = None
        self.anchor_gap = self.ANCHOR_GAP
        self.top_margin = self.MARGIN
        window.installEventFilter(self)

    def add(self, toast: Toast, duration: int) -> None:
        toast.setParent(self.window)
        theme.install(toast)
        shadow = _FloatingShadow(toast, radius=12.0)
        self._shadows[toast] = shadow
        toast.destroyed.connect(lambda *_: self._forget(toast))
        toast.drag_changed.connect(lambda t=toast: self._sync_toast_pos(t))
        toast.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.toasts.append(toast)
        self._fit(toast)
        toast.show()
        toast.raise_()
        shadow.stackUnder(toast)
        self.layout(new_toast=toast)
        if duration > 0:
            toast.start_auto_close(duration)

    def _forget(self, toast) -> None:
        sp = self._springs.pop(toast, None)
        if sp is not None:
            sp.stop()
        sh = self._shadows.pop(toast, None)
        if sh is not None and shiboken6.isValid(sh):
            sh.hide()
            sh.deleteLater()
        if not shiboken6.isValid(self.window):
            return
        if toast in self.toasts:
            self.toasts.remove(toast)
            self.layout()

    def _fit(self, toast: Toast) -> None:
        width = max(240, min(Toast.WIDTH, self.window.width() - 2 * self.MARGIN))
        toast.setFixedWidth(width)
        toast.resize(width, toast.layout().totalHeightForWidth(width))

    def _top(self) -> int:
        anchor = self.anchor
        if anchor is not None and shiboken6.isValid(anchor) and anchor.isVisible():
            return anchor.mapTo(self.window, anchor.rect().bottomLeft()).y() + 1 + self.anchor_gap
        return self.top_margin

    def _sync_toast_pos(self, toast: Toast) -> None:
        if not shiboken6.isValid(toast) or not shiboken6.isValid(self.window):
            return
        sp = self._springs.get(toast)
        base_y = sp.value if sp is not None else float(toast.y())
        x = (self.window.width() - toast.width()) // 2
        toast.move(x, round(base_y + toast._drag_y))
        sh = self._shadows.get(toast)
        if sh is not None and shiboken6.isValid(sh):
            sh.sync(1.0)

    def layout(self, *, new_toast: Toast = None) -> None:
        self.toasts = [toast for toast in self.toasts if shiboken6.isValid(toast) and toast.isVisible()]
        y = self._top()
        for toast in self.toasts:
            sp = self._springs.get(toast)
            if sp is None:
                start_y = float(y - 16) if toast is new_toast else float(y)
                sp = Spring(
                    start_y,
                    SPRING_SNAPPY if toast is new_toast else SPRING_FLUID,
                    on_update=lambda _val, t=toast: self._sync_toast_pos(t),
                    owner=toast,
                )
                self._springs[toast] = sp
                self._sync_toast_pos(toast)
            else:
                sp.set_spec(SPRING_FLUID)
            sp.set_target(float(y))
            self._sync_toast_pos(toast)
            y += toast.height() + self.SPACING

    def eventFilter(self, watched, event) -> bool:
        if watched is self.window and event.type() == QEvent.Type.Resize:
            for toast in self.toasts:
                self._fit(toast)
            self.layout()
        return False


def toast_host(widget: QWidget) -> _ToastHost:
    window = widget.window()
    host = window.findChild(_ToastHost, options=Qt.FindChildOption.FindDirectChildrenOnly)
    return host or _ToastHost(window)


def show_toast(parent: QWidget, message: str, title: str = None, tone: str = "neutral",
               duration: int = 4000, action: tuple = None, actions: list = None) -> Toast:
    """Show a toast in ``parent``'s window."""
    toast = Toast(message, title, tone, action, actions=actions)
    toast_host(parent).add(toast, duration)
    return toast


def set_toast_anchor(widget: QWidget, anchor: QWidget, *, gap: int = 6) -> None:
    """Show toasts below ``anchor`` with the requested gap in logical pixels."""
    host = toast_host(widget)
    host.anchor = anchor
    host.anchor_gap = max(0, int(gap))
    host.layout()


def set_toast_top_margin(widget: QWidget, margin: int) -> None:
    """Position toasts directly below the window's top edge."""
    host = toast_host(widget)
    host.anchor = None
    host.top_margin = max(0, int(margin))
    host.layout()
