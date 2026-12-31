"""Fluid, interruptible selection, page, and disclosure transitions for the kit.

Built on ``ok.ui.qt.kit.spring`` analytical springs so mid-flight interruptions
preserve live on-screen position and velocity with zero jumps and zero
``QGraphicsOpacityEffect`` offscreen buffers.
"""

from __future__ import annotations

from collections import OrderedDict
import time
import weakref

import shiboken6
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRegion
from PySide6.QtWidgets import QAbstractScrollArea, QFrame, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget

from ok.ui.qt.kit.spring import (
    SPRING_FLUID,
    SPRING_SNAPPY,
    RectSpring,
    Spring,
    SpringSpec,
    frame_clock,
    should_skip_motion,
)
from ok.ui.qt.kit.theme import theme

INDICATOR_DURATION = 160
PAGE_DURATION = 160
PAGE_FADE_DURATION = 260
PAGE_HEAVY_FADE_DURATION = 320
PAGE_DISTANCE = 14
QWIDGETSIZE_MAX = (1 << 24) - 1


def _ease_in_out_smooth(t: float) -> float:
    """Symmetric zero-bounce smoothstep curve so crossfades visibly ease in and out."""
    u = max(0.0, min(1.0, float(t)))
    return u * u * (3.0 - 2.0 * u)


_BLEND_BACKEND_LOADED = False
_CV2 = None
_NP = None


def _load_blend_backend():
    global _BLEND_BACKEND_LOADED, _CV2, _NP
    if not _BLEND_BACKEND_LOADED:
        _BLEND_BACKEND_LOADED = True
        try:
            import cv2
            import numpy as np
            if hasattr(cv2, "addWeighted"):
                _CV2 = cv2
                _NP = np
        except Exception:
            _CV2 = None
            _NP = None
    return _CV2, _NP


class _CrossfadeBlender:
    """SIMD RGB32 crossfade blender via OpenCV (3-4x faster than Qt DPR-scaled setOpacity).

    Retains owning ``QImage`` buffers alongside numpy views for the animation
    lifetime and frees all memory immediately on ``clear()``. Preserves the
    exact widget ``dpr`` on returned images so ``painter.drawImage(0, 0, img)``
    maps 1:1 in physical pixels across Windows High-DPI ``QBackingStore``
    (never call ``painter.resetTransform()`` on HiDPI widgets, which still
    applies the device DPR scale outside the world matrix).
    """

    def __init__(self):
        self._src_img: QImage | None = None
        self._dst_img: QImage | None = None
        self._out_img: QImage | None = None
        self._src_arr = None
        self._dst_arr = None
        self._out_arr = None
        self._dpr = 1.0
        self._last_key = -1
        self._ready = False

    def ready(self) -> bool:
        return self._ready

    def clear(self) -> None:
        self._ready = False
        self._last_key = -1
        self._src_arr = None
        self._dst_arr = None
        self._out_arr = None
        self._src_img = None
        self._dst_img = None
        self._out_img = None

    def prepare(self, from_pix: QPixmap | None, to_pix: QPixmap | None, dpr: float = 1.0) -> bool:
        self.clear()
        cv2, np = _load_blend_backend()
        if cv2 is None or np is None or from_pix is None or to_pix is None:
            return False
        if from_pix.isNull() or to_pix.isNull():
            return False
        src = from_pix.toImage().convertToFormat(QImage.Format.Format_RGB32)
        dst = to_pix.toImage().convertToFormat(QImage.Format.Format_RGB32)
        w, h = src.width(), src.height()
        if w <= 0 or h <= 0 or dst.width() != w or dst.height() != h:
            return False
        stride = w * 4
        if src.bytesPerLine() != stride or dst.bytesPerLine() != stride:
            return False
        out = QImage(w, h, QImage.Format.Format_RGB32)
        if out.isNull() or out.bytesPerLine() != stride:
            return False
        eff_dpr = max(1.0, float(dpr or from_pix.devicePixelRatioF() or 1.0))
        src.setDevicePixelRatio(eff_dpr)
        dst.setDevicePixelRatio(eff_dpr)
        out.setDevicePixelRatio(eff_dpr)
        self._src_img = src
        self._dst_img = dst
        self._out_img = out
        self._src_arr = np.frombuffer(src.constBits(), dtype=np.uint8).reshape(h, w, 4)
        self._dst_arr = np.frombuffer(dst.constBits(), dtype=np.uint8).reshape(h, w, 4)
        self._out_arr = np.frombuffer(out.bits(), dtype=np.uint8).reshape(h, w, 4)
        self._dpr = eff_dpr
        self._last_key = -1
        self._ready = True
        return True

    def render(self, progress: float) -> QImage | None:
        if not self._ready:
            return None
        p = max(0.0, min(1.0, float(progress)))
        key = round(p * 255)
        if key <= 0:
            self._last_key = 0
            return self._src_img
        if key >= 255:
            self._last_key = 255
            return self._dst_img
        if key != self._last_key:
            cv2, _np = _load_blend_backend()
            if cv2 is None:
                return None
            cv2.addWeighted(self._src_arr, 1.0 - p, self._dst_arr, p, 0.0, dst=self._out_arr)
            self._last_key = key
        return self._out_img

    def capture_pixmap(self, progress: float) -> QPixmap | None:
        img = self.render(progress)
        if img is None or img.isNull():
            return None
        pix = QPixmap.fromImage(img.copy())
        pix.setDevicePixelRatio(self._dpr)
        return pix if not pix.isNull() else None


