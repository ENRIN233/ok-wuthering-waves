"""「自动打本」页: 深塔 / 矩阵 / 海墟三个页签; 用人三个本共用, 推荐配队(含下载要用的轮椅轴)、自动打跟着页签换成那个本的。

用谁、命座三个本共用(用户 12-09 定的: 用人这块只是角色和链度, 不必每个本重新选; 每个本具体上哪队在配队表里挑);
选项(允许进阶轴、按定位凑)各本各存, 每个本的规矩不一样。开打的设置在各自任务的配置里(TowerTask.json / MatrixTask.json / WastesTask.json)。
打法(推荐配队最前面的下拉, 各本各存 mode_options[玩法]['style'], 用户 12-14 定的分支): 按配队表 = 原来的, 照配队表打
(矩阵也读怪、每局记分给出分模型学, 挑队不用它);
全自动分析 = 不看手选的(手选的留着, 换回来还在), 配队表显示程序要怎么排, 点格子不开面板; 打的时候读怪现挑, 见 settings.for_style。
页面上只放操作要用的字: 规则出处、核对日期、怎么实现的这些记在代码里, 不写到页面上(用户嫌说明太多)。
配队逻辑都在 src/endgame/ 里, 这里只管显示和存:
- 角色库存 configs/endgame_roster.json: 点头像切换用不用, 下拉填命座, 改了马上存。漂泊者四种形态分四格
- 玩法和选项(含深塔残响、回音之塔复写到第几层、复写的层上期是谁打的)存 configs/EndgameTab.json
- 配队表(用户 12-09 定的): 「建议」那列是程序自己排的(不算手选的); 「队伍」那格点开是选人面板(TeamPicker),
  点头像挑三个人, 或者点下面现成的队整队换上; 「用哪份轴」点开是这队的几份轴(AxisPicker), 加「自动」(这队分最高的)、
  「原代码」(这队不用轴, 内置代码打)。挑的人存 EndgameTab.json 的 manual_teams({位置: 三个人}),
  指定的轴存 manual_picks({位置: 轴 或 native}); 没挑的位置照旧自动排, 避开挑走的人和疲劳。
  矩阵稳态、奇点的队数都能改(高链队一队就能打通稳态): 「稳态加一队」「奇点加一队」在最后一队后面加一队,
  选人面板里「删掉这队」删一队(后面的队往前挪); 定了的队数存 EndgameTab.json 的 matrix_teams({子模式: 队数})
- 矩阵「打稳态协议」(存 matrix_stable)默认不勾: 稳态是低难度的、会复写(用户 12-09 说的), 不勾就不排稳态的队,
  藏掉「稳态加一队」和自动矩阵的「打哪个」; 稳态那几格挑的人、队数留着(「全部改回自动」也不清), 再勾上还在
- 海墟: 「打哪几层」勾了的层(默认 9、10、11 层和无尽湍渊, 存 wastes_levels)每层上半、下半各一行;
  「信物」那格挑这队带哪个(游戏里的全名, 金色每期不一样, 按位置叫「黄金信物1~3」), 存 wastes_tokens({位置: 名字}),
  「自动」= 配队时难的层先挑。本期金色信物、每格怪的抗性是自动海墟打本时读到存在 cache/endgame 的, 这页照着排
- 轴目录第一次打开这页时在后台读; 工坊索引用 cache/endgame 里上次拉的, 点「刷新工坊索引」才联网
- 头像按屏幕缩放倍率画: 125%/150% 缩放下按 1 倍画会被放大, 发糊
"""
import html
import threading
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QLayout, QLineEdit,
    QListWidget, QListWidgetItem, QMenu, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QTableWidget,
    QTableWidgetItem, QToolButton, QToolTip, QVBoxLayout, QWidget,
)

from ok import Logger, og
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card as KitCard, SettingGroup, SettingRow
from ok.ui.qt.kit.components import EmptyState, SearchInput
from ok.ui.qt.kit.feedback import StatusDot, show_toast
from ok.ui.qt.kit.icons import icon
from ok.ui.qt.kit.inputs import ComboBox, NumberBox
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.layout import FlowLayout as KitFlowLayout
from ok.ui.qt.kit.motion import CollapsiblePane, RotatingChevron, _RegionCrossfadeOverlay
from ok.ui.qt.kit.popover import Popover
from ok.ui.qt.kit.spring import SPRING_GENTLE, SPRING_MICRO, Spring, should_skip_motion
from ok.ui.qt.kit.surface import lerp_color, paint_glass_surface
from ok.ui.qt.kit.switch import Switch
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import contrast_ratio, rgba, set_style_property, theme
from ok.ui.qt.widget.CustomTab import CustomTab
from ok.util.config import Config
from src.char.BaseChar import Elements
from src.endgame.axis_catalog import (
    KIND_ADVANCED, KIND_FARM, KIND_FILL, KIND_GENERIC, KIND_LABELS, KIND_NATIVE, KIND_NORMAL, KIND_WHEELCHAIR, MODE_MATRIX,
    MODE_TOWER, MODE_WASTES, build_catalog, default_order, legacy_cached_codes, load_cached_workshop_codes,
    local_entries, refresh_workshop_codes, version_key, workshop_cache_stamp,
)
from src.endgame.characters import (
    ELEMENT_ZH, ROVER, ROVER_FORM_ZH, ROVER_FORMS, all_characters, matrix_stamina, member_zh, short_names, team_zh,
    zh_name,
)
from src.endgame.planner import (
    COPY_LABELS, COPY_NONE, COPY_TO_3, COPY_TOWERS, MATRIX_LABELS, MATRIX_MAX_TEAMS, MATRIX_SINGULARITY,
    MATRIX_STABLE, NATIVE_PICK, TOWER_LABELS, WASTES_ALL_LEVELS, WASTES_ENDLESS, WASTES_UPPER, CopiedRow,
    Candidate, PlanOptions, TeamPick, axis_fits_team,
    axis_id, current_axis_value, matrix_team_counts, parse_team_value, plan_mode, release_rank, same_team, slot_id,
    suggested_picks, team_value,
)
from src.endgame.roster import load_book, save_book
from src.endgame.settings import (
    COPY_CHOICES, COPY_FLOORS, OPTIONS_DEFAULT, STYLE_AUTO, STYLE_PLAN, STYLES, copy_teams_for_plan, for_style,
    is_auto, manual_picks, manual_teams, matrix_aids, matrix_stable, mode_option, mode_style, stored_copy_teams,
    style_from_label, style_label, tower_slots, wastes_level_picks, wastes_token_picks, with_mode_option,
    with_mode_style,
)
from src.endgame.team_code import (
    CODE_DOWNLOAD, CODE_LIVE, CODE_VARIANT, code_status, code_status_label, ensure_local_copy,
)
from src.endgame.matrix_aid import AID_USES
from src.endgame.matrix_buffs import BUFF_COUNT, load_titles, stored_choices, team_key, with_choice
from src.endgame.matrix_cards import AID_GAIN, AID_TITLE
from src.endgame.matrix_run import FULL_LEVEL, LOW_CHOICES, LOW_TEMPLATE
from src.endgame.tower_run import load_effects
from src.endgame.wastes_run import load_features, load_monsters, load_resist
from src.endgame.wastes_tokens import (
    AUTO as TOKEN_AUTO, GOLD as TOKEN_GOLD, catalog as token_catalog, find_token, load_gold, pick_label, token_tip,
)
from src.gui.TableRowDrag import GRIP_WIDTH, TableRowDrag, paint_grip
from src.task.MatrixTask import SUB_CHOICES as MATRIX_SUB_CHOICES, MatrixTask
from src.task.TowerTask import TowerTask
from src.task.WastesTask import WastesTask

logger = Logger.get_logger(__name__)

MODES = (MODE_TOWER, MODE_MATRIX, MODE_WASTES)
MODE_TABS = {MODE_TOWER: '深塔', MODE_MATRIX: '矩阵', MODE_WASTES: '海墟'}
MODE_TITLES = {
    MODE_TOWER: '深境 & 逆境深塔',
    MODE_MATRIX: '奇点矩阵 · 多队攻坚',
    MODE_WASTES: '冥歌海墟 · 航道讨伐',
}
MODE_RUN_LABELS = {MODE_TOWER: '开始自动深塔', MODE_MATRIX: '开始自动矩阵', MODE_WASTES: '开始自动海墟'}
PLAN_COLUMNS = ('位置', '队伍 · 用轴', '增幅', '状态')
TEAM_COLUMN = 1  # 上半行: 点开挑人
BUFF_COLUMN = 2  # 矩阵: 每队选哪张增幅回路; 海墟: 每队带哪个信物; 深塔藏起来
STATUS_COLUMN = 3  # 右对齐语义胶囊 + 简短提醒(详情看悬停)
BUFF_HEADERS = {MODE_MATRIX: '增幅', MODE_WASTES: '信物'}
PLAN_ROW_HEIGHT = 60
COPIED_ROW_HEIGHT = 44
PLAN_TEAM_HEAD = 22
PLAN_TEAM_GAP = 2
PLAN_SLOT_COL_WIDTH = 128
PLAN_BUFF_COL_WIDTH = 176
AID_CHOICE = '@aid'
AID_HEAD = 18
PLAN_STATUS_COL_WIDTH = 148
PLAN_ROW_DATA_ROLE = Qt.ItemDataRole.UserRole + 21
WASTES_LEVEL_TIPS = {**{level: '禁忌海域' for level in range(1, 7)}, 7: '再生海域(复写到第 8 层)',
                     8: '再生海域(复写到第 8 层)', WASTES_ENDLESS: '按分算, 信物不限次数'}  # 9~11: 再生海域
# 打法(每个本各选各的, 见 settings.mode_style): 下拉的悬停说明、自动打那张卡上的一行说明跟着换
STYLE_TIP = ('按配队表: 照下面的配队打, 手选的队、轴、信物照用\n'
             '全自动分析(测试): 不看手选, 打的时候读怪的属性、抗性和这期的 BUFF 现挑队; '
             '矩阵还会打差了重打或换队; 深塔先看每层的怪和各人剩的疲劳, 主C不逆抗性、命座高的先上\n'
             '矩阵两种打法都读怪、每局的分记下来给出分模型学')
RUN_CAPTIONS = {
    MODE_TOWER: {
        STYLE_PLAN: '按上面深塔的配队一层层自动打, 大世界或深塔里都能开始。漂泊者的形态编队时切不了, 先切成轴要的',
        STYLE_AUTO: '先看每层的怪和各人剩的疲劳, 挑主C不逆抗性、命座高的队一层层自动打, 大世界或深塔里都能开始',
    },
    MODE_MATRIX: {
        STYLE_PLAN: '按上面矩阵的配队打分和剩余疲劳一队队挑人打, 打完点下一队伍接着打; 从大世界或下一队的编队页开始',
        STYLE_AUTO: '每队开打前读怪和剩余血量, 用出分模型现挑队、打差了重打或换队; 从大世界或下一队编队页开始',
    },
    MODE_WASTES: {
        STYLE_PLAN: '按上面海墟的配队一层层编队、换信物、开打, 大世界或冥歌海墟里都能开始。漂泊者的形态编队时切不了, '
                    '先切成轴要的',
        STYLE_AUTO: '队和信物都由程序挑, 一层层编队、开打, 大世界或冥歌海墟里都能开始。漂泊者的形态编队时切不了, '
                    '先切成轴要的',
    },
}
HEAD_FOLDER = Path('assets') / 'char_heads'
HEAD_SIZE = 54
TILE_WIDTH = 80
TEAM_HEAD_SIZE = 32
TEAM_HEAD_GAP = 2
MEMBER_ICON_SIZE = 20
CHAIN_ITEMS = ['?'] + [f'{chain}链' for chain in range(7)]
AXIS_TITLE_CHARS = 26
ROSTER_PREVIEW_MAX = 10
# 漂泊者形态角标: 元素色圆点 + 一个字
ELEMENT_COLORS = {
    Elements.SPECTRO: '#D9A520', Elements.WIND: '#2FA67A', Elements.HAVOC: '#B4306A', Elements.ELECTRIC: '#8457E0',
}
ROVER_BADGES = {Elements.SPECTRO: '光', Elements.WIND: '风', Elements.HAVOC: '暗', Elements.ELECTRIC: '雷'}


class FlowLayout(QLayout):
    """从左到右排, 排满一行换行(角色头像格子用); 隐藏的格子不占位。"""

    def __init__(self, parent=None, spacing=6):
        super().__init__(parent)
        self._items = []
        self.setSpacing(spacing)
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        return size + QSize(margins.left() + margins.right(), margins.top() + margins.bottom())

    def _do_layout(self, rect, test_only):
        margins = self.contentsMargins()
        area = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        x, y, line_height, space = area.x(), area.y(), 0, self.spacing()
        for item in self._items:
            if item.isEmpty():
                continue
            hint = item.sizeHint()
            if x + hint.width() > area.right() + 1 and line_height > 0:
                x, y, line_height = area.x(), y + line_height + space, 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x += hint.width() + space
            line_height = max(line_height, hint.height())
        return y + line_height - rect.y() + margins.bottom()


class _CenteredFlowLayout(KitFlowLayout):
    """同排控件按本行最高控件垂直居中(换行后每行各自居中)。"""

    def _arrange(self, rect: QRect, apply: bool) -> int:
        margins = self.contentsMargins()
        area = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        lines, cur, cur_w, cur_h = [], [], 0, 0
        for item in self._items:
            if item.isEmpty():
                continue
            hint = item.sizeHint()
            need = hint.width() if not cur else cur_w + self._spacing + hint.width()
            if cur and need > area.width():
                lines.append((cur, cur_h))
                cur, cur_w, cur_h = [], 0, 0
            cur.append((item, hint))
            cur_w = hint.width() if len(cur) == 1 else cur_w + self._spacing + hint.width()
            cur_h = max(cur_h, hint.height())
        if cur:
            lines.append((cur, cur_h))
        y = area.y()
        content_h = sum(line_h for _items, line_h in lines) + max(0, len(lines) - 1) * self._spacing
        if apply and area.height() > content_h:
            y += (area.height() - content_h) // 2
        for line_idx, (items, line_h) in enumerate(lines):
            if line_idx > 0:
                y += self._spacing
            if apply:
                x = area.x()
                for item, hint in items:
                    item.setGeometry(QRect(QPoint(x, y + (line_h - hint.height()) // 2), hint))
                    x += hint.width() + self._spacing
            y += line_h
        return content_h + margins.top() + margins.bottom()


# ---------------- 头像 ----------------

_pixmap_cache = {}
_icon_cache = {}
_contrast_cache = {}


def _alpha_composite(fg: QColor, bg: QColor, alpha: float) -> QColor:
    a = max(0.0, min(1.0, float(alpha)))
    inv = 1.0 - a
    return QColor(
        round(fg.red() * a + bg.red() * inv),
        round(fg.green() * a + bg.green() * inv),
        round(fg.blue() * a + bg.blue() * inv),
    )


def _ensure_contrast(fg: QColor, bg: QColor, *, dark: bool, minimum: float = 4.6) -> QColor:
    """调整前景色明度(深色提亮、浅色压暗), 确保与底色对比度 >= minimum。"""
    key = (fg.rgba(), bg.rgba(), bool(dark), float(minimum))
    cached = _contrast_cache.get(key)
    if cached is not None:
        return QColor(cached)
    out = QColor(fg)
    if contrast_ratio(out, bg) < minimum:
        h, s, l, a = out.getHslF()
        h = max(0.0, h)
        step = 0.025 if dark else -0.025
        for _ in range(40):
            l = max(0.0, min(1.0, l + step))
            out = QColor.fromHslF(h, s, l, a)
            if contrast_ratio(out, bg) >= minimum or l in (0.0, 1.0):
                break
    _contrast_cache[key] = out
    return QColor(out)


def _scaled_font(base_font: QFont, delta_pt: float = 0.0, min_pt: float = 7.5, weight=None) -> QFont:
    f = QFont(base_font)
    pt = f.pointSizeF()
    if pt > 0.0:
        f.setPointSizeF(max(min_pt, pt + delta_pt))
    else:
        px = f.pixelSize()
        base_px = px if px > 0 else 12
        f.setPixelSize(max(round(min_pt * 4.0 / 3.0), round(base_px + delta_pt * 4.0 / 3.0)))
    if weight is not None:
        f.setWeight(weight)
    return f


def _plan_pill_palette(pill_role: str, kind: str, dark: bool):
    """返回 (fg, bg, border_or_none), 保证深浅主题下 WCAG AA 对比度 >= 4.5:1。"""
    surface = theme.color('surface')
    if pill_role == 'success':
        base = theme.color('success')
        bg = _alpha_composite(base, surface, 0.16 if dark else 0.12)
        return _ensure_contrast(base, bg, dark=dark, minimum=4.6), bg, None
    if pill_role == 'accent':
        base = theme.accent()
        bg = _alpha_composite(base, surface, 0.18 if dark else 0.12)
        return _ensure_contrast(base, bg, dark=dark, minimum=4.6), bg, None
    if pill_role == 'warning':
        base = theme.color('warning')
        bg = _alpha_composite(base, surface, 0.18 if dark else 0.13)
        return _ensure_contrast(base, bg, dark=dark, minimum=4.6), bg, None
    if dark:
        bg = theme.color('control')
        border = theme.color('border_strong')
    else:
        bg = theme.color('control_hover')
        border = theme.color('border')
    fg_base = theme.color('text_secondary' if kind != 'copied' else 'text_tertiary')
    return _ensure_contrast(fg_base, bg, dark=dark, minimum=4.6), bg, border


def _attach_chevron(button: Button, expanded: bool) -> RotatingChevron:
    chevron = RotatingChevron(expanded=expanded, parent=button, collapsed_angle=0.0, expanded_angle=180.0)
    lay = button.layout()
    if lay is not None:
        lay.insertWidget(1, chevron, 0, Qt.AlignmentFlag.AlignVCenter)
    return chevron


def screen_ratio(widget=None):
    """头像按这个倍率画: 所有屏幕里最大的缩放倍率(拖到别的屏也清楚), 至少 1。"""
    ratio = 1.0
    app = QGuiApplication.instance()
    if app is not None:
        ratio = max(ratio, float(app.devicePixelRatio()))
    if widget is not None:
        ratio = max(ratio, float(widget.devicePixelRatioF()))
    return ratio


def head_pixmap(class_name, size=HEAD_SIZE, ratio=1.0, rover_form=None):
    """size 是逻辑像素: 按 ratio 倍的物理像素从 128x128 原图缩下来并裁圆角, 高缩放屏上清晰锐利。"""
    key = (class_name, size, round(ratio, 3), rover_form)
    cached = _pixmap_cache.get(key)
    if cached is not None:
        return cached
    physical = max(1, round(size * ratio))
    source = QPixmap(str(HEAD_FOLDER / f'{class_name}.png'))
    pixmap = QPixmap(physical, physical)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    path = QPainterPath()
    radius = max(4.0, physical * 0.18)
    path.addRoundedRect(QRectF(0, 0, physical, physical), radius, radius)
    painter.setClipPath(path)
    if source.isNull():
        painter.fillRect(0, 0, physical, physical, Qt.GlobalColor.gray)
    else:
        scaled = source.scaled(physical, physical, Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
        painter.drawPixmap(0, 0, scaled)
    painter.end()
    pixmap.setDevicePixelRatio(ratio)
    if rover_form in ROVER_BADGES:
        _draw_rover_badge(pixmap, size, rover_form)
    _pixmap_cache[key] = pixmap
    return pixmap


def _draw_rover_badge(pixmap, size, form):
    """漂泊者形态: 右下角一个元素色圆点写「光/风/暗/雷」(坐标是逻辑像素, 画在带倍率的图上)。"""
    diameter = max(12.0, size * 0.42)
    rect = QRectF(size - diameter, size - diameter, diameter, diameter).adjusted(0.5, 0.5, -0.5, -0.5)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    badge_bg = QColor(ELEMENT_COLORS[form])
    lum = 0.2126 * badge_bg.redF() + 0.7152 * badge_bg.greenF() + 0.0722 * badge_bg.blueF()
    painter.setPen(QPen(QColor('white'), max(1.0, size / 40)))
    painter.setBrush(badge_bg)
    painter.drawEllipse(rect)
    font = painter.font()
    font.setPixelSize(max(8, round(diameter * 0.6)))
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QColor('#14151A') if lum > 0.48 else QColor('#FFFFFF'))
    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, ROVER_BADGES[form])
    painter.end()


def _row_team(row):
    """配队表这一行上的是谁(空着的 None): 拖动换位置以后核对别的行变没变。"""
    return team_value(row.entry.members, row.entry.rover_form) if isinstance(row, TeamPick) else None


def dimmed(pixmap, opacity=0.3):
    result = QPixmap(pixmap.size())
    result.setDevicePixelRatio(pixmap.devicePixelRatio())
    result.fill(Qt.GlobalColor.transparent)
    painter = QPainter(result)
    painter.setOpacity(opacity)
    painter.drawPixmap(QPointF(0, 0), pixmap)
    painter.end()
    return result


def team_strip(members, rover_form=None, ratio=1.0, size=TEAM_HEAD_SIZE):
    """三个头像按号位排成一条(带倍率的图)。"""
    width = size * 3 + TEAM_HEAD_GAP * 2
    strip = QPixmap(max(1, round(width * ratio)), max(1, round(size * ratio)))
    strip.setDevicePixelRatio(ratio)
    strip.fill(Qt.GlobalColor.transparent)
    painter = QPainter(strip)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    for index, name in enumerate(members):
        head = head_pixmap(name, size, ratio, rover_form if name == ROVER else None)
        painter.drawPixmap(QPointF(index * (size + TEAM_HEAD_GAP), 0), head)
    painter.end()
    return strip


def team_icon(members, rover_form=None, ratio=1.0, size=TEAM_HEAD_SIZE):
    """配队表队伍格、选轴下拉里的图标; 画过的记下来(下拉里一份轴一行, 每次重排都要用)。"""
    key = (tuple(members), rover_form, round(ratio, 3), size)
    cached = _icon_cache.get(key)
    if cached is None:
        cached = _icon_cache[key] = QIcon(team_strip(members, rover_form, ratio, size))
    return cached


def axis_text(entry):
    """一份轴的短名: 标题(太长截断) + 作者 版本; 内置代码写明是内置。"""
    if not entry.runs_custom_code:
        return {KIND_GENERIC: '按定位凑的(内置代码)', KIND_FILL: '凑数(内置代码)'}.get(entry.kind, '内置代码')
    title = entry.title if len(entry.title) <= AXIS_TITLE_CHARS else entry.title[:AXIS_TITLE_CHARS] + '…'
    byline = ' '.join(part for part in (entry.author, entry.version) if part)
    return f'{title}  ({byline})' if byline else title


def kind_text(entry):
    """类别 · 来源; 两个一样时(内置)只写一个。"""
    if entry.kind_label == entry.source_label:
        return entry.kind_label
    return f'{entry.kind_label} · {entry.source_label}'


class ChainPopover(Popover):
    """全局复用的轻量共鸣链选单: 点角色卡的链度角标弹出, 一排 8 个胶囊按钮(`?` / `0~6链`)一键点选。"""
    picked = Signal(object, object)  # (key, chain: int | None)

    def __init__(self, parent):
        super().__init__(parent)
        self._key = None
        self._buttons = {}
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.body = QWidget(self)
        outer.addWidget(self.body)
        layout = QHBoxLayout(self.body)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        for index, label in enumerate(CHAIN_ITEMS):
            chain = None if index == 0 else index - 1
            btn = QToolButton(self.body)
            btn.setObjectName('chainOption')
            btn.setCheckable(True)
            btn.setText(label)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumSize(34, 28)
            btn.clicked.connect(lambda _checked=False, c=chain: self._choose(c))
            layout.addWidget(btn)
            self._buttons[chain] = btn
        self._apply_style()
        theme.changed.connect(self._apply_style)
        self.setFixedSize(self.sizeHint())

    def _apply_style(self):
        self.body.setStyleSheet(_chain_pop_qss())

    def open_for(self, anchor, key, current_chain):
        self._key = key
        for chain, btn in self._buttons.items():
            btn.blockSignals(True)
            btn.setChecked(chain == current_chain)
            btn.blockSignals(False)
        self.popup(anchor, above=False, gap=4)

    def _choose(self, chain):
        key, self._key = self._key, None
        self.close_popover()
        if key is not None:
            self.picked.emit(key, chain)


class CharTile(QFrame):
    """一个角色(或漂泊者的一种形态): 圆角图鉴卡, 点头像切换用不用, 底部胶囊点选共鸣链。"""

    def __init__(self, key, title, tooltip, pixmap, on_owned, on_chain_click, parent=None):
        super().__init__(parent)
        self.key = key
        self._owned = False
        self._chain = None
        self._on_owned = on_owned
        self._on_chain_click = on_chain_click
        self.setObjectName('charTile')
        self.setProperty('owned', False)
        self.setFixedWidth(TILE_WIDTH)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 7, 6, 6)
        layout.setSpacing(4)
        head = QIcon()
        head.addPixmap(pixmap, QIcon.Mode.Normal, QIcon.State.On)
        head.addPixmap(dimmed(pixmap, 0.32), QIcon.Mode.Normal, QIcon.State.Off)
        self.button = QToolButton(self)
        self.button.setObjectName('charHeadBtn')
        self.button.setCheckable(True)
        self.button.setAutoRaise(True)
        self.button.setIcon(head)
        self.button.setIconSize(QSize(HEAD_SIZE, HEAD_SIZE))
        self.button.setFixedSize(HEAD_SIZE + 6, HEAD_SIZE + 6)
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.button.setToolTip(tooltip)
        self._press_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_press_step, owner=self.button)
        self.button.pressed.connect(lambda: self._press_spring.set_target(1.0))
        self.button.released.connect(lambda: self._press_spring.set_target(0.0))
        layout.addWidget(self.button, 0, Qt.AlignmentFlag.AlignHCenter)
        self.name_label = QLabel(title, self)
        self.name_label.setObjectName('charNameLabel')
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.name_label)
        self.chain_button = QToolButton(self)
        self.chain_button.setObjectName('chainBadge')
        self.chain_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chain_button.setFixedHeight(22)
        self.chain_button.setToolTip('共鸣链(命座), 点击快捷选择; ? = 不知道(配队时不排除只提示)')
        layout.addWidget(self.chain_button, 0, Qt.AlignmentFlag.AlignHCenter)
        self.button.toggled.connect(lambda checked: on_owned(key, checked))
        self.chain_button.clicked.connect(lambda: on_chain_click(self.chain_button, self.key, self._chain))

    def _on_press_step(self, value: float):
        side = max(48, round(HEAD_SIZE - 3.2 * float(value)))
        self.button.setIconSize(QSize(side, side))

    def set_state(self, owned, chain):
        self._owned = bool(owned)
        self._chain = chain
        self.button.blockSignals(True)
        self.button.setChecked(self._owned)
        self.button.blockSignals(False)
        self.chain_button.setText('?' if chain is None else f'{chain}链')
        self.chain_button.setEnabled(self._owned)
        self.name_label.setEnabled(self._owned)
        set_style_property(self, 'owned', self._owned)
        set_style_property(self.chain_button, 'unset', self._owned and chain is None)

    def set_highlight(self, highlighted: bool):
        set_style_property(self, 'highlighted', bool(highlighted))


class _PreviewAvatar(QLabel):
    """驾驶舱迷你头像: 支持悬停态与左键点击判定, 跳到抽屉对应角色卡。"""
    clicked = Signal(object)

    def __init__(self, key, pixmap, tooltip, parent=None):
        super().__init__(parent)
        self.key = key
        self._hovered = False
        self._pressed = False
        self._pixmap = pixmap
        self.setFixedSize(26, 26)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setToolTip(tooltip)

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._pressed = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.update()
            event.accept()
            return
        event.ignore()

    def mouseReleaseEvent(self, event):
        if self._pressed and event.button() == Qt.MouseButton.LeftButton:
            self._pressed = False
            self.update()
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit(self.key)
            event.accept()
            return
        event.ignore()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)
        if self._pressed:
            bg = QColor(theme.accent())
            bg.setAlphaF(0.22 if theme.is_dark() else 0.16)
            painter.setBrush(bg)
            painter.setPen(QPen(theme.accent(), 1.3))
            painter.drawRoundedRect(rect, 6.0, 6.0)
        elif self._hovered:
            painter.setBrush(theme.color('control_hover'))
            painter.setPen(QPen(theme.accent(), 1.2))
            painter.drawRoundedRect(rect, 6.0, 6.0)
        if self._pixmap is not None and not self._pixmap.isNull():
            painter.drawPixmap(QPointF(2.0, 2.0), self._pixmap)
        painter.end()


