from PySide6.QtCore import QEvent, QEventLoop, QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.spring import SPRING_MICRO, SPRING_SNAPPY, Spring
from ok.ui.qt.kit.surface import paint_ambient_shadow
from ok.ui.qt.kit.theme import theme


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
    """A modal dialog drawn inside its window over a spring-dimmed backdrop with 9-slice shadow.

    Uses zero ``QGraphicsOpacityEffect`` offscreen buffers: the backdrop scrim,
    ambient drop shadow, and panel position interpolate together on a critically
    damped spring.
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

        self._enter_spring = Spring(
            1.0,
            SPRING_SNAPPY,
            on_update=self._step_enter,
            on_rest=self._settle_enter,
            owner=self,
        )

        if window is not None:
            window.installEventFilter(self)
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

    def _capture_panel_snapshot(self) -> QPixmap | None:
        if self._panel_snapshot is not None and not self._panel_snapshot.isNull():
            return self._panel_snapshot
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
            self.panel.render(pix, QPoint(0, 0), QRegion(0, 0, size.width(), size.height()),
                              QWidget.RenderFlag.DrawWindowBackground | QWidget.RenderFlag.DrawChildren)
        finally:
            if was_masked:
                self.panel.setMask(QRegion(-1, -1, 1, 1))
        return pix if not pix.isNull() else None

    def _begin_panel_snapshot(self) -> None:
        pix = self._capture_panel_snapshot()
        if pix is None:
            return
        self._panel_snapshot = pix
        if not self._panel_masked:
            self.panel.setMask(QRegion(-1, -1, 1, 1))
            self._panel_masked = True

    def _release_panel_snapshot(self) -> None:
        self._panel_snapshot = None
        if self._panel_masked:
            self._panel_masked = False
            try:
                self.panel.clearMask()
            except RuntimeError:
                pass

    def _anim_panel_y(self) -> int:
        return round(self._target_panel_y + (1.0 - self._progress) * 10.0)

    def _step_enter(self, value: float) -> None:
        progress = max(0.0, min(1.2, float(value)))
        self._progress = progress
        if self._panel_snapshot is None:
            self.panel.move(self.panel.x(), self._anim_panel_y())
        self.update()

    def _settle_enter(self) -> None:
        if self._closing:
            self._finalize_close()
            return
        self._progress = 1.0
        self._enter_spring.snap(1.0, notify=False)
        self._release_panel_snapshot()
        self.panel.move(self.panel.x(), self._target_panel_y)
        self.update()

    def open(self) -> None:
        from ok.ui.qt.kit.spring import should_skip_motion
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
        if not was_closing:
            self._release_panel_snapshot()
        self._fit()
        self._target_panel_y = self.panel.y()
        self.show()
        self.raise_()
        if self._danger and self.cancel_button.isVisible():
            self.cancel_button.setFocus()
        else:
            self.ok_button.setFocus()
        self._enter_spring.set_spec(SPRING_SNAPPY)
        if should_skip_motion(self):
            self._enter_spring.stop()
            self._settle_enter()
            return
        if not was_closing:
            self._begin_panel_snapshot()
            self._enter_spring.snap(0.0, notify=False)
            self._step_enter(0.0)
        self._enter_spring.set_target(1.0)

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
        from ok.ui.qt.kit.spring import should_skip_motion
        if not self.isVisible() or should_skip_motion(self):
            self._enter_spring.stop()
            self._finalize_close()
            return
        self._begin_panel_snapshot()
        self._enter_spring.snap(self._progress, notify=False)
        self._enter_spring.set_spec(SPRING_MICRO)
        self._enter_spring.set_target(0.0)
        if not self._enter_spring.is_running() and self._closing:
            self._finalize_close()

    def _finalize_close(self) -> None:
        import shiboken6
        result = bool(self._pending_result)
        self._closing = False
        self._pending_result = None
        self._release_panel_snapshot()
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
            if self._panel_snapshot is not None:
                self._release_panel_snapshot()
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
        scrim = QColor(theme.color("scrim"))
        p = max(0.0, min(1.0, self._progress))
        scrim.setAlpha(round(scrim.alpha() * p))
        painter.fillRect(self.rect(), scrim)
        snap = self._panel_snapshot
        if self.panel.isVisible() or (snap is not None and not snap.isNull()):
            panel_rect = QRectF(self.panel.x(), self._anim_panel_y(), self.panel.width(), self.panel.height()) \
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
            )
            if snap is not None and not snap.isNull():
                painter.save()
                painter.setOpacity(p)
                painter.drawPixmap(QPoint(round(panel_rect.x()), round(panel_rect.y())), snap)
                painter.restore()


def confirm(parent: QWidget, title: str, message: str = None, ok_text: str = None, danger: bool = False) -> bool:
    """Ask a yes/no question in ``parent``'s window and wait for the answer."""
    dialog = Dialog(parent, title, message, ok_text=ok_text, danger=danger)
    try:
        return dialog.exec()
    finally:
        dialog.deleteLater()
