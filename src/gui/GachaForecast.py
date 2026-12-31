"""「抽卡记录」里的「抽卡预期」: 填想要几个限定角色、几把限定武器和手上有的, 算全部出齐的概率和还差多少。

算法在 src/gacha/odds.py。填的存 configs/gacha/forecast.json, 下次打开还在; 已垫和大小保底照记录填,
手改过的只管到这个池读到新记录为止。
"""
from functools import partial

from PySide6.QtCore import QPointF, QRectF, QTimer, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QAbstractSpinBox, QBoxLayout, QFrame, QGridLayout, QHBoxLayout, QSizePolicy, QSlider,
                               QSpinBox, QVBoxLayout, QWidget)

from ok import Logger
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.inputs import NumberBox, require_focus_for_wheel
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import contrast_ratio, theme
from src.gacha.odds import PITY, PULL_COST, Wish, forecast
from src.gacha.records import load_inputs, save_inputs

logger = Logger.get_logger(__name__)
_TNUM_TAG = QFont.Tag('tnum') if hasattr(QFont, 'Tag') else None


def tnum_font(font: QFont) -> QFont:
    """Activate OpenType tabular numerals on ``font`` when supported."""
    if _TNUM_TAG is not None and hasattr(font, 'setFeature'):
        font.setFeature(_TNUM_TAG, 1)
    return font


def readable_text_accent() -> QColor:
    """Return an accent shade meeting WCAG AA (>= 4.5:1) against ``surface``."""
    surface = theme.color('surface')
    color = QColor(theme.accent())
    if contrast_ratio(color, surface) >= 4.5:
        return color
    step = 0.06 if theme.is_dark() else -0.06
    for _ in range(18):
        if contrast_ratio(color, surface) >= 4.5:
            break
        h, s, l, a = color.getHslF()
        color.setHslF(h, s, max(0.0, min(1.0, l + step)), a)
    return color

CHARACTER_POOL, WEAPON_POOL = 1, 2
POOLS = {CHARACTER_POOL: '角色', WEAPON_POOL: '武器'}
TIDES = {CHARACTER_POOL: '浮金波纹', WEAPON_POOL: '铸潮波纹'}
# 与 GachaPanel.SHARES 保持一致: 角色=金, 武器=蓝
POOL_COLORS = {CHARACTER_POOL: ('#F2C14E', '#BF8A0E'), WEAPON_POOL: ('#3F86EE', '#2563EB')}
MAX_COUNT = 50
INPUT_WIDTH = 112
SIDE_WIDTH = 344
NARROW_BREAKPOINT = 780
CURVE_POINTS = 400
INPUT_DEBOUNCE_MS = 250


def pool_color(pool):
    """Return the theme-adaptive color matching GachaPanel (character=gold, weapon=blue)."""
    dark, light = POOL_COLORS.get(pool, POOL_COLORS[CHARACTER_POOL])
    return QColor(dark if theme.is_dark() else light)


def _write_inputs(payload):
    try:
        save_inputs(payload)
    except OSError as e:
        logger.warning(f'forecast inputs not saved: {type(e).__name__}')


def _flush_pending_state(state):
    payload = state.get('payload')
    if payload is not None:
        state['payload'] = None
        _write_inputs(payload)


def big_label(text='', size=24, accent=False, parent=None):
    """字号自己定的粗体等宽数字; accent 的用 WCAG AA 可读强调色, 换主题时要再调一次 tint。"""
    label = Label(text, 'strong', parent, tabular=True)
    label.big_size, label.accent = size, accent
    tint(label)
    return label


def tint(label):
    tracking = ' letter-spacing: -0.02em;' if label.big_size >= 32 else (' letter-spacing: -0.01em;' if label.big_size >= 24 else '')
    color = f' color: {readable_text_accent().name()};' if label.accent else ''
    label.setStyleSheet(f'font-size: {label.big_size}px; font-weight: 700;{tracking}{color}')


def line(vertical=False):
    frame = QFrame()
    frame.setObjectName('tabSeparator')
    frame.setFixedWidth(1) if vertical else frame.setFixedHeight(1)
    return frame


