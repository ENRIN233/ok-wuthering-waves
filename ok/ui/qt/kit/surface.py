"""Layered glass surfaces, cached 9-slice ambient shadows, and scroll-edge hairlines.

Delivers Apple macOS/iPadOS depth cues (top-edge specular catch-light, subtle
vertical curvature sheen, soft ambient drop shadows, and progressive scroll-edge
separation) using pure ``QPainter`` primitives and LRU-cached ``QPixmap`` sprites
— zero ``QGraphicsBlurEffect`` / ``QGraphicsDropShadowEffect`` offscreen buffers.
"""

from __future__ import annotations

from functools import lru_cache
import math

import shiboken6
from PySide6.QtCore import QEvent, QObject, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QAbstractScrollArea, QWidget


def lerp_color(a: QColor, b: QColor, t: float) -> QColor:
    """Linearly interpolate between two ``QColor`` values in RGBA space."""
    if t <= 0.0:
        return QColor(a)
    if t >= 1.0:
        return QColor(b)
    return QColor(
        round(a.red() + (b.red() - a.red()) * t),
        round(a.green() + (b.green() - a.green()) * t),
        round(a.blue() + (b.blue() - a.blue()) * t),
        round(a.alpha() + (b.alpha() - a.alpha()) * t),
    )


def shift_luminance(color: QColor, delta: float) -> QColor:
    """Shift HSL lightness by ``delta`` (-1..1), preserving alpha."""
    h, s, l, a = color.getHslF()
    return QColor.fromHslF(h, s, min(1.0, max(0.0, l + delta)), a)


def paint_glass_surface(
    painter: QPainter,
    rect: QRectF,
    radius: float,
    fill: QColor,
    border: QColor | None = None,
    *,
    specular_alpha: float = 0.0,
    top_sheen: float = 0.0,
    bottom_shade: float = 0.0,
    accent_glow: QColor | None = None,
) -> None:
    """Paint an antialiased rounded surface with optional curvature sheen and top specular rim."""
    if rect.width() <= 1.0 or rect.height() <= 1.0:
        return
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    inner = rect.adjusted(0.5, 0.5, -0.5, -0.5)
    r = min(radius, inner.width() / 2.0, inner.height() / 2.0)

    if top_sheen > 0.0 or bottom_shade > 0.0:
        grad = QLinearGradient(inner.left(), inner.top(), inner.left(), inner.bottom())
        top_c = shift_luminance(fill, top_sheen) if top_sheen > 0.0 else fill
        bot_c = shift_luminance(fill, -bottom_shade) if bottom_shade > 0.0 else fill
        grad.setColorAt(0.0, top_c)
        grad.setColorAt(1.0, bot_c)
        painter.setBrush(grad)
    else:
        painter.setBrush(fill)

    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(inner, r, r)

    if accent_glow is not None and accent_glow.alpha() > 0:
        glow_grad = QLinearGradient(inner.left(), inner.top(), inner.left(), inner.top() + min(72.0, inner.height()))
        top_glow = QColor(accent_glow)
        end_glow = QColor(accent_glow)
        end_glow.setAlpha(0)
        glow_grad.setColorAt(0.0, top_glow)
        glow_grad.setColorAt(1.0, end_glow)
        path = QPainterPath()
        path.addRoundedRect(inner, r, r)
        painter.fillPath(path, glow_grad)

    if border is not None and border.alpha() > 0:
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(border, 1.0))
        painter.drawRoundedRect(inner, r, r)

    if specular_alpha > 0.004:
        # 1px top catch-light fading smoothly down the upper 42% of the rim
        spec_rect = inner.adjusted(0.5, 0.5, -0.5, -0.5)
        sr = max(0.0, r - 0.5)
        rim = QLinearGradient(spec_rect.left(), spec_rect.top(),
                              spec_rect.left(), spec_rect.top() + max(8.0, spec_rect.height() * 0.42))
        rim.setColorAt(0.0, QColor(255, 255, 255, round(255 * min(1.0, specular_alpha))))
        rim.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(rim, 1.0))
        painter.drawRoundedRect(spec_rect, sr, sr)

    painter.restore()


@lru_cache(maxsize=64)
def _baked_shadow_sprite(radius: int, spread: int, max_alpha: int, dpr_key: int) -> tuple[QPixmap, int]:
    """Pre-bake a small 9-slice shadow template pixmap with Gaussian falloff."""
    dpr = max(1, dpr_key) / 100.0
    pad = max(4, spread)
    core = max(12, radius * 2 + 8)
    logical_side = core + pad * 2
    phys_side = max(1, round(logical_side * dpr))

    pm = QPixmap(phys_side, phys_side)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setBrush(Qt.BrushStyle.NoBrush)
    base = QRectF(pad, pad, core, core)
    steps = max(6, min(16, spread))
    for i in range(steps):
        frac = (i + 0.5) / steps  # 0 (inner) -> 1 (outer)
        expand = frac * spread
        # Gaussian falloff gives natural soft contact + wide ambient penumbra
        weight = math.exp(-3.2 * frac * frac)
        layer_alpha = max(1, round((max_alpha / (steps * 0.36)) * weight))
        pen = QPen(QColor(0, 0, 0, min(255, layer_alpha)), max(1.4, (spread / steps) * 1.45))
        p.setPen(pen)
        r = radius + expand * 0.65
        p.drawRoundedRect(base.adjusted(-expand, -expand, expand, expand), r, r)
    p.end()
    slice_margin = pad + radius + 2
    return pm, slice_margin


