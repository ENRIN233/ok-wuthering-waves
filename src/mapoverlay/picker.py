"""放大的悬浮图左上角那张单子: 「全部标记」和有路线的套装, 点一下就换, 点右边的方框是几条一起走; 「加一套」弹出所有套装挑一个。

坐标都按 1440p 量, 和 editor 一样。点了什么由 target_at 说, 怎么做是 editor 的事。
"""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen, QPolygonF

from .draw import GOLD, INK, WHITE, draw_set, map_font
from .trails import ADD, PICK, SETS, USE, listing, name, picked, source
from .world import ALL

NEW, BLANK, CLOSE, SEARCH = 'new', 'blank', 'close', 'search'  # 加一套 / 空地方 / 关闭 / 搜索
ROW, PAD, MOST = 76, 10, 11  # 一条多高、四周留多少、最多露几条(再多滚轮翻)
WIDE, TICK = 340, 30  # 单子多宽、右边的方框多大
COLUMNS, CELL, HEAD = 10, 148, 66  # 所有套装: 一排几个、一格多高、上面那行字多高
GREY = QColor('#A9AFB9')
PLACEHOLDER = QColor('#7D8592')
BORDER = QColor(255, 255, 255, 51)  # 1px 细白边 rgba(255,255,255,0.20)
CENTER, MIDDLE = Qt.AlignmentFlag.AlignCenter, Qt.AlignmentFlag.AlignVCenter


def _hairline(color):
    pen = QPen(color, 1.0)
    pen.setCosmetic(True)
    return pen


