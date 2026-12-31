"""「其他」页里的「抽卡记录」: 总览、卡池、每个池的五星, 还有「抽卡预期」。

点「读取」从游戏日志里找唤取记录链接、问官方接口, 并进本地历史后重画; 打开页面先显示本地存着的。
读取、统计、图标都在 src/gacha/, 这里只管显示。口径: 歪掉的常驻五星花的抽数算在下一个限定头上。
页面上只放数字, 少写说明(用户嫌说明多); 底板颜色统一, 重点靠大小和强调色(用户定的)。
"""
import threading
from collections import OrderedDict
from datetime import date
from pathlib import Path

import shiboken6
from PySide6.QtCore import QEvent, QPoint, QRectF, QSize, QStandardPaths, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QApplication, QButtonGroup, QFileDialog, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMenu, QSizePolicy, QVBoxLayout, QWidget)

from ok import Logger
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card
from ok.ui.qt.kit.components import EmptyState
from ok.ui.qt.kit.dialogs import Dialog
from ok.ui.qt.kit.feedback import Pill, ProgressRing, StatusDot, show_toast
from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.spring import SPRING_FLUID, SPRING_MICRO, SPRING_SNAPPY, Spring, should_skip_motion
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import contrast_ratio, theme
from src.gacha.icons import character_class, fetch_weapon_icons, weapon_icons
from src.gacha.odds import PITY
from src.gacha.records import (CHARACTER_POOLS, EVENT_POOLS, REMIND_DAYS, WEAPON_POOLS, Account, days_to_gap,
                               export_account, import_file, load_accounts, merge_and_save, save_manual, summarize)
from src.gacha.source import GachaError, pasted_link, read_pools
from src.gui.EndgameTab import head_pixmap, screen_ratio
from src.gui.GachaForecast import CHARACTER_POOL, ForecastView, big_label, line, tnum_font
from src.gui.GachaManual import ManualDialog


def text_on(fill):
    """Pick dark or white foreground with higher contrast on ``fill``."""
    dark, light = QColor('#14151A'), QColor('#FFFFFF')
    return max((dark, light), key=lambda c: contrast_ratio(fill, c))

logger = Logger.get_logger(__name__)

CHARACTER, WEAPON = '角色', '武器'
STAR_ICON = 44
FIRST_ROWS = 8  # 五星列表先显示这么多
POOL_COLUMNS = 5
RING = 70
PAGE_SPACING = 12
# 累计抽数的环分三段: (名字, 深色主题的颜色, 浅色主题的); 前两段是卡池 1、2, 剩下的都算其他。
# 金、蓝、青绿: 用户要色相分得开的; 算过对比度和三种色弱下的差别, 换颜色要重算
SHARES = (('角色活动', '#F2C14E', '#BF8A0E'), ('武器活动', '#3F86EE', '#2563EB'), ('其他', '#2BB8A0', '#12A594'))
# (不超过几抽, 颜色, 图例)
COST_COLORS = ((40, 'success', '1–40'), (65, 'warning', '41–65'), (PITY, 'danger', '66 以上'))


def average_text(value):
    return '—' if value is None else f'{value:.1f}'


def text_pixmap(name, size, ratio):
    """没有图标的(新角色、图标没下到): 灰底写第一个字。"""
    pixmap = QPixmap(round(size * ratio), round(size * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(theme.color('border_strong'))
    rect = QRectF(0, 0, size, size)
    painter.drawRoundedRect(rect, 8, 8)
    font = painter.font()
    font.setPixelSize(round(size * 0.45))
    painter.setFont(font)
    painter.setPen(theme.color('text_secondary'))
    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, name[:1])
    painter.end()
    return pixmap


_WEAPON_CACHE_MAX = 256
_weapon_pixmap_cache = OrderedDict()


def rounded(source, size=STAR_ICON):
    pixmap = QPixmap(source.size())
    pixmap.setDevicePixelRatio(source.devicePixelRatio())
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), 8, 8)
    painter.setClipPath(path)
    painter.drawPixmap(0, 0, source)
    painter.end()
    return pixmap


