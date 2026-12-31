"""Kit editors for task config values.

Each editor is a :class:`SettingRow` bound to one key of a ``Config``. It
writes edits back to the config, reloads itself in :meth:`update_value`, and
emits ``value_changed`` so dependent sub-configs can show or hide.
``config_editor`` picks the editor from the config type and default value,
following the same rules as the older ``ConfigItemFactory``.
"""

import os

from PySide6.QtCore import QCoreApplication, QEvent, QPointF, QRectF, QSignalBlocker, QTimer, Qt, Signal
from PySide6.QtGui import QFontMetrics, QIcon, QIconEngine, QPainter, QPen
from PySide6.QtWidgets import QCheckBox, QFileDialog, QHBoxLayout, QLineEdit, QPlainTextEdit, QSizePolicy, QToolButton, QWidget

from ok import og
from ok.core.config_schema import resolve_config_type
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import CONTROL_COLUMN, SettingRow
from ok.ui.qt.kit.dialogs import Dialog
from ok.ui.qt.kit.inputs import ComboBox, NumberBox
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.layout import FlowLayout
from ok.ui.qt.kit.switch import Switch
from ok.ui.qt.kit.theme import MONO_FONT_FAMILY, theme
from ok.ui.qt.shell.nav_icons import nav_icon
from ok.ui.qt.widget.UpdateConfigWidgetItem import value_to_string

TEXT_DEBOUNCE_MS = 180
_SECRET_KEY_KEYWORDS = (
    "password", "token", "secret", "api_key", "apikey", "device_key", "webhook", "auth_code",
    "密码", "令牌", "密钥",
)


def _is_hotkey_option(options: dict) -> bool:
    return bool(options.get('hotkey') or options.get('keycap'))


def _is_secret_field(key: str, options: dict) -> bool:
    if options.get('secret') is False or options.get('password') is False:
        return False
    if options.get('secret') or options.get('password') or options.get('echo_mode') == 'password':
        return True
    normalized = (key or '').lower().replace('-', '_').replace(' ', '_')
    return any(keyword in normalized for keyword in _SECRET_KEY_KEYWORDS)


class _EyeIconEngine(QIconEngine):
    """Crisp vector eye / eye-off glyph painted with the active theme color."""

    def __init__(self, hidden: bool = True):
        super().__init__()
        self._hidden = hidden

    def paint(self, painter: QPainter, rect, _mode, _state) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = theme.color("text_secondary")
        side = min(rect.width(), rect.height())
        ox = rect.x() + (rect.width() - side) / 2.0
        oy = rect.y() + (rect.height() - side) / 2.0
        painter.translate(ox, oy)
        scale = side / 24.0
        painter.scale(scale, scale)
        pen = QPen(color, 1.85, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        # Eye outline using two symmetric cubic-like arcs via path
        from PySide6.QtGui import QPainterPath
        path = QPainterPath()
        path.moveTo(2.5, 12.0)
        path.quadTo(12.0, 4.5, 21.5, 12.0)
        path.quadTo(12.0, 19.5, 2.5, 12.0)
        painter.drawPath(path)
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(12.0, 12.0), 2.6, 2.6)
        if not self._hidden:
            painter.setPen(pen)
            painter.drawLine(QPointF(4.0, 4.0), QPointF(20.0, 20.0))
        painter.restore()

    def clone(self):
        return _EyeIconEngine(self._hidden)


def _t(context: str, text: str) -> str:
    return QCoreApplication.translate(context, text)


def _app_tr(text):
    return og.app.tr(text) if og.app is not None else text


def config_title(key: str) -> str:
    title = _app_tr(key)
    if '{app_name}' in title:
        title = title.format(app_name=(og.config or {}).get('gui_title', ''))
    return title


class ConfigEditor(SettingRow):
    """A setting row bound to ``config[key]``."""

    value_changed = Signal(object)

    def __init__(self, config_desc, config, key: str, control: QWidget = None, control_width: int = CONTROL_COLUMN):
        description = config_desc.get(key) if config_desc else None
        super().__init__(config_title(key), _app_tr(description) if description else None,
                         control_width=control_width)
        self.key = key
        self.config = config
        if control is not None:
            self.set_control(control)

    def on_form_ready(self, form) -> None:
        """Connect to sibling rows once all editors and visibility rules are installed."""

    def update_config(self, value) -> None:
        self.config[self.key] = value
        self.value_changed.emit(value)

    def update_value(self) -> None:
        pass


