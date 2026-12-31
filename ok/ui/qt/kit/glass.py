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


def frost_pixmap(source: QPixmap, *, dark: bool | None = None, blur_sigma: float = 5.0,
                 wash_alpha: float | None = None, sat_boost: float = 1.40) -> QPixmap:
    """Apply fast 2x-downsampled Gaussian blur + vibrancy + satin glass wash to a grabbed pixmap."""
    if source.isNull():
        return source
    is_dark = theme.is_dark() if dark is None else bool(dark)
    dpr = max(1.0, float(source.devicePixelRatioF() or 1.0))
    if wash_alpha is None:
        wash_alpha = 0.66 if is_dark else 0.74
    if not _HAS_CV or reduced_transparency():
        out = QPixmap(source.size())
        out.setDevicePixelRatio(dpr)
        out.fill(QColor(28, 31, 44, 248) if is_dark else QColor(252, 253, 255, 250))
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

    # Subtle Apple vibrancy boost so colors softly glow behind the frosted glass.
    luma = (0.114 * blurred[..., 0] + 0.587 * blurred[..., 1] + 0.299 * blurred[..., 2])[..., None]
    blurred = np.clip(luma + (blurred - luma) * float(sat_boost), 0.0, 255.0)

    wash_c = np.array([34, 28, 25], np.float32) if is_dark else np.array([255, 253, 252], np.float32)
    comp = np.clip(blurred * (1.0 - float(wash_alpha)) + wash_c * float(wash_alpha), 0.0, 255.0).astype(np.uint8)
    return _bgr_to_qpixmap(comp, dpr)


def grab_frosted_backdrop(anchor_widget: QWidget, target_global_rect: QRect, *,
                          dark: bool | None = None, blur_sigma: float = 5.0,
                          wash_alpha: float | None = None, sat_boost: float = 1.40,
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
                    prism_alpha: int | None = None, line_w: float = 1.3) -> None:
    """Paint subtle prismatic corner glaze, dual specular wet lip, and crisp outer boundary."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    clip = QPainterPath()
    clip.addRoundedRect(rect, radius, radius)
    painter.save()
    painter.setClipPath(clip)

    if not reduced_transparency():
        ap = (24 if dark else 18) if prism_alpha is None else int(prism_alpha)
        if ap > 0:
            pg = QLinearGradient(rect.topLeft(), rect.bottomRight())
            pg.setColorAt(0.00, QColor(125, 211, 252, ap))
            pg.setColorAt(0.32, QColor(255, 255, 255, 0))
            pg.setColorAt(0.68, QColor(255, 255, 255, 0))
            pg.setColorAt(1.00, QColor(249, 168, 212, ap))
            painter.fillRect(rect, pg)

    sg = QLinearGradient(rect.topLeft(), rect.bottomRight())
    if dark:
        sg.setColorAt(0.00, QColor(255, 255, 255, 128))
        sg.setColorAt(0.35, QColor(255, 255, 255, 26))
        sg.setColorAt(0.70, QColor(210, 228, 255, 18))
        sg.setColorAt(1.00, QColor(220, 232, 255, 86))
    else:
        sg.setColorAt(0.00, QColor(255, 255, 255, 250))
        sg.setColorAt(0.40, QColor(255, 255, 255, 85))
        sg.setColorAt(1.00, QColor(255, 255, 255, 225))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QBrush(sg), line_w))
    painter.drawRoundedRect(rect.adjusted(0.7, 0.7, -0.7, -0.7), max(0.0, radius - 0.7), max(0.0, radius - 0.7))
    painter.restore()

    outer = QColor(255, 255, 255, 38) if dark else QColor(15, 23, 42, 26)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(outer, 1.0))
    painter.drawRoundedRect(rect, radius, radius)
    painter.restore()


def paint_static_glass_capsule(painter: QPainter, rect: QRectF, dark: bool, *,
                               glow_tone: str | None = None) -> None:
    """Paint the 0 ms static Liquid Glass capsule body with thickness crease and dual specular lip."""
    radius = rect.height() / 2.0
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    # Soft double contact shadow strictly inside widget bounds.
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(QColor(0, 0, 0, 74 if dark else 18)))
    painter.drawRoundedRect(rect.translated(0.0, 1.0), radius, radius)

    clip = QPainterPath()
    clip.addRoundedRect(rect, radius, radius)
    painter.save()
    painter.setClipPath(clip)

    solid = reduced_transparency()
    grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    if dark:
        grad.setColorAt(0.00, QColor(48, 52, 68, 255 if solid else 244))
        grad.setColorAt(0.45, QColor(30, 33, 46, 255 if solid else 236))
        grad.setColorAt(1.00, QColor(20, 22, 32, 255 if solid else 240))
    else:
        grad.setColorAt(0.00, QColor(255, 255, 255, 255 if solid else 252))
        grad.setColorAt(0.50, QColor(246, 248, 253, 255 if solid else 242))
        grad.setColorAt(1.00, QColor(236, 240, 248, 255 if solid else 246))
    painter.fillRect(rect, grad)

    if glow_tone in ("success", "accent", "warning", "danger") and not solid:
        glow = QColor(theme.color(glow_tone))
        glow.setAlphaF(0.14 if dark else 0.10)
        fade = QColor(glow)
        fade.setAlphaF(0.0)
        rg = QRadialGradient(QPointF(rect.left() + 24.0, rect.center().y()), 74.0)
        rg.setColorAt(0.0, glow)
        rg.setColorAt(1.0, fade)
        painter.fillRect(rect, rg)

    # Bottom internal thickness bevel crease.
    crease = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    crease.setColorAt(0.00, QColor(255, 255, 255, 0))
    crease.setColorAt(0.76, QColor(255, 255, 255, 0))
    crease.setColorAt(1.00, QColor(0, 0, 0, 72 if dark else 22))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QBrush(crease), 3.0))
    painter.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), max(0.0, radius - 1.5), max(0.0, radius - 1.5))
    painter.restore()

    paint_glass_rim(painter, rect, radius, dark, prism_alpha=24 if dark else 20, line_w=1.35)
    painter.restore()
