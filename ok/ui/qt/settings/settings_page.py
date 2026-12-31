"""The Settings page: appearance (theme, material, motion, language) plus every global config option.

A section list on the left follows scroll position with a velocity-continuous
:class:`SlidingIndicator` and glides smoothly to any clicked section.
"""

import shiboken6
from PySide6.QtCore import QCoreApplication, QLocale, QPoint, QRect, QRectF, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton, QScrollArea, QVBoxLayout, QWidget

from ok import og
from ok.ui.qt.common.config import Language, cfg
from ok.ui.qt.kit.cards import SettingGroup, SettingRow
from ok.ui.qt.kit.components import EmptyState, SearchInput
from ok.ui.qt.kit.inputs import ComboBox
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import SlidingIndicator, paint_rounded
from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll, scroll_to_smooth
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import Backdrop, set_style_property, supported_backdrops, theme
from ok.ui.qt.settings.config_section import (
    ConfigSection, INPUT_CONTROL_WIDTH, _HighlightOverlay, _app_tr, group_config_keys,
)
from ok.util.GlobalConfig import APP_LAUNCHER_OPTION_NAME

ANCHOR_WIDTH = 204
TAB_CONTROL_WIDTH = 320

LANGUAGE_NAMES = {
    Language.CHINESE_SIMPLIFIED: '简体中文',
    Language.CHINESE_TRADITIONAL: '繁體中文',
    Language.ENGLISH: 'English',
    Language.SPANISH: 'Español',
    Language.JAPANESE: '日本語',
    Language.KOREAN: '한국어',
}

_LIGHT_PALETTE_TEXT = {
    "zh_hans": (
        "浅色配色",
        "选择浅色模式下的四级明度色阶与主色调（深色模式保持不变）",
        "冰瓷青灰",
        "鸣潮岚青",
    ),
    "zh_hant": (
        "淺色配色",
        "選擇淺色模式下的四級明度色階與主色調（深色模式保持不變）",
        "冰瓷青灰",
        "鳴潮嵐青",
    ),
    "en": (
        "Light Palette",
        "Surface hierarchy and accent for light mode (dark mode unchanged)",
        "Ice Porcelain",
        "Wuthering Mist",
    ),
}

_MOTION_TEXT = {
    "zh_hans": (
        "界面动效",
        "灵动物理提供弹簧过渡与触觉回弹（战斗切后台时自动零开销）；简约轻量直接切换无动画",
        "灵动物理",
        "简约轻量",
    ),
    "zh_hant": (
        "介面動效",
        "靈動物理提供彈簧過渡與觸覺回彈（戰鬥切背景時自動零開銷）；簡約輕量直接切換無動畫",
        "靈動物理",
        "簡約輕量",
    ),
    "en": (
        "Interface Motion",
        "Fluid enables physical springs (auto-paused when fighting in background); Reduced snaps instantly",
        "Fluid",
        "Reduced",
    ),
}


