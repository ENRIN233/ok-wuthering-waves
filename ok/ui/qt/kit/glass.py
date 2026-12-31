"""Shared static Liquid Glass and one-time frosted-backdrop utilities.

Pure QPainter + optional OpenCV/NumPy Gaussian blur (zero QGraphics*Effect,
zero desktop capture, zero black flashes). Automatically falls back to crisp
opaque surfaces when ``theme.reduced_transparency()`` is active or when the
backdrop source widget cannot be grabbed.
"""

import shiboken6
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
    QRegion,
)
from PySide6.QtWidgets import QWidget

from ok.ui.qt.kit.theme import Backdrop, theme

try:
    import cv2
    import numpy as np
    _HAS_CV = True
except Exception:  # pragma: no cover - optional fallback
    cv2 = None
    np = None
    _HAS_CV = False


def reduced_transparency() -> bool:
    fn = getattr(theme, "reduced_transparency", None)
    try:
        return bool(fn()) if callable(fn) else False
    except Exception:
        return False


def _qimage_to_bgr(img: QImage):
    rgb = img.convertToFormat(QImage.Format.Format_RGB888)
    w, h = rgb.width(), rgb.height()
    bpl = rgb.bytesPerLine()
    ptr = rgb.constBits()
    arr = np.frombuffer(ptr, dtype=np.uint8).reshape((h, bpl))[:, :w * 3].reshape((h, w, 3)).copy()
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def _bgr_to_qpixmap(bgr, dpr: float) -> QPixmap:
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    img = QImage(rgb.data, w, h, w * ch, QImage.Format.Format_RGB888).copy()
    pix = QPixmap.fromImage(img)
    pix.setDevicePixelRatio(max(1.0, float(dpr)))
    return pix


