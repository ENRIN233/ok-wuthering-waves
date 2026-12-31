"""Input widgets.

Plain Qt inputs (QLineEdit, QCheckBox, QRadioButton, QTextEdit, ...) are
styled by the kit stylesheet and are used directly. This module adds the
inputs that need structure beyond a stylesheet.
"""

import time

import shiboken6
from PySide6.QtCore import QEvent, QObject, QPoint, QRectF, Qt, Signal
from PySide6.QtGui import QFont, QPainter, QPalette
from PySide6.QtWidgets import (QApplication, QComboBox, QDoubleSpinBox, QFrame, QHBoxLayout, QListView, QSpinBox,
                               QStyle, QStyledItemDelegate, QStyleOptionComboBox,
                               QStyleOptionViewItem, QStylePainter, QWidget)

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.spring import SPRING_SNAPPY, Spring, should_skip_motion
from ok.ui.qt.kit.surface import paint_ambient_shadow
from ok.ui.qt.kit.theme import set_style_property, theme

POPUP_ANIMATION_DURATION = 160
POPUP_FADE_DURATION = 120
POPUP_SLIDE_DISTANCE = 10
POPUP_GAP = 2
POPUP_SCREEN_WIDTH_INSET = 100
_SHADOW_PAD_X = 12
_SHADOW_PAD_T = 12
_SHADOW_PAD_B = 14


class _FocusedWheelFilter(QObject):
    """Ignores wheel events on widgets that do not have keyboard focus.

    The ignored event propagates to the parent, so hovering an input inside
    a scroll area scrolls the page instead of changing the value.
    """

    def eventFilter(self, obj, event) -> bool:
        if event.type() == QEvent.Type.Wheel and isinstance(obj, QWidget) and not obj.hasFocus():
            event.ignore()
            return True
        return super().eventFilter(obj, event)


_focused_wheel_filter = None


def require_focus_for_wheel(widget: QWidget) -> None:
    """Make ``widget`` respond to the mouse wheel only while it has focus."""
    global _focused_wheel_filter
    if _focused_wheel_filter is None:
        _focused_wheel_filter = _FocusedWheelFilter()
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(_drop_wheel_filter)
    widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    widget.installEventFilter(_focused_wheel_filter)


def _drop_wheel_filter() -> None:
    """Detach the filter from every widget once the event loop ends (a deleted filter is dropped by Qt)."""
    global _focused_wheel_filter
    if _focused_wheel_filter is not None and shiboken6.isValid(_focused_wheel_filter):
        shiboken6.delete(_focused_wheel_filter)
    _focused_wheel_filter = None


class _ComboItemDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index) -> None:
        option = QStyleOptionViewItem(option)
        # Some styles give rows their natural width even when the viewport is narrower.
        rect = option.rect
        viewport = self.parent().viewport().rect()
        rect.setLeft(max(rect.left(), viewport.left()))
        rect.setRight(min(rect.right(), viewport.right()))
        option.rect = rect
        selected = option.state & QStyle.StateFlag.State_Selected
        if selected:
            # The Windows 11 style uses Accent for its native selection marker.
            option.palette.setColor(QPalette.ColorRole.Accent, Qt.GlobalColor.transparent)
        super().paint(painter, option, index)
        if selected:
            # Align the marker with the leading edge of the selected background.
            marker = QRectF(rect.left() + 6, rect.y() + (rect.height() - 15) / 2, 3, 15)
            if option.direction == Qt.LayoutDirection.RightToLeft:
                marker.moveRight(rect.right() + 1 - 6)
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(theme.accent())
            painter.drawRoundedRect(marker, 1.5, 1.5)
            painter.restore()


class _ComboPopupShadow(QWidget):
    """Mouse-transparent underlay inside the combo popup painting a cached 9-slice ambient shadow."""

    def __init__(self, popup: QWidget, view: QWidget, radius: float = 8.0):
        super().__init__(popup)
        self._popup = popup
        self._view = view
        self._radius = radius
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.show()
        self.stackUnder(view)

    def sync(self) -> None:
        if not shiboken6.isValid(self._popup) or not shiboken6.isValid(self._view):
            return
        geo = self._popup.rect()
        if self.geometry() != geo:
            self.setGeometry(geo)
        self.stackUnder(self._view)
        if self._view.isVisible():
            if not self.isVisible():
                self.show()
            self.update()
        else:
            self.hide()

    def paintEvent(self, _event) -> None:
        if not shiboken6.isValid(self._view) or not self._view.isVisible():
            return
        card_rect = QRectF(self._view.geometry())
        if card_rect.width() <= 2.0 or card_rect.height() <= 2.0:
            return
        painter = QPainter(self)
        paint_ambient_shadow(
            painter,
            card_rect,
            self._radius,
            spread=10,
            alpha=88 if theme.is_dark() else 42,
            opacity=1.0,
            y_offset=3.0,
        )


