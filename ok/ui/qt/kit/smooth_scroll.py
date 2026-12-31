"""Adaptive wall-clock smooth scrolling, rubber-band overscroll, and programmatic glide.

Combines display-rate ``PreciseTimer`` wheel interpolation with Apple-style
progressive rubber-band resistance at top/bottom limits and interruptible
``scroll_to_smooth()`` navigation, plus an automatic scroll-edge glass hairline.
"""

from __future__ import annotations

from collections import deque
import math
import time

import shiboken6
from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtWidgets import QAbstractScrollArea, QApplication, QScrollArea

from ok.ui.qt.kit.spring import SPRING_FLUID, SPRING_SNAPPY, Spring, frame_clock, rubberband, should_skip_motion
from ok.ui.qt.kit.surface import install_scroll_edge

MAX_RUBBER_OVERSHOOT = 96.0


def _has_scrollable_ancestor(area: QAbstractScrollArea, delta: int) -> bool:
    parent = area.parentWidget()
    while parent is not None:
        if isinstance(parent, QAbstractScrollArea):
            pbar = parent.verticalScrollBar()
            if pbar.maximum() > pbar.minimum():
                if (delta > 0 and pbar.value() > pbar.minimum()) or (delta < 0 and pbar.value() < pbar.maximum()):
                    return True
        parent = parent.parentWidget()
    return False


