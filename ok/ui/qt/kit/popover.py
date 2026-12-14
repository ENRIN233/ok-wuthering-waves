from PySide6.QtCore import QEasingCurve, QEvent, QPoint, Qt, QVariantAnimation, Signal
from PySide6.QtWidgets import QApplication, QFrame, QGraphicsOpacityEffect, QWidget

from ok.ui.qt.kit.theme import theme


class Popover(QFrame):
    """A floating card inside its window, anchored to a widget.

    It closes on Esc and on a click outside it (other than on the anchor, which
    usually toggles it). It stays open while the window is inactive, so it
    also works when the window was opened in the background.
    """

    closed = Signal()

    def __init__(self, parent: QWidget):
        window = parent.window()
        super().__init__(window)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._anchor = None
        self._above = True
        self._gap = 8
        self._target_y = 0
        self._enter_anim = QVariantAnimation(self)
        self._enter_anim.setDuration(130)
        self._enter_anim.setEasingCurve(QEasingCurve.Type.OutQuart)
        self._enter_anim.setStartValue(0.0)
        self._enter_anim.setEndValue(1.0)
        self._enter_anim.valueChanged.connect(self._step_enter)
        self._enter_anim.finished.connect(self._settle_enter)
        theme.install(self)
        self.hide()

    def _step_enter(self, value) -> None:
        progress = float(value)
        effect = self.graphicsEffect()
        if isinstance(effect, QGraphicsOpacityEffect):
            effect.setOpacity(0.15 + 0.85 * progress)
        # Hint from anchor direction: upward if above anchor, downward if below anchor.
        direction = 1 if self._above else -1
        self.move(self.x(), round(self._target_y + direction * (1.0 - progress) * 8))

    def _settle_enter(self) -> None:
        self.move(self.x(), self._target_y)
        if isinstance(self.graphicsEffect(), QGraphicsOpacityEffect):
            self.setGraphicsEffect(None)

    def popup(self, anchor: QWidget, above: bool = True, gap: int = 8) -> None:
        """Show next to ``anchor``, left-aligned with it and kept inside the window."""

        self._anchor = anchor
        self._above = above
        self._gap = gap
        self._enter_anim.stop()
        # The popover may have been built before its owner joined a window.
        window = anchor.window()
        if self.parentWidget() is not window:
            self.setParent(window)
        self.reposition()
        self._target_y = self.y()
        self.show()
        self.raise_()
        self.setFocus()
        if self.graphicsEffect() is None:
            self.setGraphicsEffect(QGraphicsOpacityEffect(self))
        self._step_enter(0.0)
        self._enter_anim.start()
        QApplication.instance().installEventFilter(self)

    def reposition(self) -> None:
        """Re-measure and re-place the popover, e.g. after its content changed."""

        if self._anchor is None:
            return
        window = self.parentWidget()
        layout = self.layout()
        if layout is not None:
            # Word-wrapped labels only report their real height for a given width.
            layout.activate()
            height = layout.totalHeightForWidth(self.width()) if layout.hasHeightForWidth() \
                else layout.totalSizeHint().height()
            self.resize(self.width(), min(height, window.height() - 16))
        else:
            self.adjustSize()
        top_left = self._anchor.mapTo(window, QPoint(0, 0))
        x = max(8, min(top_left.x(), window.width() - self.width() - 8))
        if self._above:
            y = top_left.y() - self.height() - self._gap
        else:
            y = top_left.y() + self._anchor.height() + self._gap
        self.move(x, max(8, min(y, window.height() - self.height() - 8)))
        self._target_y = self.y()

    def toggle(self, anchor: QWidget, above: bool = True) -> None:
        if self.isVisible():
            self.close_popover()
        else:
            self.popup(anchor, above)

    def close_popover(self) -> None:
        self._enter_anim.stop()
        if isinstance(self.graphicsEffect(), QGraphicsOpacityEffect):
            self.setGraphicsEffect(None)
        if not self.isVisible():
            return
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        self.hide()
        self.closed.emit()

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.MouseButtonPress and isinstance(watched, QWidget) and watched.isWindow() \
                is False and self.isVisible():
            if not self._contains(watched) and not self._is_anchor(watched) and not self._is_own_popup(watched):
                self.close_popover()
        return False

    def _contains(self, widget: QWidget) -> bool:
        return widget is self or self.isAncestorOf(widget)

    def _is_anchor(self, widget: QWidget) -> bool:
        anchor = self._anchor
        return anchor is not None and (widget is anchor or anchor.isAncestorOf(widget))

    def _is_own_popup(self, widget: QWidget) -> bool:
        # Combo box popups are separate windows whose parent chain leads back here.
        window = widget.window()
        parent = window.parentWidget() if window is not None else None
        return parent is not None and self._contains(parent)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close_popover()
        else:
            super().keyPressEvent(event)
