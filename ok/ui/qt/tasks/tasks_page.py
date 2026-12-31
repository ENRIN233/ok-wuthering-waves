"""The Tasks page: a task list beside the selected task's details.

The list groups one-time ("On-demand") tasks and trigger tasks into
sections, each scrolling on its own; they collapse only in the All view.
Every one-time row has its own run button and every trigger row its own
switch, so nothing needs a select-then-start double click; clicking a row
opens its settings. Tabs above the list filter by kind and by the tasks'
``group_name``; the last selected tab is remembered across starts.
"""

import re
import threading
import time

from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import (QAbstractItemView, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QMenu,
                               QPushButton, QScrollArea, QSizePolicy, QSplitter, QSplitterHandle,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ok import Logger, og
from ok.ui.qt.Communicate import communicate
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card
from ok.ui.qt.kit.dialogs import Dialog
from ok.ui.qt.kit.feedback import Pill, StatusDot
from ok.ui.qt.kit.icons import icon as kit_icon, tinted_icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import (AnimatedStackedWidget, CollapsiblePane, PAGE_FADE_DURATION,
                                   PAGE_HEAVY_FADE_DURATION, RotatingChevron, SlidingIndicator,
                                   _snapshot_widget_transparent, paint_rounded)
from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll
from ok.ui.qt.kit.spring import SPRING_MICRO, Spring, should_skip_motion
from ok.ui.qt.kit.switch import Switch
from ok.ui.qt.kit.table import Table
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import set_style_property, theme
from ok.ui.qt.shell.nav_icons import FALLBACK, nav_icon
from ok.ui.qt.shell.run_bar import format_elapsed, game_display_name
from ok.ui.qt.tasks.config_form import ConfigForm
from ok.ui.qt.widget.UpdateConfigWidgetItem import value_to_string
from ok.util.config import Config

logger = Logger.get_logger(__name__)


LIST_WIDTH = 372
ROW_HEIGHT = 58
TRIGGER_LIST_MAX_HEIGHT = 4 * ROW_HEIGHT

KIND_ALL = "all"
KIND_ONETIME = "onetime"
KIND_TRIGGER = "trigger"
GROUP_PREFIX = "group:"


def _t(context: str, text: str) -> str:
    return QCoreApplication.translate(context, text)


def _app_tr(text):
    return og.app.tr(text) if og.app is not None and text else (text or "")


def _instruction_html(instructions: str) -> str:
    # Keep quoted attributes, comments and stylesheet contents intact.
    attributes = r"""(?:[^<>"']|"[^"]*"|'[^']*')*"""
    parts = re.split(
        rf"(<!--.*?-->|<style\b{attributes}>.*?</style\s*>|<script\b{attributes}>.*?</script\s*>"
        rf"|</?[a-z]{attributes}>|<![^<>]*>)",
        instructions,
        flags=re.IGNORECASE | re.DOTALL,
    )
    in_anchor = False
    for index, part in enumerate(parts):
        if index % 2:
            if re.match(r"</?a(?=[\s/>])", part, flags=re.IGNORECASE):
                in_anchor = not (part.startswith("</") or part.endswith("/>"))
            continue
        if not in_anchor:
            part = re.sub(r'(https?://[^\s<>"]+)', r'<a href="\1">\1</a>', part)
        parts[index] = re.sub(r"\r\n?|\n", "<br>", part)
    return "".join(parts)


# --- task actions -----------------------------------------------------------------

def start_task(task, parent: QWidget) -> None:
    """Run (or resume) a one-time task, confirming its first-run alert once."""

    if task.enabled and task.paused:
        logger.info(f"resume paused task {task}")
        task.unpause()
        return
    if task.first_run_alert and not task.config.get('_first_run_alert'):
        dialog = Dialog(parent, _app_tr('Alert'), _app_tr(task.first_run_alert), ok_text=_app_tr('Confirm'),
                        cancel_text=_app_tr('Cancel'))
        dialog.message_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        accepted = dialog.exec()
        dialog.deleteLater()
        if not accepted:
            return
        task.config['_first_run_alert'] = task.first_run_alert
    og.app.start_controller.start(task)


def _start_controller():
    app = getattr(og, 'app', None)
    return getattr(app, 'start_controller', None)


def start_pending(task) -> bool:
    """Whether ``task`` was started and waits for the game to launch."""

    is_pending = getattr(_start_controller(), 'is_task_pending', None)
    return callable(is_pending) and is_pending(task) is True


def task_active(task) -> bool:
    """Whether the task's button should stop it: enabled and not paused, or waiting for the game."""

    return bool(task.enabled and not task.paused) or start_pending(task)


def stop_task(task) -> None:
    controller = _start_controller()
    if start_pending(task):
        controller.cancel_task(task)
    task.disable()
    task.unpause()


def set_trigger_enabled(task, enabled: bool) -> None:
    if enabled:
        threading.Thread(target=task.enable, name="TaskEnable", daemon=True).start()
    else:
        task.disable()


def task_status(task, executor):
    """``(text, tone, tooltip)`` for a one-time task's status pill, or ``None`` when idle."""

    if not task.enabled:
        if start_pending(task):
            tooltip = _t("RunBar", "Launching {name}").format(name=game_display_name(getattr(og, 'config', None)))
            return _t("TasksPage", "Queued"), "accent", tooltip
        return None
    if task.paused:
        return _t("TasksPage", "Paused"), "warning", ""
    if task.running:
        return _t("TaskTab", "Running"), "success", ""
    tooltip = ""
    if waiting_for := executor.waiting_for_task(task):
        tooltip = _t("TaskCard", "Waiting for {task_name} task to be completed").format(
            task_name=_app_tr(waiting_for.name))
    return _t("TasksPage", "Queued"), "accent", tooltip


def _category_tint(source, key, fallback=None):
    config = getattr(og, 'config', None) or {}
    colors = config.get('task_category_colors', {})
    color = colors.get(key, colors.get(fallback))
    if source is None or color is None:
        return source
    qicon = kit_icon(source) if isinstance(source, str) else source
    return tinted_icon(qicon, color)


def task_icon(task, is_trigger=False):
    """A QIcon or bundled icon name for the task, or ``None`` for a monogram."""

    source = getattr(task, 'icon', None)
    if source is None:
        return None
    resolved = nav_icon(source, trim_transparent=True)
    if resolved == FALLBACK:
        return None
    kind = KIND_TRIGGER if is_trigger else KIND_ONETIME
    group = getattr(task, 'group_name', None)
    return _category_tint(resolved, GROUP_PREFIX + group if group else kind, kind)


def task_category_icon(key, fallback=None):
    """Resolve app-provided category artwork, keeping the default kit icons."""

    config = getattr(og, 'config', None) or {}
    if key.startswith(GROUP_PREFIX):
        source = fallback
    else:
        source = config.get('task_category_icons', {}).get(key, fallback)
    resolved = nav_icon(source, trim_transparent=True) if source is not None else None
    return _category_tint(resolved, key)


def split_leading_symbol(name: str):
    """Split a leading emoji or symbol off a task name: ``("📅", "Daily Task")``.

    Apps often prefix task names with an emoji; it becomes the row's tile.
    """

    name = name.strip()
    head, _, rest = name.partition(" ")
    if head and rest and not any(char.isalnum() for char in head):
        return head, rest.strip()
    return None, name


def display_name(task) -> str:
    return split_leading_symbol(_app_tr(task.name))[1]


def monogram(name: str) -> str:
    words = [word for word in name.replace('_', ' ').split() if word]
    if not words:
        return "?"
    if len(words) == 1 or not words[0][:1].isascii():
        return words[0][:2].upper() if words[0][:1].isascii() else words[0][:1]
    return (words[0][0] + words[1][0]).upper()


def visible_tasks(executor, task_manager=None):
    """``(onetime, triggers)`` shown on the page; imported scripts keep their own pages."""

    imported = set()
    if task_manager is not None:
        imported = {entry.get('script_name') for entry in task_manager.imported_scripts.values()}

    def shown(task):
        return getattr(task, 'visible', True) and getattr(task, 'group_name', None) not in imported - {None}

    return [t for t in executor.onetime_tasks if shown(t)], [t for t in executor.trigger_tasks if shown(t)]


def task_groups(tasks):
    """Ordered ``{group_name: group_icon}`` for tasks that declare a group."""

    groups = {}
    for task in tasks:
        name = getattr(task, 'group_name', None)
        if name and name not in groups:
            groups[name] = getattr(task, 'group_icon', None)
    return groups


def matches_filter(task, key: str, is_trigger: bool) -> bool:
    if key == KIND_ALL:
        return True
    if key == KIND_ONETIME:
        return not is_trigger
    if key == KIND_TRIGGER:
        return is_trigger
    if key.startswith(GROUP_PREFIX):
        return getattr(task, 'group_name', None) == key[len(GROUP_PREFIX):]
    return True


# --- list -------------------------------------------------------------------------

class TaskIconTile(QLabel):
    """The task's own icon or monogram, without a background tile."""

    def __init__(self, task, size: int = 36, parent=None, *, is_trigger=False):
        super().__init__(parent)
        self.setObjectName("taskTile")
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._task = task
        self._is_trigger = is_trigger
        self._glyph = round(size * 0.78)
        theme.changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        source = task_icon(self._task, self._is_trigger)
        if source is None:
            symbol, name = split_leading_symbol(_app_tr(self._task.name))
            if symbol:
                font = self.font()
                font.setPixelSize(int(self._glyph * 0.85))
                self.setFont(font)
            self.setText(symbol or monogram(name))
            return
        qicon = source if not isinstance(source, str) else kit_icon(source, "text_secondary")
        self.setPixmap(qicon.pixmap(QSize(self._glyph, self._glyph), self.devicePixelRatioF()))


class TaskRow(QFrame):
    """One task: tile, name, description, status and its run button or switch."""

    picked = Signal(object)
    navigate_requested = Signal(int)

    def __init__(self, task, is_trigger: bool, parent=None):
        super().__init__(parent)
        self.task = task
        self.is_trigger = is_trigger
        self._last_refresh_key = None
        self._press_p = 0.0
        self.setFixedHeight(ROW_HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setProperty("selected", False)
        self._press_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_press_step, owner=self)

        self.tile = TaskIconTile(task, is_trigger=is_trigger)
        self._name = display_name(task)
        self._description = _app_tr(getattr(task, 'description', '') or '')
        self.name_label = Label(self._name, "strong")
        self.description_label = Label("", "caption")
        # Only hide: showing a widget before it has a parent opens it as a
        # top-level window, which flashes on screen while the page is built.
        if not self._description:
            self.description_label.hide()
        # Elided labels must not ask for their full text width, or the row's
        # button or switch is pushed out of view.
        for label in (self.name_label, self.description_label):
            label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            label.setMinimumWidth(1)
        self.status_pill = Pill("", "neutral")
        self.status_pill.hide()
        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.setSpacing(2)
        text.addStretch(1)
        text.addWidget(self.name_label)
        text.addWidget(self.description_label)
        text.addStretch(1)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(12)
        layout.addWidget(self.tile)
        layout.addLayout(text, 1)
        layout.addWidget(self.status_pill)

        if is_trigger:
            self.switch = Switch()
            self.switch.setToolTip(_app_tr(task.name))
            self.switch.toggled.connect(lambda on: set_trigger_enabled(self.task, on))
            layout.addWidget(self.switch)
            self.action_button = None
        else:
            self.switch = None
            self.action_button = Button(icon="play", variant="secondary", size="small")
            self.action_button.setFixedSize(32, 32)
            self.action_button.clicked.connect(self._on_action)
            layout.addWidget(self.action_button)
        self.refresh()

    def set_selected(self, selected: bool) -> None:
        set_style_property(self, "selected", selected)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._elide_description()

    def _elide_description(self) -> None:
        for label, text in ((self.name_label, self._name), (self.description_label, self._description)):
            width = max(40, label.width())
            elided = QFontMetrics(label.font()).elidedText(text, Qt.TextElideMode.ElideRight, width)
            label.setText(elided)
            label.setToolTip(text if elided != text else "")

    def _on_press_step(self, value: float) -> None:
        self._press_p = float(value)
        self.update()

    def refresh(self) -> None:
        task = self.task
        if self.is_trigger:
            refresh_key = (bool(task.enabled),)
            if refresh_key == self._last_refresh_key:
                return
            self._last_refresh_key = refresh_key
            if self.switch.isChecked() != bool(task.enabled):
                self.switch.blockSignals(True)
                self.switch.setChecked(bool(task.enabled))
                self.switch.blockSignals(False)
            return
        status = task_status(task, og.executor)
        running = task_active(task)
        refresh_key = (status, running, bool(task.enabled), bool(task.paused))
        if refresh_key == self._last_refresh_key:
            return
        self._last_refresh_key = refresh_key
        self.status_pill.setVisible(status is not None)
        if status is not None:
            text, tone, tooltip = status
            self.status_pill.setText(text)
            self.status_pill.set_tone(tone)
            self.status_pill.setToolTip(tooltip)
        running = task_active(task)
        self.action_button.set_icon("stop" if running else "play")
        self.action_button.set_variant("secondary")
        if running:
            self.action_button.setToolTip(_t("TaskCard", "Stop"))
        elif task.enabled and task.paused:
            self.action_button.setToolTip(_t("TaskCard", "Resume"))
        else:
            self.action_button.setToolTip(_t("TaskCard", "Start"))

    def _on_action(self) -> None:
        task = self.task
        if task_active(task):
            stop_task(task)
        else:
            start_task(task, self)
        self.refresh()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if self._press_p < 0.55:
                self._press_spring.snap(0.55, notify=False)
                self._press_p = 0.55
                self.update()
            self._press_spring.set_target(1.0)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._press_spring.set_target(1.0 if self.rect().contains(event.position().toPoint()) else 0.0)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._press_spring.set_target(0.0)
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.picked.emit(self.task)
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._press_spring.set_target(0.0)

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if key == Qt.Key.Key_Up:
            self.navigate_requested.emit(-1)
            event.accept()
            return
        if key == Qt.Key.Key_Down:
            self.navigate_requested.emit(1)
            event.accept()
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.picked.emit(self.task)
            event.accept()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self._press_p > 0.01:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            dark = theme.is_dark()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, round((40 if dark else 20) * self._press_p)))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 9.5, 9.5)
            painter.end()