def weapon_pixmap(path, size=STAR_ICON, ratio=1.0):
    """按 (路径, 逻辑尺寸, dpr, mtime_ns) 缓存武器圆角图标, 有上限 LRU。"""
    path_obj = Path(path)
    try:
        mtime_ns = path_obj.stat().st_mtime_ns
    except OSError:
        return None
    path_key = str(path_obj)
    key = (path_key, size, round(float(ratio), 3), mtime_ns)
    cached = _weapon_pixmap_cache.get(key)
    if cached is not None:
        _weapon_pixmap_cache.move_to_end(key)
        return cached
    source = QPixmap(path_key)
    if source.isNull():
        return None
    physical = max(1, round(size * ratio))
    pixmap = source.scaled(physical, physical, Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
    pixmap.setDevicePixelRatio(ratio)
    result = rounded(pixmap, size)
    _weapon_pixmap_cache[key] = result
    while len(_weapon_pixmap_cache) > _WEAPON_CACHE_MAX:
        _weapon_pixmap_cache.popitem(last=False)
    return result


def star_pixmap(star, weapon_files, ratio):
    if star.kind == CHARACTER:
        class_name = character_class(star.name)
        if class_name:
            return rounded(head_pixmap(class_name, STAR_ICON, ratio))
    elif star.name in weapon_files:
        pixmap = weapon_pixmap(weapon_files[star.name], STAR_ICON, ratio)
        if pixmap is not None:
            return pixmap
    return text_pixmap(star.name, STAR_ICON, ratio)


def cost_color(cost):
    return next(color for limit, color, _title in COST_COLORS if cost <= limit or limit == PITY)


def pity_color(pity):
    """PoolButton 圆环三档语义色: 0–40 accent / 41–65 warning / 66+ danger。"""
    if pity <= 40:
        return 'accent'
    if pity <= 65:
        return 'warning'
    return 'danger'


class _ElidedLabel(Label):
    """Label that smoothly elides long names with an ellipsis and tooltip."""

    def __init__(self, text='', role='body', parent=None, *, tabular=False):
        self._full_text = text or ''
        super().__init__(text, role, parent, tabular=tabular)
        self.setMinimumWidth(0)

    def setText(self, text):
        self._full_text = text or ''
        self._apply_elide()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_elide()

    def _apply_elide(self):
        avail = self.contentsRect().width()
        if avail <= 4:
            super().setText(self._full_text)
            return
        shown = self.fontMetrics().elidedText(self._full_text, Qt.TextElideMode.ElideRight, avail)
        super().setText(shown)
        self.setToolTip(self._full_text if shown != self._full_text else '')


class Bar(QWidget):
    """横条: 填到 share(0~1), 数字写在填色的右端; 数值更新时由弹簧平滑过渡。"""

    def __init__(self, share=0.0, color='accent', text='', height=18, reference=None, parent=None):
        super().__init__(parent)
        self.share, self.color, self.text = float(share), color, text
        self.reference = reference
        self._share_spring = Spring(
            float(share),
            SPRING_FLUID,
            on_update=lambda _v: shiboken6.isValid(self) and self.update(),
            owner=self,
        )
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        theme.changed.connect(self.update)

    def set_share(self, share):
        target = max(0.0, min(1.0, float(share)))
        self.share = target
        if should_skip_motion(self):
            self._share_spring.snap(target)
        else:
            self._share_spring.set_target(target)
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        rect = QRectF(self.rect())
        radius = min(4.0, rect.height() / 2.0)
        painter.setBrush(theme.color('control_hover'))
        painter.drawRoundedRect(rect, radius, radius)
        shown = max(0.0, min(1.0, self._share_spring.value))
        if shown > 0.002:
            fill = theme.color(self.color)
            fill_rect = QRectF(rect)
            fill_rect.setWidth(max(28 if self.text else 8, rect.width() * shown))
            painter.setBrush(fill)
            painter.drawRoundedRect(fill_rect, radius, radius)
            if self.text:
                font = tnum_font(QFont(painter.font()))
                font.setPixelSize(12)
                font.setBold(True)
                painter.setFont(font)
                painter.setPen(text_on(fill))
                painter.drawText(fill_rect.adjusted(0, 0, -7, 0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                                 self.text)
        if self.reference is not None and 0.0 < self.reference < 1.0:
            rx = rect.left() + rect.width() * float(self.reference)
            ref_c = QColor(theme.color('text_tertiary'))
            ref_c.setAlpha(185)
            painter.setPen(QPen(ref_c, 1.2, Qt.PenStyle.DashLine))
            painter.drawLine(QPoint(round(rx), round(rect.top()) - 1), QPoint(round(rx), round(rect.bottom()) + 1))
        painter.end()


class PoolButton(QAbstractButton):
    """一个卡池: 圆环是已垫 / 80, 支持按压沉降、悬停/选中弹簧过渡与仅键盘焦点环。"""

    def __init__(self, stats, parent=None):
        super().__init__(parent)
        self.stats = stats
        self._keyboard_focus = False
        self._hover_spring = Spring(
            0.0, SPRING_MICRO,
            on_update=lambda _v: shiboken6.isValid(self) and self.update(), owner=self,
        )
        self._press_spring = Spring(
            0.0, SPRING_MICRO,
            on_update=lambda _v: shiboken6.isValid(self) and self.update(), owner=self,
        )
        self._check_spring = Spring(
            0.0, SPRING_SNAPPY,
            on_update=lambda _v: shiboken6.isValid(self) and self.update(), owner=self,
        )
        self.setCheckable(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_stats(stats)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.toggled.connect(self._on_toggled)
        theme.changed.connect(self.update)

    def set_stats(self, stats):
        self.stats = stats
        self.setText(f'{stats.name} {stats.pulls} 抽')  # 只给读屏, 画的在下面
        self.setToolTip(f'{stats.name} · 已垫 {stats.pity} · {stats.pulls} 抽 · 均 {average_text(stats.average)}')
        self.update()

    def _on_toggled(self, checked):
        target = 1.0 if checked else 0.0
        if should_skip_motion(self):
            self._check_spring.snap(target)
        else:
            self._check_spring.set_target(target)
        self.update()

    def sizeHint(self):
        return QSize(120, 132)

    def _write(self, painter, rect, text, size, color, bold=False, tabular=False):
        font = QFont(painter.font())
        if tabular:
            font = tnum_font(font)
        font.setPixelSize(size)
        font.setBold(bold)
        painter.setFont(font)
        painter.setPen(theme.color(color))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        hover = max(0.0, min(1.0, self._hover_spring.value))
        press = max(0.0, min(1.0, self._press_spring.value))
        checked = max(0.0, min(1.0, self._check_spring.value))
        accent = theme.accent()
        card_rect = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        if checked > 0.01 or hover > 0.01:
            base = theme.color('control_hover')
            tint_color = QColor(
                round(base.red() + (accent.red() - base.red()) * checked),
                round(base.green() + (accent.green() - base.green()) * checked),
                round(base.blue() + (accent.blue() - base.blue()) * checked),
                round(min(255, 150 * hover * (1.0 - checked) + (34 if theme.is_dark() else 24) * checked)),
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(tint_color)
            painter.drawRoundedRect(card_rect, 9, 9)
        if checked > 0.01 or hover > 0.01:
            b_base = theme.color('border_strong')
            border_color = QColor(
                round(b_base.red() + (accent.red() - b_base.red()) * checked),
                round(b_base.green() + (accent.green() - b_base.green()) * checked),
                round(b_base.blue() + (accent.blue() - b_base.blue()) * checked),
                round(max(hover * 190, checked * 255)),
            )
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(border_color, 1.2 + 0.6 * checked))
            painter.drawRoundedRect(card_rect, 9, 9)
        if self._keyboard_focus and self.hasFocus():
            focus_c = QColor(accent)
            focus_c.setAlpha(155)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(focus_c, 1.5))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75), 10, 10)
        painter.translate(0.0, press * 1.0)
        width = self.width()
        ring = QRectF((width - RING) / 2, 8, RING, RING).adjusted(4, 4, -4, -4)
        painter.setPen(QPen(theme.color('border_strong'), 7))
        painter.drawEllipse(ring)
        if self.stats.pity > 0:
            ring_color = theme.color(pity_color(self.stats.pity))
            painter.setPen(QPen(ring_color, 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawArc(ring, 90 * 16, -round(min(1, self.stats.pity / PITY) * 360 * 16))
        self._write(painter, QRectF(ring.left(), ring.top() + 12, ring.width(), 26),
                    str(self.stats.pity), 22, 'text', True, tabular=True)
        self._write(painter, QRectF(ring.left(), ring.top() + 37, ring.width(), 14), '已垫', 11, 'text_tertiary')
        name_font = QFont(painter.font())
        name_font.setPixelSize(14)
        name_font.setBold(True)
        painter.setFont(name_font)
        elided_name = painter.fontMetrics().elidedText(self.stats.name, Qt.TextElideMode.ElideRight, max(20, width - 12))
        painter.setPen(theme.color('text'))
        painter.drawText(QRectF(6, 84, max(20, width - 12), 20), Qt.AlignmentFlag.AlignCenter, elided_name)
        meta_font = tnum_font(QFont(painter.font()))
        meta_font.setPixelSize(12)
        meta_font.setBold(False)
        painter.setFont(meta_font)
        meta_text = painter.fontMetrics().elidedText(
            f'{self.stats.pulls} 抽 · 均 {average_text(self.stats.average)}',
            Qt.TextElideMode.ElideRight,
            max(20, width - 10),
        )
        painter.setPen(theme.color('text_secondary'))
        painter.drawText(QRectF(5, 104, max(20, width - 10), 18), Qt.AlignmentFlag.AlignCenter, meta_text)
        painter.end()

    def _animate(self, spring, target):
        if should_skip_motion(self):
            spring.snap(target)
        else:
            spring.set_target(target)
        self.update()

    def enterEvent(self, event):
        super().enterEvent(event)
        self._animate(self._hover_spring, 1.0)

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._animate(self._hover_spring, 0.0)
        self._animate(self._press_spring, 0.0)

    def mousePressEvent(self, event):
        self._keyboard_focus = False
        if event.button() == Qt.MouseButton.LeftButton:
            self._animate(self._press_spring, 1.0)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._animate(self._press_spring, 1.0 if self.hitButton(event.position().toPoint()) else 0.0)

    def mouseReleaseEvent(self, event):
        self._animate(self._press_spring, 0.0)
        super().mouseReleaseEvent(event)

    def focusInEvent(self, event):
        self._keyboard_focus = event.reason() in (
            Qt.FocusReason.TabFocusReason,
            Qt.FocusReason.BacktabFocusReason,
            Qt.FocusReason.ShortcutFocusReason,
        )
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        self._keyboard_focus = False
        super().focusOutEvent(event)
        self.update()


class StarRow(QWidget):
    """一个五星: 图标、名字、抽数条、日期。"""

    def __init__(self, star, pool, pixmap, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 6, 0, 6)
        layout.setSpacing(12)
        picture = QLabel(self)
        picture.setFixedSize(STAR_ICON, STAR_ICON)
        picture.setPixmap(pixmap)
        layout.addWidget(picture)
        names = QWidget(self)
        names.setMinimumWidth(186)
        names.setMaximumWidth(232)
        texts = QVBoxLayout(names)
        texts.setContentsMargins(0, 0, 0, 0)
        texts.setSpacing(2)
        title = QHBoxLayout()
        title.setContentsMargins(0, 0, 0, 0)
        title.setSpacing(5)
        name_label = _ElidedLabel(star.name, 'strong', names)
        name_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        title.addWidget(name_label, 1)
        if pool in EVENT_POOLS and not star.limited:
            title.addWidget(Pill('歪', 'danger', names), 0)
        elif pool == CHARACTER_POOL and not star.lost:
            title.addWidget(Pill('没歪', 'success', names), 0)
        if star.manual:
            title.addWidget(Pill('补录', 'neutral', names), 0)
        texts.addLayout(title)
        texts.addWidget(Label(f'连歪共 {star.total} 抽' if star.lost else star.kind, 'caption', names))
        layout.addWidget(names)
        layout.addWidget(Bar(star.cost / PITY, cost_color(star.cost), str(star.cost), parent=self), 1)
        date_label = Label(star.time[:10], 'caption', self, tabular=True)
        date_label.setFixedWidth(82)
        date_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(date_label)
        steps = [f'{each.name} {each.cost} 抽' for each in (*star.lost, star)] if star.lost else []
        self.setToolTip('\n'.join((star.time, *steps)))


def pull_shares(summary):
    """累计抽数分三段: [(抽数, 百分之几)], 照 SHARES 的顺序; 百分数加起来正好 100。"""
    counts = [stats.pulls if (stats := summary.pool(pool)) else 0 for pool in (1, 2)]
    counts.append(summary.total - sum(counts))
    exact = [count * 100 / max(1, summary.total) for count in counts]
    whole = [int(value) for value in exact]
    left = round(sum(exact)) - sum(whole)
    for index in sorted(range(len(exact)), key=lambda i: whole[i] - exact[i])[:left]:
        whole[index] += 1
    return list(zip(counts, whole))


def share_color(index):
    _name, dark, light = SHARES[index]
    return QColor(dark if theme.is_dark() else light)


class ShareRing(QWidget):
    """累计抽数的大圆环, 中间的字用布局往里放。"""
    SIZE, WIDTH, GAP = 172, 12, 2.0  # GAP: 两段之间空几度

    def __init__(self, parent=None):
        super().__init__(parent)
        self.counts = ()
        self.setFixedSize(self.SIZE, self.SIZE)
        theme.changed.connect(self.update)

    def set_counts(self, counts):
        self.counts = tuple(counts)
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        half = self.WIDTH / 2
        ring = QRectF(self.rect()).adjusted(half, half, -half, -half)
        total = sum(self.counts)
        if not total:
            painter.setPen(QPen(theme.color('control_hover'), self.WIDTH))
            painter.drawEllipse(ring)
        gap = self.GAP if sum(map(bool, self.counts)) > 1 else 0
        start = 90.0
        for index, count in enumerate(self.counts):
            if not count:
                continue
            span = count / total * 360
            painter.setPen(QPen(share_color(index), self.WIDTH, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            painter.drawArc(ring, round(start * 16), -round(max(1.0, span - gap) * 16))
            start -= span
        painter.end()


class ShareDot(QWidget):
    def __init__(self, index, parent=None):
        super().__init__(parent)
        self.index = index
        self.setFixedSize(8, 8)
        theme.changed.connect(self.update)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(share_color(self.index))
        painter.drawEllipse(self.rect())
        painter.end()


class ColorSwatch(QWidget):
    """轻量静态色块图例, 随主题重绘, 不创建动画弹簧。"""

    def __init__(self, color, size=10, parent=None):
        super().__init__(parent)
        self.color = color
        self.setFixedSize(size, size)
        theme.changed.connect(self.update)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.color(self.color))
        radius = min(4.0, min(self.width(), self.height()) / 2.0)
        painter.drawRoundedRect(QRectF(self.rect()), radius, radius)
        painter.end()


class LinkDialog(Dialog):
    """粘贴唤取记录链接。链接等于看记录的钥匙: 不显示出来, 仅解析成功取走后才清空。"""

    def __init__(self, parent):
        super().__init__(parent, '粘贴唤取记录链接', ok_text='读取', cancel_text='取消', width=480)
        self.link = None
        guide = Label('先在游戏里打开「唤取记录」页，再粘贴链接（手机、云游戏或其他电脑均适用）。仅在内存中解析，不会写入日志。',
                      'secondary', word_wrap=True)
        input_row = QHBoxLayout()
        input_row.setContentsMargins(0, 0, 0, 0)
        input_row.setSpacing(8)
        self.link_edit = QLineEdit()
        self.link_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.link_edit.setPlaceholderText('https://aki-gm-resources…')
        self.link_edit.textChanged.connect(self._on_text_changed)
        self.paste_button = Button('从剪贴板粘贴', icon='link')
        self.paste_button.clicked.connect(self._paste_clipboard)
        input_row.addWidget(self.link_edit, 1)
        input_row.addWidget(self.paste_button)
        self.status_label = Label('', 'caption', word_wrap=True)
        self.status_label.hide()
        self.error_label = self.status_label  # 兼容外部/测试检查
        self.body.addWidget(guide)
        self.body.addLayout(input_row)
        self.body.addWidget(self.status_label)

    def _paste_clipboard(self):
        text = QApplication.clipboard().text().strip()
        if text:
            self.link_edit.setText(text)
        self.link_edit.setFocus()

    def _set_inline_status(self, text, tone=''):
        if not text:
            self.status_label.hide()
            return
        self.status_label.setProperty('tone', tone)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
        self.status_label.setText(text)
        self.status_label.show()

    def _on_text_changed(self, text):
        raw = text.strip()
        if not raw:
            self._set_inline_status('')
            return
        if pasted_link(raw) is not None:
            self._set_inline_status('链接格式正确，点击「读取」开始获取', 'success')
        else:
            self._set_inline_status('这不是有效的唤取记录链接（需包含 player_id 等参数）', 'danger')

    def open(self):
        super().open()
        self.link_edit.setFocus()

    def validate(self):
        self.link = pasted_link(self.link_edit.text())
        if self.link is None:
            self._set_inline_status('这不是唤取记录链接', 'danger')
            self.link_edit.setFocus()
            self.link_edit.selectAll()
            return False
        self.link_edit.setText('')  # 仅解析成功取走后清空, clear() 还能撤销回来
        return True


class GachaPanel(QWidget):
    # 后台线程干完活, 把(回调, 结果, 异常)交回界面线程
    background_done = Signal(object, object, object)

    def __init__(self):
        super().__init__()
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(PAGE_SPACING)
        self.background_done.connect(lambda done, result, error: done(result, error))
        self.account = None
        self.summary = summarize(Account('', {}))
        self.weapon_files = {}
        self.pool = CHARACTER_POOL
        self.expanded = False
        self._loaded = False
        self._busy = False
        self._has_error = False
        self._pool_buttons = {}
        page.addLayout(self._build_header())
        self.empty_card = self._build_empty_state()
        page.addWidget(self.empty_card)
        self.overview_host = QWidget()
        self.overview_host.setLayout(self._build_overview())
        self.overview_host.layout().setContentsMargins(0, 0, 0, 0)
        page.addWidget(self.overview_host)
        page.addWidget(self._build_details())
        self._set_busy(False)
        self._render()
        theme.changed.connect(self._on_theme)

    # ---------------- 搭页面 ----------------

    def _build_header(self):
        self.status_dot = StatusDot('neutral')
        self.read_ring = ProgressRing(16)
        self.read_ring.hide()
        self.status_label = Label('', 'secondary', tabular=True)
        self.remind_pill = Pill('', 'warning', tabular=True)
        self.remind_pill.hide()
        self.remind_label = self.remind_pill
        self.link_button = Button('粘贴链接', icon='link')
        self.link_button.setToolTip('手机、云游戏、别的电脑上的唤取记录链接')
        self.link_button.clicked.connect(self._read_link)
        self.read_button = Button('读取', icon='refresh', variant='primary')
        self.read_button.setToolTip('先在游戏里打开一次唤取记录页。官方记录有约 30 分钟延迟, 只留 6 个月; 读过的存在本地')
        self.read_button.clicked.connect(self._read)
        self.more_button = Button(icon='more')
        self.more_button.setToolTip('更多操作（补录 / 导入 / 导出）')
        self.more_button.setAccessibleName('更多操作')
        self.more_button.clicked.connect(self._open_more_menu)
        self.more_menu = QMenu(self)
        self.manual_action = self.more_menu.addAction(kit_icon('plus'), '补录老五星')
        self.manual_action.triggered.connect(self._edit_manual)
        self.import_action = self.more_menu.addAction(kit_icon('download'), '导入备份…')
        self.import_action.triggered.connect(self._import)
        self.export_action = self.more_menu.addAction(kit_icon('export'), '导出备份…')
        self.export_action.triggered.connect(self._export)
        theme.install(self.more_menu)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        row.addWidget(self.status_dot)
        row.addWidget(self.read_ring)
        row.addWidget(self.status_label)
        row.addWidget(self.remind_pill)
        row.addStretch(1)
        row.addWidget(self.link_button)
        row.addWidget(self.read_button)
        row.addWidget(self.more_button)
        return row

    def _open_more_menu(self):
        self.more_menu.adjustSize()
        pos = self.more_button.mapToGlobal(
            QPoint(self.more_button.width() - self.more_menu.sizeHint().width(), self.more_button.height() + 4)
        )
        self.more_menu.popup(pos)

    def _build_empty_state(self):
        card = Card()
        box = QVBoxLayout(card)
        box.setContentsMargins(0, 0, 0, 0)
        self.empty_state = EmptyState(
            'layers',
            '还没有抽卡记录',
            '先在游戏里打开一次唤取记录页，再点击读取日志；也可粘贴链接或导入备份。',
            card,
        )
        self.empty_read_button = Button('读取游戏日志', icon='refresh', variant='primary')
        self.empty_read_button.clicked.connect(self._read)
        self.empty_link_button = Button('粘贴链接', icon='link')
        self.empty_link_button.clicked.connect(self._read_link)
        self.empty_import_button = Button('导入备份', icon='download')
        self.empty_import_button.clicked.connect(self._import)
        self.empty_state.add_action(self.empty_read_button)
        self.empty_state.add_action(self.empty_link_button)
        self.empty_state.add_action(self.empty_import_button)
        box.addWidget(self.empty_state)
        return card

    def _build_overview(self):
        """大小错落: 左边通高的是累计抽数和它的卡池占比环, 小保底次之。"""
        self.numbers = {
            'total': big_label('', 42), 'flips': big_label('', 40), 'character': big_label('', 36), 'weapon': big_label('', 20),
            'limited': big_label('', 20)}
        numbers = self.numbers
        grid = QGridLayout()
        grid.setSpacing(PAGE_SPACING)
        for column, stretch in enumerate((128, 148, 115, 95)):
            grid.setColumnStretch(column, stretch)
        for row, height in enumerate((58, 58, 146)):
            grid.setRowMinimumHeight(row, height)

        grid.addWidget(self._build_total(), 0, 0, 3, 1)

        flips, box = self._stat_card((20, 14, 20, 16))
        box.addWidget(Label('小保底没歪', 'secondary'))
        box.addWidget(numbers['flips'])
        box.addStretch(1)
        self.flips_bar = Bar(height=10, reference=0.5)
        self.flips_bar.setToolTip('虚线为 50% 基准线')
        box.addWidget(self.flips_bar)
        grid.addWidget(flips, 0, 1, 2, 1)

        character, box = self._stat_card((20, 14, 20, 16))
        box.addWidget(Label('限定角色平均', 'secondary'))
        box.addWidget(numbers['character'])
        box.addStretch(1)
        grid.addWidget(character, 0, 2, 2, 1)

        for row, (key, title) in enumerate((('weapon', '限定武器平均'), ('limited', '限定全部平均'))):
            card = Card()
            line_box = QHBoxLayout(card)
            line_box.setContentsMargins(16, 0, 16, 0)
            line_box.addWidget(Label(title, 'secondary'))
            line_box.addStretch(1)
            line_box.addWidget(numbers[key])
            grid.addWidget(card, row, 3)

        pools = Card()
        self.pool_grid = QGridLayout(pools)
        self.pool_grid.setContentsMargins(6, 6, 6, 6)
        self.pool_grid.setSpacing(4)
        self.pool_group = QButtonGroup(self)
        self.pool_group.idClicked.connect(self._on_pool)
        grid.addWidget(pools, 2, 1, 1, 3)
        return grid

    def _build_total(self):
        card, box = self._stat_card((20, 16, 20, 14))
        center = Qt.AlignmentFlag.AlignCenter
        self.share_ring = ShareRing()
        inside = QVBoxLayout(self.share_ring)
        inside.setContentsMargins(16, 12, 16, 12)
        inside.setSpacing(1)
        self.stars_label = Label('', 'caption', tabular=True)
        inside.addStretch(1)
        for label in (Label('累计抽数', 'caption'), self.numbers['total'], self.stars_label):
            inside.addWidget(label, 0, center)
        inside.addStretch(1)
        box.addWidget(self.share_ring, 0, Qt.AlignmentFlag.AlignHCenter)
        box.addStretch(1)
        self.share_rows = []
        for index, (name, _dark, _light) in enumerate(SHARES):
            row = QWidget()
            line_box = QHBoxLayout(row)
            line_box.setContentsMargins(0, 2, 0, 2)
            line_box.setSpacing(7)
            count, share = Label('', 'strong', tabular=True), Label('', 'caption', tabular=True)
            share.setFixedWidth(36)
            share.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            line_box.addWidget(ShareDot(index))
            line_box.addWidget(Label(name, 'secondary'))
            line_box.addStretch(1)
            line_box.addWidget(count)
            line_box.addWidget(share)
            box.addWidget(row)
            self.share_rows.append((row, count, share))
        return card

    @staticmethod
    def _stat_card(margins):
        card = Card()
        box = QVBoxLayout(card)
        box.setContentsMargins(*margins)
        box.setSpacing(0)
        return card, box

    def _build_details(self):
        card, box = self._stat_card((20, 14, 20, 12))
        head_host = QWidget()
        head_host.setFixedHeight(38)
        head = QHBoxLayout(head_host)
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(14)
        self.pages = TabStrip('pill')
        self.pages.add_tab('stars', '五星记录')
        self.pages.add_tab('forecast', '抽卡预期')
        self.pages.current_changed.connect(self._on_tab_changed)
        head.addWidget(self.pages)
        self.list_title = _ElidedLabel('', 'subtitle', tabular=True)
        self.list_title.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        head.addWidget(self.list_title, 1)
        self.legend = QWidget()
        legend = QHBoxLayout(self.legend)
        legend.setContentsMargins(0, 0, 0, 0)
        legend.setSpacing(5)
        for _limit, color, title in COST_COLORS:
            legend.addWidget(ColorSwatch(color, 10, self.legend))
            legend.addWidget(Label(title, 'caption'))
            legend.addSpacing(8)
        head.addWidget(self.legend)
        box.addWidget(head_host)
        box.addSpacing(8)
        self.details_sep = line()
        box.addWidget(self.details_sep)
        self.star_list = QWidget()
        self.star_rows = QVBoxLayout(self.star_list)
        self.star_rows.setContentsMargins(0, 0, 0, 0)
        self.star_rows.setSpacing(0)
        box.addWidget(self.star_list)
        self.forecast = ForecastView()
        box.addWidget(self.forecast)
        return card

    def _on_tab_changed(self, _page):
        self._show_pool()

    # ---------------- 显示 ----------------

    def _render(self):
        summary, numbers = self.summary, self.numbers
        has_records = bool(summary.total or summary.pools)
        self.empty_card.setVisible(not has_records)
        self.overview_host.setVisible(has_records)
        won, flips = summary.coin_flips()
        numbers['total'].setText(str(summary.total))
        stars = sum(len(stats.stars) for stats in summary.pools)
        self.stars_label.setText(f'{stars} 五星 · 均 {average_text(summary.average_all())}' if summary.total else '还没有记录')
        shares = pull_shares(summary)
        self.share_ring.set_counts(count for count, _share in shares)
        for (row, count_label, share_label), (count, share) in zip(self.share_rows, shares):
            row.setVisible(count > 0)
            count_label.setText(str(count))
            share_label.setText(f'{share}%' if share else '<1%')
        numbers['flips'].setText(f'{won / flips:.0%}' if flips else '—')
        self.flips_bar.set_share(won / flips if flips else 0)
        for key, value in (('character', summary.average_limited(CHARACTER_POOLS)),
                           ('weapon', summary.average_limited(WEAPON_POOLS)),
                           ('limited', summary.average_limited(CHARACTER_POOLS + WEAPON_POOLS))):
            numbers[key].setText(average_text(value))

        new_ids = [stats.pool for stats in summary.pools]
        if new_ids == list(self._pool_buttons):
            for stats in summary.pools:
                self._pool_buttons[stats.pool].set_stats(stats)
        else:
            for button in self.pool_group.buttons():
                self.pool_group.removeButton(button)
            self._clear(self.pool_grid)
            self._pool_buttons.clear()
            for index, stats in enumerate(summary.pools):
                button = PoolButton(stats)
                self.pool_group.addButton(button, stats.pool)
                self._pool_buttons[stats.pool] = button
                self.pool_grid.addWidget(button, index // POOL_COLUMNS, index % POOL_COLUMNS)
            for column in range(POOL_COLUMNS):
                self.pool_grid.setColumnStretch(column, 1)
        if summary.pools and summary.pool(self.pool) is None:
            self.pool = summary.pools[0].pool
        self._show_pool()

    def _show_pool(self):
        """当前卡池的五星, 或者抽卡预期。"""
        has_records = bool(self.summary.total or self.summary.pools)
        button = self.pool_group.button(self.pool)
        if button is not None:
            button.setChecked(True)
        listing = self.pages.current_key() == 'stars'
        self.forecast.setVisible(not listing)
        self._clear(self.star_rows)
        if not listing:
            self.list_title.setText('概率与期望模拟')
            self.legend.setVisible(False)
            self.star_list.setVisible(False)
            self.details_sep.setVisible(True)
            return
        if not has_records:
            self.list_title.setText('读取记录后显示五星列表，也可切到「抽卡预期」')
            self.legend.setVisible(False)
            self.star_list.setVisible(False)
            self.details_sep.setVisible(False)
            return
        self.details_sep.setVisible(True)
        self.legend.setVisible(True)
        self.star_list.setVisible(True)
        stats = self.summary.pool(self.pool)
        stars = stats.stars[::-1] if stats else ()
        self.list_title.setText(f'{stats.name} · 五星 {len(stars)}' if stats else '')
        ratio = screen_ratio(self)
        for index, star in enumerate(stars if self.expanded else stars[:FIRST_ROWS]):
            if index:
                self.star_rows.addWidget(line())
            self.star_rows.addWidget(StarRow(star, self.pool, star_pixmap(star, self.weapon_files, ratio)))
        if not stars:
            empty = Label('还没有五星', 'secondary')
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setMinimumHeight(88)
            self.star_rows.addWidget(empty)
        elif len(stars) > FIRST_ROWS:
            text = '收起' if self.expanded else f'展开其余 {len(stars) - FIRST_ROWS} 个'
            more = Button(text, variant='subtle')
            more.clicked.connect(self._toggle_rows)
            self.star_rows.addWidget(line())
            self.star_rows.addWidget(more)

    def _toggle_rows(self):
        self.expanded = not self.expanded
        self._show_pool()

    def _on_pool(self, pool):
        self.pool, self.expanded = pool, False
        if self.pages.current_key() == 'stars':
            self._show_pool()
        else:
            self.pages.set_current('stars')  # 会走到 _show_pool

    def _on_theme(self):
        self._show_pool()  # 没图标的那种是按主题色画的

    @staticmethod
    def _clear(layout):
        while layout.count():
            widget = layout.takeAt(0).widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    # ---------------- 读取 ----------------

    def showEvent(self, event):
        super().showEvent(event)
        if not self._loaded:
            self._loaded = True
            self._load_local()
        else:
            self._show_remind()  # 软件可能开了好几天

    def _load_local(self):
        """本地存着的先显示出来。"""
        try:
            accounts = load_accounts()
        except (OSError, ValueError) as e:
            self._show_error(e)
            return
        if accounts:
            self._show_account(accounts[0])
        else:
            self.status_label.setText('还没读取过')
            self.forecast.prefill(self.summary)

    def _show_account(self, account):
        self.account = account
        self._has_error = False
        self.summary = summarize(account)
        self.forecast.prefill(self.summary)
        self._show_remind()
        self._set_busy(False)
        self.status_label.setText(f'{account.read_at[:16]} 读取')
        names = {star.name for limited in (True, False) for star in self.summary.stars(WEAPON, limited)}
        self.weapon_files = weapon_icons(names)
        self._render()
        if names - set(self.weapon_files):
            self._run_in_background(lambda: fetch_weapon_icons(names), self._on_icons)

    def _sync_status_dot(self):
        if self._has_error:
            self.status_dot.set_tone('danger')
            return
        if self.account is None:
            self.status_dot.set_tone('neutral')
            return
        days = days_to_gap(self.account.read_at)
        self.status_dot.set_tone('danger' if days <= 0 else 'warning' if days <= REMIND_DAYS else 'success')

    def _show_remind(self):
        """官方只留 6 个月: 快断档、已经断档了提醒一句。"""
        days = days_to_gap(self.account.read_at) if self.account else REMIND_DAYS + 1
        if days <= 0:
            text, tone = '超过 6 个月没读，可能缺记录', 'danger'
        elif days <= REMIND_DAYS:
            text, tone = f'{days} 天内再读一次', 'warning'
        else:
            text, tone = '', 'warning'
        if text:
            self.remind_pill.set_tone(tone)
            self.remind_pill.setText(text)
            self.remind_pill.show()
        else:
            self.remind_pill.setText('')
            self.remind_pill.hide()
        self._sync_status_dot()

    def _set_busy(self, busy):
        self._busy = bool(busy)
        self.read_ring.setVisible(self._busy)
        self.status_dot.setVisible(not self._busy)
        if not self._busy:
            self._sync_status_dot()
        for button in (self.read_button, self.link_button, self.more_button,
                       self.empty_read_button, self.empty_link_button, self.empty_import_button):
            button.setEnabled(not self._busy)
        self.import_action.setEnabled(not self._busy)
        for action in (self.export_action, self.manual_action):
            action.setEnabled(not self._busy and self.account is not None)

    def _on_icons(self, files, error):
        if files and files != self.weapon_files:
            self.weapon_files = files
            self._show_pool()

    def _read(self, _checked=False, link=None):
        self._set_busy(True)
        self.status_label.setText('读取中…')
        self._run_in_background(lambda: merge_and_save(read_pools(link)), self._on_read)

    def _read_link(self):
        dialog = LinkDialog(self)
        try:
            if dialog.exec():
                self._read(link=dialog.link)
        finally:
            dialog.deleteLater()

    def _on_read(self, account, error):
        self._set_busy(False)
        if error is None:
            self._show_account(account)
        else:
            self._show_error(error)

    def _edit_manual(self):
        dialog = ManualDialog(self, self.account, self.pool)
        try:
            if not dialog.exec():
                return
            account = save_manual(dialog.manual, dialog.gaps)
        except (OSError, ValueError) as e:
            show_toast(self.window(), str(e), title='没存上', tone='danger')
        else:
            self._show_account(account)
        finally:
            dialog.deleteLater()

    def _export(self):
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        path, _filter = QFileDialog.getSaveFileName(
            self, '导出抽卡记录', str(Path(folder) / f'抽卡记录_{date.today()}.json'), '抽卡记录 (*.json)')
        if not path:
            return
        try:
            export_account(self.account, path)
        except OSError as e:
            show_toast(self.window(), str(e), title='没导出', tone='danger')
        else:
            show_toast(self.window(), Path(path).name, title='已导出', tone='success')

    def _import(self):
        path, _filter = QFileDialog.getOpenFileName(self, '导入抽卡记录', '', '抽卡记录 (*.json)')
        if not path:
            return
        try:
            result = import_file(path, ask_same=self._ask_same)
        except (OSError, ValueError) as e:
            show_toast(self.window(), str(e), title='没导入', tone='danger')
            return
        if result is None:
            return
        accounts, unmatched = result
        self._show_account(accounts[0])
        text = '和本地的记录对不上, 当成另一个号单独存了' if unmatched else f'共 {self.summary.total} 抽'
        show_toast(self.window(), text, title='已导入', tone='warning' if unmatched else 'success')

    def _ask_same(self):
        """文件和现在这个号没有重合的记录: 是同一个号 True, 另一个号 False, 不导入 None。"""
        dialog = Dialog(self, '是现在这个号的记录吗？', '文件和本地的记录没有重合, 认不出是不是同一个号。',
                        ok_text='是', cancel_text='取消')
        dialog.add_button('other', '不是, 单独存')
        try:
            return True if dialog.exec() else False if dialog.choice == 'other' else None
        finally:
            dialog.deleteLater()

    def _show_error(self, error):
        known = isinstance(error, (GachaError, ValueError, OSError))
        text = str(error) if known else f'读取出错: {type(error).__name__}'
        if not isinstance(error, GachaError):
            logger.error(f'gacha read failed: {type(error).__name__}')
        self._has_error = True
        self._sync_status_dot()
        self.status_label.setText('没读到')
        show_toast(self.window(), text, title='没读到', tone='danger')

    def _run_in_background(self, work, done):
        def runner():
            try:
                result, error = work(), None
            except Exception as e:  # noqa: BLE001 交回界面线程显示
                result, error = None, e
            self.background_done.emit(done, result, error)

        threading.Thread(target=runner, name='gacha_panel', daemon=True).start()
