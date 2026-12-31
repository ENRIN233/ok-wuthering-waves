"""「悬浮大地图」页的「路线工坊」窗口: 左边挑套装, 右边是别人分享的路线, 选一条先在地图上看清楚, 再导入。

列表和下载在 src/mapoverlay/workshop.py, 预览在 MapRoutePicture。
"""
import time
from collections import Counter

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QCheckBox, QFrame, QHBoxLayout, QScrollArea,
                               QSizePolicy, QVBoxLayout, QWidget)

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.components import SearchInput
from ok.ui.qt.kit.dialogs import Dialog
from ok.ui.qt.kit.feedback import ProgressRing, show_toast
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.theme import theme
from src.gui.Background import Background
from src.gui.MapRoutePicture import RoutePicture
from src.mapoverlay import workshop
from src.mapoverlay.draw import draw_set
from src.mapoverlay.trails import SETS, name, where

WIDE, SETS_WIDE = 920, 200
SHORTEST, TALLEST, AROUND = 440, 640, 220  # 中间那块多高; 窗口比它高多少
ROW_TALL, SET_TALL, GAP = 62, 40, 8
FILTER_BAR_H, ACTION_BAR_H = 36, 44
ROUTES_RATIO = 0.36  # 固定列表/预览上下比例, 切套装不跳动


def day(seconds):
    """今年的不写年。"""
    when = time.localtime(seconds)
    return time.strftime('%m-%d' if when.tm_year == time.localtime().tm_year else '%Y-%m-%d', when)


def signature(row):
    """谁做的、第几版。"""
    return ' '.join(filter(None, (row['author'] or '没署名', row['version'] and f"v{row['version']}")))


def _font(painter, pixels, bold=False):
    font = painter.font()
    font.setPixelSize(pixels)
    font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    painter.setFont(font)


class Choice(QAbstractButton):
    """列表里的一行, 点了就选中它; 画的时候只当普通的字, 别人写了什么都不会当成网页。"""

    def __init__(self, tall, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedHeight(tall)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        theme.changed.connect(self.update)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        self.paint_frame(painter, QRectF(self.rect()).adjusted(1, 1, -1, -1))
        self.paint_inside(painter)
        painter.end()

    def paint_frame(self, painter, rect):
        accent = theme.color('accent')
        if self.isChecked():
            painter.setPen(QPen(accent, 1.6))
            accent.setAlpha(26)
            painter.setBrush(accent)
        else:
            active = self.underMouse() or self.hasFocus()
            painter.setPen(QPen(theme.color('border_strong' if active else 'border'), 1))
        painter.drawRoundedRect(rect, 8, 8)


class SetChoice(Choice):
    def __init__(self, set_id, count, parent=None):
        super().__init__(SET_TALL, parent)
        self.set_id, self.count = set_id, count
        self.setText(f'{name(set_id)} {count} 条')  # 只给读屏

    def paint_frame(self, painter, rect):
        if self.isChecked() or self.underMouse() or self.hasFocus():
            super().paint_frame(painter, rect)

    def paint_inside(self, painter):
        draw_set(painter, self.set_id, QRectF(9, (SET_TALL - 26) / 2, 26, 26), theme.color('text'))
        line = QRectF(self.rect()).adjusted(45, 0, -12, 0)
        _font(painter, 13, self.isChecked())
        painter.setPen(theme.color('text'))
        painter.drawText(line, Qt.AlignmentFlag.AlignVCenter, name(self.set_id))
        _font(painter, 12)
        painter.setPen(theme.color('text_tertiary'))
        painter.drawText(line, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, str(self.count))


class RouteChoice(Choice):
    """一条路线; 主导入操作固定在预览底栏, 列表内只轻量标示「已导入」。"""

    def __init__(self, row, parent=None):
        super().__init__(ROW_TALL, parent)
        self.row = row
        self.imported = False
        self.details = ' · '.join(filter(None, (f"{row['count']} 个点", where(row['maps']), day(row['time']))))
        self.setText(f"{signature(row)} {self.details} {row['note']}")

    def set_imported(self, imported):
        imported = bool(imported)
        if imported != self.imported:
            self.imported = imported
            self.update()

    def paint_inside(self, painter):
        badge_w = 56 if self.imported else 0
        room = max(40, self.width() - 26 - badge_w)
        top = 10 if self.row['note'] else 20
        _font(painter, 13, True)
        painter.setPen(theme.color('text'))
        author = painter.fontMetrics().elidedText(self.row['author'] or '没署名', Qt.TextElideMode.ElideRight, room // 2)
        painter.drawText(QRectF(14, top, room, 20), Qt.AlignmentFlag.AlignVCenter, author)
        used = painter.fontMetrics().horizontalAdvance(author) + 9
        _font(painter, 12)
        painter.setPen(theme.color('text_tertiary'))
        version = self.row['version'] and f"v{self.row['version']}"
        for text, left, wide, y in ((' · '.join(filter(None, (version, self.details))), 14 + used, max(0, room - used), top),
                                    (self.row['note'], 14, room, 32)):
            text = painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, int(wide))
            painter.drawText(QRectF(left, y, wide, 20), Qt.AlignmentFlag.AlignVCenter, text)
            painter.setPen(theme.color('text_secondary'))
        if self.imported:
            _font(painter, 11, True)
            badge = QRectF(self.width() - 62, (self.height() - 22) / 2, 48, 22)
            bg = QColor(theme.color('success'))
            bg.setAlpha(30 if theme.is_dark() else 22)
            edge = QColor(theme.color('success'))
            edge.setAlpha(110)
            painter.setBrush(bg)
            painter.setPen(QPen(edge, 1))
            painter.drawRoundedRect(badge, 6, 6)
            painter.setPen(theme.color('success'))
            painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, '已导入')


