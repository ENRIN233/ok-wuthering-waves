"""The game connection popover opened from the run bar.

Compact Liquid Glass redesign:
- One-time Gaussian-blurred backdrop behind the panel (cached while open, 0 ms idle).
- Strictly clamped scroll content width (eliminates right-edge clipping at any DPR/width).
- Grouped inset list for Capture Method (hairline dividers + crisp accent checkmark).
- Side-by-side 2-column cards for Interaction Method (compact direct comparison).
- Equal-width 4-slot diagnostic toolbar with kit SVG icons and visible Switch row.
"""

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QMenu, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from ok.core.capture_labels import capture_method_label
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.feedback import Pill
from ok.ui.qt.kit.glass import grab_frosted_backdrop, paint_glass_rim, reduced_transparency
from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.inputs import ComboBox
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.popover import Popover
from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll
from ok.ui.qt.kit.switch import Switch
from ok.ui.qt.kit.theme import theme
from ok.ui.qt.shell import diagnostics
from ok.util.logger import Logger

logger = Logger.get_logger(__name__)

POPOVER_WIDTH = 468


def _t(context: str, text: str) -> str:
    return QCoreApplication.translate(context, text)


def _method_name(method) -> str:
    return method.__name__ if isinstance(method, type) else str(method)


def split_label(label: str):
    """Split a translated "Name - description" label into its two parts."""

    title, sep, description = label.partition(" - ")
    return (title.strip(), description.strip()) if sep else (label, "")


def device_label(device: dict) -> str:
    if device['device'] == "windows":
        kind = _t("StartTab", "PC")
    elif device.get('emulator'):
        kind = _t("StartTab", "Emulator")
    elif device['device'] == "browser":
        kind = _t("StartTab", "Browser")
    else:
        kind = _t("StartTab", "Android")
    parts = [kind, str(device.get('nick') or ''), str(device.get('address') or '')]
    return " · ".join(part for part in parts if part)


def device_details(device: dict) -> str:
    """Resolution and executable(s) of a device, e.g. "1920x1080 · Client.exe"."""

    exe = device.get('exe') or device.get('address') or ''
    if isinstance(exe, (list, tuple)):
        exe = ", ".join(str(item) for item in exe)
    parts = [str(device.get('resolution') or ''), str(exe)]
    return " · ".join(part for part in parts if part)


def capture_options(device_manager, device: dict):
    """``(options, current_index, method_names)`` for the device's capture methods."""

    if device['device'] == "windows":
        methods = device_manager.windows_capture_config.get('capture_method', [])
        if not methods:
            return [(_t("SelectCaptureListView", "Game Window"), "", None)], 0, [None]
        names = device_manager.available_capture_methods(device)
        options = [split_label(_t("SelectCaptureListView", capture_method_label(name))) for name in names]
        current = device_manager.get_preferred_capture()
        index = names.index(current) if current in names else 0
        return [(title, description, None) for title, description in options], index, names
    if device['device'] == "browser":
        return [(_t("SelectCaptureListView", "Browser Capture"), "", None)], 0, ["browser"]
    adb = split_label(_t("SelectCaptureListView", "ADB(Supports Background, Slow, High Compatibility, High Latency)"))
    options, names = [(adb[0], adb[1], None)], ["adb"]
    emulator = device.get('emulator')
    if emulator:
        from ok.alas.emulator_windows import Emulator
        if emulator.type == Emulator.MuMuPlayer12 and "MuMuPlayerGlobal" not in emulator.path:
            options.append((_t("SelectCaptureListView", "Ipc (MuMuPlayer12 version >= 4.0)"), "", None))
            names.append("ipc")
            return options, 0 if device_manager.config.get('capture') == 'adb' else 1, names
    return options, 0, names


def interaction_options(device_manager, device: dict):
    """``(options, current_index, method_names)`` for the device's interaction methods."""

    if device['device'] == "windows":
        methods = device_manager.windows_capture_config.get('interaction', [])
        if isinstance(methods, str):
            methods = [methods]
        if not methods:
            return [(_t("SelectInteractionListView", "WindowsInteraction"), "", None)], 0, [None]
        names = device_manager.available_interaction_methods(device)
        options = [split_label(_t("SelectInteractionListView", name)) for name in names]
        current = (device_manager.get_preferred_interaction()
                   if hasattr(device_manager, 'get_preferred_interaction')
                   else device_manager.config.get("interaction"))
        index = names.index(current) if current in names else 0
        return [(title, description, None) for title, description in options], index, names
    if device['device'] == "adb":
        return [(_t("SelectInteractionListView", "ADBInteraction"), "", None)], 0, [None]
    if device['device'] == "browser":
        return [(_t("SelectInteractionListView", "BrowserInteraction"), "", None)], 0, [None]
    return [(_t("SelectInteractionListView", "Default Interaction"), "", None)], 0, [None]


