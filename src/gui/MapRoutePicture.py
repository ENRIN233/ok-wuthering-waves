"""一条路线整个画在地图上: 导入之前先看清楚走哪儿。底图用自带的(见 mapoverlay.base), 玩家自己扫的不用。"""
import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, QTimer, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QFrame, QHBoxLayout, QWidget

from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import theme
from src.gui.Background import Background
from src.mapoverlay import base, maps
from src.mapoverlay.world import SCALE

AROUND = 250  # 路线外面留多少米
CLOSEST = .7  # 1 米最多几个像素: 只有几个点的也不放太大
FAR = .15  # 两点隔得比图宽的这么多还远, 多半是传送过去的, 画淡一点的虚线
BEHIND, SHADE, LINE = QColor('#1B1E22'), QColor(0, 0, 0, 70), QColor('#F2C14E')
DOT, START, END = QColor('#FFFFFF'), QColor('#4CC38A'), QColor('#F87171')
ARROW_MIN_SEG = 38.0
ARROW_STEP = 110.0
FOOT = 34
RESIZE_DEBOUNCE_MS = 100


def fit(spots, width, height):
    """正好放下这些点: (左边是 x 几, 上边是 y 几, 1 米几个像素)。底下留出写字的一条。"""
    (left, right), (top, bottom) = ((min(places) - AROUND, max(places) + AROUND) for places in zip(*spots))
    height = max(1, height - FOOT)
    scale = min(width / (right - left), height / (bottom - top), CLOSEST)
    return (left + right - width / scale) / 2, (top + bottom - height / scale) / 2, scale


def ground(map_id, view, width, height, ratio):
    """view 见 fit。这一块底图, 没有自带底图的地方是 BEHIND。能在后台线程里画。"""
    left, top, scale = view
    wide, tall = round(width * ratio), round(height * ratio)
    image = np.full((tall, wide, 3), (BEHIND.blue(), BEHIND.green(), BEHIND.red()), np.uint8)
    under = base.of(map_id)
    if under is not None:
        picture, known = under.small(left * SCALE, top * SCALE, SCALE / scale / ratio, wide, tall)
        image[known > 0] = picture[known > 0]
    image = np.ascontiguousarray(image)
    picture = QImage(image.data, wide, tall, wide * 3, QImage.Format.Format_BGR888).copy()
    picture.setDevicePixelRatio(ratio)
    return picture