class _TaskRowsCanvas(QWidget):
    """Scroll contents hosting task rows and painting a fluid selection pill underneath."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("scrollContents")
        self.indicator = SlidingIndicator(self, self._rect_for)
        theme.changed.connect(self.update)

    def _rect_for(self, row: QWidget) -> QRectF:
        return QRectF(QRect(row.mapTo(self, QPoint(0, 0)), row.size()))

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        rect = self.indicator.rect()
        if rect is None or rect.isEmpty():
            return
        accent = theme.color("accent")
        dark = theme.is_dark()
        fill = QColor(accent)
        fill.setAlphaF(0.14 if dark else 0.10)
        border = QColor(accent)
        border.setAlphaF(0.18 if dark else 0.14)
        paint_rounded(self, rect, 10, fill, border, specular=0.0)


class _SectionCollapsiblePane(CollapsiblePane):
    """CollapsiblePane that measures a QScrollArea via the owning section's height provider."""

    def __init__(self, content: QWidget, *, height_provider=None, **kwargs):
        self._height_provider = height_provider
        super().__init__(content, **kwargs)

    def _measure_content_height(self) -> int:
        if callable(self._height_provider):
            measured = self._height_provider()
            if measured is not None and measured > 0:
                return int(measured)
        return super()._measure_content_height()


