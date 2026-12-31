"""The Log page: a live, filterable tail of ``logs/ok-script.log``.

Lines live in a ``QPlainTextEdit``, which lays out only what is on screen,
and a syntax highlighter colors them by level. Appends are incremental,
``setMaximumBlockCount`` trims old lines without a rebuild, and filtering is
debounced and rebuilds plain text only. (The previous log window rebuilt
50,000 lines of rich HTML on every change.)
"""

import codecs
import os
import re
from collections import deque
from pathlib import Path

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QRectF, QTimer, Qt, Signal
from PySide6.QtGui import QFont, QKeySequence, QPainter, QPen, QShortcut, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QVBoxLayout, QWidget

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.feedback import Pill, show_toast
from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.smooth_scroll import scroll_to_smooth
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import theme
from ok.ui.qt.shell import diagnostics
from ok.util.config import Config

LOG_LINE_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2},\d{3}\s+"
    r"(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL)\s+"
)
LEVEL_NAMES = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
LEVELS = {"ALL": 0, "DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40, "CRITICAL": 50}

MAX_LINES = 50000
TAIL_CHUNK_BYTES = 1024 * 1024
MAX_TAIL_BYTES = 8 * 1024 * 1024
POLL_INTERVAL_MS = 250
FILTER_DELAY_MS = 180


def _t(text: str) -> str:
    # Strings keep the old log window's translation context.
    return QCoreApplication.translate("LogWindow", text)


def line_level(line: str):
    """The level a log line starts a record with, or ``None`` for a continuation line."""

    match = LOG_LINE_PATTERN.match(line)
    return LEVELS[match.group("level")] if match else None


class LogBuffer:
    """The last ``max_lines`` log lines, each tagged with its record's level and id.

    Continuation lines (tracebacks) belong to the record above them, so level
    and text filters keep whole records together.
    """

    def __init__(self, max_lines: int = MAX_LINES):
        self.lines = deque(maxlen=max_lines)  # (record_id, level, text)
        self._lower_lines = deque(maxlen=max_lines)
        self._record_id = 0
        self._record_level = LEVELS["INFO"]
        self.warn_count = 0
        self.error_count = 0

    def __len__(self):
        return len(self.lines)

    def clear(self) -> None:
        self.lines.clear()
        self._lower_lines.clear()
        self.warn_count = 0
        self.error_count = 0

    def append(self, line: str):
        if self.lines.maxlen and len(self.lines) == self.lines.maxlen:
            _old_id, old_level, _old_line = self.lines[0]
            if old_level >= LEVELS["ERROR"]:
                self.error_count = max(0, self.error_count - 1)
            elif old_level == LEVELS["WARNING"]:
                self.warn_count = max(0, self.warn_count - 1)
        level = line_level(line)
        if level is not None or not self.lines:
            self._record_id += 1
            self._record_level = level if level is not None else LEVELS["INFO"]
        if self._record_level >= LEVELS["ERROR"]:
            self.error_count += 1
        elif self._record_level == LEVELS["WARNING"]:
            self.warn_count += 1
        entry = (self._record_id, self._record_level, line)
        self.lines.append(entry)
        self._lower_lines.append(line.lower())
        return entry

    def matching_records(self, min_level: int, text: str):
        """Ids of records at or above ``min_level`` whose text contains ``text``."""

        text = text.lower()
        if not text:
            return {record_id for record_id, level, _line in self.lines if level >= min_level}
        return {
            record_id
            for (record_id, level, _line), low in zip(self.lines, self._lower_lines)
            if level >= min_level and text in low
        }

    def filtered_text(self, min_level: int, text: str) -> str:
        if min_level <= 0 and not text:
            return "\n".join(line for _id, _level, line in self.lines)
        matched = self.matching_records(min_level, text)
        return "\n".join(line for record_id, _level, line in self.lines if record_id in matched)

    def tail_record_lines(self, record_id: int) -> list[str]:
        """Return lines of the current tail record matching ``record_id`` in order."""
        collected = []
        for rid, _level, line in reversed(self.lines):
            if rid != record_id:
                break
            collected.append(line)
        collected.reverse()
        return collected


class _FilterPill(Pill):
    """Clickable, keyboard-focusable status pill that toggles a log level filter."""

    clicked = Signal()

    def __init__(self, text: str = "", tone: str = "neutral", parent=None, *, tabular: bool = False):
        super().__init__(text, tone, parent, tabular=tabular)
        self._active = False
        self._keyboard_focus = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_active(self, active: bool) -> None:
        active = bool(active)
        if active != self._active:
            self._active = active
            self.setProperty("active", active)
            self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def focusInEvent(self, event) -> None:
        self._keyboard_focus = event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event) -> None:
        self._keyboard_focus = False
        super().focusOutEvent(event)
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        show_focus = self.hasFocus() and self._keyboard_focus
        if not self._active and not show_focus:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
        if self._active:
            tone = self.property("tone")
            color_key = {"warning": "warning", "danger": "danger", "success": "success", "accent": "accent"}.get(
                tone, "accent"
            )
            painter.setPen(QPen(theme.color(color_key), 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, 5.5, 5.5)
        if show_focus:
            painter.setPen(QPen(theme.accent(), 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 5.0, 5.0)
        painter.end()


class LogHighlighter(QSyntaxHighlighter):
    """Colors each line by its record's level; continuation lines inherit it."""

    def __init__(self, document, host=None):
        super().__init__(document)
        self._host = host
        self.formats = {}
        self._dirty = False
        self.refresh_colors(defer_if_hidden=False)

    def refresh_colors(self, *, defer_if_hidden: bool | None = None) -> None:
        colors = {
            LEVELS["DEBUG"]: theme.color("text_tertiary"),
            LEVELS["INFO"]: theme.color("text"),
            LEVELS["WARNING"]: theme.color("warning"),
            LEVELS["ERROR"]: theme.color("danger"),
            LEVELS["CRITICAL"]: theme.color("danger"),
        }
        self.formats = {}
        for level, color in colors.items():
            fmt = QTextCharFormat()
            fmt.setForeground(color)
            if level == LEVELS["CRITICAL"]:
                fmt.setFontWeight(QFont.Weight.Bold)
            self.formats[level] = fmt
        if defer_if_hidden is None:
            defer_if_hidden = self._host is not None and shiboken6.isValid(self._host) and not self._host.isVisible()
        if defer_if_hidden:
            self._dirty = True
        else:
            self._dirty = False
            self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        level = line_level(text)
        if level is None:
            level = max(self.previousBlockState(), LEVELS["INFO"]) if self.previousBlockState() > 0 \
                else LEVELS["INFO"]
        self.setCurrentBlockState(level)
        self.setFormat(0, len(text), self.formats.get(level, self.formats[LEVELS["INFO"]]))


class LogPage(QWidget):
    def __init__(self, log_file=None, parent=None):
        super().__init__(parent)
        self.setObjectName("LogPage")
        self.config = Config("log_window", {"level": "ALL", "filter_text": "", "word_wrap": False})
        self.log_file = Path(log_file or Path.cwd() / "logs" / "ok-script.log")
        self.buffer = LogBuffer(MAX_LINES)
        self._position = 0
        self._file_id = None
        self._decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._pending = ""
        self._paused = False
        self._loaded = False
        self._last_filter_sig = None
        self._last_matched_record_id = -1

        self.level_tabs = TabStrip("pill", self)
        for key, text in (
            ("ALL", _t("All Levels")),
            ("INFO", "INFO+"),
            ("WARNING", "WARN+"),
            ("ERROR", "ERROR+"),
        ):
            self.level_tabs.add_tab(key, text)
        self.filter_edit = QLineEdit()
        self.filter_edit.setMinimumWidth(140)
        self.filter_edit.setPlaceholderText(_t("Filter logs..."))
        self.filter_edit.setClearButtonEnabled(True)
        self.filter_edit.addAction(kit_icon("search", "text_tertiary"), QLineEdit.ActionPosition.LeadingPosition)
        self.wrap_button = Button(QCoreApplication.translate("LogPage", "Word Wrap"), "text", "subtle")
        self.wrap_button.setCheckable(True)
        self.wrap_button.setToolTip(QCoreApplication.translate("LogPage", "Toggle word wrap"))
        self.pause_button = Button(_t("Pause"), "pause")
        self.pause_button.clicked.connect(self.toggle_pause)
        self.clear_button = Button(_t("Clear"), "x", "subtle")
        self.clear_button.clicked.connect(self.clear)
        self.export_button = Button(QCoreApplication.translate("StartTab", "Export Logs"), "export", "subtle")
        self.export_button.clicked.connect(diagnostics.export_logs)
        self.tail_button = Button(QCoreApplication.translate("LogPage", "Jump to latest"),
                                  "chevron-down", "tonal", "small")
        self.tail_button.clicked.connect(lambda: self.scroll_to_tail(animate=True))
        self.tail_button.hide()

        # Single compact toolbar row (page title lives exclusively in TitleBar.page_title_label).
        filter_row = QHBoxLayout()
        filter_row.setSpacing(8)
        filter_row.addWidget(self.level_tabs)
        filter_row.addWidget(self.filter_edit, 1)
        filter_row.addWidget(self.wrap_button)
        filter_row.addWidget(self.pause_button)
        filter_row.addWidget(self.clear_button)
        filter_row.addWidget(self.export_button)

        self._find_shortcut = QShortcut(QKeySequence.StandardKey.Find, self)
        self._find_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._find_shortcut.activated.connect(self._focus_filter)
        self._esc_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self.filter_edit)
        self._esc_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self._esc_shortcut.activated.connect(self.filter_edit.clear)

        self.view = QPlainTextEdit()
        self.view.setObjectName("logView")
        self.view.setReadOnly(True)
        self.view.setUndoRedoEnabled(False)
        self.view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.view.setMaximumBlockCount(MAX_LINES)
        self.view.setCenterOnScroll(False)
        # The monospace font comes from the kit stylesheet (QPlainTextEdit#logView).
        self.highlighter = LogHighlighter(self.view.document(), host=self)
        self.view.verticalScrollBar().valueChanged.connect(self._sync_tail_button)
        self.view.verticalScrollBar().rangeChanged.connect(self._sync_tail_button)
        self.view.horizontalScrollBar().rangeChanged.connect(self._position_tail_button)
        from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll
        install_smooth_scroll(self.view)

        # Paused banner (hidden when live).
        self.paused_banner = QFrame(self)
        self.paused_banner.setObjectName("noticeBanner")
        paused_layout = QHBoxLayout(self.paused_banner)
        paused_layout.setContentsMargins(12, 8, 10, 8)
        paused_layout.setSpacing(10)
        self._paused_icon = QLabel(self.paused_banner)
        self._paused_icon.setFixedSize(16, 16)
        self._refresh_paused_icon()
        paused_layout.addWidget(self._paused_icon)
        paused_layout.addWidget(
            Label(QCoreApplication.translate("LogPage", "Live log updates are paused."), "secondary",
                  self.paused_banner),
            1,
        )
        self._banner_resume_btn = Button(_t("Resume"), "play", "tonal", "small", parent=self.paused_banner)
        self._banner_resume_btn.clicked.connect(self.toggle_pause)
        paused_layout.addWidget(self._banner_resume_btn)
        self.paused_banner.hide()

        # Host widget holding the log view, empty/0-match overlay, and floating tail capsule.
        self._view_container = QWidget(self)
        view_layout = QVBoxLayout(self._view_container)
        view_layout.setContentsMargins(0, 0, 0, 0)
        view_layout.setSpacing(0)
        view_layout.addWidget(self.view)
        self._view_container.installEventFilter(self)

        self._empty_overlay = QWidget(self._view_container)
        self._empty_overlay.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        empty_layout = QVBoxLayout(self._empty_overlay)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(6)
        self._empty_title = Label("", "subtitle", self._empty_overlay)
        self._empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_hint = Label("", "secondary", self._empty_overlay)
        self._empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._clear_filter_btn = Button(QCoreApplication.translate("LogPage", "Clear filter"), "x", "tonal", "small",
                                        parent=self._empty_overlay)
        self._clear_filter_btn.clicked.connect(self.clear_filters)
        empty_layout.addWidget(self._empty_title)
        empty_layout.addWidget(self._empty_hint)
        empty_layout.addSpacing(4)
        empty_layout.addWidget(self._clear_filter_btn, 0, Qt.AlignmentFlag.AlignCenter)
        self._empty_overlay.hide()

        self.tail_button.setParent(self._view_container)
        self.tail_button.setProperty("capsule", True)
        self.tail_button.hide()

        self.lines_pill = Pill("0", "neutral", self, tabular=True)
        self.warn_pill = _FilterPill("", "warning", self, tabular=True)
        self.warn_pill.setToolTip(_t("WARN+"))
        self.warn_pill.setAccessibleName(_t("WARN+"))
        self.warn_pill.clicked.connect(lambda: self._toggle_level_filter("WARNING"))
        self.warn_pill.hide()
        self.error_pill = _FilterPill("", "danger", self, tabular=True)
        self.error_pill.setToolTip(_t("ERROR+"))
        self.error_pill.setAccessibleName(_t("ERROR+"))
        self.error_pill.clicked.connect(lambda: self._toggle_level_filter("ERROR"))
        self.error_pill.hide()
        self.status_label = Label("", "caption", self)
        self.status_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        footer.addWidget(self.lines_pill)
        footer.addWidget(self.warn_pill)
        footer.addWidget(self.error_pill)
        footer.addWidget(self.status_label, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 14, 20, 16)
        layout.setSpacing(12)
        layout.addLayout(filter_row)
        layout.addWidget(self.paused_banner)
        layout.addWidget(self._view_container, 1)
        layout.addLayout(footer)
        theme.install(self)
        theme.changed.connect(self._on_theme_changed)

        self.set_word_wrap(bool(self.config.get("word_wrap", False)))
        self.wrap_button.toggled.connect(self.set_word_wrap)
        level = self.config.get("level", "ALL")
        self._level_key = level if level in ("ALL", "INFO", "WARNING", "ERROR") else "ALL"
        self.level_tabs.set_current(self._level_key)
        self._sync_filter_pills()
        self.filter_edit.setText(self.config.get("filter_text", ""))
        self.level_tabs.current_changed.connect(self._on_level_tab_changed)
        self._filter_timer = QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.setInterval(FILTER_DELAY_MS)
        self._filter_timer.timeout.connect(self._apply_filter)
        self.filter_edit.textChanged.connect(lambda _text: self._filter_timer.start())

        self.timer = QTimer(self)
        self.timer.setInterval(POLL_INTERVAL_MS)
        self.timer.timeout.connect(self.poll)

    # --- lifecycle --------------------------------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._loaded:
            self._loaded = True
            self._load_tail()
            self._apply_filter()
        else:
            if self.highlighter._dirty:
                self.highlighter._dirty = False
                self.highlighter.rehighlight()
            self.poll()
        self.timer.start()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        # Nothing to draw while hidden; catch up from the file when shown again.
        self.timer.stop()

    def _on_theme_changed(self) -> None:
        if not shiboken6.isValid(self):
            return
        self.highlighter.refresh_colors(defer_if_hidden=not self.isVisible())
        self._refresh_paused_icon()

    def _refresh_paused_icon(self) -> None:
        from PySide6.QtCore import QSize
        if shiboken6.isValid(self._paused_icon):
            self._paused_icon.setPixmap(
                kit_icon("pause", "warning").pixmap(QSize(16, 16), self.devicePixelRatioF())
            )

    def eventFilter(self, watched, event) -> bool:
        if watched is self._view_container and event.type() == QEvent.Type.Resize:
            self._position_overlays()
        return super().eventFilter(watched, event)

    def _position_overlays(self) -> None:
        self._empty_overlay.setGeometry(self._view_container.rect())
        self._position_tail_button()

    def _position_tail_button(self, *_args) -> None:
        if not self._view_container.isVisible() and self._view_container.width() <= 0:
            return
        sb_v = self.view.verticalScrollBar()
        sb_h = self.view.horizontalScrollBar()
        right_margin = (sb_v.width() if sb_v.isVisible() else 0) + 16
        bottom_margin = (sb_h.height() if sb_h.isVisible() else 0) + 14
        self.tail_button.adjustSize()
        x = max(12, self._view_container.width() - self.tail_button.width() - right_margin)
        y = max(12, self._view_container.height() - self.tail_button.height() - bottom_margin)
        self.tail_button.move(x, y)
        self.tail_button.raise_()

    # --- filters ----------------------------------------------------------------

    def min_level(self) -> int:
        return LEVELS.get(getattr(self, "_level_key", "ALL"), 0)

    def filter_text(self) -> str:
        return self.filter_edit.text().strip()

    def is_filtered(self) -> bool:
        return self.min_level() > 0 or bool(self.filter_text())

    def _focus_filter(self) -> None:
        self.filter_edit.setFocus()
        self.filter_edit.selectAll()

    def _toggle_level_filter(self, key: str) -> None:
        target = "ALL" if self._level_key == key else key
        self.level_tabs.set_current(target)

    def clear_filters(self) -> None:
        self._filter_timer.stop()
        self._level_key = "ALL"
        self.level_tabs.set_current("ALL")
        self.filter_edit.blockSignals(True)
        self.filter_edit.clear()
        self.filter_edit.blockSignals(False)
        self._sync_filter_pills()
        self._last_filter_sig = None
        self._apply_filter()

    def _sync_filter_pills(self) -> None:
        self.warn_pill.set_active(self._level_key == "WARNING")
        self.error_pill.set_active(self._level_key == "ERROR")

    def _on_level_tab_changed(self, key: str) -> None:
        self._level_key = key if key in LEVELS else "ALL"
        self._sync_filter_pills()
        self._filter_timer.start()

    def _apply_filter(self) -> None:
        level_key = getattr(self, "_level_key", "ALL")
        query = self.filter_text()
        sig = (level_key, query, len(self.buffer), self.buffer._record_id)
        if sig == self._last_filter_sig:
            return
        self._last_filter_sig = sig
        self.config["level"] = level_key
        self.config["filter_text"] = self.filter_edit.text()
        min_level = self.min_level()
        filtered = min_level > 0 or bool(query)
        if not filtered:
            text = "\n".join(line for _id, _level, line in self.buffer.lines)
            self._last_matched_record_id = self.buffer._record_id if self.buffer.lines else -1
        else:
            matched = self.buffer.matching_records(min_level, query)
            text = "\n".join(line for record_id, _level, line in self.buffer.lines if record_id in matched)
            self._last_matched_record_id = (
                self.buffer._record_id
                if self.buffer.lines and self.buffer.lines[-1][0] in matched
                else -1
            )
        self._sync_filter_pills()
        self.view.setUpdatesEnabled(False)
        try:
            self.view.setPlainText(text)
            self.highlighter._dirty = False
        finally:
            self.view.setUpdatesEnabled(True)
        self.scroll_to_tail()
        self._update_status()

    # --- reading ----------------------------------------------------------------

    @staticmethod
    def _file_identity(file):
        stat = os.fstat(file.fileno())
        return stat.st_dev, getattr(stat, "st_ino", 0) or getattr(stat, "st_ctime_ns", stat.st_ctime)

    def _load_tail(self) -> None:
        if not self.log_file.exists():
            return
        chunks, line_count = [], 0
        with self.log_file.open("rb") as file:
            file.seek(0, 2)
            end = position = file.tell()
            self._file_id = self._file_identity(file)
            # Stop at MAX_LINES or MAX_TAIL_BYTES: a log with very long lines
            # would otherwise read tens of MB before the page first shows.
            while position > 0 and line_count <= MAX_LINES and end - position < MAX_TAIL_BYTES:
                size = min(TAIL_CHUNK_BYTES, position)
                position -= size
                file.seek(position)
                chunk = file.read(size)
                chunks.insert(0, chunk)
                line_count += chunk.count(b"\n")
        self._position = end
        lines = b"".join(chunks).decode("utf-8", errors="replace").splitlines()
        if position > 0 and lines:
            lines = lines[1:]  # starts mid-line
        lines = lines[-MAX_LINES:]
        for line in lines:
            self.buffer.append(line)

    def _read_new_text(self) -> str:
        try:
            with self.log_file.open("rb") as file:
                file_id = self._file_identity(file)
                file.seek(0, 2)
                size = file.tell()
                if file_id != self._file_id or size < self._position:
                    # The log rotated: start from the top of the new file.
                    self._position, self._file_id = 0, file_id
                    self._decoder.reset()
                    self._pending = ""
                if size == self._position:
                    return ""
                file.seek(self._position)
                data = file.read()
                self._position = file.tell()
        except OSError:
            # Rotation can briefly remove or lock the active log on Windows.
            return ""
        return self._decoder.decode(data, final=False)

    def poll(self) -> None:
        if self._paused:
            return
        if not self.log_file.exists():
            self.status_label.setText(_t("Waiting for ok-script.log"))
            return
        text = self._read_new_text()
        if not text:
            return
        text = self._pending + text
        lines = text.split("\n")
        self._pending = lines.pop()
        lines = [line.rstrip("\r") for line in lines]
        self.append_lines(lines)

    def append_lines(self, lines) -> None:
        if not lines:
            return
        follow = self._at_tail()
        min_level, text = self.min_level(), self.filter_text().lower()
        filtered = min_level > 0 or bool(text)
        if filtered and self.buffer.lines.maxlen and len(lines) >= self.buffer.lines.maxlen:
            for line in lines:
                self.buffer.append(line)
            self._last_filter_sig = None
            self._apply_filter()
            return
        prev_tail_rid = None
        prior_lines = []
        if filtered and self.buffer.lines and line_level(lines[0]) is None:
            prev_tail_rid = self.buffer.lines[-1][0]
            if prev_tail_rid != self._last_matched_record_id:
                prior_lines = self.buffer.tail_record_lines(prev_tail_rid)
        entries = [self.buffer.append(line) for line in lines]
        self._last_filter_sig = None
        if not filtered:
            shown = [line for _rid, _level, line in entries]
            self._last_matched_record_id = self.buffer._record_id
        else:
            batch_matched = {
                rid for rid, level, line in entries
                if level >= min_level and (not text or text in line.lower())
            }
            if prev_tail_rid is not None and prev_tail_rid == self._last_matched_record_id:
                batch_matched.add(prev_tail_rid)
            shown = []
            if prev_tail_rid is not None and prev_tail_rid in batch_matched and prior_lines:
                shown.extend(prior_lines)
            shown.extend(line for rid, _level, line in entries if rid in batch_matched)
            if batch_matched:
                self._last_matched_record_id = max(self._last_matched_record_id, max(batch_matched))
        if shown:
            # One appendPlainText call per poll: a single layout update for the batch.
            self.view.appendPlainText("\n".join(shown))
        if follow:
            self.scroll_to_tail()
        self._update_status()

    # --- view state ---------------------------------------------------------------

    def _at_tail(self) -> bool:
        bar = self.view.verticalScrollBar()
        return bar.value() >= bar.maximum() - 2

    def scroll_to_tail(self, *, animate: bool = False) -> None:
        target = self.view.verticalScrollBar().maximum()
        if animate:
            scroll_to_smooth(self.view, target)
        else:
            self.view.verticalScrollBar().setValue(target)
        self.view.horizontalScrollBar().setValue(0)

    def _sync_tail_button(self, *_args) -> None:
        show = (not self.view.document().isEmpty()) and (not self._at_tail())
        if show:
            self._position_tail_button()
        self.tail_button.setVisible(show)

    def _sync_empty_state(self) -> None:
        is_empty_view = self.view.document().isEmpty()
        if not is_empty_view:
            self._empty_overlay.hide()
            return
        if len(self.buffer) > 0 and self.is_filtered():
            self._empty_title.setText(QCoreApplication.translate("LogPage", "No matching logs"))
            self._empty_hint.setText(
                QCoreApplication.translate("LogPage", "Adjust the level or search filter to see entries.")
            )
            self._clear_filter_btn.show()
        else:
            self._empty_title.setText(QCoreApplication.translate("LogPage", "No log entries yet"))
            self._empty_hint.setText(_t("Waiting for ok-script.log"))
            self._clear_filter_btn.hide()
        self._empty_overlay.setGeometry(self._view_container.rect())
        self._empty_overlay.show()
        self._empty_overlay.raise_()

    def _update_status(self) -> None:
        shown_count = 0 if self.view.document().isEmpty() else self.view.blockCount()
        self.lines_pill.setText(
            f"{shown_count}/{len(self.buffer)} {QCoreApplication.translate('LogPage', 'lines')}"
        )
        self.warn_pill.setVisible(self.buffer.warn_count > 0)
        if self.buffer.warn_count > 0:
            self.warn_pill.setText(f"WARN {self.buffer.warn_count}")
        self.error_pill.setVisible(self.buffer.error_count > 0)
        if self.buffer.error_count > 0:
            self.error_pill.setText(f"ERROR {self.buffer.error_count}")
        self.status_label.setText(str(self.log_file))
        self._sync_empty_state()
        self._sync_tail_button()

    def is_word_wrap(self) -> bool:
        return self.view.lineWrapMode() == QPlainTextEdit.LineWrapMode.WidgetWidth

    def set_word_wrap(self, enabled: bool) -> None:
        enabled = bool(enabled)
        self.config["word_wrap"] = enabled
        mode = QPlainTextEdit.LineWrapMode.WidgetWidth if enabled else QPlainTextEdit.LineWrapMode.NoWrap
        self.view.setLineWrapMode(mode)
        if self.wrap_button.isChecked() != enabled:
            self.wrap_button.blockSignals(True)
            self.wrap_button.setChecked(enabled)
            self.wrap_button.blockSignals(False)
        self._position_tail_button()

    def toggle_word_wrap(self) -> None:
        self.set_word_wrap(not self.is_word_wrap())

    def toggle_pause(self) -> None:
        self._paused = not self._paused
        self.pause_button.setText(_t("Resume") if self._paused else _t("Pause"))
        self.pause_button.set_icon("play" if self._paused else "pause")
        self.paused_banner.setVisible(self._paused)
        if not self._paused:
            self.poll()

    def clear(self) -> None:
        self.buffer.clear()
        self._pending = ""
        self._last_matched_record_id = -1
        self._last_filter_sig = None
        self.view.clear()
        self._update_status()
        show_toast(
            self,
            QCoreApplication.translate("LogPage", "View cleared. Log files on disk are kept."),
            tone="neutral",
        )
