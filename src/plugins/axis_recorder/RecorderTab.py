"""「跑轴复盘」页(C1 影院布局): 画面放大当主角, 左上角叠此刻信息, 能逐帧、按事件跳、慢放;
右边「此刻」列这一刻的读屏、前后日志、接下来; 底下整局分圈条 + 在场/按键/提醒三条时间线。
读屏泳道和事件表(带分圈对比)收着, 要查代码时再展开。"""
import bisect
import collections
import html
import json
import os
import subprocess
import threading
import time

from PySide6.QtCore import QAbstractListModel, QAbstractTableModel, QModelIndex, QPoint, QPointF, QRect, QRectF, QSize, \
    QSortFilterProxyModel, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QImage, QKeySequence, QLinearGradient, QPainter, \
    QPainterPath, QPen, QShortcut
from PySide6.QtWidgets import QAbstractItemView, QApplication, QFrame, QHBoxLayout, QHeaderView, QListView, QMenu, \
    QProgressBar, QSizePolicy, QSplitter, QStackedWidget, QStyle, QStyledItemDelegate, QStyleOptionViewItem, \
    QTableWidgetItem, QToolButton, QToolTip, QVBoxLayout, QWidget

from .diagnostics import _is_f_break_event, analyze_run, compare_runs, format_diagnostics
from .feedback import (FEEDBACK_DIR, FRAMES_KEEP, FRAMES_NONE, FRAMES_STANDARD, FeedbackPlan, build_feedback,
                       import_feedback)
from .gamelog import capture as capture_game_log, game_log_path, game_text, is_minor
from .media import EXPORT_DIR, LOW_WIDTH, MediaIndex, clear_exports, export_usage
from .recorder import HOLDER_ATTR, default_out_dir
from .runs import (HUD_HIDDEN, LOG_LEVELS, READ_KINDS, RunData, Span, char_label, describe, detail_lines, headline,
                   import_root, lap_line, list_imported_runs, list_runs, source_text, video_clock, video_offset,
                   video_pending)
from .screenrec import load_video_info, video_info_path

# coco-ww 用宿主自带的控件库(ok.ui.qt.kit): 按钮、下拉框、文字用它的类, 其余原生控件靠
# theme.install() 给这一页套上的样式表上色。插件时代的 qfluentwidgets 新环境里没有。
from PySide6.QtWidgets import QCheckBox as CheckBox, QLineEdit as SearchLineEdit, \
    QPlainTextEdit as PlainTextEdit, QScrollArea as ScrollArea, QSlider as Slider, QTableView as TableView, \
    QTableWidget as TableWidget

from ok.ui.qt.kit.buttons import Button as PushButton
from ok.ui.qt.kit.cards import Card
from ok.ui.qt.kit.components import SearchInput
from ok.ui.qt.kit.dialogs import Dialog as KitDialog, confirm
from ok.ui.qt.kit.feedback import Pill, show_toast
from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.inputs import ComboBox
from ok.ui.qt.kit.labels import Label as BodyLabel
from ok.ui.qt.kit.motion import AnimatedStackedWidget, CollapsiblePane, _RegionCrossfadeOverlay
from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll
from ok.ui.qt.kit.spring import SPRING_MICRO, SPRING_SNAPPY, Spring, should_skip_motion
from ok.ui.qt.kit.surface import install_scroll_edge
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import FONT_FAMILY, MONO_FONT_FAMILY, contrast_ratio, rgba, theme

# 下面几个名字是 qfluentwidgets 才有的, 留成 None 让旧的分支判断照常走原生那一路
FluentIcon = SegmentedWidget = MessageBoxBase = SubtitleLabel = None


def isDarkTheme():
    return theme.is_dark()


LABEL_W = 210
# 平时(C1 影院布局)底下只画在场/按键/提醒三条, 泳道名窄一点; 点「全部泳道」才画读屏、日志这些
COMPACT_LABEL_W = 62
RULER_H = 24
PREFS_FILE = '_tab_prefs.json'
# 每 0.5 秒看一眼是不是刚收尾(刚收尾马上刷新), 平时 3 秒读一次盘
TICK_MS = 500
REFRESH_TICKS = 6
SLOT_COLORS = ['#4C8DF6', '#F28C38', '#3DB37A', '#B05CD6']
HIDDEN_COLOR = '#8A8A8A'
KEY_COLORS = {'E': '#20A4A4', 'R': '#E04848', 'Q': '#8E5BD8', 'F': '#D4A017', 'T': '#6B8E23'}
KEY_COLORS_LIGHT = {'E': '#0F766E', 'R': '#B91C1C', 'Q': '#6D28D9', 'F': '#855800', 'T': '#4D7C0F'}
KEY_COLORS_DARK = {'E': '#2DD4BF', 'R': '#F87171', 'Q': '#C084FC', 'F': '#FACC15', 'T': '#A3E635'}
LEVEL_COLORS = {30: '#E69A28', 40: '#E04848', 50: '#E04848'}
# 「游戏」泳道: 怪和没认出号位的人用灰, 没放出来的招用红
GAME_COLOR = '#7A8088'
REJECT_COLOR = '#E04848'
GAME_LANE_KINDS = ('skill', 'rej', 'con', 'swap', 'mon', 'dead', 'brk')
# 分圈对比里比这一列中位数慢这么多秒就标出来
LAP_SLOW = 1.0
SLOW_COLOR = '#E8871E'
# 拖红线到可视区边上这么近就开始滚, 每次最多滚这么多像素
DRAG_EDGE = 16
DRAG_SCROLL = 40

_UNSET = object()
_ROLE_TONE = Qt.UserRole + 1
_ROLE_META = Qt.UserRole + 2
_INK_DARK = QColor('#101014')
_INK_LIGHT = QColor('#FFFFFF')
_STAGE_DIM = '#A6A6B3'
_OVERLAY_WORST_BG = QColor('#36363B')  # rgba(16,16,22,214) 叠在纯白帧上的最浅底色
_MONO_FAMILIES = [part.strip().strip('"\'') for part in MONO_FONT_FAMILY.split(',') if part.strip()]
_MONO_HTML = MONO_FONT_FAMILY.replace('"', "'")
_TNUM_TAG = QFont.Tag('tnum') if hasattr(QFont, 'Tag') else None

SIDEBAR_DEFAULT_W = 244
SIDEBAR_MIN_W = 220
SIDEBAR_MAX_W = 320
SIDEBAR_AUTO_COLLAPSE_W = 1280
INSPECTOR_DEFAULT_W = 340
INSPECTOR_MIN_W = 260
INSPECTOR_MAX_W = 480
SWITCH_SLOW_ISSUE_S = 1.0
ANOMALY_WORDS = ('异常', '报错', '崩溃', '超时', '失败', '中断', 'error', 'fail', 'timeout', 'exception', 'crash')
DIAG_F_CLUSTER_CAP = 30
DIAG_ALERT_CAP = 60
DIAG_REJECT_CAP = 30
EVENT_CATEGORIES = (
    ('all', '全部'),
    ('switch', '切人'),
    ('key', '按键'),
    ('game', '游戏'),
    ('warn', 'WARN+'),
    ('rej', '没放出'),
)


def _ink_on(bg: QColor) -> QColor:
    """在深色(#101014)与纯白(#FFFFFF)中挑对比度更高的一方。"""
    return _INK_DARK if contrast_ratio(bg, _INK_DARK) >= contrast_ratio(bg, _INK_LIGHT) else _INK_LIGHT


def _readable_on(color: QColor, bg: QColor, minimum: float = 4.5) -> QColor:
    """保持色相，按底色明暗微调亮度直到相对 bg 达到 minimum 对比度。"""
    c = QColor(color)
    if contrast_ratio(c, bg) >= minimum:
        return c
    h, s, l, a = c.getHslF()
    bg_l = 0.2126 * bg.redF() + 0.7152 * bg.greenF() + 0.0722 * bg.blueF()
    step = 0.03 if bg_l < 0.5 else -0.03
    for _ in range(32):
        l = max(0.0, min(1.0, l + step))
        c = QColor.fromHslF(h, s, l, a)
        if contrast_ratio(c, bg) >= minimum:
            return c
    return _ink_on(bg)


def _enable_tnum(font: QFont) -> QFont:
    if _TNUM_TAG is not None and hasattr(font, 'setFeature'):
        font.setFeature(_TNUM_TAG, 1)
    return font


def _make_mono_font(base_font: QFont, point_size: float = None, *, bold: bool = False) -> QFont:
    font = QFont(base_font)
    if _MONO_FAMILIES and hasattr(font, 'setFamilies'):
        font.setFamilies(_MONO_FAMILIES)
    elif _MONO_FAMILIES:
        font.setFamily(_MONO_FAMILIES[0])
    if point_size is not None:
        font.setPointSizeF(point_size)
    if bold:
        font.setBold(True)
    return _enable_tnum(font)


def _summary_tail(run, lap_slot=None):
    """摘要条胶囊右侧的补充信息(总时长与结束原因已独立展示为胶囊)。"""
    parts = []
    if run.header.get('note'):
        parts.append(f"备注: {run.header['note']}")
    if run.feedback is not None:
        note = ' / '.join(line.strip() for line in str(run.feedback.get('note') or '').splitlines() if line.strip())
        parts.append(f'反馈: {note}' if note else '导入的反馈包(没写哪里不对)')
    if video_offset(run) is not None:
        parts.append(f"录屏 {run.video['offset']:+.2f}s({run.video.get('method')})")
    elif run.video is not None or video_pending(run):
        parts.append('录屏对时中' if run.video is None else f"录屏 {run.video.get('method')}")
    lap = lap_line(run, lap_slot)
    if lap:
        parts.append(lap)
    if run.bad_lines:
        parts.append(f'有 {run.bad_lines} 行读不出来(可能是程序中途退出)')
    return '  ·  '.join(parts)


class _ClickPill(Pill):
    """可点击的紧凑胶囊按钮(保留与 Pill 完全一致的视觉和 AA 配色)。"""
    clicked = Signal()

    def __init__(self, text: str = '', tone: str = 'neutral', parent=None, *, tabular: bool = False):
        super().__init__(text, tone, parent, tabular=tabular)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class _DrawerPane(CollapsiblePane):
    """包装底部抽屉的快照展开容器: 支持外部指定偏好高度, 展开后放开给 QSplitter 手动拖动。"""

    def __init__(self, content: QWidget, *, expanded: bool = False, parent=None):
        self._preferred_h = 260
        super().__init__(content, expanded=expanded, use_snapshot=True, parent=parent)

    def set_preferred_height(self, height: int):
        self._preferred_h = max(160, int(height))

    def _measure_content_height(self) -> int:
        return max(160, int(self._preferred_h))


def _add_item(box, text, data):
    # Fluent 的 ComboBox.addItem 第二个参数是图标
    if FluentIcon is not None:
        box.addItem(text, userData=data)
    else:
        box.addItem(text, data)


def _lap_item(text, t=None, slow=False, *, mono_font=None, tone=None):
    item = QTableWidgetItem(text)
    item.setTextAlignment(Qt.AlignCenter)
    if t is not None:
        item.setData(Qt.UserRole, t)
    if mono_font is not None:
        font = QFont(mono_font)
        if slow:
            font.setBold(True)
        item.setFont(font)
    elif slow:
        font = item.font()
        font.setBold(True)
        item.setFont(font)
    resolved_tone = tone or ('warning' if slow else None)
    if resolved_tone:
        item.setData(_ROLE_TONE, resolved_tone)
        item.setForeground(QBrush(theme.color(resolved_tone)))
    return item


def _retheme_table(table):
    for r in range(table.rowCount()):
        for c in range(table.columnCount()):
            item = table.item(r, c)
            if item is None:
                continue
            tone = item.data(_ROLE_TONE)
            if tone:
                item.setForeground(QBrush(theme.color(tone)))


def _format_run_when(name):
    stamp = str(name or '')[:15]
    if len(stamp) >= 15 and stamp[8] == '_':
        return f'{stamp[4:6]}-{stamp[6:8]} {stamp[9:11]}:{stamp[11:13]}:{stamp[13:15]}'
    return stamp


def _is_reason_anomaly(reason, note=''):
    text = f'{reason or ""} {note or ""}'.lower()
    return any(word in text for word in ANOMALY_WORDS)


def _compact_tab_strip(strip, *, height=26, pad_x=8):
    for key in strip.keys():
        item = strip.item(key)
        item.setFixedHeight(height)
        if item.layout() is not None:
            item.layout().setContentsMargins(pad_x, 0, pad_x, 0)
            item.layout().setSpacing(5)


def _f_break_clusters(run, switches=None):
    if run is None:
        return []
    f_events = [e for e in run.events if e.get('e') == 'in' and _is_f_break_event(e)]
    if not f_events:
        return []
    groups = []
    cur = [f_events[0]['t'], f_events[0]['t'], 1]
    for e in f_events[1:]:
        t = e['t']
        if t - cur[1] <= 0.45:
            cur[1] = t
            cur[2] += 1
        else:
            groups.append(cur)
            cur = [t, t, 1]
    groups.append(cur)
    sw_items = (switches or {}).get('items') or []
    sw_windows = [(s['t'] - 0.15, s['t1'] + 0.25) for s in sw_items]
    return [
        {
            't0': a,
            't1': b,
            'count': cnt,
            'dur': max(0.12, (b - a) + 0.12),
            'in_switch': any(a <= w1 and b >= w0 for w0, w1 in sw_windows),
        }
        for a, b, cnt in groups
    ]


class RunListModel(QAbstractListModel):
    """左侧记录列表虚拟化模型: 只持有轻量摘要元数据字典。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []

    def set_items(self, items):
        self.beginResetModel()
        self._items = list(items)
        self.endResetModel()

    def update_flags(self, path, *, alert_count=0, errors=0, slow=False, bad_lines=0):
        for row, item in enumerate(self._items):
            if item['path'] == path:
                anomaly = bool(item['base_anomaly'] or alert_count > 0 or errors > 0 or bad_lines > 0)
                if (item['alert_count'] == alert_count and item['errors'] == errors
                        and item['slow'] == slow and item['anomaly'] == anomaly
                        and item['bad_lines'] == bad_lines):
                    return
                item['alert_count'] = int(alert_count)
                item['errors'] = int(errors)
                item['slow'] = bool(slow)
                item['bad_lines'] = int(bad_lines)
                item['anomaly'] = anomaly
                idx = self.index(row, 0)
                self.dataChanged.emit(idx, idx, [Qt.DisplayRole, Qt.ToolTipRole, _ROLE_META])
                return

    def row_for_path(self, path):
        for row, item in enumerate(self._items):
            if item['path'] == path:
                return row
        return -1

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._items)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        item = self._items[index.row()]
        if role == Qt.DisplayRole:
            return f"{item['when']} {item['team_text']}"
        if role == Qt.UserRole:
            return item['path']
        if role == _ROLE_META:
            return item
        if role == Qt.ToolTipRole:
            lines = [
                f"{item['when']}  ·  {item['dur_text']}",
                f"队伍: {item['team_text']}",
                f"结束: {item['reason'] or '进行中'}",
            ]
            if item['note']:
                lines.append(f"备注: {item['note']}")
            tags = []
            if item['imported']:
                tags.append('导入')
            if item['manual']:
                tags.append('手打')
            if item['alert_count']:
                tags.append(f"告警 {item['alert_count']}")
            if item['slow']:
                tags.append('含慢圈')
            if tags:
                lines.append('标签: ' + ' · '.join(tags))
            return '\n'.join(lines)
        return None


class RunFilterProxyModel(QSortFilterProxyModel):
    """按「全部 / 异常 / 导入」与搜索关键词过滤记录侧栏。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mode = 'all'
        self._query = ''

    def set_mode(self, mode):
        mode = mode or 'all'
        if mode != self._mode:
            self._mode = mode
            self.invalidateFilter()

    def set_query(self, text):
        q = str(text or '').strip().lower()
        if q != self._query:
            self._query = q
            self.invalidateFilter()

    def filterAcceptsRow(self, source_row, source_parent):
        model = self.sourceModel()
        if model is None:
            return True
        idx = model.index(source_row, 0, source_parent)
        item = model.data(idx, _ROLE_META)
        if not item:
            return True
        if self._mode == 'anomaly' and not (item['anomaly'] or item['slow'] or item['alert_count'] > 0):
            return False
        if self._mode == 'imported' and not item['imported']:
            return False
        if self._query:
            blob = item['search_blob']
            for token in self._query.split():
                if token not in blob:
                    return False
        return True


class RunCardDelegate(QStyledItemDelegate):
    """两行卡片委托: 等宽时间 + 右对齐时长 / 队伍 + 微徽标(⚠/慢/导入/手打)。"""

    ROW_H = 54

    def __init__(self, parent=None):
        super().__init__(parent)
        self._font_cache = None

    def _fonts(self, base_font):
        base_pt = base_font.pointSizeF() if base_font.pointSizeF() > 0 else 9.0
        key = (base_font.family(), round(base_pt, 1))
        if self._font_cache is None or self._font_cache[0] != key:
            mono_sm = _make_mono_font(base_font, max(7.5, base_pt * 0.86))
            dur_font = _make_mono_font(base_font, max(8.0, base_pt * 0.90), bold=True)
            team_font = QFont(base_font)
            team_font.setWeight(QFont.Weight.Medium)
            team_sel = QFont(base_font)
            team_sel.setWeight(QFont.Weight.DemiBold)
            badge_font = QFont(base_font)
            badge_font.setPointSizeF(max(7.0, base_pt * 0.78))
            badge_font.setWeight(QFont.Weight.DemiBold)
            self._font_cache = (
                key,
                mono_sm, QFontMetrics(mono_sm),
                dur_font, QFontMetrics(dur_font),
                team_font, QFontMetrics(team_font),
                team_sel, QFontMetrics(team_sel),
                badge_font, QFontMetrics(badge_font),
            )
        return self._font_cache

    def sizeHint(self, option, index):
        return QSize(max(180, option.rect.width()), self.ROW_H)

    def paint(self, painter, option, index):
        item = index.data(_ROLE_META)
        if not item:
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = isDarkTheme()
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        card = QRectF(option.rect).adjusted(4.0, 2.0, -4.0, -2.0)

        accent = theme.color('accent')
        surface = theme.color('surface')
        if selected:
            fill = QColor(accent)
            fill.setAlphaF(0.18 if dark else 0.13)
            border = QColor(accent)
            border.setAlphaF(0.45 if dark else 0.35)
            painter.setBrush(fill)
            painter.setPen(QPen(border, 1.0))
            painter.drawRoundedRect(card, 8.0, 8.0)
            bar = QRectF(card.left() + 3.0, card.top() + 9.0, 3.0, card.height() - 18.0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(accent)
            painter.drawRoundedRect(bar, 1.5, 1.5)
        elif hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(theme.color('control_hover'))
            painter.drawRoundedRect(card, 8.0, 8.0)

        (_, mono_sm, fm_mono, dur_font, fm_dur,
         team_font, fm_team, team_sel, fm_team_sel,
         badge_font, fm_badge) = self._fonts(option.font)

        left_x = card.left() + (11.0 if selected else 9.0)
        right_x = card.right() - 8.0
        row1 = QRectF(left_x, card.top() + 6.0, max(20.0, right_x - left_x), 18.0)
        row2_y = card.top() + 26.0
        row2_h = 19.0

        dur_text = item['dur_text']
        dur_w = fm_dur.horizontalAdvance(dur_text) + 2.0
        dur_rect = QRectF(right_x - dur_w, row1.top(), dur_w, row1.height())
        when_rect = QRectF(row1.left(), row1.top(), max(20.0, dur_rect.left() - row1.left() - 6.0), row1.height())
        painter.setFont(mono_sm)
        when_color = _readable_on(accent, surface, 4.5) if selected else theme.color('text_secondary')
        painter.setPen(when_color)
        painter.drawText(when_rect, Qt.AlignVCenter | Qt.AlignLeft,
                         fm_mono.elidedText(item['when'], Qt.ElideRight, int(when_rect.width())))
        painter.setFont(dur_font)
        painter.setPen(theme.color('text'))
        painter.drawText(dur_rect, Qt.AlignVCenter | Qt.AlignRight, dur_text)

        badges = []
        if not item['finished']:
            badges.append(('进行中', theme.color('success')))
        if item['alert_count'] > 0 or item['errors'] > 0:
            tone_col = theme.color('danger') if item['errors'] > 0 else theme.color('warning')
            label = f"⚠{item['alert_count']}" if item['alert_count'] else '⚠'
            badges.append((label, tone_col))
        elif item['anomaly']:
            badges.append(('⚠', theme.color('warning')))
        if item['slow']:
            badges.append(('慢', theme.color('warning')))
        if item['imported']:
            badges.append(('导入', accent))
        if item['manual']:
            badges.append(('手打', theme.color('text_secondary')))

        badge_right = right_x
        painter.setFont(badge_font)
        for text, base_col in reversed(badges):
            tw = fm_badge.horizontalAdvance(text) + 8.0
            if badge_right - tw < left_x + 48.0:
                break
            brect = QRectF(badge_right - tw, row2_y + 1.5, tw, row2_h - 3.0)
            bg = QColor(base_col)
            bg.setAlpha(46 if dark else 30)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(brect, 4.0, 4.0)
            painter.setPen(_readable_on(base_col, surface, 4.5))
            painter.drawText(brect, Qt.AlignCenter, text)
            badge_right -= tw + 4.0

        team_rect = QRectF(left_x, row2_y, max(20.0, badge_right - left_x - 4.0), row2_h)
        tf, tfm = (team_sel, fm_team_sel) if selected else (team_font, fm_team)
        painter.setFont(tf)
        painter.setPen(theme.color('text'))
        painter.drawText(team_rect, Qt.AlignVCenter | Qt.AlignLeft,
                         tfm.elidedText(item['team_text'], Qt.ElideRight, int(team_rect.width())))
        painter.restore()


class RunSidebar(Card):
    """可折叠左侧记录侧栏: SearchInput + TabStrip 筛选 + 虚拟化 QListView 卡片列表。"""
    runSelected = Signal(str)
    collapseRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('runSidebar')
        # 不把 Qt 硬 minimumWidth 锁在 220, 免得主窗口无法缩到 <1040px 触发自动折叠;
        # 展开态最小宽度 220px 由 main_split 尺寸策略与拖动回调保证。
        self.setMinimumWidth(0)
        self.setMaximumWidth(SIDEBAR_MAX_W)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        self._syncing = False
        self._selected_path = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        head = QHBoxLayout()
        head.setContentsMargins(4, 0, 0, 0)
        head.setSpacing(6)
        head.addWidget(BodyLabel('记录', role='subtitle'))
        self.count_pill = Pill('0', 'neutral', tabular=True)
        head.addWidget(self.count_pill)
        head.addStretch(1)
        self.collapse_btn = PushButton('', icon='chevron-left', variant='subtle', size='small')
        self.collapse_btn.setToolTip('收起记录侧栏')
        self.collapse_btn.clicked.connect(self.collapseRequested.emit)
        head.addWidget(self.collapse_btn)
        layout.addLayout(head)

        self.search = SearchInput('搜队伍 / 备注 / 原因…', debounce_ms=80)
        layout.addWidget(self.search)

        self.filter_tabs = TabStrip('pill')
        self.filter_tabs.add_tab('all', '全部')
        self.filter_tabs.add_tab('anomaly', '异常')
        self.filter_tabs.add_tab('imported', '导入')
        _compact_tab_strip(self.filter_tabs, height=26, pad_x=10)
        self.filter_tabs.set_current('all')
        layout.addWidget(self.filter_tabs)

        self.list_model = RunListModel(self)
        self.proxy = RunFilterProxyModel(self)
        self.proxy.setSourceModel(self.list_model)
        self.delegate = RunCardDelegate(self)

        self.run_list = QListView()
        self.run_list.setObjectName('runSidebarList')
        self.run_list.setModel(self.proxy)
        self.run_list.setItemDelegate(self.delegate)
        self.run_list.setUniformItemSizes(True)
        self.run_list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.run_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.run_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.run_list.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.run_list.setFrameShape(QFrame.Shape.NoFrame)
        self.run_list.setMouseTracking(True)
        self.run_list.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        install_scroll_edge(self.run_list)
        layout.addWidget(self.run_list, 1)

        self.empty_label = BodyLabel('没有匹配的记录', role='secondary')
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setVisible(False)
        layout.addWidget(self.empty_label)

        self.search.query_changed.connect(self._on_query_changed)
        self.filter_tabs.current_changed.connect(self._on_filter_changed)
        self.run_list.clicked.connect(self._on_clicked)
        self.run_list.selectionModel().currentChanged.connect(self._on_current_changed)

    def minimumSizeHint(self):
        return QSize(0, 120)

    def _sync_empty(self):
        shown = self.proxy.rowCount()
        total = self.list_model.rowCount()
        self.count_pill.setText(f'{shown}/{total}' if shown != total else str(total))
        self.empty_label.setVisible(shown == 0)
        self.run_list.setVisible(shown > 0)

    def _on_query_changed(self, text):
        self.proxy.set_query(text)
        self._sync_empty()
        self._restore_selection()

    def _on_filter_changed(self, key):
        self.proxy.set_mode(key)
        self._sync_empty()
        self._restore_selection()

    def _on_clicked(self, index):
        path = index.data(Qt.UserRole)
        if path:
            self._selected_path = path
            self.runSelected.emit(path)

    def _on_current_changed(self, current, _previous):
        if self._syncing or not current.isValid():
            return
        path = current.data(Qt.UserRole)
        if path and path != self._selected_path:
            self._selected_path = path
            self.runSelected.emit(path)

    def set_items(self, items, selected_path=None):
        self._syncing = True
        try:
            self.list_model.set_items(items)
            if selected_path is not None:
                self._selected_path = selected_path
            self._sync_empty()
            self._restore_selection()
        finally:
            self._syncing = False

    def set_selected_path(self, path):
        self._selected_path = path
        self._restore_selection()

    def _restore_selection(self):
        was_syncing = self._syncing
        self._syncing = True
        try:
            sel = self.run_list.selectionModel()
            if not self._selected_path:
                sel.clearSelection()
                return
            srow = self.list_model.row_for_path(self._selected_path)
            if srow < 0:
                sel.clearSelection()
                return
            pidx = self.proxy.mapFromSource(self.list_model.index(srow, 0))
            if pidx.isValid():
                self.run_list.setCurrentIndex(pidx)
                self.run_list.scrollTo(pidx, QAbstractItemView.ScrollHint.EnsureVisible)
            else:
                sel.clearSelection()
        finally:
            self._syncing = was_syncing

    def update_flags(self, path, **kwargs):
        self.list_model.update_flags(path, **kwargs)
        self._sync_empty()


class _DiagJumpRow(QFrame):
    """诊断标签页里可点击直跳的时间点行。"""
    jumped = Signal(float)

    def __init__(self, t, title, detail='', *, badge='', tone='neutral', parent=None):
        super().__init__(parent)
        self._t = float(t)
        self.setObjectName('diagJumpRow')
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 5, 8, 5)
        outer.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(6)
        t_lbl = BodyLabel(f'{self._t:.2f}s', role='mono')
        t_lbl.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        top.addWidget(t_lbl)
        name_lbl = BodyLabel(title)
        name_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        name_lbl.setToolTip(f'{title}\n{detail}' if detail else title)
        top.addWidget(name_lbl, 1)
        if badge:
            top.addWidget(Pill(badge, tone, tabular=True))
        outer.addLayout(top)
        if detail:
            det_lbl = BodyLabel(_short(detail, 76), role='caption')
            det_lbl.setWordWrap(True)
            outer.addWidget(det_lbl)
        self.setToolTip(f'点击跳转到 {self._t:.2f}s' + (f'\n{title}' if title else '') + (f'\n{detail}' if detail else ''))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.jumped.emit(self._t)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.jumped.emit(self._t)
            event.accept()
            return
        super().keyPressEvent(event)


