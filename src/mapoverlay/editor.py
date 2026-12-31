"""按热键放大、能用鼠标点的悬浮图: 标高低、排先后、删标记, 按住标记拖到别处, 左上角换套装路线(见 picker); 点「挪位置」还能把平时那个框拖到别处,
拖它的四个角调大小。

平时那个框点得穿; 这个正相反, 盖满整个游戏画面并把焦点抢过来, 点击、滚轮、按键都落在它身上, 漏不到游戏里。
要退出时, 等 Esc、Ctrl、Alt 和鼠标键都松开了才把焦点还给游戏, 不让游戏收到半截按键。切到别的窗口就自己收起来。
点一下只是把要做的事交给后台线程(见 Worker.edit), 做完了这里跟着变。

界面的坐标都按 1440p 量, 画的时候再缩放。
"""
import ctypes
import math
import time
from ctypes import wintypes
from typing import NamedTuple

import cv2
import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from . import (ABOVE, BELOW, DEFAULTS, FRAME_SIZE, HEIGHT, LEFT, OPACITY, ROUTE, SCALE, SCALE_RANGE, SIZE, TOP,
               grab)
from .draw import (GOLD, HANDLE, LEVEL_COLORS, WHITE, draw_editing, draw_handle, draw_overlay, draw_status,
                   draw_walking, level_triangle, map_font)
from .edits import AUTO, DELETE, DOWN, FLAT, PLACE, TURN, UNDO, UP
from .picker import BLANK, CLOSE, NEW, SEARCH, Picker
from .place import NEEDED, drag_corner, frame_box
from .route import by_hand, groups
from .trails import ADD, FILL
from .world import MIX
from .world import SCALE as MAP_SCALE
from .world import TILE, real

EDIT_KEYS = ('E', 0x45), ('P', 0x50)  # 和 Ctrl+Alt 一起按, 前面的被别的软件占了就用后面的
FRAME_MS = 33
FOCUS_SECONDS = .6  # 这么久还抢不到焦点就算了
# 鼠标左右中键、Ctrl、Alt、Esc 和上面的热键: 都松开了才还给游戏
HELD_KEYS = (0x01, 0x02, 0x04, 0x11, 0x12, 0x1B, *(key for _, key in EDIT_KEYS))

MAP = QRectF(330, 190, 1900, 1080)
BAR = QRectF(330, 96, 1900, 82)
LEAVE, MOVE, HOME, MARK = 'leave', 'move', 'home', 'mark'  # 回到游戏 / 挪位置 / 放回原处 / 回去标标记
# 平时那个框的四个角: 在不在(右边, 下边)
CORNERS = {'left top': (False, False), 'right top': (True, False), 'left bottom': (False, True),
           'right bottom': (True, True)}


def _button(x, width):
    return QRectF(x, BAR.top() + 13, width, 56)


# (做什么, 字, 位置); 前五个是工具, 选中一个再去点标记
TOOLS = ((UP, '地上', _button(356, 150)), (DOWN, '地下', _button(520, 150)), (FLAT, '不标', _button(684, 150)),
         (TURN, '排路线', _button(848, 160)), (DELETE, '删', _button(1022, 100)))
LEAVE_BUTTON = LEAVE, '回到游戏', _button(1982, 230)
ACTIONS = ((MOVE, '挪位置', _button(1540, 136)), (AUTO, '改回自动', _button(1690, 150)), (UNDO, '撤回', _button(1854, 104)),
           LEAVE_BUTTON)
PLACING = (HOME, '放回原处', _button(1640, 150)), (MARK, '标标记', _button(1804, 154)), LEAVE_BUTTON  # 挪位置的时候
BUTTONS = {what: rect for what, _, rect in TOOLS + ACTIONS + PLACING}
HINTS = {UP: '点标记, 标成地上', DOWN: '点标记, 标成地下', FLAT: '点标记, 去掉地上地下',
         TURN: '按顺序点标记, 没点到的接在后面', DELETE: '点一下就删, 游戏里的不会动'}
HINT_AGAIN = '再点一下, 这个就不排了'
# 走套装路线的时候, 不一样的几句
TRAIL_HINTS = {TURN: '按顺序点标记, 没点的不走', AUTO: '从离你最近的走起, 就近排',
               DELETE: '所有路线里都删, 游戏里的不会动'}
TRAIL_AGAIN, TRAIL_AUTO = '再点一下, 从这条里拿掉', '自动排'
MIX_TURN = '加减点要先只选一套'  # 几条一起走, 「排路线」用不了
FILL_TEXT, FILL_HINT = '用全部标记', '整批归这套, 先后和高低不变'  # 这条还没有点, 「自动排」换成它
MOVE_HINT = '拖空地看别处, 滚轮缩放, 按住标记能拖到别处'
CARRY_HINT = '挪了 {:.0f} 米, 松手放下, Esc 不挪'
PLACE_HINT, NO_MARKS_HINT = '拖动方框, 拖角调大小, 会让开小地图和坐标', '还没有标记, 先在游戏里开一次大地图'
REACH = 26  # 离标记这么近算指着它
CORNER_REACH = 36  # 离角上的手柄这么近算按着它
DRAG = 6  # 按着动了这么多才算拖
CARRY = 10  # 按着标记动了这么多才算拖它: 点的时候手会抖
PANEL_BORDER = QColor(255, 255, 255, 41)  # 1px rgba(255,255,255,0.16)
NEEDED_LABELS = ('小地图禁区', '坐标禁区', '缩放条禁区')
TOOL_KEYS = {Qt.Key.Key_1: UP, Qt.Key.Key_2: DOWN, Qt.Key.Key_3: FLAT, Qt.Key.Key_4: TURN, Qt.Key.Key_5: DELETE}
REBOUND_TAU = 0.09