class TaskSection(Card):
    """A collapsible card listing task rows; the rows scroll inside it."""

    toggled = Signal(bool)
    pane_settled = Signal(bool)

    def __init__(self, title: str, icon_name, parent=None):
        super().__init__(parent)
        self.rows = []
        self.shown = 0
        self._expanded = True
        self._collapsible = True
        self._icon_name = icon_name
        self._pane_target_cap = None
        self.header = QPushButton(self)
        self.header.setObjectName("sectionHeader")
        self.header.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header.setFixedHeight(46)
        self.header.clicked.connect(self._on_header_clicked)
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(20, 20)
        self.title_label = Label(title, "strong")
        self.count_label = Label("", "chip")
        self.chevron = RotatingChevron(expanded=True, parent=self.header)
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(14, 0, 14, 0)
        header_layout.setSpacing(10)
        for widget in (self.icon_label, self.title_label, self.count_label):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            header_layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)
        header_layout.addStretch(1)
        header_layout.addWidget(self.chevron)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        install_smooth_scroll(self.scroll)
        self._canvas = _TaskRowsCanvas()
        self.rows_layout = QVBoxLayout(self._canvas)
        self.rows_layout.setContentsMargins(6, 6, 6, 6)
        self.rows_layout.setSpacing(2)
        self.rows_layout.addStretch(1)
        self.scroll.setWidget(self._canvas)

        self.pane = _SectionCollapsiblePane(
            self.scroll,
            expanded=True,
            use_snapshot=True,
            height_provider=self._measure_pane_height,
            parent=self,
        )
        self.pane.settled.connect(self.pane_settled.emit)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.header)
        layout.addWidget(self.pane, 1)
        theme.changed.connect(self._refresh_icons)
        self._refresh_icons()

    def _measure_pane_height(self) -> int:
        if self._pane_target_cap is not None:
            return max(1, min(self.content_height(), self._pane_target_cap))
        if self.scroll.isVisible() and self.scroll.height() > 0 and not self.is_expanded():
            return self.scroll.height()
        return max(1, self.content_height())

    def set_pane_target_cap(self, cap: int | None) -> None:
        self._pane_target_cap = cap

    def is_animating(self) -> bool:
        return self.pane._spring.is_running()

    def set_rows(self, rows) -> None:
        self._canvas.indicator.set_item(None, animate=False)
        for row in self.rows:
            self.rows_layout.removeWidget(row)
            row.setParent(None)
            row.deleteLater()
        self.rows = list(rows)
        for row in self.rows:
            self.rows_layout.insertWidget(self.rows_layout.count() - 1, row)
        self.shown = len(self.rows)
        self.count_label.setText(str(len(self.rows)))

    def set_selected_row(self, row, *, animate: bool = True) -> None:
        self._canvas.indicator.set_item(row, animate=animate)

    def set_count_text(self, text: str) -> None:
        if self.count_label.text() != text:
            self.count_label.setText(text)

    def set_title(self, title: str, icon_name) -> None:
        if self.title_label.text() == title and self._icon_name == icon_name:
            return
        self.title_label.setText(title)
        self._icon_name = icon_name
        self._refresh_icons()

    def is_expanded(self) -> bool:
        return self._expanded or not self._collapsible

    def set_expanded(self, expanded: bool, *, animate: bool = True) -> None:
        if expanded == self._expanded:
            return
        self._expanded = expanded
        if expanded:
            self.setMaximumHeight(16777215)
        self._update_expansion(animate=animate)
        self.toggled.emit(expanded)

    def set_collapsible(self, collapsible: bool) -> None:
        """A section that cannot collapse stays open and hides its chevron;
        its own collapsed state returns when it becomes collapsible again."""

        if self._collapsible == collapsible:
            return
        self._collapsible = collapsible
        self.header.setCursor(Qt.CursorShape.PointingHandCursor if collapsible else Qt.CursorShape.ArrowCursor)
        self.chevron.setVisible(collapsible)
        self._update_expansion(animate=False)

    def _update_expansion(self, *, animate: bool = True) -> None:
        expanded = self.is_expanded()
        set_style_property(self.header, "collapsed", not expanded)
        self.chevron.set_expanded(expanded, animate=animate)
        self.pane.set_expanded(expanded, animate=animate)

    def _on_header_clicked(self) -> None:
        if self._collapsible:
            self.set_expanded(not self._expanded)

    def content_height(self) -> int:
        count = self.shown
        margins = self.rows_layout.contentsMargins()
        return count * ROW_HEIGHT + margins.top() + margins.bottom() + self.rows_layout.spacing() * max(0, count - 1)

    def _refresh_icons(self) -> None:
        dpr = self.devicePixelRatioF()
        source = nav_icon(self._icon_name, trim_transparent=True)
        icon = kit_icon(source, "text", 1.8) if isinstance(source, str) else source
        self.icon_label.setPixmap(icon.pixmap(QSize(20, 20), dpr))