class EventFilterProxyModel(QSortFilterProxyModel):
    """事件表复合过滤: 快捷分类芯片 + 关键字搜索。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._category = 'all'
        self._query = ''

    def set_category(self, category):
        category = category or 'all'
        if category != self._category:
            self._category = category
            self.invalidateFilter()

    def set_query(self, text):
        q = str(text or '').strip().lower()
        if q != self._query:
            self._query = q
            self.invalidateFilter()

    def setFilterFixedString(self, pattern):
        self.set_query(pattern)

    @staticmethod
    def _matches_category(category, event):
        if category == 'all':
            return True
        etype = event.get('e')
        if category == 'switch':
            return (etype == 'field'
                    or (etype == 'g' and event.get('k') == 'swap')
                    or (etype == 'in' and event.get('a') in ('key', 'kd') and str(event.get('k', '')) in ('1', '2', '3', '4')))
        if category == 'key':
            return etype == 'in'
        if category == 'game':
            return etype == 'g'
        if category == 'warn':
            return etype == 'log' and (event.get('l') or 0) >= 30
        if category == 'rej':
            return etype == 'g' and event.get('k') == 'rej'
        return True

    def filterAcceptsRow(self, source_row, source_parent):
        model = self.sourceModel()
        if model is None:
            return True
        if 0 <= source_row < len(model.events):
            if not self._matches_category(self._category, model.events[source_row]):
                return False
        if self._query and 0 <= source_row < len(model.rows):
            row = model.rows[source_row]
            blob = f'{row[0]:.3f} {row[1]} {row[2]} {row[3]} {row[4]}'.lower()
            if self._query not in blob:
                return False
        return True


class LapCompareChart(QWidget):
    """两局对比页轻量自绘 A/B 圈速对比柱图(纯 CPU QPainter, 随主题自适应色)。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []  # [(label, val_a_or_none, val_b_or_none, tip)]
        self._title = ''
        self._summary = ''
        self._empty_msg = '选择基准局(A)后在此展示圈速对比柱图'
        self._hit_boxes = []
        self._font_cache = None
        self.setFixedHeight(124)
        self.setMouseTracking(True)

    def clear_data(self, message=''):
        self._items = []
        self._title = ''
        self._summary = ''
        self._empty_msg = message or '暂无可对比的圈速数据'
        self._hit_boxes = []
        self.update()

    def set_data(self, laps_a, laps_b, *, fallback_items=None):
        durs_a = [d for _, d in (laps_a or ())]
        durs_b = [d for _, d in (laps_b or ())]
        items = []
        if durs_a or durs_b:
            count = min(12, max(len(durs_a), len(durs_b)))
            for i in range(count):
                va = durs_a[i] if i < len(durs_a) else None
                vb = durs_b[i] if i < len(durs_b) else None
                diff_txt = f' · 差值 {vb - va:+.2f}s' if va is not None and vb is not None else ''
                tip = (f'第 {i + 1} 圈\n'
                       f'基准(A): {"-" if va is None else f"{va:.2f}s"}\n'
                       f'当前(B): {"-" if vb is None else f"{vb:.2f}s"}{diff_txt}')
                items.append((f'#{i + 1}', va, vb, tip))
            avg_a = sum(durs_a) / len(durs_a) if durs_a else None
            avg_b = sum(durs_b) / len(durs_b) if durs_b else None
            self._title = '圈速 A/B 对比(s)'
            if avg_a is not None and avg_b is not None:
                self._summary = f'均速 {avg_a:.2f}s → {avg_b:.2f}s ({avg_b - avg_a:+.2f}s)'
            elif avg_b is not None:
                self._summary = f'当前均速 {avg_b:.2f}s'
            elif avg_a is not None:
                self._summary = f'基准均速 {avg_a:.2f}s'
            else:
                self._summary = ''
        elif fallback_items:
            items = list(fallback_items)
            self._title = '耗时 A/B 对比(s) · 暂无完整分圈'
            self._summary = ''
        else:
            self.clear_data('这两局暂无可对比的圈速数据')
            return
        self._items = items
        self._empty_msg = ''
        self._hit_boxes = []
        self.update()

    def _fonts(self):
        base = self.font()
        pt = base.pointSizeF() if base.pointSizeF() > 0 else 9.0
        key = (base.family(), round(pt, 1))
        if self._font_cache is None or self._font_cache[0] != key:
            lbl = QFont(base)
            lbl.setPointSizeF(max(7.5, pt * 0.85))
            lbl_b = QFont(lbl)
            lbl_b.setWeight(QFont.Weight.DemiBold)
            mono = _make_mono_font(base, max(7.0, pt * 0.80))
            self._font_cache = (key, lbl, lbl_b, mono, QFontMetrics(lbl), QFontMetrics(mono))
        return self._font_cache

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (event.Type.FontChange, event.Type.DevicePixelRatioChange):
            self._font_cache = None

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = isDarkTheme()
        surface = theme.color('surface')
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setBrush(surface)
        painter.setPen(QPen(theme.color('border'), 1.0))
        painter.drawRoundedRect(rect, 8.0, 8.0)

        _, lbl, lbl_b, mono, fm_lbl, fm_mono = self._fonts()
        if not self._items:
            painter.setFont(lbl)
            painter.setPen(theme.color('text_tertiary'))
            painter.drawText(rect, Qt.AlignCenter, self._empty_msg)
            self._hit_boxes = []
            return

        pad_l, pad_r, pad_t, pad_b = 44.0, 12.0, 26.0, 20.0
        # 顶栏图例与均速摘要
        painter.setFont(lbl_b)
        painter.setPen(theme.color('text'))
        painter.drawText(QRectF(12.0, 4.0, 220.0, 18.0), Qt.AlignVCenter | Qt.AlignLeft, self._title)

        col_a = QColor(theme.color('text_tertiary'))
        col_a.setAlpha(175 if dark else 150)
        col_ok = theme.color('success')
        col_warn = theme.color('warning')
        col_accent = theme.color('accent')

        legend_right = self.width() - 12.0
        painter.setFont(mono)
        if self._summary:
            sw = fm_mono.horizontalAdvance(self._summary) + 6.0
            painter.setPen(theme.color('text_secondary'))
            painter.drawText(QRectF(legend_right - sw, 4.0, sw, 18.0), Qt.AlignVCenter | Qt.AlignRight, self._summary)
            legend_right -= sw + 12.0
        painter.setFont(lbl)
        for text, swatch in reversed((('基准 A', col_a), ('当前 B', col_accent))):
            tw = fm_lbl.horizontalAdvance(text) + 14.0
            if legend_right - tw > 220.0:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(swatch)
                painter.drawRoundedRect(QRectF(legend_right - tw, 9.0, 8.0, 8.0), 2.0, 2.0)
                painter.setPen(theme.color('text_secondary'))
                painter.drawText(QRectF(legend_right - tw + 11.0, 4.0, tw - 11.0, 18.0),
                                 Qt.AlignVCenter | Qt.AlignLeft, text)
                legend_right -= tw + 10.0

        plot = QRectF(pad_l, pad_t, max(40.0, self.width() - pad_l - pad_r), max(30.0, self.height() - pad_t - pad_b))
        vals = [v for _, va, vb, _ in self._items for v in (va, vb) if v is not None and v >= 0]
        max_v = max(vals) if vals else 1.0
        if max_v <= 0:
            max_v = 1.0
        max_v *= 1.18  # 留出顶部差值文字空间

        grid_pen = QPen(theme.color('border'), 1.0, Qt.PenStyle.DashLine)
        painter.setFont(mono)
        for frac in (0.0, 0.5, 1.0):
            y = plot.bottom() - frac * plot.height()
            painter.setPen(QPen(theme.color('border_strong'), 1.0) if frac == 0.0 else grid_pen)
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            tick_v = max_v * frac
            painter.setPen(theme.color('text_tertiary'))
            painter.drawText(QRectF(4.0, y - 7.0, pad_l - 8.0, 14.0),
                             Qt.AlignVCenter | Qt.AlignRight, f'{tick_v:.1f}' if tick_v < 100 else f'{tick_v:.0f}')

        n = len(self._items)
        group_w = plot.width() / n
        pair_gap = 2.0
        bar_w = max(5.0, min(22.0, (group_w - 14.0 - pair_gap) / 2.0))
        hit_boxes = []
        for i, (label, va, vb, tip) in enumerate(self._items):
            cx = plot.left() + (i + 0.5) * group_w
            pair_w = bar_w * 2.0 + pair_gap
            x_a = cx - pair_w / 2.0
            x_b = x_a + bar_w + pair_gap
            top_y = plot.bottom()
            if va is not None:
                ha = max(2.0, (va / max_v) * plot.height())
                ra = QRectF(x_a, plot.bottom() - ha, bar_w, ha)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(col_a)
                painter.drawRoundedRect(ra, min(3.0, bar_w / 2.0), min(3.0, bar_w / 2.0))
                top_y = min(top_y, ra.top())
            if vb is not None:
                hb = max(2.0, (vb / max_v) * plot.height())
                rb = QRectF(x_b, plot.bottom() - hb, bar_w, hb)
                if va is not None and abs(vb - va) > 1e-4:
                    bar_col = col_ok if vb < va else col_warn
                else:
                    bar_col = col_accent
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(bar_col)
                painter.drawRoundedRect(rb, min(3.0, bar_w / 2.0), min(3.0, bar_w / 2.0))
                top_y = min(top_y, rb.top())

            if va is not None and vb is not None:
                diff = vb - va
                diff_txt = f'{diff:+.2f}' if abs(diff) >= 0.005 else '0.00'
                ink_base = col_ok if diff < -0.005 else (col_warn if diff > 0.005 else theme.color('text_secondary'))
                painter.setPen(_readable_on(ink_base, surface, 4.5))
            else:
                val = vb if vb is not None else va
                diff_txt = f'{val:.1f}' if val is not None else '-'
                painter.setPen(theme.color('text_secondary'))
            tw = max(group_w - 2.0, fm_mono.horizontalAdvance(diff_txt) + 2.0)
            painter.setFont(mono)
            painter.drawText(QRectF(cx - tw / 2.0, max(pad_t - 4.0, top_y - 14.0), tw, 13.0),
                             Qt.AlignCenter, diff_txt)
            painter.setFont(lbl)
            painter.setPen(theme.color('text_secondary'))
            painter.drawText(QRectF(plot.left() + i * group_w, plot.bottom() + 2.0, group_w, 16.0),
                             Qt.AlignCenter, label)
            hit_boxes.append((QRectF(plot.left() + i * group_w, plot.top(), group_w, plot.height() + 18.0), tip))
        self._hit_boxes = hit_boxes

    def mouseMoveEvent(self, event):
        pos = event.position()
        for rect, tip in self._hit_boxes:
            if rect.contains(pos):
                QToolTip.showText(event.globalPosition().toPoint(), tip, self)
                return
        QToolTip.hideText()


class Lane:
    __slots__ = ('kind', 'label', 'y', 'h', 'items', 'starts', 'max_ends')

    def __init__(self, kind, label, h, items=None):
        self.kind = kind
        self.label = label
        self.y = 0
        self.h = h
        self.items = items or []
        self.starts = []
        self.max_ends = []


def _game_shown(event):
    """「游戏」泳道和此刻里列的: 大招演出、出招(后台被动不算)、没放出来、协奏满、换人、怪的状态。"""
    kind = event.get('k')
    if kind == 'stop':
        return event.get('x') == 'u'
    return kind in GAME_LANE_KINDS and not is_minor(event)


def _start(item):
    if isinstance(item, dict):
        return item.get('t', 0)
    return item.t0 if isinstance(item, Span) else item.t


def _end(item):
    if isinstance(item, dict):
        return item.get('t2', item.get('t', 0))
    return item.t1