def compute_layout(view_w, view_h):
    """按窗口实际逻辑宽/高(以 1440 高度为单位)动态计算地图和工具栏布局。"""
    content_w = max(920.0, min(view_w - 64.0, 1900.0 if view_w <= 2560.0 else 2200.0))
    left = (view_w - content_w) / 2.0
    bar_top = max(24.0, min(96.0, view_h * (96.0 / HEIGHT)))
    bar_h = 82.0
    map_top = bar_top + bar_h + 12.0
    map_h = max(320.0, min(view_h - map_top - 48.0, 1080.0))
    bar_rect = QRectF(left, bar_top, content_w, bar_h)
    map_rect = QRectF(left, map_top, content_w, map_h)
    btn_top = bar_top + 13.0
    btn_h = 56.0
    k = min(1.0, (content_w - 68.0) / 1480.0)
    gap = 14.0 * k
    tool_specs = ((UP, '地上', 150.0), (DOWN, '地下', 150.0), (FLAT, '不标', 150.0),
                  (TURN, '排路线', 160.0), (DELETE, '删', 100.0))
    x = left + 26.0 * k
    tools = []
    for what, text, base_w in tool_specs:
        w = base_w * k
        tools.append((what, text, QRectF(x, btn_top, w, btn_h)))
        x += w + gap

    def pack_right(specs):
        rx = bar_rect.right() - 28.0 * k
        items = []
        for what, text, base_w in reversed(specs):
            w = base_w * k
            rx -= w
            items.append((what, text, QRectF(rx, btn_top, w, btn_h)))
            rx -= gap
        return tuple(reversed(items))

    actions = pack_right(((MOVE, '挪位置', 136.0), (AUTO, '改回自动', 150.0), (UNDO, '撤回', 104.0),
                          (LEAVE, '回到游戏', 230.0)))
    placing = pack_right(((HOME, '放回原处', 150.0), (MARK, '标标记', 154.0), (LEAVE, '回到游戏', 230.0)))
    return map_rect, bar_rect, tuple(tools), actions, placing

user32 = ctypes.WinDLL('user32', use_last_error=True)
user32.GetForegroundWindow.restype = wintypes.HWND
user32.ClipCursor.argtypes = [ctypes.POINTER(wintypes.RECT)]
user32.GetAsyncKeyState.argtypes, user32.GetAsyncKeyState.restype = [ctypes.c_int], ctypes.c_short
for _name in ('SetForegroundWindow', 'IsWindow', 'IsIconic'):
    getattr(user32, _name).argtypes = [wintypes.HWND]


class Spot(NamedTuple):
    mark: dict
    number: int | None  # 第几个走, 没排上是 None
    reached: bool


def chains(pieces, order, reached):
    """一片(见 route.groups)一条: ([Spot 按先后, 没排上的在最后], 角色是不是在这片)。order: 角色这片现在的路线。"""
    found = []
    for piece in pieces:
        marks = {mark['id']: mark for mark in piece}
        ordered = [mark['id'] for mark in by_hand(piece)]
        ordered += [number for number in order if number in marks and not marks[number]['turn']]
        rest = marks.keys() - set(ordered)
        found.append(([Spot(marks[number], place, number in reached) for place, number in enumerate(ordered, 1)]
                      + [Spot(marks[number], None, number in reached) for number in sorted(rest)],
                      any(number in marks for number in order)))
    return found


class Ground:
    """底图一块块缩到用得着的大小存着, 拼成盖住框的整图再贴(分开贴会露缝); 走出、拖出这些块才重拼。

    clear: 没有底图的地方是透明的, 不涂 BLANK; most: 存着的超过这么多块, 就只留框里的。
    """

    BLANK = np.uint8([34, 30, 26])  # BGR

    def __init__(self, clear=False, most=200):
        self._clear, self._most = clear, most
        self._key = self._span = self._picture = None
        self._pieces = {}

    def _piece(self, world, x, y, step, covered):
        if (x, y) not in self._pieces:
            image, tier = world.read(x * TILE, y * TILE, TILE, TILE)
            world.cover(image, x * TILE, y * TILE, covered)
            image[tier == 0] = 0 if self._clear else self.BLANK
            if self._clear:
                image = np.dstack([image, (tier > 0).astype(np.uint8) * 255])
            size = TILE // step
            self._pieces[x, y] = image if step == 1 else cv2.resize(image, (size, size), interpolation=cv2.INTER_AREA)
        return self._pieces[x, y]

    def paint(self, painter, key, world, frame, center, zoom, covered=()):
        """key: 底图换了、变了它就不一样; center: 框正中的世界坐标; zoom: 1 米几个像素; covered: 见 world.Atlas.covered。"""
        step = max(size for size in (1, 2, 4) if size == 1 or size <= MAP_SCALE / zoom)
        if self._key != (key, step, covered):
            self._key, self._span, self._pieces = (key, step, covered), None, {}
        tile = TILE / MAP_SCALE * zoom  # 一块在屏幕上多大
        middle = np.asarray(center) * MAP_SCALE / TILE
        half = np.array([frame.width(), frame.height()]) / tile / 2
        (left, top), (right, bottom) = (np.floor(middle + side * half).astype(int) for side in (-1, 1))
        if self._span != (left, top, right, bottom):
            self._span = left, top, right, bottom
            if len(self._pieces) > self._most:
                self._pieces = {at: piece for at, piece in self._pieces.items()
                                if left <= at[0] <= right and top <= at[1] <= bottom}
            pixels = np.vstack([np.hstack([self._piece(world, x, y, step, covered) for x in range(left, right + 1)])
                                for y in range(top, bottom + 1)])
            kind = QImage.Format.Format_ARGB32_Premultiplied if self._clear else QImage.Format.Format_BGR888
            picture = QImage(pixels.data, pixels.shape[1], pixels.shape[0], pixels.shape[1] * pixels.shape[2], kind)
            self._picture = picture.copy() if self._clear else picture.convertToFormat(QImage.Format.Format_RGB32)
        corner = frame.center() + QPointF(left - middle[0], top - middle[1]) * tile
        painter.drawImage(QRectF(corner.x(), corner.y(), (right - left + 1) * tile, (bottom - top + 1) * tile),
                          self._picture)


