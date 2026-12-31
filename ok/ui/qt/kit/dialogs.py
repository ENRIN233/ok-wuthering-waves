from PySide6.QtCore import QEvent, QEventLoop, QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import _CrossfadeBlender, _PageFadeDriver
from ok.ui.qt.kit.spring import should_skip_motion
from ok.ui.qt.kit.surface import paint_ambient_shadow
from ok.ui.qt.kit.theme import Backdrop, theme

DIALOG_OPEN_DURATION = 220
DIALOG_CLOSE_DURATION = 170


class DialogPanel(QFrame):
    """The elevated glass card that holds a dialog's content."""


class _MessageScrollArea(QScrollArea):
    def __init__(self, label: Label, parent: QWidget):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.setWidget(label)
        label.setAutoFillBackground(False)
        from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll
        install_smooth_scroll(self)

    def sizeHint(self) -> QSize:
        return self.widget().sizeHint()

    def minimumSizeHint(self) -> QSize:
        return QSize(0, 0)


class Dialog(QWidget):
    """A modal dialog drawn inside its window over a dimmed backdrop with 9-slice shadow.

    Open and close animations crossfade a single opaque backdrop snapshot into a
    pre-composited (backdrop + scrim + shadow + panel) frame via ``_CrossfadeBlender``
    on a symmetric ``smoothstep`` curve: zero underlying window repaints, zero
    ``QGraphicsOpacityEffect`` offscreen buffers, zero vertical pixel stepping, and
    continuous mid-flight reversal.
    """

    accepted = Signal()
    rejected = Signal()

    def __init__(self, parent: QWidget, title: str, message: str = None, ok_text: str = None,
                 cancel_text: str = None, danger: bool = False, width: int = 440, min_width: int = None,
                 *, scroll_message: bool = False):
        window = parent.window() if parent is not None else None
        super().__init__(window)
        self._result = False
        self._loop = None
        self._width = width
        self._min_width = min_width
        self._danger = bool(danger)
        self._prev_focus = None
        self.choice = None
        self._progress = 1.0
        self._closing = False
        self._pending_result = None
        self._target_panel_y = 0
        self._panel_snapshot: QPixmap | None = None
        self._bg_pix: QPixmap | None = None
        self._end_pix: QPixmap | None = None
        self._blender = _CrossfadeBlender()
        self._panel_masked = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.panel = DialogPanel(self)
        if min_width is None:
            self.panel.setFixedWidth(width)
        self.title_label = Label(title, "subtitle", self.panel, word_wrap=True)
        self.title_label.setObjectName("dialogTitle")
        self.title_label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.message_label = Label(message or "", "secondary", self.panel, word_wrap=True)
        self.message_label.setObjectName("dialogMessage")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.message_label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self._message_scroll = _MessageScrollArea(self.message_label, self.panel) if scroll_message else None
        self.message_label.setVisible(bool(message))
        if self._message_scroll is not None:
            self._message_scroll.setVisible(bool(message))
        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 4, 0, 0)
        self.body.setSpacing(10)

        self.cancel_button = Button(cancel_text or self.tr("Cancel"))
        self.ok_button = Button(ok_text or self.tr("OK"), variant="danger" if danger else "primary")
        self.cancel_button.clicked.connect(self.reject)
        self.ok_button.clicked.connect(self.accept)
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        buttons.addStretch(1)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.ok_button)
        self._buttons = buttons

        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(self.title_label)
        layout.addWidget(self._message_scroll if scroll_message else self.message_label)
        layout.addLayout(self.body)
        layout.addSpacing(4)
        layout.addLayout(buttons)

        self._fade = _PageFadeDriver(
            DIALOG_OPEN_DURATION,
            on_update=self._step_fade,
            on_rest=self._on_fade_rest,
            owner=self,
        )

        if window is not None:
            window.installEventFilter(self)
        theme.changed.connect(self._on_theme_changed)
        theme.install(self)
        self.hide()

    def set_cancel_visible(self, visible: bool) -> None:
        self.cancel_button.setVisible(visible)

    def add_button(self, key: str, text: str, variant: str = "secondary") -> Button:
        """Add a button left of Cancel; clicking it rejects with ``choice == key``."""
        button = Button(text, variant=variant, parent=self.panel)
        button.clicked.connect(lambda: self._finish(False, key))
        self._buttons.insertWidget(1, button)
        return button

    def validate(self) -> bool:
        """Override to keep the dialog open when its input is not acceptable."""
        return True

    def result(self) -> bool:
        return self._result

    def _on_theme_changed(self) -> None:
        self._release_crossfade_buffers(drop_backdrop=True)

    def _matches_current_metrics(self, pix: QPixmap | None) -> bool:
        if pix is None or pix.isNull():
            return False
        dpr = max(1.0, float(self.devicePixelRatioF()))
        expected_w = max(1, round(self.width() * dpr))
        expected_h = max(1, round(self.height() * dpr))
        return pix.width() == expected_w and pix.height() == expected_h

    def _capture_backdrop(self) -> QPixmap | None:
        parent = self.parentWidget()
        if parent is None or not parent.isVisible():
            return None
        size = self.size()
        if size.width() <= 0 or size.height() <= 0 or parent.size() != size:
            return None
        dpr = max(1.0, float(self.devicePixelRatioF()))
        pix = QPixmap(max(1, round(size.width() * dpr)), max(1, round(size.height() * dpr)))
        pix.setDevicePixelRatio(dpr)
        # Use window color without a DWM backdrop; keep sidebar color under Mica/Acrylic
        # so translucent frames never leak black.
        bg_token = "window" if theme.backdrop() == Backdrop.NONE else "sidebar"
        pix.fill(theme.color(bg_token))
        parent.render(
            pix,
            QPoint(0, 0),
            QRegion(0, 0, size.width(), size.height()),
            QWidget.RenderFlag.DrawWindowBackground | QWidget.RenderFlag.DrawChildren,
        )
        return pix if not pix.isNull() else None

    def _capture_panel_snapshot(self) -> QPixmap | None:
        size = self.panel.size()
        if size.width() <= 0 or size.height() <= 0:
            return None
        dpr = max(1.0, float(self.devicePixelRatioF()))
        pix = QPixmap(max(1, round(size.width() * dpr)), max(1, round(size.height() * dpr)))
        pix.setDevicePixelRatio(dpr)
        pix.fill(Qt.GlobalColor.transparent)
        was_masked = self._panel_masked
        if was_masked:
            self.panel.clearMask()
        try:
            self.panel.render(
                pix,
                QPoint(0, 0),
                QRegion(0, 0, size.width(), size.height()),
                QWidget.RenderFlag.DrawWindowBackground | QWidget.RenderFlag.DrawChildren,
            )
        finally:
            if was_masked:
                self.panel.setMask(QRegion(-1, -1, 1, 1))
        return pix if not pix.isNull() else None

    def _bake_end_frame(self, bg_pix: QPixmap, panel_snap: QPixmap) -> QPixmap:
        end_pix = QPixmap(bg_pix)
        end_pix.setDevicePixelRatio(bg_pix.devicePixelRatioF() or 1.0)
        painter = QPainter(end_pix)
        painter.fillRect(self.rect(), QColor(theme.color("scrim")))
        panel_rect = QRectF(self.panel.x(), self._target_panel_y, self.panel.width(), self.panel.height())
        base_alpha = 112 if theme.is_dark() else 52
        paint_ambient_shadow(
            painter,
            panel_rect,
            16.0,
            spread=26,
            alpha=base_alpha,
            opacity=1.0,
            y_offset=7.0,
            smooth=False,
        )
        painter.drawPixmap(QPoint(self.panel.x(), self._target_panel_y), panel_snap)
        painter.end()
        return end_pix

    def _mask_panel(self) -> None:
        if not self._panel_masked:
            self.panel.setMask(QRegion(-1, -1, 1, 1))
            self._panel_masked = True

    def _unmask_panel(self) -> None:
        if self._panel_masked:
            self._panel_masked = False
            try:
                self.panel.clearMask()
            except RuntimeError:
                pass

    def _release_crossfade_buffers(self, *, drop_backdrop: bool = False) -> None:
        self._blender.clear()
        self._end_pix = None
        self._panel_snapshot = None
        if drop_backdrop:
            self._bg_pix = None
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)

    def _has_opaque_crossfade(self) -> bool:
        return self._blender.ready() or (self._bg_pix is not None and self._end_pix is not None)

    def _step_fade(self, value: float) -> None:
        self._progress = max(0.0, min(1.0, float(value)))
        self.update()

    def _on_fade_rest(self) -> None:
        if self._closing:
            self._finalize_close()
        else:
            self._settle_enter()

    def _settle_enter(self) -> None:
        if self._closing:
            self._finalize_close()
            return
        self._fade.stop()
        self._progress = 1.0
        # Keep _bg_pix only while this modal dialog stays open so closing can
        # crossfade smoothly without hiding self; freed on close/resize/theme change.
        self._release_crossfade_buffers(drop_backdrop=False)
        self._unmask_panel()
        self.panel.move(self.panel.x(), self._target_panel_y)
        self.update()

    def _first_body_input(self) -> QWidget | None:
        def _find(layout) -> QWidget | None:
            if layout is None:
                return None
            for i in range(layout.count()):
                item = layout.itemAt(i)
                if item is None:
                    continue
                child_lay = item.layout()
                if child_lay is not None:
                    found = _find(child_lay)
                    if found is not None:
                        return found
                    continue
                widget = item.widget()
                if widget is None or not widget.isVisibleTo(self.panel) or not widget.isEnabled():
                    continue
                for candidate in [widget, *widget.findChildren(QWidget)]:
                    if (not candidate.isVisibleTo(self.panel) or not candidate.isEnabled()
                            or candidate.focusPolicy() == Qt.FocusPolicy.NoFocus):
                        continue
                    if isinstance(candidate, QLineEdit):
                        if isinstance(candidate.parentWidget(), QComboBox):
                            continue
                        if not candidate.isReadOnly():
                            return candidate
                    elif isinstance(candidate, QTextEdit):
                        if not candidate.isReadOnly():
                            return candidate
                    elif isinstance(candidate, QComboBox):
                        return candidate
            return None

        return _find(self.body)

    def _apply_initial_focus(self) -> None:
        if self._danger:
            if self.cancel_button.isVisible():
                self.cancel_button.setFocus()
            else:
                self.ok_button.setFocus()
            return
        first_input = self._first_body_input()
        if first_input is not None:
            first_input.setFocus()
        else:
            self.ok_button.setFocus()

    def open(self) -> None:
        was_closing = self._closing
        self._result = False
        self.choice = None
        self._closing = False
        self._pending_result = None
        if self.parentWidget() is not None and not was_closing:
            self._prev_focus = self.parentWidget().focusWidget()
        if self._min_width is None:
            fixed = self.panel.minimumWidth()
            if fixed == self.panel.maximumWidth() and fixed > self._width:
                self._width = fixed
        if was_closing and self._fade.is_running() and self._has_opaque_crossfade():
            self.show()
            self.raise_()
            self._apply_initial_focus()
            if should_skip_motion(self):
                self._fade.stop()
                self._settle_enter()
                return
            dur = max(80, round(DIALOG_OPEN_DURATION * abs(1.0 - self._progress)))
            self._fade.start_from(self._progress, 1.0, duration_ms=dur)
            return

        self._fade.stop()
        self._release_crossfade_buffers(drop_backdrop=True)
        self._unmask_panel()
        self._fit()
        self._target_panel_y = self.panel.y()
        # Capture underlying window before self.show() so self never leaks into bg_pix.
        bg_pix = self._capture_backdrop() if not self.isVisible() else None
        self.show()
        self.raise_()
        self._apply_initial_focus()
        if should_skip_motion(self):
            self._settle_enter()
            return
        panel_snap = self._capture_panel_snapshot()
        if bg_pix is not None and panel_snap is not None:
            end_pix = self._bake_end_frame(bg_pix, panel_snap)
            dpr = max(1.0, float(self.devicePixelRatioF()))
            self._bg_pix = bg_pix
            self._end_pix = end_pix
            self._panel_snapshot = panel_snap
            self._blender.prepare(bg_pix, end_pix, dpr=dpr)
            self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
            self._mask_panel()
            self._progress = 0.0
            self._fade.start_from(0.0, 1.0, duration_ms=DIALOG_OPEN_DURATION)
            self.update()
            return
        if panel_snap is not None:
            self._panel_snapshot = panel_snap
            self._mask_panel()
        self._progress = 0.0
        self._fade.start_from(0.0, 1.0, duration_ms=DIALOG_OPEN_DURATION)
        self.update()

    def exec(self) -> bool:
        self.open()
        self._loop = QEventLoop(self)
        self._loop.exec()
        self._loop = None
        return self._result

    def accept(self) -> None:
        if self.validate():
            self._finish(True, "ok")

    def reject(self) -> None:
        self._finish(False, "cancel")

    def _finish(self, result: bool, choice: str = None) -> None:
        if self._closing:
            return
        if not self.isVisible() and self._loop is None:
            return
        self._result = result
        self.choice = choice
        self._closing = True
        self._pending_result = result
        if not self.isVisible() or should_skip_motion(self):
            self._fade.stop()
            self._finalize_close()
            return
        if self._fade.is_running() and self._has_opaque_crossfade():
            dur = max(70, round(DIALOG_CLOSE_DURATION * abs(self._progress)))
            self._fade.start_from(self._progress, 0.0, duration_ms=dur)
            return

        self._fade.stop()
        # Re-capture live panel so scrolling/filtering done while open fades out cleanly.
        panel_snap = self._capture_panel_snapshot()
        bg_pix = self._bg_pix if self._matches_current_metrics(self._bg_pix) else None
        if bg_pix is not None and panel_snap is not None:
            end_pix = self._bake_end_frame(bg_pix, panel_snap)
            dpr = max(1.0, float(self.devicePixelRatioF()))
            self._end_pix = end_pix
            self._panel_snapshot = panel_snap
            self._blender.prepare(bg_pix, end_pix, dpr=dpr)
            self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
            self._mask_panel()
            self._progress = 1.0
            self._fade.start_from(1.0, 0.0, duration_ms=DIALOG_CLOSE_DURATION)
            self.update()
            return
        self._release_crossfade_buffers(drop_backdrop=False)
        if panel_snap is not None:
            self._panel_snapshot = panel_snap
            self._mask_panel()
        self._fade.start_from(self._progress, 0.0, duration_ms=DIALOG_CLOSE_DURATION)
        self.update()

    def _finalize_close(self) -> None:
        import shiboken6
        result = bool(self._pending_result)
        self._fade.stop()
        self._closing = False
        self._pending_result = None
        self._release_crossfade_buffers(drop_backdrop=True)
        self._unmask_panel()
        self.hide()
        prev = self._prev_focus
        self._prev_focus = None
        if prev is not None and shiboken6.isValid(prev) and prev.isVisible() and prev.isEnabled():
            prev.setFocus()
        (self.accepted if result else self.rejected).emit()
        if self._loop is not None:
            self._loop.quit()

    def _fit(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            self.panel.adjustSize()
            self._target_panel_y = self.panel.y()
            return
        self.setGeometry(parent.rect())
        margin = 24
        max_width = min(self._width, max(240, self.width() - 2 * margin))
        if self._min_width is None:
            self.panel.setFixedWidth(max_width)
        else:
            self.panel.setMinimumWidth(min(self._min_width, max_width))
            self.panel.setMaximumWidth(max_width)
        if self._message_scroll is not None:
            has_message = not self.message_label.isHidden()
            self._message_scroll.setVisible(has_message)
            if has_message:
                self._message_scroll.setMaximumHeight(0)
                self.panel.adjustSize()
                avail = self.height() - 2 * margin - self.panel.height()
                self._message_scroll.setMaximumHeight(max(min(80, max(0, self.height() - 2 * margin)), avail))
        self.panel.adjustSize()
        self.panel.move((self.width() - self.panel.width()) // 2, max(margin, (self.height() - self.panel.height()) // 2))
        self._target_panel_y = self.panel.y()

    def eventFilter(self, watched, event) -> bool:
        if watched is self.parentWidget() and event.type() == QEvent.Type.Resize and self.isVisible():
            if self._fade.is_running():
                self._fade.stop()
                if self._closing:
                    self._finalize_close()
                    return False
                self._settle_enter()
            self._release_crossfade_buffers(drop_backdrop=True)
            self._fit()
        return False

    def _focusable_children(self) -> list[QWidget]:
        out = []
        for child in self.panel.findChildren(QWidget):
            if child.isVisibleTo(self.panel) and child.isEnabled() and (
                child.focusPolicy() & Qt.FocusPolicy.TabFocus
            ):
                out.append(child)
        return out

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            items = self._focusable_children()
            if items:
                fw = self.window().focusWidget()
                back = event.key() == Qt.Key.Key_Backtab or bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
                if fw not in items:
                    items[-1 if back else 0].setFocus()
                else:
                    idx = (items.index(fw) + (-1 if back else 1)) % len(items)
                    items[idx].setFocus()
                event.accept()
                return
        if event.key() == Qt.Key.Key_Escape:
            if self.cancel_button.isVisible():
                self.reject()
            else:
                self.accept()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.ok_button.isEnabled():
                self.accept()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event) -> None:
        if not self.panel.geometry().contains(event.position().toPoint()) and self.cancel_button.isVisible():
            self.reject()
        super().mousePressEvent(event)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        p = max(0.0, min(1.0, self._progress))
        if self._panel_masked or self._fade.is_running():
            if self._blender.ready():
                blended = self._blender.render(p)
                if blended is not None:
                    painter.drawImage(0, 0, blended)
                    return
            if self._bg_pix is not None and self._end_pix is not None:
                painter.drawPixmap(0, 0, self._bg_pix)
                if p > 0.002:
                    painter.setOpacity(p)
                    painter.drawPixmap(0, 0, self._end_pix)
                return
        scrim = QColor(theme.color("scrim"))
        scrim.setAlpha(round(scrim.alpha() * p))
        painter.fillRect(self.rect(), scrim)
        snap = self._panel_snapshot
        if self.panel.isVisible() or (snap is not None and not snap.isNull()):
            panel_rect = QRectF(self.panel.x(), self._target_panel_y, self.panel.width(), self.panel.height()) \
                if snap is not None and not snap.isNull() else QRectF(self.panel.geometry())
            base_alpha = 112 if theme.is_dark() else 52
            paint_ambient_shadow(
                painter,
                panel_rect,
                16.0,
                spread=26,
                alpha=base_alpha,
                opacity=p,
                y_offset=7.0,
                smooth=False,
            )
            if snap is not None and not snap.isNull():
                painter.save()
                painter.setOpacity(p)
                painter.drawPixmap(QPoint(self.panel.x(), self._target_panel_y), snap)
                painter.restore()


def confirm(parent: QWidget, title: str, message: str = None, ok_text: str = None, danger: bool = False) -> bool:
    """Ask a yes/no question in ``parent``'s window and wait for the answer."""
    dialog = Dialog(parent, title, message, ok_text=ok_text, danger=danger)
    try:
        return dialog.exec()
    finally:
        dialog.deleteLater()