class MemberPicker(QWidget):
    """一行: 标签 + 三个选人下拉(深塔复写的层上期是谁打的)。"""
    changed = Signal()

    def __init__(self, label, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel(label, self)
        self.label.setMinimumWidth(150)
        layout.addWidget(self.label)
        self.combos = []
        for _ in range(3):
            combo = ComboBox(parent=self)
            combo.setIconSize(QSize(MEMBER_ICON_SIZE, MEMBER_ICON_SIZE))
            combo.setMinimumWidth(120)
            combo.setToolTip('上期这几层用的人; 「—」= 没填')
            combo.currentIndexChanged.connect(lambda _index: self.changed.emit())
            layout.addWidget(combo)
            self.combos.append(combo)
        layout.addStretch(1)

    def set_choices(self, choices, slots):
        """choices = [(类名, 显示名, 图标)]; slots = 三个框各选谁(None = 没填; 角色库里没有的当没填)。"""
        for index, combo in enumerate(self.combos):
            combo.blockSignals(True)
            combo.clear()
            combo.addItem('—', None)
            for name, title, item_icon in choices:
                combo.addItem(item_icon, title, name)
            wanted = slots[index] if index < len(slots) else None
            found = combo.findData(wanted) if wanted else -1
            combo.setCurrentIndex(found if found >= 0 else 0)
            combo.blockSignals(False)

    def slots(self):
        """三个框各选了谁, 按位置(没填是 None), 存盘用。"""
        return tuple(combo.currentData() or None for combo in self.combos)


# ---------------- 选轴面板 ----------------

PICK_AUTO = ''  # 「自动」那行的值: 存的时候删掉这格的指定
PICK_PANEL_WIDTH = 780
PICK_LIST_HEIGHT = 420
PICK_LIST_MIN_HEIGHT = 180
PICK_ROW_HEIGHT = 50
PICK_ROW_HEAD = 26  # 面板里每行的小头像
PICK_FILTER_HEAD = 28  # 按角色筛那排头像
PICK_MAX_ROWS = 150  # 筛完还多于这么多行只列前面的(海墟按定位凑的组合上千个)
PICK_KIND_ORDER = (KIND_WHEELCHAIR, KIND_NORMAL, KIND_ADVANCED, KIND_NATIVE, KIND_GENERIC)
VALUE_ROLE = Qt.ItemDataRole.UserRole
DETAIL_ROLE = Qt.ItemDataRole.UserRole + 1
TAG_ROLE = Qt.ItemDataRole.UserRole + 2
GROUP_ROLE = Qt.ItemDataRole.UserRole + 3
AXIS_ROLE = Qt.ItemDataRole.UserRole + 4  # 这行点了顺便钉住的轴(本地配队行)
PICK_QSS = '''
QToolButton#pickHead {{ background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 2px; }}
QToolButton#pickHead:hover {{ background: {hover}; }}
QToolButton#pickHead:checked {{ background: {soft}; border-color: {accent}; }}
QToolButton#pickChip {{ background: {control}; border: 1px solid {border}; border-radius: 12px; padding: 3px 12px; }}
QToolButton#pickChip:hover {{ background: {hover}; }}
QToolButton#pickChip:checked {{ background: {soft}; border-color: {accent}; font-weight: 600; }}
QListWidget#axisPickList {{ background: transparent; border: 0; outline: 0; }}
QListWidget#axisPickList::item {{ border-radius: 8px; }}
QListWidget#axisPickList::item:hover {{ background: {hover}; }}
QListWidget#axisPickList::item:selected {{ background: {strong}; }}
QToolButton#teamSlot {{ background: {control}; border: 1px dashed {border}; border-radius: 10px; padding: 5px; }}
QToolButton#teamSlot[filled="true"] {{ background: {surface}; border: 1px solid {border}; }}
QToolButton#teamSlot:hover {{ background: {hover}; border-color: {accent}; }}
'''
TEAM_PANEL_WIDTH = 720
TEAM_HEAD = 36  # 选人面板里每个人的头像
TEAM_SLOT_HEAD = 44  # 上面三格挑了的人
TEAM_LIST_HEIGHT = 200  # 「现成的队」列表
TEAM_LIST_MIN_HEIGHT = 96
TEAM_MAX_ROWS = 80


@dataclass
class PickChoice:
    """选轴面板里的一份轴。"""
    value: str  # 存进 manual_picks 的轴 id
    title: str  # 第一行: 轴名 (作者 版本)
    detail: str  # 第二行: 队伍、命座、要注意的
    tag: str  # 右上角: 类别 · 本地有没有
    tip: str  # 悬停: 轴的说明
    order: tuple  # 按号位的三个人(画头像)
    rover_form: object
    team: tuple  # 同一支队(漂泊者同一形态)的几份排在一起
    units: frozenset  # 按头像筛用的人, 见 member_unit
    kind: str
    local: bool  # 本地有代码(不用下载)
    search: str  # 搜索用(已转小写)


def member_unit(name, rover_form=None):
    """按头像筛时的一个人: 漂泊者分形态(雷主、风主各算一个), 别人只看类名。"""
    return name, rover_form if name == ROVER else None


def fit_popover(panel, anchor, list_widget, list_height, panel_width, min_height=PICK_LIST_MIN_HEIGHT):
    """面板宽高跟着窗口; 下面放得下放下面, 不然放空间大的那边、列表缩短。返回放不放上面。"""
    window = anchor.window()
    width = min(panel_width, max(360, window.width() - 16))
    panel.setFixedWidth(width)
    panel.setMinimumHeight(0)
    panel.setMaximumHeight(16777215)

    def _measure_total(lh):
        list_widget.setFixedHeight(lh)
        Popover._activate_subtree(panel)
        outer = panel.layout()
        return outer.totalHeightForWidth(width) if outer.hasHeightForWidth() else outer.totalSizeHint().height()

    total = _measure_total(list_height)
    others = max(0, total - list_height)
    top = anchor.mapTo(window, QPoint(0, 0)).y()
    below = window.height() - (top + anchor.height()) - 12
    above_space = top - 12
    if below >= total:
        above = False
        final_list_h = list_height
    elif above_space >= total:
        above = True
        final_list_h = list_height
    else:
        above = above_space > below
        room = max(below, above_space)
        final_list_h = max(min_height, min(list_height, room - others))
    final_total = _measure_total(final_list_h)
    # Allow the list to shrink below final_list_h if a dynamic filter row later grows by a few px,
    # so the footer hint can never overlap the last visible list row.
    list_widget.setMinimumHeight(min(min_height, final_list_h))
    list_widget.setMaximumHeight(final_list_h)
    panel.resize(width, min(final_total, window.height() - 16))
    return above


def list_fit(list_widget, cap):
    """列表的行加起来多高, 最多 cap: 这队只有一两份轴时面板别留一大片空(打开后搜、筛的时候高度不变)。"""
    height = 2 * list_widget.frameWidth()
    for row in range(list_widget.count()):
        height += list_widget.sizeHintForRow(row)
        if height >= cap:
            return cap
    return height


def special_icon(name, ratio=1.0):
    """「自动」「原代码」两行的图标: 和头像条一样宽, 中间一个线条图标。"""
    color_key = theme.color('text_secondary').name()
    key = ('special', name, round(ratio, 3), color_key)
    cached = _icon_cache.get(key)
    if cached is None:
        width, height, glyph = PICK_ROW_HEAD * 3 + TEAM_HEAD_GAP * 2, PICK_ROW_HEAD, 20
        pixmap = QPixmap(max(1, round(width * ratio)), max(1, round(height * ratio)))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.drawPixmap(QPointF((width - glyph) / 2, (height - glyph) / 2),
                           icon(name, 'text_secondary').pixmap(QSize(glyph, glyph), ratio))
        painter.end()
        cached = _icon_cache[key] = QIcon(pixmap)
    return cached


def issue_icon(ratio=1.0):
    """位置格右侧的警告图标（按主题警告色与 dpr 缓存，避免每帧重复栅格化）。"""
    color_key = theme.color('warning').name()
    key = ('issue', round(float(ratio), 3), color_key)
    cached = _icon_cache.get(key)
    if cached is None:
        cached = _icon_cache[key] = QIcon(icon('alert', theme.color('warning'), 2).pixmap(QSize(16, 16), ratio))
    return cached


def _option_pop_qss():
    return '''
QListWidget#optionPickList {
    background: transparent;
    border: 0;
    outline: 0;
}
'''


class _OptionPickDelegate(QStyledItemDelegate):
    """轻量下拉弹出项: 支持分组分隔线、当前勾选标记、键盘聚焦态和简洁文字。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.focused_row = -1

    def paint(self, painter, option, index):
        if index.data(Qt.ItemDataRole.UserRole + 1) == 'sep':
            painter.save()
            pen = QPen(theme.color('separator'), 1.0)
            painter.setPen(pen)
            y = option.rect.center().y() + 0.5
            painter.drawLine(QPointF(option.rect.left() + 8, y), QPointF(option.rect.right() - 8, y))
            painter.restore()
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = option.rect.adjusted(2, 1, -2, -1)
        is_current = bool(index.data(Qt.ItemDataRole.UserRole + 2))
        is_focused = (index.row() == self.focused_row)
        is_hover = bool(option.state & QStyle.StateFlag.State_MouseOver)
        if is_current:
            bg = QColor(theme.accent())
            bg.setAlphaF(0.16 if theme.is_dark() else 0.12)
            painter.setPen(QPen(theme.accent(), 1.2) if is_focused else Qt.PenStyle.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5) if is_focused else rect, 7, 7)
        elif is_focused or is_hover:
            painter.setPen(QPen(theme.accent(), 1.2) if is_focused else Qt.PenStyle.NoPen)
            painter.setBrush(theme.color('control_hover'))
            painter.drawRoundedRect(QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5) if is_focused else rect, 7, 7)
        text = index.data(Qt.ItemDataRole.DisplayRole) or ''
        font = QFont(option.font)
        font.setWeight(QFont.Weight.DemiBold if is_current else QFont.Weight.Normal)
        painter.setFont(font)
        painter.setPen(theme.color('text'))
        text_rect = rect.adjusted(10, 0, -26 if is_current else -10, 0)
        elided = QFontMetrics(font).elidedText(text, Qt.TextElideMode.ElideRight, max(0, text_rect.width()))
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)
        if is_current:
            chk = icon('check', theme.accent()).pixmap(QSize(14, 14), painter.device().devicePixelRatioF() or 1.0)
            painter.drawPixmap(QPointF(rect.right() - 20, rect.center().y() - 7), chk)
        painter.restore()

    def sizeHint(self, option, index):
        if index.data(Qt.ItemDataRole.UserRole + 1) == 'sep':
            return QSize(180, 9)
        return QSize(220, 32)


class OptionPopover(Popover):
    """替代单元格内 ComboBox 的轻量锚定选择器(矩阵增幅 / 海墟信物共用, 零常驻子控件)。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._callback = None
        self.setFixedWidth(280)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.body = QWidget(self)
        outer.addWidget(self.body)
        layout = QVBoxLayout(self.body)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        self.title_label = Label('', role='caption')
        self.title_label.setContentsMargins(8, 2, 8, 0)
        layout.addWidget(self.title_label)
        self.list = QListWidget(self.body)
        self.list.setObjectName('optionPickList')
        self._delegate = _OptionPickDelegate(self.list)
        self.list.setItemDelegate(self._delegate)
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list.setMouseTracking(True)
        self.list.itemClicked.connect(self._choose)
        self.list.installEventFilter(self)
        layout.addWidget(self.list, 1)
        self._apply_style()
        theme.changed.connect(self._apply_style)

    def _apply_style(self):
        self.body.setStyleSheet(_option_pop_qss())

    def _selectable_rows(self):
        return [
            row for row in range(self.list.count())
            if self.list.item(row).data(Qt.ItemDataRole.UserRole + 1) != 'sep'
            and bool(self.list.item(row).flags() & Qt.ItemFlag.ItemIsEnabled)
        ]

    def _set_focused_row(self, row: int, *, scroll: bool = True):
        old_row = self._delegate.focused_row
        self._delegate.focused_row = row
        if 0 <= row < self.list.count():
            self.list.setCurrentRow(row)
        vp = self.list.viewport()
        for r in (old_row, row):
            if 0 <= r < self.list.count():
                rect = self.list.visualRect(self.list.model().index(r, 0))
                if rect.isValid():
                    vp.update(rect)
        if scroll and 0 <= row < self.list.count():
            self.list.scrollToItem(self.list.item(row), QAbstractItemView.ScrollHint.EnsureVisible)

    def _move_focus(self, step: int):
        rows = self._selectable_rows()
        if not rows:
            return
        cur = self._delegate.focused_row
        if cur in rows:
            idx = max(0, min(len(rows) - 1, rows.index(cur) + step))
            target = rows[idx]
        else:
            target = rows[0] if step >= 0 else rows[-1]
        self._set_focused_row(target, scroll=True)

    def _jump_focus(self, first: bool):
        rows = self._selectable_rows()
        if rows:
            self._set_focused_row(rows[0] if first else rows[-1], scroll=True)

    def focused_row(self) -> int:
        return self._delegate.focused_row

    def open_for(self, anchor, title, entries, current_value, on_pick, width=280):
        """entries: iterable of ('sep',) or (label, value, tooltip)."""
        self._callback = on_pick
        self.title_label.setText(title)
        self.title_label.setVisible(bool(title))
        self.list.clear()
        self._delegate.focused_row = -1
        current_row = -1
        first_row = -1
        for entry in entries:
            if entry == ('sep',):
                row_item = QListWidgetItem('')
                row_item.setData(Qt.ItemDataRole.UserRole + 1, 'sep')
                row_item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.list.addItem(row_item)
                continue
            label, value, tip = entry
            row_idx = self.list.count()
            if first_row < 0:
                first_row = row_idx
            is_cur = (value == current_value)
            if is_cur and current_row < 0:
                current_row = row_idx
            row_item = QListWidgetItem(label)
            row_item.setData(Qt.ItemDataRole.UserRole, value)
            row_item.setData(Qt.ItemDataRole.UserRole + 2, is_cur)
            if tip:
                row_item.setToolTip(tip)
            self.list.addItem(row_item)
        total_h = list_fit(self.list, 320)
        above = fit_popover(self, anchor, self.list, total_h, width, min_height=40)
        self.popup(anchor, above=above, gap=4)
        target_row = current_row if current_row >= 0 else first_row
        if target_row >= 0:
            self._set_focused_row(target_row, scroll=False)
            self.list.scrollToItem(self.list.item(target_row), QAbstractItemView.ScrollHint.PositionAtCenter)
        self.list.setFocus()

    def _choose(self, item):
        if item is None or item.data(Qt.ItemDataRole.UserRole + 1) == 'sep':
            return
        cb, self._callback = self._callback, None
        value = item.data(Qt.ItemDataRole.UserRole)
        self.close_popover()
        if cb is not None:
            cb(value)

    def eventFilter(self, watched, event):
        if self.isVisible() and not self._closing and event.type() == QEvent.Type.KeyPress:
            in_self = watched is self or watched is self.list or watched is self.list.viewport() or (
                isinstance(watched, QWidget) and self.isAncestorOf(watched)
            )
            if in_self:
                key = event.key()
                if key == Qt.Key.Key_Down:
                    self._move_focus(1)
                    return True
                if key == Qt.Key.Key_Up:
                    self._move_focus(-1)
                    return True
                if key == Qt.Key.Key_Home:
                    self._jump_focus(True)
                    return True
                if key == Qt.Key.Key_End:
                    self._jump_focus(False)
                    return True
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
                    row = self._delegate.focused_row
                    item = self.list.item(row) if 0 <= row < self.list.count() else self.list.currentItem()
                    self._choose(item)
                    return True
                if key == Qt.Key.Key_Escape:
                    self.dismiss()
                    return True
        return super().eventFilter(watched, event)


def _plan_sub_rects(col, rect, data):
    """计算配队清单内各可交互热区(供 Delegate 绘制与鼠标命中检测共用)。"""
    if col == TEAM_COLUMN and data and data.get('kind') != 'copied':
        top = rect.top() + 5
        team_h = 26
        gap = 2
        mid = top + team_h + gap
        return {
            'team': QRect(rect.left() + 4, top, max(0, rect.width() - 8), team_h),
            'axis': QRect(rect.left() + 4, mid, max(0, rect.width() - 8), max(22, rect.bottom() - mid - 4)),
        }
    if col == BUFF_COLUMN and data and data.get('kind') == 'team' and data.get('has_buff'):
        cy = rect.center().y()
        return {'buff': QRect(rect.left() + 4, cy - 15, max(0, rect.width() - 8), 30)}
    return {}


class PlanRowDelegate(QStyledItemDelegate):
    """方案 A: 4 列两行合并无框清单(零 setCellWidget、轻量悬停微过渡、即时按压反馈、语义胶囊状态)。"""

    def __init__(self, table):
        super().__init__(table)
        self._table = table
        self.hover = (None, None)     # (row, zone)
        self.pressed = (None, None)   # (row, zone)
        self.active_row = -1          # 正在自动运行的那一行
        self.focused_row = -1         # 键盘聚焦行
        self.flash_row = -1           # 快捷跳转短暂高亮行
        self.flash_alpha = 0.0
        self.flash_tone = 'accent'
        self._prev_hover = (None, None)
        self._prev_start_alpha = 0.0
        self._progress = 1.0
        self._fm_cache = {}
        self._spring = Spring(
            1.0, SPRING_MICRO,
            on_update=self._on_motion,
            on_rest=self._on_motion_rest,
            owner=table,
        )

    def set_active_row(self, row: int):
        row = row if isinstance(row, int) and row >= 0 else -1
        if row == self.active_row:
            return
        old = self.active_row
        self.active_row = row
        self._update_row(old)
        self._update_row(row)

    def set_focused_row(self, row: int):
        row = row if isinstance(row, int) and row >= 0 else -1
        if row == self.focused_row:
            return
        old = self.focused_row
        self.focused_row = row
        self._update_row(old)
        self._update_row(row)

    def set_flash(self, row: int, alpha: float, tone: str = 'accent'):
        row = row if isinstance(row, int) and row >= 0 else -1
        alpha = max(0.0, min(1.0, float(alpha)))
        old = self.flash_row
        self.flash_row = row
        self.flash_alpha = alpha
        self.flash_tone = tone
        if old != row:
            self._update_row(old)
        self._update_row(row)

    def _metrics(self, font: QFont, dpr: float) -> QFontMetrics:
        key = (font.key(), round(float(dpr), 2))
        fm = self._fm_cache.get(key)
        if fm is None:
            if len(self._fm_cache) > 64:
                self._fm_cache.clear()
            fm = self._fm_cache[key] = QFontMetrics(font)
        return fm

    def _update_row(self, row):
        if row is None or not 0 <= row < self._table.rowCount():
            return
        idx = self._table.model().index(row, 0)
        r = self._table.visualRect(idx)
        if r.isValid():
            vp = self._table.viewport()
            vp.update(QRect(0, r.top(), vp.width(), r.height()))

    def _on_motion(self, value: float):
        self._progress = max(0.0, min(1.0, float(value)))
        self._update_row(self._prev_hover[0])
        if self.hover[0] != self._prev_hover[0]:
            self._update_row(self.hover[0])

    def _on_motion_rest(self):
        old_row = self._prev_hover[0]
        self._progress = 1.0
        self._prev_hover = (None, None)
        self._prev_start_alpha = 0.0
        if old_row is not None and old_row != self.hover[0]:
            self._update_row(old_row)

    def _zone_hover_alpha(self, row, zone) -> float:
        if self.hover == (row, zone):
            return self._progress
        if self._prev_hover == (row, zone):
            return self._prev_start_alpha * (1.0 - self._progress)
        return 0.0

    def set_hover(self, new_hover):
        if new_hover == self.hover:
            return
        prev = self.hover
        self.hover = new_hover
        if should_skip_motion(self._table) or not self._table.isVisible():
            self._spring.stop()
            self._prev_hover = (None, None)
            self._prev_start_alpha = 0.0
            self._progress = 1.0
            self._update_row(prev[0])
            if new_hover[0] != prev[0]:
                self._update_row(new_hover[0])
            return
        self._prev_hover = prev
        self._prev_start_alpha = self._progress if prev != (None, None) else 0.0
        self._progress = 0.0
        self._spring.snap(0.0, notify=False)
        self._spring.set_target(1.0)

    def reset_interaction(self):
        self._spring.stop()
        self.hover = (None, None)
        self.pressed = (None, None)
        self._prev_hover = (None, None)
        self._prev_start_alpha = 0.0
        self._progress = 1.0

    @staticmethod
    def _draw_chevron(painter, x, cy, color):
        pen = QPen(color, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.save()
        painter.setPen(pen)
        painter.drawLine(QPointF(x - 3.0, cy - 1.5), QPointF(x, cy + 1.5))
        painter.drawLine(QPointF(x, cy + 1.5), QPointF(x + 3.0, cy - 1.5))
        painter.restore()

    def _draw_ghost_bg(self, painter, rect, hover_alpha: float, pressed: bool):
        if not pressed and hover_alpha <= 0.01:
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if pressed:
            bg = QColor(theme.accent())
            bg.setAlphaF(0.14 if theme.is_dark() else 0.10)
            border = QColor(theme.accent())
            border.setAlphaF(0.32 if theme.is_dark() else 0.24)
        else:
            bg = QColor(theme.color('control_hover'))
            bg.setAlphaF(bg.alphaF() * hover_alpha)
            border = QColor(theme.color('border_strong'))
            border.setAlphaF(border.alphaF() * hover_alpha)
        painter.setBrush(bg)
        painter.setPen(QPen(border, 1.0))
        painter.drawRoundedRect(QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5), 7.0, 7.0)
        painter.restore()

    def paint(self, painter, option, index):
        row = index.row()
        col = index.column()
        table = self._table
        head_item = table.item(row, 0)
        data = head_item.data(PLAN_ROW_DATA_ROLE) if head_item is not None else None
        if not data:
            return
        rect = option.rect
        dark = theme.is_dark()
        dpr = max(1.0, float(painter.device().devicePixelRatioF() or 1.0))
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        is_active = (row == self.active_row)
        is_focused = (row == self.focused_row and table.hasFocus())
        flash_a = self.flash_alpha if row == self.flash_row else 0.0
        if is_active:
            abg = QColor(theme.accent())
            abg.setAlphaF(0.09 if dark else 0.065)
            painter.fillRect(rect, abg)
        if flash_a > 0.01:
            fbase = theme.color('warning') if self.flash_tone == 'warning' else theme.accent()
            fbg = QColor(fbase)
            fbg.setAlphaF((0.18 if dark else 0.13) * flash_a)
            painter.fillRect(rect, fbg)
        if is_focused:
            fpen = QColor(theme.accent())
            fpen.setAlphaF(0.45 if dark else 0.50)
            painter.setPen(QPen(fpen, 1.0))
            painter.drawLine(QPointF(rect.left(), rect.top() + 0.5), QPointF(rect.right(), rect.top() + 0.5))
            painter.drawLine(QPointF(rect.left(), rect.bottom() - 0.5), QPointF(rect.right(), rect.bottom() - 0.5))
            if col == 0:
                painter.drawLine(QPointF(rect.left() + 0.5, rect.top() + 0.5), QPointF(rect.left() + 0.5, rect.bottom() - 0.5))
            if col == STATUS_COLUMN:
                painter.drawLine(QPointF(rect.right() - 0.5, rect.top() + 0.5), QPointF(rect.right() - 0.5, rect.bottom() - 0.5))

        # 发丝底线(最后一行不画, 保持底部干净)
        if not data.get('is_last', False):
            painter.setPen(QPen(theme.color('separator'), 1.0))
            painter.drawLine(QPointF(rect.left(), rect.bottom() + 0.5), QPointF(rect.right(), rect.bottom() + 0.5))

        kind = data['kind']
        has_issue = bool(data.get('has_issue'))
        base_font = option.font

        # 运行中高亮优先级高于异常警告细条; 异常图标仍在文字右侧保留
        if col == 0 and is_active:
            bar_color = QColor(theme.accent())
            bar_color.setAlphaF(0.92 if dark else 0.86)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bar_color)
            painter.drawRoundedRect(
                QRectF(rect.left() + 1.0, rect.top() + 5.0, 3.0, max(0.0, rect.height() - 10.0)),
                1.5, 1.5,
            )
        elif col == 0 and has_issue:
            bar_color = QColor(theme.color('warning'))
            bar_color.setAlphaF(0.84 if dark else 0.78)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bar_color)
            painter.drawRoundedRect(
                QRectF(rect.left() + 1.0, rect.top() + 6.0, 3.0, max(0.0, rect.height() - 12.0)),
                1.5, 1.5,
            )

        if col == 0:
            draggable = bool(data.get('draggable', False))
            if draggable:
                paint_grip(painter, rect, hot=(self.hover[0] == row))
            slot_text = data['slot_text']
            sub_tag = data.get('slot_tag', '')
            slot_font = _scaled_font(
                base_font, 0.0, 9.0,
                QFont.Weight.Medium if kind != 'copied' else QFont.Weight.Normal,
            )
            painter.setFont(slot_font)
            painter.setPen(theme.color('text_tertiary') if kind == 'copied' else theme.color('text'))
            fm = self._metrics(slot_font, dpr)
            text_left = rect.left() + (GRIP_WIDTH + 2 if draggable else 10)
            avail_w = max(0, rect.right() - text_left - (26 if has_issue else 8))
            slot_box = QRect(text_left, rect.top() + 5, avail_w, 26) if sub_tag else QRect(text_left, rect.top(), avail_w, rect.height())
            painter.drawText(slot_box,
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                             fm.elidedText(slot_text, Qt.TextElideMode.ElideRight, avail_w))
            if has_issue:
                warn_px = issue_icon(dpr).pixmap(QSize(14, 14), dpr)
                painter.drawPixmap(QPointF(rect.right() - 20, slot_box.center().y() - 6.5), warn_px)
            if sub_tag:
                tag_font = _scaled_font(base_font, -1.5, 7.5, QFont.Weight.Medium)
                tfm = self._metrics(tag_font, dpr)
                surface = theme.color('surface')
                tag_base = theme.accent() if data.get('slot_tag_role') == 'accent' else theme.color('text_tertiary')
                tag_color = _ensure_contrast(tag_base, surface, dark=dark, minimum=4.6)
                tag_avail = max(0, rect.right() - text_left - 8)
                painter.setFont(tag_font)
                painter.setPen(tag_color)
                painter.drawText(QRect(text_left, rect.top() + 33, tag_avail, max(22, rect.bottom() - rect.top() - 37)),
                                 Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                                 tfm.elidedText(sub_tag, Qt.TextElideMode.ElideRight, tag_avail))

        elif col == TEAM_COLUMN:
            if kind == 'copied':
                x = rect.left() + 10
                members = data.get('members')
                if members:
                    pix = team_icon(members, None, dpr, PLAN_TEAM_HEAD).pixmap(
                        QSize(PLAN_TEAM_HEAD * 3 + PLAN_TEAM_GAP * 2, PLAN_TEAM_HEAD), dpr
                    )
                    painter.drawPixmap(QPointF(x, rect.center().y() - PLAN_TEAM_HEAD / 2.0), pix)
                    x += PLAN_TEAM_HEAD * 3 + PLAN_TEAM_GAP * 2 + 8
                cf = _scaled_font(base_font, -0.5, 8.5)
                painter.setFont(cf)
                painter.setPen(theme.color('text_tertiary'))
                cfm = self._metrics(cf, dpr)
                label = data.get('team_text', '') + '  ·  复写（不用打）'
                avail_w = max(0, rect.right() - x - 10)
                painter.drawText(QRect(x, rect.top(), avail_w, rect.height()),
                                 Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                                 cfm.elidedText(label, Qt.TextElideMode.ElideRight, avail_w))
            else:
                zones = _plan_sub_rects(col, rect, data)
                tr, ar = zones['team'], zones['axis']
                t_hover = self._zone_hover_alpha(row, 'team')
                t_press = self.pressed == (row, 'team')
                a_hover = self._zone_hover_alpha(row, 'axis')
                a_press = self.pressed == (row, 'axis')
                self._draw_ghost_bg(painter, tr, t_hover, t_press)
                self._draw_ghost_bg(painter, ar, a_hover, a_press)

                # 第一行: 头像组 + 队名 + 悬停箭头
                tx = tr.left() + 6
                if kind == 'team':
                    pix = team_icon(data['order'], data['rover_form'], dpr, PLAN_TEAM_HEAD).pixmap(
                        QSize(PLAN_TEAM_HEAD * 3 + PLAN_TEAM_GAP * 2, PLAN_TEAM_HEAD), dpr
                    )
                    painter.drawPixmap(QPointF(tx, tr.center().y() - PLAN_TEAM_HEAD / 2.0), pix)
                    tx += PLAN_TEAM_HEAD * 3 + PLAN_TEAM_GAP * 2 + 8
                tf = _scaled_font(
                    base_font, 0.0, 9.0,
                    QFont.Weight.DemiBold if kind == 'team' else QFont.Weight.Normal,
                )
                painter.setFont(tf)
                painter.setPen(theme.color('text') if kind == 'team' else theme.color('text_secondary'))
                tfm = self._metrics(tf, dpr)
                t_avail = max(0, tr.right() - tx - 20)
                painter.drawText(QRect(tx, tr.top(), t_avail, tr.height()),
                                 Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                                 tfm.elidedText(data['team_text'], Qt.TextElideMode.ElideRight, t_avail))
                t_act = 1.0 if t_press else t_hover
                chev_col = lerp_color(theme.color('text_tertiary'), theme.color('text_secondary'), t_act)
                chev_col.setAlphaF(0.45 + 0.55 * t_act)
                self._draw_chevron(painter, tr.right() - 10, tr.center().y() + 0.5, chev_col)

                # 第二行: 用哪份轴 + 悬停箭头
                ax = ar.left() + 6
                af = _scaled_font(base_font, -1.0, 8.0)
                painter.setFont(af)
                a_act = 1.0 if a_press else a_hover
                painter.setPen(lerp_color(theme.color('text_secondary'), theme.color('text'), a_act))
                afm = self._metrics(af, dpr)
                a_avail = max(0, ar.right() - ax - 20)
                painter.drawText(QRect(ax, ar.top(), a_avail, ar.height()),
                                 Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                                 afm.elidedText(data['axis_text'], Qt.TextElideMode.ElideRight, a_avail))
                a_chev = lerp_color(theme.color('text_tertiary'), theme.color('text_secondary'), a_act)
                a_chev.setAlphaF(0.40 + 0.60 * a_act)
                self._draw_chevron(painter, ar.right() - 10, ar.center().y() + 0.5, a_chev)

        elif col == BUFF_COLUMN:
            zones = _plan_sub_rects(col, rect, data)
            br = zones.get('buff')
            if br is None:
                painter.restore()
                return
            enabled = bool(data.get('buff_enabled', True))
            b_hover = self._zone_hover_alpha(row, 'buff') if enabled else 0.0
            b_press = enabled and self.pressed == (row, 'buff')
            self._draw_ghost_bg(painter, br, b_hover, b_press)
            bf = _scaled_font(base_font, -0.8, 8.0)
            painter.setFont(bf)
            if not enabled:
                painter.setPen(theme.color('text_disabled'))
            elif data.get('buff_is_default'):
                painter.setPen(theme.color('text_secondary'))
            else:
                painter.setPen(theme.color('text'))
            bfm = self._metrics(bf, dpr)
            text_left = br.left() + 8
            buff_members = data.get('buff_members')
            if buff_members:
                aw = AID_HEAD * 3 + PLAN_TEAM_GAP * 2
                apix = team_icon(buff_members, None, dpr, AID_HEAD).pixmap(QSize(aw, AID_HEAD), dpr)
                painter.drawPixmap(QPointF(text_left, br.center().y() - AID_HEAD / 2.0), apix)
                text_left += aw + 6
            avail_w = max(0, br.right() - text_left - 18)
            painter.drawText(QRect(text_left, br.top(), avail_w, br.height()),
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                             bfm.elidedText(data.get('buff_text', ''), Qt.TextElideMode.ElideRight, avail_w))
            if enabled:
                b_act = 1.0 if b_press else b_hover
                cc = lerp_color(theme.color('text_tertiary'), theme.color('text_secondary'), b_act)
                cc.setAlphaF(0.45 + 0.55 * b_act)
                self._draw_chevron(painter, br.right() - 10, br.center().y() + 0.5, cc)

        elif col == STATUS_COLUMN:
            pill_text = data.get('pill_text', '')
            pill_role = data.get('pill_role', 'muted')
            sub_note = data.get('sub_note', '')
            pf = _scaled_font(
                base_font, -1.2, 7.5,
                QFont.Weight.DemiBold if pill_role in ('accent', 'success', 'warning') else QFont.Weight.Medium,
            )
            pfm = self._metrics(pf, dpr)
            fg, bg, pill_border = _plan_pill_palette(pill_role, kind, dark)
            pill_w = min(max(44, pfm.horizontalAdvance(pill_text) + 16), max(44, rect.width() - 16))
            pill_h = 21
            pill_x = rect.right() - 10 - pill_w
            pill_y = (rect.top() + 5 + (26 - pill_h) // 2) if sub_note else (rect.top() + (rect.height() - pill_h) // 2)
            pill_rect = QRectF(pill_x, pill_y, pill_w, pill_h)
            painter.setBrush(bg)
            if pill_border is not None:
                painter.setPen(QPen(pill_border, 1.0))
                painter.drawRoundedRect(pill_rect.adjusted(0.5, 0.5, -0.5, -0.5), pill_h / 2.0, pill_h / 2.0)
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(pill_rect, pill_h / 2.0, pill_h / 2.0)
            painter.setFont(pf)
            painter.setPen(fg)
            painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter,
                             pfm.elidedText(pill_text, Qt.TextElideMode.ElideRight, int(pill_w - 10)))
            if sub_note:
                sf = _scaled_font(base_font, -1.5, 7.5)
                sfm = self._metrics(sf, dpr)
                note_base = theme.color('warning') if has_issue else theme.color('text_tertiary')
                painter.setFont(sf)
                painter.setPen(_ensure_contrast(note_base, theme.color('surface'), dark=dark, minimum=4.6))
                note_rect = QRect(rect.left() + 4, rect.top() + 33, max(0, rect.width() - 14),
                                  max(22, rect.bottom() - rect.top() - 37))
                painter.drawText(note_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                                 sfm.elidedText(sub_note, Qt.TextElideMode.ElideRight, note_rect.width()))

        painter.restore()

    def sizeHint(self, option, index):
        row = index.row()
        item = self._table.item(row, 0)
        data = item.data(PLAN_ROW_DATA_ROLE) if item is not None else None
        h = COPIED_ROW_HEIGHT if (data and data.get('kind') == 'copied') else PLAN_ROW_HEIGHT
        return QSize(super().sizeHint(option, index).width(), h)


