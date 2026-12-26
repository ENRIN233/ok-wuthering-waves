import time

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QSizePolicy

from ok.ui.qt.kit.spring import (
    SPRING_MICRO,
    SPRING_MOMENTUM,
    SPRING_SNAPPY,
    Spring,
    project_momentum,
)
from ok.ui.qt.kit.surface import lerp_color
from ok.ui.qt.kit.theme import theme


class Switch(QAbstractButton):
    """Apple-style toggle with continuous track color, press thumb stretch, and 1:1 drag + flick."""

    WIDTH = 44
    HEIGHT = 24
    THUMB_REST = 16.0
    THUMB_STRETCH = 4.5
    PAD = 4.0

    def __init__(self, checked: bool = False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._position = 1.0 if checked else 0.0
        self._press = 0.0
        self._hover = 0.0
        self._dragging = False
        self._press_x = 0.0
        self._grab_pos = 0.0
        self._history = []  # [(timestamp, normalized_pos)]

        self._pos_spring = Spring(self._position, SPRING_SNAPPY, on_update=self._on_pos, owner=self)
        self._press_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_press, owner=self)
        self._hover_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_hover, owner=self)

        self.setChecked(checked)
        self.toggled.connect(self._animate_to_checked)
        theme.changed.connect(self.update)

    def sizeHint(self) -> QSize:
        return QSize(self.WIDTH, self.HEIGHT)

    def _on_pos(self, value: float) -> None:
        self._position = float(value)
        self.update()

    def _on_press(self, value: float) -> None:
        self._press = float(value)
        self.update()

    def _on_hover(self, value: float) -> None:
        self._hover = float(value)
        self.update()

    def _animate_to_checked(self, checked: bool) -> None:
        target = 1.0 if checked else 0.0
        if not self.isVisible():
            self._pos_spring.snap(target)
            return
        self._pos_spring.set_spec(SPRING_SNAPPY)
        self._pos_spring.set_target(target)

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        if self.isEnabled():
            self._hover_spring.set_target(1.0)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._hover_spring.set_target(0.0)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._dragging = False
            self._press_x = event.position().x()
            self._grab_pos = self._position
            self._history = [(time.perf_counter(), self._position)]
            self._press_spring.set_target(1.0)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if (event.buttons() & Qt.MouseButton.LeftButton) and self.isEnabled():
            dx = event.position().x() - self._press_x
            if not self._dragging and abs(dx) >= 3.5:
                self._dragging = True
            if self._dragging:
                travel = max(1.0, self.WIDTH - 2 * self.PAD - self.THUMB_REST)
                norm = max(0.0, min(1.0, self._grab_pos + dx / travel))
                now = time.perf_counter()
                self._history.append((now, norm))
                if len(self._history) > 6:
                    self._history.pop(0)
                self._pos_spring.snap(norm)
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_spring.set_target(0.0)
            if self._dragging and self.isEnabled():
                self._dragging = False
                vel = 0.0
                if len(self._history) >= 2:
                    t0, p0 = self._history[0]
                    t1, p1 = self._history[-1]
                    dt = max(1e-3, t1 - t0)
                    vel = (p1 - p0) / dt
                # Project resting endpoint from release velocity (Apple §6)
                projected = project_momentum(self._position, vel * 120.0, 0.992)
                want_checked = projected >= 0.5
                self.setDown(False)
                if want_checked != self.isChecked():
                    # Signal drives _animate_to_checked; override with momentum velocity after
                    self.setChecked(want_checked)
                target = 1.0 if want_checked else 0.0
                self._pos_spring.set_spec(SPRING_MOMENTUM if abs(vel) > 1.2 else SPRING_SNAPPY)
                self._pos_spring.set_target(target, velocity=vel)
                event.accept()
                return
        super().mouseReleaseEvent(event)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = QRectF(0.5, 0.5, self.WIDTH - 1.0, self.HEIGHT - 1.0)
        radius = track.height() / 2.0
        enabled = self.isEnabled()

        # Sync if setChecked() was called while signals were blocked
        if not self._pos_spring.is_running() and not self._dragging:
            self._position = 1.0 if self.isChecked() else 0.0

        p = max(0.0, min(1.0, self._position))

        off_fill = theme.color("control_hover" if self._hover > 0.3 and enabled else "control")
        off_border = theme.color("switch_off" if enabled else "border")
        on_fill = theme.accent()
        if not enabled:
            on_fill.setAlphaF(0.42)
            off_fill.setAlphaF(0.55)

        track_fill = lerp_color(off_fill, on_fill, p)
        track_border = lerp_color(off_border, on_fill, p)

        painter.setPen(QPen(track_border, 1.0))
        painter.setBrush(track_fill)
        painter.drawRoundedRect(track, radius, radius)

        # Capsule thumb stretches toward the opposite side while held (Apple press anticipation)
        stretch = self.THUMB_STRETCH * self._press
        knob_w = self.THUMB_REST + stretch
        knob_h = self.THUMB_REST
        travel = self.WIDTH - 2 * self.PAD - knob_w
        x = self.PAD + travel * p
        y = (self.HEIGHT - knob_h) / 2.0
        knob_rect = QRectF(x, y, knob_w, knob_h)

        if enabled:
            # Soft contact shadow beneath the thumb
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, 46))
            painter.drawRoundedRect(knob_rect.translated(QPointF(0.0, 1.0)), knob_h / 2.0, knob_h / 2.0)

        off_knob = theme.color("text" if theme.is_dark() else "surface")
        on_knob = theme.color("on_accent")
        knob_color = lerp_color(off_knob, on_knob, p)
        if not enabled:
            knob_color = theme.color("text_disabled")
            knob_color.setAlphaF(0.65)

        painter.setPen(QPen(QColor(0, 0, 0, 22), 0.6) if enabled and not theme.is_dark() else Qt.PenStyle.NoPen)
        painter.setBrush(knob_color)
        painter.drawRoundedRect(knob_rect, knob_h / 2.0, knob_h / 2.0)

        if self.hasFocus() and self.focusPolicy() != Qt.FocusPolicy.NoFocus and self._keyboard_focus:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(theme.accent(), 1.5))
            painter.drawRoundedRect(track.adjusted(-0.5, -0.5, 0.5, 0.5), radius, radius)

    _keyboard_focus = False

    def focusInEvent(self, event) -> None:
        self._keyboard_focus = event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(event)

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)