class _PageFadeDriver:
    """Elapsed-time fade driver on the shared ``frame_clock`` (zero bounce, zero idle CPU)."""

    def __init__(self, duration_ms: int, on_update, on_rest, owner: QWidget):
        self._duration = max(0.001, duration_ms / 1000.0)
        self._elapsed = 0.0
        self._start_val = 0.0
        self._target_val = 1.0
        self._on_update = on_update
        self._on_rest = on_rest
        self._owner = owner
        self._running = False

    def is_running(self) -> bool:
        return self._running

    def start(self, *, duration_ms: int | None = None) -> None:
        self.start_from(0.0, 1.0, duration_ms=duration_ms)

    def start_from(self, start_value: float, target_value: float = 1.0,
                   *, duration_ms: int | None = None) -> None:
        if duration_ms is not None:
            self._duration = max(0.001, duration_ms / 1000.0)
        self._start_val = max(0.0, min(1.0, float(start_value)))
        self._target_val = max(0.0, min(1.0, float(target_value)))
        self._elapsed = 0.0
        self._running = True
        frame_clock.add(self)

    def stop(self) -> None:
        if self._running:
            self._running = False
            frame_clock.remove(self)

    def _advance(self, dt: float) -> bool:
        if not self._running:
            return False
        if not shiboken6.isValid(self._owner) or should_skip_motion(self._owner):
            self.stop()
            if shiboken6.isValid(self._owner) and self._on_rest is not None:
                self._on_rest()
            return False
        self._elapsed += max(0.0, dt)
        t = min(1.0, self._elapsed / self._duration)
        eased = _ease_in_out_smooth(t)
        value = self._start_val + (self._target_val - self._start_val) * eased
        if self._on_update is not None:
            self._on_update(value)
        if t >= 1.0:
            self.stop()
            if self._on_rest is not None:
                self._on_rest()
            return False
        return True


def _spec_for_duration(duration_ms: int, default: SpringSpec = SPRING_FLUID) -> SpringSpec:
    if duration_ms <= 0:
        return SpringSpec(damping=1.0, response=0.02)
    response = max(0.12, min(0.45, duration_ms * 0.0017))
    return SpringSpec(damping=default.damping, response=response,
                      epsilon=default.epsilon, velocity_epsilon=default.velocity_epsilon)


_INDICATOR_SYNC_EVENTS = (
    QEvent.Type.Move,
    QEvent.Type.Resize,
    QEvent.Type.Show,
    QEvent.Type.Hide,
    QEvent.Type.LayoutRequest,
    QEvent.Type.ParentChange,
)


class _IndicatorSyncFilter(QObject):
    """Forwards geometry/layout events from host, item, and ancestors to ``SlidingIndicator``."""

    def __init__(self, indicator: "SlidingIndicator", host: QWidget):
        super().__init__(host)
        self._indicator_ref = weakref.ref(indicator)

    def eventFilter(self, watched, event) -> bool:
        etype = event.type()
        if etype in _INDICATOR_SYNC_EVENTS:
            indicator = self._indicator_ref()
            if indicator is not None:
                if etype == QEvent.Type.ParentChange:
                    indicator._sync_watches()
                indicator._sync_target()
        return False