class ComboBox(QComboBox):
    """A combo box whose popup items can be styled (rounded, padded rows)."""

    def __init__(self, items=None, parent=None):
        super().__init__(parent)
        require_focus_for_wheel(self)
        self._configured_popup = None
        self._popup_shadow = None
        self._popup_rest_position = None
        self._popup_start_offset = 0.0
        self._popup_fade_start = None
        self._last_popup_opacity = 1.0
        self._popup_spring = Spring(
            1.0,
            SPRING_SNAPPY,
            on_update=self._step_popup,
            on_rest=self._finish_popup_animation,
            owner=self,
        )
        view = QListView(self)
        view.setObjectName("comboPopupList")
        view.setViewportMargins(0, 4, 0, 4)
        self.setView(view)
        # The view lives in Qt's popup window, where nested theme roots can lose inherited QSS.
        theme.install(view)
        view.setItemDelegate(_ComboItemDelegate(view))
        view.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if items:
            self.addItems(list(items))

    def setView(self, item_view) -> None:
        self._finish_popup_animation()
        self._configured_popup = None
        super().setView(item_view)
        self._configure_popup()

    def _configure_popup(self) -> None:
        view = self.view()
        if view is None:
            return
        popup = view.window()
        if popup is self._configured_popup:
            return
        flags = popup.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint
        if popup.windowFlags() != flags:
            popup.setWindowFlags(flags)
        popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        if popup.layout() is not None:
            popup.layout().setContentsMargins(_SHADOW_PAD_X, _SHADOW_PAD_T, _SHADOW_PAD_X, _SHADOW_PAD_B)
        if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
            self._popup_shadow.deleteLater()
        self._popup_shadow = _ComboPopupShadow(popup, view, radius=8.0)
        popup.installEventFilter(self)
        self._configured_popup = popup

    def showPopup(self) -> None:
        self._configure_popup()
        view = self.view()
        popup = view.window()
        if popup.isVisible():
            return

        effect = Qt.UIEffect.UI_AnimateCombo
        effect_enabled = QApplication.isEffectEnabled(effect)
        # Decoupled from Windows UI_AnimateCombo; follows only kit motion policy.
        animate = (
            self.count() > 0
            and self.isVisible()
            and not should_skip_motion(self)
        )
        if animate:
            # Keep the window near-transparent during ShowWindow so stale backing-store
            # pixels cannot flash before the slide + 120ms opacity ramp starts.
            popup.setWindowOpacity(0.0)
            self._last_popup_opacity = 0.0
        # Bypass Qt's QRollEffect: it uses a temporary window and flashes on handoff.
        if effect_enabled:
            QApplication.setEffectEnabled(effect, False)
        try:
            view.doItemsLayout()
            super().showPopup()
            if popup.isVisible():
                self._adjust_popup_geometry(view, popup)
                if animate and view.height() > 0:
                    self._animate_popup(view, popup)
        finally:
            if effect_enabled:
                QApplication.setEffectEnabled(effect, True)
            if animate and self._popup_rest_position is None:
                # No slide running (not shown, overlapping, or an exception): never leave it transparent.
                popup.setWindowOpacity(1.0)
                self._last_popup_opacity = 1.0

    def _adjust_popup_geometry(self, view, popup) -> None:
        scr = self.screen() or QApplication.primaryScreen()
        if scr is None:
            return
        screen = scr.availableGeometry()
        pad_l = pad_t = pad_r = pad_b = 0
        layout = popup.layout()
        if layout is not None:
            m = layout.contentsMargins()
            pad_l, pad_t, pad_r, pad_b = m.left(), m.top(), m.right(), m.bottom()
        margins = popup.width() - view.viewport().width()
        content_width = view.sizeHintForColumn(self.modelColumn())
        width_limit = max(1, min(screen.width(), screen.width() - POPUP_SCREEN_WIDTH_INSET + pad_l + pad_r))
        width = min(width_limit, max(self.width() + pad_l + pad_r, content_width + margins))
        anchor = self.rect().translated(self.mapToGlobal(QPoint()))
        x = anchor.left() + (anchor.width() - (width - pad_l - pad_r)) // 2 - pad_l
        x = max(screen.left() - pad_l, min(x, screen.right() - width + 1 + pad_r))
        # Keep Qt's chosen side and height. Align the visible view edge with POPUP_GAP.
        y = popup.y()
        if popup.geometry().top() + pad_t >= anchor.bottom():
            y = min(anchor.bottom() + 1 + POPUP_GAP - pad_t, screen.bottom() - popup.height() + 1 + pad_b)
        elif popup.geometry().bottom() - pad_b <= anchor.top():
            y = max(anchor.top() - popup.height() - POPUP_GAP + pad_b, screen.top() - pad_t)
        popup.setGeometry(x, y, width, popup.height())
        if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
            self._popup_shadow.sync()

    def _label_option(self) -> QStyleOptionComboBox:
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        if self.currentIndex() < 0 and self.placeholderText():
            option.currentText = self.placeholderText()
            option.palette.setBrush(QPalette.ColorRole.ButtonText, option.palette.placeholderText())
        return option

    def _elided_text(self, option: QStyleOptionComboBox) -> str:
        field = self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                            QStyle.SubControl.SC_ComboBoxEditField, self)
        width = field.width()
        if not option.currentIcon.isNull():
            width -= option.iconSize.width() + 4
        return option.fontMetrics.elidedText(option.currentText, Qt.TextElideMode.ElideRight, max(0, width))

    def paintEvent(self, event) -> None:
        if self.isEditable() or self.labelDrawingMode() == QComboBox.LabelDrawingMode.UseDelegate:
            super().paintEvent(event)
            return
        option = self._label_option()
        elided = self._elided_text(option)
        if elided == option.currentText:
            super().paintEvent(event)
            return
        painter = QStylePainter(self)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
        option.currentText = elided
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)

    def _animate_popup(self, view, popup) -> None:
        combo_top = self.mapToGlobal(QPoint(0, 0)).y()
        view_center_y = popup.y() + view.y() + view.height() / 2
        if view_center_y >= combo_top + self.height():
            offset = -POPUP_SLIDE_DISTANCE
        elif view_center_y <= combo_top:
            offset = POPUP_SLIDE_DISTANCE
        else:
            # The style centered the popup over the combo; there is no side to slide in from.
            return
        rest = view.pos()
        start = rest + QPoint(0, offset)
        self._popup_rest_position = rest
        self._popup_start_offset = float(offset)
        self._popup_fade_start = time.perf_counter()
        self._last_popup_opacity = 0.004
        if popup.layout() is not None:
            popup.layout().setEnabled(False)
        view.move(start)
        if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
            self._popup_shadow.sync()
        popup.setWindowOpacity(0.004)
        self._popup_spring.snap(0.0, notify=False)
        self._popup_spring.set_target(1.0)

    def _step_popup(self, progress: float) -> None:
        rest = self._popup_rest_position
        view = self.view()
        if rest is None or view is None or not view.window().isVisible():
            self._finish_popup_animation()
            return
        popup = view.window()
        dy = round(self._popup_start_offset * (1.0 - float(progress)))
        view.move(rest.x(), rest.y() + dy)
        if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
            self._popup_shadow.sync()
        if self._popup_fade_start is not None:
            elapsed = time.perf_counter() - self._popup_fade_start
            t = min(1.0, max(0.0, elapsed / (POPUP_FADE_DURATION / 1000.0)))
            opacity = max(0.004, min(1.0, t * (2.0 - t)))
            if abs(opacity - self._last_popup_opacity) > 0.002 or opacity >= 1.0:
                self._last_popup_opacity = opacity
                popup.setWindowOpacity(opacity)

    def _finish_popup_animation(self) -> None:
        rest = self._popup_rest_position
        if rest is None:
            return
        self._popup_rest_position = None
        self._popup_fade_start = None
        self._last_popup_opacity = 1.0
        self._popup_spring.stop()
        view = self.view()
        popup = view.window()
        view.move(rest)
        if popup.layout() is not None:
            popup.layout().setEnabled(True)
        if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
            self._popup_shadow.sync()
        popup.setWindowOpacity(1.0)

    def eventFilter(self, obj, event) -> bool:
        view = self.view()
        if view is not None and obj is view.window():
            event_type = event.type()
            if event_type in (QEvent.Type.Show, QEvent.Type.Resize):
                if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
                    self._popup_shadow.sync()
            elif event_type == QEvent.Type.Hide:
                self._finish_popup_animation()
        return super().eventFilter(obj, event)