class PickDelegate(QStyledItemDelegate):
    """选轴面板的一行: 左边按号位三个头像; 右边两行字(轴名; 队伍、命座), 右上角类别和本地有没有。
    同一支队的第一行上面画一条分隔线。背景(悬停、选中)照 QSS 画。"""

    def sizeHint(self, option, index):
        return QSize(max(option.rect.width(), 200), PICK_ROW_HEIGHT)

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        widget = opt.widget
        style = widget.style() if widget is not None else QApplication.style()
        title = opt.text
        item_icon = index.data(Qt.ItemDataRole.DecorationRole)  # 别拿 opt.icon: 下面清掉它时会一起变空
        item_icon = item_icon if isinstance(item_icon, QIcon) else QIcon()
        opt.text, opt.icon = '', QIcon()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)
        rect = opt.rect.adjusted(10, 0, -10, 0)
        painter.save()
        if index.data(GROUP_ROLE):
            painter.setPen(QPen(theme.color('border'), 1))
            painter.drawLine(rect.left() + 4, opt.rect.top(), rect.right() - 4, opt.rect.top())
        icon_width = PICK_ROW_HEAD * 3 + TEAM_HEAD_GAP * 2
        if not item_icon.isNull():
            top = rect.top() + (rect.height() - PICK_ROW_HEAD) // 2
            item_icon.paint(painter, QRect(rect.left(), top, icon_width, PICK_ROW_HEAD),
                            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        enabled = bool(opt.state & QStyle.StateFlag.State_Enabled) and bool(index.flags() & Qt.ItemFlag.ItemIsEnabled)
        main_color = theme.color('text' if enabled else 'text_tertiary')
        minor_color = theme.color('text_secondary' if enabled else 'text_tertiary')
        small = QFont(opt.font)
        small.setPixelSize(11)
        small_metrics, metrics = QFontMetrics(small), QFontMetrics(opt.font)
        tag = index.data(TAG_ROLE) or ''
        detail = index.data(DETAIL_ROLE) or ''
        x = rect.left() + (icon_width + 12 if not item_icon.isNull() else 0)
        tag_pad = 14
        tag_width = small_metrics.horizontalAdvance(tag) + tag_pad if tag else 0
        gap_to_tag = 8 if tag else 0
        if detail:
            title_rect = QRect(x, rect.top() + 6, rect.right() - x - tag_width - gap_to_tag, 20)
        else:
            title_rect = QRect(x, rect.top(), rect.right() - x - tag_width - gap_to_tag, rect.height())
        align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        painter.setFont(opt.font)
        painter.setPen(main_color)
        painter.drawText(title_rect, align, metrics.elidedText(title, Qt.TextElideMode.ElideRight, title_rect.width()))
        if tag:
            pill_rect = QRectF(rect.right() - tag_width, title_rect.top() + 1, tag_width, 18)
            dark = theme.is_dark()
            if '本地' in tag or '存档' in tag:
                pill_fg, pill_bg, pill_border = _plan_pill_palette('success', 'team', dark)
            elif '需下载' in tag:
                pill_fg, pill_bg, pill_border = _plan_pill_palette('accent', 'team', dark)
            else:
                pill_fg, pill_bg, pill_border = _plan_pill_palette('muted', 'team', dark)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(pill_bg)
            if pill_border is not None:
                painter.setPen(QPen(pill_border, 1.0))
                painter.drawRoundedRect(pill_rect.adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(pill_rect, 6, 6)
            painter.setFont(small)
            painter.setPen(pill_fg)
            painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, tag)
        painter.setFont(small)
        painter.setPen(minor_color)
        if detail:
            detail_rect = QRect(x, rect.top() + 27, rect.right() - x, 18)
            painter.drawText(detail_rect, align,
                             small_metrics.elidedText(detail, Qt.TextElideMode.ElideRight, detail_rect.width()))
        painter.restore()


class AxisPicker(Popover):
    """「用哪份轴」点开的面板: 配队表里列这一格这队的几份轴; 搜轴名、作者(空格隔开几个词都要有), 按类别、本地有没有筛;
    列的轴不止一支队时(测试、以后别处用)还能点头像只看带这些人的队, 同一支队的几份排在一起。
    最上面两行固定: 「自动」= 这队分最高的那份(海墟上半默认是内置代码); 「原代码」= 这队不用轴、内置角色逻辑打。"""
    chosen = Signal(object, str)  # (位置键, 存的值: '' 自动 / NATIVE_PICK / 轴 id)

    def __init__(self, parent):
        super().__init__(parent)
        self.key = None
        self.choices = []
        self.current = PICK_AUTO
        self.specials = []
        self.head_buttons = {}
        self.kind_chips = {}
        self.local_chip = None
        self.ratio = 1.0
        self.setFixedWidth(PICK_PANEL_WIDTH)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.body = QWidget(self)  # 面板自己的样式挂在这层: 换主题时 Popover 重设的是外层
        outer.addWidget(self.body)
        layout = QVBoxLayout(self.body)
        layout.setContentsMargins(14, 12, 14, 10)
        layout.setSpacing(8)
        header = QHBoxLayout()
        self.title_label = Label('', role='strong')
        header.addWidget(self.title_label)
        header.addStretch(1)
        self.count_label = Label('', role='caption')
        header.addWidget(self.count_label)
        layout.addLayout(header)
        self.search = QLineEdit(self.body)
        self.search.setPlaceholderText('搜角色、轴名、作者(空格隔开多个词)')
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icon('search', 'text_tertiary'), QLineEdit.ActionPosition.LeadingPosition)
        self.search.textChanged.connect(self._refill)
        self.search.installEventFilter(self)
        layout.addWidget(self.search)
        self.heads_box = QWidget(self.body)
        self.heads_layout = FlowLayout(self.heads_box, spacing=2)
        layout.addWidget(self.heads_box)
        self.chips_box = QWidget(self.body)
        self.chips_layout = QHBoxLayout(self.chips_box)
        self.chips_layout.setContentsMargins(0, 0, 0, 0)
        self.chips_layout.setSpacing(6)
        layout.addWidget(self.chips_box)
        self.list = QListWidget(self.body)
        self.list.setObjectName('axisPickList')
        self.list.setItemDelegate(PickDelegate(self.list))
        self.list.setUniformItemSizes(True)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list.setMouseTracking(True)
        self.list.setFixedHeight(PICK_LIST_HEIGHT)
        self.list.itemClicked.connect(self._choose)
        self.list.itemActivated.connect(self._choose)
        layout.addWidget(self.list, 1)
        layout.addWidget(Label('↑↓ 挑 · Enter 选中 · Esc 关闭 · 悬停看轴的说明', role='caption'))
        self._apply_style()
        theme.changed.connect(self._apply_style)

    def open_for(self, anchor, key, slot_label, choices, current, auto_detail, native_detail=None, ratio=1.0):
        """在 anchor 下面(放不下就上面)打开。current = 这格现在存的值; native_detail 为 None 时不列「原代码」。"""
        self.key = key
        self.choices = list(choices)
        self.current = current or PICK_AUTO
        self.ratio = ratio
        self.title_label.setText(f'{slot_label} 用哪份轴')
        self.specials = [(PICK_AUTO, '自动', auto_detail, 'reset')]
        if native_detail is not None:
            self.specials.append((NATIVE_PICK, '原代码(不用轴)', native_detail, 'code'))
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self._build_filters()
        self._refill()
        above = fit_popover(self, anchor, self.list, list_fit(self.list, PICK_LIST_HEIGHT), PICK_PANEL_WIDTH)
        self.popup(anchor, above=above, gap=4)
        self.search.setFocus()

    def choose_value(self, value):
        """选值为 value 的那行(和点它一样); 列表里没有返回 False。"""
        for row in range(self.list.count()):
            item = self.list.item(row)
            if item.data(VALUE_ROLE) == value:
                return self._choose(item)
        return False

    def visible_values(self):
        """现在列出来的值(按显示顺序, 不含提示行)。"""
        values = (self.list.item(row).data(VALUE_ROLE) for row in range(self.list.count()))
        return [value for value in values if value is not None]

    # ---- 内部 ----

    def _apply_style(self):
        self.body.setStyleSheet(_pick_qss())

    def _clear_layout(self, layout):
        while (item := layout.takeAt(0)) is not None:
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def _build_filters(self):
        self._clear_layout(self.heads_layout)
        self.head_buttons = {}
        counts = Counter(unit for choice in self.choices for unit in choice.units)
        for unit, count in sorted(counts.items(), key=lambda item: (-item[1], member_zh(*item[0]))):
            name, form = unit
            button = QToolButton(self.heads_box)
            button.setObjectName('pickHead')
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setIcon(QIcon(head_pixmap(name, PICK_FILTER_HEAD, self.ratio, form)))
            button.setIconSize(QSize(PICK_FILTER_HEAD, PICK_FILTER_HEAD))
            button.setToolTip(f'{member_zh(name, form)} · {count} 份: 点一下只看带{member_zh(name, form)}的')
            button.toggled.connect(self._refill)
            self.heads_layout.addWidget(button)
            button.show()
            self.head_buttons[unit] = button
        teams = {choice.team for choice in self.choices}
        self.heads_box.setVisible(len(teams) > 1 and len(self.head_buttons) > 1)  # 只有一支队时点头像没用
        self._clear_layout(self.chips_layout)
        self.kind_chips, self.local_chip = {}, None
        kinds = Counter(choice.kind for choice in self.choices)
        chips = []
        if len(kinds) > 1:
            for kind in PICK_KIND_ORDER:
                if kinds[kind]:
                    self.kind_chips[kind] = self._chip(f'{KIND_LABELS.get(kind, kind)} {kinds[kind]}')
                    chips.append(self.kind_chips[kind])
        local = sum(1 for choice in self.choices if choice.local)
        if 0 < local < len(self.choices):
            self.local_chip = self._chip(f'本地有 {local}')
            self.local_chip.setToolTip('只看本地已经有代码的(不用下载)')
            chips.append(self.local_chip)
        for chip in chips:
            self.chips_layout.addWidget(chip)
            chip.show()
        self.chips_layout.addStretch(1)
        self.chips_box.setVisible(bool(chips))

    def _chip(self, text):
        chip = QToolButton(self.chips_box)
        chip.setObjectName('pickChip')
        chip.setText(text)
        chip.setCheckable(True)
        chip.setCursor(Qt.CursorShape.PointingHandCursor)
        chip.toggled.connect(self._refill)
        return chip

    @staticmethod
    def _matches(choice, tokens, heads, kinds, local_only):
        if heads and not heads <= choice.units:
            return False
        if kinds and choice.kind not in kinds:
            return False
        if local_only and not choice.local:
            return False
        return all(token in choice.search for token in tokens)

    def _refill(self, *_args):
        tokens = self.search.text().casefold().split()
        heads = {unit for unit, button in self.head_buttons.items() if button.isChecked()}
        kinds = {kind for kind, chip in self.kind_chips.items() if chip.isChecked()}
        local_only = self.local_chip is not None and self.local_chip.isChecked()
        filtering = bool(tokens or heads or kinds or local_only)
        matched = [choice for choice in self.choices if self._matches(choice, tokens, heads, kinds, local_only)]
        self.list.clear()
        for value, title, detail, icon_name in self.specials:
            item = QListWidgetItem(special_icon(icon_name, self.ratio), title)
            item.setData(VALUE_ROLE, value)
            item.setData(DETAIL_ROLE, detail)
            item.setToolTip(detail)
            self.list.addItem(item)
        previous = None
        for number, choice in enumerate(matched[:PICK_MAX_ROWS]):
            item = QListWidgetItem(team_icon(choice.order, choice.rover_form, self.ratio, PICK_ROW_HEAD), choice.title)
            item.setData(VALUE_ROLE, choice.value)
            item.setData(DETAIL_ROLE, choice.detail)
            item.setData(TAG_ROLE, choice.tag)
            item.setData(GROUP_ROLE, number == 0 or choice.team != previous)
            item.setToolTip(choice.tip)
            self.list.addItem(item)
            previous = choice.team
        hidden = len(matched) - PICK_MAX_ROWS
        if hidden > 0:
            self._add_note(f'还有 {hidden} 个没列出来: 点上面的头像或打字缩小范围')
        elif not matched:
            self._add_note('没有对得上的: 换个词, 或少点几个头像' if filtering else '这个位置没有能用的轴')
        self.count_label.setText(f'{len(matched)} / {len(self.choices)} 份' if filtering
                                 else f'共 {len(self.choices)} 份')
        reachable = {unit for choice in matched for unit in choice.units}
        for unit, button in self.head_buttons.items():
            button.setEnabled(button.isChecked() or unit in reachable)
        # 筛的时候先选中第一个对得上的(直接 Enter 就是它), 不筛的时候选中现在用的
        target = len(self.specials) if filtering and matched else None
        if target is None:
            target = next((row for row in range(self.list.count())
                           if self.list.item(row).data(VALUE_ROLE) == self.current), None)
        if target is not None:
            self.list.setCurrentRow(target)
            self.list.scrollToItem(self.list.item(target), QAbstractItemView.ScrollHint.EnsureVisible)

    def _add_note(self, text):
        item = QListWidgetItem(text)
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        self.list.addItem(item)

    def _move(self, step):
        rows = [row for row in range(self.list.count())
                if self.list.item(row).flags() & Qt.ItemFlag.ItemIsSelectable]
        if not rows:
            return
        current = self.list.currentRow()
        if current in rows:
            target = rows[max(0, min(len(rows) - 1, rows.index(current) + step))]
        else:
            target = rows[0] if step > 0 else rows[-1]
        self.list.setCurrentRow(target)
        self.list.scrollToItem(self.list.item(target))

    def _choose(self, item):
        if item is None or self.key is None or not item.flags() & Qt.ItemFlag.ItemIsSelectable:
            return False
        value = item.data(VALUE_ROLE)
        if value is None:
            return False
        key, self.key = self.key, None  # 单击和双击会各来一次, 只认第一次
        self.close_popover()
        self.chosen.emit(key, value)
        return True

    def eventFilter(self, watched, event):
        if watched is self.search and event.type() == QEvent.Type.KeyPress:
            steps = {Qt.Key.Key_Down: 1, Qt.Key.Key_Up: -1, Qt.Key.Key_PageDown: 8, Qt.Key.Key_PageUp: -8}
            if event.key() in steps:
                self._move(steps[event.key()])
                return True
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._choose(self.list.currentItem())
                return True
        return super().eventFilter(watched, event)


@dataclass
class TeamChoice:
    """选人面板下面「现成的队」的一行: 一支有轴的队(或内置标准队), 点一下整队换上。"""
    value: str  # planner.team_value
    order: tuple  # 按号位的三个人(画头像)
    rover_form: object
    units: frozenset  # member_unit
    title: str  # 队伍 + 命座
    detail: str  # 分最高的那份轴, 一共几份
    tag: str  # 类别
    tip: str
    axis: str = ''  # 本地配队行: 点了这行顺便把这格钉到这份本地代码上


class TeamPicker(Popover):
    """「队伍」那格点开的面板: 点头像挑三个人(再点一下拿掉, 点上面挑好的也是拿掉), 挑满三个点「确定」;
    下面列带着已经挑的人的现成的队(有轴的、内置标准队, 分高的在前), 点一行整队换上。
    搜名字按 Enter 加搜到的第一个。同一批位置里别的格子用了的人头像淡一点、悬停写在哪队(照样能挑, 重人会标在提示里)。
    「交回自动」清掉这格挑的人和指定的轴; 矩阵的格子还有「删掉这队」。"""
    chosen = Signal(object, str, str)  # (位置键, 存的值: '' 交回自动 / planner.team_value, 要钉住的轴或 '')
    removed = Signal(object)  # (位置键): 矩阵删掉这一队

    def __init__(self, parent):
        super().__init__(parent)
        self.key = None
        self.units = []  # 能挑的人 [(类名, 漂泊者形态)]
        self.selected = []  # 挑了的, 最多三个
        self.teams = []  # [TeamChoice]
        self.used_by = {}  # {类名: 被谁占了, 如「奇点扩张 第 3 队在用」}
        self.unit_tip = None
        self.tiles = {}
        self.ratio = 1.0
        self.setFixedWidth(TEAM_PANEL_WIDTH)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.body = QWidget(self)  # 面板自己的样式挂在这层(同选轴面板)
        outer.addWidget(self.body)
        layout = QVBoxLayout(self.body)
        layout.setContentsMargins(14, 12, 14, 10)
        layout.setSpacing(8)
        self.title_label = Label('', role='strong')
        layout.addWidget(self.title_label)
        top = QHBoxLayout()
        top.setSpacing(8)
        self.slot_buttons = []
        for index in range(3):
            button = QToolButton(self.body)
            button.setObjectName('teamSlot')
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setIconSize(QSize(TEAM_SLOT_HEAD, TEAM_SLOT_HEAD))
            button.setFixedWidth(TEAM_SLOT_HEAD + 40)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, index=index: self._remove(index))
            top.addWidget(button)
            self.slot_buttons.append(button)
        top.addStretch(1)
        self.delete_button = Button('删掉这队', icon='trash')
        self.delete_button.setToolTip('后面的队往前挪一格')
        self.delete_button.clicked.connect(self._remove_team)
        top.addWidget(self.delete_button)
        self.reset_button = Button('交回自动', icon='reset')
        self.reset_button.setToolTip('这格不自己挑了, 按自动排(连指定的轴一起清掉)')
        self.reset_button.clicked.connect(lambda: self._emit(''))
        top.addWidget(self.reset_button)
        self.confirm_button = Button('确定', icon='check', variant='primary')
        self.confirm_button.clicked.connect(self._confirm)
        top.addWidget(self.confirm_button)
        layout.addLayout(top)
        self.search = QLineEdit(self.body)
        self.search.setPlaceholderText('搜角色')
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icon('search', 'text_tertiary'), QLineEdit.ActionPosition.LeadingPosition)
        self.search.textChanged.connect(self._filter_tiles)
        self.search.installEventFilter(self)
        layout.addWidget(self.search)
        self.heads_box = QWidget(self.body)
        self.heads_layout = FlowLayout(self.heads_box, spacing=2)
        layout.addWidget(self.heads_box)
        self.list_label = Label('', role='caption')
        layout.addWidget(self.list_label)
        self.list = QListWidget(self.body)
        self.list.setObjectName('axisPickList')
        self.list.setItemDelegate(PickDelegate(self.list))
        self.list.setUniformItemSizes(True)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list.setMouseTracking(True)
        self.list.setFixedHeight(TEAM_LIST_HEIGHT)
        self.list.itemClicked.connect(self._choose_team)
        self.list.itemActivated.connect(self._choose_team)
        layout.addWidget(self.list, 1)
        layout.addWidget(Label('点头像加人、再点拿掉 · 搜名字按 Enter 加 · Esc 关闭', role='caption'))
        self._apply_style()
        theme.changed.connect(self._apply_style)

    def _apply_style(self):
        self.body.setStyleSheet(_pick_qss())

    def open_for(self, anchor, key, slot_label, units, current, teams, used_by=None, unit_tip=None,
                 can_reset=False, can_delete=False, ratio=1.0):
        """在 anchor 下面(放不下就上面)打开。current = 这格现在的三个人(先选上, 改一两个人方便);
        can_reset: 这格挑过人或指定过轴(才有「交回自动」); can_delete: 矩阵的格子、这个子模式不止一队(才有「删掉这队」)。"""
        self.key = key
        self.units = list(units)
        self.selected = [unit for unit in current if unit in self.units][:3]
        self.teams = list(teams)
        self.used_by = dict(used_by or {})
        self.unit_tip = unit_tip
        self.ratio = ratio
        self.title_label.setText(f'{slot_label} 用谁')
        self.reset_button.setVisible(bool(can_reset))
        self.delete_button.setVisible(bool(can_delete))
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self._build_tiles()
        self._sync()
        above = fit_popover(self, anchor, self.list, TEAM_LIST_HEIGHT, TEAM_PANEL_WIDTH, TEAM_LIST_MIN_HEIGHT)
        self.popup(anchor, above=above, gap=4)
        self.search.setFocus()

    def toggle(self, unit):
        """点了一个人的头像: 挑了的拿掉, 没挑的加进来(挑满三个、或已经有漂泊者时加不进)。"""
        if unit in self.selected:
            self.selected.remove(unit)
        elif self._addable(unit):
            self.selected.append(unit)
        self._sync()

    def visible_teams(self):
        """「现成的队」现在列出来的(按显示顺序, 不含提示行)。"""
        values = (self.list.item(row).data(VALUE_ROLE) for row in range(self.list.count()))
        return [value for value in values if value is not None]

    def choose_team(self, value):
        """点「现成的队」里值为 value 的那行; 列表里没有返回 False。"""
        for row in range(self.list.count()):
            item = self.list.item(row)
            if item.data(VALUE_ROLE) == value:
                return self._choose_team(item)
        return False

    # ---- 内部 ----

    def _addable(self, unit):
        if len(self.selected) >= 3:
            return False
        return unit[0] != ROVER or all(name != ROVER for name, _form in self.selected)  # 漂泊者只能上一个形态

    def _build_tiles(self):
        while (item := self.heads_layout.takeAt(0)) is not None:
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        self.tiles = {}
        small = QFont(self.font())
        small.setPixelSize(12)
        for unit in self.units:
            name, form = unit
            pixmap = head_pixmap(name, TEAM_HEAD, self.ratio, form)
            where = self.used_by.get(name)
            button = QToolButton(self.heads_box)
            button.setObjectName('pickHead')
            button.setCheckable(True)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFont(small)
            button.setIcon(QIcon(dimmed(pixmap, 0.4) if where else pixmap))
            button.setIconSize(QSize(TEAM_HEAD, TEAM_HEAD))
            button.setText(member_zh(name, form))
            tip = self.unit_tip(unit) if self.unit_tip is not None else member_zh(name, form)
            button.setToolTip(tip + (f'\n{where}' if where else ''))
            button.clicked.connect(lambda _checked=False, unit=unit: self.toggle(unit))
            self.heads_layout.addWidget(button)
            button.show()
            self.tiles[unit] = button

    def _sync(self):
        """头像勾没勾、能不能点, 上面三格, 「确定」, 下面的现成的队: 都照 self.selected 摆。"""
        for unit, button in self.tiles.items():
            chosen = unit in self.selected
            button.setChecked(chosen)
            button.setEnabled(chosen or self._addable(unit))
        for index, button in enumerate(self.slot_buttons):
            filled = index < len(self.selected)
            set_style_property(button, 'filled', filled)
            if filled:
                name, form = self.selected[index]
                button.setIcon(QIcon(head_pixmap(name, TEAM_SLOT_HEAD, self.ratio, form)))
                button.setText(member_zh(name, form))
                button.setToolTip('点一下拿掉')
            else:
                button.setIcon(icon('users', 'text_tertiary'))
                button.setText(f'{index + 1}号位')
                button.setToolTip('在下面点头像加人')
        self.confirm_button.setEnabled(len(self.selected) == 3)
        self._refill()

    def _refill(self):
        """没挑满: 只列带着挑了的人的队; 挑满三个(刚打开时是这格现在的三个人): 全列出来, 和这三个人重合多的在前,
        整队换或换一两个人都不用先点掉。"""
        chosen = set(self.selected)
        full = len(chosen) == 3
        if full:
            matched = sorted(self.teams, key=lambda team: -len(chosen & team.units))  # 同样多的照分数
        else:
            matched = [team for team in self.teams if chosen <= team.units]
        self.list.clear()
        exact = next((team for team in matched if team.units == chosen), None) if full else None
        if full and exact is None:
            self._note('这三个人没有现成的轴, 点「确定」用内置代码打')
        for team in matched[:TEAM_MAX_ROWS]:
            item = QListWidgetItem(team_icon(team.order, team.rover_form, self.ratio, PICK_ROW_HEAD), team.title)
            item.setData(VALUE_ROLE, team.value)
            item.setData(DETAIL_ROLE, team.detail)
            item.setData(TAG_ROLE, team.tag)
            if team.axis:
                item.setData(AXIS_ROLE, team.axis)
            item.setToolTip(team.tip)
            self.list.addItem(item)
            if team is exact:
                self.list.setCurrentItem(item)  # 挑的这三个人就是这队: 标出来
        if not matched and not full:
            self._note('没有带这几个人的现成的队' if chosen else '没有现成的队, 点头像挑三个人')
        self.list_label.setText(f'现成的队 {len(matched)}')

    def _note(self, text):
        note = QListWidgetItem(text)
        note.setFlags(Qt.ItemFlag.NoItemFlags)
        self.list.addItem(note)

    def _filter_tiles(self, text):
        tokens = text.casefold().split()
        for (name, form), button in self.tiles.items():
            words = ' '.join([member_zh(name, form), zh_name(name), name] + list(short_names(name))).casefold()
            button.setHidden(not all(token in words for token in tokens))
        self.heads_layout.invalidate()

    def _remove(self, index):
        if index < len(self.selected):
            self.selected.pop(index)
            self._sync()

    def _confirm(self):
        if len(self.selected) != 3:
            return False
        form = next((form for name, form in self.selected if name == ROVER), None)
        return self._emit(team_value([name for name, _form in self.selected], form))

    def _choose_team(self, item):
        if item is None or not item.flags() & Qt.ItemFlag.ItemIsSelectable:
            return False
        value = item.data(VALUE_ROLE)
        return bool(value) and self._emit(value, item.data(AXIS_ROLE) or '')

    def _emit(self, value, axis=''):
        key, self.key = self.key, None  # 单击和双击会各来一次, 只认第一次
        if key is None:
            return False
        self.close_popover()
        self.chosen.emit(key, value, axis)
        return True

    def _remove_team(self):
        key, self.key = self.key, None
        if key is None:
            return False
        self.close_popover()
        self.removed.emit(key)
        return True

    def eventFilter(self, watched, event):
        if watched is self.search and event.type() == QEvent.Type.KeyPress \
                and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            found = [unit for unit, button in self.tiles.items()
                     if not button.isHidden() and unit not in self.selected and self._addable(unit)]
            if self.search.text().strip() and found:
                self.toggle(found[0])
                self.search.clear()
            else:
                self._confirm()
            return True
        return super().eventFilter(watched, event)


def _pick_qss():
    accent = theme.accent()
    tokens = theme.tokens()
    return PICK_QSS.format(hover=tokens['control_hover'], control=tokens['control'],
                           surface=tokens['surface'], border=tokens['border_strong'],
                           accent=accent.name(), soft=rgba(accent, 0.16), strong=rgba(accent, 0.30))


def _chain_pop_qss():
    accent = theme.accent()
    tokens = theme.tokens()
    return f'''
QToolButton#chainOption {{
    background: {tokens['control']}; border: 1px solid {tokens['border']};
    border-radius: 7px; padding: 2px 6px; font-size: 12px; color: {tokens['text']};
}}
QToolButton#chainOption:hover {{ background: {tokens['control_hover']}; border-color: {tokens['border_strong']}; }}
QToolButton#chainOption:checked {{
    background: {rgba(accent, 0.22)}; border-color: {accent.name()}; color: {tokens['text']}; font-weight: 600;
}}
'''


MODE_AMBIENT_COLORS = {
    MODE_TOWER: '#5B7CFA',   # 星轨幽蓝
    MODE_MATRIX: '#F5A524',  # 奇点琥珀
    MODE_WASTES: '#2DD4BF',  # 冥海青碧
}


class _HeroCockpitCard(QFrame):
    """Mode-aware glass cockpit card with spring-interpolated ambient top wash and specular rim."""

    def __init__(self, mode: str = MODE_TOWER, parent=None):
        super().__init__(parent)
        self.setObjectName('heroCard')
        self._mode = mode
        initial = QColor(MODE_AMBIENT_COLORS.get(mode, '#5B7CFA'))
        self._from_color = QColor(initial)
        self._to_color = QColor(initial)
        self._current_color = QColor(initial)
        self._spring = Spring(1.0, SPRING_GENTLE, on_update=self._on_blend, owner=self)
        theme.changed.connect(self.update)

    def set_mode(self, mode: str, *, animate: bool = True) -> None:
        target = QColor(MODE_AMBIENT_COLORS.get(mode, '#5B7CFA'))
        if mode == self._mode and target == self._to_color:
            return
        self._mode = mode
        self._from_color = QColor(self._current_color)
        self._to_color = target
        if not animate or not self.isVisible():
            self._spring.stop()
            self._current_color = QColor(target)
            self.update()
            return
        self._spring.snap(0.0, notify=False)
        self._spring.set_target(1.0)

    def _on_blend(self, value: float) -> None:
        self._current_color = lerp_color(self._from_color, self._to_color, max(0.0, min(1.0, float(value))))
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        dark = theme.is_dark()
        glow = QColor(self._current_color)
        glow.setAlpha(30 if dark else 20)
        paint_glass_surface(
            painter,
            QRectF(self.rect()),
            14.0,
            theme.color('surface'),
            theme.color('border'),
            specular_alpha=0.14 if dark else 0.9,
            top_sheen=0.022 if dark else 0.0,
            accent_glow=glow,
        )


