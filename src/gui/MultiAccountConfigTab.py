import time
from copy import deepcopy
from datetime import datetime

from PySide6.QtCore import QSize, QTimer, Qt
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QSizePolicy, QStyleOptionViewItem,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ok import Icon, og
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card, SettingRow
from ok.ui.qt.kit.feedback import Pill, show_toast
from ok.ui.qt.kit.icons import icon
from ok.ui.qt.kit.inputs import ComboBox
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import CollapsiblePane, RotatingChevron
from ok.ui.qt.kit.spring import SPRING_FLUID, Spring, should_skip_motion
from ok.ui.qt.kit.switch import Switch
from ok.ui.qt.kit.table import Table
from ok.ui.qt.kit.theme import MONO_FONT_FAMILY, theme
from ok.ui.qt.shell.run_bar import format_elapsed
from ok.ui.qt.tasks.config_form import ConfigForm
from src.gui.TargetEditor import account_types
from ok.ui.qt.widget.CustomTab import CustomTab
from ok.ui.qt.widget.UpdateConfigWidgetItem import value_to_string
from src.task.MultiAccountConfigTask import MultiAccountConfigTask
from src.task.account.MultiAccountConfigStore import (
    MultiAccountConfigStore, collect_available_tasks, display_account, task_reference,
)
from src.task.account.RuntimeTaskConfig import effective_config