class TimelineCanvas(QWidget):
    """时间线。平时只画在场、按键(键盘和鼠标一条)、提醒(WARN 以上的日志和打点)三条;
    full=True(「全部泳道」)时画全: 出招、鼠标单独一条、每一处读屏、日志。"""
    timeClicked = Signal(float)
    timeDragged = Signal(float)
    eventClicked = Signal(object)
    # 能看到的时间段变了(滚动、缩放、换局): (开始秒, 结束秒), 整局进度条上画框
    viewChanged = Signal(float, float)

    def __init__(self, scroll_area):
        super().__init__()
        self.scroll_area = scroll_area
        self.run = None
        self.lanes = []
        self.pps = 60.0
        self._target_pps = 60.0
        self._zoom_anchor_t = 0.0
        self._zoom_anchor_offset = 0.0
        self._zoom_spring = Spring(60.0, SPRING_SNAPPY, on_update=self._on_zoom_step, owner=self)
        self.cursor_t = None
        self._hover_t = None
        self.dark = False
        self.full = False
        self.label_w = COMPACT_LABEL_W
        self._label_rows = {}
        self._dragging = False
        self._drag_moved = False
        self._font_cache = None
        self._mono_cache = None
        self._pen_cache = None
        self.setMouseTracking(True)
        scroll_area.horizontalScrollBar().valueChanged.connect(self.update)
        scroll_area.verticalScrollBar().valueChanged.connect(self.update)
        scroll_area.horizontalScrollBar().valueChanged.connect(lambda _: self._emit_view())

    # ---------- 数据 ----------

    def set_run(self, run):
        self._zoom_spring.stop()
        self._target_pps = self.pps
        self.run = run
        self.cursor_t = None
        self._hover_t = None
        self.lanes = self._build_lanes(run) if run is not None else []
        self._resize()
        self.update()
        self._emit_view()

    def set_full(self, full):
        """切换「全部泳道」; 看的时间段和红线不变。"""
        if full == self.full:
            return
        self._zoom_spring.stop()
        self._target_pps = self.pps
        anchor = self.cursor_t
        self.full = full
        self.label_w = LABEL_W if full else COMPACT_LABEL_W
        self.lanes = self._build_lanes(self.run) if self.run is not None else []
        self._resize()
        if anchor is not None:
            self.center_on(anchor)
        self.update()
        self._emit_view()

    def content_height(self):
        return (self.lanes[-1].y + self.lanes[-1].h + 12) if self.lanes else 120

    def _build_lanes(self, run):
        keys = [m for m in run.input_groups if m.event.get('a') not in ('click', 'md', 'mu', 'wheel')]
        mouse = [m for m in run.input_groups if m.event.get('a') in ('click', 'md', 'mu', 'wheel')]
        key_holds = [h for h in run.holds if h.event.get('a') not in ('md', 'mu')]
        mouse_holds = [h for h in run.holds if h.event.get('a') in ('md', 'mu')]
        # 游戏自己的日志(打完十几秒后对上): 紧挨着按键, 上下一比就看出按下去多久出的招、哪一下没出
        game = [Lane('game', '游戏', 34, [e for e in run.game.events if _game_shown(e)])] if run.game is not None else []
        if not self.full:
            alerts = run.marks + [e for e in run.logs if (e.get('l') or 0) >= 30]
            lanes = [
                Lane('field', '在场', 22, run.field),
                Lane('keys', '按键', 30, key_holds + mouse_holds + keys + mouse),
                *game,
                Lane('alerts', '提醒', 16, alerts),
            ]
        else:
            lanes = [
                Lane('field', '在场', 22, run.field),
                Lane('perform', '出招(perform)', 16, run.perform),
                Lane('keys', '按键', 28, key_holds + keys),
                *game,
                Lane('mouse', '鼠标', 22, mouse_holds + mouse),
            ]
            if run.marks:
                lanes.append(Lane('marks', '打点', 18, run.marks))
            for row in run.reads:
                lanes.append(Lane('read', row.label, 14, row.events))
            if run.logs:
                lanes.append(Lane('logs', '日志', 18, run.logs))
        y = RULER_H + 4
        for lane in lanes:
            lane.y = y
            y += lane.h + 3
            lane.items.sort(key=_start)
            lane.starts = [_start(item) for item in lane.items]
            max_end = float('-inf')
            max_ends = []
            for start, item in zip(lane.starts, lane.items):
                end = max(start, _end(item))
                if end > max_end:
                    max_end = end
                max_ends.append(max_end)
            lane.max_ends = max_ends
        return lanes

    def _resize(self):
        duration = self.run.duration if self.run is not None else 0
        height = self.content_height() if self.lanes else 120
        vw = self.scroll_area.viewport().width() if self.scroll_area else 0
        width = max(vw, int(self.label_w + max(1.0, duration) * self.pps + 60))
        self.resize(width, int(height))

    def _apply_pps(self, pps, anchor_t, offset):
        bar = self.scroll_area.horizontalScrollBar()
        self.pps = max(5.0, min(2000.0, float(pps)))
        self._resize()
        bar.setValue(int(self.x_at(anchor_t) - offset))
        self.update()
        self._emit_view()

    def _on_zoom_step(self, pps):
        self._apply_pps(pps, self._zoom_anchor_t, self._zoom_anchor_offset)

    def set_zoom(self, pps, anchor_t=None, *, animate=False):
        bar = self.scroll_area.horizontalScrollBar()
        viewport = self.scroll_area.viewport().width()
        if anchor_t is None:
            anchor_t = self.t_at(bar.value() + self.label_w + (viewport - self.label_w) / 2)
        offset = self.x_at(anchor_t) - bar.value()
        clamped = max(5.0, min(2000.0, float(pps)))
        self._target_pps = clamped
        self._zoom_anchor_t = anchor_t
        self._zoom_anchor_offset = offset
        if not animate or not self.isVisible():
            self._zoom_spring.snap(clamped, notify=False)
            self._apply_pps(clamped, anchor_t, offset)
            return
        if not self._zoom_spring.is_running():
            self._zoom_spring.snap(self.pps, notify=False)
        self._zoom_spring.set_target(clamped)

    def visible_range(self):
        bar = self.scroll_area.horizontalScrollBar()
        viewport = self.scroll_area.viewport().width()
        return max(0.0, self.t_at(bar.value() + self.label_w)), max(0.0, self.t_at(bar.value() + viewport))

    def _emit_view(self):
        self.viewChanged.emit(*self.visible_range())

    def ensure_visible(self, t, margin=0.15):
        """t 跑出能看到的那段(或者贴边了)就滚过去, 放着播时红线不会跑出去。"""
        lo, hi = self.visible_range()
        pad = (hi - lo) * margin
        if not lo + pad <= t <= hi - pad:
            bar = self.scroll_area.horizontalScrollBar()
            viewport = self.scroll_area.viewport().width()
            bar.setValue(int(self.x_at(t) - self.label_w - (viewport - self.label_w) * 0.3))

    def set_cursor(self, t):
        if t != self.cursor_t:
            self._move_cursor(t)

    def x_at(self, t):
        return self.label_w + t * self.pps

    def t_at(self, x):
        return (x - self.label_w) / self.pps

    def center_on(self, t):
        bar = self.scroll_area.horizontalScrollBar()
        viewport = self.scroll_area.viewport().width()
        bar.setValue(int(self.x_at(t) - self.label_w - (viewport - self.label_w) / 2))
        self.cursor_t = t
        self.update()

    # ---------- 画 ----------

    def _colors(self):
        return {
            'bg': theme.color('surface'),
            'lane': theme.color('surface_alt'),
            'text': theme.color('text'),
            'dim': theme.color('text_tertiary'),
            'grid': theme.color('border'),
            'header': theme.color('surface'),
            'off': theme.color('border_strong'),
        }

    def _get_small_font(self):
        if self._font_cache is None:
            small = QFont(self.font())
            small.setPointSizeF(max(7.0, small.pointSizeF() * 0.85))
            self._font_cache = (small, QFontMetrics(small))
        return self._font_cache

    def _get_mono_font(self):
        if self._mono_cache is None:
            size = max(7.0, self.font().pointSizeF() * 0.85)
            mono = _make_mono_font(self.font(), size)
            self._mono_cache = (mono, QFontMetrics(mono))
        return self._mono_cache

    def _get_pens(self, colors, dark):
        key = (dark, colors['grid'].rgb())
        if self._pen_cache is None or self._pen_cache[0] != key:
            halo = QColor('#F87171' if dark else '#E04848')
            halo.setAlpha(45)
            playhead = QColor('#F87171' if dark else '#E04848')
            reject = QColor('#F87171' if dark else '#B91C1C')
            self._pen_cache = (key, {
                'grid': QPen(colors['grid'], 1),
                'cursor_halo': QPen(halo, 5),
                'cursor_line': QPen(playhead, 1.5),
                'mark': QPen(QColor('#D4A017'), 2),
                'reject': QPen(reject, 2),
                'reject_color': reject,
                'dash_dim': QPen(colors['dim'], 1, Qt.DashLine),
                'skill_main': {},
                'skill_sub': {},
                'input': {},
                'log': {},
            })
        return self._pen_cache[1]

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (event.Type.FontChange, event.Type.DevicePixelRatioChange):
            self._font_cache = None
            self._mono_cache = None
            self._pen_cache = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        colors = self._colors()
        dark = isDarkTheme()
        pens = self._get_pens(colors, dark)
        rect = event.rect()
        painter.fillRect(rect, colors['bg'])
        if self.run is None:
            painter.setPen(colors['dim'])
            painter.drawText(self.rect(), Qt.AlignCenter, '还没有记录。开着「跑轴记录」打一局自动战斗, 打完点「刷新」。')
            return
        small, metrics = self._get_small_font()
        painter.setFont(small)
        t_lo = max(0.0, self.t_at(rect.left()) - 0.5)
        t_hi = self.t_at(rect.right()) + 0.5
        self._draw_grid(painter, pens, rect, t_lo, t_hi)
        self._label_rows = {}
        for lane in self.lanes:
            if lane.y > rect.bottom() or lane.y + lane.h < rect.top():
                continue
            lane_x0 = max(rect.left(), self.label_w)
            lane_rect = QRectF(lane_x0, lane.y, rect.right() - lane_x0 + 2, lane.h)
            painter.setPen(Qt.NoPen)
            painter.setBrush(colors['lane'])
            painter.drawRoundedRect(lane_rect, 4.0, 4.0)
            draw = getattr(self, '_draw_' + lane.kind)
            for item in self._visible(lane, t_lo, t_hi):
                draw(painter, colors, pens, metrics, lane, item)
        if self._hover_t is not None and not self._dragging and self._hover_t != self.cursor_t:
            hx = self.x_at(self._hover_t)
            if hx >= self.label_w:
                ghost = QColor(colors['dim'])
                ghost.setAlpha(160)
                painter.setPen(QPen(ghost, 1, Qt.DashLine))
                painter.drawLine(QPointF(hx, rect.top()), QPointF(hx, rect.bottom()))
        if self.cursor_t is not None:
            x = self.x_at(self.cursor_t)
            painter.setPen(pens['cursor_halo'])
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            painter.setPen(pens['cursor_line'])
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
        self._draw_sticky(painter, colors, small, metrics, t_lo, t_hi)

    def _visible(self, lane, t_lo, t_hi):
        starts = lane.starts
        if not starts:
            return
        max_ends = lane.max_ends
        hi = bisect.bisect_right(starts, t_hi) - 1
        if hi < 0 or max_ends[hi] < t_lo:
            return
        # 向前找到最早仍可能与 [t_lo, t_hi] 相交的下标; 遇到前缀 max_end < t_lo 即止
        lo = hi
        while lo > 0 and max_ends[lo - 1] >= t_lo:
            lo -= 1
        for i in range(lo, hi + 1):
            item = lane.items[i]
            if max(starts[i], _end(item)) >= t_lo:
                yield item

    def _draw_grid(self, painter, pens, rect, t_lo, t_hi):
        step = self._tick_step()
        painter.setPen(pens['grid'])
        t = int(t_lo / step) * step
        while t <= t_hi:
            x = self.x_at(t)
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            t += step

    def _tick_step(self):
        for step in (0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60):
            if step * self.pps >= 70:
                return step
        return 120

    def _span_rect(self, lane, t0, t1, min_w=2.0):
        x0 = self.x_at(t0)
        return QRectF(x0, lane.y + 1, max(min_w, self.x_at(t1) - x0), lane.h - 2)

    def _text_in(self, painter, color, metrics, rect, text):
        if rect.width() < 14:
            return
        painter.setPen(color)
        painter.drawText(rect.adjusted(3, 0, -2, 0), Qt.AlignVCenter | Qt.AlignLeft,
                         metrics.elidedText(text, Qt.ElideRight, int(rect.width() - 5)))

    def _draw_field(self, painter, colors, pens, metrics, lane, span):
        color = QColor(HIDDEN_COLOR if span.value == HUD_HIDDEN else SLOT_COLORS[span.value % len(SLOT_COLORS)])
        ink = _ink_on(color)
        rect = self._span_rect(lane, span.t0, span.t1)
        radius = min(3.5, rect.width() / 2)
        painter.setPen(Qt.NoPen)
        if span.shaky:
            painter.setBrush(QBrush(color, Qt.Dense5Pattern))
            painter.drawRoundedRect(rect, radius, radius)
            self._text_in(painter, colors['text'], metrics, rect, span.label)
            return
        if span.seen < span.t1 - 0.02:
            # 最后一次看到之后轴没再看 HUD, 这一截画淡: 实际可能早就变了
            faded = QColor(color)
            faded.setAlpha(70)
            painter.setBrush(faded)
            painter.drawRoundedRect(rect, radius, radius)
            seen = self._span_rect(lane, span.t0, span.seen)
            painter.setBrush(color)
            painter.drawRoundedRect(seen, min(3.5, seen.width() / 2), min(3.5, seen.width() / 2))
            self._text_in(painter, ink if seen.width() >= 30 else colors['text'], metrics, rect, span.label)
            return
        painter.setBrush(color)
        painter.drawRoundedRect(rect, radius, radius)
        self._text_in(painter, ink, metrics, rect, span.label)

    def _draw_perform(self, painter, colors, pens, metrics, lane, span):
        slot = span.event.get('i') if span.event else 0
        color = QColor(SLOT_COLORS[(slot or 0) % len(SLOT_COLORS)])
        color.setAlpha(115)
        rect = self._span_rect(lane, span.t0, span.t1)
        radius = min(3.0, rect.width() / 2)
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(rect, radius, radius)
        self._text_in(painter, colors['text'], metrics, rect, span.label + (f' ({span.value})' if span.value else ''))

    def _key_color(self, label, colors=None):
        lane_bg = (colors or self._colors())['lane']
        if label.startswith('切'):
            for slot, name in self.run.names.items():
                if label == '切' + (name or ''):
                    return _readable_on(QColor(SLOT_COLORS[slot % len(SLOT_COLORS)]), lane_bg)
        palette = KEY_COLORS_DARK if isDarkTheme() else KEY_COLORS_LIGHT
        fallback = '#A4A9B9' if isDarkTheme() else '#525665'
        return QColor(palette.get(label.replace('按住', '').replace('(没松)', ''), fallback))

    def _draw_keys(self, painter, colors, pens, metrics, lane, item):
        self._draw_input(painter, colors, pens, metrics, lane, item)

    def _draw_mouse(self, painter, colors, pens, metrics, lane, item):
        self._draw_input(painter, colors, pens, metrics, lane, item)

    def _draw_input(self, painter, colors, pens, metrics, lane, item):
        if isinstance(item, Span):
            color = self._key_color(item.label, colors)
            color.setAlpha(95)
            rect = self._span_rect(lane, item.t0, item.t1)
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(rect, min(3.0, rect.width() / 2), min(3.0, rect.width() / 2))
            self._text_in(painter, colors['text'], metrics, rect, item.label)
            return
        color = self._key_color(item.label, colors)
        x = self.x_at(item.t)
        if item.count > 1:
            # 连按: 起止之间一条淡底, 标 ×N
            band = QColor(color)
            band.setAlpha(55)
            brect = self._span_rect(lane, item.t, item.t1)
            painter.setPen(Qt.NoPen)
            painter.setBrush(band)
            painter.drawRoundedRect(brect, min(3.0, brect.width() / 2), min(3.0, brect.width() / 2))
        ckey = color.rgb()
        pen = pens['input'].get(ckey)
        if pen is None:
            pen = pens['input'][ckey] = QPen(color, 2, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(x, lane.y + 3), QPointF(x, lane.y + lane.h - 3))
        if item.label != 'A' or item.count > 1:
            # 切人只写名字前几个字母, 免得压住紧跟着的 E/R; 全名在悬停提示里
            text = '切' + item.label[1:5] if item.label.startswith('切') else item.label
            if item.count > 1:
                text += f'×{item.count}'
            self._lane_label(painter, colors, metrics, lane, x, text)

    def _lane_label(self, painter, colors, metrics, lane, x, text, color=None):
        """竖线旁边写字: 挨得近的放上一行, 两行都占了就不写(悬停还看得到); 缩得太小不写。"""
        if self.pps < 25:
            return
        rows = self._label_rows.setdefault(lane.kind, [float('-inf'), float('-inf')])
        baselines = [lane.y + lane.h - 6] + ([lane.y + 12] if lane.h >= 26 else [])
        for row, baseline in enumerate(baselines):
            if x + 3 >= rows[row]:
                painter.setPen(color or colors['text'])
                painter.drawText(QPointF(x + 3, baseline), text)
                rows[row] = x + 3 + metrics.horizontalAdvance(text) + 4
                return

    def _draw_marks(self, painter, colors, pens, metrics, lane, event):
        x = self.x_at(event['t'])
        painter.setPen(pens['mark'])
        painter.drawLine(QPointF(x, lane.y + 1), QPointF(x, lane.y + lane.h - 1))
        painter.setPen(colors['text'])
        painter.drawText(QPointF(x + 3, lane.y + lane.h - 5), str(event.get('name')))

    def _read_color(self, event, colors=None):
        kind, value = event.get('k'), event.get('v')
        if kind in ('find', 'feat'):
            return QColor('#3DB37A') if event.get('ok') else QColor((colors or self._colors())['off'])
        if not isinstance(value, (int, float)):
            return QColor('#7A8088')
        if kind == 'cd':
            return QColor('#F28C38') if value > 0 else QColor('#3DB37A')
        if kind == 'con':
            color = QColor('#4C8DF6')
            color.setAlpha(255 if value >= 0.99 else int(50 + 170 * max(0.0, min(1.0, value))))
            return color
        color = QColor('#B05CD6')
        color.setAlpha(int(50 + 205 * max(0.0, min(1.0, value * 2))))
        return color

    def _draw_read(self, painter, colors, pens, metrics, lane, event):
        t0 = event['t']
        t1 = event.get('t2', t0)
        rect = self._span_rect(lane, t0, t1, min_w=3.0)
        painter.fillRect(rect, self._read_color(event, colors))

    def _draw_alerts(self, painter, colors, pens, metrics, lane, event):
        if event.get('e') == 'mark':
            self._draw_marks(painter, colors, pens, metrics, lane, event)
        else:
            self._draw_logs(painter, colors, pens, metrics, lane, event)

    def _game_color(self, event):
        slot = self.run.game_slot(event)
        return QColor(SLOT_COLORS[slot % len(SLOT_COLORS)] if slot is not None and slot >= 0 else GAME_COLOR)

    def _draw_game(self, painter, colors, pens, metrics, lane, event):
        kind = event['k']
        x = self.x_at(event['t'])
        color = self._game_color(event)
        if kind == 'stop':
            # 大招演出(时停): 这段里按的键游戏要么丢掉、要么等演出完才出
            rect = self._span_rect(lane, event['t'], event.get('t2', event['t']))
            band = QColor(color)
            band.setAlpha(45)
            painter.fillRect(rect, band)
            painter.fillRect(QRectF(rect.left(), rect.top(), rect.width(), 2), color)
            return
        name = str(event.get('n') or '')
        if kind == 'skill':
            # 按键、预输入出的画满格, 连段和触发(变奏、延奏)画半格
            by_key = event.get('how') in ('in', 'cache')
            bucket = pens['skill_main'] if by_key else pens['skill_sub']
            ckey = color.rgb()
            pen = bucket.get(ckey)
            if pen is None:
                pen = bucket[ckey] = QPen(color, 2 if by_key else 1)
            painter.setPen(pen)
            painter.drawLine(QPointF(x, lane.y + (3 if by_key else lane.h / 2)), QPointF(x, lane.y + lane.h - 1))
            if by_key and '普攻' not in name and '普通攻击' not in name:
                self._lane_label(painter, colors, metrics, lane, x, name[:6])
        elif kind == 'rej':
            rej_color = pens['reject_color']
            painter.setPen(pens['reject'])
            painter.drawLine(QPointF(x - 3, lane.y + 3), QPointF(x + 3, lane.y + 9))
            painter.drawLine(QPointF(x + 3, lane.y + 3), QPointF(x - 3, lane.y + 9))
            self._lane_label(painter, colors, metrics, lane, x, '没出' + name[:4], rej_color)
        elif kind == 'con':
            painter.setPen(_readable_on(color, colors['lane']))
            painter.drawText(QPointF(x - 5, lane.y + 12), '★')
        elif kind == 'swap':
            bottom = lane.y + lane.h - 1
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawPolygon([QPointF(x - 4, bottom), QPointF(x + 4, bottom), QPointF(x, bottom - 6)])
            painter.setBrush(Qt.NoBrush)
        else:
            painter.setPen(pens['dash_dim'])
            painter.drawLine(QPointF(x, lane.y + 1), QPointF(x, lane.y + lane.h - 1))
            label = {'mon': str(event.get('s') or ''), 'dead': '倒下', 'brk': '破弱'}.get(kind, kind)
            self._lane_label(painter, colors, metrics, lane, x, label, colors['dim'])

    def _draw_logs(self, painter, colors, pens, metrics, lane, event):
        x = self.x_at(event['t'])
        level = event.get('l')
        ckey = LEVEL_COLORS.get(level, colors['dim'].name())
        pen = pens['log'].get(ckey)
        if pen is None:
            pen = pens['log'][ckey] = QPen(QColor(ckey), 1)
        painter.setPen(pen)
        painter.drawLine(QPointF(x, lane.y + 3), QPointF(x, lane.y + lane.h - 3))

    def _playhead_pill_rect(self, t, metrics=None):
        if metrics is None:
            _, metrics = self._get_mono_font()
        hbar = self.scroll_area.horizontalScrollBar().value()
        vbar = self.scroll_area.verticalScrollBar().value()
        vw = self.scroll_area.viewport().width()
        cx = self.x_at(t)
        t_txt = f'{t:.3f}s'
        tw = metrics.horizontalAdvance(t_txt) + 16
        right_edge = hbar + vw - 4
        left_edge = hbar + self.label_w + 4
        px = cx + 7
        if px + tw > right_edge and cx - 7 - tw >= left_edge:
            px = cx - 7 - tw
        elif px + tw > right_edge:
            px = max(left_edge, right_edge - tw)
        return t_txt, QRectF(px, vbar + 3, tw, 16)

    def _hover_pill_rect(self, t, metrics=None):
        if metrics is None:
            _, metrics = self._get_mono_font()
        hbar = self.scroll_area.horizontalScrollBar().value()
        vbar = self.scroll_area.verticalScrollBar().value()
        vw = self.scroll_area.viewport().width()
        hx = self.x_at(t)
        t_txt = f'{t:.2f}s'
        tw = metrics.horizontalAdvance(t_txt) + 12
        right_edge = hbar + vw - 4
        left_edge = hbar + self.label_w + 4
        px = hx + 6
        if px + tw > right_edge and hx - 6 - tw >= left_edge:
            px = hx - 6 - tw
        elif px + tw > right_edge:
            px = max(left_edge, right_edge - tw)
        return t_txt, QRectF(px, vbar + 4, tw, 15)

    def _hover_rect(self, t):
        if t is None:
            return None
        vbar = self.scroll_area.verticalScrollBar().value()
        hx = self.x_at(t)
        _, pill = self._hover_pill_rect(t)
        left = min(hx - 4, pill.left() - 2)
        right = max(hx + 4, pill.right() + 2)
        return QRect(int(left), vbar, int(right - left) + 2, self.scroll_area.viewport().height())

    def _set_hover_t(self, t):
        if t is not None and self._hover_t is not None and abs(t - self._hover_t) < 0.0005:
            return
        if t is None and self._hover_t is None:
            return
        old, self._hover_t = self._hover_t, t
        for rect in (self._hover_rect(old), self._hover_rect(t)):
            if rect is not None:
                self.update(rect)

    def _draw_sticky(self, painter, colors, small, metrics, t_lo, t_hi):
        hbar = self.scroll_area.horizontalScrollBar().value()
        vbar = self.scroll_area.verticalScrollBar().value()
        viewport = self.scroll_area.viewport()
        dark = isDarkTheme()
        mono, mono_metrics = self._get_mono_font()
        # 左边的泳道名 + 右侧滚动渐变遮罩
        painter.fillRect(QRectF(hbar, vbar, self.label_w, viewport.height()), colors['header'])
        fade_x = hbar + self.label_w
        hgrad = QLinearGradient(fade_x, vbar, fade_x + 8, vbar)
        hgrad.setColorAt(0.0, QColor(0, 0, 0, 48 if dark else 22))
        hgrad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(QRectF(fade_x, vbar + RULER_H, 8, viewport.height() - RULER_H), hgrad)
        painter.setFont(small)
        for lane in self.lanes:
            if lane.y + lane.h < vbar + RULER_H or lane.y > vbar + viewport.height():
                continue
            rect = QRectF(hbar + 8, lane.y, self.label_w - 12, lane.h)
            painter.setPen(colors['text'] if lane.kind != 'read' else colors['dim'])
            painter.drawText(rect, Qt.AlignVCenter | Qt.AlignLeft,
                             metrics.elidedText(lane.label, Qt.ElideMiddle, int(rect.width())))
        # 顶上的时间刻度 + 底部滚动渐变遮罩
        painter.fillRect(QRectF(hbar, vbar, viewport.width(), RULER_H), colors['header'])
        vgrad = QLinearGradient(hbar, vbar + RULER_H, hbar, vbar + RULER_H + 6)
        vgrad.setColorAt(0.0, QColor(0, 0, 0, 45 if dark else 20))
        vgrad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(QRectF(fade_x, vbar + RULER_H, viewport.width() - self.label_w, 6), vgrad)
        step = self._tick_step()
        t = int(t_lo / step) * step
        painter.setFont(mono)
        painter.setPen(colors['dim'])
        while t <= t_hi:
            x = self.x_at(t)
            if x >= hbar + self.label_w:
                label = f'{t:.2f}'.rstrip('0').rstrip('.') + 's'
                painter.drawLine(QPointF(x, vbar + RULER_H - 6), QPointF(x, vbar + RULER_H))
                painter.drawText(QPointF(x + 3, vbar + RULER_H - 8), label)
            t += step
        if self.cursor_t is not None and self.x_at(self.cursor_t) >= hbar + self.label_w:
            cx = self.x_at(self.cursor_t)
            playhead_color = QColor('#F87171' if dark else '#E04848')
            # 播放头顶部游标与时间戳微胶囊
            painter.setPen(Qt.NoPen)
            painter.setBrush(playhead_color)
            cap = QPainterPath()
            cap.moveTo(cx - 5, vbar + 2)
            cap.lineTo(cx + 5, vbar + 2)
            cap.lineTo(cx + 5, vbar + 9)
            cap.lineTo(cx, vbar + 14)
            cap.lineTo(cx - 5, vbar + 9)
            cap.closeSubpath()
            painter.drawPath(cap)
            t_txt, pill = self._playhead_pill_rect(self.cursor_t, mono_metrics)
            if dark:
                pill_bg, pill_border, pill_ink = QColor(248, 113, 113, 52), QColor(248, 113, 113, 110), QColor('#FECACA')
            else:
                pill_bg, pill_border, pill_ink = QColor(220, 38, 38, 28), QColor(185, 28, 28, 100), QColor('#991B1B')
            painter.setPen(QPen(pill_border, 1))
            painter.setBrush(pill_bg)
            painter.drawRoundedRect(pill, 4, 4)
            painter.setPen(pill_ink)
            painter.drawText(pill, Qt.AlignCenter, t_txt)
        else:
            pill = None
        if self._hover_t is not None and not self._dragging and self.x_at(self._hover_t) >= hbar + self.label_w:
            htxt, hpill = self._hover_pill_rect(self._hover_t, mono_metrics)
            if pill is None or not hpill.intersects(pill.adjusted(-2, 0, 2, 0)):
                hbg = QColor(colors['lane'])
                hbg.setAlpha(235)
                painter.setPen(QPen(colors['off'], 1))
                painter.setBrush(hbg)
                painter.drawRoundedRect(hpill, 4, 4)
                painter.setPen(colors['text'])
                painter.drawText(hpill, Qt.AlignCenter, htxt)
        painter.fillRect(QRectF(hbar, vbar, self.label_w, RULER_H), colors['header'])
        if self.label_w >= 150:
            painter.setFont(small)
            painter.setPen(colors['dim'])
            painter.drawText(QRectF(hbar + 8, vbar, self.label_w - 12, RULER_H), Qt.AlignVCenter | Qt.AlignLeft,
                             'Ctrl+滚轮缩放  点或拖红线定位')

    # ---------- 鼠标 ----------

    def _hit(self, pos):
        x, y = pos.x(), pos.y()
        hbar = self.scroll_area.horizontalScrollBar().value()
        if self.run is None or x < hbar + self.label_w:
            return None, None
        t = self.t_at(x)
        tolerance = 5 / self.pps
        for lane in self.lanes:
            if lane.y <= y <= lane.y + lane.h:
                best, best_d = None, None
                for item in self._visible(lane, t - tolerance, t + tolerance):
                    t0, t1 = _start(item), _end(item)
                    d = 0 if t0 <= t <= t1 else min(abs(t - t0), abs(t - t1))
                    if lane.kind == 'game' and t1 > t0 and d == 0:
                        d = tolerance  # 演出那一段最后才轮到, 先给段里的出招
                    if d <= tolerance and (best_d is None or d < best_d):
                        best, best_d = item, d
                return lane, best
        return None, None

    def _tooltip(self, lane, item):
        run = self.run
        if lane.kind == 'game' and isinstance(item, dict):
            return self._game_tooltip(item)
        if isinstance(item, dict):
            kind, text = describe(run, item)
            source = source_text(item)
            return f"{item.get('t', 0):.3f}s  {kind}  {text}" + (f'\n{source}' if source else '')
        if isinstance(item, Span):
            text = f'{item.label}  {item.t0:.3f}–{item.t1:.3f}s  ({item.t1 - item.t0:.3f}s)'
            if lane.kind == 'field' and item.shaky:
                text += ('\nHUD 淡入淡出, 只认到一个号码: 框架把第一个没认到的格子当当前角色, 这一段认的人不可信'
                         '\n分圈、在场时长、按键归属都不算它')
            if lane.kind == 'field' and item.seen < item.t1 - 0.02:
                text += f'\n最后一次看到 {item.seen:.3f}s, 之后 {item.t1 - item.seen:.2f}s 轴没看 HUD(画淡的部分)'
            if item.event is not None and lane.kind in ('keys', 'mouse'):
                source = source_text(item.event)
                if source:
                    text += '\n' + source
            return text
        kind, text = describe(run, item.event)
        if item.count > 1:
            text = f'{item.label} 连按 {item.count} 下  {item.t:.3f}–{item.t1:.3f}s'
        if item.hidden and item.slot is not None:
            text += f'  (HUD 不在或没认全, 算{run.char_name(item.slot)}的)'
        source = source_text(item.event)
        return f'{item.t:.3f}s  {text}' + (f'\n{source}' if source else '')

    def _game_tooltip(self, item):
        """同一刻常有好几件(延奏、变奏、协奏用掉、换人同一毫秒): 附近的都列出来, 在演出里再说一句。"""
        run = self.run
        if item['k'] == 'stop':
            near = [item]
        else:
            tolerance = max(0.03, 6 / self.pps)
            near = [e for e in run.game.between(item['t'] - tolerance, item['t'] + tolerance)
                    if _game_shown(e) and e['k'] != 'stop'][:8] or [item]
        lines = [f"{e['t']:.3f}s  {game_text(e, run.game_name)}" for e in near]
        stop = run.game.stop_at(item['t']) if item['k'] != 'stop' else None
        if stop is not None:
            lines.append(f"(在演出里: {game_text(stop, run.game_name)})")
        return '\n'.join(lines)

    def _cursor_rect(self, t):
        if t is None:
            return None
        vbar = self.scroll_area.verticalScrollBar().value()
        cx = self.x_at(t)
        _, pill = self._playhead_pill_rect(t)
        left = min(cx - 8, pill.left() - 2)
        right = max(cx + 8, pill.right() + 2)
        # 竖线/光晕/三角游标与顶上动态宽(含右缘左翻)时间标签的并集
        return QRect(int(left), vbar, int(right - left) + 2, self.scroll_area.viewport().height())

    def _move_cursor(self, t):
        # 拖的时候只重画新旧两条线附近, 不整片重画
        old, self.cursor_t = self.cursor_t, t
        for rect in (self._cursor_rect(old), self._cursor_rect(t)):
            if rect is not None:
                self.update(rect)

    def _near_cursor(self, x):
        return self.cursor_t is not None and abs(x - self.x_at(self.cursor_t)) <= 5

    def _drag_t(self, x):
        """拖到可视区左右边上顺带滚动。"""
        bar = self.scroll_area.horizontalScrollBar()
        left = bar.value() + self.label_w
        right = bar.value() + self.scroll_area.viewport().width()
        if x > right - DRAG_EDGE:
            bar.setValue(int(bar.value() + min(DRAG_SCROLL, x - (right - DRAG_EDGE))))
        elif x < left + DRAG_EDGE:
            bar.setValue(int(bar.value() - min(DRAG_SCROLL, left + DRAG_EDGE - x)))
        x = max(x, bar.value() + self.label_w)
        return max(0.0, min(self.run.duration, self.t_at(x)))

    def mouseMoveEvent(self, event):
        x = event.position().x()
        if self._dragging:
            self._set_hover_t(None)
            if event.buttons() & Qt.LeftButton:
                self._drag_moved = True
                self._move_cursor(self._drag_t(x))
                self.timeDragged.emit(self.cursor_t)
            return
        hbar = self.scroll_area.horizontalScrollBar().value()
        if self.run is not None and x >= hbar + self.label_w:
            self._set_hover_t(max(0.0, min(self.run.duration, self.t_at(x))))
        else:
            self._set_hover_t(None)
        self.setCursor(Qt.SizeHorCursor if self._near_cursor(x) else Qt.ArrowCursor)
        lane, item = self._hit(event.position())
        if item is not None:
            QToolTip.showText(event.globalPosition().toPoint(), self._tooltip(lane, item), self)
        else:
            QToolTip.hideText()

    def leaveEvent(self, event):
        self._set_hover_t(None)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        x = event.position().x()
        if event.button() != Qt.LeftButton or self.run is None \
                or x < self.scroll_area.horizontalScrollBar().value() + self.label_w:
            return
        # 点哪儿红线到哪儿, 按住不放就能拖
        self._dragging, self._drag_moved = True, False
        self._set_hover_t(None)
        self.setCursor(Qt.SizeHorCursor)
        QToolTip.hideText()
        self._move_cursor(max(0.0, min(self.run.duration, self.t_at(x))))
        self.timeClicked.emit(self.cursor_t)
        _, item = self._hit(event.position())
        if isinstance(item, dict):
            self.eventClicked.emit(item)

    def mouseReleaseEvent(self, event):
        if not self._dragging:
            return
        self._dragging = False
        self.setCursor(Qt.SizeHorCursor if self._near_cursor(event.position().x()) else Qt.ArrowCursor)
        if self._drag_moved:
            # 松手才对表格: 拖的途中选行、滚表格太费
            self.timeClicked.emit(self.cursor_t)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            factor = 1.25 if event.angleDelta().y() > 0 else 0.8
            base_pps = self._target_pps if self._zoom_spring.is_running() else self.pps
            self.set_zoom(base_pps * factor, self.t_at(event.position().x()), animate=True)
            event.accept()
            return
        if event.modifiers() & Qt.ShiftModifier:
            delta = event.angleDelta().y() or event.angleDelta().x()
            if not delta:
                delta = event.pixelDelta().y() or event.pixelDelta().x()
            if delta:
                bar = self.scroll_area.horizontalScrollBar()
                bar.setValue(int(bar.value() - delta * 0.8))
                event.accept()
                return
        super().wheelEvent(event)


BOX_COLORS = {'found': '#3DB37A', 'missed': '#E8871E', 'color': '#B05CD6', 'mark': '#D4A017'}
# 光标前后这么久内读过的框都叠到画面上(读屏是一段一段合并的, 一帧 0.25 秒)
BOX_WINDOW = 0.15
FRAME_CACHE = 24
# 两帧隔这么久就说明轴那段时间没取画面
FRAME_GAP_NOTE = 0.6
# 画面缩放: 按「全图」的倍数算, 滚一格乘/除这么多
ZOOM_MAX = 8.0
ZOOM_STEP = 1.25
# 放大到这么多倍时, 标清存的局提醒一下会糊
ZOOM_BLUR_NOTE = 2.0
# 常看的几处(占画面的比例 x, y, 宽, 高), 按 16:9 鸣潮默认 HUD 估的
ZOOM_PRESETS = [
    ('技能栏', (0.70, 0.84, 0.30, 0.16)),
    ('协奏', (0.34, 0.83, 0.32, 0.17)),
    ('队伍', (0.86, 0.15, 0.14, 0.40)),
    ('Boss', (0.30, 0.0, 0.40, 0.12)),
]
# 画面底色(影院: 黑边)
STAGE_BG = '#0E0E12'
# 播放: 每这么多毫秒走一步; 速度可选(画面一秒 4 帧, 慢放看得清)
PLAY_MS = 40
SPEEDS = (0.25, 0.5, 1.0, 2.0)
DEFAULT_SPEED = 0.5
# 「此刻」: 日志看前后几秒、最多几条; 读屏最多列几处; 接下来列几条
NOW_LOG_WINDOW = 1.5
NOW_LOGS = 6
NOW_READS = 8
NOW_NEXT = 5
NOW_GAME = 8
# 画面左上角「操作」那一行: 只看这么多秒内按的键, 最多这么多个, 最后一个按下不到 OP_FLASH 秒时亮着
OPS_WINDOW = 2.0
OPS_MAX = 6
OP_FLASH = 0.3


