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

from PySide6.QtCore import QCoreApplication, QTimer, Qt
from PySide6.QtGui import QFont, QKeySequence, QShortcut, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPlainTextEdit, QVBoxLayout, QWidget

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.feedback import Pill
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


class LogHighlighter(QSyntaxHighlighter):
    """Colors each line by its record's level; continuation lines inherit it."""

    def __init__(self, document):
        super().__init__(document)
        self.formats = {}
        self._dirty = False
        self.refresh_colors()

    def refresh_colors(self, *, defer_if_hidden: bool = False) -> None:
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
        self.config = Config("log_window", {"level": "ALL", "filter_text": ""})
        self.log_file = Path(log_file or Path.cwd() / "logs" / "ok-script.log")
        self.buffer = LogBuffer(MAX_LINES)
        self._position = 0
        self._file_id = None
        self._decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._pending = ""
        self._paused = False
        self._loaded = False
        self._last_filter_sig = None

        self.level_tabs = TabStrip("pill", self)
        for key, text in (
            ("ALL", _t("All Levels")),
            ("INFO", "INFO+"),
            ("WARNING", "WARN+"),
            ("ERROR", "ERROR+"),
        ):
            self.level_tabs.add_tab(key, text)
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText(_t("Filter logs..."))
        self.filter_edit.setClearButtonEnabled(True)
        self.filter_edit.addAction(kit_icon("search", "text_tertiary"), QLineEdit.ActionPosition.LeadingPosition)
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

        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        header_row.addWidget(Label(QCoreApplication.translate("MainWindow", "Log"), "display", self))
        header_row.addStretch(1)
        header_row.addWidget(self.pause_button)
        header_row.addWidget(self.clear_button)
        header_row.addWidget(self.export_button)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)
        filter_row.addWidget(self.level_tabs)
        filter_row.addWidget(self.filter_edit, 1)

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
        self.highlighter = LogHighlighter(self.view.document())
        self.view.verticalScrollBar().valueChanged.connect(self._sync_tail_button)
        from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll
        install_smooth_scroll(self.view)

        self.lines_pill = Pill("0", "neutral", self, tabular=True)
        self.warn_pill = Pill("", "warning", self, tabular=True)
        self.warn_pill.setCursor(Qt.CursorShape.PointingHandCursor)
        self.warn_pill.setToolTip(_t("WARN+"))
        self.warn_pill.mousePressEvent = lambda _e: self.level_tabs.set_current("WARNING")
        self.warn_pill.hide()
        self.error_pill = Pill("", "danger", self, tabular=True)
        self.error_pill.setCursor(Qt.CursorShape.PointingHandCursor)
        self.error_pill.setToolTip(_t("ERROR+"))
        self.error_pill.mousePressEvent = lambda _e: self.level_tabs.set_current("ERROR")
        self.error_pill.hide()
        self.status_label = Label("", "caption", self)
        self.status_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        footer.addWidget(self.lines_pill)
        footer.addWidget(self.warn_pill)
        footer.addWidget(self.error_pill)
        footer.addWidget(self.status_label, 1)
        footer.addWidget(self.tail_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 14)
        layout.setSpacing(12)
        layout.addLayout(header_row)
        layout.addLayout(filter_row)
        layout.addWidget(self.view, 1)
        layout.addLayout(footer)
        theme.install(self)
        theme.changed.connect(lambda: self.highlighter.refresh_colors(defer_if_hidden=not self.isVisible()))

        level = self.config.get("level", "ALL")
        self._level_key = level if level in ("ALL", "INFO", "WARNING", "ERROR") else "ALL"
        self.level_tabs.set_current(self._level_key)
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

    def _on_level_tab_changed(self, key: str) -> None:
        self._level_key = key if key in LEVELS else "ALL"
        self._filter_timer.start()

    def _on_filter_changed(self, *_args) -> None:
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
        text = self.buffer.filtered_text(self.min_level(), query)
        self.view.setUpdatesEnabled(False)
        try:
            self.view.setPlainText(text)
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
        shown = []
        for line in lines:
            _record, level, line = self.buffer.append(line)
            if not filtered or (level >= min_level and (not text or text in line.lower())):
                shown.append(line)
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
        self.tail_button.setVisible(not self._at_tail())

    def _update_status(self) -> None:
        self.lines_pill.setText(
            f"{self.view.blockCount()}/{len(self.buffer)} {QCoreApplication.translate('LogPage', 'lines')}"
        )
        self.warn_pill.setVisible(self.buffer.warn_count > 0)
        if self.buffer.warn_count > 0:
            self.warn_pill.setText(f"WARN {self.buffer.warn_count}")
        self.error_pill.setVisible(self.buffer.error_count > 0)
        if self.buffer.error_count > 0:
            self.error_pill.setText(f"ERROR {self.buffer.error_count}")
        self.status_label.setText(str(self.log_file))

    def toggle_pause(self) -> None:
        self._paused = not self._paused
        self.pause_button.setText(_t("Resume") if self._paused else _t("Pause"))
        self.pause_button.set_icon("play" if self._paused else "pause")
        if not self._paused:
            self.poll()

    def clear(self) -> None:
        self.buffer.clear()
        self._pending = ""
        self.view.clear()
        self._update_status()