class SwitchEditor(ConfigEditor):
    def __init__(self, config_desc, config, key):
        self.switch_button = Switch()
        super().__init__(config_desc, config, key, self.switch_button)
        self.update_value()
        self.switch_button.toggled.connect(self.on_toggled)

    def update_value(self):
        with QSignalBlocker(self.switch_button):
            self.switch_button.setChecked(bool(self.config.get(self.key)))

    def on_toggled(self, checked):
        self.update_config(checked)


class McpServerEditor(SwitchEditor):
    """Turns the local MCP server on or off after confirming the risk."""

    def __init__(self, config_desc, config, key):
        super().__init__(config_desc, config, key)
        # An explicit CLI/config opt-in can enable MCP independently of saved settings.
        if og.ok is not None:
            with QSignalBlocker(self.switch_button):
                self.switch_button.setChecked(og.ok._mcp_server is not None)

    def on_toggled(self, checked):
        if checked:
            dialog = Dialog(self, _t('LabelAndMcpServer', 'Enable MCP Server?'), _t(
                'LabelAndMcpServer',
                'MCP lets local coding agents control this app and execute Python code '
                'with your account permissions, including reading and changing files. '
                'Only connect trusted agents and keep the connection token private. '
                'Enable the server now?'))
            accepted = dialog.exec()
            dialog.deleteLater()
            if not accepted:
                self._restore(False)
                return
        try:
            og.ok.set_mcp_enabled(checked)
            self.value_changed.emit(checked)
        except Exception as error:
            self._restore(not checked)
            dialog = Dialog(self, _t('LabelAndMcpServer', 'MCP server error'), str(error))
            dialog.set_cancel_visible(False)
            dialog.exec()
            dialog.deleteLater()

    def update_value(self):
        super().update_value()
        # A reset turns the option off; the running server must stop with it.
        if not self.config.get(self.key) and og.ok is not None and og.ok._mcp_server is not None:
            og.ok.set_mcp_enabled(False)

    def _restore(self, checked):
        with QSignalBlocker(self.switch_button):
            self.switch_button.setChecked(checked)


class NumberEditor(ConfigEditor):
    def __init__(self, config_desc, config, key, config_type=None, decimals=0):
        type_info = config_type if isinstance(config_type, dict) else {}
        default_value = config.get_default(key)
        if decimals:
            minimum = type_info.get('min', -999999999.0)
            maximum = type_info.get('max', 999999999.0)
            step = type_info.get('step', 0.1)
        else:
            if 'min' in type_info:
                minimum = type_info['min']
            elif not default_value:
                minimum = 0
            elif default_value < 0:
                minimum = -999999
            else:
                minimum = 1
            maximum = type_info.get('max', 99999999)
            step = type_info.get('step', 1)
        self.spin_box = NumberBox(config.get(key) or 0, minimum, maximum, step, decimals=decimals)
        super().__init__(config_desc, config, key, self.spin_box)
        self.spin_box.valueChanged.connect(self.update_config)

    def update_value(self):
        val = self.config.get(self.key)
        with QSignalBlocker(self.spin_box.spin_box):
            self.spin_box.setValue(0 if val is None else val)


class DropDownEditor(ConfigEditor):
    def __init__(self, config_desc, options, config, key):
        self.options = list(options)
        self.combo_box = ComboBox([_app_tr(option) for option in self.options])
        super().__init__(config_desc, config, key, self.combo_box)
        self.update_value()
        self.combo_box.currentIndexChanged.connect(self._on_index_changed)

    def _on_index_changed(self, index):
        if 0 <= index < len(self.options):
            self.update_config(self.options[index])

    def update_value(self):
        value = self.config.get(self.key)
        index = self.options.index(value) if value in self.options else -1
        with QSignalBlocker(self.combo_box):
            self.combo_box.setCurrentIndex(index)