def _num_text(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    return f'{value:.2f}'


class FrameView(QWidget):
    """一帧画面(C1 影院布局里的主角), 上面叠这一刻读过的框和左上角的「此刻」信息。框是原分辨率坐标, 按画面宽度缩。
    能放大看: 滚轮以鼠标为中心缩放, 左键拖动平移, 双击回到全图; 放大时右上角有小地图, 点它跳过去。
    换帧时缩放和位置不变(逐帧看同一块)。"""
    zoomChanged = Signal(float)

    def __init__(self):
        super().__init__()
        self.image = None
        self.source_w = None
        self.boxes = []
        self.message = ''
        # 左上角叠的信息: {'title', 'time', 'field': (名字, 颜色, 文字), 'ops': [(键, 几秒前, 切给几号位或 None)],
        #                  'hold': (名字, 进度 0~1, 文字)}
        self.overlay = None
        # 这帧之后轴好久没取画面时的提醒, 叠在信息框最下面
        self.frame_note = ''
        self.show_boxes = True
        self.show_overlay = True
        self.zoom = 1.0
        # 视野中心落在画面的哪(0~1, 0~1)
        self.center = (0.5, 0.5)
        self._drag = None
        self._minimap_drag = False
        self._clip_cache = (None, None)
        self._overlay_fonts = None
        self._box_font_cache = None
        self._minimap_alpha = 0.0
        self._minimap_shown = False
        self._minimap_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_minimap_alpha, owner=self)
        self.setMinimumSize(320, 180)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)

    def sizeHint(self):
        return QSize(800, 450)

    def set_frame(self, image, source_w=None, boxes=(), message='', *, overlay=_UNSET, note=_UNSET):
        self.image, self.source_w, self.boxes, self.message = image, source_w, list(boxes), message
        if overlay is not _UNSET:
            self.overlay = overlay
        if note is not _UNSET:
            self.frame_note = note
        self._sync_minimap_target(snap=image is None or image.isNull())
        self._update_cursor()
        self.update()

    def set_overlay(self, overlay, note=None):
        self.overlay = overlay
        if note is not None:
            self.frame_note = note
        self.update()

    # ---------- 缩放 ----------

    def fit_rect(self):
        """全图时画面占的地方(按比例塞进控件, 居中)。"""
        if self.image is None or self.image.isNull():
            return None
        iw, ih = self.image.width(), self.image.height()
        scale = min(self.width() / iw, self.height() / ih)
        w, h = iw * scale, ih * scale
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def _clamped(self, center, w, h):
        """视野不出画面: 放大后比控件还宽(高)的那一边, 中心离边至少半个控件; 没铺满的那一边居中。"""
        out = []
        for c, size, view in ((center[0], w, self.width()), (center[1], h, self.height())):
            if size <= view:
                out.append(0.5)
            else:
                half = view / (2 * size)
                out.append(min(1 - half, max(half, c)))
        return tuple(out)

    def image_rect(self):
        fit = self.fit_rect()
        if fit is None or self.zoom <= 1.0:
            return fit
        w, h = fit.width() * self.zoom, fit.height() * self.zoom
        cx, cy = self._clamped(self.center, w, h)
        return QRectF(self.width() / 2 - cx * w, self.height() / 2 - cy * h, w, h)

    def set_zoom(self, zoom, center=None, anchor=None):
        """zoom 按全图的倍数(1 是全图)。center 给了就把那一点(0~1)放到中间;
        anchor 给了(控件坐标)就让鼠标底下那一点缩放前后不动。"""
        fit = self.fit_rect()
        zoom = max(1.0, min(ZOOM_MAX, float(zoom)))
        if fit is None:
            self.zoom = zoom
            self.center = center or self.center
            self._sync_minimap_target(snap=True)
            self.zoomChanged.emit(self.zoom)
            return
        old = self.image_rect()
        w, h = fit.width() * zoom, fit.height() * zoom
        if center is None and anchor is not None and old is not None:
            u = (anchor.x() - old.x()) / old.width()
            v = (anchor.y() - old.y()) / old.height()
            center = ((self.width() / 2 - anchor.x()) / w + u, (self.height() / 2 - anchor.y()) / h + v)
        elif center is None:
            center = self._clamped(self.center, old.width(), old.height()) if old is not None else self.center
        self.zoom = zoom
        self.center = (0.5, 0.5) if zoom <= 1.0 else self._clamped(center, w, h)
        self._sync_minimap_target()
        self._update_cursor()
        self.update()
        self.zoomChanged.emit(self.zoom)

    def zoom_to(self, region):
        """放大到画面里的一块 (x, y, 宽, 高), 都是 0~1 的比例; 刚好装下。"""
        x, y, w, h = region
        self.set_zoom(min(1.0 / max(w, 1e-3), 1.0 / max(h, 1e-3)), center=(x + w / 2, y + h / 2))

    def reset_zoom(self):
        self.set_zoom(1.0, center=(0.5, 0.5))

    def _minimap_box(self):
        """小地图绘制矩形(淡出期间 zoom 已回到 1.0 时仍返回有效矩形)。"""
        fit = self.fit_rect()
        if fit is None:
            return None
        w = min(200.0, max(96.0, self.width() * 0.22))
        h = w * self.image.height() / self.image.width()
        return QRectF(self.width() - w - 8, 8, w, h)

    def minimap_rect(self):
        if self.zoom <= 1.0:
            return None
        return self._minimap_box()

    def _sync_minimap_target(self, *, snap: bool = False):
        has_img = self.image is not None and not self.image.isNull()
        if not has_img:
            self._minimap_shown = False
            self._minimap_spring.snap(0.0)
            return
        want_mini = self.zoom > 1.001
        if snap:
            self._minimap_shown = want_mini
            self._minimap_spring.snap(1.0 if want_mini else 0.0)
        elif want_mini != self._minimap_shown:
            self._minimap_shown = want_mini
            self._minimap_spring.set_target(1.0 if want_mini else 0.0)

    def _visible_part(self):
        """视野框在画面里的比例 (x, y, 宽, 高)。"""
        rect = self.image_rect()
        x0 = max(0.0, -rect.x() / rect.width())
        y0 = max(0.0, -rect.y() / rect.height())
        x1 = min(1.0, (self.width() - rect.x()) / rect.width())
        y1 = min(1.0, (self.height() - rect.y()) / rect.height())
        return x0, y0, x1 - x0, y1 - y0

    def _minimap_jump(self, pos):
        mini = self.minimap_rect()
        if mini is None:  # 拖着小地图时滚轮缩回原大小、双击复原或者换了画面: 小地图没了, 不拖了
            self._minimap_drag = False
            return
        u = min(1.0, max(0.0, (pos.x() - mini.x()) / mini.width()))
        v = min(1.0, max(0.0, (pos.y() - mini.y()) / mini.height()))
        self.set_zoom(self.zoom, center=(u, v))

    def _update_cursor(self):
        if self._drag is not None:
            self.setCursor(Qt.ClosedHandCursor)
        elif self.zoom > 1.0 and self.image is not None:
            self.setCursor(Qt.OpenHandCursor)
        else:
            self.unsetCursor()

    def wheelEvent(self, event):
        if self.fit_rect() is None:
            return super().wheelEvent(event)
        steps = event.angleDelta().y() / 120
        if not steps:
            return
        self.set_zoom(self.zoom * ZOOM_STEP ** steps, anchor=event.position())
        event.accept()

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton or self.fit_rect() is None:
            return super().mousePressEvent(event)
        mini = self.minimap_rect()
        if mini is not None and mini.contains(event.position()):
            self._minimap_drag = True
            self._minimap_jump(event.position())
        elif self.zoom > 1.0:
            self._drag = (event.position(), self.center)
            self._update_cursor()
        event.accept()

    def mouseMoveEvent(self, event):
        if self._minimap_drag:
            self._minimap_jump(event.position())
        elif self._drag is not None:
            start, center = self._drag
            rect = self.image_rect()
            delta = event.position() - start
            self.center = self._clamped((center[0] - delta.x() / rect.width(), center[1] - delta.y() / rect.height()),
                                        rect.width(), rect.height())
            self.update()
        else:
            mini = self.minimap_rect()
            if mini is not None and mini.contains(event.position()):
                self.setCursor(Qt.PointingHandCursor)
            else:
                self._update_cursor()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag = None
            self._minimap_drag = False
            self._update_cursor()
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self.fit_rect() is not None:
            self.reset_zoom()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    # ---------- 画 ----------

    def _stage_clip(self, stage_rect):
        key = (stage_rect.width(), stage_rect.height())
        if self._clip_cache[0] != key:
            clip = QPainterPath()
            clip.addRoundedRect(stage_rect.adjusted(0.5, 0.5, -0.5, -0.5), 10.0, 10.0)
            self._clip_cache = (key, clip)
        return self._clip_cache[1]

    def _get_overlay_fonts(self):
        if self._overlay_fonts is None:
            base = QFont(self.font())
            size = base.pointSizeF() if base.pointSizeF() > 0 else 9.0
            bold = QFont(base)
            bold.setBold(True)
            mono = _make_mono_font(base, size, bold=True)
            small = QFont(base)
            small.setPointSizeF(max(7.0, size * 0.9))
            self._overlay_fonts = (
                base, bold, mono, small,
                QFontMetrics(base), QFontMetrics(bold), QFontMetrics(mono), QFontMetrics(small),
            )
        return self._overlay_fonts

    def _get_box_font(self):
        if self._box_font_cache is None:
            small = QFont(self.font())
            small.setPointSizeF(max(7.0, small.pointSizeF() * 0.8))
            self._box_font_cache = (small, QFontMetrics(small))
        return self._box_font_cache

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (event.Type.FontChange, event.Type.DevicePixelRatioChange):
            self._overlay_fonts = None
            self._box_font_cache = None

    def _on_minimap_alpha(self, value: float):
        new_alpha = max(0.0, min(1.0, float(value)))
        if new_alpha == self._minimap_alpha:
            return
        self._minimap_alpha = new_alpha
        mini = self._minimap_box()
        if mini is not None:
            self.update(mini.adjusted(-4, -4, 4, 4).toAlignedRect())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        stage_rect = QRectF(self.rect())
        painter.setClipPath(self._stage_clip(stage_rect))
        painter.fillRect(self.rect(), QColor(STAGE_BG))
        target = self.image_rect()
        if target is None:
            # 影院舞台始终为深底(#0E0E12), 浅色主题下也不能用 text_tertiary(#63687A)
            cam = kit_icon('camera', _STAGE_DIM).pixmap(QSize(32, 32), self.devicePixelRatioF())
            cx = (self.width() - 32) / 2
            cy = max(12.0, self.height() / 2 - 36)
            painter.drawPixmap(QPointF(cx, cy), cam)
            painter.setPen(QColor(_STAGE_DIM))
            painter.drawText(self.rect().adjusted(24, int(cy + 40), -24, 0),
                             Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, self.message)
        else:
            painter.drawImage(target, self.image)
            if self.source_w and self.show_boxes:
                self._paint_boxes(painter, target)
            if self._minimap_alpha > 0.01:
                painter.save()
                painter.setOpacity(self._minimap_alpha)
                self._paint_minimap(painter)
                painter.restore()
        if self.show_overlay and (self.overlay or self.frame_note):
            self._paint_overlay(painter)
        painter.setClipping(False)
        border_rect = stage_rect.adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(theme.color('border'), 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(border_rect, 10.0, 10.0)
        # Subtle top cinema stage specular rim
        rim = QLinearGradient(border_rect.left(), border_rect.top(), border_rect.left(), border_rect.top() + 36.0)
        rim.setColorAt(0.0, QColor(255, 255, 255, 26))
        rim.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.setPen(QPen(rim, 1.0))
        painter.drawRoundedRect(border_rect.adjusted(0.5, 0.5, -0.5, -0.5), 9.5, 9.5)

    def _paint_minimap(self, painter):
        mini = self._minimap_box()
        if mini is None:
            return
        painter.fillRect(mini.adjusted(-2, -2, 2, 2), QColor(0, 0, 0, 170))
        painter.drawImage(mini, self.image)
        x, y, w, h = self._visible_part()
        view = QRectF(mini.x() + x * mini.width(), mini.y() + y * mini.height(), w * mini.width(), h * mini.height())
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(theme.color('accent'), 2))
        painter.drawRect(view)

    def _paint_overlay(self, painter):
        """左上角一块半透明的「此刻」: 第几圈 + 时间 / 谁在场 + 这一段多久 / 最近按了什么 / 按住什么、按了多久。"""
        o = self.overlay or {}
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        base, bold, mono, small, fm, fb, fmono, fs = self._get_overlay_fonts()
        text_color, dim = QColor('#EDEDF2'), QColor('#A6A6B3')
        pad, gap, bar_w = 10, 6, 72
        limit = max(160, int(self.width() * 0.6))
        rows = []
        title, clock = o.get('title') or '', o.get('time') or ''
        if title or clock:
            width = fb.horizontalAdvance(title) + (8 if title else 0) + fmono.horizontalAdvance(clock)
            rows.append(('head', max(fb.height(), fmono.height()), width))
        field = o.get('field')
        if field:
            chip_w = fb.horizontalAdvance(field[0]) + 14
            rows.append(('field', fb.height() + 6, chip_w + 8 + fm.horizontalAdvance(field[2])))
        ops, chips = o.get('ops'), []
        if ops is not None:
            # 一个键一块: 文字 + 左右留白, 切人的前面多一个号位颜色的点; 太宽从最早的扔
            for text, age, slot in ops:
                chips.append((text, age, slot, fb.horizontalAdvance(text) + 12 + (10 if slot is not None else 0)))
            op_tail = f'{ops[-1][1]:.2f}s前' if ops else f'{OPS_WINDOW:g} 秒内没按键'
            op_head = fm.horizontalAdvance('操作') + 8
            while len(chips) > 1 and op_head + sum(c[3] + 4 for c in chips) + 2 + fs.horizontalAdvance(op_tail) > limit:
                chips.pop(0)
            rows.append(('ops', fm.height() + 4,
                         op_head + sum(c[3] + 4 for c in chips) + 2 + fs.horizontalAdvance(op_tail)))
        hold = o.get('hold')
        if hold:
            rows.append(('hold', fm.height(), fm.horizontalAdvance(hold[0]) + 8 + bar_w + 8 + fm.horizontalAdvance(hold[2])))
        note = fs.elidedText(self.frame_note, Qt.ElideRight, limit) if self.frame_note else ''
        if note:
            rows.append(('note', fs.height(), fs.horizontalAdvance(note)))
        if not rows:
            painter.restore()
            return
        width = min(limit, max(w for _, _, w in rows)) + 2 * pad
        height = sum(h for _, h, _ in rows) + gap * (len(rows) - 1) + 2 * pad - 2
        box = QRectF(12, 12, width, height)
        painter.setPen(QPen(QColor(255, 255, 255, 26), 1))
        painter.setBrush(QColor(16, 16, 22, 214))
        painter.drawRoundedRect(box, 11, 11)
        # 玻璃顶部微高光边
        painter.setPen(QPen(QColor(255, 255, 255, 42), 1))
        painter.drawLine(QPointF(box.left() + 10, box.top() + 0.5), QPointF(box.right() - 10, box.top() + 0.5))
        y = box.y() + pad - 1
        x0 = box.x() + pad
        for kind, h, _ in rows:
            if kind == 'head':
                x = x0
                if title:
                    painter.setFont(bold)
                    painter.setPen(text_color)
                    painter.drawText(QRectF(x, y, fb.horizontalAdvance(title) + 2, h), Qt.AlignVCenter | Qt.AlignLeft,
                                     title)
                    x += fb.horizontalAdvance(title) + 8
                painter.setFont(mono)
                painter.setPen(_readable_on(theme.color('accent'), _OVERLAY_WORST_BG, 4.5))
                painter.drawText(QRectF(x, y, fmono.horizontalAdvance(clock) + 4, h), Qt.AlignVCenter | Qt.AlignLeft,
                                 clock)
            elif kind == 'field':
                name, color, text = field
                chip = QRectF(x0, y, fb.horizontalAdvance(name) + 14, h)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(color))
                painter.drawRoundedRect(chip, 5, 5)
                painter.setFont(bold)
                painter.setPen(QColor('#101014'))
                painter.drawText(chip, Qt.AlignCenter, name)
                painter.setFont(base)
                painter.setPen(text_color)
                rest = box.right() - pad - chip.right() - 8
                painter.drawText(QRectF(chip.right() + 8, y, rest, h), Qt.AlignVCenter | Qt.AlignLeft,
                                 fm.elidedText(text, Qt.ElideRight, int(rest)))
            elif kind == 'ops':
                painter.setFont(base)
                painter.setPen(dim)
                painter.drawText(QRectF(x0, y, op_head, h), Qt.AlignVCenter | Qt.AlignLeft, '操作')
                x = x0 + op_head
                for i, (text, age, slot, chip_w) in enumerate(chips):
                    # 越早按的越淡; 最后一个刚按下时整块亮起来, 播放时看得出「这一下按了」
                    fade = 1.0 - 0.55 * min(1.0, age / OPS_WINDOW)
                    fresh = i == len(chips) - 1 and age < OP_FLASH
                    chip = QRectF(x, y, chip_w, h)
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QColor('#EDEDF2') if fresh else QColor(255, 255, 255, int(16 + 30 * fade)))
                    painter.drawRoundedRect(chip, 5, 5)
                    tx = x + 6
                    if slot is not None:
                        dot = QColor(SLOT_COLORS[slot % len(SLOT_COLORS)])
                        painter.setBrush(dot)
                        painter.drawEllipse(QRectF(tx, y + h / 2 - 3, 6, 6))
                        tx += 10
                    painter.setFont(bold)
                    painter.setPen(QColor('#101014') if fresh else QColor(237, 237, 242, int(255 * fade)))
                    painter.drawText(QRectF(tx, y, chip.right() - tx, h), Qt.AlignCenter, text)
                    x += chip_w + 4
                painter.setFont(small)
                painter.setPen(dim)
                painter.drawText(QRectF(x + 2, y, fs.horizontalAdvance(op_tail) + 4, h), Qt.AlignVCenter | Qt.AlignLeft,
                                 op_tail)
            elif kind == 'hold':
                name, frac, text = hold
                painter.setFont(base)
                painter.setPen(dim)
                label_w = fm.horizontalAdvance(name)
                painter.drawText(QRectF(x0, y, label_w + 2, h), Qt.AlignVCenter | Qt.AlignLeft, name)
                bar = QRectF(x0 + label_w + 8, y + h / 2 - 2, bar_w, 4)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(255, 255, 255, 36))
                painter.drawRoundedRect(bar, 2, 2)
                painter.setBrush(theme.accent())
                painter.drawRoundedRect(QRectF(bar.x(), bar.y(), bar.width() * max(0.0, min(1.0, frac)), 4), 2, 2)
                painter.setPen(text_color)
                painter.drawText(QRectF(bar.right() + 8, y, fm.horizontalAdvance(text) + 4, h),
                                 Qt.AlignVCenter | Qt.AlignLeft, text)
            else:
                painter.setFont(small)
                painter.setPen(theme.color('warning'))
                painter.drawText(QRectF(x0, y, width - 2 * pad, h), Qt.AlignVCenter | Qt.AlignLeft, note)
            y += h + gap
        painter.restore()

    def _paint_boxes(self, painter, target):
        k = target.width() / self.source_w
        small, metrics = self._get_box_font()
        painter.setFont(small)
        for (x, y, w, h), color, label in self.boxes:
            rect = QRectF(target.x() + x * k, target.y() + y * k, max(2.0, w * k), max(2.0, h * k))
            painter.setPen(QPen(QColor(color), 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(rect)
            if label:
                text = metrics.elidedText(label, Qt.ElideRight, 160)
                back = QRectF(rect.x(), rect.y() - metrics.height() - 1, metrics.horizontalAdvance(text) + 6,
                              metrics.height())
                if back.y() < max(0.0, target.y()):
                    back.moveTop(rect.bottom() + 1)
                fill = QColor(color)
                painter.fillRect(back, fill)
                painter.setPen(_ink_on(fill))
                painter.drawText(back.adjusted(3, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, text)


class CropView(QWidget):
    """读屏那块原图, 按整数倍放大(不插值, 像素看得清)。"""

    def __init__(self):
        super().__init__()
        self.image = None
        self.setFixedHeight(120)
        self.setMinimumWidth(120)

    def set_image(self, image):
        self.image = image
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        clip = QPainterPath()
        clip.addRoundedRect(r, 8.0, 8.0)
        painter.setClipPath(clip)
        painter.fillRect(self.rect(), theme.color('window'))
        if self.image is None or self.image.isNull():
            return
        iw, ih = self.image.width(), self.image.height()
        fit = min(self.width() / iw, self.height() / ih)
        scale = max(1, int(fit)) if fit >= 1 else fit
        w, h = iw * scale, ih * scale
        painter.drawImage(QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h), self.image)
        painter.setClipping(False)
        painter.setPen(QPen(theme.color('border'), 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 8.0, 8.0)


class FramePanel(QWidget):
    """画面这一块: 上面一排缩放, 中间画面(左上角叠此刻信息, 读屏框), 下面播放条。"""
    stepped = Signal(float)
    eventStep = Signal(int)
    playToggled = Signal()

    def __init__(self):
        super().__init__()
        self.run = None
        self.media = None
        self.index = -1
        self.t = 0.0
        self.boxed = []
        self._boxed_starts = []
        self._boxed_max_ends = []
        self._zoom_style_key = None
        self.speed = DEFAULT_SPEED
        self._cache = collections.OrderedDict()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        # 缩放这一排: 全图 + 常看的几处, 右边是放大倍数和这局存的分辨率
        zoom_holder = QFrame()
        zoom_holder.setObjectName('stageBar')
        zoom_bar = QHBoxLayout(zoom_holder)
        zoom_bar.setContentsMargins(6, 4, 10, 4)
        zoom_bar.setSpacing(4)
        self.zoom_buttons = []
        for text, region in [('全图', None)] + ZOOM_PRESETS:
            button = PushButton(text, variant='subtle', size='small')
            button.setToolTip('回到整张画面(双击画面也行)' if region is None else f'放大看{text}那一块')
            button.clicked.connect(lambda _=False, r=region: self.view.reset_zoom() if r is None else self.view.zoom_to(r))
            zoom_bar.addWidget(button)
            self.zoom_buttons.append(button)
        zoom_bar.addStretch(1)
        self.zoom_label = BodyLabel('', role='mono')
        zoom_bar.addWidget(self.zoom_label)
        layout.addWidget(zoom_holder)
        self.view = FrameView()
        layout.addWidget(self.view, 1)

        bar_holder = QFrame()
        bar_holder.setObjectName('stageBar')
        bar_outer = QVBoxLayout(bar_holder)
        bar_outer.setContentsMargins(0, 0, 0, 0)
        bar_outer.setSpacing(0)
        bar = QHBoxLayout()
        bar.setContentsMargins(5, 3, 8, 3)
        bar.setSpacing(2)
        self.prev_event = PushButton('上一事件', icon='chevron-left', size='small')
        self.prev_event.setToolTip('跳到上一个事件 ([): 切人上场、按键、松开按住的键、打点')
        self.prev_button = PushButton('', icon='chevron-left', size='small')
        self.prev_button.setToolTip('上一帧 (←)')
        self.play_button = PushButton('', icon='play', variant='primary', size='small')
        self.play_button.setToolTip('从红线处往后播 / 暂停 (空格)')
        self.next_button = PushButton('', icon='chevron-right', size='small')
        self.next_button.setToolTip('下一帧 (→)')
        self.next_event = PushButton('下一事件', icon='chevron-right', size='small')
        self.next_event.setToolTip('跳到下一个事件 (]): 切人上场、按键、松开按住的键、打点')
        self.prev_event.clicked.connect(lambda: self.eventStep.emit(-1))
        self.next_event.clicked.connect(lambda: self.eventStep.emit(1))
        self.prev_button.clicked.connect(lambda: self.step(-1))
        self.next_button.clicked.connect(lambda: self.step(1))
        self.play_button.clicked.connect(self.playToggled.emit)
        for button in (self.prev_event, self.prev_button, self.play_button, self.next_button, self.next_event):
            bar.addWidget(button)
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.VLine)
        sep1.setFixedHeight(18)
        sep1.setObjectName('stageDivider')
        bar.addSpacing(2)
        bar.addWidget(sep1)
        bar.addSpacing(2)
        self.speed_buttons = {}
        for speed in SPEEDS:
            button = PushButton(f'{speed:g}×', variant='subtle', size='small')
            button.setToolTip('播放速度(画面每秒 4 帧, 慢放看得清)')
            button.clicked.connect(lambda _=False, s=speed: self.set_speed(s))
            bar.addWidget(button)
            self.speed_buttons[speed] = button
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.VLine)
        sep2.setFixedHeight(18)
        sep2.setObjectName('stageDivider')
        bar.addSpacing(2)
        bar.addWidget(sep2)
        bar.addSpacing(2)
        self.boxes_check = QToolButton()
        self.boxes_check.setObjectName('stageChip')
        self.boxes_check.setText('读屏框')
        self.boxes_check.setCheckable(True)
        self.boxes_check.setChecked(True)
        self.boxes_check.setCursor(Qt.CursorShape.PointingHandCursor)
        self.boxes_check.setToolTip('画面上叠这一刻前后 0.15 秒读过的框')
        self.boxes_check.toggled.connect(self._toggle_boxes)
        self.info_check = QToolButton()
        self.info_check.setObjectName('stageChip')
        self.info_check.setText('此刻信息')
        self.info_check.setCheckable(True)
        self.info_check.setChecked(True)
        self.info_check.setCursor(Qt.CursorShape.PointingHandCursor)
        self.info_check.setToolTip('画面左上角叠第几圈、谁在场、这一段多久、按住什么')
        self.info_check.toggled.connect(self._toggle_info)
        bar.addWidget(self.boxes_check)
        bar.addSpacing(4)
        bar.addWidget(self.info_check)
        bar.addStretch(1)
        self.frame_label = BodyLabel('', role='mono')
        self.frame_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._bar_row = bar
        self._compact_frame_row = QHBoxLayout()
        self._compact_frame_row.setContentsMargins(8, 0, 8, 3)
        self._compact_frame_row.addStretch(1)
        self._frame_bar_wrapped = False
        bar.addWidget(self.frame_label)
        bar_outer.addLayout(bar)
        bar_outer.addLayout(self._compact_frame_row)
        layout.addWidget(bar_holder)
        self.view.zoomChanged.connect(lambda _: self._update_zoom_label())
        self.set_speed(DEFAULT_SPEED)
        self._sync_bar_density()

    def _sync_bar_density(self):
        w = self.width()
        narrow = 0 < w < 720
        compact_text = 0 < w < 820
        self.prev_event.setText('事件' if compact_text else '上一事件')
        self.next_event.setText('事件' if compact_text else '下一事件')
        if narrow != self._frame_bar_wrapped:
            self._frame_bar_wrapped = narrow
            if narrow:
                self._bar_row.removeWidget(self.frame_label)
                self._compact_frame_row.addWidget(self.frame_label)
            else:
                self._compact_frame_row.removeWidget(self.frame_label)
                self._bar_row.addWidget(self.frame_label)
            self.frame_label.setVisible(bool(self.frame_label.text()) or not narrow)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_bar_density()

    def set_speed(self, speed):
        self.speed = speed
        for value, button in self.speed_buttons.items():
            button.set_variant('tonal' if value == speed else 'subtle')

    def set_playing(self, playing):
        self.play_button.set_icon('pause' if playing else 'play')

    def _toggle_boxes(self, on):
        self.view.show_boxes = on
        self.view.update()

    def _toggle_info(self, on):
        self.view.show_overlay = on
        self.view.update()

    def set_overlay(self, overlay):
        self.view.set_overlay(overlay)

    def set_run(self, run, media):
        self.run, self.media = run, media
        self._cache.clear()
        self.boxed = []
        self._boxed_starts = []
        self._boxed_max_ends = []
        self.view.reset_zoom()
        if run is not None:
            boxed = [e for e in run.events if e.get('e') in ('read', 'mark')
                     and (isinstance(e.get('box'), list) or isinstance(e.get('rb'), list))]
            boxed.sort(key=lambda e: e.get('t', 0))
            self.boxed = boxed
            self._boxed_starts = [e.get('t', 0) for e in boxed]
            max_end = float('-inf')
            max_ends = []
            for e in boxed:
                t0 = e.get('t', 0)
                end = max(t0, e.get('t2', t0))
                if end > max_end:
                    max_end = end
                max_ends.append(max_end)
            self._boxed_max_ends = max_ends
        self.show_time(0.0, overlay=None if run is None else _UNSET)

    def has_frames(self):
        return self.media is not None and bool(self.media.frames)

    def show_time(self, t, *, overlay=_UNSET):
        self.t = t
        if not self.has_frames():
            self.index = -1
            self.frame_label.setText('')
            if self.run is None:
                message = ''
            else:
                message = ('这局没存画面。「跑轴记录」设置里开着「整局存画面」打的局才有, 只留最近几局。')
            self.view.set_frame(None, message=message, overlay=overlay, note='')
            self._update_zoom_label()
            return
        self._show(self.media.frame_index(t), t, overlay=overlay)

    def step(self, delta):
        if not self.has_frames():
            return
        index = max(0, min(len(self.media.frames) - 1, self.index + delta))
        self.stepped.emit(self.media.frames[index]['t'])

    def refresh_caption(self):
        if self.has_frames() and self.index >= 0:
            self._show(self.index, self.t)

    def _update_zoom_label(self):
        has = self.view.image is not None and not self.view.image.isNull()
        for button in self.zoom_buttons:
            button.setEnabled(has)
        if not has:
            self.zoom_label.setText('')
            if self._zoom_style_key is not None:
                self._zoom_style_key = None
                self.zoom_label.setStyleSheet('')
            return
        image = self.view.image
        text = f'{self.view.zoom * 100:.0f}% · {image.width()}×{image.height()}'
        tip = ('放大倍数 · 这局画面存的分辨率(「跑轴记录」设置里的「整局画面清晰度」)\n'
               '滚轮缩放(以鼠标为中心), 拖动平移, 双击回到全图; 换帧时缩放和位置不变')
        blurry = self.view.zoom >= ZOOM_BLUR_NOTE and image.width() <= LOW_WIDTH
        if blurry:
            text += ' · 放大会糊'
            tip = (f'这局按 {image.width()}×{image.height()} 存的, 放大后小字看不清。'
                   '「跑轴记录」设置里把「整局画面清晰度」调高, 下一局起生效\n' + tip)
        self.zoom_label.setText(text)
        self.zoom_label.setToolTip(tip)
        warn_hex = theme.color('warning').name()
        style_key = (blurry, warn_hex)
        if style_key != self._zoom_style_key:
            self._zoom_style_key = style_key
            self.zoom_label.setStyleSheet(f'color: {warn_hex};' if blurry else '')

    def _show(self, index, t, *, overlay=_UNSET):
        frames = self.media.frames
        self.index = index
        entry = frames[index]
        caption = f"帧 {index + 1}/{len(frames)} · {entry['t']:.2f}s"
        clock = video_clock(self.run, t) if self.run is not None else None
        if clock:
            caption += f' · {clock}'  # 剪视频时拿这个时间去录屏里找
        self.frame_label.setText(caption)
        gap = (frames[index + 1]['t'] if index + 1 < len(frames) else t) - entry['t']
        note = ''
        if gap > FRAME_GAP_NOTE and t - entry['t'] > FRAME_GAP_NOTE / 2:
            # 画面是轴自己取的帧: 定时连点、等演出这类不读屏的时候就没有, 别把旧帧当成那一刻
            note = f"这是 {entry['t']:.2f}s 的帧, 之后 {gap:.1f}s 轴没取画面(定时操作或等演出时不读屏)"
        size = self.run.header.get('size') if self.run is not None else None
        source_w = size[0] if isinstance(size, list) and size else None
        image = self._image(entry)
        self.view.set_frame(image, source_w, self._boxes_at(t),
                            message='' if image is not None else '这一帧读不出来(文件不完整)',
                            overlay=overlay, note=note)
        self._update_zoom_label()

    def _image(self, entry):
        key = entry['o']
        image = self._cache.get(key)
        if image is None:
            try:
                image = QImage.fromData(self.media.read(entry))
            except OSError:
                return None
            if image.isNull():
                return None
            self._cache[key] = image
            if len(self._cache) > FRAME_CACHE:
                self._cache.popitem(last=False)
        else:
            self._cache.move_to_end(key)
        return image

    def _boxes_at(self, t):
        starts = self._boxed_starts
        if not starts:
            return []
        lo_t, hi_t = t - BOX_WINDOW, t + BOX_WINDOW
        max_ends = self._boxed_max_ends
        hi = bisect.bisect_right(starts, hi_t) - 1
        if hi < 0 or max_ends[hi] < lo_t:
            return []
        lo = hi
        while lo > 0 and max_ends[lo - 1] >= lo_t:
            lo -= 1
        boxes = []
        for i in range(lo, hi + 1):
            event = self.boxed[i]
            t0 = starts[i]
            if not lo_t <= t <= event.get('t2', t0) + BOX_WINDOW:
                continue
            name, value = event.get('name'), event.get('v')
            box, found_box = event.get('box'), event.get('rb')
            if event.get('e') == 'mark':
                color, label = BOX_COLORS['mark'], f'{name}={_num_text(value)}'
            elif event.get('k') == 'color':
                color, label = BOX_COLORS['color'], f'{name or "颜色"} {_num_text(value)}'
            elif event.get('ok'):
                color, label = BOX_COLORS['found'], f'{name} {_num_text(value)}'
            else:
                color, label = BOX_COLORS['missed'], f'{name} 没找到'
            if isinstance(box, list) and len(box) == 4:
                boxes.append((box, color, label))
                label = ''
            if isinstance(found_box, list) and len(found_box) == 4:
                boxes.append((found_box, BOX_COLORS['found'], label))
            if len(boxes) >= 40:
                break
        return boxes[:40]


class LapInfo:
    """按某个角色上场分圈的结果; 整局进度条、画面左上角「第几圈」「本段多久 / 中位」共用。"""

    def __init__(self, run=None, slot=None):
        self.slot = slot
        self.columns, self.laps = run.lap_breakdown(slot) if run is not None and slot is not None else ([], [])
        self.baselines = RunData.lap_baselines(self.columns, self.laps)[0] if self.laps else []
        self.starts = [lap[0] for lap in self.laps]

    def lap_at(self, t):
        """第几圈(从 0 数); 第一圈之前是 -1, 最后一圈之后是 len(laps); 没分圈 None。"""
        if not self.laps:
            return None
        i = bisect.bisect_right(self.starts, t) - 1
        if i < 0:
            return -1
        start, total, _ = self.laps[i]
        return i if t < start + total else len(self.laps)

    def over(self, i):
        """第 i 圈比同样上场顺序那几圈的中位数慢多少秒; 比不了 None。"""
        base = self.baselines[i]
        if base is None or base[-1] is None:
            return None
        return self.laps[i][1] - base[-1]

    def segment_at(self, i, t):
        """第 i 圈里 t 落在谁那一段: (开始, 时长, 同顺序几圈这一段的中位数或 None)。"""
        if i is None or not 0 <= i < len(self.laps):
            return None
        for key, (t0, duration) in self.laps[i][2].items():
            if t0 <= t < t0 + duration:
                base = self.baselines[i]
                median = base[self.columns.index(key)] if base is not None and key in self.columns else None
                return t0, duration, median
        return None


class LapStrip(QWidget):
    """整局一条: 按分圈的角色切成一圈一圈, 比同顺序中位数慢的圈标红; 没分圈时按谁在场上色。
    框出底下时间线正看着的那段, 红线是光标; 点或拖跳过去。"""
    timePicked = Signal(float)

    def __init__(self):
        super().__init__()
        self.run = None
        # (开始, 结束, 字, 慢不慢, 悬停提示, 号位或 None)
        self.segments = []
        self.view = None
        self.cursor_t = None
        self._dragging = False
        self._small_font_cache = None
        self.setFixedHeight(28)
        self.setMouseTracking(True)

    def set_run(self, run, info):
        self.run = run
        segments = []
        if run is not None and info.laps:
            first = info.laps[0][0]
            if first > 0.05:
                segments.append((0.0, first, '开场', False, f'开场  0–{first:.2f}s', None))
            for i, (start, total, _) in enumerate(info.laps):
                over = info.over(i)
                slow = over is not None and over >= LAP_SLOW
                tip = f'第 {i + 1} 圈  {start:.2f}–{start + total:.2f}s  用时 {total:.2f}s'
                if over is not None:
                    tip += f'\n比同样上场顺序那几圈的中位数{"慢" if over >= 0 else "快"} {abs(over):.2f}s'
                segments.append((start, start + total, f'{i + 1}' + (f' · +{over:.1f}s' if slow else ''), slow, tip,
                                 None))
            end = info.laps[-1][0] + info.laps[-1][1]
            if run.duration - end > 0.05:
                segments.append((end, run.duration, '', False, f'最后一圈之后  {end:.2f}–{run.duration:.2f}s', None))
        elif run is not None:
            for span in run.field:
                segments.append((span.t0, span.t1, span.label, False,
                                 f'{span.label}  {span.t0:.2f}–{span.t1:.2f}s', span.value))
        self.segments = segments
        self.setToolTip('' if run is None or info.laps else '没分圈(右上角「分圈按」选一个角色), 这里按谁在场上色')
        self.update()

    def set_view(self, t0, t1):
        self.view = (t0, t1)
        self.update()

    def _get_small_font(self):
        if self._small_font_cache is None:
            size = max(7.0, self.font().pointSizeF() * 0.85)
            small = _make_mono_font(self.font(), size)
            self._small_font_cache = (small, QFontMetrics(small))
        return self._small_font_cache

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (event.Type.FontChange, event.Type.DevicePixelRatioChange):
            self._small_font_cache = None

    def set_cursor(self, t):
        if t == self.cursor_t:
            return
        old, self.cursor_t = self.cursor_t, t
        k = self._k()
        if not k:
            self.update()
            return
        h = self.height()
        for value in (old, t):
            if value is not None:
                x = int(value * k)
                self.update(QRect(x - 4, 0, 9, h))

    def _k(self):
        duration = self.run.duration if self.run is not None else 0
        return self.width() / duration if duration > 0 else 0

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        h = self.height()
        painter.setPen(Qt.NoPen)
        painter.setBrush(theme.color('surface_alt'))
        painter.drawRoundedRect(QRectF(self.rect()), 6, 6)
        k = self._k()
        if not k:
            return
        small, metrics = self._get_small_font()
        painter.setFont(small)
        dark = isDarkTheme()
        for t0, t1, text, slow, _, slot in self.segments:
            rect = QRectF(t0 * k + 0.5, 2, max(1.0, (t1 - t0) * k - 1.5), h - 4)
            if slot is not None:
                color = QColor(HIDDEN_COLOR if slot == HUD_HIDDEN else SLOT_COLORS[slot % len(SLOT_COLORS)])
                color.setAlpha(155)
                ink = theme.color('text')
            elif slow:
                # 与 lap_table 统一使用橙色 warning 语义色, 浅/深模式均达 WCAG AA
                warn = theme.color('warning')
                color = QColor(232, 135, 30, 52 if dark else 42)
                ink = warn
            elif text and text != '开场':
                color, ink = theme.color('control_hover'), theme.color('text_secondary')
            else:
                color, ink = theme.color('control'), theme.color('text_tertiary')
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            r = min(4.0, rect.width() / 2)
            painter.drawRoundedRect(rect, r, r)
            if slow and rect.height() > 6:
                bar_col = QColor('#F6BE4F' if dark else '#C26A00')
                painter.setBrush(bar_col)
                painter.drawRoundedRect(QRectF(rect.x(), rect.y(), rect.width(), 2.0), 1.0, 1.0)
            if text and rect.width() >= 14:
                painter.setPen(ink)
                trect = rect.adjusted(2, 2 if slow else 0, -2, 0)
                painter.drawText(trect, Qt.AlignCenter, metrics.elidedText(text, Qt.ElideRight, int(trect.width())))
        if self.view is not None:
            v0, v1 = self.view
            box = QRectF(v0 * k, 1, max(4.0, (v1 - v0) * k), h - 2)
            fill = theme.accent()
            fill.setAlpha(32)
            painter.setBrush(fill)
            painter.setPen(QPen(theme.accent(), 1.5))
            painter.drawRoundedRect(box, 5, 5)
        if self.cursor_t is not None:
            painter.setPen(QPen(QColor('#F87171' if dark else '#E04848'), 2))
            x = self.cursor_t * k
            painter.drawLine(QPointF(x, 0), QPointF(x, h))

    def _pick(self, x):
        k = self._k()
        if k:
            self.timePicked.emit(max(0.0, min(self.run.duration, x / k)))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self._k():
            self._dragging = True
            self._pick(event.position().x())

    def mouseMoveEvent(self, event):
        if self._dragging and event.buttons() & Qt.LeftButton:
            self._pick(event.position().x())
            return
        k = self._k()
        if not k:
            return
        t = event.position().x() / k
        tip = next((s[4] for s in self.segments if s[0] <= t < s[1]), '')
        if tip:
            QToolTip.showText(event.globalPosition().toPoint(), tip, self)

    def mouseReleaseEvent(self, event):
        self._dragging = False


def build_moments(run):
    """能跳的「事件」和「接下来」里列的东西: [(秒, HTML)]。切人上场、HUD 不在、按键(连按算一下)、松开按住的键、打点。
    日志不算: WARN 常常一秒刷好几条, 放进来按「下一个事件」就只在日志里打转(日志在「前后 1.5 秒日志」和提醒那条里看)。"""
    dim = theme.color('text_tertiary').name()
    moments = []
    previous = None
    for span in run.field:
        if span.certain and span.value != previous:
            color = SLOT_COLORS[span.value % len(SLOT_COLORS)]
            moments.append((span.t0, f'<span style="color:{color}">●</span> {html.escape(span.label)} 上场'))
            previous = span.value
        elif span.value == HUD_HIDDEN and span.t1 - span.t0 >= 0.5:
            moments.append((span.t0, f'<span style="color:{dim}">HUD 不在 {span.t1 - span.t0:.2f}s</span>'))
    for mark in run.input_groups:
        text = html.escape(mark.label) + (f' ×{mark.count}' if mark.count > 1 else '')
        moments.append((mark.t, text))
    for hold in run.holds:
        label = hold.label.replace('按住', '', 1).replace('(没松)', '')
        if hold.label.endswith('(没松)'):
            continue
        moments.append((hold.t1, f'松开 {html.escape(label)} <span style="color:{dim}">共按住 '
                                 f'{hold.t1 - hold.t0:.2f}s</span>'))
    for event in run.marks:
        moments.append((event['t'], f"打点 {html.escape(str(event.get('name')))} = "
                                    f"{html.escape(_num_text(event.get('v')))}"))
    if run.game is not None:
        # 游戏里只挑大事: 演出、没放出来、协奏满、怪的状态; 每一招都放进来就跳不动了
        warn = theme.color('warning').name()
        for event in run.game.events:
            kind = event['k']
            if kind in ('rej', 'con', 'mon', 'dead') or (kind == 'stop' and event.get('x') == 'u'):
                text = html.escape(game_text(event, run.game_name))
                if kind == 'rej':
                    text = f'<span style="color:{warn}">{text}</span>'
                moments.append((event['t'], f'<span style="color:{dim}">游戏</span> {text}'))
    moments.sort(key=lambda m: m[0])
    return moments


def _short(text, limit):
    text = ' '.join(str(text).split())
    return text if len(text) <= limit else text[:limit - 1] + '…'


class NowPanel(Card):
    """右边多标签检视器(此刻 / 诊断 / 原图):
    - 此刻: 光标这一刻读了哪些屏、前后 1.5 秒日志和游戏里的事、接下来发生什么;
    - 诊断: 可点击直跳的最慢切人 TOP 3、自动 F 聚集/明细、没放出招、WARN/ERROR 清单;
    - 原图: 独立承载读屏原图对照(整数倍像素显示)。
    底下两个开关: 事件表(在下面展开事件表和分圈对比)、全部泳道(时间线画全读屏和日志)。"""
    drawerToggled = Signal(bool)
    lanesToggled = Signal(bool)
    timeJumpRequested = Signal(float)
    showWarnEventsRequested = Signal()

    def __init__(self):
        super().__init__()
        self.run = None
        self.media = None
        self.diag = None
        self.moments = []
        self._moment_ts = []
        self._read_starts = []
        self._log_ts = []
        self.drawer_on = False
        self.lanes_on = False
        self._inspector_keys = ('now', 'diag', 'crop')

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        head = QHBoxLayout()
        head.setContentsMargins(10, 8, 10, 4)
        head.setSpacing(4)
        self.inspector_tabs = TabStrip('pill')
        self.inspector_tabs.add_tab('now', '此刻')
        self.inspector_tabs.add_tab('diag', '诊断')
        self.inspector_tabs.add_tab('crop', '原图')
        _compact_tab_strip(self.inspector_tabs, height=26, pad_x=7)
        self.inspector_tabs.set_current('now')
        head.addWidget(self.inspector_tabs, 1)
        outer.addLayout(head)

        self.time_label = BodyLabel('', role='mono')

        self.inspector_stack = QStackedWidget()
        self.inspector_tabs.current_changed.connect(
            lambda key: self.inspector_stack.setCurrentIndex(self._inspector_keys.index(key))
        )
        outer.addWidget(self.inspector_stack, 1)

        def make_scroll():
            sc = ScrollArea()
            sc.setWidgetResizable(True)
            sc.setFrameShape(QFrame.NoFrame)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            sc.setStyleSheet('QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }')
            install_smooth_scroll(sc)
            return sc

        def make_card(parent_layout, title):
            card = QFrame()
            card.setObjectName('nowSectionCard')
            cl = QVBoxLayout(card)
            cl.setContentsMargins(10, 8, 10, 8)
            cl.setSpacing(4)
            lbl = BodyLabel(title, role='section')
            cl.addWidget(lbl)
            parent_layout.addWidget(card)
            return card, cl, lbl

        def text_label(parent_layout):
            label = BodyLabel('')
            label.setTextFormat(Qt.RichText)
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)
            parent_layout.addWidget(label)
            return label

        # Page 0: 此刻
        now_scroll = make_scroll()
        now_body = QWidget()
        layout = QVBoxLayout(now_body)
        layout.setContentsMargins(10, 4, 10, 10)
        layout.setSpacing(8)

        _, reads_cl, reads_title_lbl = make_card(layout, '读屏')
        reads_head = QHBoxLayout()
        reads_head.setContentsMargins(0, 0, 0, 0)
        reads_head.setSpacing(6)
        reads_cl.removeWidget(reads_title_lbl)
        reads_head.addWidget(reads_title_lbl)
        reads_head.addStretch(1)
        reads_head.addWidget(self.time_label)
        reads_cl.insertLayout(0, reads_head)
        self.reads_label = text_label(reads_cl)
        self.more_label = text_label(reads_cl)
        self.more_label.setWordWrap(False)
        self.more_label.linkActivated.connect(lambda _: self.set_lanes(True))

        _, logs_cl, _ = make_card(layout, f'前后 {NOW_LOG_WINDOW:g} 秒日志')
        self.logs_label = text_label(logs_cl)

        # 游戏自己的日志: 没对上游戏日志的局整节不显示
        self.game_card, game_cl, self.game_title = make_card(layout, '游戏里')
        self.game_label = text_label(game_cl)

        _, next_cl, _ = make_card(layout, '接下来')
        self.next_label = text_label(next_cl)
        layout.addStretch(1)
        now_scroll.setWidget(now_body)
        self.inspector_stack.addWidget(now_scroll)

        # Page 1: 诊断
        diag_scroll = make_scroll()
        self.diag_body = QWidget()
        self.diag_layout = QVBoxLayout(self.diag_body)
        self.diag_layout.setContentsMargins(10, 4, 10, 10)
        self.diag_layout.setSpacing(8)
        diag_scroll.setWidget(self.diag_body)
        self.inspector_stack.addWidget(diag_scroll)

        # Page 2: 原图
        crop_scroll = make_scroll()
        crop_body = QWidget()
        crop_outer = QVBoxLayout(crop_body)
        crop_outer.setContentsMargins(10, 4, 10, 10)
        crop_outer.setSpacing(8)
        self.crop_card, crop_cl, self.crop_title = make_card(crop_outer, '读屏原图对照')
        self.crop_view = CropView()
        self.crop_view.setMinimumHeight(180)
        self.crop_view.setMaximumHeight(16777215)
        self.crop_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        crop_cl.addWidget(self.crop_view, 1)
        self.crop_text = BodyLabel('', role='secondary')
        self.crop_text.setWordWrap(True)
        self.crop_text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        crop_cl.addWidget(self.crop_text)
        crop_outer.addStretch(1)
        crop_scroll.setWidget(crop_body)
        self.inspector_stack.addWidget(crop_scroll)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(12, 6, 12, 12)
        buttons.setSpacing(6)
        self.events_button = PushButton('事件表', icon='tasks', size='small')
        self.events_button.setToolTip('在下面展开事件表(能过滤)和分圈对比')
        self.events_button.clicked.connect(lambda: self.set_drawer(not self.drawer_on))
        self.lanes_button = PushButton('全部泳道', icon='layers', size='small')
        self.lanes_button.setToolTip('时间线画全: 出招、鼠标单独一条、每一处读屏、全部日志')
        self.lanes_button.clicked.connect(lambda: self.set_lanes(not self.lanes_on))
        for button in (self.events_button, self.lanes_button):
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            buttons.addWidget(button)
        outer.addLayout(buttons)
        self._last_html = {}
        self._clear_crop('点时间线上的读屏或打点、或者事件表里的读屏行，在此对照原图（不缩）。')
        self._rebuild_diag()

    def set_drawer(self, on):
        self.drawer_on = on
        self.events_button.set_variant('tonal' if on else 'secondary')
        self.drawerToggled.emit(on)

    def set_lanes(self, on):
        self.lanes_on = on
        self.lanes_button.set_variant('tonal' if on else 'secondary')
        self.lanesToggled.emit(on)

    def set_run(self, run, media, moments, diag=None):
        self.run, self.media = run, media
        self.diag = diag if diag is not None else (analyze_run(run) if run is not None else None)
        self.moments = moments
        self._moment_ts = [m[0] for m in moments]
        self._read_starts = [[e['t'] for e in row.events] for row in run.reads] if run is not None else []
        self._log_ts = [e['t'] for e in run.logs] if run is not None else []
        has_game = run is not None and run.game is not None
        self.game_card.setVisible(has_game)
        if media is not None and media.crops:
            self._clear_crop('点时间线上的读屏或打点、或者事件表里的读屏行, 这里显示读的那块原图(不缩)。')
        else:
            self._clear_crop('这局没有读屏原图(未开启「存读屏那块原图」或没有读屏记录)。')
        self._rebuild_diag()
        self.show_time(0.0)

    def refresh_theme(self):
        self._rebuild_diag()
        self.crop_view.update()

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def _rebuild_diag(self):
        self._clear_layout(self.diag_layout)

        def section(title, badge='', tone='neutral'):
            card = QFrame()
            card.setObjectName('nowSectionCard')
            cl = QVBoxLayout(card)
            cl.setContentsMargins(10, 8, 10, 8)
            cl.setSpacing(5)
            hdr = QHBoxLayout()
            hdr.setSpacing(6)
            hdr.addWidget(BodyLabel(title, role='section'))
            hdr.addStretch(1)
            if badge:
                hdr.addWidget(Pill(badge, tone, tabular=True))
            cl.addLayout(hdr)
            self.diag_layout.addWidget(card)
            return cl

        if self.run is None:
            empty = section('诊断')
            hint = BodyLabel('选择一局记录后在此查看切人耗时、自动 F、没放出招与告警清单。', role='secondary')
            hint.setWordWrap(True)
            empty.addWidget(hint)
            self.inspector_tabs.set_count('diag', None)
            self.diag_layout.addStretch(1)
            return

        diag = self.diag or analyze_run(self.run)
        sw = diag['switches']
        slowest = sw['slowest']
        sw_badge = f"{sw['count']}次 · 均{sw['avg_s']:.2f}s" if sw['count'] else ''
        sw_cl = section('最慢切人 TOP 3', sw_badge, 'accent' if slowest else 'neutral')
        if slowest:
            for item in slowest:
                dur = item['dur']
                tone = 'danger' if dur >= 1.5 else ('warning' if dur >= 0.8 else 'accent')
                title = f"{self.run.char_name(item['from'])} → {self.run.char_name(item['to'])}"
                detail = f"按 {item['presses']} 下" + (f" · 扣演出 {item['hidden_s']:.2f}s" if item.get('hidden_s') else '')
                row = _DiagJumpRow(item['t'], title, detail, badge=f'{dur:.2f}s', tone=tone)
                row.jumped.connect(self.timeJumpRequested.emit)
                sw_cl.addWidget(row)
        else:
            sw_cl.addWidget(BodyLabel('没有检测到切人记录。', role='secondary'))

        fb = diag['f_break']
        clusters = _f_break_clusters(self.run, sw)
        fb_badge = f"{fb['count']}下 · {fb['total_s']:.2f}s" if fb['count'] else ''
        fb_cl = section('自动 F 聚集 / 明细', fb_badge, 'warning' if fb['count'] else 'neutral')
        if clusters:
            if fb['switch_count']:
                note = BodyLabel(f"其中切人期白按 {fb['switch_count']} 下（约 {fb['switch_s']:.2f}s）", role='caption')
                note.setWordWrap(True)
                fb_cl.addWidget(note)
            for c in clusters[:DIAG_F_CLUSTER_CAP]:
                detail = f"区间 {c['t0']:.2f}–{c['t1']:.2f}s · 约 {c['dur']:.2f}s"
                badge = f"×{c['count']}" + (' 切人期' if c['in_switch'] else '')
                row = _DiagJumpRow(c['t0'], '自动F (f_break)', detail, badge=badge,
                                   tone='warning' if c['in_switch'] else 'neutral')
                row.jumped.connect(self.timeJumpRequested.emit)
                fb_cl.addWidget(row)
            if len(clusters) > DIAG_F_CLUSTER_CAP:
                fb_cl.addWidget(BodyLabel(f'仅显示前 {DIAG_F_CLUSTER_CAP} 组（共 {len(clusters)} 组）', role='caption'))
        else:
            fb_cl.addWidget(BodyLabel('没有自动 F 记录。', role='secondary'))

        rejs = [e for e in self.run.game.events if e.get('k') == 'rej'] if self.run.game is not None else []
        rej_cl = section('没放出招', str(len(rejs)) if rejs else '', 'danger' if rejs else 'neutral')
        if self.run.game is None:
            rej_cl.addWidget(BodyLabel('尚未对上游戏日志（可在右上角「⋯ → 对上游戏日志」读取）。', role='secondary'))
        elif rejs:
            for e in rejs[:DIAG_REJECT_CAP]:
                who = self.run.game_name(e.get('w')) if e.get('w') is not None else '?'
                title = f"{who} · {e.get('n') or '?'}"
                detail = str(e.get('why') or '?')
                if e.get('cur') and e.get('cur') != e.get('n'):
                    detail += f"（正在 {e['cur']}）"
                row = _DiagJumpRow(e['t'], title, detail, badge='没出', tone='danger')
                row.jumped.connect(self.timeJumpRequested.emit)
                rej_cl.addWidget(row)
            if len(rejs) > DIAG_REJECT_CAP:
                rej_cl.addWidget(BodyLabel(f'仅显示前 {DIAG_REJECT_CAP} 条（共 {len(rejs)} 条）', role='caption'))
        else:
            rej_cl.addWidget(BodyLabel('没有没放出的招。', role='secondary'))

        alerts = sorted((e for e in self.run.logs if (e.get('l') or 0) >= 30), key=lambda e: e.get('t', 0))
        has_err = any((e.get('l') or 0) >= 40 for e in alerts)
        al_cl = section('WARN / ERROR 清单', str(len(alerts)) if alerts else '',
                        'danger' if has_err else ('warning' if alerts else 'neutral'))
        if alerts:
            for e in alerts[:DIAG_ALERT_CAP]:
                lvl = e.get('l') or 0
                is_err = lvl >= 40
                tag = LOG_LEVELS.get(lvl, str(lvl))
                row = _DiagJumpRow(e['t'], _short(e.get('m', ''), 48), badge=tag,
                                   tone='danger' if is_err else 'warning')
                row.jumped.connect(self.timeJumpRequested.emit)
                al_cl.addWidget(row)
            if len(alerts) > DIAG_ALERT_CAP:
                more_btn = PushButton(f'查看全部 {len(alerts)} 条 WARN/ERROR', variant='subtle', size='small')
                more_btn.clicked.connect(self.showWarnEventsRequested.emit)
                al_cl.addWidget(more_btn)
        else:
            al_cl.addWidget(BodyLabel('没有 WARN / ERROR 日志。', role='secondary'))

        issue_count = len(rejs) + len(alerts) + sum(1 for s in slowest if s['dur'] >= SWITCH_SLOW_ISSUE_S)
        self.inspector_tabs.set_count('diag', issue_count if issue_count > 0 else None)
        self.diag_layout.addStretch(1)

    def _set_label_text(self, label, key, text):
        if self._last_html.get(key) != text:
            self._last_html[key] = text
            label.setText(text)

    def show_time(self, t):
        if self.run is None:
            self._set_label_text(self.time_label, 'time', '')
            for name, label in (('reads', self.reads_label), ('more', self.more_label), ('logs', self.logs_label),
                                ('game', self.game_label), ('next', self.next_label)):
                self._set_label_text(label, name, '')
            return
        self._set_label_text(self.time_label, 'time', f'{t:.2f}s')
        self._show_reads(t)
        self._show_logs(t)
        self._show_game(t)
        self._show_next(t)

    def _colors(self):
        return (theme.color('text_tertiary').name(), theme.color('warning').name(), theme.color('success').name())

    def _show_reads(self, t):
        dim, warn, ok = self._colors()
        if not self.run.reads:
            self._set_label_text(self.reads_label, 'reads', f'<span style="color:{dim}">这局没记读屏(设置里「记录读屏」关了, 或者手打的局)</span>')
            self._set_label_text(self.more_label, 'more', '')
            return
        active = []
        for row, starts in zip(self.run.reads, self._read_starts):
            i = bisect.bisect_right(starts, t + BOX_WINDOW) - 1
            if i >= 0:
                event = row.events[i]
                if event.get('t2', event['t']) >= t - BOX_WINDOW:
                    active.append(event)
        rows = []
        for event in active[:NOW_READS]:
            kind = event.get('k')
            name = f'<span style="color:{dim}">{html.escape(str(READ_KINDS.get(kind, kind)))} · </span>' \
                   f"{html.escape(str(event.get('name')))}"
            if kind in ('find', 'feat'):
                value = (f'<span style="color:{ok}">认到</span>' if event.get('ok')
                         else f'<span style="color:{warn}">没认到</span>')
            else:
                value = f'<span style="font-family:{_MONO_HTML};">{html.escape(_num_text(event.get("v")))}</span>'
            length = event.get('t2', event['t']) - event['t']
            if length >= 0.3:
                value += f' <span style="color:{dim}; font-family:{_MONO_HTML};">· {length:.1f}s</span>'
            rows.append(f'<tr><td>{name}</td><td align="right">{value}</td></tr>')
        if rows:
            self._set_label_text(self.reads_label, 'reads', '<table width="100%" cellspacing="0" cellpadding="1">' + ''.join(rows) + '</table>')
        else:
            self._set_label_text(self.reads_label, 'reads', f'<span style="color:{dim}">这一刻没读屏</span>')
        rest = len(self.run.reads) - min(len(active), NOW_READS)
        hidden = len(active) - NOW_READS
        text = f'还有 {hidden} 处也在读 · ' if hidden > 0 else (f'另 {rest} 处这一刻没读 · ' if rest else '')
        link = theme.color('accent').name()
        self._set_label_text(self.more_label, 'more',
                             f'<a href="lanes" style="color:{link}; text-decoration:none">{text}看全部泳道 ›</a>'
                             if not self.lanes_on else '')

    def _show_logs(self, t):
        dim, warn, _ = self._colors()
        lo = bisect.bisect_left(self._log_ts, t - NOW_LOG_WINDOW)
        hi = bisect.bisect_right(self._log_ts, t + NOW_LOG_WINDOW)
        # 同一句连着刷的合成一条 ×N
        groups = []
        for event in self.run.logs[lo:hi]:
            key = (event.get('l'), event.get('m'))
            if groups and groups[-1][1] == key:
                groups[-1][2] += 1
            else:
                groups.append([event, key, 1])
        if len(groups) > NOW_LOGS:
            groups = sorted(sorted(groups, key=lambda g: abs(g[0]['t'] - t))[:NOW_LOGS], key=lambda g: g[0]['t'])
        rows = []
        for event, _, count in groups:
            level = event.get('l') or 0
            tag = f'<b style="color:{warn}">{LOG_LEVELS.get(level, level)}</b> ' if level >= 30 else ''
            times = f' <span style="color:{dim}">×{count}</span>' if count > 1 else ''
            rows.append(f'<tr><td style="color:{dim}; font-family:{_MONO_HTML};">{event["t"]:.2f}&nbsp;</td>'
                        f"<td>{tag}{html.escape(_short(event.get('m', ''), 70))}{times}</td></tr>")
        self._set_label_text(self.logs_label, 'logs',
                             '<table cellspacing="0" cellpadding="1">' + ''.join(rows) + '</table>' if rows else
                             f'<span style="color:{dim}">前后 {NOW_LOG_WINDOW:g} 秒没有日志</span>')

    def _show_game(self, t):
        """前后 1.5 秒游戏里出了什么招、谁没放出来、演出还剩多久; 此刻之后的画淡。"""
        game = self.run.game
        if game is None:
            return
        dim, warn, _ = self._colors()
        events = [e for e in game.between(t - NOW_LOG_WINDOW, t + NOW_LOG_WINDOW) if _game_shown(e)]
        if len(events) > NOW_GAME:
            events = sorted(sorted(events, key=lambda e: abs(e['t'] - t))[:NOW_GAME], key=lambda e: e['t'])
        rows = []
        # 演出这一行放在表格外面: 放进表格(跨两列)会把时间那一列撑宽
        stop = game.stop_at(t)
        head = (f'<div><b>演出中</b> {html.escape(game_text(stop, self.run.game_name))}'
                f' <span style="color:{dim}">· 还剩 {stop["t2"] - t:.2f}s</span></div>') if stop is not None else ''
        for event in events:
            slot = self.run.game_slot(event)
            dot = SLOT_COLORS[slot % len(SLOT_COLORS)] if slot is not None and slot >= 0 else dim
            text = html.escape(_short(game_text(event, self.run.game_name), 60))
            if event['k'] == 'rej':
                text = f'<span style="color:{warn}">{text}</span>'
            elif event['t'] > t:
                text = f'<span style="color:{dim}">{text}</span>'
            rows.append(f'<tr><td style="color:{dim}; font-family:{_MONO_HTML};">{event["t"]:.2f}&nbsp;</td>'
                        f'<td><span style="color:{dot}">●</span> {text}</td></tr>')
        if rows:
            self._set_label_text(self.game_label, 'game', head + '<table cellspacing="0" cellpadding="1">' + ''.join(rows) + '</table>')
        else:
            self._set_label_text(self.game_label, 'game', head or f'<span style="color:{dim}">前后 {NOW_LOG_WINDOW:g} 秒游戏里没动静</span>')

    def _show_next(self, t):
        dim = self._colors()[0]
        i = bisect.bisect_right(self._moment_ts, t + 0.0005)
        upcoming = self.moments[i:i + NOW_NEXT]
        rows = [f'<tr><td style="color:{dim}; font-family:{_MONO_HTML};">{mt:.2f}&nbsp;</td><td>{text}</td></tr>' for mt, text in upcoming]
        self._set_label_text(self.next_label, 'next',
                             '<table cellspacing="0" cellpadding="1">' + ''.join(rows) + '</table>' if rows else
                             f'<span style="color:{dim}">后面没有了</span>')

    def _clear_crop(self, text=''):
        self.crop_view.set_image(None)
        self.crop_view.setVisible(False)
        self.crop_text.setText(text)
        self.crop_text.setVisible(bool(text))
        self.crop_title.setVisible(True)
        self.crop_card.setVisible(True)

    def show_event(self, event, *, switch_tab=True):
        if not isinstance(event, dict) or event.get('e') not in ('read', 'mark') or self.media is None:
            return
        entry, exact = self.media.crop_for(event)
        self.crop_card.setVisible(True)
        self.crop_title.setVisible(True)
        if entry is None:
            self._clear_crop(f"{event.get('name')}: 这一处没存原图(框太大、没给框、或者这局没开「存读屏那块原图」)。")
            return
        try:
            image = QImage.fromData(self.media.read(entry))
        except OSError:
            image = None
        x, y, w, h = entry.get('box') or (0, 0, 0, 0)
        text = f"{entry.get('name')}  原图 {w}×{h} @({x}, {y})  {entry['t']:.2f}s 存的"
        if 'v' in entry:
            text += f"  读数 {_num_text(entry['v'])}"
        if 'ok' in entry:
            text += '  找到' if entry['ok'] else '  没找到'
        if not exact:
            text += '\n这一段里读数没变, 显示的是之前最后一次变化时存的那张'
        self.crop_view.set_image(image)
        self.crop_view.setVisible(True)
        self.crop_text.setText(text)
        self.crop_text.setVisible(True)
        if switch_tab:
            self.inspector_tabs.set_current('crop')


