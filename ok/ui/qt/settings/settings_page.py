"""The Settings page: appearance (theme, material, motion, language) plus every global config option.

A section list on the left follows scroll position with a velocity-continuous
:class:`SlidingIndicator` and glides smoothly to any clicked section.
"""

from PySide6.QtCore import QCoreApplication, QPoint, QRect, QRectF, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton, QScrollArea, QVBoxLayout, QWidget

from ok import og
from ok.ui.qt.common.config import Language, cfg
from ok.ui.qt.kit.cards import SettingGroup, SettingRow
from ok.ui.qt.kit.inputs import ComboBox
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import SlidingIndicator, paint_rounded
from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll, scroll_to_smooth
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import Backdrop, set_style_property, supported_backdrops, theme
from ok.ui.qt.settings.config_section import ConfigSection, _app_tr, group_config_keys
from ok.util.GlobalConfig import APP_LAUNCHER_OPTION_NAME

ANCHOR_WIDTH = 204

LANGUAGE_NAMES = ['简体中文', '繁體中文', 'English', 'Español', '日本語', '한국어']


def _t(text: str) -> str:
    return QCoreApplication.translate("SettingTab", text)


class AnchorItem(QPushButton):
    def __init__(self, text: str, target: QWidget, parent=None):
        super().__init__(text, parent)
        self.target = target
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(34)
        self.toggled.connect(lambda on: set_style_property(self, "current", on))