class SlidingIndicator:
    """Tracks the selected item of ``host`` with a velocity-continuous 2D spring.

    Interrupting a selection mid-flight redirects the indicator smoothly from
    its current rect and velocity, adding a subtle directional velocity stretch
    along the axis of motion. Geometry tracking runs in event filters so
    ``rect()`` stays strictly read-only during ``paintEvent``.
    """

    def __init__(self, host: QWidget, rect_for, duration: int = INDICATOR_DURATION):
        self._host = host
        self._rect_for = rect_for
        self._item = None
        self._duration = duration
        self._last_painted: QRectF | None = None
        self._watched: list[QObject] = []
        self._sync_filter = _IndicatorSyncFilter(self, host)
        self._spring = RectSpring(
            _spec_for_duration(duration),
            on_update=self._on_spring_step,
            on_rest=self._on_spring_rest,
            owner=host,
        )

    def item(self):
        return self._item

    def _sync_watches(self) -> None:
        if not shiboken6.isValid(self._sync_filter):
            return
        old = self._watched
        self._watched = []
        for obj in old:
            try:
                if shiboken6.isValid(obj):
                    obj.removeEventFilter(self._sync_filter)
            except RuntimeError:
                pass
        item = self._item
        if item is None or not shiboken6.isValid(self._host):
            return
        targets: list[QObject] = []
        cur = item
        while cur is not None and shiboken6.isValid(cur):
            targets.append(cur)
            if cur is self._host:
                break
            cur = cur.parentWidget()
        if self._host not in targets:
            targets.append(self._host)
        for obj in targets:
            try:
                obj.installEventFilter(self._sync_filter)
                self._watched.append(obj)
            except RuntimeError:
                pass

    def _sync_target(self) -> None:
        item = self._item
        if item is None or not shiboken6.isValid(self._host):
            return
        target = self._safe_target(item)
        if target is None:
            if self._spring.is_initialized():
                old_rect = self._last_painted or self._spring.rect()
                self._spring.clear()
                self._invalidate(old_rect, None)
            return
        if self._spring.is_running():
            cur_target = self._spring._targets
            if (abs(cur_target[0] - target.x()) > 1e-3
                    or abs(cur_target[1] - target.y()) > 1e-3
                    or abs(cur_target[2] - target.width()) > 1e-3
                    or abs(cur_target[3] - target.height()) > 1e-3):
                self._spring.set_target(target, animate=True)
            return
        current = self._spring.rect()
        if (current is None
                or abs(current.x() - target.x()) > 1e-3
                or abs(current.y() - target.y()) > 1e-3
                or abs(current.width() - target.width()) > 1e-3
                or abs(current.height() - target.height()) > 1e-3):
            self._spring.snap(target)
            self._invalidate(self._last_painted or current, target)

    def set_item(self, item, animate: bool = True) -> None:
        """Move the indicator to ``item``; ``None`` hides it."""
        if item is self._item:
            return
        prev_rect = self.rect()
        self._item = item
        self._sync_watches()
        if item is None:
            self._spring.clear()
            self._invalidate(prev_rect, None)
            return

        target = self._safe_target(item)
        if target is None:
            self._spring.clear()
            self._invalidate(prev_rect, None)
            return

        can_animate = (
            animate
            and self._duration > 0
            and prev_rect is not None
            and self._host.isVisible()
            and not should_skip_motion(self._host)
        )
        if can_animate:
            if not self._spring.is_initialized():
                self._spring.snap(prev_rect)
            self._spring.set_target(target, animate=True)
        else:
            self._spring.snap(target)
        self._invalidate(prev_rect, self.rect())

    def _safe_target(self, item, *, clear_on_error: bool = True) -> QRectF | None:
        try:
            if not shiboken6.isValid(item) or not item.isVisibleTo(self._host):
                return None
            raw = self._rect_for(item)
        except RuntimeError:
            if clear_on_error:
                self._item = None
                self._sync_watches()
            return None
        return QRectF(raw) if raw is not None else None

    def rect(self) -> QRectF | None:
        """The indicator's current rect in host coordinates (read-only, with velocity stretch), or ``None``."""
        item = self._item
        if item is None:
            return None
        target = self._safe_target(item, clear_on_error=False)
        if target is None:
            return None
        if not self._spring.is_running():
            return target
        current = self._spring.rect()
        if current is None:
            return target
        vel = self._spring.velocity()
        vx, vy = vel.x(), vel.y()
        sx = min(4.5, abs(vx) * 0.0032)
        sy = min(4.0, abs(vy) * 0.0030)
        if sx > 0.25 or sy > 0.25:
            left = current.left() - (sx * 0.35 if vx < 0 else 0.0)
            top = current.top() - (sy * 0.35 if vy < 0 else 0.0)
            current = QRectF(left, top, current.width() + sx, current.height() + sy)
        return current

    def is_animating(self) -> bool:
        return self._spring.is_running()

    def _invalidate(self, old_rect: QRectF | None, new_rect: QRectF | None) -> None:
        if not shiboken6.isValid(self._host):
            return
        dirty = QRectF()
        for r in (old_rect, new_rect, self._last_painted):
            if r is not None and not r.isEmpty():
                dirty = r if dirty.isEmpty() else dirty.united(r)
        self._last_painted = QRectF(new_rect) if new_rect is not None else None
        if dirty.isEmpty():
            self._host.update()
        else:
            self._host.update(dirty.adjusted(-8, -8, 8, 8).toAlignedRect())

    def _on_spring_step(self, current: QRectF | None) -> None:
        self._invalidate(self._last_painted, current)

    def _on_spring_rest(self) -> None:
        if not shiboken6.isValid(self._host):
            return
        target = self._spring.rect()
        if (target is not None and not target.isEmpty()) or (
            self._last_painted is not None and not self._last_painted.isEmpty()
        ):
            self._invalidate(self._last_painted, target)


def paint_rounded(widget: QWidget, rect: QRectF, radius: float, fill, border=None, *, specular: float = 0.0) -> None:
    painter = QPainter(widget)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    draw_rect = QRectF(rect)
    if border is not None:
        draw_rect = draw_rect.adjusted(0.5, 0.5, -0.5, -0.5)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(fill)
    painter.drawRoundedRect(draw_rect, radius, radius)
    if border is not None:
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(border)
        painter.drawRoundedRect(draw_rect, radius, radius)
    if specular > 0.004 and draw_rect.height() >= 8:
        spec_rect = draw_rect.adjusted(0.5, 0.5, -0.5, -0.5)
        grad = QLinearGradient(spec_rect.left(), spec_rect.top(),
                               spec_rect.left(), spec_rect.top() + spec_rect.height() * 0.55)
        grad.setColorAt(0.0, QColor(255, 255, 255, round(255 * min(1.0, specular))))
        grad.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(grad, 1.0))
        painter.drawRoundedRect(spec_rect, max(0.0, radius - 0.5), max(0.0, radius - 0.5))
    painter.end()