class MultiSelectionEditor(ConfigEditor):
    def __init__(self, config_desc, options, config, key):
        self.options = list(options)
        holder = QWidget()
        holder.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        flow = FlowLayout(holder, spacing=8, preferred_width=320)
        self.check_boxes = []
        for option in self.options:
            chip = QToolButton(holder)
            chip.setObjectName("optionChip")
            chip.setCheckable(True)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.setText(_app_tr(option))
            chip.toggled.connect(self._on_toggled)
            self.check_boxes.append(chip)
            flow.addWidget(chip)
        super().__init__(config_desc, config, key, holder, control_width=340)
        self.update_value()

    def _on_toggled(self, _checked):
        self.update_config([option for option, box in zip(self.options, self.check_boxes) if box.isChecked()])

    def update_value(self):
        selected = self.config.get(self.key) or []
        for option, box in zip(self.options, self.check_boxes):
            with QSignalBlocker(box):
                box.setChecked(option in selected)


class LineEditEditor(ConfigEditor):
    def __init__(self, config_desc, config, key, options=None):
        options = options if isinstance(options, dict) else {}
        self.line_edit = QLineEdit()
        # Only explicit hotkey/keycap fields capture mouse4/mouse5 via the global filter.
        self.is_hotkey_input = _is_hotkey_option(options)
        self.line_edit._is_hotkey_input = self.is_hotkey_input
        if self.is_hotkey_input:
            from ok.ui.qt.tasks.mouse_buttons import ensure_global_filter
            ensure_global_filter()
        self.is_secret_input = (not self.is_hotkey_input) and _is_secret_field(key, options)
        self._secret_visible = False
        self.toggle_secret_action = None
        if self.is_secret_input:
            self.line_edit.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_secret_action = self.line_edit.addAction(
                QIcon(_EyeIconEngine(hidden=True)), QLineEdit.ActionPosition.TrailingPosition
            )
            self.toggle_secret_action.setToolTip(_t("LineEditEditor", "Show"))
            self.toggle_secret_action.triggered.connect(lambda: self.set_secret_visible(not self._secret_visible))
        if options.get('keycap'):
            self.line_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.line_edit.setObjectName("keycapEdit")
            width = options.get('minimum_width', 120)
        else:
            width = max(CONTROL_COLUMN, options.get('minimum_width', 0))
        if options.get('maximum_width'):
            width = min(width, options['maximum_width'])
        super().__init__(config_desc, config, key, self.line_edit, control_width=width)
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(TEXT_DEBOUNCE_MS)
        self._debounce_timer.timeout.connect(self._commit_text)
        self.update_value()
        self.line_edit.textChanged.connect(lambda _text: self._debounce_timer.start())
        self.line_edit.editingFinished.connect(self.flush)

    def set_secret_visible(self, visible: bool) -> None:
        if not self.is_secret_input:
            return
        self._secret_visible = bool(visible)
        self.line_edit.setEchoMode(
            QLineEdit.EchoMode.Normal if self._secret_visible else QLineEdit.EchoMode.Password
        )
        if self.toggle_secret_action is not None:
            self.toggle_secret_action.setIcon(QIcon(_EyeIconEngine(hidden=not self._secret_visible)))
            self.toggle_secret_action.setToolTip(
                _t("LineEditEditor", "Hide") if self._secret_visible else _t("LineEditEditor", "Show")
            )

    def _commit_text(self) -> None:
        text = self.line_edit.text()
        if (self.config.get(self.key) or "") != text:
            self.update_config(text)

    def flush(self) -> None:
        if self._debounce_timer.isActive():
            self._debounce_timer.stop()
        self._commit_text()

    def update_value(self):
        self._debounce_timer.stop()
        with QSignalBlocker(self.line_edit):
            self.line_edit.setText(self.config.get(self.key) or "")


class TextEditEditor(ConfigEditor):
    def __init__(self, config_desc, config, key):
        self.text_edit = QPlainTextEdit()
        line = QFontMetrics(self.text_edit.font()).lineSpacing()
        self.text_edit.setFixedHeight(line * 6 + 14)
        super().__init__(config_desc, config, key, self.text_edit, control_width=340)
        self.text_edit.installEventFilter(self)
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(TEXT_DEBOUNCE_MS)
        self._debounce_timer.timeout.connect(self._commit_text)
        self.update_value()
        self.text_edit.textChanged.connect(lambda: self._debounce_timer.start())

    def eventFilter(self, watched, event) -> bool:
        if watched is self.text_edit and event.type() == QEvent.Type.FocusOut:
            self.flush()
        return super().eventFilter(watched, event)

    def _commit_text(self) -> None:
        text = self.text_edit.toPlainText()
        if (self.config.get(self.key) or "") != text:
            self.update_config(text)

    def flush(self) -> None:
        if self._debounce_timer.isActive():
            self._debounce_timer.stop()
        self._commit_text()

    def update_value(self):
        self._debounce_timer.stop()
        with QSignalBlocker(self.text_edit):
            self.text_edit.setPlainText(self.config.get(self.key) or "")