def _draw_accent_check(painter: QPainter, cx: float, cy: float, color: QColor) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(QPen(color, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.drawLine(QPointF(cx - 4.5, cy + 0.2), QPointF(cx - 1.2, cy + 3.5))
    painter.drawLine(QPointF(cx - 1.2, cy + 3.5), QPointF(cx + 4.8, cy - 3.5))
    painter.restore()


class _HeaderStatusBadge(QWidget):
    """Borderless compact semantic status pill with a subtle leading dot."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._text = ""
        self._tone = "neutral"
        self.setFixedHeight(21)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        theme.changed.connect(self.update)

    def setText(self, text: str) -> None:
        self._text = text or ""
        if self._text:
            from PySide6.QtGui import QFontMetrics
            f = QFont(self.font())
            f.setPointSizeF(8.0)
            f.setWeight(QFont.Weight.DemiBold)
            w = max(48, QFontMetrics(f).horizontalAdvance(self._text) + 27)
        else:
            w = 0
        self.setFixedWidth(w)
        self.update()

    def text(self) -> str:
        return self._text

    def set_tone(self, tone: str) -> None:
        self._tone = tone or "neutral"
        self.update()

    def paintEvent(self, _event) -> None:
        if not self._text:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = theme.is_dark()
        rect = QRectF(self.rect())
        if self._tone == "success":
            dot = theme.color("success")
            bg = QColor(dot)
            bg.setAlphaF(0.20 if dark else 0.13)
            fg = dot
        else:
            dot = QColor("#94A3B8") if dark else QColor("#64748B")
            bg = QColor(255, 255, 255, 22) if dark else QColor(15, 23, 42, 15)
            fg = theme.color("text_secondary")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(bg))
        painter.drawRoundedRect(rect, 10.5, 10.5)
        painter.setBrush(QBrush(dot))
        painter.drawEllipse(QPointF(rect.left() + 10.0, rect.center().y()), 3.0, 3.0)
        f = QFont(self.font())
        f.setPointSizeF(8.0)
        f.setWeight(QFont.Weight.DemiBold)
        painter.setFont(f)
        painter.setPen(fg)
        painter.drawText(rect.adjusted(17.0, 0.0, -7.0, 0.0),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._text)
        painter.end()


class _InsetOptionRow(QPushButton):
    """Single borderless row inside the sunken Capture Method well; active row lifts as a crisp card."""

    def __init__(self, title: str, desc: str, selected: bool, *, show_divider: bool, parent=None):
        super().__init__(parent)
        self._title = title
        self._desc = desc
        self._selected = selected
        self._show_divider = show_divider
        self._hovered = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(38)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setToolTip(f"{title}\n{desc}" if desc else title)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def set_selected(self, selected: bool) -> None:
        if selected != self._selected:
            self._selected = selected
            self.update()

    def set_show_divider(self, show: bool) -> None:
        if show != self._show_divider:
            self._show_divider = show
            self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = theme.is_dark()
        enabled = self.isEnabled()
        rect = QRectF(self.rect())

        if self._show_divider and not self._selected:
            hair = QColor(255, 255, 255, 16) if dark else QColor(15, 23, 42, 18)
            painter.setPen(QPen(hair, 1.0))
            painter.drawLine(QPointF(rect.left() + 14.0, rect.top() + 0.5),
                             QPointF(rect.right() - 14.0, rect.top() + 0.5))

        if self._selected:
            pill = rect.adjusted(3.0, 2.0, -3.0, -2.0)
            accent = theme.accent()
            if not dark:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(QColor(15, 23, 42, 16)))
                painter.drawRoundedRect(pill.translated(0.0, 1.0), 9.0, 9.0)
            fill = QColor("#283148") if dark else QColor("#FFFFFF")
            border = QColor(accent.red(), accent.green(), accent.blue(), 118 if dark else 94)
            painter.setBrush(QBrush(fill))
            painter.setPen(QPen(border, 1.0))
            painter.drawRoundedRect(pill, 9.0, 9.0)
            # Crisp 3px left accent indicator bar
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(accent if enabled else theme.color("text_disabled")))
            painter.drawRoundedRect(QRectF(pill.left() + 4.0, pill.top() + 8.5, 3.0, pill.height() - 17.0), 1.5, 1.5)
        elif self._hovered and enabled:
            pill = rect.adjusted(3.0, 2.0, -3.0, -2.0)
            fill = QColor(255, 255, 255, 18) if dark else QColor(255, 255, 255, 130)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(fill))
            painter.drawRoundedRect(pill, 9.0, 9.0)

        fg = theme.color("text" if enabled else "text_disabled")
        muted = theme.color(("text_secondary" if self._selected else "text_tertiary") if enabled else "text_disabled")

        title_font = QFont(self.font())
        title_font.setPointSizeF(9.0)
        title_font.setWeight(QFont.Weight.DemiBold if self._selected else QFont.Weight.Normal)
        painter.setFont(title_font)
        painter.setPen(fg)
        title_w = min(136, max(76, int(rect.width() * 0.35)))
        title_rect = QRect(16, 0, title_w, int(rect.height()))
        fm_t = painter.fontMetrics()
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         fm_t.elidedText(self._title, Qt.TextElideMode.ElideRight, title_w))

        if self._desc:
            desc_font = QFont(self.font())
            desc_font.setPointSizeF(8.0)
            painter.setFont(desc_font)
            painter.setPen(muted)
            dx = 16 + title_w + 8
            dw = max(0, int(rect.width()) - dx - 34)
            if dw > 16:
                fm_d = painter.fontMetrics()
                painter.drawText(QRect(dx, 0, dw, int(rect.height())),
                                 Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                                 fm_d.elidedText(self._desc, Qt.TextElideMode.ElideRight, dw))

        if self._selected:
            _draw_accent_check(painter, rect.right() - 19.0, rect.center().y(),
                               theme.accent() if enabled else muted)
        painter.end()


class _InsetOptionList(QFrame):
    """Sunken grouped inset well with raised active row; updates selection in-place (zero shrink)."""

    selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows = []
        self._option_sig = ()
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 2, 0, 2)
        self._layout.setSpacing(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        theme.changed.connect(self.update)

    def _sync_dividers(self, current_index: int) -> None:
        for i, row in enumerate(self._rows):
            row.set_show_divider(i > 0 and i != current_index and (i - 1) != current_index)

    def set_options(self, options, current_index: int = 0) -> None:
        sig = tuple((opt[0] if len(opt) > 0 else "", opt[1] if len(opt) > 1 else "") for opt in options)
        if sig == self._option_sig and len(self._rows) == len(options):
            for i, row in enumerate(self._rows):
                row.set_selected(i == current_index)
            self._sync_dividers(current_index)
            self.setVisible(bool(options))
            return
        self._option_sig = sig
        while self._layout.count():
            item = self._layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self._rows.clear()
        for idx, (title, desc) in enumerate(sig):
            row = _InsetOptionRow(
                title, desc, idx == current_index,
                show_divider=(idx > 0 and idx != current_index and (idx - 1) != current_index),
                parent=self,
            )
            row.setEnabled(self.isEnabled())
            row.clicked.connect(lambda _c=False, i=idx: self._pick(i))
            self._layout.addWidget(row)
            row.show()
            self._rows.append(row)
        self.setVisible(bool(options))
        self.updateGeometry()

    def _pick(self, idx: int) -> None:
        for i, row in enumerate(self._rows):
            row.set_selected(i == idx)
        self._sync_dividers(idx)
        self.selected.emit(idx)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == event.Type.EnabledChange:
            en = self.isEnabled()
            for row in self._rows:
                row.setEnabled(en)
                row.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = theme.is_dark()
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        fill = QColor(0, 0, 0, 74) if dark else QColor(15, 23, 42, 11)
        border = QColor(255, 255, 255, 20) if dark else QColor(15, 23, 42, 24)
        painter.setBrush(QBrush(fill))
        painter.setPen(QPen(border, 1.0))
        painter.drawRoundedRect(rect, 12.0, 12.0)
        painter.end()


class _CompactOptionCard(QPushButton):
    """Tactile card for side-by-side 2-column Interaction Method selection (raised active / sunken idle)."""

    def __init__(self, title: str, desc: str, selected: bool, parent=None):
        super().__init__(parent)
        self._title = title
        self._desc = desc
        self._selected = selected
        self._hovered = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(50)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setToolTip(f"{title}\n{desc}" if desc else title)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def set_selected(self, selected: bool) -> None:
        if selected != self._selected:
            self._selected = selected
            self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = theme.is_dark()
        enabled = self.isEnabled()
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -1.5)
        accent = theme.accent()
        if self._selected:
            if not dark:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(QColor(accent.red(), accent.green(), accent.blue(), 22)))
                painter.drawRoundedRect(rect.translated(0.0, 1.0), 11.0, 11.0)
            fill = QColor("#283148") if dark else QColor("#FFFFFF")
            border = QColor(accent.red(), accent.green(), accent.blue(), 138 if dark else 112)
            pen_w = 1.2
        else:
            if dark:
                fill = QColor(255, 255, 255, 20) if (self._hovered and enabled) else QColor(0, 0, 0, 74)
                border = QColor(255, 255, 255, 26 if (self._hovered and enabled) else 20)
            else:
                fill = QColor(255, 255, 255, 165) if (self._hovered and enabled) else QColor(15, 23, 42, 11)
                border = QColor(15, 23, 42, 34 if (self._hovered and enabled) else 24)
            pen_w = 1.0
        painter.setBrush(QBrush(fill))
        painter.setPen(QPen(border, pen_w))
        painter.drawRoundedRect(rect, 11.0, 11.0)

        fg = theme.color("text" if enabled else "text_disabled")
        muted = theme.color(("text_secondary" if self._selected else "text_tertiary") if enabled else "text_disabled")
        tf = QFont(self.font())
        tf.setPointSizeF(9.0)
        tf.setWeight(QFont.Weight.DemiBold)
        painter.setFont(tf)
        painter.setPen(fg)
        tw = max(0, int(rect.width()) - 38)
        painter.drawText(QRect(12, 6, tw, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         painter.fontMetrics().elidedText(self._title, Qt.TextElideMode.ElideRight, tw))

        if self._desc:
            df = QFont(self.font())
            df.setPointSizeF(7.8)
            painter.setFont(df)
            painter.setPen(muted)
            dw = max(0, int(rect.width()) - 24)
            painter.drawText(QRect(12, 25, dw, 17), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                             painter.fontMetrics().elidedText(self._desc, Qt.TextElideMode.ElideRight, dw))

        if self._selected:
            _draw_accent_check(painter, rect.right() - 16.0, 16.0,
                               accent if enabled else muted)
        painter.end()


class _PairOptionGroup(QWidget):
    """Uses 2 side-by-side cards for exactly 2 options; updates selection in-place (zero shrink)."""

    selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cards = []
        self._option_sig = ()
        self._outer = QVBoxLayout(self)
        self._outer.setContentsMargins(0, 0, 0, 0)
        self._outer.setSpacing(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        theme.changed.connect(self.update)

    def set_options(self, options, current_index: int = 0) -> None:
        sig = tuple((opt[0] if len(opt) > 0 else "", opt[1] if len(opt) > 1 else "") for opt in options)
        if sig == self._option_sig:
            if len(options) == 2 and len(self._cards) == 2:
                for i, card in enumerate(self._cards):
                    card.set_selected(i == current_index)
                self.setVisible(True)
                return
            if len(options) != 2:
                insets = self.findChildren(_InsetOptionList)
                if len(insets) == 1:
                    insets[0].set_options(options, current_index)
                    self.setVisible(bool(options))
                    return
        self._option_sig = sig
        while self._outer.count():
            item = self._outer.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
            elif item.layout() is not None:
                sub = item.layout()
                while sub.count():
                    sw = sub.takeAt(0).widget()
                    if sw is not None:
                        sw.hide()
                        sw.setParent(None)
                        sw.deleteLater()
        self._cards.clear()
        if len(options) == 2:
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)
            for idx, (title, desc) in enumerate(sig):
                card = _CompactOptionCard(title, desc, idx == current_index, self)
                card.setEnabled(self.isEnabled())
                card.clicked.connect(lambda _c=False, i=idx: self._pick(i))
                row.addWidget(card, 1)
                card.show()
                self._cards.append(card)
            self._outer.addLayout(row)
        elif options:
            inset = _InsetOptionList(self)
            inset.setEnabled(self.isEnabled())
            inset.set_options(options, current_index)
            inset.selected.connect(self.selected.emit)
            inset.show()
            self._outer.addWidget(inset)
        self.setVisible(bool(options))
        self.updateGeometry()

    def _pick(self, idx: int) -> None:
        for i, card in enumerate(self._cards):
            card.set_selected(i == idx)
        self.selected.emit(idx)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == event.Type.EnabledChange:
            en = self.isEnabled()
            for card in self._cards:
                card.setEnabled(en)
                card.update()
            for child in self.findChildren(_InsetOptionList):
                child.setEnabled(en)


class ConnectionPopover(Popover):
    """Target window, capture and interaction settings plus diagnostics in frosted Liquid Glass."""

    changed = Signal()
    capture_finished = Signal(object)

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self._shadow._radius = 18.0
        self._frosted_pix: QPixmap | None = None
        self._frosted_key = None
        self.setFixedWidth(self._compute_popover_width())
        self._devices = []
        self._capture_names = []
        self._interaction_names = []

        self.status_pill = _HeaderStatusBadge(self)
        close_button = Button(icon="x", variant="subtle", size="small")
        close_button.setToolTip(self.tr("Close") + " (Esc)")
        close_button.clicked.connect(self.close_popover)
        self._header_widget = QWidget(self)
        header = QHBoxLayout(self._header_widget)
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)
        header.addWidget(Label(self.tr("Game window"), "subtitle"))
        header.addWidget(self.status_pill)
        header.addStretch(1)
        header.addWidget(close_button)

        self.window_combo = ComboBox()
        self.window_combo.setMinimumWidth(0)
        self.window_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.window_combo.activated.connect(self._on_window_picked)
        self.refresh_button = Button(icon="refresh")
        self.refresh_button.setFixedSize(34, 34)
        self.refresh_button.setToolTip(_t("StartTab", "Refresh"))
        self.refresh_button.clicked.connect(self._refresh_devices)
        pick_row = QHBoxLayout()
        pick_row.setContentsMargins(0, 0, 0, 0)
        pick_row.setSpacing(8)
        pick_row.addWidget(self.window_combo, 1)
        pick_row.addWidget(self.refresh_button)

        self.details_label = Label("", "caption", tabular=True)
        self.details_label.setMinimumWidth(0)
        self.details_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.screenshot_button = Button(_t("StartCard", "Capture"), "camera", size="small")
        self.screenshot_button.clicked.connect(self._capture)

        self.capture_group = _InsetOptionList()
        self.capture_group.selected.connect(self._on_capture_picked)
        self.interaction_group = _PairOptionGroup()
        self.interaction_group.selected.connect(self._on_interaction_picked)

        export_button = Button(_t("StartTab", "Export Logs"), "export", "subtle", "small")
        folders_button = Button(self.tr("Open folder"), "folder", "subtle", "small")
        self._folders_button = folders_button
        folders_menu = QMenu(folders_button)
        folders_menu.addAction(_t("StartTab", "Install Folder"), diagnostics.open_install_folder)
        folders_menu.addAction(_t("StartTab", "Screenshot Folder"), diagnostics.open_screenshot_folder)
        folders_menu.addAction(_t("StartTab", "Log Folder"), diagnostics.open_log_folder)
        folders_button.clicked.connect(lambda: folders_menu.exec(folders_button.mapToGlobal(
            folders_button.rect().bottomLeft())))
        log_button = Button(_t("StartTab", "View Log"), "file", "subtle", "small")
        log_button.clicked.connect(self._view_log)
        ocr_button = Button("OCR", "text", "subtle", "small")
        ocr_button.clicked.connect(diagnostics.ocr_log)
        export_button.clicked.connect(diagnostics.export_logs)

        tools = QHBoxLayout()
        tools.setContentsMargins(0, 0, 0, 0)
        tools.setSpacing(6)
        for button in (export_button, folders_button, log_button, ocr_button):
            button.setMinimumWidth(0)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            tools.addWidget(button, 1)

        self.boxes_switch = Switch()
        self.boxes_switch.toggled.connect(self._on_boxes_toggled)
        boxes_row = QHBoxLayout()
        boxes_row.setContentsMargins(2, 0, 0, 0)
        boxes_row.addWidget(Label(_t("StartTab", "Enable Boxes"), "secondary"))
        boxes_row.addStretch(1)
        boxes_row.addWidget(self.boxes_switch)

        self.running_hint_row = QWidget()
        hint_layout = QHBoxLayout(self.running_hint_row)
        hint_layout.setContentsMargins(0, 0, 0, 0)
        hint_layout.setSpacing(8)
        self.running_hint = Label(self.tr("Pause to switch window or capture method."), "caption")
        self.running_hint.setWordWrap(True)
        self.pause_now_button = Button(_t("LogWindow", "Pause"), "pause", "tonal", "small")
        self.pause_now_button.clicked.connect(self._pause_executor)
        hint_layout.addWidget(self.running_hint, 1)
        hint_layout.addWidget(self.pause_now_button)
        self.running_hint_row.hide()

        self._tool_sep = QFrame()
        self._tool_sep.setFixedHeight(1)
        self._tool_sep.setObjectName("popoverHairline")

        self.scroll_content = QWidget()
        self.scroll_content.setObjectName("scrollContents")
        self.scroll_content.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        body_layout = QVBoxLayout(self.scroll_content)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(8)
        body_layout.addLayout(pick_row)
        body_layout.addWidget(self.running_hint_row)
        detail_row = QHBoxLayout()
        detail_row.setContentsMargins(2, 0, 0, 0)
        detail_row.setSpacing(8)
        detail_row.addWidget(self.details_label, 1)
        detail_row.addWidget(self.screenshot_button)
        body_layout.addLayout(detail_row)
        body_layout.addSpacing(4)
        body_layout.addWidget(Label(_t("StartTab", "Capture Method"), "section"))
        body_layout.addWidget(self.capture_group)
        body_layout.addSpacing(4)
        body_layout.addWidget(Label(_t("StartTab", "Choose Interaction"), "section"))
        body_layout.addWidget(self.interaction_group)
        body_layout.addSpacing(4)
        body_layout.addWidget(self._tool_sep)
        body_layout.addLayout(boxes_row)
        body_layout.addLayout(tools)

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setWidget(self.scroll_content)
        self.scroll_area.viewport().installEventFilter(self)
        install_smooth_scroll(self.scroll_area)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 18)
        layout.setSpacing(10)
        layout.addWidget(self._header_widget)
        layout.addWidget(self.scroll_area, 1)

        theme.changed.connect(self._on_theme_changed)
        self._refresh_tool_styles()

    def eventFilter(self, watched, event) -> bool:
        if not shiboken6.isValid(self):
            return False
        sa = getattr(self, "scroll_area", None)
        if sa is not None and shiboken6.isValid(sa) and watched is sa.viewport() \
                and event.type() == QEvent.Type.Resize:
            sc = getattr(self, "scroll_content", None)
            if sc is not None and shiboken6.isValid(sc):
                vp_w = sa.viewport().width()
                if vp_w > 1 and sc.width() != vp_w:
                    sc.setFixedWidth(vp_w)
        return super().eventFilter(watched, event)

    def _on_theme_changed(self) -> None:
        self._frosted_pix = None
        self._frosted_key = None
        self._refresh_tool_styles()
        if self.isVisible():
            self._capture_frosted()
            self.update()

    def _refresh_tool_styles(self) -> None:
        if not shiboken6.isValid(self):
            return
        dark = theme.is_dark()
        hair = "rgba(255, 255, 255, 22)" if dark else "rgba(15, 23, 42, 16)"
        if shiboken6.isValid(self._tool_sep):
            self._tool_sep.setStyleSheet(f"QFrame#popoverHairline {{ background: {hair}; border: 0; }}")
        if shiboken6.isValid(self._folders_button):
            self._folders_button.set_icon(kit_icon("folder", "text_secondary"))

    def _capture_frosted(self) -> None:
        host = self.parentWidget()
        if host is None or not shiboken6.isValid(host) or not host.isVisible():
            self._frosted_pix = None
            return
        if reduced_transparency():
            self._frosted_pix = None
            return
        target_x = self._target_x if self._animating else self.x()
        target_global = QRect(host.mapToGlobal(QPoint(target_x, self._target_y)), self.size())
        key = (target_global.x(), target_global.y(), target_global.width(), target_global.height(), theme.is_dark())
        if key == self._frosted_key and self._frosted_pix is not None:
            return
        self._frosted_key = key
        self._frosted_pix = grab_frosted_backdrop(
            host,
            target_global,
            dark=theme.is_dark(),
            blur_sigma=8.0,
            wash_alpha=0.58 if theme.is_dark() else 0.60,
            sat_boost=1.24,
            exclude_widgets=(self, self._shadow, self._reveal),
        )

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        dark = theme.is_dark()
        rect = QRectF(self.rect())
        clip = QPainterPath()
        clip.addRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 17.5, 17.5)
        painter.save()
        painter.setClipPath(clip)
        if self._frosted_pix is not None and not self._frosted_pix.isNull() and not reduced_transparency():
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            painter.drawPixmap(rect, self._frosted_pix, QRectF(self._frosted_pix.rect()))
        else:
            painter.fillRect(rect, theme.color("surface"))
        # Delicate translucent top sheen (kept light so the frosted blur shines through the header).
        hv = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + 38.0))
        hv.setColorAt(0.0, QColor(255, 255, 255, 20 if dark else 48))
        hv.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillRect(QRectF(rect.left(), rect.top(), rect.width(), 38.0), hv)
        painter.restore()
        paint_glass_rim(painter, rect, 18.0, dark)
        painter.end()

    def _prepare_before_reveal(self) -> None:
        self._frosted_key = None
        self._capture_frosted()

    def popup(self, anchor: QWidget, above: bool = True, gap: int = 8) -> None:
        self._frosted_key = None
        super().popup(anchor, above=above, gap=gap)
        if not self._animating:
            self._capture_frosted()
            self.update()

    def _compute_popover_width(self, host=None) -> int:
        win = host if host is not None else self.parentWidget()
        if win is None:
            return POPOVER_WIDTH
        win_w = win.width()
        if win_w <= 24:
            return POPOVER_WIDTH
        return min(POPOVER_WIDTH, win_w - 24)

    def reposition(self) -> None:
        if self._anchor is None:
            return
        window = self.parentWidget()
        target_w = self._compute_popover_width(window)
        if self.width() != target_w:
            self.setFixedWidth(target_w)
        if window is None:
            super().reposition()
            return
        outer = self.layout()
        inner = self.scroll_content.layout()
        if outer is not None and inner is not None:
            margins = outer.contentsMargins()
            inner_w = max(1, target_w - margins.left() - margins.right() - 2)
            self.scroll_content.setFixedWidth(inner_w)
            self._activate_subtree(self.scroll_content)
            self._activate_subtree(self)
            content_h = inner.totalHeightForWidth(inner_w) if inner.hasHeightForWidth() \
                else inner.totalSizeHint().height()
            header_h = self._header_widget.sizeHint().height()
            desired_h = margins.top() + margins.bottom() + header_h + outer.spacing() + content_h + 2
            max_h = max(140, window.height() - 16)
            if desired_h > max_h:
                sb_w = max(10, self.scroll_area.verticalScrollBar().sizeHint().width())
                self.scroll_content.setFixedWidth(max(1, inner_w - sb_w))
            self.resize(target_w, min(desired_h, max_h))
            top_left = self._anchor.mapTo(window, QPoint(0, 0))
            x = max(8, min(top_left.x(), window.width() - self.width() - 8))
            space_above = max(0, top_left.y() - self._gap - 8)
            space_below = max(0, window.height() - (top_left.y() + self._anchor.height() + self._gap) - 8)
            use_above = self._above
            if use_above and self.height() > space_above and space_below > space_above:
                use_above = False
            elif not use_above and self.height() > space_below and space_above > space_below:
                use_above = True
            self._active_above = use_above
            y = (top_left.y() - self.height() - self._gap) if use_above \
                else (top_left.y() + self._anchor.height() + self._gap)
            self._target_x = x
            self._target_y = max(8, min(y, window.height() - self.height() - 8))
            self._seam_y = self._compute_seam_y()
            if self._animating:
                self.move(-self.width() - 40, self._target_y)
                if shiboken6.isValid(self._reveal) and self._reveal.isVisible():
                    self._reveal.update_bounds(
                        QRectF(self._target_x, self._target_y, self.width(), self.height()),
                        seam_y=self._seam_y,
                        from_top=(not self._active_above),
                    )
                return
            self.move(self._target_x, self._target_y)
            if self.isVisible():
                self._capture_frosted()
                self.update()
            if self.isVisible() and not self._spring.is_running():
                self._shadow.sync(1.0)
            return
        super().reposition()

    # --- state ----------------------------------------------------------------

    def refresh(self, finished: bool = True) -> None:
        from ok import og
        device_manager = og.device_manager
        self._devices = list(device_manager.get_devices())
        preferred = device_manager.config.get("preferred")
        self.window_combo.blockSignals(True)
        self.window_combo.clear()
        current = -1
        for row, device in enumerate(self._devices):
            self.window_combo.addItem(device_label(device))
            self.window_combo.setItemData(row, device_label(device), Qt.ItemDataRole.ToolTipRole)
            if device.get('imei') == preferred:
                current = row
        if current >= 0:
            self.window_combo.setCurrentIndex(current)
        self.window_combo.blockSignals(False)
        if finished:
            self.refresh_button.setEnabled(True)
        self._refresh_device_state()
        self.boxes_switch.blockSignals(True)
        self.boxes_switch.setChecked(bool(og.app.overlay_state()['boxes']))
        self.boxes_switch.blockSignals(False)

    def _refresh_device_state(self) -> None:
        from ok import og
        device_manager = og.device_manager
        device = device_manager.get_preferred_device()
        editable = og.executor.paused
        for widget in (self.window_combo, self.capture_group, self.interaction_group):
            widget.setEnabled(editable)
        self.running_hint_row.setVisible(not editable)
        if device is None:
            self.status_pill.setText(_t("StartTab", "Disconnected"))
            self.status_pill.set_tone("neutral")
            self.details_label.setText(self.tr("Launch the game to connect automatically"))
            self.capture_group.set_options([])
            self.interaction_group.set_options([])
            return
        connected = bool(device.get('connected'))
        self.status_pill.setText(_t("StartTab", "Connected") if connected else _t("StartTab", "Disconnected"))
        self.status_pill.set_tone("success" if connected else "neutral")
        if connected:
            self.details_label.setText(device_details(device))
        else:
            self.details_label.setText("未检测到运行中的窗口，启动游戏后自动连接")
        options, index, self._capture_names = capture_options(device_manager, device)
        self.capture_group.set_options(options, index)
        options, index, self._interaction_names = interaction_options(device_manager, device)
        self.interaction_group.set_options(options, index)
        if self.isVisible():
            self.reposition()

    # --- actions --------------------------------------------------------------

    def _pause_executor(self) -> None:
        from ok import og
        og.executor.pause()
        self._refresh_device_state()
        self.changed.emit()

    def _on_window_picked(self, index: int) -> None:
        from ok import og
        if 0 <= index < len(self._devices):
            og.device_manager.set_preferred_device(index=index)
            self._refresh_device_state()
            self.changed.emit()

    def _refresh_devices(self) -> None:
        from ok import og
        self.refresh_button.setEnabled(False)
        og.device_manager.refresh()

    def _on_capture_picked(self, index: int) -> None:
        from ok import og
        if index < len(self._capture_names) and self._capture_names[index]:
            og.device_manager.set_capture(self._capture_names[index])
        elif index < len(self._capture_names):
            og.device_manager.set_capture("windows")
        self._refresh_device_state()
        self.changed.emit()

    def _on_interaction_picked(self, index: int) -> None:
        from ok import og
        if index < len(self._interaction_names) and self._interaction_names[index]:
            og.device_manager.set_interaction(self._interaction_names[index])
        self.changed.emit()

    def _view_log(self) -> None:
        from ok.ui.qt.Communicate import communicate
        self.close_popover()
        communicate.tab.emit("log")

    def _on_boxes_toggled(self, checked: bool) -> None:
        from ok import og
        og.app.set_overlay_setting('boxes', checked)

    def _capture(self) -> None:
        self.screenshot_button.setEnabled(False)
        diagnostics.capture_screenshot(done=self.capture_finished.emit)

    def _on_capture_finished(self, path) -> None:
        """Show a new screenshot on the Diagnosis page."""
        self.screenshot_button.setEnabled(True)
        page = getattr(self.window(), 'diagnosis_page', None)
        if not path or page is None:
            return
        from ok.ui.qt.Communicate import communicate
        self.close_popover()
        communicate.tab.emit("diagnosis")
        page.select_path(path)