class _AnchorRail(QWidget):
    """Paints a traveling glass selection pill behind the active :class:`AnchorItem`."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(2)
        self.indicator = SlidingIndicator(self, self._rect_for)
        theme.changed.connect(self.update)

    def _rect_for(self, item: QWidget) -> QRectF:
        return QRectF(QRect(item.mapTo(self, QPoint(0, 0)), item.size()))

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        rect = self.indicator.rect()
        if rect is None or rect.isEmpty():
            return
        accent = theme.color("accent")
        dark = theme.is_dark()
        fill = QColor(accent)
        fill.setAlphaF(0.15 if dark else 0.12)
        border = QColor(accent)
        border.setAlphaF(0.38 if dark else 0.28)
        paint_rounded(self, rect, 8, fill, border, specular=0.12 if dark else 0.45)


class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsPage")
        self.sections = []
        self.anchors = []

        self.anchor_group = QButtonGroup(self)
        self.anchor_group.setExclusive(True)
        self.anchor_rail = _AnchorRail(self)
        self.anchor_layout = self.anchor_rail.layout
        self.anchor_group.buttonToggled.connect(self._on_anchor_toggled)

        anchor_column = QVBoxLayout()
        anchor_column.setContentsMargins(0, 0, 0, 0)
        anchor_column.setSpacing(2)
        anchor_column.addWidget(Label(QCoreApplication.translate("MainWindow", "Settings"), "display", self))
        anchor_column.addSpacing(14)
        anchor_column.addWidget(self.anchor_rail)
        anchor_column.addStretch(1)
        anchor_holder = QWidget(self)
        anchor_holder.setFixedWidth(ANCHOR_WIDTH)
        anchor_holder.setLayout(anchor_column)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        install_smooth_scroll(self.scroll)
        contents = QWidget()
        contents.setObjectName("scrollContents")
        self.column = QVBoxLayout(contents)
        self.column.setContentsMargins(0, 56, 16, 40)
        self.column.setSpacing(32)
        self.scroll.setWidget(contents)
        self.scroll.verticalScrollBar().valueChanged.connect(self._sync_anchor)

        self._add_appearance()
        self._add_global_configs()
        self.column.addStretch(1)
        if self.anchors:
            self.anchors[0].setChecked(True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(28, 18, 12, 0)
        layout.setSpacing(28)
        layout.addWidget(anchor_holder)
        layout.addWidget(self.scroll, 1)
        theme.install(self)

    def _on_anchor_toggled(self, button, checked: bool) -> None:
        if checked:
            self.anchor_rail.indicator.set_item(button)

    # --- sections -------------------------------------------------------------

    def _add_section(self, title: str, widget: QWidget) -> None:
        anchor = AnchorItem(title, widget, self.anchor_rail)
        anchor.clicked.connect(lambda: self.scroll_to(widget))
        self.anchor_group.addButton(anchor)
        self.anchor_layout.addWidget(anchor)
        self.anchors.append(anchor)
        self.column.addWidget(widget)

    def _add_appearance(self) -> None:
        group = SettingGroup()
        group.title_label.hide()
        self.theme_tabs = TabStrip()
        for key, text in (("auto", _t('Use system setting')), ("light", _t('Light')), ("dark", _t('Dark'))):
            self.theme_tabs.add_tab(key, text)
        self.theme_tabs.set_current(cfg.theme_mode)
        self.theme_tabs.current_changed.connect(self._set_theme)
        group.add_row(SettingRow(_t('Application Theme'), _t("Change the appearance of the application"),
                                 self.theme_tabs, control_width=360))

        backdrops = supported_backdrops()
        if len(backdrops) > 1:
            names = {Backdrop.MICA: _t('Mica'), Backdrop.ACRYLIC: _t('Acrylic'), Backdrop.NONE: _t('None')}
            self.backdrop_tabs = TabStrip()
            for backdrop in sorted(backdrops, key=list(names).index):
                self.backdrop_tabs.add_tab(backdrop.value, names[backdrop])
            self.backdrop_tabs.set_current(theme.backdrop().value)
            self.backdrop_tabs.current_changed.connect(cfg.set_backdrop)
            group.add_row(SettingRow(_t('Window Material'),
                                     _t('Mica tints the window with your wallpaper, Acrylic blurs what is behind it'),
                                     self.backdrop_tabs, control_width=360))

        zh = str(cfg.language.value.name() or "").lower().startswith("zh")
        self.motion_tabs = TabStrip()
        self.motion_tabs.add_tab("fluid", "灵动物理" if zh else "Fluid")
        self.motion_tabs.add_tab("reduced", "简约轻量" if zh else "Reduced")
        self.motion_tabs.set_current(cfg.motion_mode)
        self.motion_tabs.current_changed.connect(cfg.set_motion_mode)
        group.add_row(SettingRow(
            "界面动效" if zh else "Interface Motion",
            "灵动物理提供弹簧过渡与触觉回弹（战斗切后台时自动零开销）；简约轻量直接切换无动画"
            if zh else "Fluid enables physical springs (auto-paused when fighting in background); Reduced snaps instantly",
            self.motion_tabs,
            control_width=280,
        ))

        languages = list(Language)
        names = [LANGUAGE_NAMES[i] if i < len(LANGUAGE_NAMES) and language.name != 'AUTO'
                 else _t('Use system setting') for i, language in enumerate(languages)]
        self.language_combo = ComboBox(names)
        current = cfg.language
        self.language_combo.setCurrentIndex(languages.index(current) if current in languages else len(languages) - 1)
        self.language_combo.activated.connect(lambda index: cfg.set_language(languages[index]))
        group.add_row(SettingRow(_t('Language'), _t('Set your preferred language'), self.language_combo))

        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(Label(_t('App Config'), "subtitle", section))
        layout.addWidget(group)
        self.appearance_section = section
        self._add_section(_t('App Config'), section)

    def _add_global_configs(self) -> None:
        configs = og.executor.global_config.get_all_visible_configs() if og.executor is not None else []
        configs = sorted(configs, key=lambda item: item[0] != APP_LAUNCHER_OPTION_NAME)
        for name, config, option in configs:
            if getattr(option, 'show_at_tab', False):
                continue
            groups = group_config_keys(config, option.config_type)
            if groups is None:
                section = ConfigSection(config, option)
                self.sections.append(section)
                self._add_section(_app_tr(option.name), section)
                continue
            for index, (group, keys) in enumerate(groups):
                section = ConfigSection(config, option, group=group, keys=keys, show_description=index == 0)
                if section.is_empty:
                    section.deleteLater()
                    continue
                self.sections.append(section)
                self._add_section(_app_tr(group), section)

    # --- navigation -----------------------------------------------------------

    def scroll_to(self, widget: QWidget) -> None:
        scroll_to_smooth(self.scroll, widget.y() - 8)

    def goto_config(self, key) -> None:
        for section in self.sections:
            if section.has_key(key):
                scroll_to_smooth(self.scroll, section.y() - 8, animate=False)
                return

    def _sync_anchor(self, value: int) -> None:
        bar = self.scroll.verticalScrollBar()
        if value >= bar.maximum() and self.anchors:
            self.anchors[-1].setChecked(True)
            return
        current = None
        for anchor in self.anchors:
            if anchor.target.y() - 24 <= value:
                current = anchor
        if current is not None:
            current.setChecked(True)

    # --- appearance -----------------------------------------------------------

    def _set_theme(self, key: str) -> None:
        cfg.set_theme_mode(key)