class EventModel(QAbstractTableModel):
    HEADERS = ['时间(s)', '在场', '类型', '内容', '来源']

    def __init__(self):
        super().__init__()
        self.run = None
        self.rows = []
        self.events = []
        self.times = []
        self._time_font = _make_mono_font(QApplication.font() if QApplication.instance() is not None else QFont())

    def set_base_font(self, base_font: QFont):
        size = base_font.pointSizeF() if base_font.pointSizeF() > 0 else None
        self._time_font = _make_mono_font(base_font, size)

    def set_run(self, run):
        self.beginResetModel()
        self.run = run
        self.rows = []
        self.events = list(run.events) if run is not None else []
        if run is not None and run.game is not None:
            # 游戏日志里的事件按时间插进去(后台被动太多, 不放)
            self.events = sorted(self.events + [e for e in run.game.events if not is_minor(e)],
                                 key=lambda e: e.get('t', 0))
        if run is not None:
            for event in self.events:
                kind, text = describe(run, event)
                self.rows.append((event.get('t', 0), run.field_label_at(event.get('t', 0)), kind, text,
                                  source_text(event)))
        self.times = [row[0] for row in self.rows]
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.HEADERS)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = self.rows[index.row()]
        if role == Qt.DisplayRole:
            value = row[index.column()]
            return f'{value:.3f}' if index.column() == 0 else value
        if role == Qt.FontRole and index.column() == 0:
            return self._time_font
        if role == Qt.ToolTipRole and index.column() >= 3:
            return row[index.column()]
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return None

    def row_near(self, t):
        if not self.times:
            return -1
        i = bisect.bisect_left(self.times, t)
        if i >= len(self.times):
            return len(self.times) - 1
        if i > 0 and t - self.times[i - 1] < self.times[i] - t:
            return i - 1
        return i