def _endgame_qss():
    accent = theme.accent()
    tokens = theme.tokens()
    dark = theme.is_dark()
    adv_bg_alpha = 0.14 if dark else 0.10
    adv_bg_eff = _alpha_composite(accent, theme.color('surface'), adv_bg_alpha)
    adv_fg = _ensure_contrast(accent, adv_bg_eff, dark=dark, minimum=4.6).name()
    warn = theme.color('warning')
    warn_bg_alpha = 0.16 if dark else 0.12
    warn_bg_eff = _alpha_composite(warn, theme.color('surface'), warn_bg_alpha)
    warn_fg = _ensure_contrast(warn, warn_bg_eff, dark=dark, minimum=4.6).name()
    return f'''
QFrame#heroCard {{
    background: transparent;
    border: 0;
}}
QFrame#heroStatusBox {{
    background: {tokens['surface_alt']};
    border: 1px solid {tokens['border']};
    border-radius: 8px;
}}
QLabel#advBadge {{
    background: {rgba(accent, adv_bg_alpha)};
    border: 1px solid {rgba(accent, 0.35 if dark else 0.28)};
    border-radius: 9px;
    padding: 1px 7px;
    font-size: 11px;
    font-weight: 600;
    color: {adv_fg};
}}
QToolButton#heroJumpChip {{
    background: {rgba(accent, adv_bg_alpha)};
    border: 1px solid {rgba(accent, 0.35 if dark else 0.28)};
    border-radius: 10px;
    padding: 0 8px;
    font-size: 11px;
    font-weight: 600;
    color: {adv_fg};
}}
QToolButton#heroJumpChip:hover {{
    background: {rgba(accent, adv_bg_alpha + 0.08)};
    border-color: {accent.name()};
}}
QToolButton#heroJumpChip[tone="warning"] {{
    background: {rgba(warn, warn_bg_alpha)};
    border-color: {rgba(warn, 0.42 if dark else 0.34)};
    color: {warn_fg};
}}
QToolButton#heroJumpChip[tone="warning"]:hover {{
    background: {rgba(warn, warn_bg_alpha + 0.08)};
    border-color: {warn.name()};
}}
QFrame#charTile {{
    background: {tokens['surface_alt']};
    border: 1px solid {tokens['border']};
    border-radius: 10px;
}}
QFrame#charTile:hover {{
    border-color: {tokens['border_strong']};
    background: {tokens['control_hover']};
}}
QFrame#charTile[owned="true"] {{
    background: {rgba(accent, 0.08 if theme.is_dark() else 0.06)};
    border-color: {rgba(accent, 0.45)};
}}
QFrame#charTile[owned="true"]:hover {{
    background: {rgba(accent, 0.14 if theme.is_dark() else 0.10)};
    border-color: {accent.name()};
}}
QFrame#charTile[highlighted="true"] {{
    background: {rgba(accent, 0.22 if theme.is_dark() else 0.15)};
    border: 2px solid {accent.name()};
}}
QToolButton#charHeadBtn {{
    background: transparent; border: 0; border-radius: 10px; padding: 2px;
}}
QLabel#charNameLabel {{
    font-size: 12px; font-weight: 500;
}}
QToolButton#chainBadge {{
    background: {tokens['control']};
    border: 1px solid {tokens['border']};
    border-radius: 10px;
    padding: 0 8px;
    font-size: 11px;
    color: {tokens['text_secondary']};
}}
QToolButton#chainBadge:hover:enabled {{
    background: {tokens['control_hover']};
    border-color: {accent.name()};
    color: {tokens['text']};
}}
QToolButton#chainBadge[unset="true"] {{
    color: {tokens['warning']};
    border-color: {rgba(QColor(tokens['warning']), 0.45)};
}}
QToolButton#chainBadge:disabled {{
    background: transparent;
    border-color: transparent;
    color: {tokens['text_disabled']};
}}
QToolButton#levelChip {{
    background: {tokens['control']};
    border: 1px solid {tokens['border_strong']};
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 500;
    color: {tokens['text_secondary']};
}}
QToolButton#levelChip:hover {{
    background: {tokens['control_hover']};
    color: {tokens['text']};
}}
QToolButton#levelChip:checked {{
    background: {rgba(accent, 0.18)};
    border-color: {rgba(accent, 0.65)};
    color: {tokens['text']};
    font-weight: 600;
}}
QFrame#softInset {{
    background: {tokens['surface_alt']};
    border: 0;
    border-radius: 10px;
}}
QTableWidget#planTable {{
    background: transparent;
    border: 0;
    gridline-color: transparent;
    outline: 0;
}}
QTableWidget#planTable QHeaderView::section {{
    background: transparent;
    border: 0;
    border-bottom: 1px solid {tokens['separator']};
    padding: 6px 10px;
    font-size: 11px;
    font-weight: 600;
    color: {tokens['text_tertiary']};
}}
QTableWidget#planTable::item {{
    padding: 0;
    border: 0;
    background: transparent;
}}
QFrame#rosterDrawer {{
    background: {tokens['surface']};
    border: 1px solid {tokens['border']};
    border-radius: 12px;
}}
QWidget#rosterPreview {{
    background: transparent;
}}
'''


