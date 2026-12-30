import shiboken6
from PySide6.QtCore import QEvent, QPoint, QRectF, Qt, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QApplication, QFrame, QWidget

from ok.ui.qt.kit.spring import SPRING_MICRO, SPRING_SNAPPY, Spring, should_skip_motion
from ok.ui.qt.kit.surface import paint_ambient_shadow
from ok.ui.qt.kit.theme import theme


class _FloatingShadow(QWidget):
    """Mouse-transparent sibling underlay painting a cached 9-slice ambient shadow."""

    PAD = 24

    def __init__(self, target: QWidget, radius: float = 14.0):
        super().__init__(target.parentWidget())
        self._target = target
        self._radius = radius
        self._opacity = 1.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.hide()

    def sync(self, opacity: float = 1.0) -> None:
        if not shiboken6.isValid(self._target):
            self.hide()
            return
        parent = self._target.parentWidget()
        if parent is not None and self.parentWidget() is not parent:
            self.setParent(parent)
        self._opacity = max(0.0, min(1.0, opacity))
        pad = self.PAD
        geo = self._target.geometry().adjusted(-pad, -pad, pad, pad + 6)
        self.setGeometry(geo)
        if self._target.isVisible() and self._opacity > 0.02:
            if not self.isVisible():
                self.show()
            self.stackUnder(self._target)
            self.update()
        else:
            self.hide()

    def paintEvent(self, _event) -> None:
        if not shiboken6.isValid(self._target) or self._opacity <= 0.02:
            return
        painter = QPainter(self)
        pad = self.PAD
        card_rect = QRectF(pad, pad, self._target.width(), self._target.height())
        base_alpha = 96 if theme.is_dark() else 46
        paint_ambient_shadow(
            painter,
            card_rect,
            self._radius,
            spread=20,
            alpha=base_alpha,
            opacity=self._opacity,
            y_offset=6.0,
        )


class Popover(QFrame):
    """A floating glass card inside its window, anchored to a trigger widget.

    Uses zero ``QGraphicsOpacityEffect`` offscreen buffers; springs smoothly from
    the anchor direction and reverses cleanly if dismissed or re-toggled mid-flight.
    """

    closed = Signal()

    def __init__(self, parent: QWidget):
        window = parent.window()
        super().__init__(window)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._anchor = None
        self._above = True
        self._active_above = True
        self._gap = 8
        self._target_y = 0
        self._closing = False
        self._shadow = _FloatingShadow(self, radius=14.0)
        self._spring = Spring(
            1.0,
            SPRING_SNAPPY,
            on_update=self._on_spring_step,
            on_rest=self._on_spring_rest,
            owner=self,
        )
        theme.install(self)
        self.hide()

    def _on_spring_step(self, value: float) -> None:
        progress = max(0.0, min(1.15, float(value)))
        direction = 1 if self._active_above else -1
        self.move(self.x(), round(self._target_y + direction * (1.0 - progress) * 10.0))
        self._shadow.sync(progress)

    def _on_spring_rest(self) -> None:
        if self._closing:
            self._finalize_close()
        else:
            self.move(self.x(), self._target_y)
            self._shadow.sync(1.0)

    def popup(self, anchor: QWidget, above: bool = True, gap: int = 8) -> None:
        """Show next to ``anchor``, left-aligned with it and kept inside the window."""
        was_closing = self._closing
        self._closing = False
        self._anchor = anchor
        self._above = above
        self._gap = gap
        window = anchor.window()
        if self.parentWidget() is not window:
            self.setParent(window)
            self._shadow.setParent(window)
        self.reposition()
        self._target_y = self.y()
        self.show()
        self.raise_()
        self._shadow.stackUnder(self)
        self.setFocus()
        self._spring.set_spec(SPRING_SNAPPY)
        if not was_closing:
            self._spring.snap(0.0, notify=False)
            self._on_spring_step(0.0)
        self._spring.set_target(1.0)
        QApplication.instance().installEventFilter(self)

    def reposition(self) -> None:
        """Re-measure and re-place the popover, e.g. after its content changed."""
        if self._anchor is None:
            return
        window = self.parentWidget()
        layout = self.layout()
        if layout is not None:
            self._activate_subtree(self)
            height = layout.totalHeightForWidth(self.width()) if layout.hasHeightForWidth() \
                else layout.totalSizeHint().height()
            self.resize(self.width(), min(height, window.height() - 16))
        else:
            self.adjustSize()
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
        if use_above:
            y = top_left.y() - self.height() - self._gap
        else:
            y = top_left.y() + self._anchor.height() + self._gap
        self.move(x, max(8, min(y, window.height() - self.height() - 8)))
        self._target_y = self.y()
        if self.isVisible() and not self._spring.is_running():
            self._shadow.sync(1.0)

    @staticmethod
    def _activate_subtree(widget: QWidget) -> None:
        # Ensure newly created children (e.g. pickChip / pickHead) are polished and
        # activate deepest visible layouts first so nested FlowLayout / chip bars
        # never feed stale 0px heights to outer popovers.
        widget.ensurePolished()
        lay = widget.layout()
        if lay is None:
            return
        for idx in range(lay.count()):
            child = lay.itemAt(idx).widget()
            if child is not None and not child.isHidden():
                Popover._activate_subtree(child)
        lay.invalidate()
        lay.activate()

    def toggle(self, anchor: QWidget, above: bool = True) -> None:
        if self.isVisible() and not self._closing:
            self.dismiss()
        else:
            self.popup(anchor, above)

    def dismiss(self) -> None:
        """Interactive symmetric exit along the anchor path."""
        if not self.isVisible() or self._closing:
            return
        if should_skip_motion(self):
            self.close_popover()
            return
        self._closing = True
        self._spring.set_spec(SPRING_MICRO)
        self._spring.set_target(0.0)
        if not self._spring.is_running() and self._closing:
            self._finalize_close()

    def close_popover(self) -> None:
        """Immediate synchronous close (safe for teardown and programmatic callers)."""
        self._closing = False
        self._spring.stop()
        self._finalize_close()

    def _finalize_close(self) -> None:
        self._closing = False
        self._shadow.hide()
        if not self.isVisible():
            return
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        self.hide()
        self.closed.emit()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        if shiboken6.isValid(self._shadow):
            self._shadow.hide()

    def eventFilter(self, watched, event) -> bool:
        if not self.isVisible() or self._closing:
            return False
        etype = event.type()
        if watched is self.parentWidget() and etype == QEvent.Type.Resize:
            self.reposition()
            return False
        if etype in (QEvent.Type.WindowDeactivate, QEvent.Type.ApplicationDeactivate):
            if watched is self.parentWidget() or etype == QEvent.Type.ApplicationDeactivate:
                self.dismiss()
            return False
        if etype == QEvent.Type.MouseButtonPress and isinstance(watched, QWidget) and watched.isWindow() is False:
            if not self._contains(watched) and not self._is_anchor(watched) and not self._is_own_popup(watched):
                self.dismiss()
        return False

    def _contains(self, widget: QWidget) -> bool:
        return widget is self or self.isAncestorOf(widget)

    def _is_anchor(self, widget: QWidget) -> bool:
        anchor = self._anchor
        return anchor is not None and (widget is anchor or anchor.isAncestorOf(widget))

    def _is_own_popup(self, widget: QWidget) -> bool:
        window = widget.window()
        parent = window.parentWidget() if window is not None else None
        return parent is not None and self._contains(parent)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.dismiss()
        else:
            super().keyPressEvent(event)
