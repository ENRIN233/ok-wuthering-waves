"""「抽卡记录」的「补录」弹窗: 官方只留 6 个月, 更早的五星在这里手动加、改、删。

只能补在这个池第一条读取记录那天之前, 免得同一段算两遍; 点「保存」才存。
"""
from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (QAbstractSpinBox, QCompleter, QDateEdit, QFrame, QGridLayout, QHBoxLayout,
                               QScrollArea, QSizePolicy, QSpinBox, QVBoxLayout, QWidget)
import shiboken6

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.dialogs import Dialog
from ok.ui.qt.kit.feedback import Pill, show_toast
from ok.ui.qt.kit.inputs import ComboBox, require_focus_for_wheel
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll
from ok.ui.qt.kit.theme import theme
from src.gacha.icons import character_class, character_names, five_star_weapons
from src.gacha.odds import PITY
from src.gacha.records import POOLS, STANDARD_FIVE_STARS, WEAPON_POOLS, ManualStar
from src.gui.GachaForecast import tnum_font

GAME_START = QDate(2024, 5, 22)
DATE_FORMAT = 'yyyy-MM-dd'
WIDTH = 740


class _ElidedLabel(Label):
    """Label that smoothly elides text with an ellipsis when constrained."""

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


def pool_kind(pool):
    return '武器' if pool in (*WEAPON_POOLS, 4) else '角色'


def star_names(account, kind):
    """给人挑的名字: 记录里出过的五星在前, 再是名单里的。"""
    seen = [pull.name for pulls in account.pools.values() for pull in pulls if pull.quality == 5 and pull.kind == kind]
    seen += [star.name for star in account.manual if star.kind == kind]
    if kind == '武器':
        rest = [name for name in sorted(STANDARD_FIVE_STARS) if character_class(name) is None] + five_star_weapons()
    else:
        rest = character_names()
    return list(dict.fromkeys(seen + rest))