class EndgameTab(CustomTab):
    # 后台线程干完活, 把(回调, 结果, 异常)交回界面线程
    background_done = Signal(object, object, object)

    def __init__(self):
        super().__init__()
        self.background_done.connect(lambda done, result, error: done(result, error))
        # 类内自托管懒壳: __init__ 仅保留轻量状态与占位容器, 重型 UI 推迟到 _ensure_ui_built()
        self.options = Config('EndgameTab', dict(OPTIONS_DEFAULT))
        self.book = None
        self.catalog = None
        self.catalog_stamp = None  # 建目录时工坊索引缓存的修改时间; 别的页更新了缓存, 回到这页时重读
        self.catalog_loading = False
        self.busy = False
        self.plan = None
        self.tiles = {}
        self._tile_search = {}
        self.copy_pickers = {}
        self._roster_collapsed = bool(self.options.get('roster_collapsed', True))
        self.wastes_cache = None
        self.tower_cache = None
        self._tower_active = False
        self._wastes_active = False
        self._last_task_info = {}
        self._last_plan_table_h = None
        self._pending_excluded = ()
        self._last_excluded_sig = None
        self._hero_summary_full = '正在读轴目录…'
        self._jump_kind = None
        self._adv_badges = {}
        self.suggested = {}
        self._axis_groups = (None, {})
        self._team_rows = (None, [])
        self._local_entries = (None, [])
        self._buff_titles = {}
        self._plan_rows_data = []
        self._plan_row_items = []
        self._row_host = None
        self._tiles_built = False
        self._highlighted_tile_key = None
        self._tile_highlight_seq = 0
        self._flash_row = -1
        self._flash_step = 0
        self._flash_tone = 'accent'
        self._copy_pickers_box = None
        self._copy_pickers_layout = None
        self._ui_built = False
        self._ui_building = False
        self._ui_build_count = 0
        self._pending_mode = None
        self._pending_roster_scroll_key = None
        self.save_timer = None
        self.tower_timer = None
        self._flash_timer = None
        self.setProperty('cache_snapshot', True)
        self.setProperty('snapshot_dirty', True)
        self._lazy_placeholder = QWidget(self.view)
        self.add_widget(self._lazy_placeholder)

    def _ensure_book(self):
        if self.book is None:
            self.book = load_book()  # 用谁、命座三个本共用
        return self.book

    def _ensure_ui_built(self):
        if self._ui_built or self._ui_building:
            return
        self._ui_building = True
        self._ui_build_count += 1
        try:
            self._ensure_book()
            if self._lazy_placeholder is not None:
                self.removeWidget(self._lazy_placeholder)
                self._lazy_placeholder.hide()
                self._lazy_placeholder.setParent(None)
                self._lazy_placeholder.deleteLater()
                self._lazy_placeholder = None

            self.save_timer = QTimer(self)
            self.save_timer.setSingleShot(True)
            self.save_timer.setInterval(300)
            self.save_timer.timeout.connect(self._save_and_replan)
            self.tower_timer = QTimer(self)
            self.tower_timer.setInterval(2000)
            self.tower_timer.timeout.connect(self._refresh_tower_state)
            self.tower_timer.timeout.connect(self._refresh_matrix_state)
            self.tower_timer.timeout.connect(self._refresh_wastes_state)
            self._flash_timer = QTimer(self)
            self._flash_timer.setInterval(32)
            self._flash_timer.timeout.connect(self._tick_plan_flash)

            self._mode_overlay = _RegionCrossfadeOverlay(self.viewport(), duration_ms=260)
            self.chain_popover = ChainPopover(self)
            self.chain_popover.picked.connect(self._on_chain)
            self.axis_picker = AxisPicker(self)
            self.axis_picker.chosen.connect(self._on_pick_chosen)
            self.team_picker = TeamPicker(self)
            self.team_picker.chosen.connect(self._on_team_chosen)
            self.team_picker.removed.connect(self._on_team_removed)
            self.buff_picker = OptionPopover(self)

            # 方案 A: 一体式紧凑驾驶舱(分段模式切换 + 摘要 + 用人折叠抽屉 + 唯一开始按钮)
            self.hero_section = QWidget()
            hero_sec_layout = QVBoxLayout(self.hero_section)
            hero_sec_layout.setContentsMargins(0, 0, 0, 0)
            hero_sec_layout.setSpacing(0)
            self.mode_tabs = TabStrip('pill')
            for mode in MODES:
                self.mode_tabs.add_tab(mode, MODE_TABS[mode])
            stored_mode = self._pending_mode if self._pending_mode in MODES else self.options.get('mode', MODE_TOWER)
            self._pending_mode = None
            self.mode_tabs.set_current(stored_mode if stored_mode in MODES else MODE_TOWER)
            self._build_roster_card()
            self.hero_card = self._build_hero_card()
            hero_sec_layout.addWidget(self.hero_card)
            self.roster_wrap = QWidget()
            rw_layout = QVBoxLayout(self.roster_wrap)
            rw_layout.setContentsMargins(0, 10, 0, 0)
            rw_layout.setSpacing(0)
            rw_layout.addWidget(self.roster_frame)
            self.roster_pane = CollapsiblePane(self.roster_wrap, expanded=not self._roster_collapsed, use_snapshot=True)
            self.roster_pane.settled.connect(self._on_roster_pane_settled)
            hero_sec_layout.addWidget(self.roster_pane)
            self.add_widget(self.hero_section)

            self.plan_card = self.add_card('推荐配队', self._build_plan_card())
            self.tower_card = self.add_card('自动深塔设置', self._build_tower_run_card())
            self.matrix_card = self.add_card('自动矩阵设置', self._build_matrix_run_card())
            self.wastes_card = self.add_card('自动海墟设置', self._build_wastes_run_card())
            self._apply_local_qss()
            theme.changed.connect(self._on_theme_changed)
            self._sync_mode_options()
            self._apply_roster_collapse(save=False)
            self._refresh_roster_view()
            self._update_mode_view()
            self.mode_tabs.current_changed.connect(self._on_mode_changed)
            self._ui_built = True
        finally:
            self._ui_building = False

    def _on_theme_changed(self):
        if not self._ui_built:
            return
        self._apply_local_qss()
        self._refresh_plan_colors()

    def _refresh_plan_colors(self):
        table = getattr(self, 'plan_table', None)
        if table is not None:
            table.viewport().update()
        if hasattr(self, 'hero_summary'):
            self.hero_summary.update()

    def _apply_local_qss(self):
        self.view.setStyleSheet(_endgame_qss())

    def _build_hero_card(self):
        card = _HeroCockpitCard(self._current_mode())
        outer = QVBoxLayout(card)
        outer.setContentsMargins(18, 14, 18, 14)
        outer.setSpacing(10)

        top = QHBoxLayout()
        top.setSpacing(12)
        top.addWidget(self.mode_tabs, 0, Qt.AlignmentFlag.AlignVCenter)
        self.hero_title = Label('', role='caption')
        self.hero_title.setContentsMargins(4, 1, 0, 1)
        top.addWidget(self.hero_title, 0, Qt.AlignmentFlag.AlignVCenter)
        top.addStretch(1)
        top.addWidget(self.roster_toggle_button, 0, Qt.AlignmentFlag.AlignVCenter)
        self.hero_download_button = Button('', icon='download', variant='tonal', size='small')
        self.hero_download_button.setToolTip('把下面配队要用、本地还没有的工坊轴下到存档库')
        self.hero_download_button.clicked.connect(self._download_needed)
        self.hero_download_button.setVisible(False)
        top.addWidget(self.hero_download_button, 0, Qt.AlignmentFlag.AlignVCenter)
        self.hero_run_button = Button('开始自动深塔', icon='play', variant='primary')
        self.hero_run_button.setFixedHeight(34)
        self.hero_run_button.clicked.connect(self._on_hero_run)
        top.addWidget(self.hero_run_button, 0, Qt.AlignmentFlag.AlignVCenter)
        outer.addLayout(top)

        sub = QHBoxLayout()
        sub.setSpacing(10)
        self.hero_summary = Label(self._hero_summary_full, role='secondary', word_wrap=False, tabular=True)
        # Pad vertical metrics so CJK descenders never clip at 1.5x DPI; keep single-line height stable on mode fades.
        sp = self.hero_summary.sizePolicy()
        sp.setHorizontalPolicy(sp.Policy.Ignored)
        self.hero_summary.setSizePolicy(sp)
        self.hero_summary.setMinimumWidth(0)
        self.hero_summary.setContentsMargins(2, 1, 0, 3)
        self.hero_summary.setFixedHeight(self.hero_summary.fontMetrics().height() + 6)
        self.hero_summary.installEventFilter(self)
        sub.addWidget(self.hero_summary, 1, Qt.AlignmentFlag.AlignVCenter)
        self.hero_jump_button = QToolButton(card)
        self.hero_jump_button.setObjectName('heroJumpChip')
        self.hero_jump_button.setFixedHeight(22)
        self.hero_jump_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hero_jump_button.setVisible(False)
        self.hero_jump_button.clicked.connect(lambda: self._jump_to_plan_row('auto'))
        sub.addWidget(self.hero_jump_button, 0, Qt.AlignmentFlag.AlignVCenter)
        sub.addWidget(self.roster_preview, 0, Qt.AlignmentFlag.AlignVCenter)
        outer.addLayout(sub)

        self.hero_status_box = QFrame()
        self.hero_status_box.setObjectName('heroStatusBox')
        status_row = QHBoxLayout(self.hero_status_box)
        status_row.setContentsMargins(12, 7, 12, 7)
        status_row.setSpacing(8)
        self.hero_dot = StatusDot('neutral')
        status_row.addWidget(self.hero_dot, 0, Qt.AlignmentFlag.AlignTop)
        self.hero_status = Label('', role='caption', word_wrap=True)
        status_row.addWidget(self.hero_status, 1)
        self.hero_status_box.setVisible(False)
        outer.addWidget(self.hero_status_box)
        return card

    def _on_hero_run(self):
        mode = self._current_mode()
        if mode == MODE_TOWER:
            self._toggle_tower()
        elif mode == MODE_MATRIX:
            self._toggle_matrix()
        else:
            self._toggle_wastes()

    @property
    def name(self):
        return '自动打本'

    @property
    def icon(self):
        return icon('gamepad')

    # ---------------- 用人(用谁、几链, 三个本共用) ----------------

    def _build_roster_card(self):
        self.roster_summary = Label('', role='chip')
        self.roster_toggle_button = Button('用人', variant='subtle', size='small')
        self.roster_chevron = _attach_chevron(self.roster_toggle_button, not self._roster_collapsed)
        self.roster_toggle_button.setToolTip('展开或收起角色库与共鸣链（深塔、矩阵、海墟共用）')
        self.roster_toggle_button.clicked.connect(self._toggle_roster_collapsed)

        # 收起时嵌入驾驶舱副行的迷你头像条(单个头像可点击定位到抽屉对应卡片)
        self.roster_preview = QWidget()
        self.roster_preview.setObjectName('rosterPreview')
        self.roster_preview.setCursor(Qt.CursorShape.PointingHandCursor)
        self.roster_preview.setToolTip('点击展开用人与共鸣链编辑；点击具体头像直达该角色')
        self.roster_preview_layout = QHBoxLayout(self.roster_preview)
        self.roster_preview_layout.setContentsMargins(0, 0, 0, 0)
        self.roster_preview_layout.setSpacing(2)
        self.roster_preview.installEventFilter(self)

        self.roster_frame = QFrame()
        self.roster_frame.setObjectName('rosterDrawer')
        body_layout = QVBoxLayout(self.roster_frame)
        body_layout.setContentsMargins(16, 12, 16, 14)
        body_layout.setSpacing(8)
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(Label('用人', role='strong'))
        top.addWidget(self.roster_summary)
        top.addStretch(1)
        all_button = Button('全都用', icon='check', size='small')
        all_button.setToolTip('列表里的角色全都用(再把不用的点掉)')
        all_button.clicked.connect(lambda: self._set_all_owned(True))
        top.addWidget(all_button)
        clear_button = Button('清空', icon='x', size='small')
        clear_button.setToolTip('全不用(漂泊者除外); 命座不清')
        clear_button.clicked.connect(lambda: self._set_all_owned(False))
        top.addWidget(clear_button)
        close_btn = Button('收起', icon='chevron-up', variant='subtle', size='small')
        close_btn.clicked.connect(lambda: self._set_roster_collapsed(True))
        top.addWidget(close_btn)
        body_layout.addLayout(top)
        body_layout.addWidget(Label('点头像切换，点链度改共鸣链（深塔、矩阵、海墟共用）', role='caption', word_wrap=True))

        filter_row = QHBoxLayout()
        filter_row.setContentsMargins(0, 0, 0, 0)
        filter_row.setSpacing(8)
        self.roster_search = SearchInput('搜角色名 / 简称…', debounce_ms=0, parent=self.roster_frame)
        self.roster_search.setMaximumWidth(280)
        self.roster_search.query_changed.connect(self._apply_tile_filter)
        filter_row.addWidget(self.roster_search, 1)
        self.only_owned_check = QCheckBox('只看用的')
        self.only_owned_check.toggled.connect(self._apply_tile_filter)
        filter_row.addWidget(self.only_owned_check, 0, Qt.AlignmentFlag.AlignVCenter)
        self.only_missing_chain_chip = QToolButton(self.roster_frame)
        self.only_missing_chain_chip.setObjectName('levelChip')
        self.only_missing_chain_chip.setCheckable(True)
        self.only_missing_chain_chip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.only_missing_chain_chip.setText('只看缺链')
        self.only_missing_chain_chip.setToolTip('只显示已启用但还没填共鸣链(?)的角色')
        self.only_missing_chain_chip.toggled.connect(self._apply_tile_filter)
        filter_row.addWidget(self.only_missing_chain_chip, 0, Qt.AlignmentFlag.AlignVCenter)
        filter_row.addStretch(1)
        body_layout.addLayout(filter_row)

        grid = QWidget()
        self.tile_grid = grid
        self.tile_layout = FlowLayout(grid, spacing=8)
        self._tiles_built = False
        if not self._roster_collapsed:
            self._ensure_tiles_built()
        body_layout.addWidget(grid)
        return self.roster_frame

    def _ensure_tiles_built(self):
        if self._tiles_built:
            return
        self._tiles_built = True
        grid = self.tile_grid
        ratio = screen_ratio(self)
        for form in ROVER_FORMS:
            title = ROVER_FORM_ZH[form]
            tooltip = f'漂泊者·{ELEMENT_ZH[form]}({title})\n点一下切换用不用; 四种形态的共鸣链分开记'
            key = (ROVER, form)
            self._tile_search[key] = ' '.join(
                [title, member_zh(ROVER, form), zh_name(ROVER), ELEMENT_ZH[form], ROVER, '漂泊者', '主角']
                + list(short_names(ROVER))
            ).casefold()
            self._add_tile(key, title, tooltip, head_pixmap(ROVER, HEAD_SIZE, ratio, form), grid)
        rank = release_rank()
        # 新角色排前面
        for info in sorted(all_characters().values(), key=lambda item: -rank.get(item.class_name, 0)):
            if info.class_name == ROVER:
                continue
            kind = f'{info.element_zh}{info.role_zh}'
            tooltip = f'{info.zh_name}({kind})\n点一下切换用不用' if kind else info.zh_name
            self._tile_search[info.class_name] = ' '.join(
                [info.zh_name, info.class_name, info.element_zh, info.role_zh] + list(short_names(info.class_name))
            ).casefold()
            self._add_tile(info.class_name, info.zh_name, tooltip, head_pixmap(info.class_name, HEAD_SIZE, ratio),
                           grid)

    def _toggle_roster_collapsed(self):
        self._set_roster_collapsed(not self._roster_collapsed)

    def _set_roster_collapsed(self, collapsed: bool):
        self._roster_collapsed = bool(collapsed)
        self._apply_roster_collapse(save=True)

    def _apply_roster_collapse(self, save: bool = False):
        if hasattr(self, 'chain_popover'):
            self.chain_popover.close_popover()
        if not self._roster_collapsed:
            was_built = self._tiles_built
            self._ensure_tiles_built()
            if not was_built:
                self._refresh_roster_view()
            # 首展时确保 CollapsiblePane 按实际宽度量高度, 避免默认 640px 导致目标高度翻倍
            target_w = self.hero_section.width() if hasattr(self, 'hero_section') else 0
            if target_w > 0 and hasattr(self, 'roster_pane') and self.roster_pane.width() != target_w:
                self.roster_pane.resize(target_w, self.roster_pane.height())
            self.tile_layout.invalidate()
            if self.roster_frame.layout() is not None:
                self.roster_frame.layout().activate()
        self._mark_snapshot_dirty()
        if hasattr(self, 'roster_pane'):
            self.roster_pane.set_expanded(not self._roster_collapsed, animate=save and self.isVisible())
        else:
            self.roster_frame.setVisible(not self._roster_collapsed)
        self.roster_preview.setVisible(self._roster_collapsed)
        self._sync_roster_toggle_text()
        if hasattr(self, 'roster_chevron'):
            self.roster_chevron.set_expanded(not self._roster_collapsed, animate=save and self.isVisible())
        if self._roster_collapsed:
            self._refresh_roster_preview()
        if save:
            self.options['roster_collapsed'] = self._roster_collapsed

    def _sync_roster_toggle_text(self):
        roster = self._roster()
        owned = sum(1 for name in roster.owned_classes() if name != ROVER)
        forms = len(roster.owned_rover_forms())
        total = owned + forms
        self.roster_toggle_button.setText(f'用人 {total}' if self._roster_collapsed else '收起用人')

    def _refresh_roster_preview(self):
        while (item := self.roster_preview_layout.takeAt(0)) is not None:
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        roster = self._roster()
        ratio = screen_ratio(self)
        units = [(ROVER, f) for f in roster.owned_rover_forms()]
        rank = release_rank()
        owned = sorted((n for n in roster.owned_classes() if n != ROVER), key=lambda n: (-rank.get(n, 0), n))
        units += [(n, None) for n in owned]
        if not units:
            self.roster_preview_layout.addWidget(Label('未选角色', role='caption'))
            return
        for name, form in units[:ROSTER_PREVIEW_MAX]:
            key = (ROVER, form) if name == ROVER else name
            avatar = _PreviewAvatar(
                key,
                head_pixmap(name, 22, ratio, form),
                f'{member_zh(name, form)} · 点击定位到角色卡',
                self.roster_preview,
            )
            avatar.clicked.connect(self._jump_to_roster_tile)
            self.roster_preview_layout.addWidget(avatar)
        if len(units) > ROSTER_PREVIEW_MAX:
            more = Label(f'+{len(units) - ROSTER_PREVIEW_MAX}', role='caption', tabular=True)
            more.setContentsMargins(2, 0, 0, 0)
            self.roster_preview_layout.addWidget(more)

    def _on_roster_pane_settled(self, expanded: bool):
        if expanded and self._pending_roster_scroll_key is not None:
            key, self._pending_roster_scroll_key = self._pending_roster_scroll_key, None
            tile = self.tiles.get(key)
            if tile is not None and tile.isVisible():
                self.ensureWidgetVisible(tile, 24, 32)

    def _jump_to_roster_tile(self, key):
        self._set_roster_collapsed(False)
        tile = self.tiles.get(key)
        if tile is None:
            return
        owned, chain = self._tile_state(key)
        need_refilter = False
        if hasattr(self, 'roster_search') and self.roster_search.text().strip():
            self.roster_search.clear()
            need_refilter = True
        if hasattr(self, 'only_missing_chain_chip') and self.only_missing_chain_chip.isChecked() and not (owned and chain is None):
            self.only_missing_chain_chip.setChecked(False)
            need_refilter = True
        if hasattr(self, 'only_owned_check') and self.only_owned_check.isChecked() and not owned:
            self.only_owned_check.setChecked(False)
            need_refilter = True
        if need_refilter:
            self._apply_tile_filter()
        if self._highlighted_tile_key is not None and self._highlighted_tile_key in self.tiles:
            self.tiles[self._highlighted_tile_key].set_highlight(False)
        self._highlighted_tile_key = key
        tile.set_highlight(True)
        self._tile_highlight_seq += 1
        seq = self._tile_highlight_seq

        def _clear_highlight():
            import shiboken6
            if shiboken6.isValid(self) and seq == self._tile_highlight_seq:
                if key in self.tiles and shiboken6.isValid(self.tiles[key]):
                    self.tiles[key].set_highlight(False)
                if self._highlighted_tile_key == key:
                    self._highlighted_tile_key = None

        QTimer.singleShot(1400, _clear_highlight)
        self._pending_roster_scroll_key = key
        if self.tile_layout is not None:
            self.tile_layout.activate()
        self.ensureWidgetVisible(tile, 24, 32)
        if hasattr(self, 'roster_pane') and not self.roster_pane._spring.is_running():
            self._pending_roster_scroll_key = None

    def _add_tile(self, key, title, tooltip, pixmap, parent):
        tile = CharTile(key, title, tooltip, pixmap, self._on_owned, self._open_chain_menu, parent)
        self.tiles[key] = tile
        self.tile_layout.addWidget(tile)

    def _open_chain_menu(self, anchor, key, current_chain):
        self.chain_popover.open_for(anchor, key, current_chain)

    def _roster(self):
        """用的人(三个本配队用的都是它); 是拷贝, 要改用谁去改 self.book。"""
        return self._ensure_book().roster()

    def _tile_state(self, key):
        book = self._ensure_book()
        if isinstance(key, tuple):
            return book.uses(ROVER, key[1]), book.chain(ROVER, key[1])
        return book.uses(key), book.chain(key)

    def _mark_snapshot_dirty(self):
        if not self.property('snapshot_dirty'):
            self.setProperty('snapshot_dirty', True)

    def _refresh_roster_view(self):
        if not (self._ui_built or self._ui_building):
            return
        self._mark_snapshot_dirty()
        for key, tile in self.tiles.items():
            tile.set_state(*self._tile_state(key))
        roster = self._roster()
        owned = [name for name in roster.owned_classes() if name != ROVER]
        forms = roster.owned_rover_forms()
        blank = (sum(1 for name in owned if roster.chain(name) is None)
                 + sum(1 for form in forms if roster.chain(ROVER, form) is None))
        chains = f' · {blank} 缺链' if blank else ' · 链度完整'
        self.roster_summary.setText(f'{len(owned)} 角色 + {len(forms)} 主角形态{chains}')
        self._sync_roster_toggle_text()
        self._apply_tile_filter()
        if self._roster_collapsed:
            self._refresh_roster_preview()
        self._refresh_copy_pickers()

    def _apply_tile_filter(self, *_args):
        if not getattr(self, '_tiles_built', True):
            return
        only_owned = self.only_owned_check.isChecked()
        only_missing = hasattr(self, 'only_missing_chain_chip') and self.only_missing_chain_chip.isChecked()
        tokens = self.roster_search.text().casefold().split() if hasattr(self, 'roster_search') else []
        for key, tile in self.tiles.items():
            owned, chain = self._tile_state(key)
            show = True
            if only_owned and not owned:
                show = False
            elif only_missing and not (owned and chain is None):
                show = False
            elif tokens:
                words = self._tile_search.get(key, '')
                if not all(token in words for token in tokens):
                    show = False
            tile.setVisible(show)
        # 格子少了卡片要跟着变矮: 让外面的布局重新问一次高度
        self.tile_layout.invalidate()
        self.tile_grid.updateGeometry()

    def _on_owned(self, key, owned):
        """点头像: 切换用不用(三个本共用)。"""
        if isinstance(key, tuple):
            self.book.set_rover_used(key[1], owned)
        else:
            self.book.set_used(key, owned)
        self._roster_changed()

    def _on_chain(self, key, chain):
        """填命座(三个本共用)。"""
        if isinstance(key, tuple):
            self.book.set_chain(ROVER, chain, key[1])
        else:
            self.book.set_chain(key, chain)
        self._roster_changed()

    def _set_all_owned(self, owned):
        """全都用 / 全不用; 清空不动漂泊者(剧情都会给), 也不动命座(没勾的人命座也记着)。"""
        self._ensure_tiles_built()
        for key in self.tiles:
            if isinstance(key, tuple):
                if owned:
                    self.book.set_rover_used(key[1], True)
            else:
                self.book.set_used(key, owned)
        self._roster_changed()

    def _roster_changed(self):
        self._refresh_roster_view()
        self.save_timer.start()

    def _save_and_replan(self):
        try:
            save_book(self.book)
        except OSError as e:
            show_toast(self.window(), f'角色库存不了: {e}', title='出错了', tone='danger')
        self._replan()

    # ---------------- 配队 ----------------

    def _build_plan_card(self):
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # 策略(左) 与 索引操作(右) 分组; 下载轴统一收敛至顶部驾驶舱(无缺失时隐藏)
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(10)
        row_host = QWidget(box)
        self._row_host = row_host
        row = _CenteredFlowLayout(row_host, spacing=10)
        self.style_combo = ComboBox([style_label(style) for style in STYLES])
        self.style_combo.setToolTip(STYLE_TIP)
        self.style_combo.currentTextChanged.connect(self._on_style_changed)
        row.addWidget(self.style_combo)
        self.advanced_check = QCheckBox('进阶/椰果轴')
        self.advanced_check.setToolTip('默认只用轮椅轴和普通轴; 进阶/椰果轴吃操作和练度, 打开后也参与配队')
        self.advanced_check.toggled.connect(self._on_options_changed)
        row.addWidget(self.advanced_check)
        self.generic_check = QCheckBox('按定位凑')
        self.generic_check.setToolTip('没有现成的队时: 主C + 副C + 辅助凑一队; 剩下的人三个一队凑数。\n'
                                      '用内置代码打, 分数最低, 只在没别的队可用时上')
        self.generic_check.toggled.connect(self._on_options_changed)
        row.addWidget(self.generic_check)
        self.stable_check = QCheckBox('稳态协议')  # 只有矩阵有; 低难度、会复写, 默认不打
        self.stable_check.setToolTip('稳态协议会复写, 一般不用打; 勾上才排稳态的队, 自动矩阵才能选它')
        self.stable_check.setChecked(matrix_stable(self.options))
        self.stable_check.toggled.connect(self._on_stable_changed)
        row.addWidget(self.stable_check)
        toolbar.addWidget(row_host, 1)
        self.refresh_button = Button('刷新索引', icon='refresh', variant='subtle', size='small')
        self.refresh_button.setToolTip('联网拉一次工坊里所有队伍代码的列表(只拉列表, 不下载代码)')
        self.refresh_button.clicked.connect(self._refresh_workshop)
        toolbar.addWidget(self.refresh_button, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(toolbar)

        self.tower_box = self._build_tower_box()
        layout.addWidget(self.tower_box)
        self.wastes_box = self._build_wastes_box()
        layout.addWidget(self.wastes_box)
        self.catalog_label = Label('', role='caption', word_wrap=True)  # 平时藏着, 见 _set_status
        self.catalog_label.setVisible(False)
        layout.addWidget(self.catalog_label)

        # 方案 A: 4 列两行合并无框清单(零 setCellWidget, 消灭横向滚动条与闪窗)
        self.plan_table = QTableWidget(0, len(PLAN_COLUMNS))
        self.plan_table.setObjectName('planTable')
        self.plan_table.setHorizontalHeaderLabels(list(PLAN_COLUMNS))
        self.plan_table.verticalHeader().setVisible(False)
        self.plan_table.verticalHeader().setDefaultSectionSize(PLAN_ROW_HEIGHT)
        self.plan_table.setShowGrid(False)
        self.plan_table.setFrameShape(QFrame.Shape.NoFrame)
        self.plan_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.plan_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.plan_table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.plan_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.plan_table.customContextMenuRequested.connect(self._on_plan_context_menu)
        self.plan_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.plan_table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.plan_table.setWordWrap(False)
        self.plan_table.setMouseTracking(True)
        self._plan_delegate = PlanRowDelegate(self.plan_table)
        self.plan_table.setItemDelegate(self._plan_delegate)
        self.plan_table.installEventFilter(self)
        self.plan_table.viewport().setMouseTracking(True)
        self.plan_table.viewport().installEventFilter(self)
        self.row_drag = TableRowDrag(
            self.plan_table, self._drag_rows, on_click=self._on_plan_drag_click, manage_cursor=False,
        )
        self.row_drag.moved.connect(self._on_row_moved, Qt.ConnectionType.QueuedConnection)
        # 单个轻量锚点代理: 把 Popover 精确贴合到所点击的「队伍/轴/信物」热区下方
        self._anchor_proxy = QWidget(self.plan_table.viewport())
        self._anchor_proxy.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._anchor_proxy.hide()
        header = self.plan_table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(TEAM_COLUMN, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(BUFF_COLUMN, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(STATUS_COLUMN, QHeaderView.ResizeMode.Fixed)
        self.plan_table.setColumnWidth(0, PLAN_SLOT_COL_WIDTH)
        self.plan_table.setColumnWidth(BUFF_COLUMN, PLAN_BUFF_COL_WIDTH)
        self.plan_table.setColumnWidth(STATUS_COLUMN, PLAN_STATUS_COL_WIDTH)
        header_status = self.plan_table.horizontalHeaderItem(STATUS_COLUMN)
        if header_status is not None:
            header_status.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.plan_table.setMinimumHeight(180)
        layout.addWidget(self.plan_table)

        self.plan_empty = EmptyState('layers', '暂时没有可排的队伍', '', box)
        self.empty_roster_btn = Button('去选角色', icon='users', variant='primary', size='small')
        self.empty_roster_btn.clicked.connect(self._open_roster_from_empty)
        self.plan_empty.add_action(self.empty_roster_btn)
        self.empty_levels_btn = Button('勾常用层', icon='layers', variant='tonal', size='small')
        self.empty_levels_btn.setToolTip('勾选 9、10、11 层与无尽湍渊')
        self.empty_levels_btn.clicked.connect(self._check_default_wastes_levels)
        self.plan_empty.add_action(self.empty_levels_btn)
        self.empty_refresh_btn = Button('刷新索引', icon='refresh', variant='subtle', size='small')
        self.empty_refresh_btn.clicked.connect(self._refresh_workshop)
        self.plan_empty.add_action(self.empty_refresh_btn)
        self.plan_empty.setVisible(False)
        layout.addWidget(self.plan_empty)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        self.add_team_buttons = {}  # 只有矩阵有: 稳态、奇点各一个
        for sub, text in ((MATRIX_STABLE, '稳态加一队'), (MATRIX_SINGULARITY, '奇点加一队')):
            button = Button(text, icon='plus', variant='subtle', size='small')
            button.setToolTip(f'{MATRIX_LABELS[sub]}最后一队后面加一队; 删队在「队伍」那格点开')
            button.clicked.connect(lambda _checked=False, sub=sub: self._add_matrix_team(sub))
            bottom.addWidget(button)
            self.add_team_buttons[sub] = button
        self.excluded_button = Button('看不能用的轴', variant='subtle', size='small')
        self.excluded_chevron = _attach_chevron(self.excluded_button, False)
        self.excluded_button.clicked.connect(self._toggle_excluded)
        bottom.addWidget(self.excluded_button)
        self.auto_button = Button('全部改回自动', icon='reset', variant='subtle', size='small')
        self.auto_button.setToolTip('清掉这个玩法里自己挑的人、轴(矩阵加的队、海墟挑的信物也去掉), 全部交回自动排')
        self.auto_button.clicked.connect(self._clear_manual)
        bottom.addWidget(self.auto_button)
        bottom.addStretch(1)
        layout.addLayout(bottom)

        self.excluded_table = QTableWidget(0, 4)
        self.excluded_table.setObjectName('planTable')
        self.excluded_table.setHorizontalHeaderLabels(['队伍', '轴', '作者', '为什么不用'])
        self.excluded_table.verticalHeader().setVisible(False)
        self.excluded_table.verticalHeader().setDefaultSectionSize(38)
        self.excluded_table.setAlternatingRowColors(True)
        self.excluded_table.setShowGrid(False)
        self.excluded_table.setFrameShape(QFrame.Shape.NoFrame)
        self.excluded_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.excluded_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.excluded_table.setWordWrap(False)
        self.excluded_table.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.excluded_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        excluded_header = self.excluded_table.horizontalHeader()
        for column, width in ((0, 136), (1, 188), (2, 92)):
            excluded_header.setSectionResizeMode(column, QHeaderView.ResizeMode.Interactive)
            self.excluded_table.setColumnWidth(column, width)
        excluded_header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.excluded_table.setMinimumHeight(220)
        from ok.ui.qt.kit.table import style_item_view
        style_item_view(self.excluded_table)
        self.excluded_pane = CollapsiblePane(self.excluded_table, expanded=False, use_snapshot=True)
        layout.addWidget(self.excluded_pane)
        return box

    def _build_tower_box(self):
        """深塔才有: 残响、回音之塔复写到第几层, 复写的层上期是谁打的(那些人这期照样扣疲劳)。"""
        box = KitCard(look='inset')
        box.setObjectName('softInset')
        layout = QVBoxLayout(box)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(Label('复写', role='strong'))
        self.copy_combo = ComboBox([COPY_LABELS[choice] for choice in COPY_CHOICES])
        copy_value = self.options.get('tower_copy', COPY_TO_3)
        self.copy_combo.setCurrentIndex(COPY_CHOICES.index(copy_value) if copy_value in COPY_CHOICES else 0)
        self.copy_combo.setToolTip('上期结算时印记够 30、残响和回音之塔 1~3 层都满印记的话, 新一期这两座塔的 1~3 层自动复写'
                                   '(只够 24 印记时复写 1~2 层)。\n没打过或者想全部重打选最后一项')
        self.copy_combo.currentIndexChanged.connect(self._on_copy_changed)
        row.addWidget(self.copy_combo)
        self.per_floor_check = QToolButton(box)
        self.per_floor_check.setObjectName('levelChip')
        self.per_floor_check.setCheckable(True)
        self.per_floor_check.setCursor(Qt.CursorShape.PointingHandCursor)
        self.per_floor_check.setText('每层的队不一样')
        self.per_floor_check.setToolTip('复写的几层上期用的不是同一支队时点亮, 每层分别填')
        self.per_floor_check.setChecked(bool(self.options.get('copy_per_floor', False)))
        self.per_floor_check.toggled.connect(self._on_copy_changed)
        row.addWidget(self.per_floor_check)
        row.addStretch(1)
        layout.addLayout(row)
        # MemberPicker 延迟到切到深塔且开启复写 / per_floor 时按需创建
        self._copy_pickers_box = QWidget(box)
        self._copy_pickers_layout = QVBoxLayout(self._copy_pickers_box)
        self._copy_pickers_layout.setContentsMargins(0, 0, 0, 0)
        self._copy_pickers_layout.setSpacing(6)
        layout.addWidget(self._copy_pickers_box)
        return box

    def _build_wastes_box(self):
        """海墟才有: 打哪几层(禁忌海域 1~6、再生海域 7~11、无尽湍渊), 勾了的才排队、才打。"""
        box = KitCard(look='inset')
        box.setObjectName('softInset')
        row = _CenteredFlowLayout(box, spacing=6)
        row.setContentsMargins(14, 10, 14, 10)
        row.addWidget(Label('打哪几层', role='strong'))
        self.level_checks = {}
        for level in WASTES_ALL_LEVELS:
            if level == 1:
                row.addWidget(Label('禁忌', role='caption'))
            elif level == 7:
                row.addWidget(Label('再生', role='caption'))
            chip = QToolButton(box)
            chip.setObjectName('levelChip')
            chip.setCheckable(True)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.setText('无尽湍渊' if level == WASTES_ENDLESS else str(level))
            chip.setToolTip(WASTES_LEVEL_TIPS.get(level, '再生海域'))
            chip.toggled.connect(self._on_levels_changed)
            row.addWidget(chip)
            self.level_checks[level] = chip
        return box

    def _on_stable_changed(self, checked):
        self.options['matrix_stable'] = bool(checked)
        self._update_mode_view()
        self._replan()

    def _visible_slot(self, slot):
        """这格在配队表里有没有: 不打稳态协议时稳态那几格没有(挑的人留着, 「全部改回自动」不数也不清)。"""
        return matrix_stable(self.options) or not slot.startswith(slot_id((MODE_MATRIX, MATRIX_STABLE, '')))

    @staticmethod
    def _copy_picker_sort_key(key):
        tower, floor = key
        t_idx = COPY_TOWERS.index(tower) if tower in COPY_TOWERS else 99
        return (t_idx, -1 if floor is None else int(floor))

    def _ensure_copy_picker(self, tower, floor, choices=None, teams=None):
        key = (tower, floor)
        picker = self.copy_pickers.get(key)
        if picker is not None:
            return picker
        if self._copy_pickers_box is None or self._copy_pickers_layout is None:
            return None
        label = '' if floor is None else f'{TOWER_LABELS[tower]} {floor} 层复写的队'
        picker = MemberPicker(label, self._copy_pickers_box)
        picker.changed.connect(lambda t=tower, f=floor: self._on_copy_team_changed(t, f))
        want_order = self._copy_picker_sort_key(key)
        insert_idx = sum(1 for existing in self.copy_pickers if self._copy_picker_sort_key(existing) < want_order)
        self.copy_pickers[key] = picker
        self._copy_pickers_layout.insertWidget(insert_idx, picker)
        if choices is None:
            choices = self._member_choices()
        if teams is None:
            teams = self._stored_copy_teams()
        slots = self._tower_slots(teams, tower) if floor is None else tuple(teams[tower][str(floor)])
        picker.set_choices(choices, slots)
        return picker

    def _current_mode(self):
        if not (self._ui_built or self._ui_building):
            mode = self._pending_mode if self._pending_mode in MODES else self.options.get('mode', MODE_TOWER)
            return mode if mode in MODES else MODE_TOWER
        mode = self.mode_tabs.current_key()
        return mode if mode in MODES else MODE_TOWER

    def _tower_copy(self):
        if not (self._ui_built or self._ui_building):
            val = self.options.get('tower_copy', COPY_TO_3)
            return val if val in COPY_CHOICES else COPY_NONE
        index = self.copy_combo.currentIndex()
        return COPY_CHOICES[index] if 0 <= index < len(COPY_CHOICES) else COPY_NONE

    def _stored_copy_teams(self):
        """{塔: {'1': [类名或 None ×3], …}} 的拷贝(按框的位置存); 改完整个赋回 options 才会存盘(Config 只认换了值)。"""
        return stored_copy_teams(self.options)

    @staticmethod
    def _tower_slots(teams, tower):
        return tower_slots(teams, tower)

    def _copy_teams_for_plan(self):
        return copy_teams_for_plan(self.options, per_floor=self.per_floor_check.isChecked())

    def _member_choices(self):
        """复写的层上期是谁打的: 用人里勾的人。"""
        ratio = screen_ratio(self)
        rank = release_rank()
        names = sorted(self._roster().owned_classes(), key=lambda name: (-rank.get(name, 0), name))
        return [(name, zh_name(name), QIcon(head_pixmap(name, MEMBER_ICON_SIZE, ratio))) for name in names]

    def _refresh_copy_pickers(self):
        if not self.copy_pickers:
            return
        choices = self._member_choices()
        teams = self._stored_copy_teams()
        for (tower, floor), picker in self.copy_pickers.items():
            slots = self._tower_slots(teams, tower) if floor is None else tuple(teams[tower][str(floor)])
            picker.set_choices(choices, slots)

    def _update_tower_box(self):
        in_tower = self._current_mode() == MODE_TOWER
        self.tower_box.setVisible(in_tower)
        depth = self._tower_copy()
        copying = depth != COPY_NONE
        per_floor = self.per_floor_check.isChecked()
        self.per_floor_check.setVisible(copying)
        if in_tower and copying:
            wanted = (
                [(tower, floor) for tower in COPY_TOWERS for floor in COPY_FLOORS if floor <= depth]
                if per_floor else [(tower, None) for tower in COPY_TOWERS]
            )
            missing = [k for k in wanted if k not in self.copy_pickers]
            if missing:
                choices = self._member_choices()
                teams = self._stored_copy_teams()
                for tower, floor in missing:
                    self._ensure_copy_picker(tower, floor, choices, teams)
        if self._copy_pickers_box is not None:
            self._copy_pickers_box.setVisible(in_tower and copying)
        for (tower, floor), picker in self.copy_pickers.items():
            if floor is None:
                picker.label.setText(f'{TOWER_LABELS[tower]} 1~{depth} 层复写的队')
                picker.setVisible(copying and not per_floor)
            else:
                picker.setVisible(copying and per_floor and floor <= depth)

    def _on_copy_changed(self, *_args):
        self.options['tower_copy'] = self._tower_copy()
        self.options['copy_per_floor'] = self.per_floor_check.isChecked()
        self._update_tower_box()
        self._replan()

    def _on_copy_team_changed(self, tower, floor):
        teams = self._stored_copy_teams()
        slots = list(self.copy_pickers[(tower, floor)].slots())
        for number in (COPY_FLOORS if floor is None else (floor,)):
            teams[tower][str(number)] = list(slots)
        self.options['copy_teams'] = teams
        # 别的行(不分层那行 / 分层的几行)跟着同步; 等这个下拉的信号走完再重建, 不在它自己的信号里清空它
        QTimer.singleShot(0, self._refresh_copy_pickers)
        self._replan()

    def _plan_options(self):
        """排配队用的选项(和打本任务用的 settings.plan_options 一样, 按这个本的打法改过, 见 settings.for_style)。"""
        mode = self._current_mode()
        gold, resist, features, monsters = self._wastes_cache() if mode == MODE_WASTES else ((), {}, {}, {})
        effects = self._tower_effects() if mode == MODE_TOWER else {}
        plan = PlanOptions(allow_advanced=self.advanced_check.isChecked(),
                           allow_generic=self.generic_check.isChecked(),
                           tower_copy=self._tower_copy(),
                           copy_teams=self._copy_teams_for_plan(),
                           manual=self._manual_picks(),
                           teams=self._manual_teams(),
                           matrix_teams=self._matrix_counts(),
                           matrix_stable=matrix_stable(self.options),
                           matrix_aids=matrix_aids(self.options),
                           wastes_levels=wastes_level_picks(self.options),
                           wastes_tokens=wastes_token_picks(self.options),
                           wastes_gold=tuple(gold),
                           wastes_resist=resist,
                           wastes_features=features,
                           wastes_monsters=monsters,
                           tower_effects=effects)
        return for_style(plan, is_auto(self.options, mode))

    def _tower_effects(self):
        """深塔每层的怪和深境干扰: 自动深塔开打前读到存下的, 第一次用时读(打完、再打开这页清掉重读)。"""
        if self.tower_cache is None:
            self.tower_cache = load_effects()
        return self.tower_cache

    def _wastes_cache(self):
        """(本期金色信物, 每格怪的抗性, 海域特性, 放大镜里的怪): 自动海墟打本时读到存下的, 第一次用时读(打完、再打开这页
        清掉重读)。"""
        if self.wastes_cache is None:
            self.wastes_cache = (load_gold(), load_resist(), load_features(), load_monsters())
        return self.wastes_cache

    def _manual_picks(self):
        """自己指定的 {位置: 轴} 的拷贝; 改完整个赋回 options 才会存盘(Config 只认换了值)。"""
        return manual_picks(self.options)

    def _manual_teams(self):
        """自己挑的 {位置: 三个人(team_value)} 的拷贝; 改完整个赋回 options 才会存盘。"""
        return manual_teams(self.options)

    def _row_for(self, key):
        return next((row for row in self.plan.rows if row.key == key), None) if self.plan is not None else None

    def _on_team_chosen(self, key, value, picked_axis=''):
        """选人面板: '' = 交回自动(连这格指定的轴一起清掉); 别的是挑的三个人(planner.team_value)。
        本地配队行还带着那份本地代码的 id, 这格一起钉住(不钉的话自动可能挑工坊里分更高的那份)。
        换了人以后原来指定的轴不是这队的就清掉; 「原代码」留着(新的这队照样内置代码打)。"""
        slot = slot_id(key)
        teams, manual = self._manual_teams(), self._manual_picks()
        team = parse_team_value(value) if value else None
        if team is not None:
            teams[slot] = value
            axis = manual.get(slot)
            if picked_axis and axis_fits_team(picked_axis, *team):
                manual[slot] = picked_axis
            elif axis and axis != NATIVE_PICK and not axis_fits_team(axis, *team):
                manual.pop(slot)
        else:
            teams.pop(slot, None)
            manual.pop(slot, None)
            self._drop_aid(slot)
        self.options['manual_teams'] = teams
        self.options['manual_picks'] = manual
        # 重排会把整张表连这一格一起重建, 等面板的信号走完再排
        QTimer.singleShot(0, self._replan)

    def _on_pick_chosen(self, key, value):
        """选轴面板选了一行: '' = 这队交回自动挑轴, NATIVE_PICK = 原代码, 别的是轴 id。
        面板里列的是这一格现在这队的轴: 这格还没挑过人的, 把现在这队记成挑了的(交回自动时这格本来就是自动的除外)。"""
        slot = slot_id(key)
        manual = self._manual_picks()
        had_pick = slot in manual
        if value:
            manual[slot] = value
        else:
            manual.pop(slot, None)
        if value or had_pick:
            self._pin_team(key)
        self.options['manual_picks'] = manual
        QTimer.singleShot(0, self._replan)

    def _pin_team(self, key):
        """这格还没挑过人的, 把现在这队记成挑了的。"""
        teams, row = self._manual_teams(), self._row_for(key)
        if slot_id(key) not in teams and isinstance(row, TeamPick):
            teams[slot_id(key)] = team_value(row.entry.members, row.entry.rover_form)
            self.options['manual_teams'] = teams

    def _clear_manual(self):
        """「全部改回自动」: 只清这个玩法里挑的人和指定的轴; 矩阵的队数也回到默认(稳态 3 队、奇点能凑几队凑几队)。
        不打稳态协议时表里没有的稳态那几格不清(再勾上「打稳态协议」照旧)。"""
        mode = self._current_mode()
        prefix = f'{mode}|'

        def kept(slot):
            return not slot.startswith(prefix) or not self._visible_slot(slot)

        self.options['manual_picks'] = {slot: axis for slot, axis in self._manual_picks().items() if kept(slot)}
        self.options['manual_teams'] = {slot: team for slot, team in self._manual_teams().items() if kept(slot)}
        if mode == MODE_MATRIX:
            self.options['matrix_aids'] = {}
            self.options['matrix_teams'] = {} if matrix_stable(self.options) else {
                sub: count for sub, count in self._matrix_counts().items() if sub == MATRIX_STABLE}
        if mode == MODE_WASTES:
            self.options['wastes_tokens'] = {}
        self._replan()

    def _matrix_counts(self):
        """矩阵加过、删过队的子模式排几队 {子模式: 队数}(拷贝)。"""
        return matrix_team_counts(self.options.get('matrix_teams'))

    def _matrix_rows(self, sub):
        """配队表里这个子模式现在有几队。"""
        if self.plan is None or self.plan.mode != MODE_MATRIX:
            return 0
        return sum(1 for row in self.plan.rows if row.key[1] == sub)

    def _add_matrix_team(self, sub):
        """「稳态加一队」「奇点加一队」: 这个子模式最后一队后面加一队(能自动排的自动排上, 排不上的空着等挑人)。"""
        if self.plan is None or self.plan.mode != MODE_MATRIX:
            return
        counts = self._matrix_counts()
        counts[sub] = min(MATRIX_MAX_TEAMS, self._matrix_rows(sub) + 1)
        self.options['matrix_teams'] = counts
        self._replan()

    def _on_team_removed(self, key):
        """选人面板「删掉这队」: 这个子模式少一队, 后面几队挑的人、指定的轴往前挪一格。"""
        _mode, sub, number = key
        rows = self._matrix_rows(sub)
        if rows <= 1:
            return
        prefix = slot_id((MODE_MATRIX, sub, ''))

        def shifted(picks):
            result = {}
            for slot, value in picks.items():
                index = int(slot[len(prefix):]) if slot.startswith(prefix) and slot[len(prefix):].isdigit() else None
                if index == number:
                    continue
                result[f'{prefix}{index - 1}' if index is not None and index > number else slot] = value
            return result

        self.options['manual_teams'] = shifted(self._manual_teams())
        self.options['manual_picks'] = shifted(self._manual_picks())
        self._save_aids(shifted(matrix_aids(self.options)))
        counts = self._matrix_counts()
        counts[sub] = rows - 1
        self.options['matrix_teams'] = counts
        QTimer.singleShot(0, self._replan)

    # ---- 拖动换位置 ----

    def _drag_rows(self, row):
        """这一行能在哪几行里拖(第一行, 最后一行): 矩阵同一个子模式的几队; 不能拖的(全自动分析不看手选)None。"""
        plan = self.plan
        if plan is None or plan.mode != MODE_MATRIX or not 0 <= row < len(plan.rows) \
                or is_auto(self.options, MODE_MATRIX):
            return None
        sub = plan.rows[row].key[1]
        rows = [index for index, item in enumerate(plan.rows) if item.key[1] == sub]
        return (rows[0], rows[-1]) if len(rows) > 1 else None

    def _on_plan_drag_click(self, widget, _start_pos, end_pos):
        """可拖行上的轻点(未发生拖拽): 照常命中「队伍/轴/增幅」热区打开面板。"""
        if widget is not self.plan_table.viewport():
            return
        pos = widget.mapFromGlobal(end_pos)
        row, zone, rect = self._hit_plan_zone(pos)
        if row is not None and 0 <= row < len(self._plan_row_items):
            self._plan_delegate.set_focused_row(row)
            self.plan_table.setCurrentCell(row, 0)
            if zone in ('team', 'axis', 'buff'):
                item = self._plan_row_items[row]
                anchor = self._position_anchor(rect)
                if zone == 'team':
                    self._open_team_picker(anchor, item)
                elif zone == 'axis':
                    self._open_axis_picker(anchor, item)
                elif zone == 'buff':
                    self._open_buff_picker(anchor, item)

    def _on_row_moved(self, source, target):
        """拖着把第 source 行挪到第 target 行, 中间的几行顺着挪一格: 人、轴、算力支援跟着走(增幅按队里的人存, 不用动)。"""
        plan, rows = self.plan, self._drag_rows(source)
        if rows is None or self._drag_rows(target) != rows or source == target:
            return
        first, last = rows
        order = list(range(first, last + 1))
        order.insert(target - first, order.pop(source - first))
        places = {plan.rows[first + index].key: plan.rows[old] for index, old in enumerate(order)}
        stored = self._manual_teams(), self._manual_picks(), matrix_aids(self.options)
        self._place_rows({key: row for key, row in places.items() if row.key != key}, *stored)
        try:
            after = plan_mode(MODE_MATRIX, self.catalog, self._roster(), self._plan_options())
            now = {row.key: _row_team(row) for row in after.rows}
            if any(now.get(key) != _row_team(row) for key, row in places.items()):
                self._place_rows(places, *stored)
                after = plan_mode(MODE_MATRIX, self.catalog, self._roster(), self._plan_options())
        except Exception as e:  # noqa: BLE001 排不出来时 _replan 会写在页面上
            logger.error('endgame: check after moving a row failed', e)
            self._replan()
            return
        self.plan = after
        self._show_plan(after)

    def _place_rows(self, places, teams, picks, aids):
        """把 places {位置键: 原来的那行} 记成手选; teams、picks、aids 是挪之前存的。"""
        new_teams, new_picks, new_aids = dict(teams), dict(picks), dict(aids)
        for key, row in places.items():
            slot, old = slot_id(key), slot_id(row.key)
            team = teams.get(old) or (team_value(row.entry.members, row.entry.rover_form)
                                      if isinstance(row, TeamPick) else None)
            for store, value in ((new_teams, team), (new_picks, picks.get(old)), (new_aids, aids.get(old))):
                store.pop(slot, None)
                if value:
                    store[slot] = value
        self.options['manual_teams'], self.options['manual_picks'] = new_teams, new_picks
        self._save_aids(new_aids)

    def _on_options_changed(self, *_args):
        """两个开关改的是当前这个本的。"""
        mode = self._current_mode()
        stored = with_mode_option(self.options, mode, 'allow_advanced', self.advanced_check.isChecked())
        stored[mode]['allow_generic'] = self.generic_check.isChecked()
        self.options['mode_options'] = stored
        self._replan()

    def _sync_mode_options(self):
        """开关照当前这个本存的摆好(没单独存过的照老的共用值)。"""
        mode = self._current_mode()
        for check, key in ((self.advanced_check, 'allow_advanced'), (self.generic_check, 'allow_generic')):
            check.blockSignals(True)
            check.setChecked(mode_option(self.options, mode, key))
            check.blockSignals(False)
        self.style_combo.blockSignals(True)
        self.style_combo.setCurrentText(style_label(mode_style(self.options, mode)))
        self.style_combo.blockSignals(False)
        chosen = set(wastes_level_picks(self.options))
        for level, check in self.level_checks.items():
            check.blockSignals(True)
            check.setChecked(level in chosen)
            check.blockSignals(False)

    def _on_levels_changed(self, *_args):
        self.options['wastes_levels'] = [level for level, check in self.level_checks.items() if check.isChecked()]
        self._replan()

    def _update_mode_view(self, *, animate_hero: bool = True):
        """只属于某个本的东西跟着页签显示: 深塔的复写、矩阵打不打稳态和加队、增幅、海墟打哪几层和信物、各本的自动打。"""
        self._mark_snapshot_dirty()
        mode = self._current_mode()
        self._update_tower_box()
        self.tower_card.setVisible(mode == MODE_TOWER)
        self.matrix_card.setVisible(mode == MODE_MATRIX)
        self.wastes_card.setVisible(mode == MODE_WASTES)
        self.wastes_box.setVisible(mode == MODE_WASTES)
        self.plan_table.setColumnHidden(BUFF_COLUMN, mode not in BUFF_HEADERS)
        if mode in BUFF_HEADERS:
            self.plan_table.horizontalHeaderItem(BUFF_COLUMN).setText(BUFF_HEADERS[mode])
        stable = matrix_stable(self.options)
        self.stable_check.setVisible(mode == MODE_MATRIX)
        self.matrix_sub_row.setVisible(stable)  # 不打稳态协议: 只剩奇点扩张, 不用选
        if hasattr(self, 'matrix_buff_row'):
            self.matrix_buff_row.set_first(not stable)
        self._update_style_view()
        self.hero_title.setText(MODE_TITLES[mode])
        if hasattr(self, 'hero_card') and hasattr(self.hero_card, 'set_mode'):
            self.hero_card.set_mode(mode, animate=animate_hero)
        self._sync_hero_controls()

    def _update_style_view(self):
        """跟着打法: 全自动分析不看手选, 藏起「全部改回自动」和矩阵加队; 自动打那张卡的说明、矩阵重打次数跟着换。"""
        mode = self._current_mode()
        auto = is_auto(self.options, mode)
        stable = matrix_stable(self.options)
        for sub, button in self.add_team_buttons.items():
            button.setVisible(mode == MODE_MATRIX and not auto and (stable or sub != MATRIX_STABLE))
        self.auto_button.setVisible(not auto)
        for card_mode, label in ((MODE_TOWER, self.tower_caption), (MODE_MATRIX, self.matrix_caption),
                                 (MODE_WASTES, self.wastes_caption)):
            label.setText(RUN_CAPTIONS[card_mode][mode_style(self.options, card_mode)])
        for widget in self.matrix_retry_widgets:
            widget.setVisible(is_auto(self.options, MODE_MATRIX))
        self._refresh_adv_badge(MODE_MATRIX)

    def _on_style_changed(self, label):
        """打法改的是当前这个本的; 配队表跟着重排(全自动分析不看手选, 深塔按怪的抗性排)。label 是下拉里显示的名字。"""
        mode = self._current_mode()
        style = style_from_label(label)
        if style is None or mode_style(self.options, mode) == style:
            return
        self.options['mode_options'] = with_mode_style(self.options, mode, style)
        self._update_style_view()
        self._replan()

    def _sync_hero_controls(self):
        mode = self._current_mode()
        btn_map = {MODE_TOWER: self.tower_button, MODE_MATRIX: self.matrix_button, MODE_WASTES: self.wastes_button}
        status_map = {MODE_TOWER: self.tower_status, MODE_MATRIX: self.matrix_status, MODE_WASTES: self.wastes_status}
        src_btn = btn_map[mode]
        active = src_btn.text() == '停止'
        want_text = '停止' if active else MODE_RUN_LABELS[mode]
        want_icon = 'stop' if active else 'play'
        want_variant = 'danger' if active else 'primary'
        want_enabled = src_btn.isEnabled()
        changed = False
        if self.hero_run_button.text() != want_text:
            self.hero_run_button.setText(want_text)
            changed = True
        if getattr(self.hero_run_button, '_icon_source', None) != want_icon:
            self.hero_run_button.set_icon(want_icon)
            changed = True
        if self.hero_run_button.property('variant') != want_variant:
            self.hero_run_button.set_variant(want_variant)
            changed = True
        if self.hero_run_button.isEnabled() != want_enabled:
            self.hero_run_button.setEnabled(want_enabled)
            changed = True
        status_text = status_map[mode].text().strip()
        want_status = status_text if status_text else ('正在自动运行…' if active else '')
        if self.hero_status.text() != want_status:
            self.hero_status.setText(want_status)
            changed = True
        want_box_vis = active or bool(status_text)
        if (not self.hero_status_box.isHidden()) != want_box_vis:
            self.hero_status_box.setVisible(want_box_vis)
            changed = True
        if changed:
            self._mark_snapshot_dirty()
        self.hero_dot.set_tone('success' if active else 'neutral')
        self.hero_dot.set_pulsing(active)
        any_active = any(btn.text() == '停止' for btn in (self.tower_button, self.matrix_button, self.wastes_button))
        target_interval = 500 if any_active else 2000
        if self.tower_timer.interval() != target_interval:
            self.tower_timer.setInterval(target_interval)

    def _apply_hero_summary_elide(self):
        lbl = getattr(self, 'hero_summary', None)
        if lbl is None:
            return
        full = self._hero_summary_full
        margins = lbl.contentsMargins()
        avail = lbl.width() - margins.left() - margins.right()
        if avail > 16:
            lbl.setText(lbl.fontMetrics().elidedText(full, Qt.TextElideMode.ElideRight, avail))
        else:
            lbl.setText(full)

    def _set_hero_summary(self, text: str):
        self._hero_summary_full = text or ''
        if hasattr(self, 'hero_summary'):
            self.hero_summary.setToolTip(self._hero_summary_full)
            self._apply_hero_summary_elide()

    def _refresh_hero_plan_summary(self, plan, download_count):
        if plan is None:
            return
        team_count = sum(1 for item in plan.rows if isinstance(item, TeamPick))
        copied_count = sum(1 for item in plan.rows if isinstance(item, CopiedRow))
        empty_count = sum(1 for item in plan.rows if not isinstance(item, (TeamPick, CopiedRow)))
        issues_count = sum(1 for item in plan.rows if isinstance(item, TeamPick) and item.issues)
        parts = [f'已排 {team_count} 队']
        if copied_count:
            parts.append(f'复写跳过 {copied_count} 层')
        if empty_count:
            parts.append(f'待挑人 {empty_count} 格')
        if download_count:
            parts.append(f'需下载 {download_count} 份轴')
        elif team_count and not empty_count:
            parts.append('所需轴本地就绪')
        elif not team_count and not copied_count and not empty_count:
            parts.append('暂无可排队伍')
        if issues_count:
            parts.append(f'{issues_count} 处手选提醒')
        self._set_hero_summary(' · '.join(parts))
        if issues_count:
            self._jump_kind = 'issue'
            self.hero_jump_button.setText('定位异常 →')
            self.hero_jump_button.setToolTip('滚到首个异常/手选提醒行并短暂高亮')
            set_style_property(self.hero_jump_button, 'tone', 'warning')
            self.hero_jump_button.setVisible(True)
            self.hero_summary.setCursor(Qt.CursorShape.PointingHandCursor)
        elif download_count:
            self._jump_kind = 'download'
            self.hero_jump_button.setText('定位待下载 →')
            self.hero_jump_button.setToolTip('滚到首个需下载的轴所在行并短暂高亮')
            set_style_property(self.hero_jump_button, 'tone', 'accent')
            self.hero_jump_button.setVisible(True)
            self.hero_summary.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self._jump_kind = None
            self.hero_jump_button.setVisible(False)
            self.hero_summary.setCursor(Qt.CursorShape.ArrowCursor)
        self.hero_download_button.setText(f'下载轴({download_count})')
        self.hero_download_button.setVisible(bool(download_count))
        self.hero_download_button.setEnabled(bool(download_count) and not self.busy)

    def _jump_to_plan_row(self, kind='auto'):
        if not self._ui_built or not self._plan_row_items:
            return -1
        if kind == 'auto':
            kind = self._jump_kind or 'issue'
        target = -1
        if kind == 'issue':
            target = next((i for i, d in enumerate(self._plan_rows_data) if d.get('has_issue')), -1)
        elif kind == 'download':
            target = next(
                (i for i, it in enumerate(self._plan_row_items)
                 if isinstance(it, TeamPick) and code_status(it.entry) == CODE_DOWNLOAD),
                -1,
            )
        if target < 0 and kind == 'issue':
            target = next(
                (i for i, it in enumerate(self._plan_row_items)
                 if isinstance(it, TeamPick) and code_status(it.entry) == CODE_DOWNLOAD),
                -1,
            )
        if target < 0:
            return -1
        self._plan_delegate.set_focused_row(target)
        self.plan_table.setCurrentCell(target, 0)
        rect = self.plan_table.visualRect(self.plan_table.model().index(target, 0))
        if rect.isValid():
            pt = self.plan_table.viewport().mapTo(self.view, QPoint(0, rect.center().y()))
            self.ensureVisible(0, max(0, pt.y()), 0, PLAN_ROW_HEIGHT)
        tone = 'warning' if self._plan_rows_data[target].get('has_issue') else 'accent'
        self._flash_plan_row(target, tone=tone)
        return target

    def _flash_plan_row(self, row: int, tone: str = 'accent'):
        self._flash_row = row
        self._flash_step = 0
        self._flash_tone = tone
        self._plan_delegate.set_flash(row, 1.0, tone=tone)
        if self._flash_timer is not None:
            self._flash_timer.start()

    def _tick_plan_flash(self):
        if not self._ui_built or self._flash_row < 0:
            if self._flash_timer is not None:
                self._flash_timer.stop()
            return
        self._flash_step += 1
        # 前 8 拍 (~256ms) 保持满高亮, 之后 20 拍 (~640ms) 平滑衰减到 0
        if self._flash_step <= 8:
            return
        progress = (self._flash_step - 8) / 20.0
        if progress >= 1.0:
            row = self._flash_row
            self._flash_row = -1
            if self._flash_timer is not None:
                self._flash_timer.stop()
            self._plan_delegate.set_flash(-1, 0.0, tone=self._flash_tone)
            self._plan_delegate._update_row(row)
            return
        self._plan_delegate.set_flash(self._flash_row, 1.0 - progress, tone=self._flash_tone)

    def _open_roster_from_empty(self):
        self._set_roster_collapsed(False)
        if hasattr(self, 'roster_search'):
            self.roster_search.line_edit.setFocus()

    def _check_default_wastes_levels(self):
        defaults = [lvl for lvl in (9, 10, 11, WASTES_ENDLESS) if lvl in self.level_checks]
        for lvl, chip in self.level_checks.items():
            chip.blockSignals(True)
            chip.setChecked(lvl in defaults)
            chip.blockSignals(False)
        self._on_levels_changed()

    def _fit_plan_table_height(self, table, visible_rows):
        header = table.horizontalHeader()
        header_h = max(header.height(), header.sizeHint().height()) or 32
        rows_h = sum(table.rowHeight(r) for r in range(visible_rows))
        target_h = max(180, header_h + rows_h + 2)
        if target_h != self._last_plan_table_h:
            self._last_plan_table_h = target_h
            table.setFixedHeight(target_h)

    def _settle_scroll_layout(self):
        # 仅刷新带子布局的关键容器(避免扫描数百叶子控件), 自底向上 flush 两拍保证 SettingRow/FlowLayout 收敛
        targets = []
        for attr in ('hero_card', 'hero_section', '_row_host', 'tower_box', 'wastes_box', 'plan_card', 'tower_card', 'matrix_card', 'wastes_card'):
            w = getattr(self, attr, None)
            if w is None or w.isHidden():
                continue
            targets.append(w)
            inner = getattr(w, 'widget', None)
            if isinstance(inner, QWidget) and not inner.isHidden():
                targets.append(inner)
            inner_card = getattr(w, 'card', None)
            if isinstance(inner_card, QWidget) and not inner_card.isHidden():
                targets.append(inner_card)
            if attr in ('tower_card', 'matrix_card', 'wastes_card'):
                for sg in w.findChildren(SettingGroup):
                    if not sg.isHidden():
                        targets.append(sg)
                        if sg.card is not None and not sg.card.isHidden():
                            targets.append(sg.card)
                for sr in w.findChildren(SettingRow):
                    if not sr.isHidden():
                        targets.append(sr)
        for w in reversed(targets):
            w_lay = w.layout()
            if w_lay is not None:
                w_lay.invalidate()
            QApplication.sendPostedEvents(w, QEvent.Type.LayoutRequest)
        lay = self.view.layout()
        vp = self.viewport()
        if vp.width() > 0 and lay is not None:
            for _ in range(2):
                lay.invalidate()
                lay.activate()
                need_h = lay.totalHeightForWidth(vp.width()) if lay.hasHeightForWidth() else lay.totalSizeHint().height()
                want_h = max(vp.height(), need_h)
                if self.view.width() != vp.width() or self.view.height() != want_h:
                    self.view.resize(vp.width(), want_h)
                QApplication.sendPostedEvents(self.view, QEvent.Type.LayoutRequest)
            lay.activate()
        QApplication.sendPostedEvents(self, QEvent.Type.LayoutRequest)

    def _mode_fade_rect(self):
        vp = self.viewport()
        anchor = getattr(self, 'hero_section', self.hero_card)
        top_y = max(0, anchor.mapTo(vp, QPoint(0, anchor.height())).y())
        # Snap odd logical Y up to an even pixel so 1.5x DPR maps to an exact physical pixel row.
        if top_y % 2:
            top_y += 1
        return QRect(0, top_y, vp.width(), max(0, vp.height() - top_y))

    def _on_mode_changed(self, mode):
        self.options['mode'] = mode
        self._mark_snapshot_dirty()
        overlay = getattr(self, '_mode_overlay', None)
        can_fade = (
            overlay is not None
            and self.isVisible()
            and not should_skip_motion(self)
            and self.viewport().width() > 0
            and self.viewport().height() > 0
        )
        old_rect = self._mode_fade_rect() if can_fade else QRect()
        out_pix = overlay.capture(old_rect, fill=theme.color('window')) if can_fade and old_rect.height() > 0 else None
        self.view.setUpdatesEnabled(False)
        try:
            self._sync_mode_options()
            # hero_card 在 _mode_overlay 覆盖区域上方, 保留环境光弹簧平滑过渡
            self._update_mode_view(animate_hero=True)
            self._replan()
            if mode == MODE_TOWER:
                self._refresh_tower_state()
            elif mode == MODE_MATRIX:
                self._refresh_matrix_state()
            elif mode == MODE_WASTES:
                self._refresh_wastes_state()
        finally:
            self.view.setUpdatesEnabled(True)
        if out_pix is not None:
            self._settle_scroll_layout()
            new_rect = self._mode_fade_rect()
            fade_top = max(old_rect.top(), new_rect.top())
            rect = QRect(0, fade_top, self.viewport().width(), max(0, self.viewport().height() - fade_top))
            if rect.height() > 0:
                in_pix = overlay.capture(rect, fill=theme.color('window'), reuse_midflight=False)
                if in_pix is not None:
                    crop_y = fade_top - old_rect.top()
                    if crop_y > 0 or out_pix.size() != in_pix.size():
                        dpr = max(1.0, float(out_pix.devicePixelRatio() or 1.0))
                        sy = max(0, min(out_pix.height() - 1, round(crop_y * dpr)))
                        sw = max(1, min(out_pix.width(), in_pix.width()))
                        sh = max(1, min(out_pix.height() - sy, in_pix.height()))
                        out_pix = out_pix.copy(0, sy, sw, sh)
                        out_pix.setDevicePixelRatio(dpr)
                    overlay.start(out_pix, in_pix, rect, duration_ms=260)

    def show_mode(self, mode):
        """首页右卡点齿轮、目标框跳过来时切到那个本的页签(跟手点页签一样存、重排)。"""
        if mode not in MODES:
            return
        if not self._ui_built:
            self._pending_mode = mode
            self.options['mode'] = mode
            self._ensure_ui_built()
            return
        if mode != self._current_mode():
            self.mode_tabs.set_current(mode)

    def showEvent(self, event):
        self._ensure_ui_built()
        super().showEvent(event)
        if self.catalog is None and not self.catalog_loading:
            self._mark_snapshot_dirty()
            self._load_catalog()
        elif not self.catalog_loading and not self.busy and self.catalog_stamp != workshop_cache_stamp():
            # 角色代码页打开工坊时更新了工坊索引缓存: 重读目录, 配队和悬停卡片跟上新索引
            self._mark_snapshot_dirty()
            self._load_catalog()
        mode = self._current_mode()
        if mode == MODE_TOWER:
            self._sync_tower_options()
            self._refresh_tower_state()
        elif mode == MODE_MATRIX:
            self._sync_matrix_options()
            self._refresh_matrix_state()
        else:
            self._sync_wastes_options()
            self._refresh_wastes_state()
        need_replan = False
        if self.wastes_cache is not None:  # 藏着的时候可能打过海墟: 读到的金色信物、抗性重读
            self.wastes_cache = None
            if mode == MODE_WASTES:
                need_replan = True
        if self.tower_cache is not None:  # 藏着的时候可能打过深塔: 读到的怪和干扰重读
            self.tower_cache = None
            if mode == MODE_TOWER:
                need_replan = True
        if need_replan and self.catalog is not None:
            # Defer replan until after the 260ms crossfade settles so it never stalls mid-fade.
            def _deferred_replan():
                import shiboken6
                if shiboken6.isValid(self) and self.isVisible():
                    self._replan()
            QTimer.singleShot(320, _deferred_replan)
        self.tower_timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        if not self._ui_built:
            return
        self.tower_timer.stop()
        if self._flash_timer is not None:
            self._flash_timer.stop()
        if hasattr(self, '_mode_overlay'):
            self._mode_overlay.clear()

    def _run_in_background(self, work, done):
        def runner():
            try:
                result, error = work(), None
            except Exception as e:  # noqa: BLE001 交回界面线程显示
                result, error = None, e
            self.background_done.emit(done, result, error)

        threading.Thread(target=runner, name='endgame_tab', daemon=True).start()

    def _load_catalog(self):
        self.catalog_loading = True
        # 建之前记: 建的时候缓存又被更新的话, 下次回到这页还会再读一次
        self.catalog_stamp = workshop_cache_stamp()
        self._set_status('正在读轴目录…')

        def done(result, error):
            self.catalog_loading = False
            if error is not None:
                logger.error('endgame: build catalog failed', error)
                msg = f'读轴目录出错: {error}'
                self._set_status(msg)
                self._set_hero_summary(msg)
                return
            self.catalog = result
            self._replan()

        self._run_in_background(build_catalog, done)

    def _set_status(self, text):
        """配队表上面那行: 只在读目录、拉索引、下载、出错、还没拉过工坊索引时有字, 平时藏起来。"""
        if self.catalog_label.text() != text or self.catalog_label.isHidden() == bool(text):
            self._mark_snapshot_dirty()
        self.catalog_label.setText(text)
        self.catalog_label.setVisible(bool(text))

    @staticmethod
    def _catalog_summary():
        return '' if load_cached_workshop_codes() or legacy_cached_codes() else '还没拉过工坊索引, 点「刷新索引」'

    def _replan(self):
        if not self._ui_built or self.catalog is None:
            return
        try:
            mode, roster, options = self._current_mode(), self._roster(), self._plan_options()
            self.plan = plan_mode(mode, self.catalog, roster, options)
            self.suggested = suggested_picks(mode, self.catalog, roster, options, self.plan)
        except Exception as e:  # noqa: BLE001 配队出错只影响这页显示
            logger.error('endgame: plan failed', e)
            msg = f'配队出错: {e}'
            self._set_status(msg)
            self._set_hero_summary(msg)
            return
        self._set_status(self._catalog_summary())
        self._show_plan(self.plan)

    def prepare_for_snapshot(self):
        """Idle-warmup hook: build lazy UI, load local catalog and settle layout so first switch hits cache."""
        self._ensure_ui_built()
        if self.catalog is None and not self.catalog_loading:
            try:
                self.catalog = build_catalog()
                self.catalog_stamp = workshop_cache_stamp()
                self._replan()
            except Exception:
                return False
        mode = self._current_mode()
        if mode == MODE_TOWER:
            self._sync_tower_options()
        elif mode == MODE_MATRIX:
            self._sync_matrix_options()
        else:
            self._sync_wastes_options()
        self.view.ensurePolished()
        return self.catalog is not None

    def _show_plan(self, plan):
        table = self.plan_table
        self.axis_picker.close_popover()
        self.team_picker.close_popover()
        self.buff_picker.close_popover()
        if hasattr(self, 'row_drag'):
            self.row_drag.cancel()
        self._buff_titles = {}  # 增幅回路卡名(打本时读到的), 每次重建表重读
        self._plan_rows_data = []
        self._plan_row_items = list(plan.rows)
        if hasattr(self, '_plan_delegate'):
            self._plan_delegate.reset_interaction()
        allocated_rows = table.rowCount()
        new_row_count = len(plan.rows)
        is_empty = (new_row_count == 0)
        table.setUpdatesEnabled(False)
        try:
            if new_row_count > allocated_rows:
                table.setRowCount(new_row_count)
            for row in range(max(allocated_rows, new_row_count)):
                should_hide = row >= new_row_count
                if table.isRowHidden(row) != should_hide:
                    table.setRowHidden(row, should_hide)
            for row, item in enumerate(plan.rows):
                is_last = row == new_row_count - 1
                if isinstance(item, CopiedRow):
                    fatigue = f'每人扣 {item.cost} 点疲劳' if item.members else ''
                    notes = [part for part in (fatigue, item.note) if part]
                    data = {
                        'kind': 'copied',
                        'slot_text': item.slot,
                        'slot_tag': '',
                        'slot_tag_role': 'muted',
                        'has_issue': False,
                        'members': item.members,
                        'team_text': team_zh(item.members) if item.members else '没填',
                        'axis_text': '复写（不用打）',
                        'pill_text': '复写',
                        'pill_role': 'muted',
                        'sub_note': f'扣 {item.cost} 疲劳' if item.members and item.cost else '',
                        'tips': {'slot': '\n'.join(notes), 'team': '\n'.join(notes),
                                 'axis': '\n'.join(notes), 'status': '\n'.join(notes)},
                        'is_last': is_last,
                    }
                    want_h = COPIED_ROW_HEIGHT
                else:
                    data = self._build_plan_row_data(plan, item, is_last, row_index=row)
                    want_h = PLAN_ROW_HEIGHT
                self._plan_rows_data.append(data)
                for column in range(len(PLAN_COLUMNS)):
                    cell = table.item(row, column)
                    if cell is None:
                        cell = QTableWidgetItem()
                        table.setItem(row, column, cell)
                table.item(row, 0).setData(PLAN_ROW_DATA_ROLE, data)
                if table.rowHeight(row) != want_h:
                    table.setRowHeight(row, want_h)
            self._fit_plan_table_height(table, new_row_count)
        finally:
            table.setUpdatesEnabled(True)
        table.setVisible(not is_empty)
        if hasattr(self, 'plan_empty'):
            if is_empty:
                roster = self._roster()
                owned_count = len(roster.owned_classes()) + len(roster.owned_rover_forms())
                no_wastes_levels = (plan.mode == MODE_WASTES and not wastes_level_picks(self.options))
                if no_wastes_levels:
                    self.plan_empty.set_title('还没勾选要打的海域层')
                    self.plan_empty.set_subtitle('勾上要挑战的层数后会自动排好上下半配队')
                elif owned_count == 0:
                    self.plan_empty.set_title('还没选择可用角色')
                    self.plan_empty.set_subtitle('展开「用人」勾上你拥有的角色和共鸣链')
                else:
                    self.plan_empty.set_title('当前条件没有排上队伍')
                    self.plan_empty.set_subtitle('可以展开「用人」补选角色，或刷新工坊索引后再试')
                self.empty_levels_btn.setVisible(no_wastes_levels)
            self.plan_empty.setVisible(is_empty)
        if hasattr(self, '_plan_delegate'):
            if self._plan_delegate.focused_row >= new_row_count:
                self._plan_delegate.set_focused_row(new_row_count - 1)
            mode_active = (
                (plan.mode == MODE_TOWER and self.tower_button.text() == '停止')
                or (plan.mode == MODE_MATRIX and self.matrix_button.text() == '停止')
                or (plan.mode == MODE_WASTES and self.wastes_button.text() == '停止')
            )
            if mode_active:
                self._plan_delegate.set_active_row(
                    self._match_active_plan_row(plan.mode, self._last_task_info.get(plan.mode) or {})
                )
            else:
                self._plan_delegate.set_active_row(-1)
        table.viewport().update()
        if hasattr(self, 'row_drag'):
            self.row_drag.refresh()
        prefix = f'{plan.mode}|'
        manual = (list(self._manual_picks()) + list(self._manual_teams())
                  + list(matrix_aids(self.options)) + list(wastes_token_picks(self.options)))
        manual_count = len({slot for slot in manual if slot.startswith(prefix) and self._visible_slot(slot)})
        counts = [sub for sub in self._matrix_counts() if matrix_stable(self.options) or sub != MATRIX_STABLE]
        self.auto_button.setText(f'全部改回自动({manual_count})' if manual_count else '全部改回自动')
        self.auto_button.setEnabled(bool(manual_count) or (plan.mode == MODE_MATRIX and bool(counts)))
        self.excluded_button.setText(f'看不能用的轴({len(plan.excluded)})' if not self.excluded_pane.is_expanded()
                                     else f'收起不能用的轴({len(plan.excluded)})')
        self._pending_excluded = tuple(plan.excluded)
        if self.excluded_pane.is_expanded():
            self._rebuild_excluded_table()
        self._mark_snapshot_dirty()
        download = [entry for entry in plan.entries_in_use() if code_status(entry) == CODE_DOWNLOAD]
        self._refresh_hero_plan_summary(plan, len(download))

    def _build_plan_row_data(self, plan, item, is_last, row_index=-1):
        notes = self._row_notes(plan, item) if isinstance(item, TeamPick) else [item.reason]
        raw_slot = item.slot
        draggable = (row_index >= 0 and self._drag_rows(row_index) is not None)
        slot_tag = ''
        slot_tag_role = 'muted'
        if not is_auto(self.options, self._current_mode()):
            slot = slot_id(item.key)
            if self._manual_picks().get(slot) == NATIVE_PICK:
                slot_tag = '原代码'
            elif (isinstance(item, TeamPick) and item.manual) or slot in self._manual_teams():
                slot_tag = '手选'
                slot_tag_role = 'accent'
        slot_tips = []
        if isinstance(item, TeamPick):
            slot_tips.extend(item.issues)
            effect = self._tower_effects().get(slot_id(item.key)) if plan.mode == MODE_TOWER else None
            if effect is not None:
                slot_tips.append(effect.summary())
        slot_tips.extend(n for n in notes if n not in slot_tips)
        if draggable:
            slot_tips.append('按住这一行拖动换位置')
        notes_tip = '\n'.join(notes)

        stored = self._manual_picks().get(slot_id(item.key))
        if not isinstance(item, TeamPick):
            return {
                'kind': 'empty',
                'slot_text': raw_slot,
                'slot_tag': slot_tag,
                'slot_tag_role': slot_tag_role,
                'has_issue': False,
                'draggable': draggable,
                'order': (),
                'rover_form': None,
                'team_text': '点此挑三个人',
                'axis_text': '原代码 · 没排上队' if stored == NATIVE_PICK else '自动',
                'has_buff': False,
                'buff_text': '',
                'buff_enabled': False,
                'buff_is_default': True,
                'pill_text': '待挑人',
                'pill_role': 'warning',
                'sub_note': item.reason if item.reason else '',
                'tips': {'slot': notes_tip, 'team': '这格没排上队, 点开自己挑三个人',
                         'axis': '这格没排上队, 先在上方挑人', 'buff': '', 'status': notes_tip},
                'is_last': is_last,
            }

        entry = item.entry
        team_text = team_zh(item.order, entry.rover_form, entry.play_modes)
        team_tips = [self._chain_tip(item.order, entry.rover_form)]
        suggested = self.suggested.get(item.key)
        if suggested is not None and not same_team(suggested.entry, entry.members, entry.rover_form):
            own = suggested.entry
            team_tips.append(f'原程序建议: {team_zh(suggested.order, own.rover_form, own.play_modes)}')
        team_tips.append('点击换人')

        picked = item.candidate
        if stored == NATIVE_PICK:
            axis_label = '原代码（不用轴）'
        elif stored:
            axis_label = axis_text(picked.entry)
        else:
            axis_label = f'自动 · {axis_text(picked.entry)}'
        axis_count = len(self._team_axes(picked.entry))
        if axis_count > 1 and stored != NATIVE_PICK:
            axis_label += f'  · 共 {axis_count} 份'
        axis_tip = self._choice_tip(picked)

        status = code_status(entry)
        if item.issues:
            pill_text, pill_role = ('需下载' if status == CODE_DOWNLOAD else '需处理'), 'warning'
        elif status == CODE_DOWNLOAD:
            pill_text, pill_role = '需下载', 'accent'
        elif status == CODE_LIVE:
            pill_text, pill_role = '本地生效', 'success'
        elif status == CODE_VARIANT:
            pill_text, pill_role = '本地存档', 'success'
        else:
            pill_text, pill_role = kind_text(entry), 'muted'

        if item.issues:
            raw_issue = item.issues[0]
            if '指定的轴现在用不了' in raw_issue:
                sub_note = '指定轴不可用'
            elif '疲劳不够' in raw_issue or '疲劳不足' in raw_issue:
                sub_note = '疲劳不足'
            else:
                sub_note = raw_issue
        elif item.cost:
            sub_note = f'扣 {item.cost} 疲劳'
        elif item.warnings:
            sub_note = item.warnings[0]
        elif len(notes) > 0:
            sub_note = notes[0]
        else:
            sub_note = ''

        has_buff = item.key[0] in (MODE_MATRIX, MODE_WASTES)
        buff_text, buff_tip, buff_enabled, buff_is_default, buff_members = '', '', False, True, ()
        if item.key[0] == MODE_MATRIX:
            sub = item.key[1]
            if sub not in self._buff_titles:
                self._buff_titles[sub] = load_titles(sub)
            titles = self._buff_titles[sub]
            bkey = team_key(sub, item.candidate.members, item.entry.rover_form)
            bstored = stored_choices(self.options).get(bkey)
            if isinstance(bstored, int) and bstored > 0:
                tname = titles[bstored - 1] if bstored <= len(titles) else ''
                buff_text = f'{bstored} {tname}' if tname else f'第 {bstored} 个'
                buff_is_default = False
            elif bstored:
                buff_text = f'{bstored}'
                buff_is_default = False
            else:
                buff_text = '默认'
            buff_enabled = True
            buff_tip = '这队选哪张增幅回路; 默认: 全自动分析按模态和伤害构成挑, 按配队表用「自动矩阵」里设的第几个'
            if sub == MATRIX_SINGULARITY and not is_auto(self.options, MODE_MATRIX):
                offered = plan.aids.get(item.key) if plan is not None else None
                if offered:
                    buff_text = AID_TITLE
                    buff_members = tuple(offered)
                    buff_is_default = False
                    buff_tip = ('献祭' + '、'.join(member_zh(name) for name in offered)
                                + f', 这队伤害提升 {round((AID_GAIN - 1) * 100)}%\n点开再选一次「{AID_TITLE}」换人')
                else:
                    buff_tip += f'\n{AID_TITLE}: 献祭三个限定五星, 这队伤害提升 {round((AID_GAIN - 1) * 100)}%, 每期 {AID_USES} 次'
        elif item.key[0] == MODE_WASTES:
            slot = slot_id(item.key)
            auto_name = item.token.name if item.token is not None else '不换'
            tokens = token_catalog(self._wastes_cache()[0])
            wstored = wastes_token_picks(self.options).get(slot, TOKEN_AUTO)
            if wstored:
                found = find_token(wstored, tokens)
                buff_text = found.name if found is not None else pick_label(wstored)
                buff_is_default = False
            else:
                buff_text = f'自动 · {auto_name}'
            buff_enabled = not is_auto(self.options, MODE_WASTES)
            tip_parts = [token_tip(item.token)] if item.token is not None else []
            buff_tip = '\n'.join(tip_parts + ['金色、紫色一期每个只能用 2 次, 自动挑的时候难的层先用'])

        return {
            'kind': 'team',
            'slot_text': raw_slot,
            'slot_tag': slot_tag,
            'slot_tag_role': slot_tag_role,
            'has_issue': bool(item.issues),
            'draggable': draggable,
            'order': item.order,
            'rover_form': entry.rover_form,
            'team_text': team_text,
            'axis_text': axis_label,
            'has_buff': has_buff,
            'buff_text': buff_text,
            'buff_members': buff_members,
            'buff_enabled': buff_enabled,
            'buff_is_default': buff_is_default,
            'pill_text': pill_text,
            'pill_role': pill_role,
            'sub_note': sub_note,
            'tips': {
                'slot': '\n'.join(slot_tips),
                'team': '\n'.join(team_tips),
                'axis': axis_tip,
                'buff': buff_tip,
                'status': f'{kind_text(entry)} · {code_status_label(entry)}' + (f'\n{notes_tip}' if notes_tip else ''),
            },
            'is_last': is_last,
        }

    def _hit_plan_zone(self, pos):
        table = self.plan_table
        index = table.indexAt(pos)
        if not index.isValid():
            return None, None, QRect()
        row, col = index.row(), index.column()
        if not 0 <= row < len(self._plan_rows_data):
            return None, None, QRect()
        data = self._plan_rows_data[row]
        rect = table.visualRect(index)
        zones = _plan_sub_rects(col, rect, data)
        for name, sub_rect in zones.items():
            if sub_rect.contains(pos):
                if name == 'buff' and not data.get('buff_enabled', True):
                    return row, 'buff_disabled', sub_rect
                return row, name, sub_rect
        if col == 0:
            return row, 'slot', rect
        if col == STATUS_COLUMN:
            return row, 'status', rect
        return row, None, rect

    def _position_anchor(self, rect):
        self._anchor_proxy.setGeometry(rect)
        return self._anchor_proxy

    def _open_buff_picker(self, anchor, item):
        if item.key[0] == MODE_MATRIX:
            sub = item.key[1]
            if sub not in self._buff_titles:
                self._buff_titles[sub] = load_titles(sub)
            titles = self._buff_titles[sub]
            bkey = team_key(sub, item.candidate.members, item.entry.rover_form)
            stored = stored_choices(self.options).get(bkey)
            entries = [('默认', None, '按默认规则选增幅回路')]
            for position in range(1, BUFF_COUNT + 1):
                tname = titles[position - 1] if position <= len(titles) else ''
                entries.append((f'{position} {tname}' if tname else f'第 {position} 个', tname or position, ''))
            if stored and not isinstance(stored, int) and all(e[1] != stored for e in entries if e != ('sep',)):
                entries.append((f'{stored}（这期没有）', stored, ''))
            current_val = stored
            if isinstance(stored, int) and not isinstance(stored, bool) and 1 <= stored <= len(titles) and titles[stored - 1]:
                current_val = titles[stored - 1]
            if sub == MATRIX_SINGULARITY and not is_auto(self.options, MODE_MATRIX):
                offered = self.plan.aids.get(item.key) if self.plan is not None else None
                entries.append(('sep',))
                if offered:
                    entries.append((
                        f'{AID_TITLE}（点击换人）', AID_CHOICE,
                        '当前献祭: ' + '、'.join(member_zh(name) for name in offered),
                    ))
                    current_val = AID_CHOICE
                else:
                    entries.append((
                        f'{AID_TITLE}…', AID_CHOICE,
                        f'献祭三个限定五星, 这队伤害提升 {round((AID_GAIN - 1) * 100)}%, 每期 {AID_USES} 次',
                    ))
            self.buff_picker.open_for(
                anchor, f'{item.slot} · 增幅回路', entries, current_val,
                lambda val, k=bkey, it=item: self._on_buff_picked(k, val, it), width=280,
            )
        elif item.key[0] == MODE_WASTES:
            if self._manual_blocked():
                return
            slot = slot_id(item.key)
            auto_name = item.token.name if item.token is not None else '不换'
            tokens = token_catalog(self._wastes_cache()[0])
            stored = wastes_token_picks(self.options).get(slot, TOKEN_AUTO)
            entries = [(f'自动 · {auto_name}', TOKEN_AUTO, '配队时按伤害构成自动挑')]
            tier = None
            current_val = stored
            matched = False
            for token in tokens:
                if token.tier == TOKEN_GOLD and not token.title:
                    continue
                if token.tier != tier:
                    entries.append(('sep',))
                    tier = token.tier
                entries.append((token.name, token.name, token_tip(token)))
                if token.name == stored:
                    matched = True
            if stored and not matched:
                found = find_token(stored, tokens)
                if found is not None:
                    current_val = found.name
                else:
                    entries.append((f'{pick_label(stored)}（这期没有）', stored, ''))
            self.buff_picker.open_for(
                anchor, f'{item.slot} · 选择信物', entries, current_val,
                lambda val, s=slot: self._on_token_changed(s, val), width=300,
            )

    def _on_buff_picked(self, key, value, item=None):
        if value == AID_CHOICE and item is not None:
            QTimer.singleShot(0, lambda it=item: self._pick_aid(it))
            return
        self._on_buff_changed(key, value)
        if item is not None and slot_id(item.key) in matrix_aids(self.options):
            self._drop_aid(slot_id(item.key))
        self._replan()

    def _pick_aid(self, item):
        """「增幅」选了算力支援: 弹窗挑献祭谁。定了就把这队记成手选(献祭的人是给这队留的); 取消不动。"""
        plan = self.plan
        if plan is None or self._row_for(item.key) is not item:
            return
        picked = self._ask_aid(plan, item)
        if picked:
            self._pin_team(item.key)
            self._save_aids({slot_id(key): names for key, names in plan.aids.items()} | {slot_id(item.key): picked})
            self._replan()

    def _ask_aid(self, plan, item):
        """弹窗挑这队献祭哪三个人; 取消、次数用完了返回 ()。"""
        others = [key for key in sorted(plan.aids) if key != item.key]
        if len(others) >= AID_USES:
            taken = '、'.join(str(key[2]) for key in others)
            show_toast(self.window(), f'{AID_TITLE}每期只能用 {AID_USES} 次, 第 {taken} 队已经选了', title='没改')
            return ()
        blocked, used = {}, {}
        for row in plan.picks:
            if row.key[1] != MATRIX_SINGULARITY:
                continue
            where = '这队自己要用' if row.key == item.key else f'第 {row.key[2]} 队手选了' if row.manual else ''
            for name in row.entry.members:
                if where:
                    blocked[name] = where
                else:
                    used[name] = f'第 {row.key[2]} 队'
        blocked |= {name: f'给第 {key[2]} 队献祭了' for key in others for name in plan.aids[key]}
        from src.gui.MatrixAidDialog import AidPickDialog
        dialog = AidPickDialog(self, f'第 {item.key[2]} 队', self.book, self._roster().owned_classes(),
                               plan.aids.get(item.key, ()), blocked, used)
        try:
            return dialog.members if dialog.exec() else ()
        finally:
            dialog.deleteLater()

    def _save_aids(self, aids):
        self.options['matrix_aids'] = {slot: list(names) for slot, names in aids.items()}

    def _drop_aid(self, slot):
        aids = matrix_aids(self.options)
        if aids.pop(slot, None):
            self._save_aids(aids)

    def _update_plan_hover(self, row, zone):
        dlg = getattr(self, '_plan_delegate', None)
        if dlg is None:
            return
        clickable = zone in ('team', 'axis', 'buff')
        draggable = (row is not None and self._drag_rows(row) is not None)
        new_hover = (row, zone) if clickable else ((row, None) if draggable else (None, None))
        if new_hover != dlg.hover:
            dlg.set_hover(new_hover)
            if clickable:
                cursor = Qt.CursorShape.PointingHandCursor
            elif draggable:
                cursor = Qt.CursorShape.OpenHandCursor
            else:
                cursor = Qt.CursorShape.ArrowCursor
            self.plan_table.viewport().setCursor(cursor)

    def _open_plan_row_picker(self, row: int, zone: str):
        if not (0 <= row < len(self._plan_row_items)):
            return False
        item = self._plan_row_items[row]
        data = self._plan_rows_data[row]
        if data.get('kind') == 'copied':
            return False
        idx = self.plan_table.model().index(row, TEAM_COLUMN)
        rect = self.plan_table.visualRect(idx)
        zones = _plan_sub_rects(TEAM_COLUMN, rect, data)
        sub_rect = zones.get(zone, rect)
        anchor = self._position_anchor(sub_rect)
        if zone == 'team':
            self._open_team_picker(anchor, item)
            return True
        if zone == 'axis':
            self._open_axis_picker(anchor, item)
            return True
        return False

    def _build_plan_context_menu(self, row: int):
        if not (0 <= row < len(self._plan_row_items)):
            return None
        item = self._plan_row_items[row]
        data = self._plan_rows_data[row]
        is_copied = isinstance(item, CopiedRow) or data.get('kind') == 'copied'
        is_auto_mode = is_auto(self.options, self._current_mode())
        slot = '' if is_copied else slot_id(item.key)
        picks = self._manual_picks()
        teams = self._manual_teams()
        has_manual = (not is_copied) and (slot in picks or slot in teams)
        is_native = (not is_copied) and (picks.get(slot) == NATIVE_PICK)
        can_edit = (not is_copied) and (not is_auto_mode) and (self.plan is not None)
        if isinstance(item, TeamPick):
            copy_name = team_zh(item.order, item.entry.rover_form, item.entry.play_modes)
        elif isinstance(item, CopiedRow) and item.members:
            copy_name = team_zh(item.members)
        else:
            copy_name = ''

        menu = QMenu(self)
        act_team = menu.addAction(icon('users'), '换队伍')
        act_team.setEnabled(can_edit)
        act_team.triggered.connect(lambda: self._open_plan_row_picker(row, 'team'))

        act_axis = menu.addAction(icon('tasks'), '换轴')
        act_axis.setEnabled(can_edit)
        act_axis.triggered.connect(lambda: self._open_plan_row_picker(row, 'axis'))

        act_native = menu.addAction(icon('code'), '改用原代码')
        act_native.setEnabled(can_edit and not is_native)
        if not is_copied:
            act_native.triggered.connect(lambda: self._on_pick_chosen(item.key, NATIVE_PICK))

        act_reset = menu.addAction(icon('reset'), '此格交回自动')
        act_reset.setEnabled(can_edit and has_manual)
        if not is_copied:
            act_reset.triggered.connect(lambda: self._on_team_chosen(item.key, ''))

        menu.addSeparator()
        act_copy = menu.addAction(icon('file'), '复制队名')
        act_copy.setEnabled(bool(copy_name))
        if copy_name:
            def _copy(name=copy_name):
                cb = QGuiApplication.clipboard()
                if cb is not None:
                    cb.setText(name)
                show_toast(self.window(), f'已复制：{name}', title='复制好了', tone='success')
            act_copy.triggered.connect(_copy)

        if not is_copied and item.key[0] == MODE_MATRIX:
            act_del = menu.addAction(icon('trash'), '矩阵删掉这队')
            act_del.setEnabled(can_edit and self._matrix_rows(item.key[1]) > 1)
            act_del.triggered.connect(lambda: self._on_team_removed(item.key))
        return menu

    def _on_plan_context_menu(self, pos):
        table = getattr(self, 'plan_table', None)
        if table is None:
            return
        index = table.indexAt(pos)
        if not index.isValid():
            return
        row = index.row()
        self._plan_delegate.set_focused_row(row)
        table.setCurrentCell(row, 0)
        menu = self._build_plan_context_menu(row)
        if menu is None:
            return
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        menu.popup(table.viewport().mapToGlobal(pos))

    def _move_plan_focus(self, step: int):
        count = len(self._plan_row_items)
        if count <= 0:
            return
        cur = self._plan_delegate.focused_row
        if 0 <= cur < count:
            target = max(0, min(count - 1, cur + step))
        else:
            target = 0 if step >= 0 else count - 1
        self._plan_delegate.set_focused_row(target)
        self.plan_table.setCurrentCell(target, 0)
        rect = self.plan_table.visualRect(self.plan_table.model().index(target, 0))
        if rect.isValid():
            pt = self.plan_table.viewport().mapTo(self.view, QPoint(0, rect.center().y()))
            self.ensureVisible(0, max(0, pt.y()), 0, PLAN_ROW_HEIGHT)

    def eventFilter(self, watched, event):
        if watched is getattr(self, 'hero_summary', None):
            etype = event.type()
            if etype == QEvent.Type.Resize:
                self._apply_hero_summary_elide()
                return False
            if etype == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                if self._jump_kind is not None:
                    self._jump_to_plan_row('auto')
                    return True
        if watched is getattr(self, 'roster_preview', None):
            if event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                self._set_roster_collapsed(False)
                return True
        table = getattr(self, 'plan_table', None)
        if table is not None and watched is table:
            etype = event.type()
            dlg = self._plan_delegate
            if etype == QEvent.Type.FocusIn:
                if dlg.focused_row < 0 and self._plan_row_items:
                    first = next(
                        (i for i, d in enumerate(self._plan_rows_data) if d.get('kind') != 'copied'),
                        0,
                    )
                    dlg.set_focused_row(first)
                    table.setCurrentCell(first, 0)
                else:
                    dlg._update_row(dlg.focused_row)
            elif etype == QEvent.Type.FocusOut:
                dlg._update_row(dlg.focused_row)
            elif etype == QEvent.Type.KeyPress:
                key = event.key()
                if key == Qt.Key.Key_Down:
                    self._move_plan_focus(1)
                    return True
                if key == Qt.Key.Key_Up:
                    self._move_plan_focus(-1)
                    return True
                if key == Qt.Key.Key_Home and self._plan_row_items:
                    dlg.set_focused_row(0)
                    table.setCurrentCell(0, 0)
                    return True
                if key == Qt.Key.Key_End and self._plan_row_items:
                    last = len(self._plan_row_items) - 1
                    dlg.set_focused_row(last)
                    table.setCurrentCell(last, 0)
                    return True
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    self._open_plan_row_picker(dlg.focused_row, 'team')
                    return True
                if key == Qt.Key.Key_Space:
                    self._open_plan_row_picker(dlg.focused_row, 'axis')
                    return True
        if table is not None and watched is table.viewport():
            etype = event.type()
            dlg = self._plan_delegate
            if etype == QEvent.Type.MouseMove:
                row, zone, _r = self._hit_plan_zone(event.position().toPoint())
                self._update_plan_hover(row, zone)
            elif etype == QEvent.Type.Leave:
                self._update_plan_hover(None, None)
                if dlg.pressed != (None, None):
                    dlg.pressed = (None, None)
                    watched.update()
            elif etype == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                row, zone, _r = self._hit_plan_zone(event.position().toPoint())
                if row is not None:
                    dlg.set_focused_row(row)
                    table.setCurrentCell(row, 0)
                if zone in ('team', 'axis', 'buff'):
                    dlg.pressed = (row, zone)
                    watched.update(table.visualRect(table.model().index(row, 0)).adjusted(0, 0, table.width(), 0))
                    return True
            elif etype == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                prev_press = dlg.pressed
                if prev_press != (None, None):
                    dlg.pressed = (None, None)
                    pr = prev_press[0]
                    if 0 <= pr < table.rowCount():
                        watched.update(table.visualRect(table.model().index(pr, 0)).adjusted(0, 0, table.width(), 0))
                    row, zone, rect = self._hit_plan_zone(event.position().toPoint())
                    if (row, zone) == prev_press and 0 <= row < len(self._plan_row_items):
                        item = self._plan_row_items[row]
                        anchor = self._position_anchor(rect)
                        if zone == 'team':
                            self._open_team_picker(anchor, item)
                        elif zone == 'axis':
                            self._open_axis_picker(anchor, item)
                        elif zone == 'buff':
                            self._open_buff_picker(anchor, item)
                    return True
            elif etype == QEvent.Type.ToolTip:
                row, zone, _r = self._hit_plan_zone(event.pos())
                if row is not None and 0 <= row < len(self._plan_rows_data):
                    tips = self._plan_rows_data[row].get('tips', {})
                    key = 'buff' if zone in ('buff', 'buff_disabled') else (zone or 'status')
                    tip = tips.get(key) or tips.get('status') or ''
                    if tip:
                        QToolTip.showText(event.globalPos(), tip, watched)
                    else:
                        QToolTip.hideText()
                else:
                    QToolTip.hideText()
                return True
        return super().eventFilter(watched, event)

    def _chains(self, members, rover_form=None):
        """按号位的命座, 如 '2·0·?链'(? = 没填)。"""
        values = (self.book.chain(name, rover_form) for name in members)
        return '·'.join('?' if chain is None else str(chain) for chain in values) + '链'

    def _chain_tip(self, members, rover_form=None, label='命座'):
        parts = []
        for name in members:
            chain = self.book.chain(name, rover_form)
            parts.append(f'{member_zh(name, rover_form)} ' + ('没填命座' if chain is None else f'{chain}链'))
        return f'{label}: ' + '、'.join(parts)

    def _row_notes(self, plan, item):
        """提示那格: 有问题的(疲劳不够、重人、指定的没了)在前, 再是扣多少疲劳、要注意的、提示。"""
        entry = item.entry
        notes = list(item.issues)
        if item.cost:
            notes.append(f'每人扣 {item.cost} 点疲劳')
        notes += list(item.warnings) + list(item.all_hints)
        suggested = self.suggested.get(item.key)
        slot = slot_id(item.key)
        own_pick = slot in self._manual_picks() or slot in self._manual_teams()  # 这格自己选过(含「原代码」)
        if not own_pick and suggested is not None \
                and not same_team(suggested.entry, entry.members, entry.rover_form):
            notes.append('别的格子手选了, 这格跟着换了')
        if item.manual and not entry.runs_custom_code:
            unusable = sum(1 for candidate in plan.excluded
                           if same_team(candidate.entry, entry.members, entry.rover_form))
            if unusable:
                notes.append(f'这队有 {unusable} 份轴用不了(看「不能用的轴」)')
        return notes

    def _manual_blocked(self):
        """全自动分析不看手选: 点了要挑的格子只提示一下。"""
        if not is_auto(self.options, self._current_mode()):
            return False
        show_toast(self.window(), '全自动分析不看手选的, 要自己挑先把打法换回「按配队表」', title='没改')
        return True

    def _open_team_picker(self, anchor, item=None, key=None, label=None):
        """打开选人面板: item = 配队表的一行(也可以不给行, 给 key 和 label)。"""
        plan = self.plan
        if plan is None or self._manual_blocked():
            return
        if item is not None:
            key, label = item.key, item.slot
        current = []
        if isinstance(item, TeamPick):
            current = [member_unit(name, item.entry.rover_form) for name in item.order]
        slot = slot_id(key)
        picked = slot in self._manual_picks() or slot in self._manual_teams()
        deletable = key[0] == MODE_MATRIX and self._matrix_rows(key[1]) > 1
        self.team_picker.open_for(anchor, key, label, self._team_units(), current, self._team_choices(plan),
                                  self._used_elsewhere(plan, key), self._unit_tip, picked, deletable,
                                  screen_ratio(self))

    def _team_units(self):
        """选人面板里能挑的人: 用人里勾的人, 漂泊者按形态分开; 顺序和「用人」那里一样(漂泊者在前, 新角色在前)。"""
        roster = self._roster()
        rank = release_rank()
        infos = all_characters()
        names = sorted((name for name in roster.owned_classes() if name != ROVER and name in infos),
                       key=lambda name: (-rank.get(name, 0), name))
        return [(ROVER, form) for form in roster.owned_rover_forms()] + [(name, None) for name in names]

    def _unit_tip(self, unit):
        name, form = unit
        chain = self.book.chain(name, form)
        return f'{member_zh(name, form)} · ' + ('没填命座' if chain is None else f'{chain}链')

    def _used_elsewhere(self, plan, key):
        """同一批位置里被占了的人 {类名: 「哪一格在用」}: 矩阵稳态、奇点各算各的(奶位有两点疲劳, 用满两次才标),
        给算力支援献祭的也标; 海墟每层的上下半; 深塔按疲劳能重复上, 不标。"""
        if key[0] == MODE_TOWER:
            return {}
        group = key[:2]
        used, uses = {}, Counter()
        for row in plan.picks:
            if row.key != key and row.key[:len(group)] == group:
                for name in row.entry.members:
                    used.setdefault(name, f'{row.slot}在用')
                    uses[name] += 1
        if key[0] == MODE_MATRIX:
            used = {name: slot for name, slot in used.items() if uses[name] >= matrix_stamina(name)}
            if key[1] == MATRIX_SINGULARITY:
                used |= {name: f'给第 {to[2]} 队献祭' for to, names in plan.aids.items() for name in names}
        return used

    def _local_team_rows(self, plan):
        """「现成的队」里的本地配队: configs/custom_teams 和存档里的队, 「用人」里三个人都有的才列。

        行上带着本地那份代码的 id(axis), 点了这行这格就钉住它 —— 不钉的话自动可能挑工坊里分更高的那份,
        这行就名不副实了。刷图轴、这次用不了的轴(进阶没开、命座不够)都不列, 免得点了又换回自动。"""
        roster = self._roster()
        excluded = {axis_id(candidate.entry) for candidate in plan.excluded}
        if self.catalog is None or self._local_entries[0] is not self.catalog:
            try:
                self._local_entries = (self.catalog, local_entries())
            except Exception as e:  # noqa: BLE001 本地存档读不了就不列本地配队
                logger.warning(f'endgame: list local entries failed: {e}')
                self._local_entries = (self.catalog, [])
        groups = {}
        for entry in self._local_entries[1]:
            if entry.kind == KIND_FARM or axis_id(entry) in excluded:
                continue
            form = entry.rover_form if ROVER in entry.members else None
            if ROVER in entry.members and form is None:  # 认不出漂泊者形态的存不了「用谁」
                continue
            if not all(roster.has(name, form) for name in entry.members):
                continue
            if any(roster.chain(name, form) is not None and roster.chain(name, form) < need
                   for name, need in entry.chain_reqs.items()):
                continue
            groups.setdefault((tuple(entry.members), form), []).append(entry)
        rows = []
        for (members, form), group in groups.items():
            group.sort(key=lambda entry: (entry.is_live, version_key(entry.version), entry.timestamp), reverse=True)
            entry = group[0]
            order = default_order(members, entry.positions)
            detail = f'{axis_text(entry) or "本地代码"}  ·  {code_status_label(entry)}'
            if len(group) > 1:
                detail += f'  · 共 {len(group)} 份'
            rows.append(TeamChoice(value=team_value(members, form), order=order, rover_form=form,
                                   units=frozenset(member_unit(name, form) for name in members),
                                   title=f'{team_zh(order, form, entry.play_modes)}  {self._chains(order, form)}',
                                   detail=detail, tag='本地配队',
                                   tip=self._choice_tip(Candidate(entry=entry, order=order)),
                                   axis=axis_id(entry)))
        return rows

    def _team_choices(self, plan):
        """选人面板下面「现成的队」: 有轴的队和内置标准队, 每队一行, 分高的在前; 同一次配队算一次。
        本地配队另列在最前面(带本地代码的 id, 点了钉住), 同一个三人组可以两行都有。"""
        if self._team_rows[0] is plan:
            return self._team_rows[1]
        groups = {}
        for candidate in plan.choices:
            entry = candidate.entry
            if entry.runs_custom_code or entry.kind == KIND_NATIVE:
                groups.setdefault((tuple(entry.members), entry.rover_form), []).append(candidate)
        rows = []
        for (members, form), group in groups.items():
            if ROVER in members and form is None:  # 认不出漂泊者形态的存不了「用谁」
                continue
            best = group[0]
            entry = best.entry
            axes = sum(1 for candidate in group if candidate.entry.runs_custom_code)
            detail = axis_text(entry) + (f'  · 共 {axes} 份轴' if axes > 1 else '')
            rows.append(TeamChoice(value=team_value(members, form), order=best.order, rover_form=form,
                                   units=frozenset(member_unit(name, form) for name in members),
                                   title=f'{team_zh(best.order, form, entry.play_modes)}  {self._chains(best.order, form)}',
                                   detail=detail, tag=entry.kind_label, tip=self._choice_tip(best)))
        try:
            rows = self._local_team_rows(plan) + rows
        except Exception as e:  # noqa: BLE001 本地存档读不了不影响工坊的队
            logger.warning(f'endgame: list local team rows failed: {e}')
        self._team_rows = (plan, rows)
        return rows

    def _team_axes(self, entry):
        """这队(同样三个人、同一个漂泊者形态)能用的轴, 分高的在前; 只算跑自定义代码的(内置代码收进「原代码」)。"""
        plan = self.plan
        if plan is None:
            return []
        if self._axis_groups[0] is not plan:
            groups = {}
            for candidate in plan.choices:
                axis = candidate.entry
                if axis.runs_custom_code:
                    form = axis.rover_form if ROVER in axis.members else None
                    groups.setdefault((tuple(axis.members), form), []).append(candidate)
            self._axis_groups = (plan, groups)
        form = entry.rover_form if ROVER in entry.members else None
        return self._axis_groups[1].get((tuple(entry.members), form), [])

    def _pick_choice(self, candidate):
        entry = candidate.entry
        form = entry.rover_form
        team = team_zh(candidate.order, form, entry.play_modes)
        chains = self._chains(candidate.order, form)
        if entry.runs_custom_code:
            byline = ' '.join(part for part in (entry.author, entry.version) if part)
            title = f'{entry.title}  ({byline})' if byline else entry.title
            newer = ('已有本地生效版本或更新的版本, 自动排不挑它',) if candidate.superseded else ()
            detail = '  ·  '.join((f'{team}  {chains}',) + candidate.warnings + newer)
            tag = f'{entry.kind_label} · {code_status_label(entry)}'
        else:
            title = f'{team}  {chains}'
            detail = '  ·  '.join((axis_text(entry),) + candidate.warnings)
            tag = entry.kind_label
        words = [entry.title, entry.author, entry.version, team, axis_text(entry), entry.kind_label, entry.source_label,
                 code_status_label(entry)]
        words += [member_zh(name, form) for name in entry.members] + [zh_name(name) for name in entry.members]
        words += list(entry.members)
        return PickChoice(value=axis_id(entry), title=title, detail=detail, tag=tag, tip=self._choice_tip(candidate),
                          order=candidate.order, rover_form=form, team=(entry.team_key, form),
                          units=frozenset(member_unit(name, form) for name in entry.members), kind=entry.kind,
                          local=code_status(entry) in (CODE_LIVE, CODE_VARIANT), search=' '.join(words).casefold())

    def _choice_tip(self, candidate):
        entry = candidate.entry
        if entry.runs_custom_code and entry.details is not None:
            return self._details_tip(candidate)
        lines = [entry.title if entry.runs_custom_code else axis_text(entry)]
        byline = ' '.join(part for part in (entry.author, entry.version) if part)
        if byline and entry.runs_custom_code:
            lines.append(byline)
        lines.append(f'{kind_text(entry)} · {code_status_label(entry)}')
        lines.append(self._chain_tip(candidate.order, entry.rover_form))
        lines += list(candidate.warnings) + list(candidate.hints)
        description = entry.description.strip() if entry.runs_custom_code else ''
        if description:
            lines.append(description[:300] + ('…' if len(description) > 300 else ''))
        return '\n'.join(lines)

    def _details_tip(self, candidate):
        """带配置的轴: 跟工坊列表一样的卡片(头像、号位、样本链数、共效、武器、场景、说明), 下面是这页自己的几行。
        卡片里的链数是作者的样本, 下面「你的命座」是角色库里填的, 分开写免得看混。"""
        # 角色代码页在函数里引用本页(头像), 这边也到用时再引, 两个模块谁先加载都行
        from src.gui.CharacterCodeTab import details_card_text
        entry = candidate.entry
        byline = ' '.join(part for part in (entry.author, entry.version) if part)
        lines = [' · '.join(part for part in (byline, kind_text(entry), code_status_label(entry)) if part),
                 self._chain_tip(candidate.order, entry.rover_form, '你的命座')]
        lines += list(candidate.warnings) + list(candidate.hints)
        extra = '<br>'.join(html.escape(line).replace('\n', '<br>') for line in lines if line)
        return details_card_text(entry.details, notes_limit=300) + f"<p style='margin:8px 0 0 0;'>{extra}</p>"

    def _on_buff_changed(self, key, value):
        self.options['matrix_buffs'] = with_choice(self.options, key, value)

    def _on_token_changed(self, slot, value):
        picks = wastes_token_picks(self.options)
        if value:
            picks[slot] = value
        else:
            picks.pop(slot, None)
        self.options['wastes_tokens'] = picks
        # 别的层的次数跟着变, 整张表重排; 等这个下拉的信号走完再重建
        if self._ui_built:
            QTimer.singleShot(0, self._replan)

    def _open_axis_picker(self, combo, item):
        plan = self.plan
        if plan is None or self._manual_blocked():
            return
        picked = item.candidate if isinstance(item, TeamPick) else None
        # 以前存的轴 id 不带标题: 换成排上的那份的 id, 下拉里才勾得上
        stored = current_axis_value(self._manual_picks().get(slot_id(item.key), PICK_AUTO), picked)
        axes = self._team_axes(picked.entry) if picked is not None else []
        upper = item.key[0] == MODE_WASTES and item.key[2] == WASTES_UPPER  # 海墟上半: 「自动」默认内置代码
        if upper:
            auto_detail = '上半默认用内置代码打这队' if picked is not None else '交回自动排: 上半默认挑内置代码的队'
        elif picked is None:
            auto_detail = '交回自动排: 按分数挑, 避开别的格子用掉的人和疲劳'
        elif axes:
            best = next((candidate for candidate in axes if not candidate.superseded), axes[0])  # 自动不挑有新版的
            auto_detail = f'这队自动用的那份(轮椅轴优先): {axis_text(best.entry)}'
        else:
            auto_detail = '这队没有现成的轴, 内置代码打'
        if picked is not None:
            native_detail = '这队不用轴, 内置角色逻辑打'
        else:
            native_detail = '内置角色逻辑打, 这格用谁程序挑, 避开别的格子用掉的人和疲劳' + (
                '(先挑内置标准队, 没有再按定位凑)' if self.generic_check.isChecked() else '(只挑内置标准队)')
        self.axis_picker.open_for(combo, item.key, item.slot, [self._pick_choice(candidate) for candidate in axes],
                                  stored, auto_detail, native_detail, screen_ratio(self))

    def _rebuild_excluded_table(self):
        items = self._pending_excluded
        rows = [
            (team_zh(c.entry.members, c.entry.rover_form), c.entry.title, c.entry.author, c.excluded)
            for c in items
        ]
        sig = tuple(rows)
        if sig == self._last_excluded_sig:
            return
        self._last_excluded_sig = sig
        excluded = self.excluded_table
        excluded.setUpdatesEnabled(False)
        try:
            excluded.setRowCount(len(rows))
            for row, values in enumerate(rows):
                for column, value in enumerate(values):
                    cell = QTableWidgetItem(value)
                    if value:
                        cell.setToolTip(value)
                    excluded.setItem(row, column, cell)
            for column, max_w in ((0, 136), (1, 188), (2, 92)):
                excluded.resizeColumnToContents(column)
                excluded.setColumnWidth(column, min(max_w, max(56, excluded.columnWidth(column))))
        finally:
            excluded.setUpdatesEnabled(True)

    def _toggle_excluded(self):
        visible = not self.excluded_pane.is_expanded()
        if visible:
            self._rebuild_excluded_table()
        self._mark_snapshot_dirty()
        self.excluded_pane.set_expanded(visible, animate=self.isVisible())
        count = len(self.plan.excluded) if self.plan else 0
        self.excluded_button.setText(f'收起不能用的轴({count})' if visible else f'看不能用的轴({count})')
        if hasattr(self, 'excluded_chevron'):
            self.excluded_chevron.set_expanded(visible, animate=self.isVisible())

    def _set_busy(self, busy, text=None):
        if self.busy != busy or text:
            self._mark_snapshot_dirty()
        self.busy = busy
        self.refresh_button.setEnabled(not busy)
        if hasattr(self, 'hero_download_button'):
            self.hero_download_button.setEnabled(not busy and self.hero_download_button.isVisible())
        if text:
            self._set_status(text)
            self._set_hero_summary(text)

    def _refresh_workshop(self):
        if self.busy:
            return
        self._set_busy(True, '正在拉工坊索引…')

        def work():
            count = refresh_workshop_codes()
            return count, build_catalog()

        def done(result, error):
            self._set_busy(False)
            if error is not None:
                show_toast(self.window(), f'工坊连不上: {error}', title='刷新失败', tone='danger')
                self._replan()
                return
            count, self.catalog = result
            self.catalog_stamp = workshop_cache_stamp()
            show_toast(self.window(), f'工坊里有 {count} 份队伍代码', title='刷新好了', tone='success')
            self._replan()

        self._run_in_background(work, done)

    def _download_needed(self):
        if self.busy or self.plan is None:
            return
        needed = [entry for entry in self.plan.entries_in_use() if code_status(entry) == CODE_DOWNLOAD]
        if not needed:
            return
        self._set_busy(True, f'正在下载 {len(needed)} 份轴到存档库…')

        def work():
            results = []
            for entry in needed:
                try:
                    results.append((entry, ensure_local_copy(entry), None))
                except Exception as e:  # noqa: BLE001 一份失败不影响别的
                    results.append((entry, None, e))
            return results, build_catalog()

        def done(result, error):
            self._set_busy(False)
            if error is not None:
                show_toast(self.window(), str(error), title='下载失败', tone='danger')
                self._replan()
                return
            results, self.catalog = result
            self.catalog_stamp = workshop_cache_stamp()
            failed = [f'{entry.title}: {problem}' for entry, _copy, problem in results if problem is not None]
            ok_count = len(results) - len(failed)
            if failed:
                show_toast(self.window(), f'下好 {ok_count} 份, 失败 {len(failed)} 份:\n' + '\n'.join(failed),
                           title='下载', tone='warning', duration=0)
            else:
                show_toast(self.window(), f'下好 {ok_count} 份, 都放在存档库里, 正在生效的队伍代码没动',
                           title='下载好了', tone='success')
            self._replan()

        self._run_in_background(work, done)

    # ---------------- 自动深塔 ----------------

    def _make_advanced_section(self, title='高级与调试选项', mode=None):
        adv_group = SettingGroup()
        adv_pane = CollapsiblePane(adv_group, expanded=False, use_snapshot=True)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        btn = Button(title, variant='subtle', size='small')
        chevron = _attach_chevron(btn, False)
        badge = Label('', role='caption', tabular=True)
        badge.setObjectName('advBadge')
        badge.setVisible(False)
        row.addWidget(btn)
        row.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addStretch(1)
        if mode is not None:
            self._adv_badges[mode] = (badge, adv_pane)

        def _toggle():
            expanded = not adv_pane.is_expanded()
            self._mark_snapshot_dirty()
            adv_pane.set_expanded(expanded, animate=self.isVisible())
            chevron.set_expanded(expanded, animate=self.isVisible())
            if mode is not None:
                self._refresh_adv_badge(mode)

        btn.clicked.connect(_toggle)
        return row, adv_group, adv_pane

    def _adv_modified_count(self, mode):
        count = 0
        if mode == MODE_TOWER:
            if hasattr(self, 'tower_rehearsal_check') and self.tower_rehearsal_check.isChecked():
                count += 1
            if hasattr(self, 'tower_shots_check') and self.tower_shots_check.isChecked():
                count += 1
        elif mode == MODE_MATRIX:
            if is_auto(self.options, MODE_MATRIX):
                if hasattr(self, 'matrix_retry_box') and self.matrix_retry_box.value() != 4:
                    count += 1
                if hasattr(self, 'matrix_luck_box') and self.matrix_luck_box.value() != 1000:
                    count += 1
                if hasattr(self, 'matrix_coco_box') and self.matrix_coco_box.value() != 2:
                    count += 1
            if hasattr(self, 'matrix_level_box') and self.matrix_level_box.value() != FULL_LEVEL:
                count += 1
            if hasattr(self, 'matrix_low_combo') and self.matrix_low_combo.currentText() != LOW_TEMPLATE:
                count += 1
            if hasattr(self, 'matrix_template_edit') and self.matrix_template_edit.text().strip():
                count += 1
            if hasattr(self, 'matrix_rehearsal_check') and self.matrix_rehearsal_check.isChecked():
                count += 1
            if hasattr(self, 'matrix_shots_check') and self.matrix_shots_check.isChecked():
                count += 1
        elif mode == MODE_WASTES:
            if hasattr(self, 'wastes_rehearsal_check') and self.wastes_rehearsal_check.isChecked():
                count += 1
            if hasattr(self, 'wastes_shots_check') and self.wastes_shots_check.isChecked():
                count += 1
        return count

    def _refresh_adv_badge(self, mode):
        info = self._adv_badges.get(mode)
        if info is None:
            return
        badge, pane = info
        count = self._adv_modified_count(mode)
        show = (not pane.is_expanded()) and count > 0
        if show:
            badge.setText(f'已改 {count} 项')
        if badge.isVisible() != show:
            badge.setVisible(show)

    def _build_tower_run_card(self):
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.tower_caption = Label(RUN_CAPTIONS[MODE_TOWER][STYLE_PLAN], role='caption', word_wrap=True)
        layout.addWidget(self.tower_caption)
        group = SettingGroup()
        self.tower_only_edit = QLineEdit()
        self.tower_only_edit.setPlaceholderText('空 = 配队里的层都打; 例: 深境3, 残响4')
        self.tower_only_edit.editingFinished.connect(
            lambda: self._set_tower_option(TowerTask.CONFIG_ONLY, self.tower_only_edit.text().strip()))
        group.add_row(SettingRow('只打这些层', '留空则执行上方配队列表中的全部层数', self.tower_only_edit))

        self.tower_full_check = Switch()
        self.tower_full_check.setToolTip('三个印记都拿了的层(和 12/12 的塔)默认跳过; 勾上照样重打')
        self.tower_full_check.toggled.connect(lambda value: self._set_tower_option(TowerTask.CONFIG_FULL, bool(value)))
        group.add_row(SettingRow('满印记的层也打', '默认跳过已拿满 3 印记的层与满星塔', self.tower_full_check))

        self.tower_retry_box = NumberBox(1, 0, 5)
        self.tower_retry_box.setToolTip('一层打输了再打几次, 用完跳过这层')
        self.tower_retry_box.valueChanged.connect(
            lambda value: self._set_tower_option(TowerTask.CONFIG_RETRY, int(value)))
        group.add_row(SettingRow('输了重打次数', '单层挑战失败后的最大重试次数 (0~5 次)', self.tower_retry_box))
        layout.addWidget(group)

        adv_row, adv_group, adv_pane = self._make_advanced_section(mode=MODE_TOWER)
        self.tower_rehearsal_check = Switch()
        self.tower_rehearsal_check.setToolTip('只进塔、把每层的队编好就退回, 不点开启挑战, 不花疲劳')
        self.tower_rehearsal_check.toggled.connect(
            lambda value: self._set_tower_option(TowerTask.CONFIG_REHEARSAL, bool(value)))
        adv_group.add_row(SettingRow('只编队不开打', '试编队检查站位，不点击挑战、不消耗疲劳', self.tower_rehearsal_check))

        self.tower_shots_check = Switch()
        self.tower_shots_check.setToolTip('每层的编队、结算画面存到 screenshots/tower(认不出的画面总是存)')
        self.tower_shots_check.toggled.connect(
            lambda value: self._set_tower_option(TowerTask.CONFIG_SHOTS, bool(value)))
        adv_group.add_row(SettingRow('存过程截图', '保存每层的编队与结算画面到 screenshots/tower', self.tower_shots_check))
        layout.addLayout(adv_row)
        layout.addWidget(adv_pane)

        self.tower_status = Label('', role='caption', word_wrap=True)
        self.tower_status.setVisible(False)
        layout.addWidget(self.tower_status)
        # 隐藏镜像状态源: 页面唯一可见「开始/停止」按钮位于顶部驾驶舱
        self.tower_button = Button('开始自动深塔', icon='play', variant='primary', parent=box)
        self.tower_button.hide()
        return box

    def _tower_task(self):
        return self._task_of(TowerTask)

    def _task_of(self, cls):
        executor = self.executor or getattr(og, 'executor', None)
        if executor is None:
            return None
        try:
            return executor.get_task_by_class(cls)
        except Exception:  # noqa: BLE001 没注册/还没建好
            return None

    def _tower_widgets(self):
        return (self.tower_retry_box, self.tower_rehearsal_check, self.tower_full_check, self.tower_shots_check,
                self.tower_only_edit, self.tower_button)

    def _sync_tower_options(self):
        """选项框照任务存的值(configs/TowerTask.json)摆好。"""
        task = self._tower_task()
        ready = task is not None and task.config is not None
        for widget in self._tower_widgets():
            widget.setEnabled(ready)
        if not ready:
            self.tower_status.setText('自动深塔还没准备好, 重启程序再试')
            if self._current_mode() == MODE_TOWER:
                self._sync_hero_controls()
            return
        config = task.config
        widgets = self._tower_widgets()[:-1]
        for widget in widgets:
            widget.blockSignals(True)
        try:
            self.tower_retry_box.setValue(int(config.get(TowerTask.CONFIG_RETRY, 1) or 0))
            self.tower_rehearsal_check.setChecked(bool(config.get(TowerTask.CONFIG_REHEARSAL, False)))
            self.tower_full_check.setChecked(bool(config.get(TowerTask.CONFIG_FULL, False)))
            self.tower_shots_check.setChecked(bool(config.get(TowerTask.CONFIG_SHOTS, False)))
            self.tower_only_edit.setText(str(config.get(TowerTask.CONFIG_ONLY, '') or ''))
        finally:
            for widget in widgets:
                widget.blockSignals(False)
        self._refresh_adv_badge(MODE_TOWER)

    def _set_tower_option(self, key, value):
        task = self._tower_task()
        if task is not None and task.config is not None and task.config.get(key) != value:
            task.config[key] = value
        self._refresh_adv_badge(MODE_TOWER)

    def _toggle_tower(self):
        task = self._tower_task()
        if task is None:
            show_toast(self.window(), '自动深塔还没准备好, 重启程序再试', title='开不了', tone='danger')
            return
        from ok.ui.qt.tasks.tasks_page import start_task, stop_task, task_active
        try:
            if task_active(task):
                stop_task(task)
            else:
                self._set_tower_option(TowerTask.CONFIG_ONLY, self.tower_only_edit.text().strip())
                start_task(task, self)
        except Exception as e:  # noqa: BLE001 显示给用户
            logger.error(f'自动打本: 自动深塔按钮出错 {e}')
            show_toast(self.window(), str(e), title='出错了', tone='danger')
        QTimer.singleShot(200, self._refresh_tower_state)

    def _match_active_plan_row(self, mode, info):
        """从 task.info 轻量解析当前执行中的层或队名, 返回配队表行号(-1 = 无匹配)。"""
        if not info or not self._plan_row_items:
            return -1
        main_keys = {MODE_TOWER: '自动深塔', MODE_MATRIX: '自动矩阵', MODE_WASTES: '自动海墟'}
        candidates = []
        primary = info.get(main_keys.get(mode, ''))
        if primary:
            candidates.append(str(primary))
        for k, v in info.items():
            if k == main_keys.get(mode, '') or v in (None, ''):
                continue
            sv = str(v)
            if any(tag in sv for tag in ('编队', '开打', '重打', '进海域详情', '有人倒了')):
                candidates.append(f'{k} {sv}')
        if not candidates:
            return -1
        # 1) 最长 slot 精确包含匹配(防止「1 层」误命中「10 层」)
        best_row, best_len = -1, 0
        for text in candidates:
            for row, item in enumerate(self._plan_row_items):
                slot = item.slot
                if slot and slot in text and len(slot) > best_len:
                    best_row, best_len = row, len(slot)
            if best_row >= 0:
                return best_row
        # 2) 海墟只写层号(如「9 层 开打」/「无尽湍渊 开打」)时匹配该层首个半场
        if mode == MODE_WASTES:
            for text in candidates:
                for row, item in enumerate(self._plan_row_items):
                    prefix = item.slot.split(' ', 1)[0]
                    if prefix and (text.startswith(f'{prefix} ') or f' {prefix} ' in text):
                        return row
        # 3) 兜底按队名匹配
        for text in candidates:
            for row, item in enumerate(self._plan_row_items):
                if isinstance(item, TeamPick):
                    tname = team_zh(item.order, item.entry.rover_form, item.entry.play_modes)
                    if tname and tname in text:
                        return row
        return -1

    def _sync_mode_task_ui(self, mode, button, status_label, task, idle_text):
        from ok.ui.qt.tasks.tasks_page import task_active
        active = task_active(task)
        want_text = '停止' if active else idle_text
        want_icon = 'stop' if active else 'play'
        want_variant = 'danger' if active else 'primary'
        changed = False
        if button.text() != want_text:
            button.setText(want_text)
            changed = True
        if getattr(button, '_icon_source', None) != want_icon:
            button.set_icon(want_icon)
            changed = True
        if button.property('variant') != want_variant:
            button.set_variant(want_variant)
            changed = True
        if self._current_mode() == mode:
            info = dict(getattr(task, 'info', None) or {})
            if self._last_task_info.get(mode) != info:
                self._last_task_info[mode] = info
                lines = [f'{key}: {value}' for key, value in info.items() if value not in (None, '')]
                text = '\n'.join(lines)
                if status_label.text() != text:
                    status_label.setText(text)
                    changed = True
            if hasattr(self, '_plan_delegate'):
                target_row = self._match_active_plan_row(mode, info) if active else -1
                self._plan_delegate.set_active_row(target_row)
            self._sync_hero_controls()
        if changed:
            self._mark_snapshot_dirty()
        return active

    def _refresh_tower_state(self):
        if not self._ui_built:
            return
        task = self._tower_task()
        if task is None:
            return
        from ok.ui.qt.tasks.tasks_page import task_active
        active = task_active(task)
        if self._tower_active and not active:  # 刚打完: 开打前读到的怪和干扰重读, 配队跟着重排
            self.tower_cache = None
            if self._current_mode() == MODE_TOWER:
                self._replan()
        self._tower_active = active
        self._sync_mode_task_ui(MODE_TOWER, self.tower_button, self.tower_status, task, '开始自动深塔')

    # ---------------- 自动矩阵 ----------------

    def _build_matrix_run_card(self):
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.matrix_caption = Label(RUN_CAPTIONS[MODE_MATRIX][STYLE_PLAN], role='caption', word_wrap=True)
        layout.addWidget(self.matrix_caption)
        group = SettingGroup()
        self.matrix_sub_combo = ComboBox(list(MATRIX_SUB_CHOICES))
        self.matrix_sub_combo.currentTextChanged.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_SUB, value))
        self.matrix_sub_row = group.add_row(SettingRow('打哪个协议', '勾选「稳态协议」后可选', self.matrix_sub_combo))

        self.matrix_buff_box = NumberBox(1, 1, 4)
        self.matrix_buff_box.setToolTip('配队表「增幅」那格没单独选的队用这个: 按从左到右的位置; 点不上就往后顺延')
        self.matrix_buff_box.valueChanged.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_BUFF, int(value)))
        self.matrix_buff_row = group.add_row(SettingRow('增幅回路默认顺位', '配队表未单独指定增幅的队伍按此顺位选择 (1~4)', self.matrix_buff_box))

        self.matrix_max_box = NumberBox(0, 0, 99)
        self.matrix_max_box.setToolTip('0 = 打到疲劳用完')
        self.matrix_max_box.valueChanged.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_MAX, int(value)))
        group.add_row(SettingRow('最多打几队', '设为 0 时自动打到所有可用角色疲劳耗尽', self.matrix_max_box))

        self.matrix_target_box = NumberBox(0, 0, 999000, step=1000)
        self.matrix_target_box.setToolTip('奇点扩张总积分到这个数就停(拿满档位就够时用): 强的队先上, 不重打。0 = 不停')
        self.matrix_target_box.valueChanged.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_TARGET, int(value)))
        group.add_row(SettingRow('总分到 N 停', '奇点扩张总积分达到此值即停（强队先上、不重打，0 = 不停）', self.matrix_target_box))

        self.matrix_resist_check = Switch()
        self.matrix_resist_check.setToolTip('怪抗某个属性时, 先上主C不是这个属性的队。'
                                            '按配队表打奇点扩张时照表打, 只有现挑的队看它')
        self.matrix_resist_check.toggled.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_RESIST, bool(value)))
        group.add_row(SettingRow('避开怪抗的属性', '优先派出主 C 未被当前关卡怪物抗性克制的队伍', self.matrix_resist_check))
        layout.addWidget(group)

        adv_row, adv_group, adv_pane = self._make_advanced_section('高级、重打与模板选项', mode=MODE_MATRIX)
        self.matrix_retry_box = NumberBox(4, 0, 9)
        self.matrix_retry_box.setToolTip('奇点扩张一队打得比估的少很多(或有人倒了)就在这个位置再打: 同一队两次还不行换一队, '
                                         '留分最高的那次, 重打不多扣疲劳。这是一个位置最多多打几次, 0 = 不重打')
        self.matrix_retry_box.valueChanged.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_RETRY, int(value)))
        self.matrix_retry_row = adv_group.add_row(SettingRow('打差了重打次数', '全自动分析下，队伍出分明显低于预估时在原位置重打的最大次数 (0~9)',
                                                             self.matrix_retry_box))

        self.matrix_luck_box = NumberBox(1000, 0, 20000, step=500)
        self.matrix_luck_box.setToolTip('打得不差的队: 按它一局的分上下浮动多少, 估同一队再打一局比现在的记录多拿多少分, '
                                        '够这个数就再打(一局三四分钟)。0 = 打得不差就不再打')
        self.matrix_luck_box.valueChanged.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_LUCK, int(value)))
        self.matrix_luck_row = adv_group.add_row(SettingRow('估计多拿分也重打', '打得不差的队若预计再打能多拿不少于此分数则重打 (0 = 仅打差重打)',
                                                            self.matrix_luck_box))

        self.matrix_coco_box = NumberBox(2, 0, 9)
        self.matrix_coco_box.setToolTip('有椰果(进阶)轴的队先用它打, 没到轮椅轴的估分就再凹, 凹满这么多次还不行用轮椅轴打一次保底; '
                                        '要勾「进阶/椰果轴」。0 = 不凹')
        self.matrix_coco_box.valueChanged.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_COCO, int(value)))
        self.matrix_coco_row = adv_group.add_row(SettingRow('椰果轴凹分次数', '先用进阶/椰果轴凹分，未达轮椅轴估分时最多重试次数，用尽后切回轮椅轴保底 (0 = 不凹)',
                                                            self.matrix_coco_box))
        self.matrix_retry_widgets = (self.matrix_retry_row, self.matrix_luck_row, self.matrix_coco_row)  # 只有全自动分析才重打

        tpl_widget = QWidget()
        tpl_row = QHBoxLayout(tpl_widget)
        tpl_row.setContentsMargins(0, 0, 0, 0)
        tpl_row.setSpacing(6)
        self.matrix_level_box = NumberBox(FULL_LEVEL, 1, 120)
        self.matrix_level_box.setToolTip('编队时读卡上自己练到几级, 低于这个算没练')
        self.matrix_level_box.valueChanged.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_LEVEL, int(value)))
        self.matrix_low_combo = ComboBox(list(LOW_CHOICES))
        self.matrix_low_combo.setToolTip('模板角色: 编队页「模板角色」里的 90 级模板版, 继承原角色的共鸣链, 疲劳和原角色共用')
        self.matrix_low_combo.currentTextChanged.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_LOW, value))
        tpl_row.addWidget(self.matrix_level_box)
        tpl_row.addWidget(self.matrix_low_combo)
        adv_group.add_row(SettingRow('未练角色模板策略', '低于指定等级的角色自动切换为 90 级模板版', tpl_widget, control_width=280))

        self.matrix_template_edit = QLineEdit()
        self.matrix_template_edit.setPlaceholderText('例: 秧秧, 桃祈')
        self.matrix_template_edit.setToolTip('四星、不常用的, 满级也从模板角色里选; 漂泊者不换')
        self.matrix_template_edit.editingFinished.connect(self._save_matrix_templates)
        adv_group.add_row(SettingRow('强制用模板的角色', '即使满级也优先选用模板角色（漂泊者除外）', self.matrix_template_edit))

        self.matrix_rehearsal_check = Switch()
        self.matrix_rehearsal_check.setToolTip('只给下一队编好队、选好增幅, 不点前往, 不花疲劳')
        self.matrix_rehearsal_check.toggled.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_REHEARSAL, bool(value)))
        adv_group.add_row(SettingRow('只编队不开打', '给下一队完成编队与增幅选择后停手，不耗疲劳', self.matrix_rehearsal_check))

        self.matrix_shots_check = Switch()
        self.matrix_shots_check.setToolTip('每队的编队、结算画面存到 screenshots/matrix(认不出的画面总是存)')
        self.matrix_shots_check.toggled.connect(
            lambda value: self._set_matrix_option(MatrixTask.CONFIG_SHOTS, bool(value)))
        adv_group.add_row(SettingRow('存过程截图', '保存每队的编队与结算画面到 screenshots/matrix', self.matrix_shots_check))
        layout.addLayout(adv_row)
        layout.addWidget(adv_pane)

        self.matrix_status = Label('', role='caption', word_wrap=True)
        self.matrix_status.setVisible(False)
        layout.addWidget(self.matrix_status)
        self.matrix_button = Button('开始自动矩阵', icon='play', variant='primary', parent=box)
        self.matrix_button.hide()
        return box

    def _matrix_task(self):
        return self._task_of(MatrixTask)

    def _matrix_widgets(self):
        """最后一个是开始按钮(摆选项时不挡它的信号)。"""
        return (self.matrix_sub_combo, self.matrix_buff_box, self.matrix_max_box, self.matrix_target_box,
                self.matrix_resist_check,
                self.matrix_rehearsal_check, self.matrix_shots_check, self.matrix_retry_box, self.matrix_luck_box,
                self.matrix_coco_box, self.matrix_level_box, self.matrix_low_combo, self.matrix_template_edit,
                self.matrix_button)

    def _sync_matrix_options(self):
        """选项框照任务存的值(configs/MatrixTask.json)摆好。"""
        task = self._matrix_task()
        ready = task is not None and task.config is not None
        for widget in self._matrix_widgets():
            widget.setEnabled(ready)
        if not ready:
            self.matrix_status.setText('自动矩阵还没准备好, 重启程序再试')
            if self._current_mode() == MODE_MATRIX:
                self._sync_hero_controls()
            return
        config = task.config
        widgets = self._matrix_widgets()[:-1]
        for widget in widgets:
            widget.blockSignals(True)
        try:
            sub = str(config.get(MatrixTask.CONFIG_SUB) or '')
            self.matrix_sub_combo.setCurrentText(sub if sub in MATRIX_SUB_CHOICES else next(iter(MATRIX_SUB_CHOICES)))
            self.matrix_buff_box.setValue(int(config.get(MatrixTask.CONFIG_BUFF, 1) or 1))
            self.matrix_max_box.setValue(int(config.get(MatrixTask.CONFIG_MAX, 0) or 0))
            try:
                target = int(config.get(MatrixTask.CONFIG_TARGET, 0) or 0)
            except (TypeError, ValueError):
                target = 0
            self.matrix_target_box.setValue(target)
            self.matrix_resist_check.setChecked(bool(config.get(MatrixTask.CONFIG_RESIST, True)))
            self.matrix_rehearsal_check.setChecked(bool(config.get(MatrixTask.CONFIG_REHEARSAL, False)))
            self.matrix_shots_check.setChecked(bool(config.get(MatrixTask.CONFIG_SHOTS, False)))
            try:
                retry = int(config.get(MatrixTask.CONFIG_RETRY, 4))
            except (TypeError, ValueError):
                retry = 4
            self.matrix_retry_box.setValue(retry)
            try:
                luck = int(config.get(MatrixTask.CONFIG_LUCK, 1000))
            except (TypeError, ValueError):
                luck = 1000
            self.matrix_luck_box.setValue(luck)
            try:
                coco = int(config.get(MatrixTask.CONFIG_COCO, 2))
            except (TypeError, ValueError):
                coco = 2
            self.matrix_coco_box.setValue(coco)
            try:
                level = int(config.get(MatrixTask.CONFIG_LEVEL, FULL_LEVEL) or FULL_LEVEL)
            except (TypeError, ValueError):
                level = FULL_LEVEL
            self.matrix_level_box.setValue(level)
            low = str(config.get(MatrixTask.CONFIG_LOW) or '')
            self.matrix_low_combo.setCurrentText(low if low in LOW_CHOICES else LOW_TEMPLATE)
            self.matrix_template_edit.setText(str(config.get(MatrixTask.CONFIG_TEMPLATES, '') or ''))
        finally:
            for widget in widgets:
                widget.blockSignals(False)
        self._refresh_adv_badge(MODE_MATRIX)

    def _set_matrix_option(self, key, value):
        task = self._matrix_task()
        if task is not None and task.config is not None and task.config.get(key) != value:
            task.config[key] = value
        self._refresh_adv_badge(MODE_MATRIX)

    def _save_matrix_templates(self):
        self._set_matrix_option(MatrixTask.CONFIG_TEMPLATES, self.matrix_template_edit.text().strip())

    def _toggle_matrix(self):
        task = self._matrix_task()
        if task is None:
            show_toast(self.window(), '自动矩阵还没准备好, 重启程序再试', title='开不了', tone='danger')
            return
        from ok.ui.qt.tasks.tasks_page import start_task, stop_task, task_active
        try:
            if task_active(task):
                stop_task(task)
            else:
                self._save_matrix_templates()  # 打了字没按回车也算
                from src.gui.MatrixAidDialog import ask_matrix_aid
                if ask_matrix_aid(task, self):
                    start_task(task, self)
        except Exception as e:  # noqa: BLE001 显示给用户
            logger.error(f'自动打本: 自动矩阵按钮出错 {e}')
            show_toast(self.window(), str(e), title='出错了', tone='danger')
        QTimer.singleShot(200, self._refresh_matrix_state)

    def _refresh_matrix_state(self):
        if not self._ui_built:
            return
        task = self._matrix_task()
        if task is None:
            return
        self._sync_mode_task_ui(MODE_MATRIX, self.matrix_button, self.matrix_status, task, '开始自动矩阵')

    # ---------------- 自动海墟 ----------------

    def _build_wastes_run_card(self):
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.wastes_caption = Label(RUN_CAPTIONS[MODE_WASTES][STYLE_PLAN], role='caption', word_wrap=True)
        layout.addWidget(self.wastes_caption)
        group = SettingGroup()
        self.wastes_skip_check = Switch()
        self.wastes_skip_check.setToolTip('总分到了最高那档的层不打')
        self.wastes_skip_check.toggled.connect(
            lambda value: self._set_wastes_option(WastesTask.CONFIG_SKIP_MAXED, bool(value)))
        group.add_row(SettingRow('满分的层跳过', '总分已达最高奖励档位的层自动跳过', self.wastes_skip_check))

        self.wastes_tokens_check = Switch()
        self.wastes_tokens_check.setToolTip('按配队表给每队换信物(次数用完了换下一个); 关掉就用游戏里现在带的')
        self.wastes_tokens_check.toggled.connect(
            lambda value: self._set_wastes_option(WastesTask.CONFIG_TOKENS, bool(value)))
        group.add_row(SettingRow('自动换信物', '按配队表指定自动装备信物（关闭则保留游戏当前信物）', self.wastes_tokens_check))
        layout.addWidget(group)

        adv_row, adv_group, adv_pane = self._make_advanced_section(mode=MODE_WASTES)
        self.wastes_rehearsal_check = Switch()
        self.wastes_rehearsal_check.setToolTip('只给每层编好两队、换好信物就退回地图, 不点开始挑战')
        self.wastes_rehearsal_check.toggled.connect(
            lambda value: self._set_wastes_option(WastesTask.CONFIG_REHEARSAL, bool(value)))
        adv_group.add_row(SettingRow('只编队不开打', '仅给每层完成两队编队与信物切换，不进入战斗', self.wastes_rehearsal_check))

        self.wastes_shots_check = Switch()
        self.wastes_shots_check.setToolTip('每层的编队、结算画面存到 screenshots/wastes(认不出的画面总是存)')
        self.wastes_shots_check.toggled.connect(
            lambda value: self._set_wastes_option(WastesTask.CONFIG_SHOTS, bool(value)))
        adv_group.add_row(SettingRow('存过程截图', '保存每层的编队与结算画面到 screenshots/wastes', self.wastes_shots_check))
        layout.addLayout(adv_row)
        layout.addWidget(adv_pane)

        self.wastes_status = Label('', role='caption', word_wrap=True)
        self.wastes_status.setVisible(False)
        layout.addWidget(self.wastes_status)
        self.wastes_button = Button('开始自动海墟', icon='play', variant='primary', parent=box)
        self.wastes_button.hide()
        return box

    def _wastes_task(self):
        return self._task_of(WastesTask)

    def _wastes_widgets(self):
        """最后一个是开始按钮(摆选项时不挡它的信号)。"""
        return (self.wastes_rehearsal_check, self.wastes_skip_check, self.wastes_tokens_check, self.wastes_shots_check,
                self.wastes_button)

    def _sync_wastes_options(self):
        """选项框照任务存的值(configs/WastesTask.json)摆好。"""
        task = self._wastes_task()
        ready = task is not None and task.config is not None
        for widget in self._wastes_widgets():
            widget.setEnabled(ready)
        if not ready:
            self.wastes_status.setText('自动海墟还没准备好, 重启程序再试')
            if self._current_mode() == MODE_WASTES:
                self._sync_hero_controls()
            return
        config = task.config
        widgets = self._wastes_widgets()[:-1]
        for widget in widgets:
            widget.blockSignals(True)
        try:
            self.wastes_rehearsal_check.setChecked(bool(config.get(WastesTask.CONFIG_REHEARSAL, False)))
            self.wastes_skip_check.setChecked(bool(config.get(WastesTask.CONFIG_SKIP_MAXED, True)))
            self.wastes_tokens_check.setChecked(bool(config.get(WastesTask.CONFIG_TOKENS, True)))
            self.wastes_shots_check.setChecked(bool(config.get(WastesTask.CONFIG_SHOTS, False)))
        finally:
            for widget in widgets:
                widget.blockSignals(False)
        self._refresh_adv_badge(MODE_WASTES)

    def _set_wastes_option(self, key, value):
        task = self._wastes_task()
        if task is not None and task.config is not None and task.config.get(key) != value:
            task.config[key] = value
        self._refresh_adv_badge(MODE_WASTES)

    def _toggle_wastes(self):
        task = self._wastes_task()
        if task is None:
            show_toast(self.window(), '自动海墟还没准备好, 重启程序再试', title='开不了', tone='danger')
            return
        from ok.ui.qt.tasks.tasks_page import start_task, stop_task, task_active
        try:
            if task_active(task):
                stop_task(task)
            else:
                start_task(task, self)
        except Exception as e:  # noqa: BLE001 显示给用户
            logger.error(f'自动打本: 自动海墟按钮出错 {e}')
            show_toast(self.window(), str(e), title='出错了', tone='danger')
        QTimer.singleShot(200, self._refresh_wastes_state)

    def _refresh_wastes_state(self):
        if not self._ui_built:
            return
        task = self._wastes_task()
        if task is None:
            return
        from ok.ui.qt.tasks.tasks_page import task_active
        active = task_active(task)
        if self._wastes_active and not active:  # 刚打完: 读到的金色信物、怪的抗性重读, 配队跟着重排
            self.wastes_cache = None
            if self._current_mode() == MODE_WASTES:
                self._replan()
        self._wastes_active = active
        self._sync_mode_task_ui(MODE_WASTES, self.wastes_button, self.wastes_status, task, '开始自动海墟')