class NumberBox(QFrame):
    """A spin box with − and + buttons on either side.

    ``decimals`` > 0 makes it a floating point box. ``valueChanged`` carries
    an int or float accordingly.
    """

    valueChanged = Signal(object)

    def __init__(self, value=0, minimum=0, maximum=99, step=1, decimals: int = 0, parent=None):
        super().__init__(parent)
        self._spin = QDoubleSpinBox(self) if decimals else QSpinBox(self)
        if decimals:
            self._spin.setDecimals(decimals)
        self._spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self._spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._spin.setRange(minimum, maximum)
        self._spin.setSingleStep(step)
        self._spin.setValue(value)
        self._spin.setKeyboardTracking(False)
        self._applying_tnum = False
        self._ensure_tabular_font()
        self._spin.installEventFilter(self)
        require_focus_for_wheel(self._spin)

        self.minus_button = Button(icon="minus", variant="subtle")
        self.minus_button.setObjectName("numberMinus")
        self.minus_button.setAccessibleName(self.tr("Decrease"))
        self.plus_button = Button(icon="plus", variant="subtle")
        self.plus_button.setObjectName("numberPlus")
        self.plus_button.setAccessibleName(self.tr("Increase"))
        for button in (self.minus_button, self.plus_button):
            button.setFixedSize(38, 34)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setAutoRepeat(True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.minus_button)
        layout.addWidget(self._spin, 1)
        layout.addWidget(self.plus_button)
        self.setFixedHeight(36)

        self.minus_button.clicked.connect(self._spin.stepDown)
        self.plus_button.clicked.connect(self._spin.stepUp)
        self._spin.valueChanged.connect(self._on_value_changed)
        self._sync_buttons()

    @property
    def spin_box(self):
        return self._spin

    def value(self):
        return self._spin.value()

    def setValue(self, value) -> None:
        self._spin.setValue(value)

    def setRange(self, minimum, maximum) -> None:
        self._spin.setRange(minimum, maximum)
        self._sync_buttons()

    def _on_value_changed(self, value) -> None:
        self._sync_buttons()
        self.valueChanged.emit(value)

    def _sync_buttons(self) -> None:
        value = self._spin.value()
        self.minus_button.setEnabled(self.isEnabled() and value > self._spin.minimum())
        self.plus_button.setEnabled(self.isEnabled() and value < self._spin.maximum())

    def _ensure_tabular_font(self) -> None:
        if self._applying_tnum or not hasattr(QFont, "Tag"):
            return
        tag = QFont.Tag("tnum")
        targets = [self._spin]
        line_edit = self._spin.lineEdit() if hasattr(self._spin, "lineEdit") else None
        if line_edit is not None:
            targets.append(line_edit)
        self._applying_tnum = True
        try:
            for widget in targets:
                current = widget.font()
                if not hasattr(current, "setFeature"):
                    continue
                if hasattr(current, "isFeatureSet") and current.isFeatureSet(tag) and current.featureValue(tag) == 1:
                    continue
                updated = QFont(current)
                updated.setFeature(tag, 1)
                widget.setFont(updated)
        finally:
            self._applying_tnum = False

    def eventFilter(self, obj, event) -> bool:
        if obj is self._spin:
            etype = event.type()
            if etype in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
                set_style_property(self, "focused", etype == QEvent.Type.FocusIn)
            elif etype in (QEvent.Type.FontChange, QEvent.Type.StyleChange, QEvent.Type.Polish):
                self._ensure_tabular_font()
        return super().eventFilter(obj, event)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == event.Type.EnabledChange:
            self._sync_buttons()
        elif event.type() in (event.Type.FontChange, event.Type.StyleChange):
            self._ensure_tabular_font()