# --- detail -----------------------------------------------------------------------

class _SurfaceStackedWidget(AnimatedStackedWidget):
    """Align crossfade backdrop with TaskDetail's surface card instead of window background."""

    def animate_current(self) -> None:
        self._settle_page_only()
        page = self.currentWidget()
        if self._uses_fade(None, page):
            rect = self.contentsRect()
            if (self._duration > 0 and not should_skip_motion(self)
                    and self._can_transition_page(page) and rect.width() > 0 and rect.height() > 0):
                dpr = max(1.0, float(self.devicePixelRatioF()))
                bg_pix = QPixmap(max(1, round(rect.width() * dpr)), max(1, round(rect.height() * dpr)))
                bg_pix.setDevicePixelRatio(dpr)
                bg_pix.fill(theme.color("surface"))
                self._enter_crossfade(bg_pix, rect)
            return
        self._enter(self._sign)

    def setCurrentIndex(self, index: int) -> None:
        previous = self.currentIndex()
        if index == previous or not 0 <= index < self.count():
            super(AnimatedStackedWidget, self).setCurrentIndex(index)
            return
        prev_page = self.widget(previous) if previous >= 0 else None
        next_page = self.widget(index)
        use_fade = self._uses_fade(prev_page, next_page)
        out_pix = None
        out_render_ms = 0.0
        was_animating = self.is_animating()
        rect = self.contentsRect()
        if (use_fade and previous >= 0 and self._duration > 0 and not should_skip_motion(self)
                and self._can_transition_page(prev_page) and self._can_transition_page(next_page)
                and rect.width() > 0 and rect.height() > 0):
            if was_animating:
                out_pix = self._overlay.capture_current(rect.size())
            else:
                t0 = time.perf_counter()
                out_pix = _snapshot_widget_transparent(prev_page, rect.size(), fill=theme.color("surface"))
                out_render_ms = (time.perf_counter() - t0) * 1000.0
                if out_pix is not None:
                    self._store_page_snap(prev_page, out_pix, rect.size(), out_render_ms)
        carry_vel = self._spring.velocity if self._spring.is_running() else 0.0
        self._settle_page_only()
        super(AnimatedStackedWidget, self).setCurrentIndex(index)
        if previous >= 0:
            if use_fade:
                if out_pix is not None:
                    prev_heavy = prev_page is not None and (
                        bool(prev_page.property("cache_snapshot")) or out_render_ms >= 8.0
                    )
                    self._enter_crossfade(out_pix, rect, heavy=prev_heavy)
            else:
                horizontal = self._orientation == Qt.Orientation.Horizontal
                sign = -1 if horizontal and index < previous else 1
                self._enter(sign, carry_vel=carry_vel)

    def _enter_crossfade(self, out_pix: QPixmap, rect: QRect, *, heavy: bool = False) -> None:
        page = self.currentWidget()
        if not self._can_transition_page(page) or should_skip_motion(self):
            return
        if rect.width() <= 0 or rect.height() <= 0:
            return
        if page.size() != rect.size():
            page.resize(rect.size())
        in_render_ms = 0.0
        in_pix = self._take_cached_page_snap(page, rect.size())
        if in_pix is None:
            lay = page.layout()
            if lay is not None:
                lay.activate()
            t0 = time.perf_counter()
            in_pix = _snapshot_widget_transparent(page, rect.size(), fill=theme.color("surface"))
            in_render_ms = (time.perf_counter() - t0) * 1000.0
        if in_pix is None:
            return
        self._page = page
        self._masked_page = page
        page.setMask(QRegion(-1, -1, 1, 1))
        self._overlay.set_crossfade(out_pix, in_pix, rect, clip_radius=self._clip_radius())
        if self._page is not page:
            return
        is_heavy = heavy or bool(page.property("cache_snapshot")) or in_render_ms >= 8.0
        self._fade.start(duration_ms=PAGE_HEAVY_FADE_DURATION if is_heavy else PAGE_FADE_DURATION)


class _AccentSplitterHandle(QSplitterHandle):
    """Splitter handle revealing a subtle vertical accent bar on hover or drag."""

    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)
        self._hovered = False
        self._dragging = False
        self.setCursor(Qt.CursorShape.SplitHCursor)
        theme.changed.connect(self.update)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._dragging:
            self._dragging = False
            self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:
        if not self._hovered and not self._dragging:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        accent = QColor(theme.color("accent"))
        accent.setAlphaF(0.75 if self._dragging else 0.45)
        bar_w = 3.0
        pad_y = min(24.0, self.height() * 0.12)
        bar_h = max(24.0, self.height() - pad_y * 2.0)
        bar_rect = QRectF((self.width() - bar_w) / 2.0, (self.height() - bar_h) / 2.0, bar_w, bar_h)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        painter.drawRoundedRect(bar_rect, bar_w / 2.0, bar_w / 2.0)
        painter.end()


class _AccentSplitter(QSplitter):
    def createHandle(self):
        return _AccentSplitterHandle(self.orientation(), self)


