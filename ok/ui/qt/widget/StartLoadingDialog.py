from PySide6.QtCore import QEvent, QRectF, QTimer, Qt, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QWidget

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.feedback import ProgressRing
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.surface import paint_ambient_shadow
from ok.ui.qt.kit.theme import theme


class StartLoadingDialog(QWidget):
    """A spinner over a dimmed window, optionally counting down a timeout."""

    canceled = Signal()

    def __init__(self, seconds_left: int, parent=None):
        window = parent.window() if parent is not None else None
        super().__init__(window)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.seconds_left = seconds_left
        self._max_seconds = max(0, seconds_left)
        self._cancelable = seconds_left <= 0
        self._fitted = False
        self._prev_focus = None
        self.panel = QFrame(self)
        self.panel.setObjectName("loadingPanel")
        self.spinner = ProgressRing(32, parent=self.panel)
        self.loading_label = Label("", "subtitle", self.panel, tabular=True)
        self.cancel_button = Button(self.tr("Cancel"), variant="subtle", size="small", parent=self.panel)
        self.cancel_button.clicked.connect(self.cancel)
        layout = QHBoxLayout(self.panel)
        layout.setContentsMargins(24, 18, 22, 18)
        layout.setSpacing(14)
        layout.addWidget(self.spinner)
        layout.addWidget(self.loading_label)
        layout.addWidget(self.cancel_button)
        self.timer = None
        self.restart_countdown(seconds_left)
        if window is not None:
            window.installEventFilter(self)
        theme.install(self)
        self.hide()

    def _update_stable_width(self, reference_seconds: int):
        if reference_seconds > 0:
            sample_num = "8" * len(str(reference_seconds))
            sample_text = self.tr('Starting, timeout after {seconds_left} seconds.').format(seconds_left=sample_num)
        else:
            sample_text = self.tr('Loading')
        fm = self.loading_label.fontMetrics()
        self.loading_label.setMinimumWidth(fm.horizontalAdvance(sample_text) + 4)

    def set_seconds_left(self, seconds_left: int):
        self.seconds_left = seconds_left
        cancelable = seconds_left <= 0
        mode_changed = cancelable != self._cancelable
        width_grew = seconds_left > self._max_seconds
        self._cancelable = cancelable
        if cancelable:
            self._max_seconds = 0
            text = self.tr('Loading')
        else:
            if width_grew:
                self._max_seconds = seconds_left
            text = self.tr('Starting, timeout after {seconds_left} seconds.').format(seconds_left=self.seconds_left)
        self.cancel_button.setVisible(cancelable)
        self.loading_label.setText(text)
        if not self._fitted or mode_changed or width_grew:
            self._fit()

    def restart_countdown(self, seconds_left: int):
        self.set_seconds_left(seconds_left)
        if seconds_left > 0:
            if self.timer is None:
                self.timer = QTimer(self)
                self.timer.setInterval(1000)
                self.timer.timeout.connect(self.update_countdown)
            self.timer.start()
        elif self.timer is not None:
            self.timer.stop()

    def update_countdown(self):
        self.seconds_left -= 1
        self.set_seconds_left(self.seconds_left)
        if self.seconds_left == 0:
            self.timer.stop()

    def show(self):
        parent = self.parentWidget()
        if parent is not None and not self.isVisible():
            self._prev_focus = parent.focusWidget()
        self._fit()
        super().show()
        self.raise_()
        if self._cancelable:
            self.setFocus()

    def cancel(self):
        self.close()
        self.canceled.emit()

    def close(self):
        if self.timer is not None:
            self.timer.stop()
        self.hide()
        prev = self._prev_focus
        self._prev_focus = None
        if prev is not None:
            import shiboken6
            if shiboken6.isValid(prev) and prev.isVisible() and prev.isEnabled():
                prev.setFocus()
        return True

    def _fit(self):
        parent = self.parentWidget()
        if parent is None:
            return
        self._update_stable_width(self._max_seconds)
        self.setGeometry(parent.rect())
        self.panel.adjustSize()
        self.panel.move((self.width() - self.panel.width()) // 2, (self.height() - self.panel.height()) // 2)
        self._fitted = True

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self._cancelable:
            self.cancel()
            event.accept()
            return
        super().keyPressEvent(event)

    def eventFilter(self, watched, event):
        if watched is self.parentWidget() and event.type() == QEvent.Type.Resize and self.isVisible():
            self._fit()
        return False

    def mousePressEvent(self, event):
        # Block clicks to the page underneath while loading.
        event.accept()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), theme.color("scrim"))
        if self.panel.isVisible():
            paint_ambient_shadow(
                painter,
                QRectF(self.panel.geometry()),
                14.0,
                spread=22,
                alpha=96 if theme.is_dark() else 46,
                y_offset=6.0,
            )