class OddsCurve(QWidget):
    """用星声、月相抽 k 抽内全部出齐的概率, 现在够抽到的位置打个点。波纹各池用各的, 不算在横轴里。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.result, self.afford = None, 0
        self._hover_pull = None
        self.setFixedHeight(136)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        theme.changed.connect(self.update)

    def set_result(self, result, afford):
        self.result, self.afford = result, afford
        if result is None or len(result.curve) <= 1:
            self._hover_pull = None
        elif self._hover_pull is not None:
            self._hover_pull = min(self._hover_pull, len(result.curve) - 1)
        self.update()

    def _plot_rect(self):
        return QRectF(40, 12, max(10, self.width() - 60), max(10, self.height() - 48))

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        if self.result is None or len(self.result.curve) <= 1:
            if self._hover_pull is not None:
                self._hover_pull = None
                self.update()
            return
        plot = self._plot_rect()
        x = event.position().x()
        if plot.left() - 6 <= x <= plot.right() + 6 and plot.top() - 6 <= event.position().y() <= plot.bottom() + 6:
            last = len(self.result.curve) - 1
            share = max(0.0, min(1.0, (x - plot.left()) / max(1.0, plot.width())))
            pull = round(share * last)
            if pull != self._hover_pull:
                self._hover_pull = pull
                self.update()
        elif self._hover_pull is not None:
            self._hover_pull = None
            self.update()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        if self._hover_pull is not None:
            self._hover_pull = None
            self.update()

    def paintEvent(self, _event):
        if self.result is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = tnum_font(QFont(painter.font()))
        font.setPixelSize(11)
        painter.setFont(font)
        plot = self._plot_rect()
        curve = self.result.curve
        trivial = len(curve) <= 1
        last = max(1, len(curve) - 1)

        def point(pulls, chance):
            return QPointF(plot.left() + pulls / last * plot.width(), plot.bottom() - chance * plot.height())

        for chance in (0, 0.5, 1):
            y = point(0, chance).y()
            painter.setPen(QPen(theme.color('border'), 1))
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            painter.setPen(theme.color('text_tertiary'))
            painter.drawText(QRectF(0, y - 8, 34, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             f'{chance:.0%}')
        if trivial:
            painter.drawText(QRectF(plot.left() - 16, plot.bottom() + 3, 32, 16), Qt.AlignmentFlag.AlignCenter, '0')
        else:
            for pulls in sorted({round(last * part / 4) for part in range(5)}):
                painter.drawText(QRectF(point(pulls, 0).x() - 20, plot.bottom() + 3, 40, 16),
                                 Qt.AlignmentFlag.AlignCenter, str(pulls))
        painter.drawText(QRectF(plot.left(), plot.bottom() + 19, plot.width(), 16), Qt.AlignmentFlag.AlignCenter,
                         '波纹已足够' if trivial else '星声月相抽数')
        accent = theme.accent()
        if trivial:
            line_points = [point(0, 1.0), point(last, 1.0)]
        else:
            step = len(curve) // CURVE_POINTS + 1
            shown = [*range(0, len(curve) - 1, step), len(curve) - 1]
            line_points = [point(pulls, float(curve[pulls])) for pulls in shown]
        # Subtle Apple-Stocks vertical fade fill under the probability curve
        area_points = [QPointF(line_points[0].x(), plot.bottom()), *line_points,
                       QPointF(line_points[-1].x(), plot.bottom())]
        grad = QLinearGradient(0, plot.top(), 0, plot.bottom())
        top_c = QColor(accent)
        top_c.setAlpha(42 if theme.is_dark() else 34)
        bot_c = QColor(accent)
        bot_c.setAlpha(0)
        grad.setColorAt(0.0, top_c)
        grad.setColorAt(1.0, bot_c)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawPolygon(QPolygonF(area_points))
        painter.setPen(QPen(accent, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPolyline(QPolygonF(line_points))
        if trivial:
            badge_text = '波纹已足够 100%'
            fm = painter.fontMetrics()
            bw = fm.horizontalAdvance(badge_text) + 16
            badge = QRectF(plot.center().x() - bw / 2, plot.center().y() - 11, bw, 22)
            fill = QColor(theme.color('elevated'))
            fill.setAlpha(230)
            painter.setBrush(fill)
            painter.setPen(QPen(theme.color('border_strong'), 1))
            painter.drawRoundedRect(badge, 6, 6)
            painter.setPen(theme.color('text'))
            painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, badge_text)
        else:
            # Expected pulls beyond tides vertical guide line
            exp_pulls = self.result.expected_astrite / PULL_COST
            if 0.0 <= exp_pulls <= last:
                ex = point(exp_pulls, 0).x()
                exp_color = theme.color('warning')
                exp_pen = QPen(exp_color, 1, Qt.PenStyle.DotLine)
                painter.setPen(exp_pen)
                painter.drawLine(QPointF(ex, plot.top()), QPointF(ex, plot.bottom()))
                exp_text = f'预期 {round(exp_pulls)}'
                tw = painter.fontMetrics().horizontalAdvance(exp_text) + 8
                tx = max(plot.left(), min(plot.right() - tw, ex - tw / 2))
                tag_rect = QRectF(tx, plot.top() - 1, tw, 15)
                tag_bg = QColor(theme.color('surface'))
                tag_bg.setAlpha(210)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(tag_bg)
                painter.drawRoundedRect(tag_rect, 3, 3)
                painter.setPen(exp_color)
                painter.drawText(tag_rect, Qt.AlignmentFlag.AlignCenter, exp_text)
        here = 0 if trivial else min(self.afford, len(curve) - 1)
        dot = point(here, self.result.chance)
        painter.setPen(QPen(accent, 1, Qt.PenStyle.DashLine))
        painter.drawLine(point(here, 0), dot)
        painter.setPen(QPen(theme.color('surface'), 2))
        painter.setBrush(accent)
        painter.drawEllipse(dot, 5, 5)
        # Interactive hover crosshair & tooltip badge
        if not trivial and self._hover_pull is not None:
            hp = self._hover_pull
            hc = float(curve[min(hp, len(curve) - 1)])
            hpt = point(hp, hc)
            guide = QColor(theme.color('text_tertiary'))
            guide.setAlpha(155)
            painter.setPen(QPen(guide, 1, Qt.PenStyle.DashLine))
            painter.drawLine(QPointF(hpt.x(), plot.top()), QPointF(hpt.x(), plot.bottom()))
            painter.drawLine(QPointF(plot.left(), hpt.y()), QPointF(plot.right(), hpt.y()))
            painter.setPen(QPen(accent, 2))
            painter.setBrush(theme.color('surface'))
            painter.drawEllipse(hpt, 4.5, 4.5)
            tip = f'{hp} 抽 · {percent(hc)}'
            fm = painter.fontMetrics()
            tw = fm.horizontalAdvance(tip) + 14
            th = 20
            tx = hpt.x() + 10
            if tx + tw > self.width() - 4:
                tx = hpt.x() - tw - 10
            ty = max(2.0, min(plot.bottom() - th, hpt.y() - th - 6))
            tip_rect = QRectF(tx, ty, tw, th)
            painter.setPen(QPen(theme.color('border_strong'), 1))
            painter.setBrush(theme.color('elevated'))
            painter.drawRoundedRect(tip_rect, 5, 5)
            painter.setPen(theme.color('text'))
            painter.drawText(tip_rect, Qt.AlignmentFlag.AlignCenter, tip)
        painter.end()


def percent(chance):
    if chance in (0, 1):
        return f'{chance:.0%}'
    return f'{chance:.1%}' if chance >= 0.001 else '<0.1%'


class StepBars(QWidget):
    """每多出一个的概率: 一根柱子一个, 按抽的顺序排, 角色、武器各一组。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.groups = ()  # (池, 每个的概率)
        self.setFixedHeight(118)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        theme.changed.connect(self.update)

    def set_groups(self, groups):
        self.groups = tuple(group for group in groups if group[1])
        self.update()

    def paintEvent(self, _event):
        count = sum(len(steps) for _pool, steps in self.groups)
        if not count:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = tnum_font(QFont(painter.font()))
        font.setPixelSize(11)
        painter.setFont(font)
        gap = 24
        slot = min(76.0, (self.width() - gap * (len(self.groups) - 1)) / count)
        bar = min(40.0, slot * 0.7)
        every = int(36 / slot) + 1  # 柱子挤的时候隔几根写一次
        top, bottom = 18, self.height() - 36
        center = Qt.AlignmentFlag.AlignCenter
        left = 0.0
        for pool, steps in self.groups:
            for index, chance in enumerate(steps):
                middle = left + slot * (index + 0.5)
                full = QRectF(middle - bar / 2, top, bar, bottom - top)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(theme.color('control_hover'))
                painter.drawRoundedRect(full, 3, 3)
                painter.setBrush(pool_color(pool))
                height = max(2.0, full.height() * chance)
                painter.drawRoundedRect(QRectF(full.left(), bottom - height, bar, height), 3, 3)
                if index % every == 0 or index == len(steps) - 1 and index % every > every / 2:
                    painter.setPen(theme.color('text'))
                    painter.drawText(QRectF(middle - 30, 0, 60, 16), center, percent(chance))
                    painter.setPen(theme.color('text_tertiary'))
                    painter.drawText(QRectF(middle - 30, bottom + 2, 60, 15), center, str(index + 1))
            width = slot * len(steps)
            painter.setPen(theme.color('text_secondary'))
            painter.drawText(QRectF(left + width / 2 - 40, bottom + 17, 80, 16), center, POOLS[pool])
            left += width + gap
        painter.end()