class TaskDetail(QWidget):
    """The selected task: header, status, actions, settings and live info."""

    WRAP_BREAKPOINT = 420

    def __init__(self, parent=None):
        super().__init__(parent)
        self.task = None
        self.is_trigger = False
        self.form = None
        self._last_status_tone = object()
        self._last_info_snapshot = None
        self._was_running = False
        self._actions_wrapped = False
        theme.changed.connect(self._on_theme_changed)

        self.card = Card()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.card)

        self.title_label = Label("", "title")
        self.title_label.setWordWrap(True)
        self.description_label = Label("", "secondary", word_wrap=True)
        self.status_dot = StatusDot("neutral")
        self.status_label = Label("", "caption", tabular=True)
        self.status_row = QWidget()
        status_layout = QHBoxLayout(self.status_row)
        status_layout.setContentsMargins(0, 2, 0, 0)
        status_layout.setSpacing(6)
        status_layout.addWidget(self.status_dot)
        status_layout.addWidget(self.status_label, 1)
        self.status_row.hide()

        self.reset_button = Button(_t("ConfigCard", "Reset Config"), "reset", "subtle", "small")
        self.reset_button.clicked.connect(self.reset_config)
        self.more_button = Button(icon="more", variant="subtle")
        self.more_button.setToolTip(_t("TasksPage", "More actions"))
        self.more_menu = QMenu(self.more_button)
        self.instructions_action = self.more_menu.addAction(
            kit_icon("info", "text_secondary"), _t("TaskCard", "Instructions"), self.show_instructions
        )
        self.edit_action = self.more_menu.addAction(
            kit_icon("pen", "text_secondary"), _t("TaskCard", "Edit"), self.edit_task
        )
        self.shortcut_action = self.more_menu.addAction(
            _t("ConfigCard", "Add Start Menu Shortcut"), self._create_shortcut
        )
        self.more_button.clicked.connect(lambda: self.more_menu.exec(
            self.more_button.mapToGlobal(self.more_button.rect().bottomLeft())))
        self.pause_button = Button(_t("TaskCard", "Pause"), "pause")
        self.pause_button.clicked.connect(lambda: self.task and self.task.pause())
        self.stop_button = Button(_t("TaskCard", "Stop"), "stop", "danger")
        self.stop_button.clicked.connect(lambda: self.task and stop_task(self.task))
        self.run_button = Button(_t("TasksPage", "Run task"), "play", "primary")
        self.run_button.clicked.connect(lambda: self.task and start_task(self.task, self))
        self.trigger_label = Label(_t("TaskCard", "Enabled"), "secondary")
        self.trigger_switch = Switch()
        self.trigger_switch.toggled.connect(lambda on: self.task and set_trigger_enabled(self.task, on))

        self._actions_widget = QWidget()
        actions = QHBoxLayout(self._actions_widget)
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(8)
        for widget in (self.more_button, self.pause_button, self.stop_button, self.run_button,
                       self.trigger_label, self.trigger_switch):
            actions.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)

        header = QVBoxLayout()
        header.setSpacing(10)
        self._top_grid = QGridLayout()
        self._top_grid.setContentsMargins(0, 0, 0, 0)
        self._top_grid.setHorizontalSpacing(12)
        self._top_grid.setVerticalSpacing(8)
        self._top_grid.setColumnStretch(0, 1)
        self._top_grid.addWidget(self.title_label, 0, 0, Qt.AlignmentFlag.AlignVCenter)
        self._top_grid.addWidget(self._actions_widget, 0, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        header.addLayout(self._top_grid)
        header.addWidget(self.description_label)
        header.addWidget(self.status_row)

        self.tabs = TabStrip("underline")
        self.tabs.add_tab("settings", _t("TasksPage", "Settings"), icon="gear")
        self.tabs.add_tab("info", _t("TaskTab", "Info"), icon="file")
        self.tabs.current_changed.connect(self._show_tab)
        # Reset belongs to the settings it resets, so it sits on the tab row.
        self.tabs.layout().addWidget(self.reset_button, 0, Qt.AlignmentFlag.AlignVCenter)

        self.form_scroll = QScrollArea()
        self.form_scroll.setWidgetResizable(True)
        self.form_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.form_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        install_smooth_scroll(self.form_scroll)
        self.info_table = Table(0, 2)
        self.info_table.setHorizontalHeaderLabels([_t("TaskTab", "Info"), _t("TaskTab", "Value")])
        self.info_table.verticalHeader().hide()
        self.info_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.info_table.horizontalHeader().setStretchLastSection(True)
        # Left-aligned headers line up with the padded cell text below them.
        self.info_table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.info_table.verticalHeader().setDefaultSectionSize(40)
        self.info_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.info_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.pages = _SurfaceStackedWidget(Qt.Orientation.Horizontal)
        self.pages.addWidget(self.form_scroll)
        self.pages.addWidget(self.info_table)

        self.placeholder = Label(_t("TasksPage", "Select a task to see its settings."), "secondary")
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)
        layout.addLayout(header)
        layout.addWidget(self.tabs)
        layout.addWidget(self.pages, 1)
        layout.addWidget(self.placeholder, 1)
        self._set_has_task(False)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_header_wrap()

    def _update_header_wrap(self) -> None:
        wrap = 0 < self.width() < self.WRAP_BREAKPOINT
        if wrap == self._actions_wrapped:
            return
        self._actions_wrapped = wrap
        self._top_grid.removeWidget(self.title_label)
        self._top_grid.removeWidget(self._actions_widget)
        if wrap:
            self._top_grid.addWidget(self.title_label, 0, 0, 1, 2)
            self._top_grid.addWidget(
                self._actions_widget, 1, 0, 1, 2, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            )
        else:
            self._top_grid.addWidget(self.title_label, 0, 0, Qt.AlignmentFlag.AlignVCenter)
            self._top_grid.addWidget(
                self._actions_widget, 0, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )

    def _set_has_task(self, has_task: bool) -> None:
        for widget in (self.title_label, self.description_label, self.tabs, self.pages, self._actions_widget):
            widget.setVisible(has_task)
        self.placeholder.setVisible(not has_task)
        if not has_task:
            for widget in (self.reset_button, self.more_button, self.pause_button, self.stop_button,
                           self.run_button, self.trigger_label, self.trigger_switch, self.status_row):
                widget.hide()

    def _on_theme_changed(self) -> None:
        self._last_status_tone = object()
        self.refresh()

    def show_task(self, task, is_trigger: bool) -> None:
        switching = self.task is not None and task is not None and task is not self.task and self.isVisible()
        self.task = task
        self.is_trigger = is_trigger
        self._last_info_snapshot = None
        self._set_has_task(task is not None)
        if task is None:
            return
        self.title_label.setText(display_name(task))
        description = _app_tr(getattr(task, 'description', '') or '')
        self.description_label.setText(description)
        self.description_label.setVisible(bool(description))
        if self.form is not None:
            self.form.setParent(None)
            self.form.deleteLater()
        self.form = ConfigForm(task, task.config, task.default_config, task.config_description, task.config_type)
        self.form_scroll.setWidget(self.form)
        has_instructions = bool(getattr(task, 'instructions', None))
        has_edit = bool(getattr(task, 'is_custom', False))
        has_shortcut = bool(getattr(task, 'show_create_shortcut', False))
        self.instructions_action.setVisible(has_instructions)
        self.edit_action.setVisible(has_edit)
        self.shortcut_action.setVisible(has_shortcut)
        self.more_button.setVisible(has_instructions or has_edit or has_shortcut)
        self._was_running = self._is_running(task)
        self._open_tab("info" if self._was_running else "settings")
        if switching:
            self.pages.animate_current()
        self.refresh()

    def _is_running(self, task) -> bool:
        return bool(task is not None and not self.is_trigger and task.enabled and task.running)

    def _open_tab(self, key: str) -> None:
        self.tabs.item("info").setVisible(key == "info" or self._has_info())
        self.tabs.set_current(key)
        self._show_tab(key)

    def _has_info(self) -> bool:
        return self.task is not None and (bool(self.task.info) or self._is_running(self.task))

    def refresh(self) -> None:
        task = self.task
        if task is None:
            return
        running = self._is_running(task)
        if running and not self._was_running:
            # The selected task just started: follow it on the Info tab.
            self._open_tab("info")
        self._was_running = running
        has_info = self._has_info()
        self.tabs.item("info").setVisible(has_info)
        if not has_info and self.tabs.current_key() == "info":
            self._open_tab("settings")
        self.reset_button.setVisible(self.tabs.current_key() == "settings" and bool(task.default_config)
                                     and self.form is not None and not self.form.is_empty)
        if self.pages.currentWidget() is self.info_table:
            self._fill_info()

        if self.is_trigger:
            for widget in (self.pause_button, self.stop_button, self.run_button):
                widget.hide()
            self.trigger_label.show()
            self.trigger_switch.show()
            if self.trigger_switch.isChecked() != bool(task.enabled):
                self.trigger_switch.blockSignals(True)
                self.trigger_switch.setChecked(bool(task.enabled))
                self.trigger_switch.blockSignals(False)
            self.status_row.hide()
            return

        self.trigger_label.hide()
        self.trigger_switch.hide()
        running = task.enabled and task.running and not task.paused
        pending = start_pending(task)
        self.pause_button.setVisible(running)
        self.stop_button.setVisible(bool(task.enabled) or pending)
        self.run_button.setVisible((not task.enabled or task.paused) and not pending)
        self.run_button.setText(_t("TaskCard", "Resume") if task.enabled and task.paused
                                else _t("TasksPage", "Run task"))
        status = task_status(task, og.executor)
        if status is None:
            self.status_dot.set_pulsing(False)
            self.status_row.hide()
            return
        text, tone, tooltip = status
        if running and getattr(task, 'start_time', 0):
            text = f"{text} · {_t('TaskTab', 'Time Elapsed')} {format_elapsed(time.time() - task.start_time)}"
        elif tooltip:
            text = f"{text} · {tooltip}"
        self.status_dot.set_tone(tone)
        self.status_dot.set_pulsing(bool(running and tone == "success"))
        self.status_label.setText(text)
        if tone != self._last_status_tone:
            self._last_status_tone = tone
            set_style_property(self.status_label, "tone", "" if tone == "neutral" else tone)
        self.status_row.show()

    def _show_tab(self, key: str) -> None:
        if key == "info":
            self.pages.setCurrentWidget(self.info_table)
            self._fill_info()
        else:
            self.pages.setCurrentWidget(self.form_scroll)
        if self.task is not None:
            self.reset_button.setVisible(key == "settings" and bool(self.task.default_config)
                                         and self.form is not None and not self.form.is_empty)

    def _fill_info(self) -> None:
        info = self.task.info if self.task is not None else {}
        snapshot = [(key, value_to_string(value)) for key, value in info.items()]
        if snapshot == self._last_info_snapshot:
            return
        self._last_info_snapshot = snapshot
        self.info_table.setRowCount(len(snapshot))
        for row, (key, raw_value) in enumerate(snapshot):
            for column, text in enumerate((_app_tr(key), _app_tr(raw_value))):
                item = self.info_table.item(row, column)
                if item is None:
                    item = QTableWidgetItem()
                    self.info_table.setItem(row, column, item)
                item.setText(text)
                item.setToolTip(text)

    def reset_config(self) -> None:
        if self.task is None:
            return
        self.task.config.reset_to_default()
        if self.form is not None:
            self.form.update_config()

    def _create_shortcut(self) -> None:
        if self.task is not None:
            self.task.create_shortcut()

    def edit_task(self) -> None:
        if self.task is None:
            return
        og.main_window.edit_task_tab.load_task(self.task)
        og.main_window.switch_to(og.main_window.edit_task_tab)

    def show_instructions(self) -> None:
        instructions = getattr(self.task, 'instructions', None) if self.task is not None else None
        if not instructions:
            return
        body = _instruction_html(instructions)
        dialog = Dialog(self, _app_tr(self.task.name), width=560, min_width=360, scroll_message=True)
        dialog.set_cancel_visible(False)
        label = dialog.message_label
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setOpenExternalLinks(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)

        def update_message():
            # Qt rich text takes its default link color from the application palette.
            link_color = theme.palette().link().color().name()
            label.setText(f"<style>a {{ color: {link_color}; }}</style>{body}")

        update_message()
        label.show()
        theme.changed.connect(update_message)
        try:
            dialog.exec()
        finally:
            theme.changed.disconnect(update_message)
            dialog.deleteLater()


