"""Qt-only controls for the Simplified Chinese F2 catalog."""

from functools import lru_cache

import cv2
import numpy as np

from src.task.guide_targets import (DAILY_PICKER, FARM, LABELS, NAMES, NEST, NIGHT, TACET,
                                    TARGETS, catalog, label)

SHORT_LABELS = {NEST: '聚落', NIGHT: '梦魇', TACET: '无音区'}
PICKER_WIDTH = 322
PICKER_HEIGHT = 40
LIST_ICON_SIZE = 38


def install_ui(task):
    from src.task.DailyTask import ADDITIONAL_TASKS, DailyTask
    from src.task.NightmareNestTask import NightmareNestTask
    from src.task.TacetTask import TacetTask
    from PySide6.QtCore import QPointF, QRectF, QSignalBlocker, QSize, Qt
    from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QImage, QPainter, QPen, QPixmap
    from PySide6.QtWidgets import (
        QAbstractItemView, QFrame, QHBoxLayout, QListWidget, QListWidgetItem,
        QSizePolicy, QStackedWidget, QStyle, QStyledItemDelegate, QVBoxLayout, QWidget,
    )
    from ok.ui.qt.kit.buttons import Button
    from ok.ui.qt.kit.dialogs import Dialog
    from ok.ui.qt.kit.feedback import show_toast
    from ok.ui.qt.kit.inputs import ComboBox
    from ok.ui.qt.kit.labels import Label
    from ok.ui.qt.kit.tabs import TabStrip
    from ok.ui.qt.kit.theme import MONO_FONT_FAMILY, theme
    from ok.ui.qt.tasks.config_editors import ConfigEditor
    from src.gui.TargetEditor import install_editor

    mono_family = MONO_FONT_FAMILY.split(',')[0].strip().strip('"').strip("'")

    @lru_cache(maxsize=128)
    def _icon_pixmap(group, number, size_px: int, dpr_key: int) -> QPixmap:
        bgra = np.ascontiguousarray(catalog(group)[number - 1][0])
        h, w = bgra.shape[:2]
        rgba = np.ascontiguousarray(cv2.cvtColor(bgra, cv2.COLOR_BGRA2RGBA))
        image = QImage(rgba.data, w, h, w * 4, QImage.Format.Format_RGBA8888).copy()
        dpr = max(1, dpr_key) / 100.0
        target_px = max(1, round(size_px * dpr))
        if w != target_px or h != target_px:
            image = image.scaled(
                target_px,
                target_px,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        pixmap = QPixmap.fromImage(image)
        pixmap.setDevicePixelRatio(dpr)
        return pixmap

    @lru_cache(maxsize=64)
    def _icon_cached(group, number, size_px: int, dpr_key: int) -> QIcon:
        return QIcon(_icon_pixmap(group, number, size_px, dpr_key))

    def icon(group, number, *, size: int = LIST_ICON_SIZE, dpr: float = 1.0) -> QIcon:
        dpr_key = max(100, round(max(1.0, float(dpr or 1.0)) * 100))
        return _icon_cached(group, number, int(size), dpr_key)

    class _TargetItemDelegate(QStyledItemDelegate):
        ROW_HEIGHT = 52
        CHECK_SIZE = 18
        ICON_SIZE = LIST_ICON_SIZE

        def __init__(self, group, parent=None):
            super().__init__(parent)
            self._group = group

        def sizeHint(self, option, index) -> QSize:
            return QSize(option.rect.width(), self.ROW_HEIGHT)

        def paint(self, painter: QPainter, option, index) -> None:
            number = index.row() + 1
            checked = index.data(Qt.ItemDataRole.CheckStateRole) == Qt.CheckState.Checked
            hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
            dark = theme.is_dark()

            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

            row_rect = QRectF(option.rect).adjusted(6.0, 2.0, -6.0, -2.0)
            if checked:
                fill = QColor(theme.color('accent'))
                fill.setAlphaF(0.14 if hovered else (0.10 if dark else 0.08))
                border = QColor(theme.color('accent'))
                border.setAlphaF(0.38 if hovered else (0.30 if dark else 0.24))
                painter.setBrush(fill)
                painter.setPen(QPen(border, 1.0))
                painter.drawRoundedRect(row_rect, 8.0, 8.0)
            elif hovered:
                painter.setBrush(theme.color('control_hover'))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(row_rect, 8.0, 8.0)
            elif index.row() % 2 == 1:
                alt = QColor(theme.color('surface_alt'))
                alt.setAlphaF(0.55 if dark else 0.75)
                painter.setBrush(alt)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(row_rect, 8.0, 8.0)

            # Rounded theme-aware checkbox
            check_x = row_rect.left() + 10.0
            check_y = row_rect.center().y() - self.CHECK_SIZE / 2.0
            check_rect = QRectF(check_x, check_y, self.CHECK_SIZE, self.CHECK_SIZE)
            if checked:
                primary = theme.primary_bg()
                painter.setBrush(primary)
                painter.setPen(QPen(primary, 1.0))
                painter.drawRoundedRect(check_rect, 5.0, 5.0)
                pen = QPen(QColor('#FFFFFF'), 2.0, Qt.PenStyle.SolidLine,
                           Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
                painter.setPen(pen)
                cx, cy = check_rect.left(), check_rect.top()
                painter.drawLine(QPointF(cx + 4.5, cy + 9.4), QPointF(cx + 7.8, cy + 12.5))
                painter.drawLine(QPointF(cx + 7.8, cy + 12.5), QPointF(cx + 13.6, cy + 6.0))
            else:
                painter.setBrush(theme.color('control'))
                outline = theme.color('accent' if hovered else 'switch_off')
                painter.setPen(QPen(outline, 1.25))
                painter.drawRoundedRect(check_rect.adjusted(0.5, 0.5, -0.5, -0.5), 5.0, 5.0)

            # 38x38 DPR-scaled icon
            icon_x = check_rect.right() + 10.0
            icon_y = row_rect.center().y() - self.ICON_SIZE / 2.0
            device = painter.device()
            dpr = max(1.0, float(device.devicePixelRatioF() if device is not None else 1.0))
            pix = _icon_pixmap(self._group, number, self.ICON_SIZE, max(100, round(dpr * 100)))
            if not pix.isNull():
                painter.drawPixmap(QRectF(icon_x, icon_y, self.ICON_SIZE, self.ICON_SIZE),
                                   pix, QRectF(pix.rect()))

            # Right-aligned mono index badge
            chip_w, chip_h = 34.0, 22.0
            chip_rect = QRectF(
                row_rect.right() - 10.0 - chip_w,
                row_rect.center().y() - chip_h / 2.0,
                chip_w,
                chip_h,
            )
            if checked:
                chip_fill = QColor(theme.color('accent'))
                chip_fill.setAlphaF(0.18 if dark else 0.12)
                chip_border = QColor(theme.color('accent'))
                chip_border.setAlphaF(0.36 if dark else 0.28)
                chip_text_color = theme.color('accent_text')
            else:
                chip_fill = theme.color('control')
                chip_border = theme.color('border')
                chip_text_color = theme.color('text_tertiary')
            painter.setBrush(chip_fill)
            painter.setPen(QPen(chip_border, 1.0))
            painter.drawRoundedRect(chip_rect, 6.0, 6.0)
            chip_font = QFont(option.font)
            chip_font.setFamily(mono_family)
            chip_font.setPixelSize(11)
            chip_font.setWeight(QFont.Weight.DemiBold)
            painter.setFont(chip_font)
            painter.setPen(chip_text_color)
            painter.drawText(chip_rect, Qt.AlignmentFlag.AlignCenter, f'{number:02d}')

            # Target name
            text_left = icon_x + self.ICON_SIZE + 10.0
            text_right = chip_rect.left() - 10.0
            text_rect = QRectF(text_left, row_rect.top(), max(20.0, text_right - text_left), row_rect.height())
            name_font = QFont(option.font)
            name_font.setWeight(QFont.Weight.DemiBold if checked else QFont.Weight.Normal)
            painter.setFont(name_font)
            painter.setPen(theme.color('text'))
            raw_name = NAMES[self._group][number - 1]
            elided = QFontMetrics(name_font).elidedText(
                raw_name, Qt.TextElideMode.ElideRight, max(1, int(text_rect.width()))
            )
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)
            painter.restore()

    def _align_control_width(editor, control):
        avail = editor._effective_control_width() if hasattr(editor, '_effective_control_width') else PICKER_WIDTH
        want_w = min(PICKER_WIDTH, avail) if editor.isVisible() and editor.width() > 0 else PICKER_WIDTH
        control.setFixedWidth(want_w)
        control.setFixedHeight(PICKER_HEIGHT)

    class TacetPicker(ConfigEditor):
        def __init__(self, form):
            combo = ComboBox()
            combo.setFixedHeight(PICKER_HEIGHT)
            combo.setMaxVisibleItems(9)
            combo.setIconSize(QSize(32, 32))
            combo.view().setIconSize(QSize(34, 34))
            combo.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            dpr = combo.devicePixelRatioF()
            for number in range(1, len(NAMES[TACET]) + 1):
                combo.addItem(icon(TACET, number, size=34, dpr=dpr), label(TACET, number), number)
            super().__init__(form.config_description, form.config, TACET, combo, control_width=PICKER_WIDTH)
            self.title_label.setText('无音区目标')
            self.combo = combo
            _align_control_width(self, self.combo)
            self.update_value()
            combo.currentIndexChanged.connect(self.change)

        def resizeEvent(self, event):
            super().resizeEvent(event)
            _align_control_width(self, self.combo)

        def change(self, index):
            if index >= 0:
                self.update_config(self.combo.itemData(index))

        def update_value(self):
            with QSignalBlocker(self.combo):
                number = self.config.get(self.key)
                self.combo.setPlaceholderText(f'原序号 {number} · 请核对目标')
                self.combo.setCurrentIndex(self.combo.findData(number))

    class Selection(Dialog):
        def __init__(self, editor):
            super().__init__(
                editor,
                editor.title_label.text(),
                '按 F2 原序号选择。未开放的聚落仅本轮跳过，下次会重新检查。',
                ok_text='保存选择',
                cancel_text='取消',
                width=500,
            )
            self.lists = {}
            self.pages = {}
            self.selected = {g: list(v) for g, v in editor.selected().items()}

            self.tabs = TabStrip('pill', self.panel)
            self.stack = QStackedWidget(self.panel)
            self.body.addWidget(self.tabs, 0, Qt.AlignmentFlag.AlignLeft)
            self.body.addWidget(self.stack, 1)

            for group, chosen in self.selected.items():
                total = len(NAMES[group])
                self.tabs.add_tab(group, LABELS[group], count=f'{len(chosen)}/{total}')

                page = QWidget(self.stack)
                layout = QVBoxLayout(page)
                layout.setContentsMargins(0, 2, 0, 0)
                layout.setSpacing(8)

                actions = QHBoxLayout()
                actions.setContentsMargins(0, 0, 0, 0)
                actions.setSpacing(6)
                counter = Label('', 'secondary', page, tabular=True)
                actions.addWidget(counter, 1)
                for title, checked in (('全选', True), ('清空', False)):
                    button = Button(title, size='small', parent=page)
                    button.clicked.connect(lambda _checked=False, g=group, c=checked: self.toggle_all(g, c))
                    actions.addWidget(button)
                layout.addLayout(actions)

                listing = QListWidget(page)
                listing.setObjectName('guideTargetList')
                listing.setFrameShape(QFrame.Shape.StyledPanel)
                listing.setUniformItemSizes(True)
                listing.setMouseTracking(True)
                listing.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover, True)
                listing.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
                listing.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                listing.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
                listing.setAlternatingRowColors(False)
                listing.setSpacing(1)
                listing.setFixedHeight(340)
                listing.setCursor(Qt.CursorShape.PointingHandCursor)
                listing.setItemDelegate(_TargetItemDelegate(group, listing))

                for number in range(1, total + 1):
                    item = QListWidgetItem(listing)
                    item.setSizeHint(QSize(0, _TargetItemDelegate.ROW_HEIGHT))
                    item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                    item.setData(Qt.ItemDataRole.UserRole, number)
                    item.setData(
                        Qt.ItemDataRole.CheckStateRole,
                        Qt.CheckState.Checked if number in chosen else Qt.CheckState.Unchecked,
                    )
                listing.clicked.connect(lambda index, g=group: self.toggle_row(g, index.row()))
                listing.counter = counter
                self.lists[group] = listing
                self.pages[group] = page
                layout.addWidget(listing)
                self.stack.addWidget(page)
                self.refresh(group)

            self.tabs.current_changed.connect(self._switch_group)
            theme.changed.connect(self._refresh_theme)

        def _refresh_theme(self):
            for listing in self.lists.values():
                listing.viewport().update()

        def _switch_group(self, group):
            page = self.pages.get(group)
            if page is not None:
                self.stack.setCurrentWidget(page)

        def _fit(self):
            parent = self.parentWidget()
            if parent is not None:
                avail_h = parent.height()
                list_h = max(180, min(360, avail_h - 280))
                for listing in self.lists.values():
                    listing.setFixedHeight(list_h)
            super()._fit()

        def refresh(self, group):
            listing = self.lists[group]
            chosen = self.selected[group]
            total = listing.count()
            listing.counter.setText(f'已选 {len(chosen)} / {total}')
            if group in self.tabs.keys():
                self.tabs.set_count(group, f'{len(chosen)}/{total}')

        def toggle_row(self, group, row):
            listing = self.lists[group]
            if not (0 <= row < listing.count()):
                return
            item = listing.item(row)
            number = row + 1
            chosen = self.selected[group]
            checked = item.data(Qt.ItemDataRole.CheckStateRole) != Qt.CheckState.Checked
            item.setData(
                Qt.ItemDataRole.CheckStateRole,
                Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked,
            )
            if checked:
                if number not in chosen:
                    chosen.append(number)
            elif number in chosen:
                chosen.remove(number)
            listing.viewport().update()
            self.refresh(group)

        def toggle_all(self, group, checked):
            listing = self.lists[group]
            state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
            for i in range(listing.count()):
                listing.item(i).setData(Qt.ItemDataRole.CheckStateRole, state)
            self.selected[group] = list(range(1, listing.count() + 1)) if checked else []
            listing.viewport().update()
            self.refresh(group)

        def validate(self) -> bool:
            if not any(self.selected.values()):
                show_toast(self.window(), '请至少选择一个目标。', title='未选择目标', tone='warning', duration=3000)
                return False
            return True

        def confirm(self):
            self.accept()

    class Picker(ConfigEditor):
        def __init__(self, config):
            button = Button()
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            super().__init__({}, config, FARM, button, control_width=PICKER_WIDTH)
            self.title_label.setText('聚落目标')
            self.description_label.setText('每日与独立任务共用，简中 16:9')
            self.description_label.show()
            self.button = button
            self.update_value()
            button.clicked.connect(self.edit)

        def resizeEvent(self, event):
            super().resizeEvent(event)
            _align_control_width(self, self.button)

        def selected(self):
            data = self.config.get(TARGETS, {})
            categories = self.config.get(FARM) or [NIGHT, NEST]
            result = {}
            for group in (NEST, NIGHT):
                numbers = range(1, len(NAMES[group]) + 1)
                selected = data.get(group, numbers)
                result[group] = [i for i in numbers if i in selected] if group in categories else []
            return result

        def showEvent(self, event):
            self.update_value()
            super().showEvent(event)

        def update_value(self):
            choices = self.selected()
            rows = [(g, n) for g, selected in choices.items() for n in selected]
            self.button.setToolTip('\n'.join(LABELS[g] + '  ' + label(g, n) for g, n in rows))
            if not rows:
                title = '选择目标'
                self.button.set_icon(None)
            elif len(rows) == 1:
                title = label(*rows[0])
                self.button.set_icon(icon(*rows[0], size=24, dpr=self.devicePixelRatioF()))
            else:
                # Avoid showing only the first item's small icon when multiple targets are selected.
                self.button.set_icon(None)
                title = ' · '.join(f'{SHORT_LABELS[g]} {len(v)}/{len(NAMES[g])}' for g, v in choices.items())
            self.button.setText(title)
            _align_control_width(self, self.button)

        def edit(self):
            dialog = Selection(self)
            try:
                if dialog.exec():
                    self.apply(dialog.selected)
            except (OSError, ValueError) as exc:
                show_toast(self, str(exc), title='保存失败', tone='warning', duration=4000)
            finally:
                dialog.deleteLater()

        def apply(self, choices):
            self.config[TARGETS] = {g: sorted(v) for g, v in choices.items() if 0 < len(v) < len(NAMES[g])}
            self.update_config([g for g in (NIGHT, NEST) if choices[g]])
            self.update_value()

    def edit_nests(config):
        picker = Picker(config)
        try:
            picker.edit()
        finally:
            picker.deleteLater()

    if isinstance(task, NightmareNestTask):
        install_editor(task, FARM, '选择聚落', lambda form, *_: Picker(form.config), (), edit=edit_nests)
    if isinstance(task, (DailyTask, TacetTask)):
        install_editor(task, TACET, '选择无音区', lambda form, *_: TacetPicker(form), (TACET,))
    if isinstance(task, DailyTask) and ADDITIONAL_TASKS in task.config_type:
        nests = task.get_task_by_class(NightmareNestTask)
        if nests is not None:
            shared = nests.config
            install_editor(task, DAILY_PICKER, '选择聚落', lambda *_: Picker(shared), (),
                           global_only=True, edit=lambda _: edit_nests(shared))
