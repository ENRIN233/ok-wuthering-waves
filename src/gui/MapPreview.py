"""「悬浮大地图」页左边的效果预览: 一块真的游戏地图, 只有地图, 没有角色、队伍和特征码。

路线、箭头和真的是同一套画法; 拖缩放、透明度, 开关路线时马上跟着变。
"""
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QSizePolicy, QWidget

from src.mapoverlay import ASSETS, CURSOR, DEFAULTS, FRAME_SIZE, HEIGHT, OPACITY, ROUTE, SCALE
from src.mapoverlay.arrow import draw_player
from src.mapoverlay.draw import GOLD, INK, WHITE, _disc, _faded, draw_route, draw_status

MAX_WIDTH = 1100
MAP_FILE = ASSETS / 'preview_map.jpg'  # 1 米 1 像素, 图的正中就是 CENTER
CENTER = 11450, -4690  # 角色站的地方
HEADING = 200
# 图上那些自定义标记离角色多远(米), 按路线先后排
MARKS = ((-182, -73), (-82, -153), (15, -107), (70, -155), (118, -125), (115, -25), (259, -277), (370, -43), (406, 30),
         (481, 152), (586, 403), (279, 594), (-112, 579), (-466, 585), (-370, 547))
TALL = FRAME_SIZE[1] * HEIGHT  # 和真的框一样高, 字和序号才一样大
WIDE = TALL * 16 / 9
BEHIND = QColor('#242A31')  # 地图后面垫的颜色, 透明度才看得出来


@lru_cache(maxsize=1)
def _map():
    return QPixmap(str(MAP_FILE))


class Preview(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = dict(DEFAULTS)
        self._route = [(number, x, y, 0) for number, (x, y) in enumerate(MARKS, 1)], []
        self._base_cache_key = None
        self._base_cache_pixmap = None
        self._frame_cache_key = None
        self._frame_cache_pixmap = None
        self.setMaximumWidth(MAX_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(320)

    def show_settings(self, settings):
        if settings != self.settings:
            self.settings = dict(settings)
            self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setFixedHeight(round(self.width() * TALL / WIDE))

    def _ensure_base_map(self, zoom, ratio):
        """按缩放倍率与 DPR 缓存静底图切片, 避免拖透明度或开关光标时重复采样原图。"""
        width, height = max(1, round(WIDE * ratio)), max(1, round(TALL * ratio))
        key = (round(float(zoom), 4), round(float(ratio), 3))
        if self._base_cache_pixmap is not None and self._base_cache_key == key:
            return self._base_cache_pixmap
        picture = _map()
        frame = QRectF(0, 0, WIDE, TALL)
        seen = QRectF(QPointF(0, 0), frame.size() / zoom)
        seen.moveCenter(QRectF(picture.rect()).center())
        cached = QPixmap(width, height)
        cached.setDevicePixelRatio(ratio)
        cached.fill(Qt.GlobalColor.transparent)
        p = QPainter(cached)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(frame, picture, seen)
        p.end()
        self._base_cache_key = key
        self._base_cache_pixmap = cached
        return cached

    def _ensure_frame(self):
        width, height = self.width(), self.height()
        if width <= 0 or height <= 0:
            return None
        ratio = max(1.0, float(self.devicePixelRatioF()))
        scale = float(self.settings.get(SCALE, DEFAULTS[SCALE]))
        opacity = float(self.settings.get(OPACITY, DEFAULTS[OPACITY]))
        route_on = bool(self.settings.get(ROUTE, DEFAULTS[ROUTE]))
        cursor_on = bool(self.settings.get(CURSOR, DEFAULTS[CURSOR]))
        key = (width, height, round(ratio, 3), round(scale, 4), round(opacity, 3), route_on, cursor_on)
        if self._frame_cache_pixmap is not None and self._frame_cache_key == key:
            return self._frame_cache_pixmap
        pixmap = QPixmap(max(1, round(width * ratio)), max(1, round(height * ratio)))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        corners = QPainterPath()
        corners.addRoundedRect(QRectF(0, 0, width, height), 10, 10)
        painter.setClipPath(corners)
        painter.fillRect(QRectF(0, 0, width, height), BEHIND)
        painter.scale(width / WIDE, height / TALL)
        self._paint_overlay(painter, QRectF(0, 0, WIDE, TALL), ratio, scale, opacity, route_on, cursor_on)
        painter.end()
        self._frame_cache_key = key
        self._frame_cache_pixmap = pixmap
        return pixmap

    def paintEvent(self, _event):
        frame = self._ensure_frame()
        if frame is None:
            return
        painter = QPainter(self)
        painter.drawPixmap(QPointF(0, 0), frame)
        painter.end()

    def _draw_sample_cursor(self, painter, target):
        """联动 CURSOR 开关的示例准星, 复用与真实光标一致的金白圆环视觉语言。"""
        stem_top = QPointF(target.x(), target.y() - 78)
        painter.save()
        # Ground reticle ring
        painter.setPen(QPen(_faded(INK, 0.7), 5.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(target, 20, 11)
        painter.setPen(QPen(GOLD, 2.4))
        painter.drawEllipse(target, 20, 11)
        # Crosshair ticks
        painter.setPen(QPen(WHITE, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for dx, dy in ((-28, 0), (28, 0)):
            painter.drawLine(QPointF(target.x() + dx * 0.68, target.y()), QPointF(target.x() + dx, target.y()))
        # Vertical stem fade
        grad = QLinearGradient(stem_top, target)
        grad.setColorAt(0.0, GOLD)
        grad.setColorAt(1.0, _faded(GOLD, 0.25))
        painter.setPen(QPen(grad, 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(stem_top + QPointF(0, 18), target - QPointF(0, 6))
        _disc(painter, stem_top, 18, '1', GOLD, INK, WHITE, 2.6)
        painter.restore()

    def _paint_overlay(self, painter, frame, ratio, zoom, opacity, route_on, cursor_on):
        def to_frame(x, y):
            return frame.center() + QPointF(x, y) * zoom

        base_map = self._ensure_base_map(zoom, ratio)
        painter.setOpacity(opacity)
        painter.drawPixmap(QPointF(0, 0), base_map)
        painter.setOpacity(1.0)
        if route_on:
            draw_route(painter, self._route, frame.center(), to_frame, frame, 1, (0, 0))
            if cursor_on:
                target = to_frame(*MARKS[0])
                if frame.contains(target):
                    self._draw_sample_cursor(painter, target)
        draw_player(painter, frame.center(), 1, HEADING)
        draw_status(painter, frame, 1, '{}, {}'.format(*CENTER))