class FileSelectorEditor(ConfigEditor):
    def __init__(self, config_desc, config, key, config_type=None):
        self.config_type = config_type if isinstance(config_type, dict) else {}
        self.selector_type = self.config_type.get("selector_type", "file")
        if self.selector_type not in ("file", "folder"):
            raise ValueError("file_selector selector_type must be 'file' or 'folder'")
        self._raw_value = ""
        editor = self

        class _FileHolder(QWidget):
            def sizeHint(self):
                base = super().sizeHint()
                btn_w = editor.browse_button.sizeHint().width()
                text_w = QFontMetrics(editor.value_label.font()).horizontalAdvance(editor._raw_value)
                want_w = min(360, max(btn_w + 48, btn_w + 8 + text_w + 4))
                return base.expandedTo(base.__class__(want_w, base.height()))

            def minimumSizeHint(self):
                base = super().minimumSizeHint()
                btn_w = editor.browse_button.sizeHint().width()
                return base.__class__(btn_w + 40, base.height())

        self._holder = holder = _FileHolder()
        holder.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.value_label = Label("", "secondary")
        self.value_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.value_label.setMinimumWidth(1)
        self.value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.browse_button = Button(_t("LabelAndFileSelector", "Browse"), "folder")
        self.browse_button.clicked.connect(self.open_selector)
        row.addWidget(self.value_label, 1)
        row.addWidget(self.browse_button)
        super().__init__(config_desc, config, key, holder, control_width=360)
        holder.installEventFilter(self)
        self.value_label.installEventFilter(self)
        self.update_value()

    def eventFilter(self, watched, event) -> bool:
        if watched in (self._holder, self.value_label) and event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self._update_elided_text()
        return super().eventFilter(watched, event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_elided_text()

    def _update_elided_text(self) -> None:
        if not self._raw_value:
            self.value_label.setText("")
            self.value_label.setToolTip("")
            return
        avail = self.value_label.width()
        if avail <= 1:
            holder_w = self._holder.width()
            btn_w = self.browse_button.sizeHint().width()
            avail = max(40, holder_w - btn_w - 8)
        metrics = QFontMetrics(self.value_label.font())
        elided = metrics.elidedText(self._raw_value, Qt.TextElideMode.ElideLeft, max(40, avail))
        self.value_label.setText(elided)
        self.value_label.setToolTip(self._raw_value if elided != self._raw_value else "")

    def update_value(self):
        self._raw_value = str(self.config.get(self.key) or "")
        self._update_elided_text()

    def open_selector(self):
        current = self.config.get(self.key) or ""
        default_title = "Select Folder" if self.selector_type == "folder" else "Select File"
        title = _t("LabelAndFileSelector", self.config_type.get("dialog_title", default_title))
        start = self._initial_directory(current)
        if self.selector_type == "folder":
            path = QFileDialog.getExistingDirectory(self, title, start)
        else:
            path, _ = QFileDialog.getOpenFileName(
                self, title, start, self.config_type.get("filter", _t("LabelAndFileSelector", "All Files (*)")))
        if path:
            self.update_config(path)
            self.update_value()

    @staticmethod
    def _initial_directory(current):
        if current:
            if os.path.isdir(current):
                return current
            directory = os.path.dirname(current)
            if directory and os.path.isdir(directory):
                return directory
        return os.getcwd()


class ButtonsEditor(ConfigEditor):
    def __init__(self, config_desc, key, buttons_config):
        if isinstance(buttons_config, dict):
            buttons_config = [buttons_config]
        holder = QWidget()
        holder.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        holder.setMaximumWidth(360)
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        row.addStretch(1)
        for info in buttons_config:
            icon = info.get('icon')
            button = Button(_app_tr(info.get('text', key)), nav_icon(icon) if icon else None)
            if callback := info.get('callback'):
                button.clicked.connect(callback)
            row.addWidget(button)
        super().__init__(config_desc, None, key, holder)


class GlobalConfigEditor(ConfigEditor):
    def __init__(self, config_desc, config, key):
        button = Button(_t("LabelAndGlobal", "Go to Config"), "chevron-right")
        super().__init__(config_desc, config, key, button)
        button.clicked.connect(self._go)

    def _go(self):
        from ok.ui.qt.Communicate import communicate
        communicate.global_config.emit(self.key)


class ListEditor(ConfigEditor):
    """Shows a list value and edits it in the list dialog."""

    def __init__(self, config_desc, config, key, options_available=None, allow_duplication=False):
        self.options_available = options_available
        self.allow_duplication = allow_duplication
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        self.list_label = Label("", "secondary", word_wrap=True)
        self.list_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.modify_button = Button(_t("ModifyListItem", "Modify"), "pen")
        self.modify_button.clicked.connect(self.open_dialog)
        row.addWidget(self.list_label, 1)
        row.addWidget(self.modify_button)
        super().__init__(config_desc, config, key, holder, control_width=360)
        if options_available is not None:
            items = config.get(key) or []
            valid = [item for item in items if item in options_available]
            if valid != items:
                self.config[self.key] = valid
        self.update_value()

    def update_value(self):
        items = self.config.get(self.key) or []
        if self.options_available is not None:
            items = [_app_tr(item) for item in items]
        self.list_label.setText(value_to_string(items))

    def open_dialog(self):
        from ok.ui.qt.tasks.ModifyListDialog import ModifyListDialog
        dialog = ModifyListDialog(self.config.get(self.key), self.window(), options_available=self.options_available,
                                  allow_duplication=self.allow_duplication)
        dialog.list_modified.connect(self._list_modified)
        try:
            dialog.exec()
        finally:
            dialog.deleteLater()

    def _list_modified(self, items):
        if self.options_available is not None:
            items = [item for item in items if item in self.options_available]
        self.update_config(items)
        self.update_value()


def config_editor(config_type, config_desc, config, key, value, task):
    """The kit editor for ``key``; mirrors ``ConfigItemFactory.config_widget``."""

    the_type = config_type.get(key) if config_type is not None else None
    value = config.get_default(key)
    resolved = resolve_config_type(the_type, value)
    if resolved:
        if resolved == 'drop_down':
            if isinstance(value, list) and 'options_available' in the_type:
                return ListEditor(config_desc, config, key, the_type['options_available'],
                                  the_type.get('allow_duplication', False))
            return DropDownEditor(config_desc, the_type['options'], config, key)
        if resolved == 'multi_selection':
            return MultiSelectionEditor(config_desc, the_type['options'], config, key)
        if resolved == 'global':
            return GlobalConfigEditor(task.get_global_config_desc(key), task.get_global_config(key), key)
        if resolved == 'text_edit':
            return TextEditEditor(config_desc, config, key)
        if resolved == 'line_edit':
            return LineEditEditor(config_desc, config, key, the_type)
        if resolved == 'file_selector':
            if not isinstance(value, str):
                raise ValueError("file_selector config type requires a string default value")
            return FileSelectorEditor(config_desc, config, key, the_type)
        if resolved == 'button':
            return ButtonsEditor(config_desc, key, the_type.get('buttons') or [the_type])
        if resolved == 'mcp_server':
            return McpServerEditor(config_desc, config, key)
        raise ValueError(f'Unknown config type {resolved!r}')
    if isinstance(value, bool):
        return SwitchEditor(config_desc, config, key)
    if isinstance(value, list):
        options_available = the_type.get('options_available') if isinstance(the_type, dict) else None
        allow_duplication = the_type.get('allow_duplication', False) if isinstance(the_type, dict) else False
        return ListEditor(config_desc, config, key, options_available, allow_duplication)
    if isinstance(value, int):
        return NumberEditor(config_desc, config, key, the_type)
    if isinstance(value, float):
        return NumberEditor(config_desc, config, key, the_type, decimals=2)
    if isinstance(value, str):
        if value and len(value) > 16 or '\n' in value:
            return TextEditEditor(config_desc, config, key)
        return LineEditEditor(config_desc, config, key, the_type)
    raise ValueError(f"invalid type {type(value)}, value {value}")
