import copy
import re

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ok import og
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import SettingRow
from ok.ui.qt.kit.feedback import show_toast
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.spring import should_skip_motion
from ok.ui.qt.kit.theme import theme
from ok.ui.qt.tasks.config_editors import DropDownEditor, LineEditEditor
from ok.ui.qt.tasks.config_form import ConfigForm

OTHER_GROUP = 'Other'
INPUT_CONTROL_WIDTH = 260
_EXPAND_KEY_RE = re.compile(r'(url|webhook|endpoint|api_base|server_url|notify)', re.IGNORECASE)


class _HighlightOverlay(QWidget):
    """Temporary border/wash pulse painted over a target row without QGraphicsEffect."""

    def __init__(self, target: QWidget):
        super().__init__(target)
        self._alpha = 1.0
        self._steps = 0
        self._max_steps = 12
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setGeometry(target.rect())
        target.installEventFilter(self)
        self._timer = QTimer(self)
        self._timer.setInterval(75)
        self._timer.timeout.connect(self._tick)
        self.show()
        self.raise_()
        if should_skip_motion(target):
            QTimer.singleShot(900, self._finish)
        else:
            self._timer.start()

    def eventFilter(self, watched, event):
        if watched is self.parentWidget() and event.type() == QEvent.Type.Resize:
            self.setGeometry(watched.rect())
        return super().eventFilter(watched, event)

    def _tick(self):
        self._steps += 1
        self._alpha = max(0.0, 1.0 - self._steps / self._max_steps)
        if self._steps >= self._max_steps:
            self._finish()
            return
        self.update()

    def _finish(self):
        self._timer.stop()
        parent = self.parentWidget()
        if parent is not None and shiboken6.isValid(parent):
            parent.removeEventFilter(self)
        self.hide()
        self.deleteLater()

    def paintEvent(self, _event):
        if self._alpha <= 0.0:
            return
        accent = theme.accent()
        fill = QColor(accent)
        fill.setAlphaF(0.16 * self._alpha)
        border = QColor(accent)
        border.setAlphaF(0.65 * self._alpha)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(fill)
        painter.setPen(QPen(border, 1.5))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5), 8.0, 8.0)


def _app_tr(text):
    return og.app.tr(text) if og.app is not None and text else (text or "")


def _type_of(config_type, key):
    the_type = (config_type or {}).get(key)
    return the_type if isinstance(the_type, dict) else {}


def group_config_keys(config, config_type):
    """Split an option's keys into ``[(group, keys)]`` from ``config_type[key]['group']``.

    Groups keep the order of their first key; rows shown for another row's value
    follow that row's group, and ungrouped keys go to a trailing "Other" group.
    Returns None when no key names a group, so the option renders as one form.
    """
    config_type = config_type or {}
    keys = [key for key in list(config) + list(config_type) if not str(key).startswith('_')]
    keys = list(dict.fromkeys(keys))
    if not any(_type_of(config_type, key).get('group') for key in keys):
        return None

    parent_of = {}
    for key in keys:
        sub_configs = _type_of(config_type, key).get('sub_configs')
        if isinstance(sub_configs, dict):
            for children in sub_configs.values():
                for child in [children] if isinstance(children, str) else (children or []):
                    parent_of.setdefault(child, key)

    def group_of(key, seen=()):
        group = _type_of(config_type, key).get('group')
        if group:
            return group
        parent = parent_of.get(key)
        if parent is not None and parent not in seen:
            return group_of(parent, seen + (key,))
        return OTHER_GROUP

    groups = {}
    for key in keys:
        groups.setdefault(group_of(key), []).append(key)
    if OTHER_GROUP in groups:
        groups[OTHER_GROUP] = groups.pop(OTHER_GROUP)
    return list(groups.items())


def _group_config_type(config_type, all_keys, group_keys):
    """The option's config_type with every key outside ``group_keys`` hidden."""
    filtered = dict(config_type or {})
    for key in all_keys:
        if key not in group_keys:
            filtered[key] = {'hidden': True}
    return filtered