class ManualDialog(Dialog):
    def __init__(self, parent, account, pool):
        super().__init__(parent, '补录五星', ok_text='保存', cancel_text='取消', width=WIDTH)
        self.account = account
        self.manual, self.gaps = list(account.manual), dict(account.gaps)
        self.editing = None  # 正在改第几条
        self._completer = None
        self._build_form()
        self.error_label = Label('', 'secondary')
        self.error_label.setProperty('tone', 'danger')
        self.error_label.hide()
        self.body.addWidget(self.error_label)
        self.rows_scroll = QScrollArea()
        self.rows_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.rows_scroll.setWidgetResizable(True)
        self.rows_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.rows_scroll.setMaximumHeight(260)
        self.rows_host = QWidget()
        self.rows = QVBoxLayout(self.rows_host)
        self.rows.setContentsMargins(0, 0, 4, 0)
        self.rows.setSpacing(4)
        self.rows_scroll.setWidget(self.rows_host)
        install_smooth_scroll(self.rows_scroll)
        self.body.addWidget(self.rows_scroll)
        self.pool_box.setCurrentIndex(self.pool_box.findData(pool))
        self._on_pool()
        self.pool_box.currentIndexChanged.connect(self._on_pool)
        self.gap_box.valueChanged.connect(self._on_gap)
        theme.changed.connect(self._on_theme)
        self._show_rows()

    def _build_form(self):
        self.pool_box = ComboBox()
        for pool, name in POOLS.items():
            self.pool_box.addItem(name, pool)
        self.name_box = ComboBox()
        self.name_box.setEditable(True)
        self.name_box.setInsertPolicy(ComboBox.InsertPolicy.NoInsert)
        self.name_box.lineEdit().setStyleSheet(
            'QLineEdit { border: 0; background: transparent; min-height: 0; padding: 0; }')
        self.name_box.lineEdit().setPlaceholderText('选或输入')
        self.cost_box = self._spin(1, PITY)
        self.date_box = QDateEdit()
        self.date_box.setDisplayFormat(DATE_FORMAT)
        self.date_box.setCalendarPopup(True)
        self.date_box.setMinimumDate(GAME_START)
        self.date_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.date_box.setFont(tnum_font(self.date_box.font()))
        require_focus_for_wheel(self.date_box)
        self.add_star_button = Button('添加', icon='plus')
        self.add_star_button.clicked.connect(self._add)
        self.cancel_edit_button = Button('取消编辑', variant='subtle')
        self.cancel_edit_button.clicked.connect(self._cancel_edit)
        self.cancel_edit_button.hide()
        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(6)
        actions.addWidget(self.add_star_button)
        actions.addWidget(self.cancel_edit_button)
        form = QGridLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(4)
        for column, (title, box, stretch) in enumerate((
                ('卡池', self.pool_box, 3), ('名字', self.name_box, 4), ('花了几抽', self.cost_box, 2),
                ('日期', self.date_box, 3))):
            form.addWidget(Label(title, 'caption'), 0, column)
            form.addWidget(box, 1, column)
            form.setColumnStretch(column, stretch)
        form.addLayout(actions, 1, 4)
        self.body.addLayout(form)

        self.gap_row = QWidget()
        gap = QHBoxLayout(self.gap_row)
        gap.setContentsMargins(0, 0, 0, 0)
        self.gap_label = Label('', 'secondary')
        self.gap_box = self._spin(0, PITY)
        self.gap_box.setFixedWidth(72)
        gap.addWidget(self.gap_label)
        gap.addWidget(self.gap_box)
        gap.addWidget(Label('抽', 'secondary'))
        gap.addStretch(1)
        self.body.addWidget(self.gap_row)

    @staticmethod
    def _spin(low, high):
        box = QSpinBox()
        box.setRange(low, high)
        box.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box.setFont(tnum_font(box.font()))
        require_focus_for_wheel(box)
        return box

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._add()  # 接着录下一条, 不关
        else:
            super().keyPressEvent(event)

    def _style_completer(self):
        if self._completer is None or not shiboken6.isValid(self._completer):
            return
        popup = self._completer.popup()
        if popup is None or not shiboken6.isValid(popup):
            return
        elevated = theme.color('elevated').name()
        text = theme.color('text').name()
        border = theme.color('border_strong').name()
        accent = theme.accent().name()
        popup.setStyleSheet(
            f'QAbstractItemView {{ background: {elevated}; color: {text}; '
            f'border: 1px solid {border}; border-radius: 8px; padding: 4px; outline: 0; '
            f'selection-background-color: {accent}; selection-color: #FFFFFF; }}'
        )

    def _on_theme(self):
        if not shiboken6.isValid(self):
            return
        self._style_completer()
        self._show_rows()

    def _on_pool(self, *_):
        pool = self.pool_box.currentData()
        text = self.name_box.currentText()
        self.name_box.clear()
        self.name_box.addItems(star_names(self.account, pool_kind(pool)))
        self.name_box.setCurrentIndex(self.name_box.findText(text) if text else -1)
        completer = QCompleter(self.name_box.model(), self.name_box)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self._completer = completer
        self._style_completer()
        self.name_box.setCompleter(completer)
        first = self.account.first_read(pool)
        last_day = QDate.fromString(first[:10], DATE_FORMAT).addDays(-1) if first else QDate.currentDate()
        self.date_box.setMaximumDate(last_day)
        self.date_box.setDate(last_day)
        self.gap_row.setVisible(bool(first))
        self.gap_label.setText(f'上一个五星之后, 到 {first[:10]} 开始有读取记录, 中间还垫了')
        self.gap_box.blockSignals(True)
        self.gap_box.setMaximum(self.account.gap_limit(pool))
        self.gap_box.setValue(self.account._replace(gaps=self.gaps).gap(pool))
        self.gap_box.blockSignals(False)

    def _on_gap(self, pulls):
        pool = self.pool_box.currentData()
        self.gaps.pop(pool, None)
        if pulls:
            self.gaps[pool] = pulls, self.account.first_read(pool)

    def _add(self):
        """加一条, 或者存正在改的那条。"""
        name = self.name_box.currentText().strip()
        if not name or len(name) > 40:
            self.error_label.setText('先填名字' if not name else '名字太长')
            self.error_label.show()
            self.name_box.lineEdit().setFocus()
            return False
        self.error_label.hide()
        pool = self.pool_box.currentData()
        star = ManualStar(pool, self.date_box.date().toString(DATE_FORMAT), name, pool_kind(pool), self.cost_box.value())
        if self.editing is None:
            self.manual.append(star)
        else:
            self.manual[self.editing] = star
        self.manual.sort(key=lambda each: each.date)
        self._stop_editing()
        self._show_rows()
        self.name_box.lineEdit().setFocus()
        return True

    def validate(self):
        # 填了名字没点「添加」就保存的, 也算数
        return self._add() if self.name_box.currentText().strip() else self.editing is None or self._add()

    def _stop_editing(self):
        self.editing = None
        self.add_star_button.setText('添加')
        self.cancel_edit_button.hide()
        self.name_box.setCurrentIndex(-1)
        self.name_box.clearEditText()
        self.cost_box.setValue(1)

    def _cancel_edit(self):
        self._stop_editing()
        self.error_label.hide()
        self._show_rows()
        self.name_box.lineEdit().setFocus()

    def _edit(self, index):
        star = self.manual[index]
        self.pool_box.setCurrentIndex(self.pool_box.findData(star.pool))
        self.name_box.setCurrentText(star.name)
        self.cost_box.setValue(star.cost)
        self.date_box.setDate(QDate.fromString(star.date, DATE_FORMAT))
        self.editing = index
        self.add_star_button.setText('改好')
        self.cancel_edit_button.show()
        self.error_label.hide()
        self._show_rows()
        self.name_box.lineEdit().setFocus()

    def _delete(self, index):
        removed = self.manual.pop(index)
        editing_item = None
        if self.editing is not None:
            if self.editing == index:
                self._stop_editing()
            else:
                if index < self.editing:
                    self.editing -= 1
                editing_item = self.manual[self.editing]
        self._show_rows()
        restored = {'done': False}

        def undo():
            if restored['done'] or not shiboken6.isValid(self):
                return
            restored['done'] = True
            current_edit = self.manual[self.editing] if self.editing is not None and 0 <= self.editing < len(self.manual) else editing_item
            self.manual.append(removed)
            self.manual.sort(key=lambda each: each.date)
            if self.editing is not None and current_edit in self.manual:
                self.editing = self.manual.index(current_edit)
            self._show_rows()

        show_toast(self.window(), f'已删除 {removed.name}（{removed.date}）', tone='neutral', duration=6000,
                   action=('撤销', undo))

    def _show_rows(self):
        while self.rows.count():
            row = self.rows.takeAt(0).widget()
            if row is not None:
                row.hide()
                row.setParent(None)
                row.deleteLater()
        if not self.manual:
            empty = Label('还没有补录记录，在上方填写后按回车即可添加', 'caption', word_wrap=True)
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setMinimumHeight(72)
            self.rows.addWidget(empty)
            return
        accent = theme.accent()
        tint = f'rgba({accent.red()}, {accent.green()}, {accent.blue()}, {34 if theme.is_dark() else 22})'
        border = f'rgba({accent.red()}, {accent.green()}, {accent.blue()}, 120)'
        for index in reversed(range(len(self.manual))):
            star = self.manual[index]
            is_editing = index == self.editing
            row = QFrame()
            row.setObjectName('manualRow')
            if is_editing:
                row.setStyleSheet(
                    f'QFrame#manualRow {{ background: {tint}; border: 1px solid {border}; border-radius: 8px; }}'
                )
            else:
                row.setStyleSheet('QFrame#manualRow { background: transparent; border: 1px solid transparent; border-radius: 8px; }')
            layout = QHBoxLayout(row)
            layout.setContentsMargins(8, 4, 6, 4)
            layout.setSpacing(8)
            date_label = Label(star.date, 'secondary', tabular=True)
            date_label.setFixedWidth(84)
            layout.addWidget(date_label)
            pool_label = _ElidedLabel(POOLS.get(star.pool, str(star.pool)), 'secondary')
            pool_label.setFixedWidth(86)
            layout.addWidget(pool_label)
            name_label = _ElidedLabel(star.name, 'strong')
            name_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            name_label.setMinimumWidth(90)
            name_label.setMaximumWidth(180)
            layout.addWidget(name_label, 1)
            cost_label = Label(f'{star.cost} 抽', 'body', tabular=True)
            cost_label.setFixedWidth(50)
            cost_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            layout.addWidget(cost_label)
            if is_editing:
                layout.addWidget(Pill('编辑中', 'accent'))
            elif not self.account.counts(star):
                dup_label = _ElidedLabel('已有记录, 不计', 'caption')
                dup_label.setMaximumWidth(110)
                dup_label.setToolTip('读取记录里已有这段, 不计入统计')
                layout.addWidget(dup_label)
            layout.addStretch(1)
            for title, action in (('修改', self._edit), ('删除', self._delete)):
                button = Button(title, variant='subtle', size='small')
                button.clicked.connect(lambda _checked=False, act=action, at=index: act(at))
                layout.addWidget(button)
            self.rows.addWidget(row)