# --- page -------------------------------------------------------------------------

class TasksPage(QWidget):
    """All visible tasks with filter tabs, a sectioned list and a detail pane.

    Subclasses show another task set by overriding :meth:`collect_tasks`.
    """

    state_name = "tasks_page"
    """Config file remembering the last selected filter tab."""

    def __init__(self, parent=None, title: str = None):
        super().__init__(parent)
        self.setObjectName("TasksPage")
        self.onetime_tasks = []
        self.trigger_tasks = []
        self.rows = {}
        self.groups = {}
        self.selected_task = None

        self.state = Config(self.state_name, {"filter": KIND_ALL, "list_width": LIST_WIDTH})
        self.filter_tabs = TabStrip()
        self.filter_tabs.current_changed.connect(self._on_filter_changed)
        # Page title lives exclusively in TitleBar.page_title_label.
        self._filter_bar = QWidget()
        top = QHBoxLayout(self._filter_bar)
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(12)
        top.addWidget(self.filter_tabs)
        top.addStretch(1)

        self.onetime_section = TaskSection(_t("TasksPage", "On-demand"), task_category_icon(KIND_ONETIME, "bolt"))
        self.trigger_section = TaskSection(_t("TasksPage", "Triggers"), task_category_icon(KIND_TRIGGER, "timer"))
        self.onetime_section.toggled.connect(lambda _on: self._layout_sections())
        self.trigger_section.toggled.connect(lambda _on: self._layout_sections())
        self.onetime_section.pane_settled.connect(lambda _on: self._layout_sections())
        self.trigger_section.pane_settled.connect(lambda _on: self._layout_sections())
        self.list_column = QVBoxLayout()
        self.list_column.setSpacing(12)
        self.list_column.addWidget(self.onetime_section, 1)
        self.list_column.addWidget(self.trigger_section, 0)
        # Takes the free height when no section does, keeping collapsed headers on top.
        self.list_column.addStretch(0)
        self.list_holder = list_holder = QWidget()
        list_holder.setMinimumWidth(260)
        list_holder.setMaximumWidth(560)
        list_holder.setLayout(self.list_column)
        self.list_column.setContentsMargins(0, 0, 0, 0)

        self.detail = TaskDetail()
        self.body_splitter = _AccentSplitter(Qt.Orientation.Horizontal)
        self.body_splitter.setChildrenCollapsible(False)
        self.body_splitter.setHandleWidth(10)
        self.body_splitter.addWidget(list_holder)
        self.body_splitter.addWidget(self.detail)
        self.body_splitter.setStretchFactor(0, 0)
        self.body_splitter.setStretchFactor(1, 1)
        saved_width = self.state.get("list_width", LIST_WIDTH)
        if not isinstance(saved_width, int) or saved_width < 260 or saved_width > 560:
            saved_width = LIST_WIDTH
        self.body_splitter.setSizes([saved_width, 760])
        self._splitter_save_timer = QTimer(self)
        self._splitter_save_timer.setSingleShot(True)
        self._splitter_save_timer.setInterval(200)
        self._splitter_save_timer.timeout.connect(self._save_splitter_width)
        self.body_splitter.splitterMoved.connect(lambda _pos, _idx: self._splitter_save_timer.start())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 14, 20, 16)
        layout.setSpacing(12)
        layout.addWidget(self._filter_bar)
        layout.addWidget(self.body_splitter, 1)
        theme.install(self)

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        communicate.task.connect(self._on_task_event)
        communicate.task_list_updated.connect(self.refresh_tasks)
        self.refresh_tasks()

    # --- building -------------------------------------------------------------

    def has_tasks(self) -> bool:
        return bool(self.onetime_tasks or self.trigger_tasks)

    def has_task(self, task) -> bool:
        return task in self.rows

    def collect_tasks(self):
        """``(onetime, triggers)`` this page lists."""
        return visible_tasks(og.executor, getattr(og, 'task_manager', None))

    def refresh_tasks(self) -> None:
        self.onetime_tasks, self.trigger_tasks = self.collect_tasks()
        self.rows = {}
        onetime_rows = [self._make_row(task, False) for task in self.onetime_tasks]
        trigger_rows = [self._make_row(task, True) for task in self.trigger_tasks]
        self.onetime_section.set_rows(onetime_rows)
        self.trigger_section.set_rows(trigger_rows)
        self._build_filters()
        selected = self.selected_task if self.selected_task in self.rows else None
        if selected is None and (self.onetime_tasks or self.trigger_tasks):
            selected = (self.onetime_tasks or self.trigger_tasks)[0]
        self.select_task(selected)
        self._apply_filter()

    def _make_row(self, task, is_trigger: bool) -> TaskRow:
        row = TaskRow(task, is_trigger)
        row.picked.connect(self.select_task)
        row.navigate_requested.connect(lambda delta, r=row: self._navigate_row(r, delta))
        self.rows[task] = row
        return row

    def _navigate_row(self, current_row, delta: int) -> None:
        visible_rows = []
        for section in (self.onetime_section, self.trigger_section):
            if not section.shown or not section.is_expanded():
                continue
            visible_rows.extend(row for row in section.rows if not row.isHidden())
        if not visible_rows:
            return
        try:
            idx = visible_rows.index(current_row)
        except ValueError:
            idx = 0
        target_row = visible_rows[max(0, min(len(visible_rows) - 1, idx + delta))]
        self.select_task(target_row.task, scroll_to=True)
        target_row.setFocus(Qt.FocusReason.OtherFocusReason)

    def _save_splitter_width(self) -> None:
        sizes = self.body_splitter.sizes()
        if sizes and sizes[0] >= 260:
            self.state["list_width"] = int(sizes[0])

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            current = self.rows.get(self.selected_task)
            if current is not None:
                self._navigate_row(current, -1 if event.key() == Qt.Key.Key_Up else 1)
                event.accept()
                return
        super().keyPressEvent(event)

    def _build_filters(self) -> None:
        current = self.filter_tabs.current_key() or self.state.get("filter") or KIND_ALL
        self.filter_tabs.blockSignals(True)
        self.filter_tabs.clear()

        both_kinds = bool(self.onetime_tasks) and bool(self.trigger_tasks)
        groups = task_groups(self.onetime_tasks + self.trigger_tasks)
        self.groups = groups
        self.filter_tabs.add_tab(KIND_ALL, _t("TasksPage", "All"), len(self.onetime_tasks) + len(self.trigger_tasks),
                                 task_category_icon(KIND_ALL))
        if both_kinds:
            self.filter_tabs.add_tab(KIND_ONETIME, _t("TasksPage", "On-demand"), len(self.onetime_tasks),
                                     task_category_icon(KIND_ONETIME, "bolt"))
            self.filter_tabs.add_tab(KIND_TRIGGER, _t("TasksPage", "Triggers"), len(self.trigger_tasks),
                                     task_category_icon(KIND_TRIGGER, "timer"))
        if groups:
            self.filter_tabs.add_separator()
            for name, group_icon in groups.items():
                count = len([t for t in self.onetime_tasks + self.trigger_tasks
                             if getattr(t, 'group_name', None) == name])
                resolved = task_category_icon(GROUP_PREFIX + name, group_icon)
                self.filter_tabs.add_tab(GROUP_PREFIX + name, _app_tr(name), count, resolved)
        show_filters = both_kinds or bool(groups)
        self.filter_tabs.setVisible(show_filters)
        self._filter_bar.setVisible(show_filters)
        keys = self.filter_tabs.keys()
        self.filter_tabs.set_current(current if current in keys else KIND_ALL)
        self.filter_tabs.blockSignals(False)

    # --- filtering and layout -------------------------------------------------

    def current_filter(self) -> str:
        return self.filter_tabs.current_key() or KIND_ALL

    def set_filter(self, key: str) -> None:
        if key in self.filter_tabs.keys():
            self.filter_tabs.set_current(key)

    def _on_filter_changed(self, key: str) -> None:
        self.state["filter"] = key
        self._apply_filter()

    def _apply_filter(self) -> None:
        # Only the list column changes here; freeze its painting until the new layout settles.
        holder = self.list_holder
        updates_enabled = holder.updatesEnabled()
        holder.setUpdatesEnabled(False)
        sections = (self.onetime_section, self.trigger_section)
        try:
            key = self.current_filter()
            for section in sections:
                shown = 0
                for row in section.rows:
                    visible = matches_filter(row.task, key, row.is_trigger)
                    row.setVisible(visible)
                    shown += visible
                section.shown = shown
                section.set_count_text(str(shown))
                # Sections collapse only in the All view; a single category is one list.
                section.set_collapsible(key == KIND_ALL)

            for section in sections:
                if not section.shown:
                    section.hide()
            self._layout_sections()
            self._title_sections(key)
            for section in sections:
                if section.shown:
                    section.show()

            if self.selected_task in self.rows and self.rows[self.selected_task].isHidden():
                first = next((row for section in sections for row in section.rows if not row.isHidden()), None)
                if first is not None:
                    section = self.trigger_section if first.is_trigger else self.onetime_section
                    section.scroll.verticalScrollBar().setValue(0)
                self.select_task(first.task if first is not None else None, scroll_to=False)

            self.list_column.activate()
            for section in sections:
                if section.shown:
                    self._settle_scrollbars(section.scroll)
        finally:
            holder.setUpdatesEnabled(updates_enabled)

    @staticmethod
    def _settle_scrollbars(scroll) -> None:
        """Update the scroll range and lay out the scrollbars now, not on Qt's
        queued pass, so a reused list never paints with the previous filter's bar."""

        QCoreApplication.sendEvent(scroll, QEvent(QEvent.Type.LayoutRequest))
        # Re-applying the policy lays out the scrollbars synchronously from the new range.
        scroll.setVerticalScrollBarPolicy(scroll.verticalScrollBarPolicy())

    def _title_sections(self, key: str) -> None:
        """A category shown as one section takes the category's name and icon."""

        onetime, trigger = self.onetime_section, self.trigger_section
        single_group = key.startswith(GROUP_PREFIX) and bool(onetime.shown) != bool(trigger.shown)
        for section, kind, title, icon in (
            (onetime, KIND_ONETIME, "On-demand", "bolt"),
            (trigger, KIND_TRIGGER, "Triggers", "timer"),
        ):
            if single_group and section.shown:
                name = key[len(GROUP_PREFIX):]
                section.set_title(_app_tr(name), task_category_icon(key, self.groups.get(name)))
            else:
                section.set_title(_t("TasksPage", title), task_category_icon(kind, icon))

    def _layout_sections(self) -> None:
        # One-time tasks take the free height; triggers keep a short scrolling list
        # unless they are the only section or the one-time section is collapsed.
        onetime, trigger = self.onetime_section, self.trigger_section
        trigger_alone = not onetime.shown or not onetime.is_expanded()

        trigger_cap = None if trigger_alone else min(TRIGGER_LIST_MAX_HEIGHT, trigger.content_height())
        trigger.set_pane_target_cap(trigger_cap)
        onetime.set_pane_target_cap(None)

        target_trigger_max = 16777215
        if not trigger.is_animating():
            if not trigger.is_expanded():
                target_trigger_max = trigger.header.height() + 2
            elif not trigger_alone:
                target_trigger_max = min(TRIGGER_LIST_MAX_HEIGHT, trigger.content_height()) + trigger.header.height() + 2

        target_onetime_max = 16777215
        if not onetime.is_animating() and not onetime.is_expanded():
            target_onetime_max = onetime.header.height() + 2

        if trigger.maximumHeight() != target_trigger_max:
            trigger.setMaximumHeight(target_trigger_max)
        if onetime.maximumHeight() != target_onetime_max:
            onetime.setMaximumHeight(target_onetime_max)

        onetime_grows = bool(onetime.shown) and onetime.is_expanded()
        trigger_grows = bool(trigger.shown) and trigger_alone and trigger.is_expanded()
        self.list_column.setStretchFactor(onetime, 1 if onetime_grows else 0)
        self.list_column.setStretchFactor(trigger, 1 if trigger_grows else 0)
        self.list_column.setStretch(2, 0 if onetime_grows or trigger_grows else 1)

    # --- selection and updates ------------------------------------------------

    def select_task(self, task, scroll_to: bool = True) -> None:
        if self.selected_task != task and self.selected_task in self.rows:
            self.rows[self.selected_task].set_selected(False)
        self.selected_task = task
        row = self.rows.get(task)
        if row is not None:
            row.set_selected(True)
            section = self.trigger_section if row.is_trigger else self.onetime_section
            other = self.onetime_section if row.is_trigger else self.trigger_section
            other.set_selected_row(None, animate=False)
            section.set_selected_row(row, animate=True)
            if scroll_to:
                def ensure_selected_visible():
                    if self.selected_task == task and self.rows.get(task) is row and not row.isHidden():
                        section.scroll.ensureWidgetVisible(row)

                QTimer.singleShot(0, row, ensure_selected_visible)
        else:
            self.onetime_section.set_selected_row(None, animate=False)
            self.trigger_section.set_selected_row(None, animate=False)
        self.detail.show_task(task, row.is_trigger if row is not None else False)

    def _on_task_event(self, task=None) -> None:
        if task is not None and task in self.rows:
            self.rows[task].refresh()
        else:
            for row in self.rows.values():
                row.refresh()
        self.detail.refresh()

    def dispose(self) -> None:
        """Unsubscribe from app events before the page is deleted."""

        if self._splitter_save_timer.isActive():
            self._splitter_save_timer.stop()
            self._save_splitter_width()
        communicate.task.disconnect(self._on_task_event)
        communicate.task_list_updated.disconnect(self.refresh_tasks)
        self.timer.stop()

    def _tick(self) -> None:
        if not self.isVisible() or self.window().isMinimized():
            return
        for row in self.rows.values():
            row.refresh()
        self.detail.refresh()