def frost_pixmap(source: QPixmap, *, dark: bool | None = None, blur_sigma: float = 14.0,
                 wash_alpha: float | None = None, sat_boost: float = 1.06) -> QPixmap:
    """Apply fast 2x-downsampled Gaussian blur + clean milky-porcelain wash to a grabbed pixmap."""
    if source.isNull():
        return source
    is_dark = theme.is_dark() if dark is None else bool(dark)
    dpr = max(1.0, float(source.devicePixelRatioF() or 1.0))
    if wash_alpha is None:
        wash_alpha = 0.78 if is_dark else 0.89
    if not _HAS_CV or reduced_transparency():
        out = QPixmap(source.size())
        out.setDevicePixelRatio(dpr)
        out.fill(QColor(24, 27, 38, 250) if is_dark else theme.color("surface"))
        return out

    bgr = _qimage_to_bgr(source.toImage())
    h, w = bgr.shape[:2]
    if h < 4 or w < 4:
        return source
    small = cv2.resize(bgr, (max(2, w // 2), max(2, h // 2)), interpolation=cv2.INTER_AREA)
    sigma = max(0.8, float(blur_sigma))
    k = max(3, int(sigma * 3) | 1)
    small_b = cv2.GaussianBlur(small, (k, k), sigma)
    blurred = cv2.resize(small_b, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)

    # Restrained vibrancy boost so underlying colors stay airy and never turn into muddy stains.
    luma = (0.114 * blurred[..., 0] + 0.587 * blurred[..., 1] + 0.299 * blurred[..., 2])[..., None]
    blurred = np.clip(luma + (blurred - luma) * float(sat_boost), 0.0, 255.0)

    if is_dark:
        wash_c = np.array([30, 24, 21], np.float32)
    else:
        # Gently tint the porcelain glass wash toward the active light palette surface_alt token.
        alt = theme.color("surface_alt")
        wash_c = np.array([
            0.35 * alt.blue() + 0.65 * 255.0,
            0.35 * alt.green() + 0.65 * 255.0,
            0.35 * alt.red() + 0.65 * 255.0,
        ], np.float32)
    comp = np.clip(blurred * (1.0 - float(wash_alpha)) + wash_c * float(wash_alpha), 0.0, 255.0).astype(np.uint8)
    return _bgr_to_qpixmap(comp, dpr)


def grab_frosted_backdrop(anchor_widget: QWidget, target_global_rect: QRect, *,
                          dark: bool | None = None, blur_sigma: float = 14.0,
                          wash_alpha: float | None = None, sat_boost: float = 1.06,
                          exclude_widget: QWidget | None = None) -> QPixmap | None:
    """Grab in-app window content behind ``target_global_rect`` once and frost it.

    When ``anchor_widget`` lives inside a floating child panel (such as ``ConnectionPopover``),
    layers the root host window underneath first so popups crossing the panel edge blur seamlessly.
    Never captures the OS desktop.
    """
    if anchor_widget is None or not shiboken6.isValid(anchor_widget):
        return None
    if target_global_rect.width() <= 2 or target_global_rect.height() <= 2:
        return None
    if reduced_transparency():
        return None

    is_dark = theme.is_dark() if dark is None else bool(dark)
    local_win = anchor_widget.window()
    if local_win is None or not shiboken6.isValid(local_win):
        return None
    dpr = max(1.0, float(local_win.devicePixelRatioF() or 1.0))

    # Build the render stack from deepest in-app ancestor to nearest panel.
    layers = []
    cur = local_win
    seen = set()
    while cur is not None and shiboken6.isValid(cur) and id(cur) not in seen:
        seen.add(id(cur))
        if cur is not exclude_widget and cur.isVisible():
            layers.append(cur)
        parent = cur.parentWidget()
        cur = parent.window() if (parent is not None and parent is not cur) else None
    layers.reverse()
    if not layers:
        return None

    # Render an opaque composite of just target_global_rect into a tiny offscreen pixmap.
    tw = max(1, round(target_global_rect.width() * dpr))
    th = max(1, round(target_global_rect.height() * dpr))
    canvas = QPixmap(tw, th)
    canvas.setDevicePixelRatio(dpr)
    bg_token = "window" if theme.backdrop() == Backdrop.NONE else "sidebar"
    canvas.fill(theme.color(bg_token))

    base_hidden = []
    if exclude_widget is not None and shiboken6.isValid(exclude_widget) and exclude_widget.isVisible():
        # Temporarily skip only if exclude_widget is a child inside a rendered layer.
        base_hidden.append(exclude_widget)
    try:
        for widget in base_hidden:
            widget.setAttribute(Qt.WidgetAttribute.WA_WState_Hidden, True)
        for layer in layers:
            # Map target_global_rect into layer's local coordinates.
            layer_tl = layer.mapToGlobal(QPoint(0, 0))
            rel = target_global_rect.translated(-layer_tl)
            clip = rel.intersected(layer.rect())
            if clip.isEmpty():
                continue
            dst_off = clip.topLeft() - rel.topLeft()
            layer.render(
                canvas,
                dst_off,
                QRegion(clip),
                QWidget.RenderFlag.DrawWindowBackground | QWidget.RenderFlag.DrawChildren,
            )
    except Exception:
        return None
    finally:
        for widget in base_hidden:
            if shiboken6.isValid(widget):
                widget.setAttribute(Qt.WidgetAttribute.WA_WState_Hidden, False)

    return frost_pixmap(canvas, dark=is_dark, blur_sigma=blur_sigma, wash_alpha=wash_alpha, sat_boost=sat_boost)


def paint_glass_rim(painter: QPainter, rect: QRectF, radius: float, dark: bool, *,
                    prism_alpha: int | None = None, line_w: float = 1.5) -> None:
    """Paint refined optical pearl inner rim, crisp specular lip, and defined outer boundary."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    clip = QPainterPath()
    clip.addRoundedRect(rect, radius, radius)
    painter.save()
    painter.setClipPath(clip)

    if not reduced_transparency():
        # Confine prismatic pearl sheen strictly to the inner bevel ring so the face stays spotless.
        scale = 1.0 if prism_alpha is None else max(0.0, float(prism_alpha) / 72.0)
        pg = QLinearGradient(rect.topLeft(), rect.bottomRight())
        if dark:
            pg.setColorAt(0.00, QColor(147, 217, 252, min(255, round(128 * scale))))
            pg.setColorAt(0.28, QColor(255, 255, 255, min(255, round(32 * scale))))
            pg.setColorAt(0.72, QColor(210, 228, 255, min(255, round(20 * scale))))
            pg.setColorAt(1.00, QColor(244, 175, 214, min(255, round(92 * scale))))
        else:
            pg.setColorAt(0.00, QColor(56, 189, 248, min(255, round(72 * scale))))
            pg.setColorAt(0.26, QColor(255, 255, 255, 242))
            pg.setColorAt(0.70, QColor(148, 163, 184, min(255, round(72 * scale))))
            pg.setColorAt(1.00, QColor(236, 72, 153, min(255, round(44 * scale))))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(pg), line_w))
        painter.drawRoundedRect(rect.adjusted(0.85, 0.85, -0.85, -0.85), max(0.0, radius - 0.85), max(0.0, radius - 0.85))
    else:
        sg = QLinearGradient(rect.topLeft(), rect.bottomRight())
        sg.setColorAt(0.00, QColor(255, 255, 255, 110 if dark else 245))
        sg.setColorAt(1.00, QColor(255, 255, 255, 42 if dark else 190))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(sg), 1.1))
        painter.drawRoundedRect(rect.adjusted(0.7, 0.7, -0.7, -0.7), max(0.0, radius - 0.7), max(0.0, radius - 0.7))
    painter.restore()

    outer = QColor(255, 255, 255, 50) if dark else QColor(15, 23, 42, 48)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(outer, 1.0))
    painter.drawRoundedRect(rect, radius, radius)
    painter.restore()


def paint_static_glass_capsule(painter: QPainter, rect: QRectF, dark: bool, *,
                               glow_tone: str | None = None) -> None:
    """Paint the 0 ms sculpted Liquid Glass capsule with 3-step shadow, meniscus sheen, and thickness bevel."""
    radius = rect.height() / 2.0
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    # Compact 3-step contact + ambient shadow staying cleanly inside the widget bounds.
    painter.setPen(Qt.PenStyle.NoPen)
    if dark:
        shadow_steps = ((0.0, 2.0, 0.9, 64), (0.0, 1.0, 0.4, 72))
    else:
        shadow_steps = ((0.0, 2.2, 1.0, 18), (0.0, 1.2, 0.4, 28), (0.0, 0.6, 0.0, 20))
    for dx, dy, exp, alpha in shadow_steps:
        sr = rect.translated(dx, dy).adjusted(-exp, 0.0, exp, 0.0)
        painter.setBrush(QBrush(QColor(15, 23, 42, alpha)))
        painter.drawRoundedRect(sr, radius + exp * 0.5, radius + exp * 0.5)

    clip = QPainterPath()
    clip.addRoundedRect(rect, radius, radius)
    painter.save()
    painter.setClipPath(clip)

    solid = reduced_transparency()
    grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    if dark:
        grad.setColorAt(0.00, QColor(54, 59, 78, 255 if solid else 248))
        grad.setColorAt(0.42, QColor(31, 35, 49, 255 if solid else 242))
        grad.setColorAt(1.00, QColor(19, 21, 31, 255 if solid else 248))
    else:
        # Derive bottom porcelain tone from active light palette inset so A & C stay unified.
        inset_c = theme.color("inset")
        mid_c = theme.color("surface_alt")
        bot_r = round(0.75 * inset_c.red() + 0.25 * 212)
        bot_g = round(0.75 * inset_c.green() + 0.25 * 222)
        bot_b = round(0.75 * inset_c.blue() + 0.25 * 236)
        grad.setColorAt(0.00, QColor(255, 255, 255, 255 if solid else 252))
        grad.setColorAt(0.46, QColor(mid_c.red(), mid_c.green(), mid_c.blue(), 255 if solid else 245))
        grad.setColorAt(0.84, QColor(inset_c.red(), inset_c.green(), inset_c.blue(), 255 if solid else 246))
        grad.setColorAt(1.00, QColor(bot_r, bot_g, bot_b, 255 if solid else 248))
    painter.fillRect(rect, grad)

    if not solid:
        sheen = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + rect.height() * 0.48))
        sheen.setColorAt(0.0, QColor(255, 255, 255, 30 if dark else 235))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillRect(QRectF(rect.left() + 2.0, rect.top() + 1.0, rect.width() - 4.0, rect.height() * 0.48), sheen)

    if glow_tone in ("success", "accent", "warning", "danger", "ready") and not solid:
        if glow_tone == "ready":
            glow = QColor(56, 189, 248) if dark else QColor(theme.color("info"))
            glow.setAlphaF(0.11 if dark else 0.08)
        else:
            glow = QColor(theme.color(glow_tone))
            glow.setAlphaF(0.14 if dark else 0.10)
        fade = QColor(glow)
        fade.setAlphaF(0.0)
        rg = QRadialGradient(QPointF(rect.left() + 28.0, rect.center().y()), 74.0)
        rg.setColorAt(0.0, glow)
        rg.setColorAt(1.0, fade)
        painter.fillRect(rect, rg)

    # Bottom internal thickness bevel crease giving sculpted glass edge depth.
    crease = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    crease.setColorAt(0.00, QColor(0, 0, 0, 0))
    crease.setColorAt(0.68, QColor(0, 0, 0, 0))
    crease.setColorAt(1.00, QColor(0, 0, 0, 88 if dark else 48))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QBrush(crease), 2.8))
    painter.drawRoundedRect(rect.adjusted(1.4, 1.4, -1.4, -1.4), max(0.0, radius - 1.4), max(0.0, radius - 1.4))
    painter.restore()

    paint_glass_rim(painter, rect, radius, dark, prism_alpha=72, line_w=1.6)
    painter.restore()
