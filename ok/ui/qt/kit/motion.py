"""Selection and page transitions shared by the kit's navigation widgets.

Both follow the Fluent motion guidance: a short decelerating ease, the
selection indicator travels from the old item to the new one, and the
incoming page enters with a small slide plus fade.
"""

from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QStackedWidget, QWidget

from ok.ui.qt.kit.theme import theme

INDICATOR_DURATION = 180
PAGE_DURATION = 180
PAGE_DISTANCE = 14


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp_rect(a: QRectF, b: QRectF, t: float) -> QRectF:
    return QRectF(_lerp(a.x(), b.x(), t), _lerp(a.y(), b.y(), t),
                  _lerp(a.width(), b.width(), t), _lerp(a.height(), b.height(), t))


class SlidingIndicator:
    """Tracks the selected item of ``host`` and glides between items.

    ``rect_for(item)`` returns the indicator's rect in ``host`` coordinates.
    It is called on every paint, so the indicator follows the item while it
    moves or resizes (scrolling, a collapsing sidebar). The host draws the
    rect returned by :meth:`rect` in its ``paintEvent``.
    """

    def __init__(self, host: QWidget, rect_for, duration: int = INDICATOR_DURATION):
        self._host = host
        self._rect_for = rect_for
        self._item = None
        self._start = None
        self._progress = 1.0
        self._animation = QVariantAnimation(host)
        self._animation.setDuration(duration)
        self._animation.setEasingCurve(QEasingCurve.Type.OutQuart)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.valueChanged.connect(self._on_progress)

    def item(self):
        return self._item

    def set_item(self, item, animate: bool = True) -> None:
        """Move the indicator to ``item``; ``None`` hides it."""

        if item is self._item:
            return
        start = self.rect()
        self._animation.stop()
        self._item = item
        if animate and item is not None and start is not None and self._host.isVisible():
            self._start = start
            self._progress = 0.0
            self._animation.start()
        else:
            self._start = None
            self._progress = 1.0
        self._host.update()

    def rect(self):
        """The indicator's current rect in host coordinates, or ``None``."""

        item = self._item
        if item is None:
            return None
        try:
            if not item.isVisibleTo(self._host):
                return None
            target = self._rect_for(item)
        except RuntimeError:  # the item was deleted
            self._item = None
            return None
        if target is None:
            return None
        target = QRectF(target)
        if self._start is None or self._progress >= 1.0:
            return target
        return _lerp_rect(self._start, target, self._progress)

    def is_animating(self) -> bool:
        return self._animation.state() == QAbstractAnimation.State.Running

    def _on_progress(self, value) -> None:
        self._progress = float(value)
        if self._progress >= 1.0:
            self._start = None
        self._host.update()


def paint_rounded(widget: QWidget, rect: QRectF, radius: float, fill, border=None) -> None:
    painter = QPainter(widget)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if border is not None:
        painter.setPen(border)
        rect = rect.adjusted(0.5, 0.5, -0.5, -0.5)
    else:
        painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(fill)
    painter.drawRoundedRect(rect, radius, radius)
    painter.end()


def _resolve_backdrop_color(widget: QWidget) -> QColor:
    """Find the opaque surface color behind ``widget`` (Card surface or window background)."""
    cur = widget.parentWidget()
    while cur is not None:
        if cur.metaObject().className() == "Card":
            return theme.color("surface_alt" if cur.property("look") == "inset" else "surface")
        cur = cur.parentWidget()
    return theme.color("window")