class Column(QScrollArea):
    """一列 Choice, 装不下就滚动; 一次只选一个。"""

    def __init__(self, gap, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        contents = QWidget()
        contents.setObjectName('scrollContents')
        self.setWidget(contents)
        self.column = QVBoxLayout(contents)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.column.setSpacing(gap)
        self.column.addStretch(1)
        self.group = QButtonGroup(self)
        self.choices = []

    def show_choices(self, choices):
        for choice in self.choices:
            self.group.removeButton(choice)
            self.column.removeWidget(choice)
            choice.hide()
            choice.deleteLater()
        self.choices = choices
        for index, choice in enumerate(choices):
            self.group.addButton(choice)
            self.column.insertWidget(index, choice)
        self.verticalScrollBar().setValue(0)


class RouteWorkshop(Dialog):
    def __init__(self, parent, rows, set_id, have, bring):
        """rows 见 workshop.fetch_routes, 不能是空的; set_id: 先看哪一套, 工坊里没有就看第一套。

        have(data): 这条是不是已经有了; bring(data): 导入, 返回存没存上。data 见 workshop.download。
        """
        super().__init__(parent, '路线工坊', ok_text='关闭', width=WIDE)
        self.set_cancel_visible(False)
        self.ok_button.set_variant('secondary')
        self._rows, self._have, self._bring = rows, have, bring
        self._files, self._here = {}, set()  # 下好的: 文件名 -> data; 已经有了的文件名
        self._inflight = set()  # 请求去重: 正在下载的文件名
        self._errors = {}  # 文件名 -> 最近一次错误文本
        self._current_set = None
        self._background = Background(self)
        self._tall = min(TALLEST, max(SHORTEST, parent.window().height() - AROUND))

        # 固定上下比例, 避免切换套装时列表与预览跳动
        content_h = self._tall - FILTER_BAR_H - ACTION_BAR_H - GAP * 2
        self._routes_h = max(ROW_TALL * 2 + GAP, round(content_h * ROUTES_RATIO))
        self._picture_h = max(180, content_h - self._routes_h)

        self.sets = Column(4)
        self.sets.setFixedSize(SETS_WIDE, self._tall)

        filter_bar = QHBoxLayout()
        filter_bar.setContentsMargins(0, 0, 0, 0)
        filter_bar.setSpacing(10)
        self.search_input = SearchInput('搜索作者、说明、地图…', debounce_ms=120)
        self.search_input.setFixedHeight(FILTER_BAR_H - 2)
        self.search_input.query_changed.connect(self._on_filter_changed)
        self.only_new_check = QCheckBox('仅看未导入')
        self.only_new_check.toggled.connect(self._on_filter_changed)
        filter_bar.addWidget(self.search_input, 1)
        filter_bar.addWidget(self.only_new_check)

        self.routes = Column(GAP)
        self.routes.setFixedHeight(self._routes_h)
        self.picture = RoutePicture()
        self.picture.setFixedHeight(self._picture_h)

        self.action_bar = QFrame()
        self.action_bar.setFixedHeight(ACTION_BAR_H)
        action_layout = QHBoxLayout(self.action_bar)
        action_layout.setContentsMargins(4, 4, 0, 0)
        action_layout.setSpacing(10)
        self.download_ring = ProgressRing(16)
        self.download_ring.hide()
        self.action_status = Label('', 'secondary', tabular=True)
        self.action_status.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.retry_button = Button('重试', icon='refresh')
        self.retry_button.hide()
        self.retry_button.clicked.connect(self._retry_current)
        self.import_button = Button('导入路线', icon='download', variant='primary')
        self.import_button.setEnabled(False)
        self.import_button.clicked.connect(self._import_current)
        action_layout.addWidget(self.download_ring)
        action_layout.addWidget(self.action_status, 1)
        action_layout.addWidget(self.retry_button)
        action_layout.addWidget(self.import_button)

        right = QVBoxLayout()
        right.setSpacing(GAP)
        right.addLayout(filter_bar)
        right.addWidget(self.routes)
        right.addWidget(self.picture)
        right.addWidget(self.action_bar)
        body = QHBoxLayout()
        body.setSpacing(16)
        body.addWidget(self.sets)
        body.addLayout(right, 1)
        self.body.addLayout(body)

        counts, order = Counter(row['set'] for row in rows), list(SETS)
        choices = [SetChoice(number, counts[number]) for number in sorted(counts, key=lambda number: (-counts[number], order.index(number)))]
        for choice in choices:
            choice.clicked.connect(lambda _=False, number=choice.set_id: self._show_set(number))
        self.sets.show_choices(choices)
        first = next((choice for choice in choices if choice.set_id == set_id), choices[0] if choices else None)
        if first is not None:
            first.setChecked(True)
            self._show_set(first.set_id)
        else:
            self._sync_action_bar(None)
            self.picture.show_message('工坊里还没有路线')

    def _matches_filter(self, row):
        if self.only_new_check.isChecked() and row['file'] in self._here:
            return False
        query = self.search_input.text().strip().lower()
        if not query:
            return True
        haystack = ' '.join((
            row.get('author') or '',
            row.get('note') or '',
            row.get('version') or '',
            signature(row),
            name(row['set']),
            where(row['maps']),
        )).lower()
        return query in haystack

    def _on_filter_changed(self, *_):
        if self._current_set is not None:
            self._show_set(self._current_set)

    def _show_set(self, set_id):
        self._current_set = set_id
        prev = self._current()
        prev_file = prev.row['file'] if prev is not None else None
        filtered = [row for row in self._rows if row['set'] == set_id and self._matches_filter(row)]
        choices = [RouteChoice(row) for row in filtered]
        for choice in choices:
            choice.set_imported(choice.row['file'] in self._here)
            choice.clicked.connect(lambda _=False, choice=choice: self._show_route(choice))
        self.routes.show_choices(choices)
        if not choices:
            self.picture.show_message('没有符合筛选条件的路线')
            self._sync_action_bar(None)
            return
        selected = next((c for c in choices if c.row['file'] == prev_file), choices[0])
        selected.setChecked(True)
        self._show_route(selected)

    def _current(self):
        return next((choice for choice in self.routes.choices if choice.isChecked()), None)

    def _sync_action_bar(self, choice):
        if choice is None:
            self.download_ring.hide()
            self.retry_button.hide()
            self.import_button.setText('导入路线')
            self.import_button.setEnabled(False)
            self.action_status.setText('未选择路线')
            return
        row = choice.row
        key = row['file']
        if key in self._files:
            have = key in self._here
            self.download_ring.hide()
            self.retry_button.hide()
            self.import_button.setText('已导入' if have else '导入路线')
            self.import_button.setEnabled(not have)
            self.action_status.setText(f"{signature(row)} · {row['count']} 个点" + ('（已在本地）' if have else ''))
        elif key in self._inflight:
            self.download_ring.show()
            self.retry_button.hide()
            self.import_button.setText('导入路线')
            self.import_button.setEnabled(False)
            self.action_status.setText('正在下载路线预览…')
        elif key in self._errors:
            self.download_ring.hide()
            self.retry_button.show()
            self.import_button.setText('导入路线')
            self.import_button.setEnabled(False)
            self.action_status.setText(self._errors[key])
        else:
            self.download_ring.hide()
            self.retry_button.hide()
            self.import_button.setText('导入路线')
            self.import_button.setEnabled(False)
            self.action_status.setText('等待下载…')

    def _show_route(self, choice, *, force=False):
        row = choice.row
        key = row['file']
        if key in self._files:
            self._show_data(choice)
            return
        if key in self._inflight:
            self.picture.show_message('正在下载…')
            self._sync_action_bar(choice)
            return
        if key in self._errors and not force:
            self.picture.show_message(self._errors[key])
            self._sync_action_bar(choice)
            return
        self._errors.pop(key, None)
        self._inflight.add(key)
        self.picture.show_message('正在下载…')
        self._sync_action_bar(choice)

        def done(data, error):
            self._inflight.discard(key)
            if error is None:
                self._files[key] = data
                if self._have(data):
                    self._here.add(key)
                    for item in self.routes.choices:
                        if item.row['file'] == key:
                            item.set_imported(True)
                    if self.only_new_check.isChecked() and key in self._here:
                        self._show_set(self._current_set)
                        return
            else:
                self._errors[key] = str(error)
            now = self._current()
            if now is None or now.row['file'] != key:  # 等的时候点了别的或列表已变
                return
            if error is None:
                self._show_data(now)
            else:
                self.picture.show_message(str(error))
                self._sync_action_bar(now)

        self._background.run(lambda: workshop.download(row), done)

    def _show_data(self, choice):
        row = choice.row
        choice.set_imported(row['file'] in self._here)
        self.picture.show_route(self._files[row['file']]['points'],
                                f"{name(row['set'])} · {signature(row)} · {row['count']} 个点")
        self._sync_action_bar(choice)

    def _retry_current(self):
        choice = self._current()
        if choice is not None:
            self._show_route(choice, force=True)

    def _import_current(self):
        choice = self._current()
        if choice is not None and choice.row['file'] in self._files:
            self._import(choice.row)

    def _import(self, row):
        key = row['file']
        data = self._files.get(key)
        if data is None or key in self._here:
            return
        if self._bring(data):
            self._here.add(key)
            for item in self.routes.choices:
                if item.row['file'] == key:
                    item.set_imported(True)
            now = self._current()
            if now is not None and now.row['file'] == key:
                self._sync_action_bar(now)
            if self.only_new_check.isChecked():
                self._show_set(self._current_set)
            show_toast(self, f"{name(row['set'])}, {row['count']} 个点", title='已导入', tone='success')