class AxisRecorderTab(QWidget):
    """C1 影院布局: 上面一排选局和操作; 中间左边画面放大当主角(左上角叠此刻信息, 下面播放条), 右边「此刻」;
    底下「进度」: 整局分圈条 + 在场/按键/提醒三条时间线。读屏泳道和事件表收着, 点「全部泳道」「事件表」再展开。"""
    # 打包/解包线程做完发回界面线程: zip 路径(解包是那一局的路径), 出错时是异常
    packed = Signal(object)
    packProgress = Signal(str, int, int)
    unpacked = Signal(object)
    # 手动对上游戏日志的线程做完: (那一局的路径, 写出的文件路径或异常)
    matched = Signal(object)
    # 主窗口按 config.py 的 custom_tabs 建这一页时要读的两样
    add_after_default_tabs = True
    executor = None

    def __init__(self, out_dir=None):
        super().__init__()
        theme.install(self)
        # 设置在任务页的「跑轴记录」卡片里, 这页是看记录的, 换个名字分开
        self.name = '跑轴复盘'
        if FluentIcon is not None:
            self.icon = getattr(FluentIcon, 'HISTORY', FluentIcon.APPLICATION)
        else:
            self.icon = 'history'
        self._out_dir = out_dir
        self.run = None
        self.media = None
        self.summaries = []
        self._run_flags = {}
        self.lap_info = LapInfo()
        self.moments = []
        self._moment_times = []
        self._issue_times = []
        self.t = 0.0
        self._listing = None
        self._packing = False
        self._unpacking = False
        self._matching = False
        self._was_recording = False
        self._refresh_due = REFRESH_TICKS
        self._export_due = 0
        self._last_tick = 0.0
        self.last_feedback = None
        self._diag = None
        self._compare_cache = None
        self._compare_text = ''
        prefs = self._prefs()
        self._sidebar_manual_pref = prefs.get('_sidebar_collapsed') if isinstance(prefs.get('_sidebar_collapsed'), bool) else None
        self._sidebar_user_expanded_narrow = False
        self._sidebar_collapsed = bool(self._sidebar_manual_pref) if self._sidebar_manual_pref is not None else False
        raw_sw = prefs.get('_sidebar_width', SIDEBAR_DEFAULT_W)
        self._sidebar_width = max(SIDEBAR_MIN_W, min(SIDEBAR_MAX_W, int(raw_sw))) if isinstance(raw_sw, (int, float)) else SIDEBAR_DEFAULT_W
        raw_iw = prefs.get('_inspector_width', None)
        self._inspector_width = max(INSPECTOR_MIN_W, min(INSPECTOR_MAX_W, int(raw_iw))) if isinstance(raw_iw, (int, float)) else None
        self._prefs_save_timer = QTimer(self)
        self._prefs_save_timer.setSingleShot(True)
        self._prefs_save_timer.setInterval(250)
        self._prefs_save_timer.timeout.connect(self._flush_ui_prefs)
        self.packed.connect(self._on_packed)
        self.packProgress.connect(self._on_pack_progress)
        self.unpacked.connect(self._on_unpacked)
        self.matched.connect(self._on_matched)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 10)
        layout.setSpacing(6)
        # 一行: 侧栏开关 / 选局(占满) / 分圈按 / 跟随最新 / 刷新 / 打包反馈 / ⋯(打开反馈包、打开文件夹、清空导出原图)
        top = QHBoxLayout()
        top.setSpacing(6)
        self.sidebar_toggle = PushButton('', icon='panel', variant='subtle', size='small')
        self.sidebar_toggle.setToolTip('展开/收起左侧记录侧栏')
        self.sidebar_toggle.clicked.connect(self._toggle_sidebar)
        self.run_box = ComboBox()
        self.run_box.setMinimumWidth(220)
        self.run_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.run_box.currentIndexChanged.connect(self._on_run_selected)
        self.lap_box = ComboBox()
        self.lap_box.setMinimumWidth(110)
        self.lap_box.setToolTip('按哪个角色上场切圈: 整局进度条、画面左上角的第几圈、分圈对比都按这个')
        self.lap_box.currentIndexChanged.connect(self._on_lap_changed)
        self.follow = CheckBox('跟随最新')
        self.follow.setChecked(True)
        self.follow.setToolTip('打完一局自动切到最新那一局')
        refresh = PushButton('', icon='refresh')
        refresh.setToolTip('刷新记录列表')
        refresh.clicked.connect(lambda: self.refresh(force=True))
        self.pack_button = PushButton('打包反馈', variant='tonal')
        self.pack_button.clicked.connect(self._pack_feedback)
        self.more_button = PushButton('', icon='more')
        self.more_button.setToolTip('更多操作: 打开反馈包、对上游戏日志、打开文件夹、清空导出原图')
        self.more_menu = QMenu(self)
        self.import_action = self.more_menu.addAction('打开反馈包…', self._open_feedback)
        self.import_action.setToolTip('选别人发来的反馈包 zip, 解压到记录目录下的 imported 文件夹(只留最近 10 个)直接打开看,\n'
                                      '和本地记录分开放, 开新局时不会被删')
        self.game_action = self.more_menu.addAction('对上游戏日志', self._match_game_log)
        self.game_action.setToolTip('打完一局会自动对上; 这局没对上(打的时候关着、或者是以前的局)时在这里读一次。\n'
                                    '游戏的日志满 20MB 就换一份, 旧的留一阵子会被游戏删掉, 太早的局读不到')
        self.folder_action = self.more_menu.addAction('打开文件夹', self._open_folder)
        self.clear_action = self.more_menu.addAction('清空导出原图', self._clear_exports)
        self.more_menu.setToolTipsVisible(True)
        self.more_button.clicked.connect(
            lambda: self.more_menu.exec(self.more_button.mapToGlobal(QPoint(0, self.more_button.height() + 2))))
        # 按钮和勾选框按自己的字宽固定, 窄了只缩下拉框
        for widget in (self.sidebar_toggle, self.follow, refresh, self.pack_button, self.more_button):
            widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        top.addWidget(self.sidebar_toggle)
        top.addWidget(self.run_box, 1)
        top.addWidget(BodyLabel('分圈按'))
        for widget in (self.lap_box, self.follow, refresh, self.pack_button, self.more_button):
            top.addWidget(widget)
        layout.addLayout(top)

        # 常驻一条摘要信息条: 紧凑胶囊直接呈现时长/结束原因、切人耗时+最慢跳转、自动F、WARN/ERROR跳转; 完整统计放悬停提示
        summary_bar = QFrame()
        summary_bar.setObjectName('recorderSummaryBar')
        summary_layout = QHBoxLayout(summary_bar)
        summary_layout.setContentsMargins(10, 5, 10, 5)
        summary_layout.setSpacing(6)
        self.pill_duration = Pill('', 'neutral', tabular=True)
        self.pill_switches = Pill('', 'neutral', tabular=True)
        self.pill_slow_switch = _ClickPill('', 'accent', tabular=True)
        self.pill_slow_switch.clicked.connect(self._jump_slowest_switch)
        self.pill_f_break = Pill('', 'warning', tabular=True)
        self.pill_alerts = _ClickPill('', 'warning', tabular=True)
        self.pill_alerts.clicked.connect(self._jump_next_alert)
        self._slow_switch_t = None
        self._alert_times = []
        for pill in (self.pill_duration, self.pill_switches, self.pill_slow_switch, self.pill_f_break, self.pill_alerts):
            pill.setVisible(False)
            summary_layout.addWidget(pill)
        self.summary = BodyLabel('', role='secondary')
        self.summary.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.summary.setTextInteractionFlags(Qt.TextSelectableByMouse)
        summary_layout.addWidget(self.summary, 1)
        self.pack_progress_wrap = QFrame()
        self.pack_progress_wrap.setObjectName('packProgressWrap')
        pp_layout = QHBoxLayout(self.pack_progress_wrap)
        pp_layout.setContentsMargins(6, 0, 2, 0)
        pp_layout.setSpacing(6)
        self.pack_progress_label = BodyLabel('', role='caption')
        self.pack_progress_label.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.pack_progress_bar = QProgressBar()
        self.pack_progress_bar.setRange(0, 100)
        self.pack_progress_bar.setValue(0)
        self.pack_progress_bar.setTextVisible(False)
        self.pack_progress_bar.setFixedWidth(108)
        self.pack_progress_bar.setFixedHeight(6)
        pp_layout.addWidget(self.pack_progress_label)
        pp_layout.addWidget(self.pack_progress_bar)
        self.pack_progress_wrap.setVisible(False)
        summary_layout.addWidget(self.pack_progress_wrap)
        self.summary_bar = summary_bar
        layout.addWidget(summary_bar)

        # 三栏工作台: 左侧可折叠记录侧栏 | 右侧(画面+多标签检视器 / 时间线 / 底部抽屉)
        self.run_sidebar = RunSidebar(self)
        self.run_sidebar.runSelected.connect(self._on_sidebar_selected)
        self.run_sidebar.collapseRequested.connect(self._toggle_sidebar)

        # 中间: 画面(主角) | 多标签检视器(此刻/诊断/原图)
        self.frame_panel = FramePanel()
        self.frame_panel.stepped.connect(lambda t: self._set_time(t, 'step'))
        self.frame_panel.eventStep.connect(self._step_event)
        self.frame_panel.playToggled.connect(self._toggle_play)
        self.now_panel = NowPanel()
        self.now_panel.setMinimumWidth(260)
        self.now_panel.drawerToggled.connect(self._toggle_drawer)
        self.now_panel.lanesToggled.connect(self._toggle_lanes)
        self.now_panel.timeJumpRequested.connect(self._jump_to_time)
        self.now_panel.showWarnEventsRequested.connect(self._show_warn_events)
        self.stage = stage = QSplitter(Qt.Horizontal)
        stage.setHandleWidth(8)
        stage.setStyleSheet('QSplitter::handle { background: transparent; }')  # 默认是浅色, 深色主题下一道白线
        stage.addWidget(self.frame_panel)
        stage.addWidget(self.now_panel)
        stage.setStretchFactor(0, 1)
        stage.setStretchFactor(1, 0)
        stage.setCollapsible(0, False)
        stage.setCollapsible(1, False)
        init_insp = self._inspector_width if self._inspector_width is not None else INSPECTOR_DEFAULT_W
        stage.setSizes([860, init_insp])
        stage.splitterMoved.connect(self._on_stage_splitter_moved)

        # 底下「进度」: 整局一条 + 时间线
        self.progress = Card()
        progress_layout = QVBoxLayout(self.progress)
        progress_layout.setContentsMargins(0, 8, 10, 6)
        progress_layout.setSpacing(4)
        strip_row = QHBoxLayout()
        strip_row.setSpacing(0)
        whole = BodyLabel('整局', role='caption')
        whole.setFixedWidth(COMPACT_LABEL_W)
        whole.setContentsMargins(8, 0, 0, 0)
        self.whole_label = whole
        strip_row.addWidget(whole)
        self.lap_strip = LapStrip()
        self.lap_strip.timePicked.connect(self._on_strip_picked)
        strip_row.addWidget(self.lap_strip, 1)
        progress_layout.addLayout(strip_row)
        self.scroll = ScrollArea()
        self.scroll.setWidgetResizable(False)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setStyleSheet('QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }')
        self.canvas = TimelineCanvas(self.scroll)
        self.scroll.setWidget(self.canvas)
        self.canvas.timeClicked.connect(lambda t: self._set_time(t, 'canvas'))
        self.canvas.timeDragged.connect(lambda t: self._set_time(t, 'drag'))
        self.canvas.eventClicked.connect(self.now_panel.show_event)
        self.canvas.viewChanged.connect(self.lap_strip.set_view)
        progress_layout.addWidget(self.scroll, 1)

        # 收着的: 事件表(能过滤+快捷分类) / 分圈对比 / 两局对比(含柱图)
        self.drawer = QWidget()
        bottom_layout = QVBoxLayout(self.drawer)
        bottom_layout.setContentsMargins(0, 2, 0, 0)
        bottom_layout.setSpacing(5)
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.pages = AnimatedStackedWidget(Qt.Orientation.Horizontal)
        self.switch = TabStrip('pill')
        self._page_keys = ('events', 'laps', 'compare')
        self.switch.add_tab('events', '事件')
        self.switch.add_tab('laps', '分圈对比')
        self.switch.add_tab('compare', '两局对比')
        self.switch.set_current('events')
        self.switch.current_changed.connect(lambda key: self._show_page(self._page_keys.index(key)))
        bar.addWidget(self.switch)
        self.filter = SearchLineEdit()
        self.filter.setPlaceholderText('过滤: 输入角色名、按键、模板名、函数名、日志内容…')
        self.filter.setClearButtonEnabled(True)
        self.filter.addAction(kit_icon('search', 'text_tertiary'), SearchLineEdit.ActionPosition.LeadingPosition)
        bar.addWidget(self.filter, 100)
        self.event_count_label = BodyLabel('0 / 0', role='mono')
        self.event_count_label.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.event_count_label.setToolTip('当前过滤命中的事件数 / 总事件数')
        bar.addWidget(self.event_count_label)
        bar.addStretch(1)  # 分圈页把过滤框藏起来时撑住, 免得切换条被拉满一整行
        bottom_layout.addLayout(bar)

        self.event_filter_bar = QWidget()
        ef_layout = QHBoxLayout(self.event_filter_bar)
        ef_layout.setContentsMargins(0, 0, 0, 0)
        ef_layout.setSpacing(6)
        self.event_chips = TabStrip('pill')
        for key, text in EVENT_CATEGORIES:
            self.event_chips.add_tab(key, text)
        _compact_tab_strip(self.event_chips, height=24, pad_x=9)
        self.event_chips.set_current('all')
        self.event_chips.current_changed.connect(self._on_event_category)
        ef_layout.addWidget(self.event_chips)
        ef_layout.addStretch(1)
        bottom_layout.addWidget(self.event_filter_bar)
        bottom_layout.addWidget(self.pages, 1)

        self.model = EventModel()
        self.proxy = EventFilterProxyModel()
        self.proxy.setSourceModel(self.model)
        self.filter.textChanged.connect(self._on_event_query)
        self.table = TableView()
        self.table.setModel(self.proxy)
        self.model.set_base_font(self.table.font())
        self.table.setWordWrap(False)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(28)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setStretchLastSection(True)
        self.table.clicked.connect(self._on_row_clicked)
        self.pages.addWidget(self.table)

        lap_page = QWidget()
        lap_layout = QVBoxLayout(lap_page)
        lap_layout.setContentsMargins(0, 0, 0, 0)
        self.lap_hint = BodyLabel('', role='secondary')
        self.lap_hint.setWordWrap(True)
        lap_layout.addWidget(self.lap_hint)
        self.lap_table = TableWidget()
        self.lap_table.setWordWrap(False)
        self.lap_table.setShowGrid(False)
        self.lap_table.setAlternatingRowColors(True)
        self.lap_table.verticalHeader().setVisible(False)
        self.lap_table.verticalHeader().setDefaultSectionSize(28)
        self.lap_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.lap_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.lap_table.cellClicked.connect(self._on_lap_cell)
        lap_layout.addWidget(self.lap_table, 1)
        self.pages.addWidget(lap_page)

        compare_page = QWidget()
        compare_layout = QVBoxLayout(compare_page)
        compare_layout.setContentsMargins(0, 0, 0, 0)
        compare_layout.setSpacing(6)
        compare_bar = QHBoxLayout()
        compare_bar.addWidget(BodyLabel('对比基准(A)'))
        self.compare_box = ComboBox()
        self.compare_box.setMinimumWidth(340)
        self.compare_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.compare_box.currentIndexChanged.connect(self._on_compare_selected)
        compare_bar.addWidget(self.compare_box, 1)
        self.compare_refresh = PushButton('刷新对比', icon='refresh', size='small')
        self.compare_refresh.clicked.connect(lambda: self._update_compare(force=True))
        self.compare_copy = PushButton('复制文本', icon='file', size='small')
        self.compare_copy.clicked.connect(self._copy_compare)
        for widget in (self.compare_refresh, self.compare_copy):
            widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            compare_bar.addWidget(widget)
        compare_layout.addLayout(compare_bar)
        self.compare_hint = BodyLabel('', role='secondary')
        self.compare_hint.setWordWrap(True)
        self.compare_hint.setTextInteractionFlags(Qt.TextSelectableByMouse)
        compare_layout.addWidget(self.compare_hint)
        self.compare_chart = LapCompareChart()
        compare_layout.addWidget(self.compare_chart)
        self.compare_table = TableWidget()
        self.compare_table.setColumnCount(4)
        self.compare_table.setHorizontalHeaderLabels(['指标', '基准(A)', '当前(B)', '变化(B-A)'])
        self.compare_table.setWordWrap(False)
        self.compare_table.setShowGrid(False)
        self.compare_table.setAlternatingRowColors(True)
        self.compare_table.verticalHeader().setVisible(False)
        self.compare_table.verticalHeader().setDefaultSectionSize(28)
        self.compare_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.compare_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.compare_header = compare_header = self.compare_table.horizontalHeader()
        compare_header.setSectionResizeMode(QHeaderView.Interactive)
        compare_header.setStretchLastSection(True)
        from ok.ui.qt.kit.table import style_item_view
        for tbl in (self.table, self.lap_table, self.compare_table):
            style_item_view(tbl)
        self._table_mono_font = _make_mono_font(self.lap_table.font())
        compare_layout.addWidget(self.compare_table, 1)
        self.pages.addWidget(compare_page)

        self._drawer_pane = _DrawerPane(self.drawer, expanded=False, parent=self)

        self.vsplit = QSplitter(Qt.Vertical)
        self.vsplit.setHandleWidth(8)
        self.vsplit.setStyleSheet('QSplitter::handle { background: transparent; }')
        for widget in (stage, self.progress, self._drawer_pane):
            self.vsplit.addWidget(widget)
        self.vsplit.setCollapsible(0, False)
        self.vsplit.setCollapsible(1, False)
        self.vsplit.setCollapsible(2, False)
        self.vsplit.setStretchFactor(0, 1)
        self.vsplit.setStretchFactor(1, 0)

        self.main_split = QSplitter(Qt.Horizontal)
        self.main_split.setHandleWidth(8)
        self.main_split.setStyleSheet('QSplitter::handle { background: transparent; }')
        self.main_split.addWidget(self.run_sidebar)
        self.main_split.addWidget(self.vsplit)
        self.main_split.setStretchFactor(0, 0)
        self.main_split.setStretchFactor(1, 1)
        self.main_split.setCollapsible(0, False)
        self.main_split.setCollapsible(1, False)
        # 防止侧栏显示时 main_split 的 minimumSizeHint 超过 1040px 导致窗口无法缩小触发自动折叠
        main_split_min_w = 0
        self.main_split.setMinimumWidth(main_split_min_w)
        self.main_split.splitterMoved.connect(self._on_main_splitter_moved)

        # 挂在 self 上并传入 vsplit 映射矩形, 避免 QSplitter 把遮罩误当第 4 个窗格
        self._split_overlay = _RegionCrossfadeOverlay(self, duration_ms=180)
        layout.addWidget(self.main_split, 1)
        self._apply_sidebar_visible(not self._sidebar_collapsed, user_action=False)

        def _not_typing(fn):
            def _wrapped():
                from PySide6.QtWidgets import QAbstractSpinBox, QApplication, QLineEdit, QPlainTextEdit, QTextEdit
                fw = QApplication.focusWidget()
                if not isinstance(fw, (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox)):
                    fn()
            return _wrapped

        # 空格播放/暂停, ←/→ 上一帧/下一帧, [/] 上/下一事件, Shift+E 下一问题, Home/End 首尾, Ctrl+F 聚焦过滤框
        self._shortcuts = []
        for seq, slot in ((QKeySequence(Qt.Key_Space), self._toggle_play),
                          (QKeySequence(Qt.Key_Left), _not_typing(lambda: self.frame_panel.step(-1))),
                          (QKeySequence(Qt.Key_Right), _not_typing(lambda: self.frame_panel.step(1))),
                          (QKeySequence(Qt.Key_Home), _not_typing(lambda: self._set_time(0.0, 'key'))),
                          (QKeySequence(Qt.Key_End), _not_typing(lambda: self._set_time(self.run.duration, 'key') if self.run is not None else None)),
                          (QKeySequence(Qt.Key_BracketLeft), _not_typing(lambda: self._step_event(-1))),
                          (QKeySequence(Qt.Key_BracketRight), _not_typing(lambda: self._step_event(1))),
                          (QKeySequence('Shift+E'), _not_typing(self._jump_next_issue))):
            shortcut = QShortcut(seq, self)
            shortcut.setContext(Qt.WidgetWithChildrenShortcut)
            shortcut.activated.connect(slot)
            self._shortcuts.append(shortcut)
        find_sc = QShortcut(QKeySequence.StandardKey.Find, self)
        find_sc.setContext(Qt.WidgetWithChildrenShortcut)
        find_sc.activated.connect(self._open_find)
        self._shortcuts.append(find_sc)

        self.play_timer = QTimer(self)
        self.play_timer.setInterval(PLAY_MS)
        self.play_timer.timeout.connect(self._play_tick)
        self.timer = QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.timer.timeout.connect(self._tick)
        self._loaded = False
        self._cold_loading = False
        self._cold_gen = 0
        self._cold_overlay = _RegionCrossfadeOverlay(self, duration_ms=260)
        self._apply_local_qss()
        theme.changed.connect(self._on_theme_changed)
        self._fit_progress()

    def _run_cold_load(self, gen=None):
        import shiboken6
        if not shiboken6.isValid(self):
            return
        if gen is not None and gen != self._cold_gen:
            return  # 340ms 内切走又切回: 旧的那次作废, 只认最新一次
        self._cold_loading = False
        if not self.isVisible():
            self._loaded = False
            return
        can_fade = (
            not should_skip_motion(self)
            and self.width() > 0
            and self.height() > 0
        )
        out_pix = self._cold_overlay.capture(self.rect(), fill=theme.color('window')) if can_fade else None
        self.setUpdatesEnabled(False)
        try:
            self.refresh(force=True)
        finally:
            self.setUpdatesEnabled(True)
        if out_pix is not None:
            if self.layout() is not None:
                self.layout().activate()
            in_pix = self._cold_overlay.capture(self.rect(), fill=theme.color('window'), reuse_midflight=False)
            self._cold_overlay.start(out_pix, in_pix, self.rect(), duration_ms=260)
        self.timer.start()

    def showEvent(self, event):
        super().showEvent(event)
        self._update_responsive_sidebar()
        if not self._loaded:
            self._loaded = True
            self._cold_loading = True
            self._cold_gen += 1
            gen = self._cold_gen
            # Defer first disk/chart load past the 320ms page crossfade, then fade in cleanly.
            QTimer.singleShot(340, lambda g=gen: self._run_cold_load(g))
            return
        else:
            self._refresh_due = 0
            self._export_due = 0
        self.timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        self.timer.stop()
        self._stop_play()
        if self._cold_loading:
            self._cold_loading = False
            self._loaded = False
            self._cold_gen += 1
        if hasattr(self, '_cold_overlay'):
            self._cold_overlay.clear()
        if hasattr(self, '_split_overlay'):
            self._split_overlay.clear()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.canvas._resize()
        self._update_responsive_sidebar()

    def _on_theme_changed(self):
        self._apply_local_qss()
        self.frame_panel._update_zoom_label()
        if self.run is not None:
            self.moments = build_moments(self.run)
            self._moment_times = [m[0] for m in self.moments]
            self.now_panel.moments = self.moments
            self.now_panel._moment_ts = self._moment_times
            self.now_panel.show_time(self.t)
        self.now_panel.refresh_theme()
        _retheme_table(self.lap_table)
        _retheme_table(self.compare_table)
        if self.pages.currentIndex() == 2:
            self._update_compare(force=True)
        self.compare_chart.update()
        self.run_sidebar.run_list.viewport().update()
        self.run_sidebar.update()
        self.canvas.update()
        self.lap_strip.update()
        self.frame_panel.view.update()

    def _apply_local_qss(self):
        accent = theme.accent()
        tokens = theme.tokens()
        pill_danger_fg = tokens['danger'] if isDarkTheme() else '#9F1239'
        qss = f'''
QFrame#recorderSummaryBar {{
    background: {tokens['surface_alt']};
    border: 1px solid {tokens['border']};
    border-radius: 8px;
}}
QFrame#recorderSummaryBar .Pill[tone="danger"] {{
    color: {pill_danger_fg};
}}
QFrame#stageBar {{
    background: {tokens['surface']};
    border: 1px solid {tokens['border']};
    border-radius: 9px;
}}
QFrame#stageDivider {{
    color: {tokens['border_strong']};
}}
QToolButton#stageChip {{
    background: {tokens['control']};
    border: 1px solid {tokens['border']};
    border-radius: 7px;
    padding: 3px 7px;
    font-size: 12px;
    color: {tokens['text_secondary']};
}}
QToolButton#stageChip:hover {{ background: {tokens['control_hover']}; color: {tokens['text']}; }}
QToolButton#stageChip:checked {{
    background: {rgba(accent, 0.16)};
    border-color: {rgba(accent, 0.6)};
    color: {tokens['text']};
    font-weight: 600;
}}
QFrame#nowSectionCard {{
    background: {tokens['surface_alt']};
    border: 1px solid {tokens['border']};
    border-radius: 10px;
}}
QFrame#diagJumpRow {{
    background: {tokens['surface']};
    border: 1px solid {tokens['border']};
    border-radius: 7px;
}}
QFrame#diagJumpRow:hover {{
    background: {tokens['control_hover']};
    border-color: {rgba(accent, 0.5)};
}}
QFrame#diagJumpRow:focus {{
    border-color: {accent};
}}
QListView#runSidebarList {{
    background: transparent;
    border: 0;
    outline: 0;
}}
QFrame#packProgressWrap {{
    background: transparent;
    border: 0;
}}
'''
        for w in (self.run_sidebar, self.frame_panel, self.now_panel, self.summary_bar):
            w.setStyleSheet(qss)

    # ---------- 数据 ----------

    @property
    def out_dir(self):
        if self._out_dir:
            return self._out_dir
        try:
            from ok.task.task import ExecutorOperation
            recorder = ExecutorOperation.__dict__.get(HOLDER_ATTR)
            if recorder is not None:
                return recorder.out_dir
        except Exception:
            pass
        return default_out_dir()

    def _tick(self):
        # 这页和轴在同一个进程里抢 GIL: 人在游戏里(coco-ww 不是前台窗口)或者正打着, 都不读盘
        recording = self._recording()
        if self._was_recording and not recording:
            self._refresh_due = 0  # 一局刚收尾, 能刷就马上刷, 别让人以为还在录
            self._export_due = 0
        self._was_recording = recording
        self._refresh_due -= 1
        self._export_due -= 1
        if self._refresh_due <= 0 and not recording and self.isVisible() and self.window().isActiveWindow():
            self._refresh_due = REFRESH_TICKS
            self.refresh()

    @staticmethod
    def _recording():
        try:
            from ok.task.task import ExecutorOperation
            recorder = ExecutorOperation.__dict__.get(HOLDER_ATTR)
            return recorder is not None and recorder.run is not None
        except Exception:
            return False

    def _build_sidebar_items(self, summaries):
        items = []
        for s in summaries:
            when = _format_run_when(s.name)
            team_text = ' / '.join(s.team) or '未知队伍'
            note = str(s.header.get('note') or '')
            reason = str(s.reason or '')
            base_anomaly = _is_reason_anomaly(reason, note)
            flags = self._run_flags.get(s.path) or {}
            alert_count = int(flags.get('alert_count', 0))
            errors = int(flags.get('errors', 0))
            slow = bool(flags.get('slow', False))
            bad_lines = int(flags.get('bad_lines', 0))
            anomaly = bool(base_anomaly or alert_count > 0 or errors > 0 or bad_lines > 0)
            tags = ('导入 ' if s.imported else '') + ('手打 ' if s.manual else '')
            items.append({
                'path': s.path,
                'when': when,
                'team_text': team_text,
                'dur_text': f'{s.duration:.1f}s',
                'note': note,
                'reason': reason,
                'imported': bool(s.imported),
                'manual': bool(s.manual),
                'finished': bool(s.finished),
                'base_anomaly': base_anomaly,
                'alert_count': alert_count,
                'errors': errors,
                'slow': slow,
                'bad_lines': bad_lines,
                'anomaly': anomaly,
                'search_blob': f'{when} {s.name} {team_text} {note} {reason} {tags}'.lower(),
            })
        return items

    def _compute_run_has_slow_lap(self):
        if self.run is None or not self.lap_info.laps:
            return False
        for i in range(len(self.lap_info.laps)):
            over = self.lap_info.over(i)
            if over is not None and over >= LAP_SLOW:
                return True
        return False

    def _compute_issue_times(self):
        if self.run is None:
            return []
        pts = [e['t'] for e in self.run.logs if (e.get('l') or 0) >= 30]
        if self.run.game is not None:
            pts.extend(e['t'] for e in self.run.game.events if e.get('k') == 'rej')
        diag = self._diag
        if diag is not None:
            pts.extend(s['t'] for s in diag['switches']['items'] if s['dur'] >= SWITCH_SLOW_ISSUE_S)
        pts.sort()
        dedup = []
        for t in pts:
            if not dedup or t - dedup[-1] > 0.002:
                dedup.append(float(t))
        return dedup

    def refresh(self, force=False):
        if force or self._export_due <= 0:
            self._update_export_button()
            self._export_due = 40  # 20s 低频刷新(不依赖 Windows NTFS 父目录 mtime)
        run = self.run
        if run is not None and video_pending(run) and os.path.isfile(video_info_path(run.path)):
            run.video = load_video_info(run.path)  # 打完一两分钟后对时结果才写出来
            self._update_summary()
            self.frame_panel.refresh_caption()
        if (run is not None and run.game is None and run.end is not None
                and os.path.isfile(game_log_path(run.path)) and run.load_game()):
            self._reload_game()  # 游戏日志收尾十几秒后才对上
        summaries = list_runs(self.out_dir) + list_imported_runs(self.out_dir)
        listing = [(s.path, s.finished, round(s.duration, 1)) for s in summaries]
        if not force and listing == self._listing:
            return
        newest_changed = self._listing is None or [x[0] for x in listing[:1]] != [x[0] for x in self._listing[:1]]
        self._listing = listing
        current = self.run.path if self.run is not None else None
        self.summaries = summaries
        self.run_box.blockSignals(True)
        self.run_box.clear()
        for summary in summaries:
            when = _format_run_when(summary.name)
            state = '' if summary.finished else '  (进行中)'
            kind = ('[导入] ' if summary.imported else '') + ('[手打] ' if summary.manual else '')
            _add_item(self.run_box, f"{when}  {kind}{' / '.join(summary.team)}  {summary.duration:.1f}s  "
                                    f"{summary.reason}{state}", summary.path)
        self.run_box.blockSignals(False)
        target = current
        if self.follow.isChecked() and summaries and (newest_changed or current is None):
            target = summaries[0].path
        index = next((i for i, s in enumerate(summaries) if s.path == target), 0 if summaries else -1)
        selected_path = summaries[index].path if index >= 0 else None
        self.run_sidebar.set_items(self._build_sidebar_items(summaries), selected_path=selected_path)
        if index >= 0:
            self.run_box.blockSignals(True)
            self.run_box.setCurrentIndex(index)
            self.run_box.blockSignals(False)
            stale = self.run is not None and self.run.end is None and summaries[index].finished
            if force or target != current or stale:
                self.load(summaries[index].path)
            else:
                # 当前局没换, 但列表变了(多了一局): 基准局候选也跟着更新
                self._fill_compare_box()
        else:
            self.load(None)

    def load(self, path):
        self._stop_play()
        error = None
        try:
            self.run = RunData(path) if path else None
        except (OSError, ValueError) as e:
            self.run, error = None, e
        self.media = None
        if self.run is not None:
            try:
                self.media = MediaIndex(path) or None
            except Exception:
                self.media = None
        self._fill_lap_box()
        # 换了当前局就重填基准局: 候选里去掉当前局, 默认选同队的上一局, 不会拿这局跟自己比
        self._fill_compare_box()
        self.lap_info = LapInfo(self.run, self.lap_box.currentData()) if self.run is not None else LapInfo()
        self._diag = analyze_run(self.run) if self.run is not None else None
        self._issue_times = self._compute_issue_times()
        self.moments = build_moments(self.run) if self.run is not None else []
        self._moment_times = [m[0] for m in self.moments]
        self.canvas.set_run(self.run)
        self.lap_strip.set_run(self.run, self.lap_info)
        self.model.set_run(self.run)
        self._update_event_count()
        self.frame_panel.set_run(self.run, self.media)
        self.now_panel.set_run(self.run, self.media, self.moments, diag=self._diag)
        if self.run is not None and self._diag is not None:
            flags = {
                'alert_count': self._diag['warns'] + self._diag['errors'],
                'errors': self._diag['errors'],
                'slow': self._compute_run_has_slow_lap(),
                'bad_lines': self.run.bad_lines,
            }
            self._run_flags[self.run.path] = flags
            self.run_sidebar.update_flags(self.run.path, **flags)
            self.run_sidebar.set_selected_path(self.run.path)
        self._fit_progress()
        for column, width in enumerate((80, 150, 64, 520)):
            self.table.setColumnWidth(column, width)
        self._update_summary()
        if error is not None:
            self.summary.setText(f'读不了这份记录: {error}')
        self._fill_lap_table()
        self._update_pack_button()
        self._update_game_action()
        if self.pages.currentIndex() == 2:
            self._update_compare()
        self.t = 0.0
        if self.run is not None:
            self._set_time(0.0, 'load')

    def _reload_game(self):
        """游戏日志的事件读进来了: 重画泳道、此刻、诊断、事件表, 光标不动。"""
        t = self.t
        self._diag = analyze_run(self.run)
        self._issue_times = self._compute_issue_times()
        self.moments = build_moments(self.run)
        self._moment_times = [m[0] for m in self.moments]
        self.canvas.set_run(self.run)
        self.model.set_run(self.run)
        self._update_event_count()
        self.now_panel.set_run(self.run, self.media, self.moments, diag=self._diag)
        self._fit_progress()
        self._update_summary()
        self._update_game_action()
        self._set_time(t, 'load')

    def _update_game_action(self):
        run = self.run
        # 导入的反馈包是别人机器上打的, 本机的游戏日志里没有
        usable = (run is not None and run.end is not None and bool(run.header.get('wall'))
                  and import_root(run.path) is None and not self._matching)
        self.game_action.setEnabled(usable)
        self.game_action.setText('对上游戏日志(重读)' if run is not None and run.game is not None else '对上游戏日志')

    def _match_game_log(self):
        run = self.run
        if run is None or self._matching or not run.header.get('wall'):
            return
        wall0 = float(run.header['wall'])
        self._matching = True
        self._update_game_action()
        threading.Thread(target=self._match_worker, args=(run.path, wall0, wall0 + run.duration),
                         name='axis_recorder_gamelog', daemon=True).start()

    def _match_worker(self, path, wall0, wall1):
        try:
            result = capture_game_log(path, wall0, wall1, busy=self._recording)
        except Exception as e:
            result = e
        try:
            self.matched.emit((path, result))
        except RuntimeError:
            pass

    def _on_matched(self, payload):
        path, result = payload
        self._matching = False
        self._update_game_action()
        if isinstance(result, Exception):
            self._toast('error', '没对上游戏日志', str(result) or repr(result))
            return
        if self.run is not None and self.run.path == path and self.run.load_game():
            self._reload_game()
            self._toast('success', '对上游戏日志了', self.run.game.summary())

    def _fill_lap_box(self):
        self.lap_box.blockSignals(True)
        self.lap_box.clear()
        _add_item(self.lap_box, '不分圈', None)
        if self.run is not None:
            for slot in sorted(self.run.names):
                _add_item(self.lap_box, self.run.char_name(slot), slot)
            prefs = self._prefs()
            key = self._team_key()
            slot = prefs[key] if key in prefs else self.run.default_lap_slot()
            index = self.lap_box.findData(slot) if slot is not None else 0
            self.lap_box.setCurrentIndex(max(0, index))
        self.lap_box.blockSignals(False)

    def _team_key(self):
        if self.run is None:
            return ''
        return self.run.header.get('team_dir') or '__'.join(self.run.char_name(i) for i in sorted(self.run.names))

    def _prefs(self):
        try:
            with open(os.path.join(self.out_dir, PREFS_FILE), encoding='utf-8') as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_pref(self, slot):
        prefs = self._prefs()
        prefs[self._team_key()] = slot
        self._write_prefs(prefs)

    def _schedule_save_ui_prefs(self):
        if hasattr(self, '_prefs_save_timer'):
            self._prefs_save_timer.start()

    def _flush_ui_prefs(self):
        try:
            prefs = self._prefs()
            if self._sidebar_manual_pref is not None:
                prefs['_sidebar_collapsed'] = bool(self._sidebar_manual_pref)
            prefs['_sidebar_width'] = int(max(SIDEBAR_MIN_W, min(SIDEBAR_MAX_W, self._sidebar_width)))
            if self._inspector_width is not None:
                prefs['_inspector_width'] = int(max(INSPECTOR_MIN_W, min(INSPECTOR_MAX_W, self._inspector_width)))
            self._write_prefs(prefs)
        except Exception:
            pass

    def _on_main_splitter_moved(self, _pos, _index):
        if not self._sidebar_collapsed:
            sizes = self.main_split.sizes()
            if sizes:
                clamped = max(SIDEBAR_MIN_W, min(SIDEBAR_MAX_W, int(sizes[0])))
                if sizes[0] < SIDEBAR_MIN_W and self.main_split.width() >= SIDEBAR_MIN_W + 640:
                    self.main_split.setSizes([clamped, max(320, sum(sizes) - clamped)])
                self._sidebar_width = clamped
                self._schedule_save_ui_prefs()
        self.canvas._resize()

    def _on_stage_splitter_moved(self, _pos, _index):
        sizes = self.stage.sizes()
        if len(sizes) >= 2 and sizes[1] >= 240:
            self._inspector_width = max(240, min(INSPECTOR_MAX_W, int(sizes[1])))
            self._schedule_save_ui_prefs()

    def _apply_sidebar_visible(self, visible, *, user_action=False):
        self._sidebar_collapsed = not visible
        # 展开态锁住可读最小宽 220px(绝不压成 50px 碎条); 收起态放归 0 让主窗口自由缩放
        self.run_sidebar.setMinimumWidth(SIDEBAR_MIN_W if visible else 0)
        self.run_sidebar.setVisible(visible)
        self.sidebar_toggle.set_variant('tonal' if visible else 'subtle')
        self.sidebar_toggle.setToolTip('收起记录侧栏' if visible else '展开记录侧栏')
        if visible:
            total = max(self.main_split.width(), self._sidebar_width + 640)
            sw = max(SIDEBAR_MIN_W, min(SIDEBAR_MAX_W, self._sidebar_width))
            self.main_split.setSizes([sw, max(320, total - sw)])
        if hasattr(self, 'canvas'):
            self.canvas._resize()
        if user_action:
            self._schedule_save_ui_prefs()

    def _toggle_sidebar(self):
        want_open = self._sidebar_collapsed
        if 0 < self.width() < SIDEBAR_AUTO_COLLAPSE_W:
            self._sidebar_user_expanded_narrow = want_open
        self._sidebar_manual_pref = not want_open
        self._apply_sidebar_visible(want_open, user_action=True)

    def _update_responsive_sidebar(self):
        w = self.width()
        if w <= 0:
            return
        if w < SIDEBAR_AUTO_COLLAPSE_W:
            if not self._sidebar_collapsed and not self._sidebar_user_expanded_narrow:
                self._apply_sidebar_visible(False, user_action=False)
            elif not self._sidebar_collapsed:
                sizes = self.main_split.sizes()
                if sizes and sizes[0] < SIDEBAR_MIN_W:
                    total = max(self.main_split.width(), SIDEBAR_MIN_W + 480)
                    self.main_split.setSizes([SIDEBAR_MIN_W, max(320, total - SIDEBAR_MIN_W)])
        else:
            self._sidebar_user_expanded_narrow = False
            if self._sidebar_manual_pref is not True and self._sidebar_collapsed:
                self._apply_sidebar_visible(True, user_action=False)
            elif not self._sidebar_collapsed:
                sizes = self.main_split.sizes()
                if sizes and sizes[0] < SIDEBAR_MIN_W:
                    sw = max(SIDEBAR_MIN_W, min(SIDEBAR_MAX_W, self._sidebar_width))
                    total = max(self.main_split.width(), sw + 640)
                    self.main_split.setSizes([sw, max(320, total - sw)])
        # 未手动拖动过检视器宽度时按窗口宽度比例在 260-360px 区间微调
        if self._inspector_width is None and self.stage.width() > 0:
            target = max(INSPECTOR_MIN_W, min(360, int(self.stage.width() * 0.27)))
            sizes = self.stage.sizes()
            if len(sizes) == 2 and abs(sizes[1] - target) > 8 and self.stage.width() >= target + 360:
                self.stage.setSizes([self.stage.width() - target, target])

    def _write_prefs(self, prefs):
        try:
            os.makedirs(self.out_dir, exist_ok=True)
            with open(os.path.join(self.out_dir, PREFS_FILE), 'w', encoding='utf-8') as f:
                json.dump(prefs, f, ensure_ascii=False)
        except OSError:
            pass

    def _update_summary(self):
        pills = (self.pill_duration, self.pill_switches, self.pill_slow_switch, self.pill_f_break, self.pill_alerts)
        if self.run is None:
            for pill in pills:
                pill.setVisible(False)
            self._slow_switch_t = None
            self._alert_times = []
            self.summary.setText(f'还没有记录。记录目录: {self.out_dir}')
            self.summary.setToolTip('')
            self.summary_bar.setToolTip('')
            return
        diag = self._diag or analyze_run(self.run)
        self.pill_duration.set_tone('warning' if self.run.bad_lines else 'neutral')
        self.pill_duration.setText(f'{self.run.duration:.2f}s · {_short(self.run.reason, 18)}')
        self.pill_duration.setToolTip(f'总时长 {self.run.duration:.2f}s\n结束原因: {self.run.reason}')
        self.pill_duration.setVisible(True)

        sw = diag['switches']
        if sw['count']:
            top = '\n'.join(
                f"{s['t']:.1f}s {self.run.char_name(s['from'])}→{self.run.char_name(s['to'])} {s['dur']:.2f}s (×{s['presses']})"
                for s in sw['slowest']
            )
            self.pill_switches.setText(f"切人 {sw['count']}次 · {sw['total_s']:.2f}s (均 {sw['avg_s']:.2f}s)")
            self.pill_switches.setToolTip('最慢切人:\n' + top if top else '')
            self.pill_switches.setVisible(True)
            slowest = sw['slowest'][0] if sw['slowest'] else None
            if slowest is not None:
                self._slow_switch_t = slowest['t']
                self.pill_slow_switch.setText(f"最慢 {slowest['dur']:.2f}s ↗")
                self.pill_slow_switch.setToolTip(
                    f"点击跳到最慢切人: {slowest['t']:.2f}s "
                    f"{self.run.char_name(slowest['from'])}→{self.run.char_name(slowest['to'])} "
                    f"({slowest['dur']:.2f}s, 按 {slowest['presses']} 下)"
                )
                self.pill_slow_switch.setVisible(True)
            else:
                self._slow_switch_t = None
                self.pill_slow_switch.setVisible(False)
        else:
            self._slow_switch_t = None
            self.pill_switches.setVisible(False)
            self.pill_slow_switch.setVisible(False)

        fb = diag['f_break']
        if fb['count']:
            extra = f", 其中切人期占 {fb['switch_s']:.2f}s({fb['switch_count']} 下)" if fb['switch_count'] else ''
            self.pill_f_break.setText(f"自动F {fb['count']}下 · {fb['total_s']:.2f}s")
            self.pill_f_break.setToolTip(f"自动F(f_break): {fb['count']} 下约 {fb['total_s']:.2f}s{extra}")
            self.pill_f_break.setVisible(True)
        else:
            self.pill_f_break.setVisible(False)

        self._alert_times = sorted(e['t'] for e in self.run.logs if (e.get('l') or 0) >= 30)
        if self._alert_times:
            parts = []
            if diag['errors']:
                parts.append(f"ERROR {diag['errors']}")
            if diag['warns']:
                parts.append(f"WARN {diag['warns']}")
            if not parts:
                parts.append(f'告警 {len(self._alert_times)}')
            self.pill_alerts.set_tone('danger' if diag['errors'] else 'warning')
            self.pill_alerts.setText(' · '.join(parts) + ' ↗')
            self.pill_alerts.setToolTip(f'点击依次跳到下一条 WARN/ERROR (共 {len(self._alert_times)} 条)')
            self.pill_alerts.setVisible(True)
        else:
            self.pill_alerts.setVisible(False)

        self.summary.setText(_summary_tail(self.run, self.lap_box.currentData()))
        lines = list(detail_lines(self.run))
        diag_lines = format_diagnostics(self.run, diag)
        if diag_lines:
            lines.append('')
            lines.extend(diag_lines)
        tip = '\n'.join(lines)
        self.summary.setToolTip(tip)
        self.summary_bar.setToolTip(tip)

    def _jump_to_time(self, t):
        if self.run is None:
            return
        t = max(0.0, min(self.run.duration, float(t)))
        self.canvas.center_on(t)
        self._set_time(t, 'event')

    def _jump_slowest_switch(self):
        if self.run is None or self._slow_switch_t is None:
            return
        self._jump_to_time(self._slow_switch_t)

    def _jump_next_alert(self):
        if self.run is None or not self._alert_times:
            return
        i = bisect.bisect_right(self._alert_times, self.t + 0.0005)
        t = self._alert_times[i if i < len(self._alert_times) else 0]
        self._jump_to_time(t)

    def _jump_next_issue(self):
        if self.run is None or not self._issue_times:
            return
        i = bisect.bisect_right(self._issue_times, self.t + 0.0005)
        t = self._issue_times[i if i < len(self._issue_times) else 0]
        self._jump_to_time(t)

    def _fill_compare_box(self):
        prev_path = self.compare_box.currentData() if hasattr(self, 'compare_box') else None
        self.compare_box.blockSignals(True)
        self.compare_box.clear()
        cur_path = self.run.path if self.run is not None else None
        cur_team = list(self.run.header.get('team') or ()) if self.run is not None else []
        cur_team_names = [char_label(c) if isinstance(c, dict) else None for c in cur_team]
        candidates = [s for s in self.summaries if s.path != cur_path]
        for s in candidates:
            stamp = s.name[:15]
            when = f'{stamp[4:6]}-{stamp[6:8]} {stamp[9:11]}:{stamp[11:13]}:{stamp[13:15]}'
            _add_item(self.compare_box, f"{when}  {' / '.join(s.team)}  {s.duration:.1f}s  {s.reason}", s.path)
        if candidates:
            idx = next((i for i, s in enumerate(candidates) if s.path == prev_path), -1)
            if idx < 0 and cur_team_names:
                cur_set = {x for x in cur_team_names if x}
                idx = next((i for i, s in enumerate(candidates) if cur_set and set(s.team) == cur_set), -1)
            self.compare_box.setCurrentIndex(max(0, idx))
        self.compare_box.blockSignals(False)

    def _load_compare_run(self, path, force=False):
        if not path or not os.path.isfile(path):
            return None
        mtime = os.path.getmtime(path)
        if not force and self._compare_cache and self._compare_cache[:2] == (path, mtime):
            return self._compare_cache[2]
        rd = RunData(path)
        self._compare_cache = (path, mtime, rd)
        return rd

    def _update_compare(self, force=False):
        table = self.compare_table
        table.setRowCount(0)
        self._compare_text = ''
        if self.run is None:
            self.compare_hint.setText('当前没有打开任何记录。')
            self.compare_chart.clear_data('当前没有打开任何记录。')
            return
        base_path = self.compare_box.currentData()
        if not base_path:
            self.compare_hint.setText('只有 1 局记录, 无法对比。再打一局或点「刷新」后即可对比。')
            self.compare_chart.clear_data('至少需要 2 局记录才能对比。')
            return
        try:
            run_a = self._load_compare_run(base_path, force=force)
        except Exception as e:
            self.compare_hint.setText(f'读取基准局失败: {e}')
            self.compare_chart.clear_data('读取基准局失败')
            return
        if run_a is None:
            self.compare_hint.setText('选中的基准局文件不存在。')
            self.compare_chart.clear_data('选中的基准局文件不存在')
            return
        run_b = self.run
        slot_b = self.lap_box.currentData()
        slot_a = None
        if slot_b is not None:
            target_name = run_b.char_name(slot_b)
            slot_a = next((i for i in sorted(run_a.names) if run_a.char_name(i) == target_name), None)
        if slot_a is None:
            slot_a = run_a.default_lap_slot()
        if slot_b is None:
            slot_b = run_b.default_lap_slot()

        import statistics as _stats
        diag_a = analyze_run(run_a)
        diag_b = self._diag or analyze_run(run_b)
        laps_a = run_a.laps(slot_a) if slot_a is not None else []
        laps_b = run_b.laps(slot_b) if slot_b is not None else []
        durs_a = [d for _, d in laps_a]
        durs_b = [d for _, d in laps_b]
        fallback_items = [
            ('总时长', run_a.duration, run_b.duration,
             f'总时长\n基准(A): {run_a.duration:.2f}s\n当前(B): {run_b.duration:.2f}s · 差值 {run_b.duration - run_a.duration:+.2f}s'),
            ('切人耗时', diag_a['switches']['total_s'], diag_b['switches']['total_s'],
             f"切人耗时\n基准(A): {diag_a['switches']['total_s']:.2f}s\n当前(B): {diag_b['switches']['total_s']:.2f}s · "
             f"差值 {diag_b['switches']['total_s'] - diag_a['switches']['total_s']:+.2f}s"),
            ('自动F', diag_a['f_break']['total_s'], diag_b['f_break']['total_s'],
             f"自动F耗时\n基准(A): {diag_a['f_break']['total_s']:.2f}s\n当前(B): {diag_b['f_break']['total_s']:.2f}s · "
             f"差值 {diag_b['f_break']['total_s'] - diag_a['f_break']['total_s']:+.2f}s"),
        ]
        self.compare_chart.set_data(laps_a, laps_b, fallback_items=fallback_items)

        ver_a = run_a.header.get('team_ver') or '-'
        ver_b = run_b.header.get('team_ver') or '-'
        self.compare_hint.setText(
            f"A(基准): {run_a.header.get('team_dir') or 'unknown'} v{ver_a} · {run_a.duration:.2f}s · {run_a.reason}\n"
            f"B(当前): {run_b.header.get('team_dir') or 'unknown'} v{ver_b} · {run_b.duration:.2f}s · {run_b.reason}"
        )
        self._compare_text = '\n'.join(compare_runs(run_a, run_b, lap_slot_a=slot_a, lap_slot_b=slot_b))

        rows = [
            ('总时长(s)', run_a.duration, run_b.duration, 'time', None),
            ('完整圈数', len(laps_a), len(laps_b), 'int', None),
            ('平均圈速(s)', (sum(durs_a) / len(durs_a)) if durs_a else None,
             (sum(durs_b) / len(durs_b)) if durs_b else None, 'time', True),
            ('中位圈速(s)', _stats.median(durs_a) if durs_a else None,
             _stats.median(durs_b) if durs_b else None, 'time', True),
            ('切人总耗时(s)', diag_a['switches']['total_s'], diag_b['switches']['total_s'], 'time', True),
            ('切人平均(s)', diag_a['switches']['avg_s'], diag_b['switches']['avg_s'], 'time', True),
            ('切人次数', diag_a['switches']['count'], diag_b['switches']['count'], 'int', None),
            ('自动F耗时(s)', diag_a['f_break']['total_s'], diag_b['f_break']['total_s'], 'time', True),
            ('WARN/ERROR', diag_a['warns'] + diag_a['errors'], diag_b['warns'] + diag_b['errors'], 'int', True),
        ]

        stats_a = {s['name']: s for s in run_a.char_stats().values()}
        stats_b = {s['name']: s for s in run_b.char_stats().values()}
        char_rows = []
        for cname in list(dict.fromkeys([*stats_a, *stats_b])):
            sa = stats_a.get(cname) or {'field': 0.0, 'entries': 0}
            sb = stats_b.get(cname) or {'field': 0.0, 'entries': 0}
            va = f"{sa['field']:.1f}s / {sa['entries']}次"
            vb = f"{sb['field']:.1f}s / {sb['entries']}次"
            diff = sb['field'] - sa['field']
            char_rows.append((f'上场 · {cname}', va, vb, f'{diff:+.1f}s ({sb["entries"] - sa["entries"]:+d}次)', None))

        mf = self._table_mono_font
        table.setRowCount(len(rows) + len(char_rows))
        for r, (label, va, vb, fmt, lower_better) in enumerate(rows):
            table.setItem(r, 0, QTableWidgetItem(label))
            if va is None or vb is None:
                sa_txt = '-' if va is None else (f'{va:.2f}' if fmt == 'time' else str(va))
                sb_txt = '-' if vb is None else (f'{vb:.2f}' if fmt == 'time' else str(vb))
                table.setItem(r, 1, _lap_item(sa_txt, mono_font=mf))
                table.setItem(r, 2, _lap_item(sb_txt, mono_font=mf))
                table.setItem(r, 3, _lap_item('-', mono_font=mf))
                continue
            diff = vb - va
            if fmt == 'time':
                sa_txt, sb_txt, df_txt = f'{va:.2f}', f'{vb:.2f}', f'{diff:+.2f}'
            else:
                sa_txt, sb_txt, df_txt = str(va), str(vb), f'{diff:+d}'
            table.setItem(r, 1, _lap_item(sa_txt, mono_font=mf))
            table.setItem(r, 2, _lap_item(sb_txt, mono_font=mf))
            tone = None
            if lower_better is not None and abs(diff) > 1e-6:
                better = diff < 0 if lower_better else diff > 0
                tone = 'success' if better else 'warning'
            diff_item = _lap_item(df_txt, mono_font=mf, tone=tone)
            if tone is not None:
                font = diff_item.font()
                font.setBold(True)
                diff_item.setFont(font)
            table.setItem(r, 3, diff_item)

        offset = len(rows)
        for idx, (label, va, vb, df_txt, _) in enumerate(char_rows):
            r = offset + idx
            table.setItem(r, 0, QTableWidgetItem(label))
            table.setItem(r, 1, _lap_item(va, mono_font=mf))
            table.setItem(r, 2, _lap_item(vb, mono_font=mf))
            table.setItem(r, 3, _lap_item(df_txt, mono_font=mf))
        for col, width in enumerate((150, 140, 140, 160)):
            table.setColumnWidth(col, width)

    def _on_compare_selected(self, _index):
        if self.pages.currentIndex() == 2:
            self._update_compare()

    def _copy_compare(self):
        if not self._compare_text:
            self._update_compare()
        if not self._compare_text:
            self._toast('info', '没有可复制的对比内容', '请先选择两局记录')
            return
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(self._compare_text)
        self._toast('success', '已复制对比文本', '可直接粘贴到聊天或文档中')

    def _fill_lap_table(self):
        table = self.lap_table
        table.clear()
        table.setRowCount(0)
        table.setColumnCount(0)
        slot = self.lap_box.currentData() if self.run is not None else None
        if slot is None:
            self.lap_hint.setText('上面「分圈按」选一个角色, 按这个角色每次上场切圈, 这里逐段对比每圈里各角色在场多久。')
            return
        columns, laps = self.run.lap_breakdown(slot)
        name = self.run.char_name(slot)
        if not laps:
            self.lap_hint.setText(f'{name} 不到两次上场, 分不了圈。')
            return
        baselines, groups = self.run.lap_baselines(columns, laps)
        main = max(groups.values(), key=len)
        mark = any(b is not None for b in baselines)
        best = self.run.default_lap_slot()
        half = best is not None and best != slot and len(self.run.entries(slot)) > len(self.run.entries(best))
        hint = f'按 {name} 上场分圈, 每格是这一段在场的秒数(含大招演出)。'
        if mark:
            hint += f'比同样上场顺序那几圈的中位数慢 {LAP_SLOW:g} 秒以上的标橙。'
        else:
            hint += '同样上场顺序的圈不到 3 圈, 不标快慢。'
        hint += '点格子, 时间线跳到那一段开头。'
        if len(groups) > 1:
            hint += f'\n这局有 {len(groups)} 种上场顺序, 各自分开比; 最下面的中位数是最常见那种({len(main)} 圈)。'
        if half:
            hint += (f'\n注意: {name} 上场 {len(self.run.entries(slot))} 次, 比 {self.run.char_name(best)}'
                     f'({len(self.run.entries(best))} 次)多, 按这个角色分出来的可能是半圈; 看整圈选 {self.run.char_name(best)}。')
        self.lap_hint.setText(hint)
        rows = [[segments.get(key) for key in columns] + [(start, total)] for start, total, segments in laps]
        medians = self.run.group_medians(columns, laps, main)
        headers = ['圈'] + [self.run.segment_label(key, columns) for key in columns] + ['整圈']
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        mf = self._table_mono_font
        table.setRowCount(len(rows) + 1)
        for r, row in enumerate(rows):
            table.setItem(r, 0, _lap_item(f'第 {r + 1} 圈', row[-1][0], mono_font=mf))
            for c, cell in enumerate(row):
                if cell is None:
                    table.setItem(r, c + 1, _lap_item('-', mono_font=mf))
                    continue
                t0, duration = cell
                base = baselines[r][c] if baselines[r] is not None else None
                over = duration - base if base is not None else 0.0
                slow = over >= LAP_SLOW
                table.setItem(r, c + 1, _lap_item(f'{duration:.2f}' + (f'  (+{over:.1f})' if slow else ''), t0, slow,
                                                  mono_font=mf))
        table.setItem(len(rows), 0, _lap_item('中位数'))
        for c, median in enumerate(medians):
            table.setItem(len(rows), c + 1, _lap_item('-' if median is None else f'{median:.2f}', mono_font=mf))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        for c in range(len(headers)):
            table.setColumnWidth(c, 80 if c == 0 else 118)

    # ---------- 交互 ----------

    def _show_page(self, index):
        self.pages.setCurrentIndex(index)
        is_events = index == 0
        self.filter.setVisible(is_events)
        self.event_filter_bar.setVisible(is_events)
        self.event_count_label.setVisible(is_events)
        if index == 2:
            self._update_compare()

    def _update_event_count(self):
        if hasattr(self, 'event_count_label'):
            self.event_count_label.setText(f'{self.proxy.rowCount():,} / {self.model.rowCount():,}')

    def _on_event_category(self, key):
        self.proxy.set_category(key)
        self._update_event_count()

    def _on_event_query(self, text):
        self.proxy.set_query(text)
        self._update_event_count()

    def _show_warn_events(self):
        if not self._drawer_pane.is_expanded():
            self.now_panel.drawer_on = True
            self.now_panel.events_button.set_variant('tonal')
            self._toggle_drawer(True, animate=False)
        self.switch.set_current('events')
        self.event_chips.set_current('warn')
        self._update_event_count()

    def _select_run_path(self, path):
        if not path:
            return
        index = next((i for i, s in enumerate(self.summaries) if s.path == path), -1)
        if index >= 0 and self.run_box.currentIndex() != index:
            self.run_box.blockSignals(True)
            self.run_box.setCurrentIndex(index)
            self.run_box.blockSignals(False)
        self.run_sidebar.set_selected_path(path)
        if self.run is not None and self.run.path == path:
            return  # 列表刷新后同一局换了行号: 不重读, 也不播渐变
        if self.isVisible() and not should_skip_motion(self) and self.width() > 0 and self.height() > 0:
            out_pix = self._cold_overlay.capture(self.rect(), fill=theme.color('window'))
            self.setUpdatesEnabled(False)
            try:
                self.load(path)
            finally:
                self.setUpdatesEnabled(True)
            if out_pix is not None:
                if self.layout() is not None:
                    self.layout().activate()
                in_pix = self._cold_overlay.capture(self.rect(), fill=theme.color('window'), reuse_midflight=False)
                self._cold_overlay.start(out_pix, in_pix, self.rect(), duration_ms=220)
            return
        self.load(path)

    def _on_run_selected(self, index):
        if 0 <= index < len(self.summaries):
            self._select_run_path(self.summaries[index].path)

    def _on_sidebar_selected(self, path):
        self._select_run_path(path)

    def _on_lap_changed(self, _index):
        if self.run is not None:
            self._save_pref(self.lap_box.currentData())
        self.lap_info = LapInfo(self.run, self.lap_box.currentData()) if self.run is not None else LapInfo()
        self.lap_strip.set_run(self.run, self.lap_info)
        if self.run is not None and self._diag is not None:
            flags = {
                'alert_count': self._diag['warns'] + self._diag['errors'],
                'errors': self._diag['errors'],
                'slow': self._compute_run_has_slow_lap(),
                'bad_lines': self.run.bad_lines,
            }
            self._run_flags[self.run.path] = flags
            self.run_sidebar.update_flags(self.run.path, **flags)
        self._update_summary()
        self._fill_lap_table()
        if self.pages.currentIndex() == 2:
            self._update_compare()
        if self.run is not None:
            self.frame_panel.set_overlay(self._overlay_at(self.t))

    def _on_lap_cell(self, row, column):
        item = self.lap_table.item(row, column)
        t = item.data(Qt.UserRole) if item is not None else None
        if t is not None:
            self.canvas.center_on(t)
            self._set_time(t, 'row')

    def _on_row_clicked(self, index):
        row = self.proxy.mapToSource(index).row()
        if 0 <= row < len(self.model.rows):
            t = self.model.rows[row][0]
            self.canvas.center_on(t)
            self._set_time(t, 'row')
            self.now_panel.show_event(self.model.events[row])

    def _on_strip_picked(self, t):
        self._set_time(t, 'strip')

    # ---------- 光标 ----------

    def _set_time(self, t, source=None):
        """光标挪到 t: 时间线红线、画面、左上角信息、此刻、整局条一起跟。
        source: canvas/drag 是时间线自己挪了红线; play/step/strip/event/load 要把红线滚进视野;
        拖动、播放、点表格行时不去对表格(点行时对的话同一时刻的几行会跳来跳去)。"""
        if self.run is None:
            return
        t = max(0.0, min(self.run.duration, t))
        self.t = t
        if source not in ('canvas', 'drag'):
            self.canvas.set_cursor(t)
            if source in ('play', 'step', 'strip', 'event', 'load'):
                self.canvas.ensure_visible(t)
        self.frame_panel.show_time(t, overlay=self._overlay_at(t))
        self.now_panel.show_time(t)
        self.lap_strip.set_cursor(t)
        if source not in ('play', 'drag', 'row') and self.drawer.isVisible():
            self._sync_table(t)

    def _overlay_at(self, t):
        """画面左上角那块: 第几圈 + 时间 / 谁在场、这一段到现在多久、这一段一共多久(分了圈再给同顺序几圈的中位数) /
        最近 OPS_WINDOW 秒按了什么(E/Q/R/闪避/切人/普攻…, 连按合成 ×N) / 按住什么键、按了多久。"""
        run, info = self.run, self.lap_info
        lap = info.lap_at(t)
        title = ''
        if lap is not None:
            title = '开场' if lap < 0 else ('收尾' if lap >= len(info.laps) else f'第 {lap + 1} 圈')
        overlay = {'title': title, 'time': f'{t:.3f}s'}
        span = run.span_at(t)
        if span is not None:
            color = HIDDEN_COLOR if span.value == HUD_HIDDEN else SLOT_COLORS[span.value % len(SLOT_COLORS)]
            segment = info.segment_at(lap, t) if span.certain else None
            if segment is not None:
                t0, duration, median = segment
                text = f'本段 {t - t0:.2f}s / {duration:.2f}s' + (f' · 中位 {median:.2f}' if median is not None else '')
            else:
                text = f'本段 {t - span.t0:.2f}s / {span.t1 - span.t0:.2f}s'
            overlay['field'] = (span.label, color, text)
        if run.inputs:
            ops = []
            for label, count, last, event in run.recent_inputs(t, OPS_WINDOW, OPS_MAX):
                key = str(event.get('k') or '')
                slot = int(key) - 1 if label.startswith('切') and key.isdigit() else None
                ops.append((label + (f'×{count}' if count > 1 else ''), t - last, slot))
            overlay['ops'] = ops
        for hold in run.holds:
            if hold.t0 > t:
                break
            if t < hold.t1:
                duration = hold.t1 - hold.t0
                overlay['hold'] = (hold.label.replace('(没松)', ''), (t - hold.t0) / duration if duration else 1.0,
                                   f'{t - hold.t0:.2f}s / {duration:.2f}s')
                break
        return overlay

    def _sync_table(self, t):
        row = self.model.row_near(t)
        if row < 0:
            return
        index = self.proxy.mapFromSource(self.model.index(row, 0))
        if index.isValid():
            self.table.selectRow(index.row())
            self.table.scrollTo(index, QAbstractItemView.PositionAtCenter)

    def _step_event(self, delta):
        """跳到上/下一个事件(切人上场、按键、松开按住的键、打点)。"""
        times = self._moment_times if self.run is not None else []
        if not times:
            return
        if delta > 0:
            i = bisect.bisect_right(times, self.t + 0.0005)
            if i < len(times):
                self._set_time(times[i], 'event')
        else:
            i = bisect.bisect_left(times, self.t - 0.0005) - 1
            if i >= 0:
                self._set_time(times[i], 'event')

    # ---------- 播放 ----------

    def _toggle_play(self):
        from PySide6.QtWidgets import QAbstractSpinBox, QApplication, QLineEdit, QPlainTextEdit, QTextEdit
        focus = QApplication.focusWidget()
        if isinstance(focus, (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox)):
            return
        if self.play_timer.isActive():
            self._stop_play()
            return
        if self.run is None:
            return
        if self.t >= self.run.duration - 0.01:
            self.t = 0.0
        self._last_tick = time.monotonic()
        self.play_timer.start()
        self.frame_panel.set_playing(True)

    def _stop_play(self):
        self.play_timer.stop()
        self.frame_panel.set_playing(False)

    def _play_tick(self):
        if self.run is None:
            self._stop_play()
            return
        now = time.monotonic()
        t = self.t + (now - self._last_tick) * self.frame_panel.speed
        self._last_tick = now
        if t >= self.run.duration:
            t = self.run.duration
            self._stop_play()
        self._set_time(t, 'play')

    # ---------- 展开 / 收起 ----------

    def _fit_progress(self):
        """进度区平时刚好装下三条时间线(高度固定); 全部泳道时能往上拖高。"""
        height = self.canvas.content_height() + self.scroll.horizontalScrollBar().sizeHint().height() + 2
        self.scroll.setMinimumHeight(min(height, 200) if self.canvas.full else height)
        self.scroll.setMaximumHeight(height)
        margins = self.progress.layout().contentsMargins()
        spacing = self.progress.layout().spacing()
        card = margins.top() + margins.bottom() + self.lap_strip.height() + spacing + height
        self.progress.setMaximumHeight(card)

    def _apply_vsplit_snapshot(self, target_sizes):
        """单帧切换 vsplit 尺寸并用双帧快照淡入淡出, 替代 165Hz setSizes() 全树 reflow。"""
        target_sizes = [max(0, int(v)) for v in target_sizes]
        if list(self.vsplit.sizes()) == target_sizes:
            return
        can_fade = (
            self.isVisible()
            and not should_skip_motion(self)
            and self.vsplit.width() > 0
            and self.vsplit.height() > 0
        )
        vrect = QRect(self.vsplit.mapTo(self, QPoint(0, 0)), self.vsplit.size())
        out_pix = self._split_overlay.capture(vrect, fill=theme.color('window')) if can_fade else None
        self.vsplit.setUpdatesEnabled(False)
        try:
            self.vsplit.setSizes(target_sizes)
        finally:
            self.vsplit.setUpdatesEnabled(True)
        if out_pix is not None:
            if self.vsplit.layout() is not None:
                self.vsplit.layout().activate()
            in_pix = self._split_overlay.capture(vrect, fill=theme.color('window'), reuse_midflight=False)
            self._split_overlay.start(out_pix, in_pix, vrect, duration_ms=180)

    def _open_find(self):
        if not self._drawer_pane.is_expanded():
            self.now_panel.drawer_on = True
            self.now_panel.events_button.set_variant('tonal')
            self._toggle_drawer(True, animate=False)
        self.switch.set_current('events')
        self.filter.setFocus()
        self.filter.selectAll()

    def _toggle_lanes(self, on):
        self.canvas.set_full(on)
        self.whole_label.setFixedWidth(self.canvas.label_w)
        self._fit_progress()
        sizes = self.vsplit.sizes()
        total = sum(sizes)
        if on:
            want = min(self.canvas.content_height() + 60, int(total * 0.5))
        else:
            want = self.progress.maximumHeight()  # 收回三条, 空出来的高度还给画面
        sizes[0] = max(220, total - want - sizes[2])
        sizes[1] = total - sizes[0] - sizes[2]
        self._apply_vsplit_snapshot(sizes)
        self.now_panel.show_time(self.t)  # 「看全部泳道」那行字跟着变

    def _toggle_drawer(self, on, *, animate=True):
        sizes = self.vsplit.sizes()
        total = sum(sizes)
        if on:
            want = max(220, int(total * 0.35)) if total > 0 else 260
            self._drawer_pane.set_preferred_height(want)
            self._drawer_pane.set_expanded(True, animate=animate)
            self._sync_table(self.t)
        else:
            if sizes[2] > 0:
                self._drawer_pane.set_preferred_height(sizes[2])
            self._drawer_pane.set_expanded(False, animate=animate)

    def _open_folder(self):
        # 看的是导入的反馈包就打开那个包解出来的文件夹(反馈说明、日志都在里面)
        folder = (import_root(self.run.path) if self.run is not None else None) or self.out_dir
        os.makedirs(folder, exist_ok=True)
        try:
            os.startfile(folder)
        except Exception:
            pass

    # ---------- 打开反馈包 ----------

    def _open_feedback(self):
        if self._unpacking:
            return
        from PySide6.QtWidgets import QFileDialog
        prefs = self._prefs()
        start = prefs.get('_import_dir') or os.path.join(os.path.expanduser('~'), 'Downloads')
        path, _ = QFileDialog.getOpenFileName(self, '打开反馈包', start, '反馈包 (*.zip)')
        if not path:
            return
        prefs['_import_dir'] = os.path.dirname(path)
        self._write_prefs(prefs)
        self._unpacking = True
        self.import_action.setEnabled(False)
        self.import_action.setText('解压中…')
        threading.Thread(target=self._unpack_worker, args=(path,), name='axis_recorder_import', daemon=True).start()

    def _unpack_worker(self, path):
        try:
            result = import_feedback(path, self.out_dir, busy=self._recording)
        except Exception as e:
            result = e
        try:
            self.unpacked.emit(result)
        except RuntimeError:
            pass

    def _on_unpacked(self, result):
        self._unpacking = False
        self.import_action.setEnabled(True)
        self.import_action.setText('打开反馈包…')
        if isinstance(result, Exception):
            self._toast('error', '打不开这个反馈包', str(result))
            return
        # 看别人的局时别被新打的局切走
        self.follow.setChecked(False)
        self.refresh(force=True)
        index = next((i for i, s in enumerate(self.summaries) if s.path == result), -1)
        if index >= 0:
            self.run_box.setCurrentIndex(index)
        self.load(result)

    def _update_export_button(self):
        count, size = export_usage(self.out_dir)
        text = f'清空导出原图 ({count} 次 · {size / 1e6:.0f}MB)' if count else '清空导出原图'
        if self.clear_action.text() != text:
            self.clear_action.setText(text)
        self.clear_action.setEnabled(bool(count))
        self.clear_action.setToolTip(f'F8 导出的原图在 {os.path.join(self.out_dir, EXPORT_DIR)}\n'
                                     '平时自动只留最近 20 次; 这里一次删光(正在导出的那次不动)')

    def _confirm(self, title, text, *, danger=False):
        return bool(confirm(self, title, text, danger=danger))

    def _clear_exports(self):
        count, size = export_usage(self.out_dir)
        if not count or not self._confirm('清空导出原图',
                                          f'删掉 F8 导出的 {count} 次原图, 共 {size / 1e6:.0f}MB?\n'
                                          '只删导出文件夹, 每局的记录和低清画面不动。',
                                          danger=True):
            return
        clear_exports(self.out_dir)
        self._update_export_button()

    # ---------- 打包反馈 ----------

    def _update_pack_button(self):
        self.pack_button.setText('打包中…' if self._packing else '打包反馈')
        self.pack_button.setEnabled(self.run is not None and not self._packing)
        self.pack_button.setToolTip('把选中的这一局(记录、整局画面、这局 F8 导出的原图、版本、前后的 coco-ww 日志, 可选带上录屏)打成一个 zip\n'
                                    f'存在 {os.path.join(self.out_dir, FEEDBACK_DIR)}, 留最近 10 个')

    def _pack_feedback(self):
        if self.run is None or self._packing:
            return
        if self._recording():
            self._toast('warning', '正在录一局', '打完再打包, 免得跟轴抢资源')
            return
        try:
            plan = FeedbackPlan(self.run.path, self.out_dir)
        except Exception as e:
            self._toast('error', '打包失败', str(e))
            return
        accepted, note, with_exports, with_video, frames_mode = self._ask_feedback(plan)
        if not accepted:
            return
        self._packing = True
        self._update_pack_button()
        self.pack_progress_label.setText('准备打包…')
        self.pack_progress_bar.setValue(0)
        self.pack_progress_wrap.setVisible(True)
        threading.Thread(target=self._pack_worker,
                         args=(plan, note, with_exports, self.lap_box.currentData(), with_video, frames_mode),
                         name='axis_recorder_feedback', daemon=True).start()

    def _ask_feedback(self, plan):
        """返回 (打不打, 哪里不对, 带不带导出原图, 带不带录屏, 整局画面怎么带)。"""
        from PySide6.QtWidgets import QButtonGroup, QRadioButton
        box = KitDialog(self.window(), '打包反馈', ok_text='打包', cancel_text='取消', width=540)
        stamp = plan.name[:15]
        when = f'{stamp[4:6]}-{stamp[6:8]} {stamp[9:11]}:{stamp[11:13]}:{stamp[13:15]}'
        team = ' / '.join(self.run.char_name(i) for i in sorted(self.run.names))
        frames = ' + 整局画面' if plan.frames else ''

        summary_card = Card(box.panel, look='inset')
        summary_layout = QVBoxLayout(summary_card)
        summary_layout.setContentsMargins(14, 10, 14, 10)
        summary_layout.setSpacing(2)
        summary_title = BodyLabel(f'{when} · {team} · {self.run.duration:.1f}s', 'strong', summary_card)
        summary_sub = BodyLabel(f'打包内容：对局记录{frames} + 版本信息 + 前后日志', 'secondary', summary_card)
        summary_layout.addWidget(summary_title)
        summary_layout.addWidget(summary_sub)
        box.body.addWidget(summary_card)

        note = PlainTextEdit(box.panel)
        note.setPlaceholderText('哪里不对? 比如「第 2 圈 1:05 锁暝没放 R, 站着不动」(可以不填)')
        note.setFixedHeight(104)
        box.body.addWidget(note)

        modes = QButtonGroup(box.panel)
        if plan.frames:
            size = f'{plan.frame_width}×{plan.frame_height}' if plan.frame_width else '960×540'
            frames_box = Card(box.panel, look='inset')
            fl = QVBoxLayout(frames_box)
            fl.setContentsMargins(14, 10, 14, 10)
            fl.setSpacing(6)
            fl.addWidget(BodyLabel(f'整局画面 {plan.frames} 帧（{size}）', 'strong', frames_box))
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(14)
            choices = [(FRAMES_KEEP, f'原样 ≈{plan.frames_bytes / 1e6:.0f}MB')]
            if plan.can_standard:
                standard = plan.standard_bytes()
                choices.append((FRAMES_STANDARD, '压回标清' + (f' ≈{standard / 1e6:.0f}MB' if standard else '')))
            choices.append((FRAMES_NONE, '不带'))
            for i, (mode, text) in enumerate(choices):
                radio = QRadioButton(text, frames_box)
                radio.setProperty('frames_mode', mode)
                radio.setChecked(i == 0)
                modes.addButton(radio)
                row.addWidget(radio)
            row.addStretch(1)
            fl.addLayout(row)
            if plan.can_standard:
                hint = BodyLabel('压回标清要多花几秒; 对方要看小字、要拿去给 AI 认就选原样', 'caption', frames_box)
                hint.setWordWrap(True)
                fl.addWidget(hint)
            box.body.addWidget(frames_box)

        check = None
        if plan.exports:
            check = CheckBox(f'带上这局 F8 导出的原图({len(plan.exports)} 次 · {plan.export_images} 张 · '
                             f'{plan.export_bytes / 1e6:.0f}MB)', box.panel)
            check.setChecked(True)
            box.body.addWidget(check)
        video_check = None
        if plan.video:
            length = f' · {plan.video_duration:.0f}s' if plan.video_duration else ''
            video_check = CheckBox(f'带上录屏 {os.path.basename(plan.video)}({plan.video_bytes / 1e6:.0f}MB{length})',
                                   box.panel)
            video_check.setToolTip('录屏很大, 对方要看画面细节时再带; 不带的话对方也能看到每一刻对应的录屏时间')
            box.body.addWidget(video_check)

        total_row = QHBoxLayout()
        total_row.setContentsMargins(0, 2, 0, 0)
        total_row.addWidget(BodyLabel('预计反馈包体积', 'secondary', box.panel))
        total_row.addStretch(1)
        total_pill = Pill('', 'accent', box.panel)
        total_row.addWidget(total_pill)
        box.body.addLayout(total_row)

        def frames_mode():
            checked = modes.checkedButton()
            return checked.property('frames_mode') if checked is not None else FRAMES_KEEP

        def update_total(*_):
            size = plan.total_bytes(frames_mode(), check is not None and check.isChecked(),
                                    video_check is not None and video_check.isChecked())
            total_pill.setText(f'约 {size / 1e6:.1f} MB')

        modes.buttonToggled.connect(update_total)
        for toggle in (check, video_check):
            if toggle is not None:
                toggle.toggled.connect(update_total)
        update_total()

        try:
            accepted = bool(box.exec())
        finally:
            note_text = note.toPlainText()
            with_exports = check is not None and check.isChecked()
            with_video = video_check is not None and video_check.isChecked()
            selected_frames = frames_mode()
            box.deleteLater()
        return (accepted, note_text, with_exports, with_video, selected_frames)

    def _on_pack_progress(self, stage, done, total):
        if not self._packing:
            return
        pct = int(round(100 * done / total)) if total > 0 else 0
        pct = max(0, min(100, pct))
        self.pack_progress_bar.setRange(0, 100)
        self.pack_progress_bar.setValue(pct)
        self.pack_progress_label.setText(f'{stage} {pct}%')
        self.pack_progress_wrap.setVisible(True)

    def _pack_worker(self, plan, note, with_exports, lap_slot, with_video=False, frames_mode=FRAMES_KEEP):
        last_emit = [0.0, None]

        def on_prog(stage, done, total):
            now = time.monotonic()
            if stage != last_emit[1] or done >= total or (now - last_emit[0]) >= 0.05:
                last_emit[0] = now
                last_emit[1] = stage
                try:
                    self.packProgress.emit(stage, done, total)
                except RuntimeError:
                    pass

        try:
            result = build_feedback(plan, note, with_exports, lap_slot, busy=self._recording, with_video=with_video,
                                    frames_mode=frames_mode, on_progress=on_prog)
        except Exception as e:
            result = e
        try:
            self.packed.emit(result)
        except RuntimeError:
            pass  # 页面已经关了

    def _on_packed(self, result):
        self._packing = False
        self.pack_progress_wrap.setVisible(False)
        self.pack_progress_bar.setValue(0)
        self.pack_progress_label.setText('')
        self._update_pack_button()
        if isinstance(result, Exception):
            self._toast('error', '打包失败', str(result))
            return
        self.last_feedback = result
        size = os.path.getsize(result) if os.path.isfile(result) else 0
        self._toast('success', '反馈包打好了', f'{os.path.basename(result)}  {size / 1e6:.1f}MB, 已在文件夹里选中')
        self._reveal(result)

    def _toast(self, kind, title, text):
        tone = {'error': 'danger', 'info': 'neutral'}.get(kind, kind)
        show_toast(self, text, title, tone=tone, duration=6000)

    @staticmethod
    def _reveal(path):
        try:
            subprocess.Popen(f'explorer /select,"{os.path.normpath(path)}"')
        except Exception:
            pass

    def dispose(self):
        self.timer.stop()
        self.play_timer.stop()
        if hasattr(self, '_prefs_save_timer'):
            self._prefs_save_timer.stop()
        self.canvas._zoom_spring.stop()
        self.frame_panel.view._minimap_spring.stop()
        sp = getattr(self, '_vsplit_spring', None)
        if sp is not None:
            sp.stop()
        if hasattr(self, '_drawer_pane') and self._drawer_pane is not None:
            self._drawer_pane._spring.stop()
        if hasattr(self, '_cold_overlay') and self._cold_overlay is not None:
            self._cold_overlay.clear()
        if hasattr(self, '_split_overlay') and self._split_overlay is not None:
            self._split_overlay.clear()
        try:
            theme.changed.disconnect(self._on_theme_changed)
        except (RuntimeError, TypeError):
            pass