def _whole(value):
    return value if type(value) is int else 0


class ForecastView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.records = {pool: (0, pool == WEAPON_POOL, '') for pool in POOLS}  # 照记录是 (已垫, 必为限定, 最后一条的时间)
        self.edited = {}  # 手改过的, 同上; 时间是改的时候的
        self._main_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight, self)
        self._main_layout.setContentsMargins(0, 14, 0, 6)
        self._main_layout.setSpacing(20)
        self._side = self._build_inputs()
        self._vline = line(vertical=True)
        self._hline = line(vertical=False)
        self._hline.hide()
        self._result_host = QWidget()
        self._result_host.setLayout(self._build_result())
        self._main_layout.addWidget(self._side)
        self._main_layout.addWidget(self._vline)
        self._main_layout.addWidget(self._hline)
        self._main_layout.addWidget(self._result_host, 1)
        self._is_narrow = False
        self._restore()
        self._sync_pity_controls()
        self._show_result()
        self._pending_state = {'payload': None}
        self._result_dirty = False
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(INPUT_DEBOUNCE_MS)
        self._debounce_timer.timeout.connect(self._flush_input)
        self.destroyed.connect(partial(_flush_pending_state, self._pending_state))
        self.inputs = (self.astrite, self.lunite, *self.counts.values(), *self.tides.values(), *self.pity.values())
        for box in self.inputs:
            box.valueChanged.connect(self._on_input)
        for pool in POOLS:
            self.pity[pool].valueChanged.connect(partial(self._on_pity_box, pool))
            self.pity_sliders[pool].valueChanged.connect(partial(self._on_pity_slider, pool))
            self.pity_plus10[pool].clicked.connect(partial(self._bump_pity, pool, 10))
        for strip in (self.sure, self.first):
            strip.current_changed.connect(self._on_input)
        self._apply_pity_slider_styles()
        theme.changed.connect(self._on_theme)

    def _build_inputs(self):
        side = QWidget()
        side.setFixedWidth(SIDE_WIDTH)
        grid = QGridLayout(side)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(0, 1)
        right = Qt.AlignmentFlag.AlignRight
        # 手上有的都在上面, 整宽一行一个; 下面两列是按池分的
        wide = INPUT_WIDTH * 2 + 10
        self.astrite, self.lunite = (self._number(9_999_999, wide) for _ in range(2))
        self.tides = {pool: self._number(99_999, wide) for pool in POOLS}
        for row, (title, box) in enumerate((('星声', self.astrite), ('月相', self.lunite),
                                            *((TIDES[pool], self.tides[pool]) for pool in POOLS))):
            grid.addWidget(Label(title, 'secondary'), row, 0)
            grid.addWidget(box, row, 1, 1, 2, right)
        for row, title in enumerate(('想要限定', '已垫'), 5):
            grid.addWidget(Label(title, 'secondary'), row, 0)
        self.counts, self.pity, self.pity_sliders, self.pity_plus10 = {}, {}, {}, {}
        for column, (pool, name) in enumerate(POOLS.items(), 1):
            grid.addWidget(Label(name, 'strong'), 4, column, Qt.AlignmentFlag.AlignCenter)
            count = self.counts[pool] = NumberBox(int(pool == CHARACTER_POOL), 0, MAX_COUNT)
            count.setFixedWidth(INPUT_WIDTH)
            count.spin_box.setFont(tnum_font(QFont(count.spin_box.font())))
            count.spin_box.setStyleSheet('font-size: 15px; font-weight: 600;')
            for button in (count.minus_button, count.plus_button):
                button.setFixedWidth(32)
            self.pity[pool] = self._number(PITY - 1)
            for row, boxes in enumerate((self.counts, self.pity), 5):
                grid.addWidget(boxes[pool], row, column)
        pity_quick = QVBoxLayout()
        pity_quick.setContentsMargins(0, 2, 0, 2)
        pity_quick.setSpacing(6)
        for pool, name in POOLS.items():
            line_row = QHBoxLayout()
            line_row.setContentsMargins(0, 0, 0, 0)
            line_row.setSpacing(8)
            tag = Label(f'{name}垫', 'caption')
            tag.setFixedWidth(44)
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, PITY - 1)
            slider.setPageStep(10)
            slider.setCursor(Qt.CursorShape.PointingHandCursor)
            slider.setAccessibleName(f'{name}已垫滑条')
            require_focus_for_wheel(slider)
            plus10 = Button('+10抽', size='small', variant='subtle')
            plus10.setAccessibleName(f'{name}已垫加10抽')
            line_row.addWidget(tag)
            line_row.addWidget(slider, 1)
            line_row.addWidget(plus10)
            pity_quick.addLayout(line_row)
            self.pity_sliders[pool] = slider
            self.pity_plus10[pool] = plus10
        grid.addLayout(pity_quick, 7, 0, 1, 3)
        self.sure = TabStrip()
        self.sure.add_tab('', '小保底')
        self.sure.add_tab('sure', '大保底')
        self.first = TabStrip()
        for pool, name in POOLS.items():
            self.first.add_tab(str(pool), name)
        self.first_label = Label('先抽', 'secondary')
        for row, (label, strip) in enumerate(((Label('角色下个五星', 'secondary'), self.sure),
                                              (self.first_label, self.first)), 8):
            grid.addWidget(label, row, 0)
            grid.addWidget(strip, row, 1, 1, 2, right)
        grid.setRowStretch(10, 1)
        return side

    def _apply_pity_slider_styles(self):
        track = theme.color('border_strong').name()
        surface = theme.color('surface').name()
        for pool, slider in self.pity_sliders.items():
            col = pool_color(pool).name()
            slider.setStyleSheet(
                f'QSlider::groove:horizontal {{ height: 4px; background: {track}; border-radius: 2px; }}'
                f'QSlider::sub-page:horizontal {{ background: {col}; border-radius: 2px; }}'
                f'QSlider::handle:horizontal {{ width: 14px; height: 14px; margin: -5px 0; '
                f'border-radius: 7px; background: {col}; border: 2px solid {surface}; }}'
            )

    def _sync_pity_controls(self):
        for pool in POOLS:
            val = self.pity[pool].value()
            slider = self.pity_sliders[pool]
            slider.blockSignals(True)
            slider.setValue(val)
            slider.blockSignals(False)
            self.pity_plus10[pool].setEnabled(val < PITY - 1)

    def _on_pity_box(self, pool, value):
        slider = self.pity_sliders[pool]
        if slider.value() != value:
            slider.blockSignals(True)
            slider.setValue(value)
            slider.blockSignals(False)
        self.pity_plus10[pool].setEnabled(value < PITY - 1)

    def _on_pity_slider(self, pool, value):
        box = self.pity[pool]
        if box.value() != value:
            box.setValue(value)
        self.pity_plus10[pool].setEnabled(value < PITY - 1)

    def _bump_pity(self, pool, delta, *_):
        box = self.pity[pool]
        box.setValue(min(PITY - 1, box.value() + delta))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        narrow = self.width() < NARROW_BREAKPOINT
        if narrow != self._is_narrow:
            self._is_narrow = narrow
            self._main_layout.setDirection(
                QBoxLayout.Direction.TopToBottom if narrow else QBoxLayout.Direction.LeftToRight
            )
            if narrow:
                self._side.setMinimumWidth(0)
                self._side.setMaximumWidth(16777215)
            else:
                self._side.setFixedWidth(SIDE_WIDTH)
            self._vline.setVisible(not narrow)
            self._hline.setVisible(narrow)

    @staticmethod
    def _number(maximum, width=INPUT_WIDTH):
        box = QSpinBox()
        box.setRange(0, maximum)
        box.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        box.setAlignment(Qt.AlignmentFlag.AlignRight)
        box.setFixedWidth(width)
        box.setFont(tnum_font(box.font()))
        # 框里的样式给上下按钮留了 24px, 这里没有按钮
        box.setStyleSheet('QSpinBox { padding-right: 10px; font-size: 15px; font-weight: 600; }')
        require_focus_for_wheel(box)
        return box

    def _build_result(self):
        result = QVBoxLayout()
        result.setSpacing(12)
        pulls = QGridLayout()
        pulls.setHorizontalSpacing(20)
        pulls.setVerticalSpacing(0)
        self.pulls_labels = {}
        for column, (pool, name) in enumerate(POOLS.items()):
            self.pulls_labels[pool] = big_label('', 32)
            pulls.addWidget(Label(f'{name}最多可抽', 'secondary'), 0, column)
            pulls.addWidget(self.pulls_labels[pool], 1, column)
            pulls.setColumnStretch(column, 1)
        pulls.addWidget(Label('星声月相两边共用', 'caption'), 2, 0, 1, 2)
        result.addLayout(pulls)
        result.addWidget(line())
        top = QHBoxLayout()
        top.setSpacing(20)
        chance = QVBoxLayout()
        chance.setSpacing(0)
        self.chance_title = Label('', 'secondary')
        self.chance_label = big_label('', 52, accent=True)
        self.chance_label.setMinimumWidth(190)
        chance.addStretch(1)
        chance.addWidget(self.chance_title)
        chance.addWidget(self.chance_label)
        chance.addStretch(1)
        top.addLayout(chance)
        self.curve = OddsCurve()
        top.addWidget(self.curve, 1)
        result.addLayout(top)
        result.addWidget(line())
        numbers = QHBoxLayout()
        self.cells = {}
        for key, title in (('expected', '总预期'), ('worst', '最多'), ('to_expected', '到预期还差'),
                           ('to_certain', '到必出还差')):
            column = QVBoxLayout()
            column.setSpacing(2)
            value, note = big_label('', 24), Label('', 'caption')
            for widget in (Label(title, 'secondary'), value, note):
                column.addWidget(widget)
            numbers.addLayout(column, 1)
            self.cells[key] = value, note
        result.addLayout(numbers)
        self.steps_box = QWidget()
        steps = QVBoxLayout(self.steps_box)
        steps.setContentsMargins(0, 0, 0, 0)
        steps.setSpacing(8)
        steps.addWidget(line())
        self.steps_label = Label('', 'secondary')
        steps.addWidget(self.steps_label)
        self.steps = StepBars()
        steps.addWidget(self.steps)
        result.addWidget(self.steps_box)
        result.addStretch(1)
        result.addWidget(Label('软保底按社区实测估算', 'caption'))
        return result

    def _on_theme(self):
        tint(self.chance_label)
        self._apply_pity_slider_styles()

    # ---------------- 填数、存 ----------------

    def _restore(self):
        saved = load_inputs()
        self.astrite.setValue(_whole(saved.get('astrite')))
        self.lunite.setValue(_whole(saved.get('lunite')))
        self.first.set_current(str(WEAPON_POOL if saved.get('first') == WEAPON_POOL else CHARACTER_POOL))
        pools = saved.get('pools')
        for pool in POOLS:
            each = pools.get(str(pool)) if isinstance(pools, dict) else None
            if not isinstance(each, dict):
                continue
            self.counts[pool].setValue(_whole(each.get('count')))
            self.tides[pool].setValue(_whole(each.get('tides')))
            edited = each.get('edited')
            if isinstance(edited, list) and len(edited) == 3:
                self.edited[pool] = _whole(edited[0]), pool == WEAPON_POOL or bool(edited[1]), edited[2]

    def _build_payload(self):
        pools = {}
        for pool in POOLS:
            pools[str(pool)] = {'count': self.counts[pool].value(), 'tides': self.tides[pool].value()}
            if pool in self.edited:
                pools[str(pool)]['edited'] = self.edited[pool]
        return {'astrite': self.astrite.value(), 'lunite': self.lunite.value(),
                'first': int(self.first.current_key()), 'pools': pools}

    def _save(self):
        self._pending_state['payload'] = None
        _write_inputs(self._build_payload())

    def _flush_input(self, render=True):
        if self._debounce_timer.isActive():
            self._debounce_timer.stop()
        _flush_pending_state(self._pending_state)
        if render and self._result_dirty:
            self._result_dirty = False
            self._show_result()

    def hideEvent(self, event):
        self._flush_input(render=False)
        super().hideEvent(event)

    def closeEvent(self, event):
        self._flush_input(render=False)
        super().closeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if self._result_dirty:
            self._result_dirty = False
            self._show_result()

    def prefill(self, summary):
        """已垫、大小保底照记录填; 手改过的留着, 直到这个池读到新记录。"""
        self._flush_input(render=False)
        for pool in POOLS:
            stats = summary.pool(pool)
            self.records[pool] = (min(stats.pity, PITY - 1) if stats else 0,
                                  pool == WEAPON_POOL or bool(stats and stats.guaranteed), stats.last if stats else '')
            if pool in self.edited and self.edited[pool][2] != self.records[pool][2]:
                del self.edited[pool]
            pity, sure, _last = self.edited.get(pool, self.records[pool])
            self.pity[pool].blockSignals(True)
            self.pity[pool].setValue(pity)
            self.pity[pool].blockSignals(False)
            self.pity_sliders[pool].blockSignals(True)
            self.pity_sliders[pool].setValue(pity)
            self.pity_sliders[pool].blockSignals(False)
            self.pity_plus10[pool].setEnabled(pity < PITY - 1)
            if pool == CHARACTER_POOL:
                self.sure.blockSignals(True)
                self.sure.set_current('sure' if sure else '')
                self.sure.blockSignals(False)
        self._result_dirty = False
        self._show_result()

    def _pool_state(self, pool):
        return self.pity[pool].value(), pool == WEAPON_POOL or self.sure.current_key() == 'sure'

    def _on_input(self, *_):
        for pool in POOLS:
            state = self._pool_state(pool)
            if state == self.records[pool][:2]:
                self.edited.pop(pool, None)
            else:
                self.edited[pool] = *state, self.records[pool][2]
        self._pending_state['payload'] = self._build_payload()
        self._result_dirty = True
        self._debounce_timer.start()

    def _show_result(self):
        order = sorted(POOLS, key=lambda pool: str(pool) != self.first.current_key())
        wishes = [Wish(self.counts[pool].value(), self.tides[pool].value(), *self._pool_state(pool),
                       always=pool == WEAPON_POOL) for pool in order]
        astrite = self.astrite.value() + self.lunite.value()
        result = forecast(astrite, wishes)
        total, both = sum(wish.count for wish in wishes), all(wish.count for wish in wishes)
        # 星声、月相折的抽数两个池共用, 波纹各用各的
        shared = result.pulls - sum(wish.tides for wish in wishes if wish.count)
        for pool, label in self.pulls_labels.items():
            label.setText(f'{shared + self.tides[pool].value()} 抽')
        self.first.setVisible(both)
        self.first_label.setVisible(both)
        self.steps_box.setVisible(total > 1)
        self.curve.setVisible(total > 0)
        if not total:
            self.chance_title.setText('选想要几个')
            self.chance_label.setText('—')
            for value, note in self.cells.values():
                value.setText('—')
                note.setText('')
            return
        self.chance_title.setText(f'{"全部出齐" if total > 1 else "出限定"}概率')
        self.chance_label.setText(percent(result.chance))
        self.curve.set_result(result, shared)
        self.steps_label.setText(f'出到第几个的概率{f" · 先{POOLS[order[0]]}后{POOLS[order[1]]}" if both else ""}')
        self.steps.set_groups(zip(order, result.steps))
        texts = {'expected': (f'{result.expected:.1f} 抽', f'约 {result.expected_astrite} 星声'),
                 'worst': (f'{result.worst} 抽', f'{(len(result.curve) - 1) * PULL_COST} 星声')}
        for key in ('to_expected', 'to_certain'):
            pulls, stars = getattr(result, key)
            texts[key] = (f'{pulls} 抽', f'{stars} 星声') if pulls else ('够了', '')
        for key, (text, note_text) in texts.items():
            value, note = self.cells[key]
            value.setText(text)
            note.setText(note_text)
