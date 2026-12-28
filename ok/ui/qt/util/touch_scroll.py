from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QApplication, QAbstractButton, QScroller, QWidget
from shiboken6 import isValid


_FAKE_RELEASE_COORDINATE_LIMIT = -1_000_000
_PRESS_TYPE = QEvent.Type.MouseButtonPress
_RELEASE_TYPE = QEvent.Type.MouseButtonRelease
_ACTIVE_STATES = (QScroller.State.Dragging, QScroller.State.Scrolling)


class _TouchScrollEventHub(QObject):
    """Single lazily-installed app event filter shared by all touch-scroll guards.

    Desktop mouse users pay literally zero C++ -> Python eventFilter calls while
    no touch scroller is actively dragging/scrolling.
    """

    def __init__(self, app):
        super().__init__(app)
        self._app = app
        self._armed = set()
        self._installed = False
        self._active = True
        app.aboutToQuit.connect(self._deactivate)

    def _uninstall(self):
        if self._installed and self._app is not None and isValid(self._app) and isValid(self):
            try:
                self._app.removeEventFilter(self)
            except RuntimeError:
                pass
        self._installed = False

    def _deactivate(self):
        if not self._active:
            return
        self._active = False
        self._armed.clear()
        app = self._app
        self._app = None
        if app is not None and isValid(app):
            try:
                app.aboutToQuit.disconnect(self._deactivate)
            except (RuntimeError, TypeError):
                pass
            if self._installed and isValid(self):
                try:
                    app.removeEventFilter(self)
                except RuntimeError:
                    pass
        self._installed = False

    def arm(self, guard):
        if not self._active or self._app is None or not isValid(self._app):
            return
        self._armed.add(guard)
        if not self._installed and isValid(self):
            self._app.installEventFilter(self)
            self._installed = True

    def disarm(self, guard):
        self._armed.discard(guard)
        if not self._armed:
            self._uninstall()

    def eventFilter(self, obj, event):
        if not self._active or not self._armed:
            return False
        evt_type = event.type()
        if evt_type != _PRESS_TYPE and evt_type != _RELEASE_TYPE:
            return False
        consumed = False
        for guard in list(self._armed):
            if not guard._active:
                self._armed.discard(guard)
                continue
            if guard.handle_event(obj, event, evt_type):
                consumed = True
                break
            if not guard.dragged and not guard._is_scrolling():
                self._armed.discard(guard)
        if not self._armed:
            self._uninstall()
        return consumed


_hub = None


def _get_hub(app):
    global _hub
    if app is None:
        return None
    if _hub is None or not isValid(_hub) or _hub._app is not app or not _hub._active:
        _hub = _TouchScrollEventHub(app)
    return _hub


class _TouchScrollClickGuard(QObject):
    """Discard the synthetic mouse release belonging to a touch drag."""

    def __init__(self, scroll_area, scroller, app=None):
        super().__init__(scroll_area)
        self.scroll_area = scroll_area
        self.scroller = scroller
        self._app = app
        self._hub = _get_hub(app)
        self.dragged = False
        self._active = True
        scroller.stateChanged.connect(self._on_state_changed)
        scroll_area.destroyed.connect(self._deactivate)

    def _deactivate(self):
        # QObject destroys its children after emitting destroyed().
        if not self._active:
            return
        self._active = False
        self.dragged = False
        hub = self._hub
        self._hub = None
        self._app = None
        if hub is not None and isValid(hub):
            hub.disarm(self)

    def _is_scrolling(self):
        return isValid(self.scroller) and self.scroller.state() in _ACTIVE_STATES

    def _on_state_changed(self, state):
        if not self._active:
            return
        if state in _ACTIVE_STATES:
            self.dragged = True
            if self._hub is not None and isValid(self._hub):
                self._hub.arm(self)
        elif not self.dragged and self._hub is not None and isValid(self._hub):
            self._hub.disarm(self)

    def _is_content_widget(self, obj):
        content = self.scroll_area.widget()
        return (
            content is not None
            and isinstance(obj, QWidget)
            and (obj is content or content.isAncestorOf(obj))
        )

    @staticmethod
    def _is_scroller_fake_release(event):
        position = event.globalPosition()
        return (
            position.x() < _FAKE_RELEASE_COORDINATE_LIMIT
            and position.y() < _FAKE_RELEASE_COORDINATE_LIMIT
        )

    @staticmethod
    def _reset_pressed_state(widget):
        if isinstance(widget, QAbstractButton):
            widget.setDown(False)
        if hasattr(widget, "isPressed"):
            widget.isPressed = False
            widget.update()

    def handle_event(self, obj, event, evt_type):
        if not self._active:
            return False
        if evt_type != _PRESS_TYPE and evt_type != _RELEASE_TYPE:
            return False
        if evt_type == _RELEASE_TYPE and not self.dragged:
            return False
        if not isValid(self.scroll_area) or not isValid(self.scroller):
            return False
        if evt_type == _PRESS_TYPE:
            state = self.scroller.state()
            if not self.dragged and state not in _ACTIVE_STATES:
                return False
            if not self._is_content_widget(obj):
                return False
            if state in _ACTIVE_STATES:
                return True
            # This is a new click rather than the release from the old drag.
            self.dragged = False
            return False
        # evt_type == _RELEASE_TYPE and self.dragged is True
        if not self._is_content_widget(obj):
            return False
        if self._is_scroller_fake_release(event):
            # QScroller normally sends this release far outside the
            # widget to cancel a click. Some custom widgets emit clicked
            # on every release, so consume it and reset them explicitly.
            self._reset_pressed_state(obj)
        else:
            self.dragged = False
        event.accept()
        return True

    def eventFilter(self, obj, event):
        if not self._active:
            return False
        return self.handle_event(obj, event, event.type())


def enable_touch_scrolling(scroll_area):
    """Enable touch scrolling without activating children after a drag."""
    existing = getattr(scroll_area, "_touch_scroll_click_guard", None)
    if existing is not None and isValid(existing):
        return
    viewport = scroll_area.viewport()
    viewport.setAttribute(Qt.WA_AcceptTouchEvents, True)
    QScroller.grabGesture(
        viewport,
        QScroller.ScrollerGestureType.TouchGesture,
    )
    scroller = QScroller.scroller(viewport)
    app = QApplication.instance()
    guard = _TouchScrollClickGuard(scroll_area, scroller, app=app)
    scroll_area._touch_scroll_click_guard = guard