class ConfigSection(QWidget):
    """One global config option: its name, description, Reset and settings forms.

    Keys whose ``config_type`` names a ``group`` render as one titled card per
    group; otherwise all keys share a single card. With ``group`` and ``keys``
    the section shows only that group, titled by it, and Reset restores only
    its keys.
    """

    def __init__(self, config, option, title_role: str = "subtitle", parent=None, group=None, keys=None,
                 show_description=True):
        super().__init__(parent)
        self.config = config
        self.option = option
        self.group = group
        self.keys = list(keys) if keys is not None else None
        self.title_label = Label(_app_tr(group if group is not None else option.name), title_role, self)
        self.description_label = Label(_app_tr(option.description), "secondary", self, word_wrap=True)
        self.description_label.setVisible(bool(option.description) and show_description)
        self.forms = []
        self.group_widgets = {}
        groups = group_config_keys(config, option.config_type) if self.keys is None else None
        if self.keys is not None:
            all_keys = [key for _, group_keys in group_config_keys(config, option.config_type) or []
                        for key in group_keys]
            self.form = self._create_form(_group_config_type(option.config_type, all_keys, set(self.keys)))
            body = self.form
        elif groups is None:
            self.form = self._create_form(option.config_type)
            body = self.form
        else:
            all_keys = [key for _, keys in groups for key in keys]
            body = QWidget(self)
            body_layout = QVBoxLayout(body)
            body_layout.setContentsMargins(0, 0, 0, 0)
            body_layout.setSpacing(20)
            for group, keys in groups:
                form = self._create_form(_group_config_type(option.config_type, all_keys, set(keys)))
                if form.is_empty:
                    # Every row in this group is hidden.
                    form.deleteLater()
                    self.forms.remove(form)
                    continue
                group_widget = QWidget(body)
                group_layout = QVBoxLayout(group_widget)
                group_layout.setContentsMargins(0, 0, 0, 0)
                group_layout.setSpacing(8)
                group_layout.addWidget(Label(_app_tr(group), "section", group_widget))
                group_layout.addWidget(form)
                body_layout.addWidget(group_widget)
                self.group_widgets[group] = group_widget
            if not self.forms:
                body_layout.addWidget(self._create_form(option.config_type))
            self.form = self.forms[0]
        self.reset_button = Button(QCoreApplication.translate("ConfigCard", "Reset Config"), "reset", "subtle",
                                   "small", parent=self)
        self.reset_button.clicked.connect(self.reset_clicked)
        has_defaults = (bool(option.default_config) if self.keys is None
                        else any(key in option.default_config for key in self.keys))
        self.reset_button.setVisible(has_defaults and not self.is_empty)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(12)
        header.addWidget(self.title_label, 1)
        header.addWidget(self.reset_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addLayout(header)
        layout.addWidget(self.description_label)
        layout.addSpacing(4)
        layout.addWidget(body)

    def _create_form(self, config_type):
        form = ConfigForm(None, self.config, self.option.default_config, self.option.config_description,
                          config_type, self)
        self._normalize_form_controls(form, config_type)
        self.forms.append(form)
        return form

    def _normalize_form_controls(self, form, config_type):
        for key, widget in form.config_widget_by_key.items():
            if not isinstance(widget, SettingRow) or widget.control is None:
                continue
            options = _type_of(config_type, key)
            if isinstance(widget, LineEditEditor):
                if options.get('keycap'):
                    continue
                default_val = self.option.default_config.get(key)
                is_url_like = bool(_EXPAND_KEY_RE.search(str(key))) or (
                    isinstance(default_val, str) and default_val.strip().lower().startswith(('http://', 'https://'))
                )
                if is_url_like:
                    widget._expand_control = True
                    widget.set_control(widget.control)
                elif not options.get('maximum_width'):
                    widget._control_width = INPUT_CONTROL_WIDTH
                    widget.set_control(widget.control)
            elif isinstance(widget, DropDownEditor):
                widget._control_width = INPUT_CONTROL_WIDTH
                widget.set_control(widget.control)

    def _row_matches(self, key: str, row: QWidget, query: str) -> bool:
        if not query:
            return True
        hay = [str(key)]
        if isinstance(row, SettingRow):
            hay.append(row.title_label.text())
            hay.append(row.description_label.text())
        return any(query in text.lower() for text in hay if text)

    def filter_rows(self, query: str):
        """Filter rows by ``query`` (case-insensitive) and return ``(matched, first_widget)``."""
        needle = (query or "").strip().lower()
        if not needle:
            for form in self.forms:
                form._ConfigContentMixin__apply_sub_config_visibility()
            for gw in self.group_widgets.values():
                gw.setVisible(True)
            self.setVisible(not self.is_empty)
            return (not self.is_empty), None

        section_text_hit = any(
            needle in (text or "").lower()
            for text in (
                self.title_label.text(),
                self.description_label.text() if not self.description_label.isHidden() else "",
                self.group or "",
                self.option.name or "",
            )
        )
        matched = False
        first_widget = None
        for form in self.forms:
            form_matched = False
            for key, widget in form.config_widget_by_key.items():
                allowed = form._ConfigContentMixin__is_config_visible(key, set())
                show = allowed and (section_text_hit or self._row_matches(key, widget, needle))
                widget.setVisible(show)
                if show:
                    form_matched = True
                    matched = True
                    if first_widget is None:
                        first_widget = widget
            form.setVisible(form_matched)
            form._adjust_config_content_size()
        for gw in self.group_widgets.values():
            gw.setVisible(any(not f.isHidden() for f in gw.findChildren(ConfigForm)))
        self.setVisible(matched)
        return matched, first_widget

    def highlight_row(self, key):
        """Briefly highlight the row for ``key`` (or the section itself) without QGraphicsEffect."""
        target = self.config_widget_by_key.get(key) or self
        if target is None or not shiboken6.isValid(target):
            return None
        for old in target.findChildren(_HighlightOverlay):
            old._finish()
        return _HighlightOverlay(target)

    @property
    def is_empty(self) -> bool:
        return all(form.is_empty for form in self.forms)

    @property
    def config_widget_by_key(self):
        widgets = {}
        for form in self.forms:
            widgets.update(form.config_widget_by_key)
        return widgets

    def has_key(self, key) -> bool:
        if self.keys is not None:
            return key in self.keys
        return key in self.config

    def reset_clicked(self) -> None:
        if self.keys is None:
            snapshot = copy.deepcopy(dict(self.config))
            self.config.reset_to_default()
        else:
            snapshot = {key: copy.deepcopy(self.config[key]) for key in self.keys if key in self.config}
            for key in self.keys:
                if key in self.option.default_config:
                    self.config[key] = self.option.default_config[key]
        self._last_reset_snapshot = snapshot
        for form in self.forms:
            form.update_config()

        def _undo_reset():
            if self.keys is None:
                if hasattr(self.config, 'save_file'):
                    dict.clear(self.config)
                    dict.update(self.config, copy.deepcopy(snapshot))
                    self.config.save_file()
                else:
                    self.config.clear()
                    self.config.update(copy.deepcopy(snapshot))
            else:
                for k, v in snapshot.items():
                    self.config[k] = copy.deepcopy(v)
            if shiboken6.isValid(self):
                for form in self.forms:
                    form.update_config()

        title = _app_tr(self.group if self.group is not None else self.option.name)
        message = QCoreApplication.translate("ConfigCard", "Configuration reset to defaults.")
        undo_text = QCoreApplication.translate("ConfigCard", "Undo")
        self._last_undo_toast = show_toast(
            self, message, title, tone="neutral", duration=6000, action=(undo_text, _undo_reset),
        )