class _PageSlideOverlay(QWidget):
    """Mouse-transparent cached snapshot overlay for glitch-free crossfades and slides."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self._out_pixmap: QPixmap | None = None
        self._blender = _CrossfadeBlender()
        self._fade_progress = 1.0
        self._dx = 0
        self._dy = 0
        self._clip_radius = 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.hide()

    def set_snapshot(self, pixmap: QPixmap, rect: QRect, dx: int, dy: int, clip_radius: float = 0.0) -> None:
        self._blender.clear()
        self._out_pixmap = None
        self._fade_progress = 1.0
        self._pixmap = pixmap
        self._dx = dx
        self._dy = dy
        self._clip_radius = clip_radius
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        if self.geometry() != rect:
            self.setGeometry(rect)
        self.show()
        self.raise_()
        self.update()

    def set_crossfade(self, out_pixmap: QPixmap, in_pixmap: QPixmap, rect: QRect,
                      clip_radius: float = 0.0) -> None:
        self._out_pixmap = out_pixmap
        self._pixmap = in_pixmap
        self._fade_progress = 0.0
        self._dx = 0
        self._dy = 0
        self._clip_radius = clip_radius
        dpr = max(1.0, float(in_pixmap.devicePixelRatioF() or self.devicePixelRatioF() or 1.0))
        self._blender.prepare(out_pixmap, in_pixmap, dpr=dpr)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, clip_radius <= 0.0)
        if self.geometry() != rect:
            self.setGeometry(rect)
        self.show()
        self.raise_()
        self.update()

    def set_offset(self, dx: int, dy: int) -> None:
        if dx == self._dx and dy == self._dy:
            return
        self._dx = dx
        self._dy = dy
        self.update()

    def set_fade_progress(self, progress: float) -> None:
        clamped = max(0.0, min(1.0, float(progress)))
        if abs(clamped - self._fade_progress) < 0.002 and clamped not in (0.0, 1.0):
            return
        self._fade_progress = clamped
        self.update()

    def capture_current(self, size: QSize) -> QPixmap | None:
        """Composite the currently visible overlay frame into one opaque snapshot for mid-flight interrupts."""
        if self._pixmap is None or self._pixmap.isNull() or size.width() <= 0 or size.height() <= 0:
            return None
        if self._blender.ready() and self._out_pixmap is not None:
            pix = self._blender.capture_pixmap(self._fade_progress)
            if pix is not None:
                return pix
        dpr = max(1.0, float(self.devicePixelRatioF()))
        pix = QPixmap(max(1, round(size.width() * dpr)), max(1, round(size.height() * dpr)))
        pix.setDevicePixelRatio(dpr)
        pix.fill(theme.color("window"))
        painter = QPainter(pix)
        if self._out_pixmap is not None and not self._out_pixmap.isNull():
            painter.drawPixmap(QPoint(0, 0), self._out_pixmap)
            painter.setOpacity(self._fade_progress)
        painter.drawPixmap(QPoint(self._dx, self._dy), self._pixmap)
        painter.end()
        return pix

    def clear_snapshot(self) -> None:
        self._blender.clear()
        self._pixmap = None
        self._out_pixmap = None
        self._fade_progress = 1.0
        self._dx = 0
        self._dy = 0
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self.hide()

    def paintEvent(self, _event) -> None:
        pix = self._pixmap
        if pix is None or pix.isNull():
            return
        painter = QPainter(self)
        if self._clip_radius > 0.0:
            r = self._clip_radius
            path = QPainterPath()
            path.addRoundedRect(QRectF(0.0, 0.0, self.width() + r * 2.0, self.height() + r * 2.0), r, r)
            painter.setClipPath(path)
        out_pix = self._out_pixmap
        if out_pix is not None and not out_pix.isNull():
            blended = self._blender.render(self._fade_progress)
            if blended is not None:
                painter.drawImage(0, 0, blended)
                return
            painter.drawPixmap(QPoint(0, 0), out_pix)
            painter.setOpacity(self._fade_progress)
            painter.drawPixmap(QPoint(0, 0), pix)
        else:
            painter.drawPixmap(QPoint(self._dx, self._dy), pix)


class _RegionCrossfadeOverlay(QWidget):
    """Reusable opaque SIMD smoothstep crossfade overlay for sub-region transitions.

    Always preserves ``eff_dpr`` (no ``resetTransform()``), frees all buffers at
    rest (0 MB idle), and supports continuous mid-flight interruption.
    """

    def __init__(self, host: QWidget, duration_ms: int = PAGE_FADE_DURATION, corner_radius: float = 0.0):
        super().__init__(host)
        self._host = host
        self._default_duration_ms = max(1, int(duration_ms))
        self._corner_radius = max(0.0, float(corner_radius))
        self._blender = _CrossfadeBlender()
        self._out_pix: QPixmap | None = None
        self._in_pix: QPixmap | None = None
        self._progress = 1.0
        self._fade = _PageFadeDriver(
            self._default_duration_ms,
            on_update=self._on_step,
            on_rest=self.clear,
            owner=self,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.hide()

    def is_animating(self) -> bool:
        return self._fade.is_running()

    def capture(self, rect: QRect | None = None, *, fill: QColor | None = None,
                reuse_midflight: bool = True) -> QPixmap | None:
        target_rect = QRect(rect) if rect is not None else self._host.rect()
        if target_rect.width() <= 0 or target_rect.height() <= 0:
            return None
        if reuse_midflight and self._fade.is_running() and self._blender.ready() and self.geometry() == target_rect:
            pix = self._blender.capture_pixmap(self._progress)
            if pix is not None:
                return pix
        dpr = max(1.0, float(self._host.devicePixelRatioF() or 1.0))
        pix = QPixmap(max(1, int(target_rect.width() * dpr + 0.5)),
                      max(1, int(target_rect.height() * dpr + 0.5)))
        pix.setDevicePixelRatio(dpr)
        pix.fill(fill if fill is not None else theme.color("window"))
        was_visible = not self.isHidden()
        if was_visible:
            self.hide()
        try:
            self._host.render(
                pix,
                QPoint(0, 0),
                QRegion(target_rect),
                QWidget.RenderFlag.DrawWindowBackground | QWidget.RenderFlag.DrawChildren,
            )
        finally:
            if was_visible:
                self.show()
                self.raise_()
        return pix if not pix.isNull() else None

    def start(self, out_pix: QPixmap | None, in_pix: QPixmap | None, rect: QRect | None = None,
              *, duration_ms: int | None = None) -> None:
        if out_pix is None or in_pix is None or out_pix.isNull() or in_pix.isNull():
            self.clear()
            return
        target_rect = QRect(rect) if rect is not None else self._host.rect()
        if target_rect.width() <= 0 or target_rect.height() <= 0:
            self.clear()
            return
        dpr = max(1.0, float(in_pix.devicePixelRatioF() or self.devicePixelRatioF() or 1.0))
        self._out_pix = out_pix
        self._in_pix = in_pix
        self._progress = 0.0
        self._blender.prepare(out_pix, in_pix, dpr=dpr)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, self._corner_radius <= 0.0)
        if self.geometry() != target_rect:
            self.setGeometry(target_rect)
        self.show()
        self.raise_()
        self._fade.start(duration_ms=duration_ms or self._default_duration_ms)
        self.update()

    def _on_step(self, value: float) -> None:
        self._progress = max(0.0, min(1.0, float(value)))
        self.update()

    def clear(self) -> None:
        self._fade.stop()
        self._blender.clear()
        self._out_pix = None
        self._in_pix = None
        self._progress = 1.0
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self.hide()

    def paintEvent(self, _event) -> None:
        if self._in_pix is None or self._in_pix.isNull():
            return
        painter = QPainter(self)
        if self._corner_radius > 0.0:
            r = self._corner_radius
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), r, r)
            painter.setClipPath(path)
        blended = self._blender.render(self._progress)
        if blended is not None:
            painter.drawImage(0, 0, blended)
            return
        if self._out_pix is not None and not self._out_pix.isNull():
            painter.drawPixmap(QPoint(0, 0), self._out_pix)
        painter.setOpacity(self._progress)
        painter.drawPixmap(QPoint(0, 0), self._in_pix)


def _snapshot_widget_transparent(page: QWidget, size: QSize, *, fill: QColor | None = None) -> QPixmap | None:
    """Capture ``page`` without leaking OS dark QPalette.Window (#1e1e1e) on transparent roots."""
    w, h = size.width(), size.height()
    if w <= 0 or h <= 0:
        return None
    dpr = max(1.0, float(page.devicePixelRatioF()))
    pix = QPixmap(max(1, round(w * dpr)), max(1, round(h * dpr)))
    pix.setDevicePixelRatio(dpr)
    pix.fill(fill if fill is not None else Qt.GlobalColor.transparent)
    has_own_bg = (
        isinstance(page, (QFrame, QAbstractScrollArea))
        or page.autoFillBackground()
        or page.testAttribute(Qt.WidgetAttribute.WA_StyledBackground)
    )
    flags = (
        QWidget.RenderFlag.DrawWindowBackground | QWidget.RenderFlag.DrawChildren
        if has_own_bg
        else QWidget.RenderFlag.DrawChildren
    )
    page.render(pix, QPoint(0, 0), QRegion(0, 0, w, h), flags)
    return pix if not pix.isNull() else None


class AnimatedStackedWidget(QStackedWidget):
    """A stacked widget whose incoming page glides into place on a critically damped spring.

    Renders a single transparent-safe ``QPixmap`` snapshot during the slide (exact
    same zero-black-flash path as ``CollapsiblePane``) while masking the live page
    so child trees pay zero repaint/reflow cost mid-flight and emit no spurious
    ``hideEvent``/``showEvent``. Redirects cleanly when interrupted mid-transition.
    """

    def __init__(self, orientation=Qt.Orientation.Vertical, distance: int = PAGE_DISTANCE,
                 duration: int = PAGE_DURATION, parent=None):
        super().__init__(parent)
        self._orientation = orientation
        self._distance = distance
        self._duration = duration
        self._page = None
        self._masked_page = None
        self._sign = 1
        self._base_pos = QPoint(0, 0)
        self._overlay = _PageSlideOverlay(self)
        self._spring = Spring(
            0.0,
            _spec_for_duration(duration),
            on_update=self._step_offset,
            on_rest=self._settle,
            owner=self,
        )
        self._fade = _PageFadeDriver(
            PAGE_FADE_DURATION,
            on_update=self._step_fade,
            on_rest=self._settle,
            owner=self,
        )
        # Opt-in LRU cache (page must set property("cache_snapshot", True) and maintain
        # property("snapshot_dirty", True) on mutations) so heavy tabs skip synchronous
        # 20-80ms re-renders on repeat switches while guaranteeing zero stale frames.
        self._page_snap_cache: OrderedDict[int, tuple] = OrderedDict()
        theme.changed.connect(self._clear_page_snap_cache)

    def _theme_sig(self) -> tuple:
        return (theme.is_dark(), theme.accent().rgb())

    def _clear_page_snap_cache(self) -> None:
        self._page_snap_cache.clear()

    def _store_page_snap(self, page: QWidget | None, pix: QPixmap | None,
                         size: QSize, render_ms: float, *, force: bool = False) -> None:
        if (page is None or pix is None or pix.isNull()
                or not page.property("cache_snapshot") or (not force and render_ms < 8.0)):
            return
        dpr = max(1.0, float(pix.devicePixelRatioF() or self.devicePixelRatioF() or 1.0))
        key = id(page)
        self._page_snap_cache[key] = (weakref.ref(page), pix, QSize(size), dpr, self._theme_sig())
        self._page_snap_cache.move_to_end(key)
        page.setProperty("snapshot_dirty", False)
        while len(self._page_snap_cache) > 2:
            self._page_snap_cache.popitem(last=False)

    def warm_page_snapshot(self, page: QWidget | None) -> bool:
        """Pre-render an opt-in heavy page snapshot during idle time so first switch hits cache."""
        if (page is None or not page.property("cache_snapshot")
                or page is self.currentWidget() or self.is_animating()
                or not self.isVisible() or should_skip_motion(self)):
            return False
        rect = self.contentsRect()
        if rect.width() <= 0 or rect.height() <= 0:
            return False
        if id(page) in self._page_snap_cache and not page.property("snapshot_dirty"):
            return False
        prep = getattr(page, "prepare_for_snapshot", None)
        if callable(prep):
            if prep() is False:
                return False
        if page.size() != rect.size():
            page.resize(rect.size())
        lay = page.layout()
        if lay is not None:
            lay.activate()
        t0 = time.perf_counter()
        pix = _snapshot_widget_transparent(page, rect.size(), fill=theme.color("window"))
        render_ms = (time.perf_counter() - t0) * 1000.0
        if pix is None:
            return False
        self._store_page_snap(page, pix, rect.size(), render_ms, force=True)
        return True

    def _take_cached_page_snap(self, page: QWidget | None, size: QSize) -> QPixmap | None:
        if page is None or not page.property("cache_snapshot"):
            return None
        entry = self._page_snap_cache.pop(id(page), None)
        if entry is None:
            return None
        ref, pix, c_size, c_dpr, c_theme = entry
        if ref() is not page or pix is None or pix.isNull():
            return None
        if page.property("snapshot_dirty"):
            return None
        dpr = max(1.0, float(self.devicePixelRatioF() or 1.0))
        if c_size != size or abs(c_dpr - dpr) > 1e-3 or c_theme != self._theme_sig():
            return None
        return pix

    def _uses_fade(self, _prev_page: QWidget | None, next_page: QWidget | None) -> bool:
        # All stacked page transitions use the symmetric zero-bounce smoothstep crossfade.
        return next_page is not None

    def _can_transition_page(self, page: QWidget | None) -> bool:
        if page is None:
            return False
        return (
            page.graphicsEffect() is None
            and not page.property("skip_transition")
            and not page.testAttribute(Qt.WidgetAttribute.WA_NativeWindow)
        )

    def _clip_radius(self) -> float:
        parent = self.parentWidget()
        return float(getattr(parent, "RADIUS", 0.0)) if (
            parent is not None and type(parent).__name__ == "ContentLayer"
        ) else 0.0

    def setCurrentWidget(self, widget) -> None:
        index = self.indexOf(widget)
        if index >= 0:
            self.setCurrentIndex(index)

    def setCurrentIndex(self, index: int) -> None:
        previous = self.currentIndex()
        if index == previous or not 0 <= index < self.count():
            super().setCurrentIndex(index)
            return
        prev_page = self.widget(previous) if previous >= 0 else None
        next_page = self.widget(index)
        use_fade = self._uses_fade(prev_page, next_page)
        out_pix = None
        out_render_ms = 0.0
        was_animating = self.is_animating()
        rect = self.contentsRect()
        if (use_fade and previous >= 0 and self._duration > 0 and not should_skip_motion(self)
                and self._can_transition_page(prev_page) and self._can_transition_page(next_page)
                and rect.width() > 0 and rect.height() > 0):
            if was_animating:
                out_pix = self._overlay.capture_current(rect.size())
            else:
                t0 = time.perf_counter()
                out_pix = _snapshot_widget_transparent(prev_page, rect.size(), fill=theme.color("window"))
                out_render_ms = (time.perf_counter() - t0) * 1000.0
                if out_pix is not None:
                    self._store_page_snap(prev_page, out_pix, rect.size(), out_render_ms)
        carry_vel = self._spring.velocity if self._spring.is_running() else 0.0
        self._settle_page_only()
        super().setCurrentIndex(index)
        if previous >= 0:
            if use_fade:
                if out_pix is not None:
                    prev_heavy = prev_page is not None and (
                        bool(prev_page.property("cache_snapshot")) or out_render_ms >= 8.0
                    )
                    self._enter_crossfade(out_pix, rect, heavy=prev_heavy)
            else:
                horizontal = self._orientation == Qt.Orientation.Horizontal
                sign = -1 if horizontal and index < previous else 1
                self._enter(sign, carry_vel=carry_vel)

    def animate_current(self) -> None:
        """Play the entrance of the current page again, e.g. once a LazyPage has finished building."""
        self._settle_page_only()
        page = self.currentWidget()
        if self._uses_fade(None, page):
            rect = self.contentsRect()
            if (self._duration > 0 and not should_skip_motion(self)
                    and self._can_transition_page(page) and rect.width() > 0 and rect.height() > 0):
                bg_pix = QPixmap(max(1, round(rect.width() * max(1.0, float(self.devicePixelRatioF())))),
                                 max(1, round(rect.height() * max(1.0, float(self.devicePixelRatioF())))))
                bg_pix.setDevicePixelRatio(max(1.0, float(self.devicePixelRatioF())))
                bg_pix.fill(theme.color("window"))
                self._enter_crossfade(bg_pix, rect)
            return
        self._enter(self._sign)

    def _enter_crossfade(self, out_pix: QPixmap, rect: QRect, *, heavy: bool = False) -> None:
        page = self.currentWidget()
        if not self._can_transition_page(page) or should_skip_motion(self):
            return
        if rect.width() <= 0 or rect.height() <= 0:
            return
        if page.size() != rect.size():
            page.resize(rect.size())
        in_render_ms = 0.0
        in_pix = self._take_cached_page_snap(page, rect.size())
        if in_pix is None:
            lay = page.layout()
            if lay is not None:
                lay.activate()
            t0 = time.perf_counter()
            in_pix = _snapshot_widget_transparent(page, rect.size(), fill=theme.color("window"))
            in_render_ms = (time.perf_counter() - t0) * 1000.0
        if in_pix is None:
            return
        self._page = page
        self._masked_page = page
        page.setMask(QRegion(-1, -1, 1, 1))
        self._overlay.set_crossfade(out_pix, in_pix, rect, clip_radius=self._clip_radius())
        if self._page is not page:
            return
        is_heavy = heavy or bool(page.property("cache_snapshot")) or in_render_ms >= 8.0
        self._fade.start(duration_ms=PAGE_HEAVY_FADE_DURATION if is_heavy else PAGE_FADE_DURATION)

    def _enter(self, sign: int, carry_vel: float = 0.0) -> None:
        page = self.currentWidget()
        if page is None or self._duration <= 0 or should_skip_motion(self):
            return
        if not self._can_transition_page(page):
            return  # never disturb custom effects or native child HWNDs
        rect = self.contentsRect()
        if rect.width() <= 0 or rect.height() <= 0:
            return
        if page.size() != rect.size():
            page.resize(rect.size())
        lay = page.layout()
        if lay is not None:
            lay.activate()
        pix = _snapshot_widget_transparent(page, rect.size())
        if pix is None:
            return
        clip_r = self._clip_radius()
        self._sign = sign
        self._base_pos = rect.topLeft()
        self._page = page
        self._masked_page = page
        start_offset = float(self._distance * sign)
        off_i = round(start_offset)
        dx, dy = (off_i, 0) if self._orientation == Qt.Orientation.Horizontal else (0, off_i)
        # Mask the live widget outside its bounds (no hideEvent/showEvent, zero child repaints).
        page.setMask(QRegion(-1, -1, 1, 1))
        self._overlay.set_snapshot(pix, rect, dx, dy, clip_radius=clip_r)
        if self._page is not page:
            # A synchronous resizeEvent/hideEvent during overlay setup already settled & unmasked.
            return
        self._spring.snap(start_offset, notify=False)
        # Blend 35% of existing directional velocity so rapid tab switching feels cohesive
        blended_vel = carry_vel * 0.35 if (carry_vel * start_offset) < 0 else 0.0
        self._spring.set_target(0.0, velocity=blended_vel)

    def is_animating(self) -> bool:
        return self._page is not None and (self._spring.is_running() or self._fade.is_running())

    def _step_offset(self, offset_val: float) -> None:
        if self._page is None:
            return
        offset = round(float(offset_val))
        if self._orientation == Qt.Orientation.Horizontal:
            self._overlay.set_offset(offset, 0)
        else:
            self._overlay.set_offset(0, offset)

    def _step_fade(self, progress: float) -> None:
        if self._page is None:
            return
        self._overlay.set_fade_progress(progress)

    def _settle_page_only(self) -> None:
        page, self._page = self._page, None
        masked, self._masked_page = self._masked_page, None
        self._spring.stop()
        self._fade.stop()
        self._overlay.clear_snapshot()
        target = masked if masked is not None else page
        if target is None:
            return
        try:
            if shiboken6.isValid(target):
                target.clearMask()
                rect = QRect(self.contentsRect())
                if target.geometry() != rect:
                    target.setGeometry(rect)
        except RuntimeError:
            pass

    def _settle(self) -> None:
        self._settle_page_only()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._clear_page_snap_cache()
        if self._page is not None:
            self._settle_page_only()

    def hideEvent(self, event) -> None:
        if self._page is not None:
            self._settle_page_only()
        super().hideEvent(event)


class RotatingChevron(QWidget):
    """A 14x14 vector disclosure chevron that rotates smoothly between 0° and 180°."""

    def __init__(self, expanded: bool = True, parent=None, *, collapsed_angle: float = 0.0,
                 expanded_angle: float = 180.0):
        super().__init__(parent)
        self.setFixedSize(14, 14)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._collapsed_angle = collapsed_angle
        self._expanded_angle = expanded_angle
        self._expanded = bool(expanded)
        initial = expanded_angle if expanded else collapsed_angle
        self._angle = initial
        self._spring = Spring(initial, SPRING_SNAPPY, on_update=self._on_angle, owner=self)
        theme.changed.connect(self.update)

    def set_expanded(self, expanded: bool, *, animate: bool = True) -> None:
        expanded = bool(expanded)
        if expanded == self._expanded and not self._spring.is_running():
            return
        self._expanded = expanded
        target = self._expanded_angle if expanded else self._collapsed_angle
        self._spring.set_target(target, snap=not animate)

    def _on_angle(self, value: float) -> None:
        self._angle = float(value)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        painter.translate(cx, cy)
        painter.rotate(self._angle)
        pen = QPen(theme.color("text_tertiary"), 1.85, Qt.PenStyle.SolidLine,
                   Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        # Base glyph points downward (chevron-down at 0°, chevron-up at 180°)
        painter.drawLine(QPointF(-3.6, -1.6), QPointF(0.0, 2.0))
        painter.drawLine(QPointF(0.0, 2.0), QPointF(3.6, -1.6))


class CollapsiblePane(QWidget):
    """Spring-driven clip container that expands/collapses ``content`` without child reflow.

    When ``use_snapshot=True``, heavy child trees (e.g. 60+ character tiles) are
    captured into one ``QPixmap`` for the duration of the glide so child layouts
    pay zero paint/reflow cost mid-flight.
    """

    settled = Signal(bool)

    def __init__(self, content: QWidget, *, expanded: bool = True, use_snapshot: bool = False, parent=None):
        super().__init__(parent)
        self._content = content
        self._expanded = bool(expanded)
        self._use_snapshot = use_snapshot
        self._snapshot: QPixmap | None = None
        self._target_h = 0
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        content.setParent(self)
        self._layout.addWidget(content)
        self._spring = Spring(0.0, SPRING_FLUID, on_update=self._on_height, on_rest=self._on_rest, owner=self)
        if not self._expanded:
            self.setMaximumHeight(0)
            self.hide()

    @property
    def content(self) -> QWidget:
        return self._content

    def is_expanded(self) -> bool:
        return self._expanded

    def _measure_content_height(self) -> int:
        w = self.width()
        if w <= 0 and self.parentWidget() is not None:
            pm = self.parentWidget().contentsMargins()
            w = max(0, self.parentWidget().width() - pm.left() - pm.right())
        lay = self._content.layout()
        if lay is not None:
            lay.activate()
            if lay.hasHeightForWidth() and w > 0:
                return max(1, lay.totalHeightForWidth(w))
            return max(1, lay.totalSizeHint().height())
        if self._content.hasHeightForWidth() and w > 0:
            return max(1, self._content.heightForWidth(w))
        return max(1, self._content.sizeHint().height())

    def set_expanded(self, expanded: bool, *, animate: bool = True) -> None:
        expanded = bool(expanded)
        if expanded == self._expanded and not self._spring.is_running():
            return
        self._expanded = expanded
        if not animate or should_skip_motion(self.parentWidget() or self):
            self._spring.stop()
            self._snapshot = None
            self._content.show()
            if expanded:
                self.setMinimumHeight(0)
                self.setMaximumHeight(QWIDGETSIZE_MAX)
                self.show()
            else:
                self.setMaximumHeight(0)
                self.hide()
            self.updateGeometry()
            self.settled.emit(expanded)
            return

        target_h = self._measure_content_height()
        self._target_h = target_h
        current_h = float(self.height() if self.isVisible() else 0)

        if expanded:
            self.setFixedHeight(round(current_h))
            self.show()
            self._content.show()
        if self._use_snapshot and target_h > 0:
            if self._spring.is_running() and self._snapshot is not None and not self._snapshot.isNull():
                # Mid-flight reversal: reuse live snapshot instead of rendering hidden _content.
                pass
            else:
                w = max(1, self.width() or (self.parentWidget().width() if self.parentWidget() else 320))
                if not self._content.isVisible():
                    self._content.show()
                self._content.resize(w, target_h)
                if self._content.layout() is not None:
                    self._content.layout().activate()
                dpr = max(1.0, float(self.devicePixelRatioF()))
                pix = QPixmap(max(1, round(w * dpr)), max(1, round(target_h * dpr)))
                pix.setDevicePixelRatio(dpr)
                pix.fill(Qt.GlobalColor.transparent)
                # Plain transparent containers (e.g. roster_body, settings_group) leak OS dark
                # QPalette.Window (#1e1e1e) under QWidget.grab() / DrawWindowBackground.
                has_own_bg = (
                    isinstance(self._content, (QFrame, QAbstractScrollArea))
                    or self._content.autoFillBackground()
                    or self._content.testAttribute(Qt.WidgetAttribute.WA_StyledBackground)
                )
                flags = (
                    QWidget.RenderFlag.DrawWindowBackground | QWidget.RenderFlag.DrawChildren
                    if has_own_bg
                    else QWidget.RenderFlag.DrawChildren
                )
                self._content.render(pix, QPoint(0, 0), QRegion(0, 0, w, target_h), flags)
                self._snapshot = pix
                self._content.hide()

        prev_vel = self._spring.velocity if self._spring.is_running() else 0.0
        self._spring.snap(current_h, notify=False)
        self._spring.set_target(float(target_h if expanded else 0), velocity=prev_vel)

    def _on_height(self, value: float) -> None:
        h = max(0, round(value))
        self.setFixedHeight(h)
        if self._snapshot is not None:
            self.update()
        self.updateGeometry()

    def _on_rest(self) -> None:
        self._snapshot = None
        if self._expanded:
            self._content.show()
            self.setMinimumHeight(0)
            self.setMaximumHeight(QWIDGETSIZE_MAX)
            self.show()
        else:
            self._content.show()
            self.setMinimumHeight(0)
            self.setMaximumHeight(0)
            self.hide()
        self.updateGeometry()
        self.settled.emit(self._expanded)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self._snapshot is not None and not self._snapshot.isNull():
            painter = QPainter(self)
            # Slide snapshot smoothly anchored to bottom edge like an Apple disclosure drawer
            dpr = self._snapshot.devicePixelRatio() or 1.0
            snap_h = self._snapshot.height() / dpr
            y = min(0.0, self.height() - snap_h)
            painter.drawPixmap(QPointF(0.0, y), self._snapshot)