class AccountStatusTable(Table):
    """Show complete wrapped rows; let the page own vertical scrolling."""

    def __init__(self):
        super().__init__()
        self.verticalHeader().hide()
        self.setWordWrap(True)
        self.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.setAlternatingRowColors(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.size_timer = QTimer(self)
        self.size_timer.setSingleShot(True)
        self.size_timer.timeout.connect(self.fit_contents)

    def schedule_fit(self):
        self.size_timer.start(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self.schedule_fit()

    def fit_contents(self):
        width = self.viewport().width()
        if width <= 0:
            return
        self.setColumnWidth(0, int(width * 0.3))
        self.setColumnWidth(1, width - self.columnWidth(0))
        for row in range(self.rowCount()):
            row_height = max(36, self.verticalHeader().defaultSectionSize())
            for column in range(self.columnCount()):
                item = self.item(row, column)
                if item is None:
                    continue
                option = QStyleOptionViewItem()
                self.itemDelegate().initStyleOption(option, self.indexFromItem(item))
                bounds = QFontMetrics(option.font).boundingRect(
                    0, 0, max(1, self.columnWidth(column) - 24), 100000,
                    Qt.TextFlag.TextWordWrap, item.text())
                row_height = max(row_height, bounds.height() + 20)
            self.setRowHeight(row, row_height)
        height = self.horizontalHeader().height() + self.verticalHeader().length() + 2 * self.frameWidth()
        self.setFixedHeight(height)
        self.updateGeometry()


class AccountConfigContent(ConfigForm):
    """Use the task page's editors and sub-config visibility rules."""

    def __init__(self, task, config, owner):
        self.owner = owner
        super().__init__(task, config, task.default_config,
                         task.config_description, account_types(task.config_type, config), owner)

    def _adjust_config_content_size(self):
        super()._adjust_config_content_size()
        self.updateGeometry()
        self.owner.schedule_resize()


class _CardHeader(QWidget):
    """Clickable header bar that toggles card expansion when empty space or labels are clicked."""

    def __init__(self, on_toggle, parent=None):
        super().__init__(parent)
        self._on_toggle = on_toggle
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self._on_toggle()
        super().mouseReleaseEvent(event)


class AccountTaskCard(Card):
    def __init__(self, account, tasks, remove, move=None, parent=None):
        super().__init__(parent)
        self.expanded = False
        self._remove_cb = remove
        self._move_cb = move

        self.header = _CardHeader(lambda: self.set_expanded(not self.expanded), self)
        self.header_layout = QHBoxLayout(self.header)
        self.header_layout.setContentsMargins(16, 12, 12, 12)
        self.header_layout.setSpacing(12)

        self.order_badge = Label("#1", "chip", self.header)
        self.order_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.order_badge.setMinimumWidth(34)
        self.order_badge.setStyleSheet(f"font-family: {MONO_FONT_FAMILY};")
        self.header_layout.addWidget(self.order_badge)

        self.title_label = Label('新账号', "strong", self.header)
        self.description_label = Label('无', "secondary", self.header)
        labels = QVBoxLayout()
        labels.setContentsMargins(0, 0, 0, 0)
        labels.setSpacing(2)
        labels.addWidget(self.title_label)
        labels.addWidget(self.description_label)
        self.header_layout.addLayout(labels, 1)

        self.result_label = Pill('未运行', 'neutral', self.header)
        self.header_layout.addWidget(self.result_label)

        self.enabled_switch = Switch(parent=self.header)
        self.enabled_switch.setToolTip('启用 / 停用')
        self.enabled_switch.setChecked(account.get('enabled', True))
        self.header_layout.addWidget(self.enabled_switch)

        self.expand_button = Button(variant="subtle", size="small", parent=self.header)
        self.expand_button.setFixedSize(30, 30)
        self.expand_chevron = RotatingChevron(expanded=False, parent=self.expand_button)
        eb_layout = self.expand_button.layout()
        if eb_layout is not None:
            eb_layout.insertWidget(1, self.expand_chevron, 0, Qt.AlignmentFlag.AlignCenter)
        self.expand_button.setToolTip('展开 / 收起账号配置')
        self.expand_button.clicked.connect(lambda: self.set_expanded(not self.expanded))
        self.header_layout.addWidget(self.expand_button)

        self.details = QWidget(self)
        details_outer = QVBoxLayout(self.details)
        details_outer.setContentsMargins(0, 0, 0, 0)
        details_outer.setSpacing(0)

        self._divider = QFrame(self.details)
        self._divider.setFixedHeight(1)
        details_outer.addWidget(self._divider)

        body = QWidget(self.details)
        self.viewLayout = QVBoxLayout(body)
        self.viewLayout.setContentsMargins(16, 12, 16, 14)
        self.viewLayout.setSpacing(10)
        details_outer.addWidget(body)

        self.details_pane = CollapsiblePane(self.details, expanded=False, parent=self)
        self._swap_spring = Spring(0.0, SPRING_FLUID, on_update=self._on_swap_offset, owner=self)
        self._swap_base_y = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.header)
        layout.addWidget(self.details_pane)

        self.tasks = tasks
        self.reference = deepcopy(account.get('task'))
        self.values = deepcopy(account.get('config', {}))
        self.content = None
        self.drafts = {}
        self.resize_timer = QTimer(self)
        self.resize_timer.setSingleShot(True)
        self.resize_timer.timeout.connect(self.resize_content)

        self.account_edit = QLineEdit()
        self.account_edit.setPlaceholderText('去掉所有 *，例如 1231234 或 Ab12@outlook.com')
        self.account_edit.setMinimumWidth(280)
        self.account_edit.setText(account.get('account_key', ''))
        row = SettingRow('账号标识', control_width=340)
        row.set_control(self.account_edit)
        self.viewLayout.addWidget(row)

        self.task_combo = ComboBox()
        self.task_combo.setMinimumWidth(280)
        self.task_combo.addItem('无', userData=None)
        selected_index = 0
        for task in tasks:
            reference = task_reference(task)
            self.task_combo.addItem(og.app.tr(task.name), userData=reference)
            if reference == self.reference:
                selected_index = self.task_combo.count() - 1
        if self.reference is not None and selected_index == 0:
            self.task_combo.setPlaceholderText(f"任务不可用：{self.reference['class']}，请重新选择")
            selected_index = -1
        self.task_combo.setCurrentIndex(selected_index)
        row = SettingRow('执行任务', '选择一次性任务；“无”仅测试切号。', control_width=340)
        row.set_control(self.task_combo)
        self.viewLayout.addWidget(row)

        self.config_container = QWidget()
        self.config_layout = QVBoxLayout(self.config_container)
        self.config_layout.setContentsMargins(0, 0, 0, 0)
        self.viewLayout.addWidget(self.config_container)

        footer = QHBoxLayout()
        footer.setSpacing(6)
        self.move_up_button = Button('上移', icon="chevron-up", variant="subtle", size="small", parent=self.details)
        self.move_down_button = Button('下移', icon="chevron-down", variant="subtle", size="small", parent=self.details)
        self.move_up_button.clicked.connect(lambda: self._move_cb and self._move_cb(self, -1))
        self.move_down_button.clicked.connect(lambda: self._move_cb and self._move_cb(self, 1))
        self.delete_button = Button('删除账号', icon="trash", variant="danger", size="small", parent=self.details)
        self.delete_button.clicked.connect(lambda: self._remove_cb(self))
        footer.addWidget(self.move_up_button)
        footer.addWidget(self.move_down_button)
        footer.addStretch(1)
        footer.addWidget(self.delete_button)
        self.viewLayout.addLayout(footer)

        self.account_edit.textChanged.connect(self.update_header)
        self.task_combo.currentIndexChanged.connect(self.task_changed)
        theme.changed.connect(self._sync_divider)
        self._sync_divider()
        self.render_config()
        self.update_header()

    def _sync_divider(self):
        self._divider.setStyleSheet(f"background: {theme.color('separator').name()};")

    def set_order(self, index: int, total: int):
        self.order_badge.setText(f"#{index + 1}")
        self.move_up_button.setEnabled(index > 0)
        self.move_down_button.setEnabled(index + 1 < total)

    def selected_task(self):
        return next((task for task in self.tasks if task_reference(task) == self.reference), None)

    def render_config(self):
        if self.content is not None:
            self.config_layout.removeWidget(self.content)
            self.content.hide()
            self.content.deleteLater()
            self.content = None
        task = self.selected_task()
        if task is not None:
            self.values = effective_config(task, self.values)
            self.content = AccountConfigContent(task, self.values, self)
            self.config_layout.addWidget(self.content)
        self.schedule_resize()

    def schedule_resize(self):
        self.resize_timer.start(0)

    def _on_swap_offset(self, dy: float) -> None:
        if self._swap_base_y is not None and self.parentWidget() is not None:
            self.move(self.x(), round(self._swap_base_y + dy))

    def animate_from_y(self, old_y: int) -> None:
        new_y = self.y()
        delta = old_y - new_y
        if abs(delta) <= 2 or should_skip_motion(self):
            self._swap_spring.stop()
            self._swap_base_y = None
            return
        self._swap_base_y = new_y
        self._swap_spring.snap(float(delta), notify=False)
        self._on_swap_offset(float(delta))
        self._swap_spring.set_target(0.0)

    def set_expanded(self, expanded, *, animate: bool = True):
        self.expanded = bool(expanded)
        self.expand_chevron.set_expanded(self.expanded, animate=animate)
        self.details_pane.set_expanded(self.expanded, animate=animate and self.isVisible())
        self.resize_content()

    def resize_content(self):
        self.viewLayout.invalidate()
        self.viewLayout.activate()
        self.layout().invalidate()
        self.layout().activate()
        self.updateGeometry()

    def update_result(self, result):
        if not result:
            self.result_label.setText('未运行')
            self.result_label.set_tone('neutral')
            self.result_label.setToolTip('该账号尚无运行记录')
            return
        status = result.get('status')
        stamp = result.get('finished_at', '')
        short_stamp = '时间未知'
        try:
            dt = datetime.fromisoformat(stamp).astimezone()
            stamp = dt.strftime('%Y-%m-%d %H:%M:%S')
            short_stamp = dt.strftime('%m-%d %H:%M')
        except (TypeError, ValueError):
            stamp = '时间未知'
        tone_map = {'success': 'success', 'failed': 'danger', 'cancelled': 'warning'}
        label_map = {'success': '成功', 'failed': '失败', 'cancelled': '已停止'}
        label = label_map.get(status, '未知')
        tone = tone_map.get(status, 'neutral')
        self.result_label.setText(f'{label} · {short_stamp}')
        self.result_label.set_tone(tone)
        self.result_label.setToolTip(f'上次运行：{label}\n结束时间：{stamp}\n{result.get("message", "")}')

    def task_changed(self, index):
        # Retain unsaved edits when switching away and back within this card.
        # Qt's QVariant conversion can change dictionary insertion order.
        self.drafts[self.reference_key()] = deepcopy(dict(self.values))
        self.reference = self.task_combo.itemData(index)
        self.values = self.drafts.get(self.reference_key(), {})
        self.render_config()
        self.update_header()

    def reference_key(self):
        return (self.reference['module'], self.reference['class']) if self.reference else None

    def update_header(self, *_):
        self.title_label.setText(display_account(self.account_edit.text()) or '新账号')
        self.description_label.setText(self.task_combo.currentText() or '任务不可用，请重新选择')

    def snapshot(self):
        return {'account_key': self.account_edit.text(), 'task': deepcopy(self.reference),
                'enabled': self.enabled_switch.isChecked(),
                'config': deepcopy(dict(self.values)) if self.reference else {}}


class MultiAccountConfigTab(CustomTab):
    def __init__(self, execution_owner=None, embedded: bool = False):
        super().__init__()
        self.cards = []
        self.loaded = False
        self.store = None
        self.runner = execution_owner
        self.embedded = embedded
        self.dismissed_run = None
        self.info_run = None
        self.elapsed_text = ''
        self.results_signature = None
        self.run_results = {}
        self._last_info_sig = None
        self._status_card_was_visible = False

        if embedded:
            self.vBoxLayout.setContentsMargins(4, 4, 4, 8)
            self.vBoxLayout.setSpacing(12)
        else:
            self.vBoxLayout.setSpacing(16)

        # ---------- 1. 顶部驾驶舱卡（弹窗嵌入模式下隐藏，避免与 Dialog 标题重复） ----------
        self.start_button = Button('开始执行', icon="play", variant="primary")
        self.stop_button = Button('停止执行', icon="stop")
        self.start_button.clicked.connect(self.start_clicked)
        self.stop_button.clicked.connect(self.stop_clicked)

        self.hero_card = Card(self.view)
        hero_layout = QHBoxLayout(self.hero_card)
        hero_layout.setContentsMargins(20, 16, 20, 16)
        hero_layout.setSpacing(16)
        title_col = QVBoxLayout()
        title_col.setSpacing(4)
        title_col.addWidget(Label('多账号配置', 'title', self.hero_card))
        title_col.addWidget(Label('按卡片顺序依次执行。配置独立保存，任务失败时自动停止后续账号。',
                                  'secondary', self.hero_card, word_wrap=True))
        hero_layout.addLayout(title_col, 1)
        hero_layout.addWidget(self.start_button, 0, Qt.AlignmentFlag.AlignVCenter)
        hero_layout.addWidget(self.stop_button, 0, Qt.AlignmentFlag.AlignVCenter)
        if embedded:
            self.hero_card.hide()
        self.add_widget(self.hero_card)

        # ---------- 2. 匹配规则紧凑提示条 ----------
        hint_card = Card(self.view, look="inset")
        hint_layout = QHBoxLayout(hint_card)
        hint_layout.setContentsMargins(14, 10, 14, 10)
        hint_layout.setSpacing(10)
        self._hint_icon = QLabel(hint_card)
        self._hint_icon.setFixedSize(16, 16)
        hint_layout.addWidget(self._hint_icon, 0, Qt.AlignmentFlag.AlignTop)
        self.account_hint = Label(
            '账号标识去掉全部 * 后完整匹配（区分大小写）：例如 Ab****12@outlook.com 填 Ab12@outlook.com，159****1234 填 1591234。',
            'secondary', hint_card, word_wrap=True,
        )
        hint_layout.addWidget(self.account_hint, 1)
        self.add_widget(hint_card)

        self._refresh_hint_icon()
        theme.changed.connect(self._refresh_hint_icon)

        # ---------- 3. 运行状态/日志卡 ----------
        self.status_table = AccountStatusTable()
        self.status_table.setColumnCount(2)
        self.status_table.setHorizontalHeaderLabels([self.tr('Info'), self.tr('Value')])
        self.status_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.status_card = self.add_card('运行状态 / 日志', self.status_table)
        self.close_info_button = Button(icon="x", variant="subtle", size="small", parent=self.status_card)
        self.close_info_button.setFixedSize(28, 28)
        self.close_info_button.setToolTip(self.tr('Close'))
        self.close_info_button.clicked.connect(self.close_task_info)
        self.status_card.add_top_widget(self.close_info_button)
        self.status_card.hide()

        # ---------- 4. 账号卡片列表 + 底部动作栏 ----------
        self.accounts_widget = QWidget()
        self.accounts_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.accounts_layout = QVBoxLayout(self.accounts_widget)
        self.accounts_layout.setContentsMargins(0, 0, 0, 0)
        self.accounts_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.accounts_layout.setSpacing(10)
        self.add_widget(self.accounts_widget)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.add_button = Button('新增账号', icon="plus")
        self.save_button = Button('保存配置', icon="check", variant="primary")
        self.add_button.clicked.connect(lambda: self.add_account())
        self.save_button.clicked.connect(lambda: self.save_accounts())
        footer.addWidget(self.add_button)
        footer.addStretch(1)
        if not embedded:
            footer.addWidget(self.save_button)
        else:
            # 弹窗底栏已有「保存并关闭」，避免弹窗内出现双保存按钮。
            self.save_button.hide()
        self.addLayout(footer)
        self.vBoxLayout.addStretch(1)

        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self.refresh_status)
        self.refresh_status()

    def _refresh_hint_icon(self):
        self._hint_icon.setPixmap(icon("info", "text_tertiary").pixmap(QSize(16, 16), self.devicePixelRatioF()))

    @property
    def name(self):
        return '多账号配置'

    @property
    def icon(self):
        return Icon.PEOPLE

    def showEvent(self, event):
        super().showEvent(event)
        # MainWindow injects executor only after CustomTab construction.
        if not self.loaded and self.executor is not None:
            self.store = MultiAccountConfigStore(self.executor.config_folder)
            if self.runner is None:
                self.runner = self.executor.get_task_by_class(MultiAccountConfigTask)
            try:
                accounts = self.store.load()
            except (OSError, ValueError) as error:
                self.show_error(error)
            else:
                for account in accounts:
                    self.add_account(account)
                self.loaded = True
        self.refresh_status()
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def _sync_card_orders(self):
        total = len(self.cards)
        for index, card in enumerate(self.cards):
            card.set_order(index, total)

    def add_account(self, account=None):
        account = account or {'account_key': '', 'task': None, 'config': {}}
        card = AccountTaskCard(account, collect_available_tasks(self.executor),
                               self.remove_account, move=self.move_account)
        card.account_edit.textChanged.connect(lambda: self.update_card_result(card))
        self.cards.append(card)
        self.update_card_result(card)
        self.accounts_layout.addWidget(card)
        self._sync_card_orders()
        if not account['account_key']:
            card.set_expanded(True)

    def move_account(self, card, delta: int):
        if card not in self.cards:
            return
        index = self.cards.index(card)
        target = index + delta
        if not (0 <= target < len(self.cards)):
            return
        other = self.cards[target]
        old_y_card = card.y()
        old_y_other = other.y()
        self.cards[index], self.cards[target] = self.cards[target], self.cards[index]
        self.accounts_layout.removeWidget(card)
        self.accounts_layout.insertWidget(target, card)
        self._sync_card_orders()
        self.accounts_layout.activate()
        card.animate_from_y(old_y_card)
        other.animate_from_y(old_y_other)

    def remove_account(self, card):
        if card not in self.cards:
            return
        name = ''
        if hasattr(card, 'title_label'):
            name = card.title_label.text()
        title = self.tr('Delete account')
        msg = self.tr('Remove this account configuration?') if not name else self.tr('Remove account "{name}"?').format(name=name)
        from ok.ui.qt.kit.dialogs import confirm
        if not confirm(self.window(), title, msg, ok_text=self.tr('Delete'), danger=True):
            return
        self.cards.remove(card)
        self.accounts_layout.removeWidget(card)
        card.hide()
        card.setParent(None)
        card.deleteLater()
        self._sync_card_orders()

    def show_error(self, error):
        show_toast(self, str(error), title=self.tr('Multi-account configuration'), tone='danger', duration=6000)

    def save_accounts(self, notify=True):
        if not self.loaded or (self.runner and self.runner.enabled):
            return False
        try:
            self.store.save([card.snapshot() for card in self.cards], self.executor)
        except (OSError, ValueError, TypeError) as error:
            self.show_error(error)
            return False
        if notify:
            show_toast(self, self.tr('Configuration saved'), title=self.tr('Multi-account configuration'), tone='success', duration=2000)
        return True

    def start_clicked(self):
        if not self.runner or self.runner.enabled:
            return
        if not any(card.enabled_switch.isChecked() for card in self.cards):
            self.show_error('请先新增并启用至少一个账号。')
            return
        if self.save_accounts(notify=False):
            og.app.start_controller.start(self.runner)
            self.refresh_status()

    def stop_clicked(self):
        if self.runner and self.runner.enabled:
            self.runner.disable()
            self.runner.unpause()

    def refresh_status(self):
        self.refresh_results()
        busy = bool(self.runner and self.runner.enabled)
        target_interval = 1000 if busy else 2000
        if self.timer.interval() != target_interval:
            self.timer.setInterval(target_interval)
        ready = self.loaded and self.runner is not None
        self.start_button.setEnabled(ready and not busy)
        self.stop_button.setEnabled(busy)
        self.stop_button.set_variant("danger" if busy else "secondary")
        for widget in (self.accounts_widget, self.add_button, self.save_button):
            widget.setEnabled(ready and not busy)
        start_time = self.runner.start_time if self.runner else 0
        if not start_time or self.dismissed_run == start_time:
            self.status_card.hide()
            self._status_card_was_visible = False
            return
        if self.info_run != start_time:
            self.info_run = start_time
            self.elapsed_text = format_elapsed(time.time() - start_time)
        if busy:
            self.elapsed_text = format_elapsed(time.time() - start_time)
        status = self.tr('Running') if busy else self.tr('Completed')
        title_text = f'{status}: {self.tr(self.runner.name)} {self.tr("Time Elapsed")}: {self.elapsed_text}'
        if self.status_card.titleLabel.text() != title_text:
            self.status_card.titleLabel.setText(title_text)
        just_shown = not self._status_card_was_visible
        self.status_card.show()
        self._status_card_was_visible = True
        info = dict(self.runner.info) if self.runner else {}
        info_sig = tuple((key, value_to_string(value)) for key, value in info.items())
        if just_shown or info_sig != self._last_info_sig:
            self._last_info_sig = info_sig
            self.status_table.setRowCount(len(info_sig))
            for row, (key, text) in enumerate(info_sig):
                if self.status_table.item(row, 0) is None:
                    self.status_table.setItem(row, 0, QTableWidgetItem())
                    self.status_table.setItem(row, 1, QTableWidgetItem())
                self.status_table.item(row, 0).setText(og.app.tr(key))
                # gettext uses the empty msgid for catalog metadata, not an empty label.
                self.status_table.item(row, 1).setText(og.app.tr(text) if text else '')
            self.status_table.schedule_fit()

    def close_task_info(self):
        self.dismissed_run = self.info_run
        self._status_card_was_visible = False
        self.status_card.hide()

    def update_card_result(self, card):
        card.update_result(self.run_results.get(card.account_edit.text()))

    def refresh_results(self):
        if self.store is None:
            return
        signature = None
        try:
            signature = self.store.results_path.stat().st_mtime_ns if self.store.results_path.exists() else 0
            if signature == self.results_signature:
                return
            self.run_results = self.store.load_results()
        except (OSError, ValueError) as error:
            self.show_error(error)
            # Retry when the file changes rather than showing an error every tick.
            self.results_signature = signature
            return
        self.results_signature = signature
        for card in self.cards:
            self.update_card_result(card)
