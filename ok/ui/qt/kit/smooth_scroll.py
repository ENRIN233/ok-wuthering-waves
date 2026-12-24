"""Adaptive wall-clock smooth wheel scrolling for QAbstractScrollArea.

Ported from PyQt-Fluent-Widgets' AdaptiveSmoothScrollEngine concept to pure
PySide6 without modifying scrollbar subclasses or touch gesture filters.
Precision touchpad pixelDelta events and out-of-bounds nested wheel events pass
straight through to Qt.
"""

from collections import deque
import time

import shiboken6
from PySide6.QtCore import QElapsedTimer, QEvent, QObject, QTimer, Qt
from PySide6.QtWidgets import QAbstractScrollArea, QApplication


class SmoothScrollFilter(QObject):
    """Interpolates discrete mouse-wheel notches smoothly on a scroll area's bar."""

    def __init__(self, area: QAbstractScrollArea, *, duration_ms: int = 220, min_duration_ms: int = 110,
                 fps: int = None):
        super().__init__(area)
        self._area = area
        self._active = True
        self._duration_ms = duration_ms
        self._min_duration_ms = min_duration_ms
        self._fixed_fps = fps
        self._queue = deque()  # [remaining_px, remaining_ms]
        self._stamps = deque()
        self._remainder = 0.0
        self._last_bar_val = None
        self._elapsed = QElapsedTimer()
        self._timer = QTimer(area)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._sync_timer_interval()
        self._timer.timeout.connect(self._step)

        bar = area.verticalScrollBar()
        bar.sliderPressed.connect(self.stop)
        area.destroyed.connect(self._deactivate)
        area.viewport().installEventFilter(self)

    def _sync_timer_interval(self) -> None:
        if self._fixed_fps is not None:
            interval = max(8, round(1000 / max(1, self._fixed_fps)))
        else:
            screen = self._area.screen() if shiboken6.isValid(self._area) else None
            rate = screen.refreshRate() if screen is not None else 0.0
            if not rate or rate <= 0.0:
                rate = 60.0
            target_fps = max(60.0, min(120.0, rate))
            interval = max(8, min(16, round(1000.0 / target_fps)))
        if self._timer.interval() != interval:
            self._timer.setInterval(interval)

    def _deactivate(self) -> None:
        self._active = False
        self._queue.clear()
        if shiboken6.isValid(self._timer):
            self._timer.stop()

    def stop(self) -> None:
        self._queue.clear()
        self._remainder = 0.0
        self._last_bar_val = None
        if shiboken6.isValid(self._timer):
            self._timer.stop()

    def eventFilter(self, watched, event) -> bool:
        if event.type() != QEvent.Type.Wheel or not self._active or not shiboken6.isValid(self._area):
            return False
        viewport = self._area.viewport()
        if not shiboken6.isValid(viewport) or watched is not viewport:
            return False

        # Keep native precision touchpad & trackpad pixel-level scrolling intact.
        if event.source() != Qt.MouseEventSource.MouseEventNotSynthesized or not event.pixelDelta().isNull():
            return False

        delta = event.angleDelta().y()
        if delta == 0 or abs(delta) % 120 != 0:
            return False

        bar = self._area.verticalScrollBar()
        if bar.maximum() <= bar.minimum():
            return False

        # Bubble wheel events to parent scroll areas once cleanly at the limit.
        if not self._queue and ((delta > 0 and bar.value() <= bar.minimum())
                                or (delta < 0 and bar.value() >= bar.maximum())):
            return False

        now_ms = time.monotonic() * 1000.0
        self._stamps.append(now_ms)
        while self._stamps and now_ms - self._stamps[0] > 420.0:
            self._stamps.popleft()

        accel = min(len(self._stamps) / 10.0, 1.0)
        lines = max(1, QApplication.wheelScrollLines())
        notch_px = max(bar.singleStep() * lines, 60)
        scroll_px = -(delta / 120.0) * notch_px * (1.0 + 0.85 * accel)

        pressure = min(len(self._queue) / 3.0, 1.0)
        effective_ms = max(float(self._min_duration_ms), self._duration_ms * (1.0 - 0.55 * pressure))

        if len(self._queue) >= 3:
            last = self._queue[-1]
            last[0] += scroll_px
            last[1] = max(last[1], effective_ms)
        else:
            self._queue.append([scroll_px, effective_ms])

        if not self._timer.isActive():
            self._sync_timer_interval()
            self._elapsed.start()
            self._remainder = 0.0
            self._last_bar_val = bar.value()
            self._timer.start()

        event.accept()
        return True

    def _step(self) -> None:
        if not self._active or not shiboken6.isValid(self._area) or not self._queue:
            self.stop()
            return

        bar = self._area.verticalScrollBar()
        if self._last_bar_val is not None and bar.value() != self._last_bar_val:
            # User or programmatic code moved the scrollbar externally; yield cleanly.
            self.stop()
            return

        dt = max(1.0, float(self._elapsed.restart()))
        step_px = 0.0
        for item in self._queue:
            rem_px, rem_ms = item
            if rem_ms <= 0.0:
                continue
            consume = min(dt, rem_ms)
            ratio = consume / rem_ms
            # Quadratic ease-out interpolation over remaining distance/time.
            sub = rem_px * (1.0 - (1.0 - ratio) ** 2)
            item[0] = rem_px - sub
            item[1] = rem_ms - consume
            step_px += sub

        while self._queue and self._queue[0][1] <= 0.0:
            self._queue.popleft()

        total = step_px + self._remainder
        whole = round(total)
        self._remainder = total - whole

        if whole != 0:
            target = max(bar.minimum(), min(bar.maximum(), bar.value() + whole))
            bar.setValue(target)
            self._last_bar_val = bar.value()
            if (whole < 0 and target <= bar.minimum()) or (whole > 0 and target >= bar.maximum()):
                self.stop()
                return

        if not self._queue:
            self.stop()


def install_smooth_scroll(area: QAbstractScrollArea, *, duration_ms: int = 220) -> SmoothScrollFilter:
    """Attach smooth mouse-wheel scrolling to ``area`` once (idempotent)."""
    existing = getattr(area, "_kit_smooth_scroll", None)
    if existing is not None:
        return existing
    filt = SmoothScrollFilter(area, duration_ms=duration_ms)
    area._kit_smooth_scroll = filt
    return filt