class Picker:
    def __init__(self, worker, area):
        """area: 地图那块, 单子放在它的左上角。"""
        self.adding = False  # 在挑加哪一套
        self.query = ''  # 轻量文本搜索过滤
        self._worker, self._area = worker, area.adjusted(18, 18, -18, -18)
        self._first = 0  # 露出来的从第几条起

    def set_area(self, area):
        self._area = area.adjusted(18, 18, -18, -18)

    def close_adding(self):
        self.adding = False
        self.query = ''

    def add_query_text(self, text):
        if text:
            self.query = (self.query + text)[:32]

    def backspace_query(self):
        self.query = self.query[:-1]

    def filtered_sets(self):
        needle = self.query.strip().lower()
        if not needle:
            return list(SETS)
        return [set_id for set_id in SETS if needle in name(set_id).lower()]

    def _rows(self):
        """[(点了做什么, 哪一套, 哪来的, 几个点, 其中几个在这张地图)]。"""
        atlas = self._worker.atlas
        return [((USE, ALL), ALL, '', len(atlas.own(atlas.marks)), len(atlas.mine))] + [
            ((USE, row['id']), row['set'], source(row), row['count'], dict(row['maps']).get(atlas.map, 0))
            for row in listing(atlas)]

    def reset(self):
        """刚放大: 正在走的那条要露出来。"""
        self.close_adding()
        chosen = [row[0][1] for row in self._rows()].index(self._chosen()[0])
        self._first = max(0, chosen - MOST + 1)

    def scroll(self, steps):
        self._first = min(max(0, len(self._rows()) - MOST), max(0, self._first + steps))

    def _chosen(self):
        """选着哪几条的 id, 「全部标记」是 [ALL]。"""
        return picked(self._worker.atlas) or [ALL]

    def state(self):
        atlas = self._worker.atlas
        return self.adding, self.query, self._first, atlas.trails, atlas.trail, atlas.mix, atlas.map

    # --- 在哪 -------------------------------------------------------------------------

    def _list(self):
        """(整张单子, [(点了做什么, 位置, 那一条)])。最后是「加一套」。"""
        rows = self._rows()
        self._first = min(self._first, max(0, len(rows) - MOST))
        shown = [(row[0], row) for row in rows[self._first:self._first + MOST]] + [(NEW, None)]
        whole = QRectF(self._area.left(), self._area.top(), WIDE, len(shown) * ROW + 2 * PAD)
        return whole, [(target, QRectF(whole.left() + PAD, whole.top() + PAD + index * ROW, WIDE - 2 * PAD, ROW - 4), row)
                       for index, (target, row) in enumerate(shown)]

    def _ticks(self):
        """有点的套装路线右边的方框: [(点了做什么, 位置)]。"""
        return [((PICK, row[0][1]), QRectF(rect.right() - TICK - 12, rect.center().y() - TICK / 2, TICK, TICK))
                for _, rect, row in self._list()[1] if row and row[0][1] != ALL and row[3]]

    def _wall_layout(self):
        """(整块, [(点了做什么, 位置, 哪一套)], 关闭按钮矩形, 搜索框矩形)。"""
        left = self._area.left() + WIDE + 12
        avail_w = max(320.0, self._area.right() - left)
        cols = max(2, min(COLUMNS, int((avail_w - 2 * PAD) // 136)))
        sets = self.filtered_sets()
        lines = max(1, -(-len(sets) // cols))
        whole = QRectF(left, self._area.top(), avail_w, HEAD + lines * CELL + 8)
        close_rect = QRectF(whole.right() - 44 - 12, whole.top() + (HEAD - 38) / 2, 44, 38)
        search_w = min(300.0, max(150.0, avail_w * 0.28))
        search_rect = QRectF(close_rect.left() - search_w - 12, whole.top() + (HEAD - 38) / 2, search_w, 38)
        wide = (whole.width() - 2 * PAD) / cols
        places = [((ADD, set_id), QRectF(whole.left() + PAD + index % cols * wide + 4,
                                        whole.top() + HEAD + index // cols * CELL, wide - 8, CELL - 10), set_id)
                  for index, set_id in enumerate(sets)]
        return whole, places, close_rect, search_rect

    def _wall(self):
        """(整块, [(点了做什么, 位置, 哪一套)])。"""
        whole, places, _, _ = self._wall_layout()
        return whole, places

    def target_at(self, at):
        """at 指着什么: (USE, 路线) / (PICK, 路线) / (ADD, 套装) / NEW / CLOSE / SEARCH / BLANK; 不在这上面是 None。"""
        for target, rect in self._ticks():
            if rect.adjusted(-8, -16, 8, 16).contains(at):  # 方框小, 边上也算
                return target
        whole, places = self._list()
        if whole.contains(at):
            return next((target for target, rect, _ in places if rect.contains(at)), BLANK)
        if self.adding:
            wall_rect, wall_places, close_rect, search_rect = self._wall_layout()
            if wall_rect.contains(at):
                if close_rect.contains(at):
                    return CLOSE
                if search_rect.contains(at):
                    return SEARCH
                return next((target for target, rect, _ in wall_places if rect.contains(at)), BLANK)
        return None

    # --- 画 ---------------------------------------------------------------------------

    def paint(self, painter, hot):
        """hot: 鼠标指着的, 见 target_at。"""
        (whole, places), chosen = self._list(), self._chosen()
        self._board(painter, whole)
        for target, rect, row in places:
            mine = row is not None and row[0][1] in chosen
            self._plate(painter, rect, mine or target == NEW and self.adding, target == hot)
            if row is None:
                self._text(painter, rect, '+ 加一套', 24, GOLD if self.adding else QColor('#E6E9F0'), CENTER)
                continue
            _, set_id, origin, count, here = row
            draw_set(painter, set_id, QRectF(rect.left() + 8, rect.center().y() - 25, 50, 50))
            words = rect.adjusted(68, 0, 0, 0)
            self._text(painter, words.adjusted(0, 8, 0, -32), name(set_id), 23, WHITE, MIDDLE, mine)
            self._text(painter, words.adjusted(0, 38, 0, -8), f'{count} 个点' + f', 这里 {here}' * (here != count) + f' · {origin}' * bool(origin),
                       18, GREY, MIDDLE)
        for target, rect in self._ticks():
            self._tick(painter, rect, target[1] in chosen, target == hot)
        total = len(self._rows())
        if total > MOST:  # 还有没露出来的: 右边画一小条
            track = QRectF(whole.right() - 7, whole.top() + PAD, 3, MOST * ROW - 4)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 120))
            painter.drawRoundedRect(QRectF(track.left(), track.top() + track.height() * self._first / total, 3,
                                           track.height() * MOST / total), 1.5, 1.5)
        if self.adding:
            self._paint_wall(painter, hot)

    def _paint_wall(self, painter, hot):
        whole, places, close_rect, search_rect = self._wall_layout()
        mine = {row['set']: row['count'] for row in listing(self._worker.atlas) if not row['imported']}
        self._board(painter, whole)
        title_w = max(0.0, search_rect.left() - whole.left() - 36)
        painter.setFont(map_font(23))
        title = painter.fontMetrics().elidedText('选一套, 再按顺序点标记, 或者用全部标记',
                                                 Qt.TextElideMode.ElideRight, int(title_w))
        painter.setPen(GREY)
        painter.drawText(QRectF(whole.left() + 24, whole.top(), title_w, HEAD), MIDDLE, title)
        # 轻量搜索框
        painter.setPen(_hairline(QColor(255, 255, 255, 96 if hot == SEARCH or self.query else 46)))
        painter.setBrush(QColor(10, 12, 16, 220))
        painter.drawRoundedRect(search_rect, 8, 8)
        painter.setFont(map_font(20))
        painter.setPen(WHITE if self.query else PLACEHOLDER)
        shown_q = f'{self.query}▏' if self.query else '搜索套装…'
        elided_q = painter.fontMetrics().elidedText(shown_q, Qt.TextElideMode.ElideLeft,
                                                    max(10, int(search_rect.width() - 24)))
        painter.drawText(search_rect.adjusted(12, 0, -12, 0), MIDDLE, elided_q)
        # 右上角 × 关闭按钮
        painter.setPen(_hairline(QColor(255, 255, 255, 90 if hot == CLOSE else 48)))
        painter.setBrush(QColor(255, 255, 255, 38 if hot == CLOSE else 14))
        painter.drawRoundedRect(close_rect, 8, 8)
        painter.setPen(QPen(WHITE if hot == CLOSE else GREY, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        cx, cy, r = close_rect.center().x(), close_rect.center().y(), 7.5
        painter.drawLine(QPointF(cx - r, cy - r), QPointF(cx + r, cy + r))
        painter.drawLine(QPointF(cx + r, cy - r), QPointF(cx - r, cy + r))
        if not places:
            empty_rect = QRectF(whole.left() + PAD, whole.top() + HEAD, whole.width() - 2 * PAD, CELL)
            self._text(painter, empty_rect, '未找到匹配的套装', 22, GREY, CENTER)
            return
        for target, rect, set_id in places:
            self._plate(painter, rect, False, target == hot)
            painter.setOpacity(1 if set_id in mine else .55)
            draw_set(painter, set_id, QRectF(rect.center().x() - 34, rect.top() + 10, 68, 68))
            self._text(painter, QRectF(rect.left(), rect.top() + 82, rect.width(), 26), name(set_id), 18, WHITE, CENTER)
            painter.setOpacity(1)
            if mine.get(set_id):
                self._text(painter, QRectF(rect.left(), rect.top() + 108, rect.width(), 24), f'{mine[set_id]} 个点', 17,
                           GOLD, CENTER)

    @staticmethod
    def _board(painter, rect):
        painter.setPen(_hairline(BORDER))
        painter.setBrush(QColor(18, 21, 27, 244))
        painter.drawRoundedRect(rect, 14, 14)

    @staticmethod
    def _plate(painter, rect, chosen, hot):
        """一条、一格的底: 选中态 1px 细金边, 悬停 1px 白细边。"""
        if chosen or hot:
            painter.setPen(_hairline(QColor(255, 210, 74, 210) if chosen else QColor(255, 255, 255, 56)))
            painter.setBrush(QColor(255, 210, 74, 38) if chosen else QColor(255, 255, 255, 28))
            painter.drawRoundedRect(rect, 9, 9)

    @staticmethod
    def _tick(painter, rect, on, hot):
        """多选的方框, 选了的打勾。"""
        painter.setPen(_hairline(GOLD if on else QColor(255, 255, 255, 160 if hot else 110)))
        painter.setBrush(GOLD if on else QColor(255, 255, 255, 40 if hot else 14))
        painter.drawRoundedRect(rect, 6, 6)
        if on:
            painter.setPen(QPen(INK, 3.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPolyline(QPolygonF([rect.center() + QPointF(*at) for at in ((-7, 0), (-2, 6), (8, -6))]))

    @staticmethod
    def _text(painter, rect, text, size, color, align, bold=False):
        painter.setFont(map_font(size, bold))
        painter.setPen(color)
        painter.drawText(rect, align, text)
