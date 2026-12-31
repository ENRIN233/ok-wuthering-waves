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

from ok.ui.qt.kit.surface import snap_hairline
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


def frost_pixmap(source: QPixmap, *, dark: bool | None = None, blur_sigma: float = 8.0,
                 wash_alpha: float | None = None, sat_boost: float = 1.24) -> QPixmap:
    """Apply fast 4x-downsampled Gaussian blur + vibrancy wash (16x less math, identical soft look)."""
    if source.isNull():
        return source
    is_dark = theme.is_dark() if dark is None else bool(dark)
    dpr = max(1.0, float(source.devicePixelRatioF() or 1.0))
    if wash_alpha is None:
        wash_alpha = 0.58 if is_dark else 0.60
    if not _HAS_CV or reduced_transparency():
        out = QPixmap(source.size())
        out.setDevicePixelRatio(dpr)
        out.fill(QColor(24, 27, 38, 250) if is_dark else theme.color("surface"))
        return out

    bgr = _qimage_to_bgr(source.toImage())
    h, w = bgr.shape[:2]
    if h < 4 or w < 4:
        return source
    # 4x downsample cuts Gaussian + vibrancy/wash cost sharply while matching 2x spatial blur radius.
    scale = 4 if (w >= 24 and h >= 24) else 2
    sw, sh = max(2, w // scale), max(2, h // scale)
    small = cv2.resize(bgr, (sw, sh), interpolation=cv2.INTER_AREA)
    sigma = max(0.8, float(blur_sigma) * (2.0 / float(scale)))
    k = max(3, int(sigma * 3) | 1)
    bl = cv2.GaussianBlur(small, (k, k), sigma).astype(np.float32)

    # Apply vibrancy + porcelain/obsidian wash in compact 4x space before linear upscale.
    luma = (0.114 * bl[..., 0] + 0.587 * bl[..., 1] + 0.299 * bl[..., 2])[..., None]
    bl = np.clip(luma + (bl - luma) * float(sat_boost), 0.0, 255.0)

    if is_dark:
        wash_c = np.array([30, 24, 21], np.float32)
    else:
        alt = theme.color("surface_alt")
        wash_c = np.array([
            0.35 * alt.blue() + 0.65 * 255.0,
            0.35 * alt.green() + 0.65 * 255.0,
            0.35 * alt.red() + 0.65 * 255.0,
        ], np.float32)
    comp_small = np.clip(bl * (1.0 - float(wash_alpha)) + wash_c * float(wash_alpha), 0.0, 255.0).astype(np.uint8)
    comp = cv2.resize(comp_small, (w, h), interpolation=cv2.INTER_LINEAR)
    return _bgr_to_qpixmap(comp, dpr)


def grab_frosted_backdrop(anchor_widget: QWidget, target_global_rect: QRect, *,
                          dark: bool | None = None, blur_sigma: float = 8.0,
                          wash_alpha: float | None = None, sat_boost: float = 1.24,
                          exclude_widget: QWidget | None = None,
                          exclude_widgets=None) -> QPixmap | None:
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

    excluded = []
    if exclude_widget is not None:
        excluded.append(exclude_widget)
    if exclude_widgets:
        for w in exclude_widgets:
            if w is not None and all(w is not x for x in excluded):
                excluded.append(w)
    excluded_ids = {id(w) for w in excluded}

    # Build the render stack from deepest in-app ancestor to nearest panel.
    layers = []
    cur = local_win
    seen = set()
    while cur is not None and shiboken6.isValid(cur) and id(cur) not in seen:
        seen.add(id(cur))
        if id(cur) not in excluded_ids and cur.isVisible():
            layers.append(cur)
        parent = cur.parentWidget()
        cur = parent.window() if (parent is not None and parent is not cur) else None
    layers.reverse()
    if not layers:
        return None

    base_hidden = [w for w in excluded if shiboken6.isValid(w) and w.isVisible()]
    # Fast path: render at half logical resolution (4x fewer rasterized pixels; visually identical after blur).
    render_scale = 0.5 if (target_global_rect.width() >= 64 and target_global_rect.height() >= 64) else 1.0
    tw = max(2, round(target_global_rect.width() * dpr * render_scale))
    th = max(2, round(target_global_rect.height() * dpr * render_scale))
    canvas = QPixmap(tw, th)
    canvas.setDevicePixelRatio(dpr * render_scale)
    bg_token = "window" if theme.backdrop() == Backdrop.NONE else "sidebar"
    canvas.fill(theme.color(bg_token))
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

    # Blur directly in compact half-res space; Qt SmoothPixmapTransform upscales cleanly when drawing.
    return frost_pixmap(canvas, dark=is_dark, blur_sigma=blur_sigma * render_scale,
                        wash_alpha=wash_alpha, sat_boost=sat_boost)


def paint_glass_rim(painter: QPainter, rect: QRectF, radius: float, dark: bool, *,
                    prism_alpha: int | None = None, line_w: float = 1.0) -> None:
    """Paint a single crisp hairline glass boundary plus borderless upper-edge sheen (zero double stroke)."""
    del prism_alpha, line_w
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen_w, half = snap_hairline(painter)
    outer_rect = rect.adjusted(half, half, -half, -half)
    r = max(0.0, min(float(radius) - half, outer_rect.width() / 2.0, outer_rect.height() / 2.0))

    if not reduced_transparency():
        clip = QPainterPath()
        clip.addRoundedRect(outer_rect, r, r)
        painter.save()
        painter.setClipPath(clip)
        # Borderless upper-lip light wash only — never draws a second closed ring around corners.
        top_h = min(22.0, outer_rect.height() * 0.30)
        sheen = QLinearGradient(outer_rect.left(), outer_rect.top(),
                                outer_rect.left(), outer_rect.top() + top_h)
        sheen.setColorAt(0.0, QColor(255, 255, 255, 26 if dark else 110))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillRect(QRectF(outer_rect.left(), outer_rect.top(), outer_rect.width(), top_h), sheen)
        painter.restore()

    outer = QColor(255, 255, 255, 48) if dark else QColor(15, 23, 42, 46)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(outer, pen_w))
    painter.drawRoundedRect(outer_rect, r, r)
    painter.restore()


def paint_static_glass_capsule(painter: QPainter, rect: QRectF, dark: bool, *,
                               glow_tone: str | None = None) -> None:
    """Paint the 0 ms sculpted Liquid Glass capsule with 3-step shadow, soft sheen, and single hairline rim."""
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
        sheen.setColorAt(0.0, QColor(255, 255, 255, 30 if dark else 220))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillRect(QRectF(rect.left(), rect.top(), rect.width(), rect.height() * 0.48), sheen)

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

    # Borderless bottom shade wash (avoids a second rounded stroke along the curved ends).
    bot_h = rect.height() * 0.28
    bot_shade = QLinearGradient(rect.left(), rect.bottom() - bot_h, rect.left(), rect.bottom())
    bot_shade.setColorAt(0.0, QColor(0, 0, 0, 0))
    bot_shade.setColorAt(1.0, QColor(0, 0, 0, 56 if dark else 22))
    painter.fillRect(QRectF(rect.left(), rect.bottom() - bot_h, rect.width(), bot_h), bot_shade)
    painter.restore()

    paint_glass_rim(painter, rect, radius, dark)
    painter.restore()
