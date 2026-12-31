"""Dynamic Run Island: unified floating glass control capsule in the single top bar.

Left cluster: live game connection pill (pulsing status dot, resolution, capture/input chips),
opening :class:`ConnectionPopover` right underneath.
Center cluster: spring-morphing live telemetry (launching spinner, active task + tabular
elapsed timer, queue badge, or alert tone).
Right cluster: concentric primary/secondary executor button bound to the Start/Stop hotkey.
"""

import time
from ctypes import byref, windll, wintypes
from dataclasses import dataclass

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QWidget

from ok import Handler
from ok.ui.qt.Communicate import communicate
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.feedback import Pill, ProgressRing, StatusDot
from ok.ui.qt.kit.glass import paint_static_glass_capsule
from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import RotatingChevron
from ok.ui.qt.kit.spring import SPRING_FLUID, SPRING_MICRO, Spring
from ok.ui.qt.kit.theme import set_style_property, theme
from ok.ui.qt.shell.connection import POPOVER_WIDTH, ConnectionPopover
from ok.util.logger import Logger

logger = Logger.get_logger(__name__)

HOTKEY_ID = 999
HOTKEY_KEYS = {'F9': 0x78, 'F10': 0x79, 'F11': 0x7A, 'F12': 0x7B}
CAPTION_BUTTONS_WIDTH = 138
WIDE_BREAKPOINT = 1100
NARROW_BREAKPOINT = 900


def _t(context: str, text: str) -> str:
    return QCoreApplication.translate(context, text)


def format_elapsed(seconds: float) -> str:
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"


def game_display_name(config) -> str:
    """The translated ``game_name`` config, or a generic "Game"."""
    from ok import og

    name = (config or {}).get('game_name')
    if name:
        return og.app.tr(name) if og.app is not None else name
    return _t("RunBar", "Game")


@dataclass
class RunState:
    """What the right/telemetry side of the Dynamic Run Island shows."""

    button: str  # "start", "pause", "cancel" or "disabled"
    button_text: str = ""
    message: str = ""
    tone: str = "neutral"
    task: object = None
    queued: int = 0
    starting: bool = False


def compute_run_state(executor, device_manager, starting: bool = False, game_name: str = "Game",
                      app_name: str = "") -> RunState:
    """The run bar state; the button text names what it acts on."""
    start_app = _t("RunBar", "Start {name}").format(name=app_name).strip()
    pause_app = _t("RunBar", "Pause {name}").format(name=app_name).strip()
    owner = getattr(executor, 'exclusive_owner', None)
    if owner is not None:
        return RunState("disabled", start_app,
                        _t("MainWindow", "{owner} is controlling the app. Other tasks are stopped.")
                        .format(owner=owner), "warning")
    if starting:
        return RunState("cancel", _t("RunBar", "Cancel"), _t("RunBar", "Launching {name}").format(name=game_name),
                        starting=True)
    if executor.paused:
        device = device_manager.get_preferred_device() if device_manager else None
        if device is not None and not device.get('connected'):
            return RunState("start", _t("RunBar", "Start {name}").format(name=game_name))
        return RunState("start", start_app)
    if not executor.connected():
        return RunState("pause", pause_app, _t("StartCard", "Game Window Disconnected"), "danger")
    task = executor.current_task
    if task is not None and task in executor.onetime_tasks and task.enabled:
        if not executor.can_capture():
            return RunState("pause", pause_app, _t("StartCard", "Paused: PC Game Window Must Be in Front!"), "danger")
        queued = len([t for t in executor.onetime_task_queue if t is not task and t.enabled])
        return RunState("pause", pause_app, task=task, queued=queued)
    if executor.active_trigger_task_count():
        if not executor.can_capture():
            return RunState("pause", pause_app, _t("StartCard", "Paused: PC Game Window Must Be in Front!"), "danger")
        return RunState("pause", pause_app)
    return RunState("pause", pause_app, _t("StartCard", "Waiting for task to be enabled"))