class Editor(QWidget):
    """moved: 平时那个框挪好、调好大小了, 新的在 settings 里。"""

    moved = Signal()

    def __init__(self, worker, settings):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.tool = UP  # 下次放大还是上次用的那个
        self.placing = False  # 在挪平时那个框, 不是在标标记
        self._worker, self._settings = worker, settings
        self._map_rect, self._bar_rect, self._tools, self._actions, self._placing_buttons = (
            MAP, BAR, TOOLS, ACTIONS, PLACING)
        self._layout_size = (2560.0, float(HEIGHT))
        self._picker = Picker(worker, self._map_rect)
        self._trail = None  # 刚才在走哪条
        self._game = None
        self._focused = self._leaving = False
        self._opened_at = 0
        self._scale = 1.0
        self._center, self._zoom = np.zeros(2), 1.0
        self._bounds_cache = None
        self._rebounding = False
        self._rebound_at = None
        self._ground = Ground()
        self._pieces = None, []  # (照这份标记分的, 一片片的标记)
        self._press = None  # 按下的 (键, 位置, 按在哪, 见 _target_at, 左键按着标记就是 (标记, 离它的正中多远))
        self._panning = False
        self._carried = None  # 正拖着的、刚放下的标记 (id, x, y, 放下时的那份标记), 还拖着最后一样是 None
        self._start = None  # 按下时平时那个框在哪
        self._moved = False  # 框动过, 还没说
        self._pointer = None
        self._drawn = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    # --- 放大和收回 -------------------------------------------------------------------

    def toggle(self):
        if self._worker.editing:
            self._leaving = True
        else:
            self.open()

    def open(self):
        worker = self._worker
        if not worker.rect:  # 游戏不在前台
            return
        worker.start_edit()
        self.placing = not worker.atlas.here  # 没有标记就只能挪位置
        self._game, self._opened_at = worker.game, time.time()
        self._focused = self._leaving = self._panning = self._rebounding = False
        self._press = self._pointer = self._drawn = self._carried = self._bounds_cache = self._rebound_at = None
        first = next(map(real, worker.atlas.here), (0, 0))
        self._center = np.array(worker.position or first, float)
        self._zoom = self._settings[SCALE]
        self._trail = worker.atlas.trail
        self._picker.reset()
        self._place(worker.rect)
        self.show()
        self.repaint()  # 透明的窗口画过才接得住点击
        self._take_focus()
        self._timer.start(FRAME_MS)

    def _place(self, rect):
        self._scale = rect[3] / HEIGHT
        if self.geometry().getRect() != tuple(rect):
            self.setGeometry(*rect)
        self._update_layout()

    def _update_layout(self):
        if self._scale <= 0 or self.width() <= 0 or self.height() <= 0:
            return
        vw, vh = self.width() / self._scale, self.height() / self._scale
        if abs(vw - self._layout_size[0]) < 1.0 and abs(vh - self._layout_size[1]) < 1.0:
            return
        self._layout_size = (vw, vh)
        self._map_rect, self._bar_rect, self._tools, self._actions, self._placing_buttons = compute_layout(vw, vh)
        self._picker.set_area(self._map_rect)

    def _take_focus(self):
        user32.SetForegroundWindow(int(self.winId()))
        self.raise_()
        self.setFocus()

    def finish(self, back=True):
        """收起来; back: 焦点还给游戏。"""
        if not self._worker.editing:
            return
        self._timer.stop()
        self._tell_moved()
        if back and user32.IsWindow(self._game):
            user32.SetForegroundWindow(self._game)
        self.hide()
        self._ground = Ground()  # 几十兆, 平时不占着
        self._worker.finish_edit()

    def closeEvent(self, event):
        """Alt+F4 也只是收起来。"""
        event.ignore()
        self._leaving = True

    def _tick(self):
        front = user32.GetForegroundWindow()
        if front == int(self.winId()):
            if not self._focused:
                self._focused = True
                user32.ClipCursor(None)  # 游戏把鼠标锁在窗口正中, 放开
        elif self._focused:
            if front:  # 切到别的窗口去了
                self.finish(back=False)
                return
        elif time.time() - self._opened_at > FOCUS_SECONDS:
            self.finish(back=False)
            self._worker.message = time.time() + 4, '鼠标没放出来, 请再按一次'
            return
        else:
            self._take_focus()
        if not user32.IsWindow(self._game) or user32.IsIconic(self._game):
            self.finish(back=False)
            return
        if self._leaving and not any(user32.GetAsyncKeyState(key) & 0x8000 for key in HELD_KEYS):
            self.finish()
            return
        rect = grab.client_rect(self._game)
        if grab.supported(*rect[2:]):
            self._place(rect)
        self._step_rebound()
        self._refresh()

    # --- 图上有什么 -------------------------------------------------------------------

    def _world_bounds(self):
        worker, atlas = self._worker, self._worker.atlas
        key = (worker.cleared, atlas.index, atlas.current.version, worker.marks, worker.position is not None)
        if self._bounds_cache is not None and self._bounds_cache[0] == key:
            return self._bounds_cache[1]
        points = [center for _, center in atlas.current.places()]
        half_tile = TILE / MAP_SCALE / 2.0
        xs, ys = [], []
        if points:
            xs.extend((min(p[0] for p in points) - half_tile, max(p[0] for p in points) + half_tile))
            ys.extend((min(p[1] for p in points) - half_tile, max(p[1] for p in points) + half_tile))
        for mark in atlas.here:
            mx, my = real(mark)
            xs.append(mx)
            ys.append(my)
        if worker.position is not None:
            xs.append(worker.position[0])
            ys.append(worker.position[1])
        bounds = (min(xs) - 80.0, min(ys) - 80.0, max(xs) + 80.0, max(ys) + 80.0) if xs and ys else None
        self._bounds_cache = (key, bounds)
        return bounds

    def _apply_pan_delta(self, delta_world):
        candidate = self._center - delta_world
        bounds = self._world_bounds()
        if bounds is None:
            self._center = candidate
            return
        min_x, min_y, max_x, max_y = bounds
        view_w = self._map_rect.width() / max(0.01, self._zoom)
        view_h = self._map_rect.height() / max(0.01, self._zoom)
        soft_x = min(400.0, max(120.0, view_w * 0.28))
        soft_y = min(400.0, max(120.0, view_h * 0.28))
        out = []
        for cur, raw, lo, hi, soft in ((self._center[0], candidate[0], min_x, max_x, soft_x),
                                       (self._center[1], candidate[1], min_y, max_y, soft_y)):
            if raw < lo and raw < cur:
                val = cur + (raw - cur) * 0.35
            elif raw > hi and raw > cur:
                val = cur + (raw - cur) * 0.35
            else:
                val = raw
            out.append(min(hi + soft, max(lo - soft, val)))
        self._center = np.array(out, float)

    def _maybe_rebound(self):
        bounds = self._world_bounds()
        if bounds is None:
            self._rebounding = False
            return
        min_x, min_y, max_x, max_y = bounds
        clamped = np.array([min(max_x, max(min_x, self._center[0])),
                            min(max_y, max(min_y, self._center[1]))], float)
        if np.hypot(*(clamped - self._center)) > 0.5:
            self._rebounding = True
            self._rebound_at = time.perf_counter()
        else:
            self._rebounding = False

    def _step_rebound(self):
        if not self._rebounding or self._panning:
            return
        bounds = self._world_bounds()
        if bounds is None:
            self._rebounding = False
            return
        now = time.perf_counter()
        dt = 0.0 if self._rebound_at is None else min(0.25, max(0.0, now - self._rebound_at))
        self._rebound_at = now
        min_x, min_y, max_x, max_y = bounds
        target = np.array([min(max_x, max(min_x, self._center[0])),
                           min(max_y, max(min_y, self._center[1]))], float)
        diff = target - self._center
        if float(np.hypot(*diff)) < 0.8:
            self._center = target
            self._rebounding = False
        else:
            self._center = self._center + diff * (1.0 - math.exp(-dt / REBOUND_TAU))

    def _refresh(self):
        worker = self._worker
        if worker.atlas.trail != self._trail:
            self._trail = worker.atlas.trail
            self._look_at_trail()
        if self._carried and not self._carrying() and self._carried[3] is not worker.marks:
            self._carried = None  # 放下的那步做完了
        state = (worker.marks, worker.route.order, len(worker.route.reached), worker.edits.can_undo, self.tool,
                 tuple(self._center), self._zoom, self._hot(), self._carried and self._carried[:3], self.size(), self.placing, self._box(),
                 self._picker.state())
        if state != self._drawn:
            self._drawn = state
            self.update()

    def _look_at_trail(self):
        """换了路线: 它的点一个都不在框里, 就挪到最近的那个。"""
        stops = [real(mark) for mark in self._worker.marks if mark['turn']]
        frame = QRectF(QPointF(0, 0), self._frame().size())
        if self._worker.atlas.walking and stops and not any(frame.contains(self._to_frame(*stop)) for stop in stops):
            self._center = np.array(min(stops, key=lambda stop: math.dist(self._center, stop)), float)

    def _groups(self):
        marks = self._worker.marks
        if self._pieces[0] is not marks:
            self._pieces = marks, groups(marks)
        return self._pieces[1]

    def _arranged_here(self):
        """框里这一片手动排过的标记。"""
        def away(piece):
            return min(math.dist(self._center, real(mark)) for mark in piece)

        return [mark['id'] for mark in by_hand(min(self._groups(), key=away, default=[]))]

    def _frame(self):
        """地图那块, 物理像素。"""
        return QRectF(self._map_rect.topLeft() * self._scale, self._map_rect.size() * self._scale)

    def _box(self):
        """平时那个框现在在哪, 物理像素。"""
        return QRectF(*frame_box(self._settings, self.width(), self.height()))

    def _handles(self):
        """[(哪个角, 手柄正中)], 物理像素; 框贴着画面边时往里收, 整个都看得见。"""
        box, edge = self._box(), (HANDLE + 4) * self._scale
        return [(what, QPointF(min(self.width() - edge, max(edge, box.right() if right else box.left())),
                               min(self.height() - edge, max(edge, box.bottom() if below else box.top()))))
                for what, (right, below) in CORNERS.items()]

    def _corner_at(self, at):
        return next((what for what, center in self._handles()
                     if math.dist(at.toTuple(), center.toTuple()) <= CORNER_REACH * self._scale), None)

    def _to_frame(self, x, y):
        """世界坐标 -> 在地图那块里的位置。"""
        middle, zoom = self._map_rect.size() * self._scale / 2, self._zoom * self._scale
        return QPointF(middle.width() + (x - self._center[0]) * zoom, middle.height() + (y - self._center[1]) * zoom)

    def _to_world(self, at):
        """窗口里的位置 -> 世界坐标 (x, y)。"""
        return tuple(map(float, self._center + np.array((at - self._frame().center()).toTuple()) / (self._zoom * self._scale)))

    def _mark_at(self, at):
        """at: 窗口里的位置。指着的标记, 没有是 None。"""
        inside = (at - self._frame().topLeft()).toTuple()

        def away(mark):
            return math.dist(inside, self._to_frame(*real(mark)).toTuple())

        mark = min(self._worker.marks, key=away, default=None)
        return mark if mark and away(mark) <= REACH * self._scale else None

    def _button_at(self, at):
        return next((what for what, _, rect in self._buttons() if rect.contains(at / self._scale)), None)

    def _buttons(self):
        return self._placing_buttons if self.placing else self._tools + self._actions

    def _target_at(self, at):
        """指着哪: 按钮、'map'、'box'、CORNERS 里的、单子上的(见 Picker.target_at) 或 None。"""
        if self.placing:  # 框拖到按钮底下时, 按的是按钮
            return self._button_at(at) or self._corner_at(at) or ('box' if self._box().contains(at) else None)
        if self._frame().contains(at):
            return self._picker.target_at(at / self._scale) or 'map'
        return self._button_at(at)

    def _under(self, at):
        """和 _target_at 一样, 但正拖着框或角就还是它: 到头了鼠标会跑到外面去。"""
        held = self._press and self._press[2]
        return held if held == 'box' or held in CORNERS else self._target_at(at)

    def _hot(self):
        """鼠标指着什么: (能点的, 标记 id)。"""
        at = self._pointer
        if at is None or self._panning:
            return None, None
        if self._carrying():
            return None, self._carried[0]
        target = self._under(at)
        mark = self._mark_at(at) if target == 'map' and not self._picker.adding else None
        return target if target not in ('map', 'box', BLANK) else None, mark and mark['id']

    def _empty_trail(self):
        """正在走的套装路线还一个点都没有: 是它, 不然是 None。"""
        trail = self._worker.atlas.walking
        return trail if trail and not trail['stops'] and not trail['imported'] else None

    def _usable(self, what):
        if what == AUTO and self._empty_trail():
            return bool(self._worker.atlas.own(self._worker.atlas.marks))
        if what == AUTO:  # 套装路线要有三个才谈得上怎么排
            return len(self._arranged_here()) > (2 if self._worker.atlas.walking else 0)
        if what == MARK:
            return bool(self._worker.atlas.here)
        if what == TURN:
            return self._worker.atlas.trail != MIX
        if what in (CLOSE, SEARCH):
            return True
        return what != UNDO or self._worker.edits.can_undo

    # --- 拖标记 -----------------------------------------------------------------------

    def _carrying(self):
        return bool(self._carried) and self._carried[3] is None

    def _carry(self, at):
        """at: 鼠标在窗口里的位置。抓着标记的哪里就还是哪里; 拖不出地图那块。"""
        mark, grip = self._press[3]
        frame, at = self._frame(), at - grip
        at = QPointF(min(frame.right(), max(frame.left(), at.x())), min(frame.bottom(), max(frame.top(), at.y())))
        self._carried = mark['id'], *self._to_world(at), None

    def _pieces_now(self):
        """见 _groups; 拖着的那个在拖到的地方。"""
        if not self._carried:
            return self._groups()
        number, x, y, _ = self._carried
        return [[{**mark, 'spot': [x, y, None]} if mark['id'] == number else mark for mark in piece]
                for piece in self._groups()]

    # --- 挪平时那个框、调大小 ---------------------------------------------------------

    def _move_box(self, left, top, size=None):
        """left、top: 占画面的比例, 出了画面的拉回来; size: 见 SIZE, 不给就不变。"""
        settings = self._settings
        settings[SIZE] = round(size or settings[SIZE], 4)
        for key, value, share in ((LEFT, left, FRAME_SIZE[0]), (TOP, top, FRAME_SIZE[1])):
            settings[key] = round(min(1 - share * settings[SIZE], max(0.0, value)), 4)
        self._moved = True

    def _drag_corner(self, corner, pulled):
        """corner: 见 CORNERS; pulled: 从按下起鼠标动了多少。"""
        start, (right, below) = self._start, corner
        target = QPointF(start.right() if right else start.left(), start.bottom() if below else start.top()) + pulled
        self._move_box(*drag_corner(start.getRect(), corner, target.toTuple(), self.width(), self.height()))

    def _tell_moved(self):
        if self._moved:
            self._moved = False
            self.moved.emit()

    # --- 鼠标和键盘: 一样都不往外传 ---------------------------------------------------

    def inputMethodEvent(self, event):
        if self._picker.adding and event.commitString():
            self._picker.add_query_text(event.commitString())
            self._refresh()

    def keyPressEvent(self, event):
        key, mods = event.key(), event.modifiers()
        if key == Qt.Key.Key_Escape and self._carrying():  # 只是不挪了; 松手前别的都不算
            self._carried, self._press = None, (*self._press[:2], None, None)
            self._point()
            self._refresh()
            return
        if key == Qt.Key.Key_Z and (mods & Qt.KeyboardModifier.ControlModifier) and not self.placing:
            if self._usable(UNDO):
                self._worker.edit(UNDO)
                self._refresh()
            return
        if self._picker.adding:
            if key == Qt.Key.Key_Escape and not event.isAutoRepeat():
                self._picker.close_adding()
                self._refresh()
            elif key == Qt.Key.Key_Backspace:
                self._picker.backspace_query()
                self._refresh()
            elif (event.text() and event.text().isprintable()
                  and not (mods & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
                                   | Qt.KeyboardModifier.MetaModifier))):
                self._picker.add_query_text(event.text())
                self._refresh()
            return
        if key == Qt.Key.Key_Escape and not event.isAutoRepeat():
            self._leaving = True
        elif key in TOOL_KEYS and not self.placing and not (mods & (Qt.KeyboardModifier.ControlModifier
                                                                    | Qt.KeyboardModifier.AltModifier)):
            tool = TOOL_KEYS[key]
            if self._usable(tool):
                self.tool = tool
                self._refresh()
        elif key == Qt.Key.Key_Space and not self.placing and not event.isAutoRepeat():
            target = self._worker.position or next(map(real, self._worker.atlas.here), None)
            if target is not None:
                self._center = np.array(target, float)
                self._rebounding = False
                self._refresh()

    def keyReleaseEvent(self, _event):
        pass

    def mousePressEvent(self, event):
        at = event.position()
        if self._press is None:
            target = self._target_at(at)
            left = event.button() == Qt.MouseButton.LeftButton and target == 'map' and not self._picker.adding
            mark = self._mark_at(at) if left else None
            grip = mark and at - self._frame().topLeft() - self._to_frame(*real(mark))
            self._press = event.button(), at, target, mark and (mark, grip)
            self._start = self._box()

    mouseDoubleClickEvent = mousePressEvent  # 点得快时第二下来的是双击

    def mouseMoveEvent(self, event):
        at, self._pointer = event.position(), event.position()
        if self._press and self._press[3]:
            if self._carrying() or math.dist(at.toTuple(), self._press[1].toTuple()) > CARRY * self._scale:
                self._carry(at)
        elif self._press and self._press[2] == 'map':
            button, start, target, _ = self._press
            if self._panning or math.dist(at.toTuple(), start.toTuple()) > DRAG * self._scale:
                self._panning = True
                self._rebounding = False
                self._apply_pan_delta(np.array((at - start).toTuple()) / (self._zoom * self._scale))
                self._press = button, at, target, None
        elif self._press and self._press[2] == 'box':
            corner = self._start.topLeft() + at - self._press[1]
            self._move_box(corner.x() / self.width(), corner.y() / self.height())
        elif self._press and self._press[2] in CORNERS:
            self._drag_corner(CORNERS[self._press[2]], at - self._press[1])
        self._point()
        self._refresh()

    def mouseReleaseEvent(self, event):
        if self._press is None or event.button() != self._press[0]:
            return
        (button, _, target, held), panned, carrying = self._press, self._panning, self._carrying()
        self._press, self._panning, self._pointer = None, False, event.position()
        self._tell_moved()
        if carrying and self._leaving:
            self._carried = None
        elif carrying:
            number, x, y, _ = self._carried
            self._carried = number, x, y, self._worker.marks
            self._worker.edit(PLACE, (number, x, y))
        elif button == Qt.MouseButton.LeftButton and not self._leaving and not panned:
            if target == 'map' and self._picker.adding:  # 点到外面: 不加了
                self._picker.close_adding()
            elif target == 'map':
                if held:
                    self._worker.edit(self.tool, held[0]['id'])
            elif target and target == self._target_at(event.position()):
                self._click(target)
        if panned:
            self._maybe_rebound()
        self._point()
        self._refresh()

    def wheelEvent(self, event):
        """指着的地方不动, 往里往外缩放; 指着单子就翻单子。"""
        at, target = event.position(), self._target_at(event.position())
        if target != 'map' and not self.placing and self._frame().contains(at):
            self._picker.scroll(-1 if event.angleDelta().y() > 0 else 1)
            self._refresh()
        elif target == 'map':
            away = np.array((at - self._frame().center()).toTuple()) / self._scale
            before = self._zoom
            self._zoom = min(SCALE_RANGE[1], max(SCALE_RANGE[0], before * 1.15 ** (event.angleDelta().y() / 120)))
            self._center = self._center + away / before - away / self._zoom
            self._maybe_rebound()
            if self._carrying():
                self._carry(at)
            self._refresh()

    def leaveEvent(self, _event):
        self._pointer = None
        self._refresh()

    def _click(self, what):
        if not self._usable(what):
            return
        if what == LEAVE:
            self._leaving = True
        elif what in (MOVE, MARK):
            self.placing = what == MOVE
        elif what == HOME:
            self._move_box(DEFAULTS[LEFT], DEFAULTS[TOP])
            self._tell_moved()
        elif what == AUTO and self._empty_trail():
            self._worker.edit(FILL, [self._empty_trail()['set'], False])
        elif what == AUTO:
            self._worker.edit(AUTO, self._arranged_here())
        elif what == UNDO:
            self._worker.edit(UNDO)
        elif what == NEW:
            if self._picker.adding:
                self._picker.close_adding()
            else:
                self._picker.adding = True
        elif what == CLOSE:
            self._picker.close_adding()
        elif what == SEARCH:
            return
        elif isinstance(what, tuple):  # 换一条、加一套
            self._picker.close_adding()
            self._worker.edit(*what)
            if what[0] == ADD:
                self.tool = TURN
        elif what in HINTS:
            self.tool = what

    def _point(self):
        button, mark = self._hot()
        shape = Qt.CursorShape.ArrowCursor
        if self._panning or self._carrying():
            shape = Qt.CursorShape.ClosedHandCursor
        elif button in CORNERS:
            right, below = CORNERS[button]
            shape = Qt.CursorShape.SizeFDiagCursor if right == below else Qt.CursorShape.SizeBDiagCursor
        elif self.placing and self._pointer is not None and self._under(self._pointer) == 'box':
            shape = Qt.CursorShape.SizeAllCursor
        elif button == SEARCH:
            shape = Qt.CursorShape.IBeamCursor
        elif mark is not None or button and self._usable(button):
            shape = Qt.CursorShape.PointingHandCursor
        if self.cursor().shape() != shape:
            self.setCursor(shape)

    # --- 画 ---------------------------------------------------------------------------

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.Antialiasing)
        # 整个画面都要有点颜色: 全透明的地方点得穿
        painter.fillRect(self.rect(), QColor(0, 0, 0, 120))
        button, mark = self._hot()
        painter.save()
        if self.placing:
            self._paint_box(painter)
        else:
            self._paint_map(painter, mark)
        painter.restore()
        if self.placing:
            self._paint_needed_zones(painter)
        # 容器边框收敛为 1px rgba(255,255,255,0.16), 不再用粗金框
        painter.setPen(QPen(PANEL_BORDER, 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(self._box() if self.placing else self._frame())
        painter.scale(self._scale, self._scale)
        if self.placing:
            for what, center in self._handles():
                right, below = CORNERS[what]
                draw_handle(painter, center / self._scale, right == below, what == button)
        self._paint_bar(painter, button, mark)
        if not self.placing:
            self._picker.paint(painter, button)
        painter.end()

    def _paint_map(self, painter, hover):
        worker, atlas = self._worker, self._worker.atlas
        area = self._frame()
        painter.setClipRect(area)
        painter.translate(area.topLeft())
        frame = QRectF(QPointF(0, 0), area.size())
        self._ground.paint(painter, (worker.cleared, atlas.index, atlas.current.version), atlas.current, frame,
                           self._center, self._zoom * self._scale, atlas.left_behind)
        player = worker.position and (self._to_frame(*worker.position), worker.heading)
        draw_editing(painter, chains(self._pieces_now(), worker.route.order, worker.route.reached), player, self._to_frame,
                     frame, 1.15 * self._scale, hover)
        draw_status(painter, frame, self._scale, self._map_hint())

    def _map_hint(self):
        if not self._carrying():
            return MOVE_HINT
        return CARRY_HINT.format(math.dist(self._carried[1:3], real(self._press[3][0])))

    def _paint_box(self, painter):
        """平时那个框, 样子也照平时的, 好看清挡住了什么。"""
        worker, atlas, box = self._worker, self._worker.atlas, self._box()
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.fillRect(box, QColor(0, 0, 0, 1))  # 后面的游戏不压暗, 又接得住点击
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        painter.setClipRect(box)
        painter.translate(box.topLeft())
        frame = QRectF(QPointF(0, 0), box.size())
        if worker.position is not None:
            zoom = self._settings[SCALE] * self._scale
            middle = np.array(worker.position, float)
            painter.setOpacity(self._settings[OPACITY])
            self._ground.paint(painter, (worker.cleared, atlas.index, atlas.current.version), atlas.current, frame, middle,
                               zoom, atlas.covered)
            painter.setOpacity(1)
            draw_overlay(painter, atlas.shown, worker.showing.view if self._settings[ROUTE] else None, frame.center(),
                         lambda x, y: frame.center() + QPointF(x - middle[0], y - middle[1]) * zoom, frame, self._scale,
                         worker.position, worker.heading)
            draw_walking(painter, atlas.walking if self._settings[ROUTE] else None, self._scale)

    def _paint_needed_zones(self, painter):
        """「挪位置」模式下用低对比斜线虚框标出 NEEDED 禁区(小地图/坐标/缩放条)。"""
        scale = self._scale
        step = max(10.0, 14.0 * scale)
        for label, (left, top, wide, high) in zip(NEEDED_LABELS, NEEDED):
            zone = QRectF(left * scale, top * scale, wide * scale, high * scale)
            painter.save()
            painter.setClipRect(zone)
            painter.fillRect(zone, QColor(255, 255, 255, 16))
            painter.setPen(QPen(QColor(255, 255, 255, 34), 1.0))
            d = -zone.height()
            while d < zone.width():
                painter.drawLine(QPointF(zone.left() + d, zone.top()),
                                 QPointF(zone.left() + d + zone.height(), zone.bottom()))
                d += step
            painter.restore()
            dash_pen = QPen(QColor(255, 255, 255, 92), 1.0, Qt.PenStyle.DashLine)
            painter.setPen(dash_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(zone)
            if zone.height() >= 20 and zone.width() >= 56:
                painter.setFont(map_font(max(11, 14 * scale)))
                painter.setPen(QColor(220, 224, 232, 160))
                painter.drawText(zone.adjusted(6, 0, -6, 0), Qt.AlignmentFlag.AlignCenter, label)

    def _paint_bar(self, painter, hot, hover):
        trail = self._worker.atlas.walking
        auto, auto_hint = (FILL_TEXT, FILL_HINT) if self._empty_trail() else (TRAIL_AUTO, TRAIL_HINTS[AUTO])
        hairline = 1.0 / max(0.1, self._scale)
        painter.setPen(QPen(PANEL_BORDER, hairline))
        painter.setBrush(QColor(18, 21, 27, 238))
        painter.drawRoundedRect(self._bar_rect, 14, 14)
        for what, text, rect in self._buttons():
            chosen, usable = what == self.tool, self._usable(what)
            painter.setOpacity(1 if usable else .4)
            if what != LEAVE or what == hot:
                painter.setPen(QPen(GOLD, 2) if chosen else QPen(PANEL_BORDER, hairline))
                painter.setBrush(QColor(255, 210, 74, 48) if chosen
                                 else QColor(255, 255, 255, 44 if usable and what == hot else 18))
                painter.drawRoundedRect(rect, 9, 9)
            self._paint_text(painter, what, auto if trail and what == AUTO else text, rect, chosen)
        painter.setOpacity(1)
        again = self.tool == TURN and hover not in self._worker.route.reached and any(
            mark['id'] == hover and mark['turn'] for mark in self._worker.marks)
        painter.setFont(map_font(23))
        painter.setPen(QColor('#C9CCD3'))
        hints = {**HINTS, **TRAIL_HINTS} if trail else HINTS
        hint = (TRAIL_AGAIN if trail else HINT_AGAIN) if again else hints[self.tool]
        if self.tool == TURN and not self._usable(TURN):
            hint = MIX_TURN
        if trail and hot == AUTO:
            hint = auto_hint
        if self.placing:
            hint_left = self._bar_rect.left() + 26.0
            hint_right = self._placing_buttons[0][2].left() - 16.0
            hint = PLACE_HINT if self._worker.atlas.here else f'{PLACE_HINT}   {NO_MARKS_HINT}'
        else:
            hint_left = self._tools[-1][2].right() + 22.0
            hint_right = self._actions[0][2].left() - 14.0
        hint_w = max(0.0, hint_right - hint_left)
        if hint_w >= 40.0:
            elided = painter.fontMetrics().elidedText(hint, Qt.TextElideMode.ElideRight, int(hint_w))
            painter.drawText(QRectF(hint_left, self._bar_rect.top(), hint_w, self._bar_rect.height()),
                             Qt.AlignmentFlag.AlignVCenter, elided)

    @staticmethod
    def _paint_text(painter, what, text, rect, bold):
        """按钮上的字居中; 地上、地下前面有三角, 回到游戏前面有个 Esc 键帽。"""
        painter.setFont(map_font(27 if what in HINTS else 25, bold))
        room = {UP: 30, DOWN: 30, LEAVE: 70}.get(what, 0)
        width = painter.fontMetrics().horizontalAdvance(text)
        left, middle = rect.center().x() - (room + width) / 2, rect.center().y()
        painter.setPen(WHITE)
        painter.drawText(QRectF(left + room, rect.top(), width + 4, rect.height()), Qt.AlignmentFlag.AlignVCenter, text)
        if what in (UP, DOWN):
            level = ABOVE if what == UP else BELOW
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(LEVEL_COLORS[level])
            painter.drawPolygon(level_triangle(QPointF(left + 11, middle + level * 6), level, 11, 14))
        elif what == LEAVE:
            cap = QRectF(left, middle - 19, 58, 38)
            painter.setPen(QPen(QColor(255, 255, 255, 120), 1.6))
            painter.setBrush(QColor(255, 255, 255, 34))
            painter.drawRoundedRect(cap, 6, 6)
            painter.setFont(map_font(22, True))
            painter.setPen(WHITE)
            painter.drawText(cap, Qt.AlignmentFlag.AlignCenter, 'Esc')