class _TransitionOverlay(QWidget):
    """Paints cached pre/post page snapshots during a transition with zero child repaints."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self._old_pixmap = None
        self._new_pixmap = None
        self._backdrop_bg = theme.color("window")
        self._progress = 1.0
        self._offset_x = 0
        self._offset_y = 0
        self.hide()

    def start(self, old_pixmap, new_pixmap, backdrop_bg: QColor) -> None:
        self._old_pixmap = old_pixmap
        self._new_pixmap = new_pixmap
        self._backdrop_bg = backdrop_bg
        self._progress = 0.0
        self._offset_x = 0
        self._offset_y = 0

    def set_frame(self, progress: float, offset_x: int, offset_y: int) -> None:
        self._progress = progress
        self._offset_x = offset_x
        self._offset_y = offset_y

    def clear(self) -> None:
        self.hide()
        self._old_pixmap = None
        self._new_pixmap = None

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), self._backdrop_bg)
        if self._old_pixmap is not None and not self._old_pixmap.isNull() and self._progress < 1.0:
            painter.setOpacity(1.0 - self._progress)
            painter.drawPixmap(0, 0, self._old_pixmap)
        if self._new_pixmap is not None and not self._new_pixmap.isNull() and self._progress > 0.0:
            painter.setOpacity(self._progress)
            painter.drawPixmap(self._offset_x, self._offset_y, self._new_pixmap)


class AnimatedStackedWidget(QStackedWidget):
    """A stacked widget whose incoming page slides in and fades in.

    ``orientation`` is ``Qt.Orientation.Vertical`` for page navigation
    (the page rises into place) or ``Qt.Orientation.Horizontal`` for tabs
    (the page enters from the side of the newly selected tab).
    """

    def __init__(self, orientation=Qt.Orientation.Vertical, distance: int = PAGE_DISTANCE,
                 duration: int = PAGE_DURATION, parent=None):
        super().__init__(parent)
        self._orientation = orientation
        self._distance = distance
        self._page = None
        self._sign = 1
        self._overlay = _TransitionOverlay(self)
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(duration)
        self._animation.setEasingCurve(QEasingCurve.Type.OutQuart)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.valueChanged.connect(self._step)
        self._animation.finished.connect(self._settle)

    def setCurrentWidget(self, widget) -> None:
        index = self.indexOf(widget)
        if index >= 0:
            self.setCurrentIndex(index)

    def setCurrentIndex(self, index: int) -> None:
        previous = self.currentIndex()
        if index == previous or not 0 <= index < self.count():
            super().setCurrentIndex(index)
            return
        self._settle()
        target = self.widget(index)
        can_animate = (
            previous >= 0
            and self.isVisible()
            and self._animation.duration() > 0
            and target is not None
            and target.graphicsEffect() is None
            and not target.property("skip_transition")
        )
        old_pixmap = self.grab(self.contentsRect()) if can_animate else None
        super().setCurrentIndex(index)
        if can_animate:
            horizontal = self._orientation == Qt.Orientation.Horizontal
            self._enter(-1 if horizontal and index < previous else 1, old_pixmap)

    def animate_current(self) -> None:
        """Play the entrance of the current page again, e.g. once it has finished loading."""

        self._settle()
        self._enter(self._sign, None)

    def _enter(self, sign: int, old_pixmap: QPixmap = None) -> None:
        page = self.currentWidget()
        if page is None or not self.isVisible() or self._animation.duration() <= 0:
            return
        if page.graphicsEffect() is not None or page.property("skip_transition"):
            return  # never replace an effect the page owns or wrap native child HWNDs
        rect = self.contentsRect()
        page.setGeometry(rect)
        if page.layout() is not None:
            page.layout().activate()
        new_pixmap = page.grab()
        if new_pixmap.isNull():
            return
        self._sign = sign
        self._page = page
        self._overlay.setGeometry(rect)
        self._overlay.start(old_pixmap, new_pixmap, _resolve_backdrop_color(self))
        self._step(0.0)
        self._overlay.show()
        self._overlay.raise_()
        self._animation.start()

    def is_animating(self) -> bool:
        return self._page is not None

    def _step(self, value) -> None:
        if self._page is None:
            return
        progress = float(value)
        offset = round((1.0 - progress) * self._distance) * self._sign
        if self._orientation == Qt.Orientation.Horizontal:
            self._overlay.set_frame(progress, offset, 0)
        else:
            self._overlay.set_frame(progress, 0, offset)
        self._overlay.update()

    def _settle(self) -> None:
        self._page = None
        self._animation.stop()
        self._overlay.clear()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.is_animating():
            self._settle()