def paint_ambient_shadow(
    painter: QPainter,
    rect: QRectF,
    radius: float = 14.0,
    *,
    spread: int = 18,
    alpha: int = 72,
    opacity: float = 1.0,
    y_offset: float = 5.0,
    smooth: bool = False,
) -> None:
    """Blit a cached 9-slice ambient drop shadow behind ``rect`` in <0.03ms.

    Keep ``alpha`` constant per theme and vary ``opacity`` when fading so the
    baked shadow sprite stays 100% cache-hit across animation frames.
    ``smooth=False`` avoids Qt's ~4x slower bilinear filter on already-soft
    Gaussian shadow edges (mean pixel delta <0.1/255).
    """
    op = max(0.0, min(1.0, float(opacity)))
    if rect.width() <= 2.0 or rect.height() <= 2.0 or alpha <= 0 or spread <= 0 or op <= 0.004:
        return
    dev = painter.device()
    dpr = dev.devicePixelRatioF() if dev is not None else 1.0
    r_int = max(2, round(radius))
    sprite, margin = _baked_shadow_sprite(r_int, max(4, int(spread)), min(255, int(alpha)), max(1, round(dpr * 100)))
    pad = max(4, int(spread))
    dst = rect.translated(0.0, y_offset).adjusted(-pad, -pad, pad, pad)

    sw_log = sprite.width() / dpr
    sh_log = sprite.height() / dpr
    m = min(float(margin), dst.width() / 2.0, dst.height() / 2.0, sw_log / 2.0 - 1.0)
    if m <= 1.0:
        return

    sm_phys = m * dpr
    sw_phys = float(sprite.width())
    sh_phys = float(sprite.height())

    xs_dst = (dst.left(), dst.left() + m, dst.right() - m, dst.right())
    ys_dst = (dst.top(), dst.top() + m, dst.bottom() - m, dst.bottom())
    xs_src = (0.0, sm_phys, sw_phys - sm_phys, sw_phys)
    ys_src = (0.0, sm_phys, sh_phys - sm_phys, sh_phys)

    painter.save()
    if op < 0.999:
        painter.setOpacity(painter.opacity() * op)
    if smooth:
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    for row in range(3):
        dh = ys_dst[row + 1] - ys_dst[row]
        sh = ys_src[row + 1] - ys_src[row]
        if dh <= 0.0 or sh <= 0.0:
            continue
        for col in range(3):
            if row == 1 and col == 1:
                continue  # center is occluded by the opaque card above
            dw = xs_dst[col + 1] - xs_dst[col]
            sw = xs_src[col + 1] - xs_src[col]
            if dw <= 0.0 or sw <= 0.0:
                continue
            painter.drawPixmap(
                QRectF(xs_dst[col], ys_dst[row], dw, dh),
                sprite,
                QRectF(xs_src[col], ys_src[row], sw, sh),
            )
    painter.restore()


class _ScrollEdgeOverlay(QWidget):
    """12px mouse-transparent top edge fade + hairline that materializes only on scroll."""

    HEIGHT = 12

    def __init__(self, area: QAbstractScrollArea):
        super().__init__(area.viewport())
        self._area = area
        self._progress = 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.hide()
        area.viewport().installEventFilter(self)
        area.verticalScrollBar().valueChanged.connect(self._sync)
        area.verticalScrollBar().rangeChanged.connect(lambda *_: self._sync())
        from ok.ui.qt.kit.theme import theme
        theme.changed.connect(self.update)
        self._fit()

    def _fit(self) -> None:
        vp = self._area.viewport()
        if vp is not None and shiboken6.isValid(vp):
            self.setGeometry(QRect(0, 0, vp.width(), self.HEIGHT))
            self.raise_()

    def _sync(self, *_args) -> None:
        if not shiboken6.isValid(self._area):
            return
        val = self._area.verticalScrollBar().value()
        prog = min(1.0, max(0.0, val / 18.0))
        if abs(prog - self._progress) < 0.02:
            return
        self._progress = prog
        if prog <= 0.005:
            self.hide()
        else:
            self._fit()
            if not self.isVisible():
                self.show()
            self.raise_()
            self.update()

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.Resize and shiboken6.isValid(self._area) and watched is self._area.viewport():
            self._fit()
        return False

    def paintEvent(self, _event) -> None:
        if self._progress <= 0.005:
            return
        from ok.ui.qt.kit.theme import theme
        painter = QPainter(self)
        dark = theme.is_dark()
        line = QColor(theme.color("border_strong" if dark else "border"))
        line.setAlpha(round(line.alpha() * 0.85 * self._progress))
        painter.fillRect(QRectF(0, 0, self.width(), 1.0), line)

        shade = QLinearGradient(0, 1, 0, self.height())
        top_alpha = round((36 if dark else 16) * self._progress)
        shade.setColorAt(0.0, QColor(0, 0, 0, top_alpha))
        shade.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(QRectF(0, 1, self.width(), self.height() - 1), shade)


def install_scroll_edge(area: QAbstractScrollArea) -> _ScrollEdgeOverlay:
    """Attach a progressive Apple scroll-edge hairline/shade to ``area`` (idempotent)."""
    existing = getattr(area, "_kit_scroll_edge", None)
    if existing is not None:
        return existing
    overlay = _ScrollEdgeOverlay(area)
    area._kit_scroll_edge = overlay
    return overlay