_INTERACTION_SHORT = {
    'PostMessage': 'PM',
    'Pynput': 'PN',
    'SendInput': 'SI',
    'Foreground': 'FG',
    'Genshin': 'GI',
    'Browser': '云端',
    'ADB': 'ADB',
}


_CAPTURE_SHORT = {
    'WGC_HDR': 'HDR',
    'BitBlt_RenderFull': 'BitBlt',
    'ChildSession': '子会话',
}


def _short_interaction(name: str) -> str:
    return _INTERACTION_SHORT.get(name, name)


def _short_capture(name: str) -> str:
    return _CAPTURE_SHORT.get(name, name)


def _friendly_game_name(raw_name: str, config) -> str:
    if raw_name and not raw_name.lower().endswith('.exe'):
        return raw_name
    display = game_display_name(config)
    return display if display else (raw_name[:-4] if raw_name.lower().endswith('.exe') else raw_name)


class ConnectionPill(QPushButton):
    """Unified borderless left section: status dot, smart state text, quiet dot-separated metadata & chevron."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._last_device_state = None
        self._state_applied = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(32)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self._raw_name = ""
        self._raw_tooltip = ""
        self._connected = False
        self._resolution = ""
        self._capture = ""
        self._interaction = ""
        self._pressed = False
        self._press_p = 0.0
        self._width_tier = "full"
        self.dot = StatusDot("neutral", self)
        self.name_label = Label("", "strong", self)
        self.meta_label = Label("", "caption", self, tabular=True)
        self.state_chip = Label("", "caption", self)
        self.state_chip.setObjectName("connStateChip")
        self.state_chip.hide()
        self.chevron = RotatingChevron(expanded=False, parent=self, collapsed_angle=0.0, expanded_angle=180.0)
        for widget in (self.dot, self.name_label, self.meta_label, self.state_chip):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 9, 0)
        layout.setSpacing(6)
        layout.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.name_label, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.state_chip, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.meta_label, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.chevron, 0, Qt.AlignmentFlag.AlignVCenter)
        self._press_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_press_step, owner=self)
        self.pressed.connect(self._on_pressed)
        self.released.connect(lambda: self._press_spring.set_target(0.0))
        theme.changed.connect(self._refresh_meta_style)
        self._refresh_meta_style()
        self.set_open(False)

    def _refresh_meta_style(self) -> None:
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.meta_label):
            return
        fg = theme.color("text_tertiary").name()
        self.meta_label.setStyleSheet(f"color: {fg}; font-size: 11.5px; letter-spacing: 0.1px;")

    def _on_pressed(self) -> None:
        if not self.isEnabled():
            return
        if self._press_p < 0.55:
            self._press_spring.snap(0.55, notify=False)
            self._press_p = 0.55
            self.update()
        self._press_spring.set_target(1.0)

    def _on_press_step(self, value: float) -> None:
        self._press_p = float(value)
        self.update()

    def set_width_tier(self, tier: str) -> None:
        if tier == self._width_tier:
            return
        self._width_tier = tier
        self._sync_labels()
        self.updateGeometry()

    def set_open(self, open_: bool) -> None:
        set_style_property(self, "open", open_)
        self.chevron.set_expanded(open_)

    def _sync_labels(self) -> None:
        if not self._raw_name:
            self.name_label.setText("")
            self.meta_label.setText("")
            self.meta_label.setVisible(False)
            self.state_chip.setText("")
            self.state_chip.setVisible(False)
            self.setToolTip("")
            return
        tier = self._width_tier
        if self._connected:
            # Connected: spotlight crisp tabular resolution; keep capture/input quiet and dot-separated.
            primary = self._resolution if (self._resolution and tier != "minimal") else self._raw_name
            max_w = {"full": 160, "compact": 140, "minimal": 92}.get(tier, 160)
            elided = self.name_label.fontMetrics().elidedText(primary, Qt.TextElideMode.ElideRight, max_w)
            self.name_label.setText(elided)
            self.state_chip.setVisible(False)
            parts = []
            if tier == "full":
                if self._capture:
                    parts.append(self._capture)
                if self._interaction:
                    parts.append(_short_interaction(self._interaction))
            meta = " · ".join(parts)
            self.meta_label.setText(f"· {meta}" if meta else "")
            self.meta_label.setVisible(bool(meta))
        else:
            # Disconnected: calm friendly title + crisp status chip; hide raw .exe noise.
            max_w = {"full": 140, "compact": 120, "minimal": 88}.get(tier, 140)
            elided = self.name_label.fontMetrics().elidedText(self._raw_name, Qt.TextElideMode.ElideRight, max_w)
            self.name_label.setText(elided)
            show_status = tier != "minimal"
            status_text = _t("StartTab", "Disconnected") if show_status else ""
            self.state_chip.setText(status_text)
            self.state_chip.setVisible(bool(status_text))
            self.meta_label.setText("")
            self.meta_label.setVisible(False)
        self.setToolTip(self._raw_tooltip)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.update()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._press_spring.set_target(1.0 if self.hitButton(event.position().toPoint()) else 0.0)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._pressed:
            self._pressed = False
            self._press_spring.set_target(0.0)
            self.update()
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        if not self.isDown():
            self._press_spring.set_target(0.0)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if not self.isEnabled() or self._press_p <= 0.01:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        dark = theme.is_dark()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, round((42 if dark else 20) * self._press_p)))
        painter.drawRoundedRect(rect, 15.5, 15.5)
        painter.end()

    def sizeHint(self) -> QSize:
        return QSize(self.layout().sizeHint().width(), self.height())

    def minimumSizeHint(self) -> QSize:
        return QSize(min(self.sizeHint().width(), 112), self.height())

    def update_from(self, device_manager, *, active_running: bool = False) -> None:
        from ok import og
        device = device_manager.get_preferred_device() if device_manager else None
        if device is None:
            state_key = None
        else:
            connected = bool(device.get('connected'))
            raw_name = str(device.get('nick') or device.get('address') or '')
            resolution = str((device.get('resolution') if connected else '') or '')
            is_win = device.get('device') == 'windows'
            capture = str((device_manager.get_preferred_capture() if is_win else None) or '')
            interaction = str((
                (device_manager.get_preferred_interaction()
                 if hasattr(device_manager, 'get_preferred_interaction')
                 else device_manager.config.get('interaction'))
                if is_win else None
            ) or '')
            state_key = (connected, raw_name, resolution, capture, interaction)

        pulsing = bool(state_key and state_key[0] and active_running)
        self.dot.set_pulsing(pulsing)

        if self._state_applied and state_key == self._last_device_state:
            return
        self._state_applied = True
        self._last_device_state = state_key
        if state_key is None:
            self.dot.set_tone("neutral")
            self._connected = False
            self._raw_name = _t("RunBar", "No game selected")
            self._resolution = self._capture = self._interaction = ""
            self._raw_tooltip = ""
            self._sync_labels()
            return
        connected, raw_name, resolution, capture, interaction = state_key
        self.dot.set_tone("success" if connected else "neutral")
        self._connected = connected
        self._raw_name = _friendly_game_name(raw_name, getattr(og, 'config', None))
        self._resolution = resolution
        self._capture = capture
        self._interaction = interaction
        tip_parts = [raw_name or self._raw_name]
        tip_parts.append(resolution if (connected and resolution) else _t("StartTab", "Disconnected"))
        if capture:
            tip_parts.append(capture)
        if interaction:
            tip_parts.append(interaction)
        self._raw_tooltip = " · ".join(tip_parts)
        self._sync_labels()


class RunBar(QFrame):
    """Dynamic Run Island capsule: connection pill, spring-morphing idle/live telemetry, and executor button."""

    HEIGHT = 42
    toggle_requested = Signal()

    def __init__(self, exit_event, parent=None):
        super().__init__(parent)
        from ok import og
        self.setProperty("island", True)
        self.setFixedHeight(self.HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self._starting = False
        self._launch_deadline = 0.0
        self._state = None
        self._has_telemetry = False
        self._raw_message = ""
        self._raw_task_name = ""
        self._idle_summary = ""
        self._last_render_sig = None
        self._last_layout_sig = None
        self._last_max_telemetry = None
        self._last_message_tone = object()
        self._glow_tone = "neutral"
        self._watched_window = None
        self._watched_title_label = None

        self.connection_pill = ConnectionPill(self)
        self.popover = ConnectionPopover(self)
        self.connection_pill.clicked.connect(self.toggle_popover)
        self.popover.closing.connect(lambda: self.connection_pill.set_open(False))
        self.popover.closed.connect(lambda: self.connection_pill.set_open(False))
        self.popover.changed.connect(self.refresh)

        self._divider = QFrame(self)
        self._divider.setObjectName("islandDivider")
        self._divider.setFixedSize(1, 14)
        self._divider.hide()

        # Spring-morphing center telemetry chamber (hosts quiet idle summary OR live task telemetry)
        self._telemetry_clip = QWidget(self)
        self._telemetry_inner = QWidget(self._telemetry_clip)
        t_layout = QHBoxLayout(self._telemetry_inner)
        t_layout.setContentsMargins(4, 0, 4, 0)
        t_layout.setSpacing(6)

        self.idle_icon = QLabel(self._telemetry_inner)
        self.idle_icon.setFixedSize(14, 14)
        self.idle_icon.setScaledContents(False)
        self.idle_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.idle_label = Label("", "secondary", self._telemetry_inner, tabular=True)
        self.idle_icon.hide()
        self.idle_label.hide()

        self.ring = ProgressRing(16, parent=self._telemetry_inner)
        self.task_label = Label("", "strong", self._telemetry_inner)
        self.elapsed_label = Label("", "mono", self._telemetry_inner, tabular=True)
        self.cancel_task_button = Button(icon="x", variant="subtle", size="small", parent=self._telemetry_inner)
        self.cancel_task_button.setObjectName("islandCancelBtn")
        self.cancel_task_button.setProperty("capsule", True)
        self.cancel_task_button.setFixedSize(28, 28)
        self.cancel_task_button.setStyleSheet("Button#islandCancelBtn { border-radius: 14px; }")
        self.cancel_task_button.setToolTip(_t("RunBar", "Cancel this task"))
        self.cancel_task_button.clicked.connect(self._cancel_task)
        self.queue_pill = Pill("", "accent", self._telemetry_inner)
        self.message_label = Label("", "secondary", self._telemetry_inner)
        for widget in (self.idle_icon, self.idle_label, self.ring, self.task_label, self.elapsed_label,
                       self.cancel_task_button, self.queue_pill, self.message_label):
            t_layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)
        self._refresh_idle_icon()

        self._telemetry_spring = Spring(
            0.0,
            SPRING_FLUID,
            on_update=self._on_telemetry_width,
            owner=self._telemetry_clip,
        )
        self._telemetry_clip.setFixedWidth(0)
        self._telemetry_clip.hide()

        self.executor_button = Button("", "power", "primary", size="small", parent=self)
        self.executor_button.setProperty("capsule", True)
        self.executor_button.setFixedHeight(32)
        self.executor_button.setMinimumWidth(116)
        self.executor_button.clicked.connect(self.toggle_executor)
        self.toggle_requested.connect(self.toggle_executor)

        layout = QHBoxLayout(self)
        # Capsule rect spans y=1..39 (center=20.0); margins (3 top, 5 bottom) center 32px controls at y=4..36 (20.0).
        layout.setContentsMargins(4, 3, 4, 5)
        layout.setSpacing(6)
        layout.addWidget(self.connection_pill, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._divider, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._telemetry_clip, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.executor_button, 0, Qt.AlignmentFlag.AlignVCenter)

        theme.install(self)
        theme.changed.connect(self._on_theme_changed)

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._on_timer_tick)
        self.timer.start()

        communicate.executor_paused.connect(self._on_event)
        communicate.window.connect(self._on_event)
        communicate.task.connect(self._on_event)
        communicate.executor_exclusive.connect(self._on_event)
        communicate.adb_devices.connect(self._on_devices)
        communicate.starting_emulator.connect(self._on_starting)

        self.basic_options = og.executor.basic_options
        self.current_hotkey = "UNINIT"
        self.handler = Handler(exit_event, "RunBarHotkey")
        self.handler.post(self._check_hotkey, 0.1)
        self.refresh()

    def _hook_window(self) -> None:
        win = self.window()
        if win is self:
            win = None
        if win is not self._watched_window:
            if self._watched_window is not None and shiboken6.isValid(self._watched_window):
                self._watched_window.removeEventFilter(self)
            self._watched_window = win
            if win is not None and shiboken6.isValid(win):
                win.installEventFilter(self)
        title_bar = getattr(win, "title_bar", None) if win is not None else None
        pt_label = getattr(title_bar, "page_title_label", None) if title_bar is not None else None
        if pt_label is not self._watched_title_label:
            if self._watched_title_label is not None and shiboken6.isValid(self._watched_title_label):
                self._watched_title_label.removeEventFilter(self)
            self._watched_title_label = pt_label
            if pt_label is not None and shiboken6.isValid(pt_label):
                pt_label.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:
        if watched is self._watched_window and event.type() == QEvent.Type.Resize:
            self.update_responsive_layout()
        elif watched is self._watched_title_label and event.type() in (
            QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.Hide
        ):
            self.update_responsive_layout()
        return super().eventFilter(watched, event)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.ParentChange:
            self._hook_window()
            self.update_responsive_layout()

    def minimumSizeHint(self) -> QSize:
        return QSize(min(self.sizeHint().width(), 260), self.HEIGHT)

    def update_responsive_layout(self) -> None:
        self._hook_window()
        win = self.window()
        if win is None or win is self or win.width() <= 0:
            tier = "full"
        elif win.width() > WIDE_BREAKPOINT:
            tier = "full"
        elif win.width() >= NARROW_BREAKPOINT:
            tier = "compact"
        else:
            tier = "minimal"
        prev_tier = self.connection_pill._width_tier
        self.connection_pill.set_width_tier(tier)
        if tier != prev_tier:
            self.updateGeometry()
            self._last_layout_sig = None
            self.refresh()
            return
        max_tele = self._compute_max_telemetry()
        if self._has_telemetry and max_tele != self._last_max_telemetry:
            self._morph_telemetry(True, snap=True)

    def _compute_max_telemetry(self) -> int:
        win = self.window()
        if win is None or win is self or win.width() <= 0:
            return 420
        nav = getattr(win, "navigation", None)
        nav_w = nav.width() if nav is not None and nav.isVisible() else 0
        title_bar = getattr(win, "title_bar", None)
        page_title_w = 0
        bar_margins_spacing = 48
        caption_w = CAPTION_BUTTONS_WIDTH
        if title_bar is not None:
            pt_label = getattr(title_bar, "page_title_label", None)
            if pt_label is not None and (pt_label.text() or pt_label.isVisible()):
                page_title_w = pt_label.sizeHint().width()
            tb_layout = title_bar.layout()
            if tb_layout is not None:
                m = tb_layout.contentsMargins()
                spacing = max(0, tb_layout.spacing())
                bar_margins_spacing = m.left() + m.right() + spacing * 3
            btns = [getattr(title_bar, name, None) for name in ("minimize_button", "maximize_button", "close_button")]
            if all(btn is not None for btn in btns):
                if any(btn.isVisible() for btn in btns):
                    caption_w = sum(btn.width() or 46 for btn in btns if btn.isVisible())
                elif title_bar.isVisible():
                    caption_w = 0
        own_layout = self.layout()
        own_chrome = 0
        if own_layout is not None:
            om = own_layout.contentsMargins()
            div_w = self._divider.width() if self._divider.isVisible() else 0
            own_chrome = om.left() + om.right() + max(0, own_layout.spacing()) * 3 + div_w
        avail = (
            win.width() - nav_w - page_title_w - caption_w - bar_margins_spacing
            - own_chrome - self.connection_pill.sizeHint().width() - self.executor_button.sizeHint().width()
        )
        return max(0, min(420, avail))

    def _refresh_idle_icon(self) -> None:
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.idle_icon):
            return
        self.idle_icon.setPixmap(kit_icon("monitor", "text_tertiary").pixmap(QSize(13, 13), self.devicePixelRatioF()))
        fg = theme.color("text_secondary").name()
        self.idle_label.setStyleSheet(f"color: {fg}; font-size: 11.5px; font-weight: 600; letter-spacing: 0.1px;")

    def _compute_idle_summary(self) -> str:
        cap = _short_capture(self.connection_pill._capture) if self.connection_pill._capture else ""
        inter = _short_interaction(self.connection_pill._interaction) if self.connection_pill._interaction else ""
        if cap and inter:
            return f"待机 · {cap}/{inter}"
        if cap:
            return f"待机 · {cap}"
        return "待机 · 自动连窗"

    def paintEvent(self, event) -> None:
        # Static sculpted Liquid Glass capsule (0 ms runtime): 3-step shadow, upper meniscus sheen,
        # optical pearl inner rim, bottom thickness bevel, and subtle status radial glow.
        painter = QPainter(self)
        capsule = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -3.0)
        paint_static_glass_capsule(painter, capsule, theme.is_dark(), glow_tone=self._glow_tone)
        painter.end()

    def _on_telemetry_width(self, value: float) -> None:
        w = max(0, round(value))
        self._telemetry_clip.setFixedWidth(w)
        visible = w > 1
        self._telemetry_clip.setVisible(visible)
        self._divider.setVisible(visible)
        inner_w = max(w, self._telemetry_inner.layout().sizeHint().width())
        self._telemetry_inner.setGeometry(0, 0, inner_w, 32)
        self.updateGeometry()
        if self.popover.isVisible() and not self.popover._closing:
            self.popover.reposition()

    def _morph_telemetry(self, has_telemetry: bool, *, snap: bool = False) -> None:
        self._has_telemetry = bool(has_telemetry)
        if not has_telemetry:
            self._last_max_telemetry = None
            self._telemetry_spring.set_target(0.0, snap=snap)
            return
        idle_mode = self.idle_label.isVisible() and not self.message_label.isVisible() \
            and not self.task_label.isVisible() and not self.ring.isVisible()
        self.message_label.setText(self._raw_message)
        self.task_label.setText(self._raw_task_name)
        self._telemetry_inner.layout().activate()
        max_tele = self._compute_max_telemetry()
        self._last_max_telemetry = max_tele
        if max_tele <= 0:
            self._telemetry_spring.set_target(0.0, snap=snap)
            return
        natural_w = self._telemetry_inner.layout().sizeHint().width()
        if idle_mode:
            # Scheme 1: expand the quiet idle chamber symmetrically so the capsule matches POPOVER_WIDTH (446px).
            own_layout = self.layout()
            om = own_layout.contentsMargins()
            sp = max(0, own_layout.spacing())
            chrome = (om.left() + om.right() + sp * 3 + 1
                      + self.connection_pill.sizeHint().width()
                      + self.executor_button.sizeHint().width())
            target_for_popover = max(0, POPOVER_WIDTH - chrome)
            want_w = max(natural_w, min(max_tele, target_for_popover))
            for lbl in (self.message_label, self.task_label):
                lbl.setToolTip("")
        elif natural_w > max_tele:
            overflow = natural_w - max_tele
            for lbl, raw in ((self.message_label, self._raw_message), (self.task_label, self._raw_task_name)):
                if lbl.isVisible() and raw and overflow > 0:
                    full_w = lbl.fontMetrics().horizontalAdvance(raw)
                    target_w = max(24, full_w - overflow)
                    elided = lbl.fontMetrics().elidedText(raw, Qt.TextElideMode.ElideRight, target_w)
                    lbl.setText(elided)
                    lbl.setToolTip(raw if elided != raw else "")
                    overflow = max(0, overflow - max(0, full_w - target_w))
            self._telemetry_inner.layout().activate()
            want_w = max(0, min(max_tele, self._telemetry_inner.layout().sizeHint().width()))
        else:
            for lbl in (self.message_label, self.task_label):
                lbl.setToolTip("")
            want_w = max(0, min(max_tele, natural_w))
        if want_w > 0 and not self._telemetry_clip.isVisible():
            self._telemetry_clip.setFixedHeight(32)
            self._telemetry_clip.show()
        self._telemetry_inner.setGeometry(0, 0, want_w, 32)
        self._telemetry_spring.set_target(float(want_w), snap=snap)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._hook_window()
        self.update_responsive_layout()
        if self._has_telemetry:
            self._morph_telemetry(True, snap=True)

    # --- state ----------------------------------------------------------------

    def hotkey(self) -> str:
        hotkey = self.basic_options.get('Start/Stop')
        return hotkey if hotkey and hotkey != 'None' else ""

    def _compute_state(self) -> RunState:
        from ok import og
        config = og.config or {}
        return compute_run_state(og.executor, og.device_manager, self._starting, game_display_name(config),
                                 config.get('gui_title') or "")

    def refresh(self) -> None:
        from ok import og
        state = self._compute_state()
        self._state = state
        running_task = state.task is not None
        active_running = state.button == "pause" and state.tone != "danger"
        self.connection_pill.update_from(og.device_manager, active_running=active_running)
        if state.tone in ("danger", "warning"):
            new_glow = state.tone
        elif active_running:
            new_glow = "accent"
        elif self.connection_pill._connected:
            new_glow = "success"
        elif self.connection_pill._width_tier == "full":
            new_glow = "ready"
        else:
            new_glow = "neutral"
        if new_glow != self._glow_tone:
            self._glow_tone = new_glow
            self.update()

        elapsed_str = ""
        task_name = ""
        if running_task:
            task_name = og.app.tr(state.task.name)
            started = getattr(state.task, 'start_time', 0) or 0
            elapsed_str = format_elapsed(time.time() - started) if started else ""
        elif state.starting:
            left = max(0, self._launch_deadline - time.time())
            elapsed_str = format_elapsed(left)

        show_idle = (not running_task and not state.starting and not state.message
                     and not self.connection_pill._connected
                     and self.connection_pill._width_tier == "full")
        idle_summary = self._compute_idle_summary() if show_idle else ""

        hk = self.hotkey() if state.button != "cancel" else ""
        render_sig = (
            state.button, state.button_text, state.message, state.tone,
            running_task, task_name, elapsed_str, state.queued, state.starting, hk,
            show_idle, idle_summary,
        )
        if render_sig == self._last_render_sig:
            return
        self._last_render_sig = render_sig

        self.idle_icon.setVisible(show_idle)
        self.idle_label.setVisible(show_idle)
        self._idle_summary = idle_summary
        if show_idle:
            self.idle_label.setText(idle_summary)
        self.ring.setVisible(state.starting)
        self.task_label.setVisible(running_task)
        self.elapsed_label.setVisible((running_task and bool(elapsed_str)) or state.starting)
        self.cancel_task_button.setVisible(running_task)
        self.queue_pill.setVisible(running_task and state.queued > 0)
        self.message_label.setVisible(bool(state.message))
        self._raw_message = state.message or ""
        self.message_label.setText(self._raw_message)
        if state.tone != self._last_message_tone:
            self._last_message_tone = state.tone
            set_style_property(self.message_label, "tone", "" if state.tone == "neutral" else state.tone)

        self._raw_task_name = task_name if running_task else ""
        if running_task:
            self.task_label.setText(self._raw_task_name)
            self.elapsed_label.setText(elapsed_str)
            if state.queued > 0:
                self.queue_pill.setText(_t("RunBar", "+{count} queued").format(count=state.queued))
        elif state.starting:
            self.elapsed_label.setText(elapsed_str)

        has_telemetry = bool(running_task or state.starting or state.message or show_idle)
        layout_sig = (
            state.button, state.message, running_task, task_name,
            len(elapsed_str), state.queued > 0, state.starting,
            show_idle, idle_summary,
            self.connection_pill._connected, self.connection_pill._width_tier,
        )
        if layout_sig != self._last_layout_sig:
            was_initial = self._last_layout_sig is None
            self._last_layout_sig = layout_sig
            self._morph_telemetry(has_telemetry, snap=(was_initial and show_idle))

        button = self.executor_button
        button.setEnabled(state.button != "disabled")
        button.setText(state.button_text)
        if state.button == "start":
            button.set_icon("power")
            button.set_variant("primary")
        elif state.button == "disabled":
            button.set_icon("power")
            button.set_variant("tonal")
        elif state.button == "pause":
            button.set_icon("pause")
            button.set_variant("tonal" if running_task else "secondary")
        else:
            button.set_icon("x")
            button.set_variant("secondary")
        button.set_hint(hk)
        button.setToolTip(_t("RunBar", "Launches the game if needed, then runs triggers and queued tasks")
                          if state.button == "start" else "")

    def _on_theme_changed(self) -> None:
        self._last_message_tone = object()
        self._last_render_sig = None
        self._last_layout_sig = None
        self._refresh_idle_icon()
        self.update()
        self.refresh()

    def _on_timer_tick(self) -> None:
        if not self.isVisible() or self.window().isMinimized():
            return
        self.refresh()

    def _on_event(self, *_args) -> None:
        self.refresh()

    def _on_devices(self, finished=True) -> None:
        if self.popover.isVisible():
            self.popover.refresh(finished)
        self._last_render_sig = None
        self._last_layout_sig = None
        self.refresh()

    def _on_starting(self, done, error, seconds_left) -> None:
        self._starting = not done
        if not done:
            self._launch_deadline = time.time() + (seconds_left or 0)
        self._last_render_sig = None
        self._last_layout_sig = None
        self.refresh()

    # --- actions --------------------------------------------------------------

    def toggle_popover(self) -> None:
        if not self.popover.isVisible() or self.popover._closing:
            self.popover.refresh()
            self.connection_pill.set_open(True)
        self.popover.toggle(self, above=False)

    def open_popover(self) -> None:
        if not self.popover.isVisible() or self.popover._closing:
            self.toggle_popover()

    def toggle_executor(self) -> None:
        from ok import og
        state = self._state or self._compute_state()
        if state.button == "disabled":
            return
        if state.button == "cancel":
            og.app.start_controller.cancel_start()
        elif state.button == "pause":
            og.executor.pause()
        else:
            og.app.start_controller.start()

    def _cancel_task(self) -> None:
        from ok import og
        og.executor.stop_current_task()
        self._last_render_sig = None
        self._last_layout_sig = None
        self.refresh()

    # --- global hotkey (runs on the handler thread) ---------------------------

    def dispose(self) -> None:
        """Release the hotkey and stop polling so a replacement run bar can bind it."""
        self.timer.stop()
        self.handler.post(self._release_hotkey)
        self.handler.join(1)

    def _release_hotkey(self) -> None:
        windll.user32.UnregisterHotKey(None, HOTKEY_ID)
        self.handler.stop()

    def _check_hotkey(self) -> None:
        new_hotkey = self.basic_options.get('Start/Stop')
        if new_hotkey != self.current_hotkey:
            self._rebind_hotkey(new_hotkey)
            self.current_hotkey = new_hotkey
        msg = wintypes.MSG()
        if windll.user32.PeekMessageW(byref(msg), None, 0, 0, 1):
            if msg.message == 0x0312 and msg.wParam == HOTKEY_ID:
                logger.debug(f'hotkey pressed {msg}')
                self.toggle_requested.emit()
        self.handler.post(self._check_hotkey, 0.1)

    @staticmethod
    def _rebind_hotkey(hotkey) -> None:
        windll.user32.UnregisterHotKey(None, HOTKEY_ID)
        if hotkey and hotkey != 'None' and hotkey in HOTKEY_KEYS:
            if not windll.user32.RegisterHotKey(None, HOTKEY_ID, 0, HOTKEY_KEYS[hotkey]):
                logger.error(f"Failed to register hotkey {hotkey}")
        else:
            logger.debug(f"Hotkey disabled or invalid: {hotkey}")