def _locale_bucket() -> str:
    loc = cfg.language.value
    name = str(loc.name() or "").replace("-", "_").lower()
    script = loc.script() if hasattr(loc, "script") else None
    if name.startswith(("zh_tw", "zh_hk", "zh_mo", "zh_hant")) or (
        name.startswith("zh") and script == QLocale.Script.TraditionalChineseScript
    ):
        return "zh_hant"
    if name.startswith("zh"):
        return "zh_hans"
    return "en"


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
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop)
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
        self._appearance_rows = []

        self.anchor_group = QButtonGroup(self)
        self.anchor_group.setExclusive(True)
        self.anchor_rail = _AnchorRail(self)
        self.anchor_layout = self.anchor_rail.layout
        self.anchor_group.buttonToggled.connect(self._on_anchor_toggled)

        anchor_holder = QWidget(self)
        anchor_holder.setFixedWidth(ANCHOR_WIDTH)
        self.search_input = SearchInput(_t('Search settings...'), debounce_ms=0, parent=anchor_holder)
        self.search_input.query_changed.connect(self._on_search_changed)

        self.anchor_scroll = QScrollArea(anchor_holder)
        self.anchor_scroll.setWidgetResizable(True)
        self.anchor_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.anchor_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        install_smooth_scroll(self.anchor_scroll)
        self.anchor_rail.setObjectName("scrollContents")
        self.anchor_scroll.setWidget(self.anchor_rail)

        anchor_column = QVBoxLayout()
        anchor_column.setContentsMargins(0, 0, 0, 0)
        anchor_column.setSpacing(2)
        anchor_column.addWidget(Label(QCoreApplication.translate("MainWindow", "Settings"), "display", anchor_holder))
        anchor_column.addSpacing(12)
        anchor_column.addWidget(self.search_input)
        anchor_column.addSpacing(10)
        anchor_column.addWidget(self.anchor_scroll, 1)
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
        self.empty_search = EmptyState(
            "search",
            _t("No matching settings"),
            _t("Try another keyword or clear the search."),
            contents,
        )
        self.empty_search.hide()
        self.column.addWidget(self.empty_search)
        self.column.addStretch(1)
        if self.anchors:
            self.anchors[0].setChecked(True)

        cfg.language_changed.connect(self._refresh_motion_texts)
        self.destroyed.connect(self._disconnect_language_signal)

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
        self.theme_tabs.setMaximumWidth(TAB_CONTROL_WIDTH)
        theme_row = SettingRow(_t('Application Theme'), _t("Change the appearance of the application"),
                               self.theme_tabs, control_width=TAB_CONTROL_WIDTH)
        group.add_row(theme_row)
        self._appearance_rows.append(("theme appearance", theme_row))

        lp_title, lp_desc, porcelain_label, wuthering_label = _LIGHT_PALETTE_TEXT[_locale_bucket()]
        self.light_palette_tabs = TabStrip()
        self.light_palette_tabs.add_tab("porcelain", porcelain_label)
        self.light_palette_tabs.add_tab("wuthering", wuthering_label)
        self.light_palette_tabs.set_current(cfg.light_palette)
        self.light_palette_tabs.current_changed.connect(cfg.set_light_palette)
        self.light_palette_tabs.setMaximumWidth(TAB_CONTROL_WIDTH)
        self.light_palette_row = SettingRow(lp_title, lp_desc, self.light_palette_tabs,
                                            control_width=TAB_CONTROL_WIDTH)
        group.add_row(self.light_palette_row)
        self._appearance_rows.append(
            ("light palette porcelain wuthering 冰瓷 岚青 配色 theme color", self.light_palette_row)
        )

        backdrops = supported_backdrops()
        if len(backdrops) > 1:
            names = {Backdrop.MICA: _t('Mica'), Backdrop.ACRYLIC: _t('Acrylic'), Backdrop.NONE: _t('None')}
            self.backdrop_tabs = TabStrip()
            for backdrop in sorted(backdrops, key=list(names).index):
                self.backdrop_tabs.add_tab(backdrop.value, names[backdrop])
            self.backdrop_tabs.set_current(theme.backdrop().value)
            self.backdrop_tabs.current_changed.connect(cfg.set_backdrop)
            self.backdrop_tabs.setMaximumWidth(TAB_CONTROL_WIDTH)
            backdrop_row = SettingRow(
                _t('Window Material'),
                _t('Mica tints the window with your wallpaper, Acrylic blurs what is behind it'),
                self.backdrop_tabs, control_width=TAB_CONTROL_WIDTH,
            )
            group.add_row(backdrop_row)
            self._appearance_rows.append(("backdrop material mica acrylic", backdrop_row))

        motion_title, motion_desc, fluid_label, reduced_label = _MOTION_TEXT[_locale_bucket()]
        self.motion_tabs = TabStrip()
        self.motion_tabs.add_tab("fluid", fluid_label)
        self.motion_tabs.add_tab("reduced", reduced_label)
        self.motion_tabs.set_current(cfg.motion_mode)
        self.motion_tabs.current_changed.connect(cfg.set_motion_mode)
        self.motion_tabs.setMaximumWidth(TAB_CONTROL_WIDTH)
        self.motion_row = SettingRow(motion_title, motion_desc, self.motion_tabs, control_width=TAB_CONTROL_WIDTH)
        group.add_row(self.motion_row)
        self._appearance_rows.append(("motion animation fluid reduced", self.motion_row))

        languages = list(Language)
        names = [
            _t('Use system setting') if language == Language.AUTO else LANGUAGE_NAMES.get(language, language.value.name())
            for language in languages
        ]
        self.language_combo = ComboBox(names)
        current = cfg.language
        self.language_combo.setCurrentIndex(languages.index(current) if current in languages else languages.index(Language.AUTO))
        self.language_combo.activated.connect(lambda index: cfg.set_language(languages[index]))
        language_row = SettingRow(_t('Language'), _t('Set your preferred language'), self.language_combo,
                                  control_width=INPUT_CONTROL_WIDTH)
        group.add_row(language_row)
        self._appearance_rows.append(("language locale", language_row))

        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        self.appearance_title = Label(_t('App Config'), "subtitle", section)
        layout.addWidget(self.appearance_title)
        layout.addWidget(group)
        self.appearance_section = section
        self._add_section(_t('App Config'), section)

    def _disconnect_language_signal(self, *_args) -> None:
        try:
            cfg.language_changed.disconnect(self._refresh_motion_texts)
        except (RuntimeError, TypeError):
            pass

    def _refresh_motion_texts(self) -> None:
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.motion_tabs):
            return
        bucket = _locale_bucket()
        if shiboken6.isValid(self.light_palette_tabs):
            lp_title, lp_desc, porcelain_label, wuthering_label = _LIGHT_PALETTE_TEXT[bucket]
            self.light_palette_row.title_label.setText(lp_title)
            self.light_palette_row.description_label.setText(lp_desc)
            self.light_palette_tabs.blockSignals(True)
            self.light_palette_tabs.clear()
            self.light_palette_tabs.add_tab("porcelain", porcelain_label)
            self.light_palette_tabs.add_tab("wuthering", wuthering_label)
            self.light_palette_tabs.set_current(cfg.light_palette)
            self.light_palette_tabs.blockSignals(False)
        title, desc, fluid_label, reduced_label = _MOTION_TEXT[bucket]
        self.motion_row.title_label.setText(title)
        self.motion_row.description_label.setText(desc)
        self.motion_tabs.blockSignals(True)
        self.motion_tabs.clear()
        self.motion_tabs.add_tab("fluid", fluid_label)
        self.motion_tabs.add_tab("reduced", reduced_label)
        self.motion_tabs.set_current(cfg.motion_mode)
        self.motion_tabs.blockSignals(False)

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

    # --- filtering & navigation -----------------------------------------------

    def _on_search_changed(self, query: str) -> None:
        needle = (query or "").strip().lower()
        first_target = None
        any_visible = False

        # Filter appearance rows.
        app_section_hit = needle in self.appearance_title.text().lower() if needle else False
        app_matched = False
        first_visible_row = True
        for hint, row in self._appearance_rows:
            hit = (not needle) or app_section_hit or any(
                needle in (text or "").lower()
                for text in (hint, row.title_label.text(), row.description_label.text())
            )
            row.setVisible(hit)
            if hit:
                row.set_first(first_visible_row)
                first_visible_row = False
                app_matched = True
                if first_target is None:
                    first_target = row if needle else self.appearance_section
        self.appearance_section.setVisible(app_matched)
        if self.anchors:
            self.anchors[0].setVisible(app_matched)
        any_visible = any_visible or app_matched

        # Filter global config sections.
        section_map = {}
        for section in self.sections:
            matched, hit_widget = section.filter_rows(needle)
            section_map[section] = matched
            if matched:
                any_visible = True
                if first_target is None:
                    first_target = hit_widget or section
        for anchor in self.anchors[1:]:
            anchor.setVisible(section_map.get(anchor.target, False))

        self.empty_search.setVisible(bool(needle) and not any_visible)
        visible_anchors = [a for a in self.anchors if not a.isHidden()]
        if visible_anchors:
            visible_anchors[0].setChecked(True)
            self.anchor_rail.indicator.set_item(visible_anchors[0], animate=False)
        else:
            self.anchor_rail.indicator.set_item(None, animate=False)

        if needle and first_target is not None:
            self.scroll_to(first_target)
        elif not needle:
            scroll_to_smooth(self.scroll, 0, animate=False)

    def scroll_to(self, widget: QWidget, animate: bool = True) -> None:
        container = self.scroll.widget()
        if container is None or widget is None:
            return
        y = widget.mapTo(container, QPoint(0, 0)).y() - 12
        scroll_to_smooth(self.scroll, max(0, y), animate=animate)

    def goto_config(self, key) -> None:
        if self.search_input.text():
            self.search_input.clear()
        for section in self.sections:
            if section.has_key(key):
                target = section.config_widget_by_key.get(key) or section
                for anchor in self.anchors:
                    if anchor.target is section:
                        anchor.setChecked(True)
                        self.anchor_scroll.ensureWidgetVisible(anchor, 0, 12)
                        break
                self.scroll_to(target, animate=True)
                section.highlight_row(key)
                return

    def _sync_anchor(self, value: int) -> None:
        visible = [a for a in self.anchors if not a.isHidden()]
        if not visible:
            return
        bar = self.scroll.verticalScrollBar()
        if value >= bar.maximum():
            current = visible[-1]
        else:
            current = None
            for anchor in visible:
                if anchor.target.y() - 24 <= value:
                    current = anchor
        if current is not None:
            current.setChecked(True)
            self.anchor_scroll.ensureWidgetVisible(current, 0, 12)

    # --- appearance -----------------------------------------------------------

    def _set_theme(self, key: str) -> None:
        cfg.set_theme_mode(key)