class SmoothScrollFilter(QObject):
    """Interpolates discrete mouse-wheel notches with rubber-band edge resistance."""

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
        self._overshoot_raw = 0.0
        self._rubber_px = 0
        self._owner = area
        self._running = False
        self._accumulator_ms = 0.0

        self._rubber_spring = Spring(
            0.0, SPRING_SNAPPY, on_update=self._apply_rubber, on_rest=self._on_rubber_rest, owner=area
        )
        self._glide_spring = Spring(0.0, SPRING_FLUID, on_update=self._on_glide_step, owner=area)
        self._setting_bar = False

        bar = area.verticalScrollBar()
        bar.sliderPressed.connect(self.stop)
        area.destroyed.connect(self._deactivate)
        area.viewport().installEventFilter(self)
        install_scroll_edge(area)

    def _deactivate(self) -> None:
        self._active = False
        self._queue.clear()
        self._rubber_spring.stop()
        self._glide_spring.stop()
        self._running = False
        frame_clock.remove(self)

    def stop(self) -> None:
        self._queue.clear()
        self._remainder = 0.0
        self._last_bar_val = None
        self._accumulator_ms = 0.0
        self._glide_spring.stop()
        if self._rubber_px != 0:
            self._overshoot_raw = 0.0
            self._rubber_spring.snap(0.0)
        if self._running:
            self._running = False
            frame_clock.remove(self)

    def scroll_to(self, target_value: int, *, animate: bool = True) -> None:
        """Smoothly glide the vertical scrollbar to ``target_value`` on a fluid spring."""
        if not self._active or not shiboken6.isValid(self._area):
            return
        bar = self._area.verticalScrollBar()
        clamped = max(bar.minimum(), min(bar.maximum(), int(target_value)))
        self._queue.clear()
        self._remainder = 0.0
        if self._running:
            self._running = False
            frame_clock.remove(self)
        if not animate or should_skip_motion(self._area) or abs(clamped - bar.value()) <= 1:
            self._glide_spring.stop()
            bar.setValue(clamped)
            return
        if not self._glide_spring.is_running():
            self._glide_spring.snap(float(bar.value()), notify=False)
        self._last_bar_val = bar.value()
        self._glide_spring.set_target(float(clamped))

    def _on_glide_step(self, val: float) -> None:
        if not self._active or not shiboken6.isValid(self._area):
            self._glide_spring.stop()
            return
        bar = self._area.verticalScrollBar()
        if self._last_bar_val is not None and bar.value() != self._last_bar_val:
            # User intervened mid-glide
            self._glide_spring.stop()
            self._last_bar_val = None
            return
        target = max(bar.minimum(), min(bar.maximum(), round(val)))
        self._setting_bar = True
        try:
            bar.setValue(target)
        finally:
            self._setting_bar = False
        self._last_bar_val = bar.value()

    def _can_rubberband(self) -> bool:
        return (
            isinstance(self._area, QScrollArea)
            and self._area.widget() is not None
            and not should_skip_motion(self._area)
        )

    def _on_rubber_rest(self) -> None:
        self._overshoot_raw = 0.0

    def _push_overscroll(self, px: float) -> None:
        if not self._can_rubberband() or px == 0.0:
            return
        cur_val = self._rubber_spring.value
        cur_vel = self._rubber_spring.velocity
        # Flip direction resets accumulated overshoot immediately
        if self._overshoot_raw * px < 0 or cur_val * px < 0:
            self._overshoot_raw = 0.0
            cur_val = 0.0
        elif not self._rubber_spring.is_running() and abs(cur_val) < 0.5:
            self._overshoot_raw = 0.0
        elif self._overshoot_raw != 0.0 and cur_vel * px < 0:
            # Decay accumulated overshoot while rebounding inward so later notches blend from live offset
            prev_disp = rubberband(self._overshoot_raw, 26.0, 0.52)
            if abs(prev_disp) > 1e-3:
                decay = max(0.0, min(1.0, abs(cur_val) / abs(prev_disp)))
                self._overshoot_raw *= decay
        self._overshoot_raw = max(-MAX_RUBBER_OVERSHOOT, min(MAX_RUBBER_OVERSHOOT, self._overshoot_raw + px * 0.45))
        disp = rubberband(self._overshoot_raw, 26.0, 0.52)
        omega = 2.0 * math.pi / max(0.02, self._rubber_spring.spec.response)
        target_vel = disp * math.e * omega
        sign = 1.0 if px > 0.0 else -1.0
        if cur_vel * px > 0:
            blended_vel = cur_vel * 0.35 + target_vel * 0.65
            next_vel = sign * max(abs(cur_vel), abs(blended_vel))
        else:
            next_vel = cur_vel * 0.25 + target_vel
        max_vel = rubberband(MAX_RUBBER_OVERSHOOT, 26.0, 0.52) * math.e * omega * 1.15
        next_vel = max(-max_vel, min(max_vel, next_vel))
        self._rubber_spring.set_target(0.0, velocity=next_vel)

    def _apply_rubber(self, offset: float) -> None:
        if not isinstance(self._area, QScrollArea) or not shiboken6.isValid(self._area):
            return
        content = self._area.widget()
        if content is None or not shiboken6.isValid(content):
            return
        bar = self._area.verticalScrollBar()
        px = round(offset)
        self._rubber_px = px
        base_y = -bar.value()
        content.move(QPoint(content.x(), base_y - px))

    def eventFilter(self, watched, event) -> bool:
        etype = event.type()
        if etype == QEvent.Type.Resize and self._rubber_px != 0:
            self._overshoot_raw = 0.0
            self._rubber_spring.snap(0.0)
            return False
        if etype != QEvent.Type.Wheel or not self._active or not shiboken6.isValid(self._area):
            return False
        viewport = self._area.viewport()
        if not shiboken6.isValid(viewport) or watched is not viewport:
            return False

        # Respect reduced motion and background automation governor immediately.
        if should_skip_motion(self._area):
            if self._queue:
                self.stop()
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

        self._glide_spring.stop()

        at_top = delta > 0 and bar.value() <= bar.minimum()
        at_bottom = delta < 0 and bar.value() >= bar.maximum()
        if not self._queue and (at_top or at_bottom):
            if _has_scrollable_ancestor(self._area, delta):
                return False
            if self._can_rubberband():
                self._push_overscroll(-(delta / 120.0) * 32.0)
                event.accept()
                return True
            return False

        if self._rubber_px != 0:
            self._overshoot_raw = 0.0
            self._rubber_spring.snap(0.0)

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

        # Reversing wheel direction drops stale opposite-sign inertia so response is instant.
        if self._queue and self._queue[-1][0] * scroll_px < 0:
            self._queue.clear()
            self._remainder = 0.0

        if len(self._queue) >= 3:
            last = self._queue[-1]
            last[0] += scroll_px
            last[1] = max(last[1], effective_ms)
        else:
            self._queue.append([scroll_px, effective_ms])

        if not self._running:
            self._accumulator_ms = 0.0
            self._remainder = 0.0
            self._last_bar_val = bar.value()
            self._running = True
            frame_clock.add(self)

        event.accept()
        return True

    def _advance(self, dt_sec: float) -> bool:
        if not self._active or not shiboken6.isValid(self._area) or not self._queue:
            self.stop()
            return False

        bar = self._area.verticalScrollBar()
        if self._last_bar_val is not None and bar.value() != self._last_bar_val:
            self.stop()
            return False

        dt = max(1.0, float(dt_sec) * 1000.0)
        if self._fixed_fps is not None:
            min_dt = max(8.0, 1000.0 / max(1, self._fixed_fps))
            self._accumulator_ms += dt
            if self._accumulator_ms < min_dt:
                return True
            dt = self._accumulator_ms
            self._accumulator_ms = 0.0
        step_px = 0.0
        for item in self._queue:
            rem_px, rem_ms = item
            if rem_ms <= 0.0:
                continue
            consume = min(dt, rem_ms)
            ratio = consume / rem_ms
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
            raw_target = bar.value() + whole
            target = max(bar.minimum(), min(bar.maximum(), raw_target))
            bar.setValue(target)
            self._last_bar_val = bar.value()
            if (whole < 0 and target <= bar.minimum()) or (whole > 0 and target >= bar.maximum()):
                leftover = raw_target - target
                self._queue.clear()
                self._remainder = 0.0
                self._running = False
                if abs(leftover) > 2:
                    self._push_overscroll(float(leftover))
                return False

        if not self._queue:
            self._running = False
            self._remainder = 0.0
            self._last_bar_val = None
            return False
        return True


def install_smooth_scroll(area: QAbstractScrollArea, *, duration_ms: int = 220) -> SmoothScrollFilter:
    """Attach smooth mouse-wheel scrolling + scroll-edge hairline to ``area`` once (idempotent)."""
    existing = getattr(area, "_kit_smooth_scroll", None)
    if existing is not None:
        return existing
    filt = SmoothScrollFilter(area, duration_ms=duration_ms)
    area._kit_smooth_scroll = filt
    return filt


def scroll_to_smooth(area: QAbstractScrollArea, target_value: int, *, animate: bool = True) -> None:
    """Programmatically glide ``area``'s vertical scrollbar to ``target_value``."""
    filt = install_smooth_scroll(area)
    filt.scroll_to(target_value, animate=animate)