class RoutePicture(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._points, self._title, self._message = [], '', ''
        self._map, self._view, self._ground = maps.WORLD, None, None
        self._points_version = 0
        self._route_layer, self._route_key = None, None
        self._render_token = 0
        self._requested_size = None
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(RESIZE_DEBOUNCE_MS)
        self._resize_timer.timeout.connect(self._on_resize_timeout)
        self._background = Background(self)
        # 常暗半透明胶囊背板, 浅色主题下在暗底地图上也不割裂
        self.tabs_pill = QFrame(self)
        self.tabs_pill.setObjectName('routeMapTabsPill')
        self.tabs_pill.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        pill_layout = QHBoxLayout(self.tabs_pill)
        pill_layout.setContentsMargins(4, 4, 4, 4)
        pill_layout.setSpacing(0)
        self.tabs = TabStrip('pill', self.tabs_pill)
        pill_layout.addWidget(self.tabs)
        self.tabs_pill.move(10, 10)
        self.tabs_pill.hide()
        self._apply_tabs_pill_style()
        self.tabs.current_changed.connect(self._on_map_tab_changed)
        theme.changed.connect(self._on_theme)

    def _apply_tabs_pill_style(self):
        accent = theme.accent()
        accent_rgba = f'rgba({accent.red()}, {accent.green()}, {accent.blue()}, 210)'
        self.tabs_pill.setStyleSheet(
            'QFrame#routeMapTabsPill {'
            '  background: rgba(18, 20, 26, 210);'
            '  border: 1px solid rgba(255, 255, 255, 30);'
            '  border-radius: 12px;'
            '}'
            'TabStrip { background: transparent; border: 0; border-radius: 8px; }'
            'TabItem { background: transparent; border: 0; border-radius: 7px; }'
            'TabItem:hover { background: rgba(255, 255, 255, 24); }'
            'TabItem QLabel#tabText { color: rgba(242, 243, 247, 195); }'
            'TabItem QLabel#tabText[selected="true"] { color: #FFFFFF; font-weight: 600; }'
            'TabItem QLabel#tabCount { background: rgba(255, 255, 255, 28); color: rgba(242, 243, 247, 215); }'
            f'TabItem QLabel#tabCount[selected="true"] {{ background: {accent_rgba}; color: #FFFFFF; }}'
        )

    def _on_map_tab_changed(self, key):
        if key:
            self._show_map(int(key))

    def _on_theme(self):
        self._route_layer, self._route_key = None, None
        self._apply_tabs_pill_style()
        self.update()

    def _on_resize_timeout(self):
        if self._points:
            self._show_map(self._map)

    def show_message(self, text):
        """还没有路线可看: 正在下, 或者没下来。"""
        if self._resize_timer.isActive():
            self._resize_timer.stop()
        self._render_token += 1
        self._points_version += 1
        self._points, self._message, self._ground, self._view = [], text, None, None
        self._route_layer, self._route_key, self._requested_size = None, None, None
        self.tabs_pill.hide()
        self.update()

    def show_route(self, points, title):
        """points 见 trails.parse, title 写在底下。在好几张地图上的, 左上角能换着看, 先看点最多的。"""
        self._points_version += 1
        self._points, self._title, self._message = points, title, ''
        self._route_layer, self._route_key = None, None
        counts = {map_id: sum(point[4] == map_id for point in points) for map_id in {point[4] for point in points}}
        most = max(counts, key=counts.get)
        self.tabs_pill.hide()  # 露着的时候往里加, 大小会算早了
        self.tabs.blockSignals(True)
        self.tabs.clear()
        for map_id in sorted(counts, key=maps.rank):
            self.tabs.add_tab(str(map_id), maps.name(map_id), counts[map_id])
        self.tabs.set_current(str(most))
        self.tabs.blockSignals(False)
        self.tabs.adjustSize()
        self.tabs_pill.adjustSize()
        self.tabs_pill.setVisible(len(counts) > 1)
        if self.tabs_pill.isVisible():
            self.tabs_pill.raise_()
        self._show_map(most)

    def set_title(self, title):
        if title == self._title:
            return
        self._title = title
        if self._points and self.width() > 0 and self.height() > 0:
            self.update(0, max(0, self.height() - FOOT), self.width(), FOOT)
        else:
            self.update()

    def _show_map(self, map_id):
        if self._resize_timer.isActive():
            self._resize_timer.stop()
        self._map, self._ground = map_id, None
        self._render_token += 1
        token = self._render_token
        size = (self.width(), self.height())
        if size[0] <= 0 or size[1] <= 0 or not self._points:
            self._view = None
            self._requested_size = None
            self.update()
            return
        ratio = self.devicePixelRatioF()
        self._requested_size = size
        view = self._view = fit(self._spots(), *size)

        def done(picture, error):
            if token == self._render_token and error is None:  # 等的时候没换成别的或过期
                self._ground = picture
                self.update()

        self._background.run(lambda: ground(map_id, view, *size, ratio), done)
        self.update()

    def _spots(self):
        return [point[:2] for point in self._points if point[4] == self._map]

    def resizeEvent(self, event):
        super().resizeEvent(event)
        size = (self.width(), self.height())
        if self._points and size != self._requested_size:
            self._render_token += 1
            self._ground = None
            self._view = fit(self._spots(), *size) if size[0] > 0 and size[1] > 0 else None
            self._requested_size = None
            self._resize_timer.start()

    def _ensure_route_layer(self):
        width, height = self.width(), self.height()
        if width <= 0 or height <= 0 or not self._points or self._view is None:
            return None
        ratio = self.devicePixelRatioF()
        key = (self._points_version, self._map, self._view, width, height, round(ratio, 3),
               theme.is_dark(), theme.accent().rgba())
        if self._route_layer is not None and self._route_key == key:
            return self._route_layer
        pixmap = QPixmap(max(1, round(width * ratio)), max(1, round(height * ratio)))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_route(painter)
        painter.end()
        self._route_layer = pixmap
        self._route_key = key
        return pixmap

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        corners, whole = QPainterPath(), QRectF(self.rect())
        corners.addRoundedRect(whole, 8, 8)
        painter.setClipPath(corners)
        painter.fillRect(whole, BEHIND)
        font = painter.font()
        font.setPixelSize(12)
        painter.setFont(font)
        if self._points:
            if self._ground is not None:
                painter.drawImage(QPointF(0, 0), self._ground)
                painter.fillRect(whole, SHADE)
            layer = self._ensure_route_layer()
            if layer is not None:
                painter.drawPixmap(QPointF(0, 0), layer)
            foot = QRectF(0, self.height() - FOOT, self.width(), FOOT)
            painter.fillRect(foot, QColor(0, 0, 0, 165))
            spots_count = len(self._spots()) if self._view is not None else 0
            legend_w = 0
            if spots_count > 0:
                items = [(START, '起点')] + ([(END, '终点')] if spots_count > 1 else [])
                fm = painter.fontMetrics()
                rx = float(self.width() - 12)
                for color, caption in reversed(items):
                    cw = fm.horizontalAdvance(caption)
                    rx -= cw
                    painter.setPen(QColor(235, 238, 244, 225))
                    painter.drawText(QRectF(rx, foot.top(), cw, foot.height()), Qt.AlignmentFlag.AlignVCenter, caption)
                    rx -= 13
                    painter.setPen(QPen(BEHIND, 1))
                    painter.setBrush(color)
                    painter.drawEllipse(QPointF(rx + 4, foot.center().y()), 4.0, 4.0)
                    rx -= 10
                legend_w = round(self.width() - rx) + 6
            painter.setPen(DOT)
            title_w = max(20, self.width() - 24 - legend_w)
            text = painter.fontMetrics().elidedText(self._title, Qt.TextElideMode.ElideRight, title_w)
            painter.drawText(foot.adjusted(12, 0, -(12 + legend_w), 0), Qt.AlignmentFlag.AlignVCenter, text)
        else:
            painter.setPen(theme.color('text_secondary') if theme.is_dark() else QColor('#A6A6B3'))
            painter.drawText(whole.adjusted(30, 0, -30, 0), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                             self._message)
        painter.end()

    @staticmethod
    def _draw_direction_arrow(painter, start, end, length):
        angle = math.degrees(math.atan2(end.y() - start.y(), end.x() - start.x()))
        count = 1 if length < ARROW_STEP * 1.8 else min(3, int(length // ARROW_STEP))
        arrow = QPolygonF([QPointF(4.8, 0), QPointF(-3.4, -3.6), QPointF(-1.4, 0), QPointF(-3.4, 3.6)])
        for idx in range(1, count + 1):
            t = idx / (count + 1)
            pos = QPointF(start.x() + (end.x() - start.x()) * t, start.y() + (end.y() - start.y()) * t)
            painter.save()
            painter.translate(pos)
            painter.rotate(angle)
            painter.setPen(QPen(BEHIND, 1.0))
            painter.setBrush(LINE)
            painter.drawPolygon(arrow)
            painter.restore()

    def _paint_route(self, painter):
        left, top, scale = self._view
        spots = [QPointF((x - left) * scale, (y - top) * scale) for x, y in self._spots()]
        if not spots:
            return
        near, far = QPen(LINE, 2.2), QPen(QColor(LINE.red(), LINE.green(), LINE.blue(), 110), 1.2, Qt.PenStyle.DashLine)
        far_limit = self.width() * FAR
        for start, end in zip(spots, spots[1:]):
            dist = math.dist(start.toTuple(), end.toTuple())
            is_far = dist > far_limit
            painter.setPen(far if is_far else near)
            painter.drawLine(start, end)
            if not is_far and dist >= ARROW_MIN_SEG:
                self._draw_direction_arrow(painter, start, end, dist)
        painter.setPen(QPen(BEHIND, 1.1))
        painter.setBrush(DOT)
        for spot in spots[1:-1]:
            painter.drawEllipse(spot, 2.8, 2.8)
        if len(spots) > 1:
            painter.setPen(QPen(BEHIND, 1.2))
            painter.setBrush(END)
            painter.drawEllipse(spots[-1], 5.0, 5.0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(DOT)
            painter.drawEllipse(spots[-1], 1.8, 1.8)
        painter.setPen(QPen(BEHIND, 1.2))
        painter.setBrush(START)
        painter.drawEllipse(spots[0], 5.8, 5.8)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(DOT)
        painter.drawEllipse(spots[0], 2.0, 2.0)
