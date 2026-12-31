"""Input widgets.

Plain Qt inputs (QLineEdit, QCheckBox, QRadioButton, QTextEdit, ...) are
styled by the kit stylesheet and are used directly. This module adds the
inputs that need structure beyond a stylesheet.
"""

import shiboken6
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPalette, QPen, QPixmap, QRegion
from PySide6.QtWidgets import (QApplication, QComboBox, QDoubleSpinBox, QFrame, QHBoxLayout, QListView, QSpinBox,
                               QStyle, QStyledItemDelegate, QStyleOptionComboBox,
                               QStyleOptionViewItem, QStylePainter, QWidget)

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.glass import grab_frosted_backdrop, paint_glass_rim, reduced_transparency
from ok.ui.qt.kit.spring import SPRING_MICRO, SPRING_SNAPPY, Spring, should_skip_motion
from ok.ui.qt.kit.surface import paint_ambient_shadow
from ok.ui.qt.kit.theme import set_style_property, theme

POPUP_ANIMATION_DURATION = 180
POPUP_FADE_DURATION = 140
POPUP_SLIDE_DISTANCE = 6
POPUP_GAP = 3
POPUP_SCREEN_WIDTH_INSET = 100
_POPUP_RADIUS = 10.0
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
    """Paints rows over frosted glass with a gliding luminous hover pill and accent marker."""

    def __init__(self, view: QListView):
        super().__init__(view)
        self._view = view
        self._hover_row = -1
        self._pill_y = 0.0
        self._pill_h = 30.0
        self._pill_alpha = 0.0
        self._pill_init = False
        self._spring = Spring(0.0, SPRING_MICRO, on_update=self._on_pill_y, owner=view)
        self._fade_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_pill_alpha, owner=view)

    def reset_hover(self) -> None:
        self._hover_row = -1
        self._pill_init = False
        self._pill_alpha = 0.0
        self._spring.stop()
        self._fade_spring.stop()

    def set_hover_row(self, row: int, rect: QRect | None = None) -> None:
        if row == self._hover_row:
            return
        self._hover_row = row
        if row < 0 or rect is None or not rect.isValid():
            self._fade_spring.set_target(0.0)
            return
        target_y = float(rect.top() + 2)
        self._pill_h = float(max(20, rect.height() - 4))
        if should_skip_motion(self._view) or not self._pill_init:
            self._pill_init = True
            self._pill_y = target_y
            self._spring.snap(target_y, notify=False)
            self._pill_alpha = 1.0
            self._fade_spring.snap(1.0, notify=False)
            self._view.viewport().update()
        else:
            self._spring.set_target(target_y)
            self._fade_spring.set_target(1.0)

    def _on_pill_y(self, value: float) -> None:
        self._pill_y = float(value)
        if shiboken6.isValid(self._view):
            self._view.viewport().update()

    def _on_pill_alpha(self, value: float) -> None:
        self._pill_alpha = max(0.0, min(1.0, float(value)))
        if shiboken6.isValid(self._view):
            self._view.viewport().update()

    def paint_hover_pill(self, painter: QPainter, vp_rect: QRect) -> None:
        if self._pill_alpha <= 0.02 or not self._pill_init:
            return
        dark = theme.is_dark()
        rr = QRectF(vp_rect.left() + 6.0, self._pill_y, max(0.0, vp_rect.width() - 12.0), self._pill_h)
        fill = QColor(theme.accent())
        fill.setAlphaF((0.20 if dark else 0.11) * self._pill_alpha)
        rim = QColor(255, 255, 255, round((58 if dark else 210) * self._pill_alpha))
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(QBrush(fill))
        painter.setPen(QPen(rim, 1.0))
        painter.drawRoundedRect(rr, 7.0, 7.0)
        painter.restore()

    def paint(self, painter, option, index) -> None:
        option = QStyleOptionViewItem(option)
        rect = option.rect
        viewport = self._view.viewport().rect()
        rect.setLeft(max(rect.left(), viewport.left()))
        rect.setRight(min(rect.right(), viewport.right()))
        option.rect = rect
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        dark = theme.is_dark()
        if selected:
            rr = QRectF(rect.left() + 6.0, rect.top() + 2.0, max(0.0, rect.width() - 12.0), max(0.0, rect.height() - 4.0))
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(255, 255, 255, 22) if dark else QColor(15, 23, 42, 11)))
            painter.drawRoundedRect(rr, 7.0, 7.0)
            marker = QRectF(rr.left() + 5.0, rr.center().y() - 7.5, 3.0, 15.0)
            if option.direction == Qt.LayoutDirection.RightToLeft:
                marker.moveRight(rr.right() - 5.0)
            painter.setBrush(QBrush(theme.accent()))
            painter.drawRoundedRect(marker, 1.5, 1.5)
            painter.restore()

        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        painter.save()
        font = QFont(option.font)
        if selected:
            font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(theme.color("text") if (option.state & QStyle.StateFlag.State_Enabled) else theme.color("text_disabled"))
        text_rect = rect.adjusted(20, 0, -14, 0)
        elided = painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, max(0, text_rect.width()))
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)
        painter.restore()


class _GlassComboListView(QListView):
    """Transparent QListView that paints the gliding liquid hover pill beneath rows."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.viewport().setAutoFillBackground(False)

    def paintEvent(self, event) -> None:
        delegate = self.itemDelegate()
        if isinstance(delegate, _ComboItemDelegate):
            painter = QPainter(self.viewport())
            delegate.paint_hover_pill(painter, self.viewport().rect())
            painter.end()
        super().paintEvent(event)

    def mouseMoveEvent(self, event) -> None:
        delegate = self.itemDelegate()
        if isinstance(delegate, _ComboItemDelegate):
            idx = self.indexAt(event.position().toPoint())
            if idx.isValid() and (idx.flags() & Qt.ItemFlag.ItemIsEnabled):
                delegate.set_hover_row(idx.row(), self.visualRect(idx))
            else:
                delegate.set_hover_row(-1)
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:
        delegate = self.itemDelegate()
        if isinstance(delegate, _ComboItemDelegate):
            delegate.set_hover_row(-1)
        super().leaveEvent(event)


class _ComboPopupShadow(QWidget):
    """Underlay painting cached 9-slice shadow, frosted Gaussian-blur backdrop, and Liquid Glass rim."""

    def __init__(self, popup: QWidget, view: QWidget, radius: float = _POPUP_RADIUS):
        super().__init__(popup)
        self._popup = popup
        self._view = view
        self._radius = radius
        self._frosted: QPixmap | None = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.show()
        self.stackUnder(view)

    def set_frosted(self, pixmap: QPixmap | None) -> None:
        self._frosted = pixmap
        self.update()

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
        dark = theme.is_dark()
        paint_ambient_shadow(
            painter,
            card_rect,
            self._radius,
            spread=10,
            alpha=92 if dark else 40,
            opacity=1.0,
            y_offset=4.0,
        )
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        clip = QPainterPath()
        clip.addRoundedRect(card_rect, self._radius, self._radius)
        painter.setClipPath(clip)
        if self._frosted is not None and not self._frosted.isNull() and not reduced_transparency():
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            painter.drawPixmap(card_rect, self._frosted, QRectF(self._frosted.rect()))
        else:
            painter.fillRect(card_rect, theme.color("surface_alt"))
        painter.restore()
        paint_glass_rim(painter, card_rect, self._radius, dark, prism_alpha=24 if dark else 20, line_w=1.35)


class _ComboRevealOverlay(QWidget):
    """Ephemeral snapshot overlay driving anchored unfold + materialize (0 QGraphicsOpacityEffect)."""

    def __init__(self, popup: QWidget):
        super().__init__(popup)
        self._snap: QPixmap | None = None
        self._card_rect = QRectF()
        self._progress = 1.0
        self._from_top = True
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.hide()

    def start(self, snap: QPixmap, card_rect: QRectF, *, from_top: bool) -> None:
        self._snap = snap
        self._card_rect = QRectF(card_rect)
        self._from_top = bool(from_top)
        self._progress = 0.0
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self.update()

    def set_progress(self, progress: float) -> None:
        self._progress = max(0.0, min(1.0, float(progress)))
        self.update()

    def clear(self) -> None:
        self._snap = None
        self.hide()

    def paintEvent(self, _event) -> None:
        if self._snap is None or self._snap.isNull():
            return
        t = self._progress
        sx = 0.96 + 0.04 * t
        sy = 0.90 + 0.10 * t
        op = 0.18 + 0.82 * t
        anchor_y = self._card_rect.top() if self._from_top else self._card_rect.bottom()
        anchor_x = self._card_rect.center().x()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setOpacity(op)
        painter.translate(anchor_x, anchor_y)
        painter.scale(sx, sy)
        painter.translate(-anchor_x, -anchor_y)
        painter.drawPixmap(0, 0, self._snap)
        painter.end()


class ComboBox(QComboBox):
    """A combo box whose popup items can be styled (rounded, padded rows)."""

    def __init__(self, items=None, parent=None):
        super().__init__(parent)
        require_focus_for_wheel(self)
        self._configured_popup = None
        self._popup_shadow = None
        self._reveal_overlay = None
        self._animating_popup = False
        self._popup_spring = Spring(
            1.0,
            SPRING_SNAPPY,
            on_update=self._step_popup,
            on_rest=self._finish_popup_animation,
            owner=self,
        )
        view = _GlassComboListView(self)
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
        if self._reveal_overlay is not None and shiboken6.isValid(self._reveal_overlay):
            self._reveal_overlay.deleteLater()
        self._popup_shadow = _ComboPopupShadow(popup, view, radius=_POPUP_RADIUS)
        self._reveal_overlay = _ComboRevealOverlay(popup)
        popup.installEventFilter(self)
        self._configured_popup = popup

    def showPopup(self) -> None:
        self._configure_popup()
        view = self.view()
        popup = view.window()
        if popup.isVisible():
            return
        delegate = view.itemDelegate()
        if isinstance(delegate, _ComboItemDelegate):
            delegate.reset_hover()

        effect = Qt.UIEffect.UI_AnimateCombo
        effect_enabled = QApplication.isEffectEnabled(effect)
        animate = (
            self.count() > 0
            and self.isVisible()
            and not should_skip_motion(self)
        )
        popup.setWindowOpacity(0.0)
        if effect_enabled:
            QApplication.setEffectEnabled(effect, False)
        try:
            view.doItemsLayout()
            super().showPopup()
            if popup.isVisible():
                self._adjust_popup_geometry(view, popup)
                self._capture_popup_blur(view, popup)
                if animate and view.height() > 0:
                    self._animate_popup(view, popup)
                else:
                    popup.setWindowOpacity(1.0)
        finally:
            if effect_enabled:
                QApplication.setEffectEnabled(effect, True)
            if popup.isVisible() and not self._animating_popup:
                popup.setWindowOpacity(1.0)

    def _capture_popup_blur(self, view, popup) -> None:
        if self._popup_shadow is None or not shiboken6.isValid(self._popup_shadow):
            return
        if reduced_transparency():
            self._popup_shadow.set_frosted(None)
            return
        card_geo = view.geometry()
        global_rect = QRect(popup.mapToGlobal(card_geo.topLeft()), card_geo.size())
        frosted = grab_frosted_backdrop(
            self,
            global_rect,
            dark=theme.is_dark(),
            blur_sigma=5.0,
            wash_alpha=0.62 if theme.is_dark() else 0.72,
            sat_boost=1.42,
            exclude_widget=popup,
        )
        self._popup_shadow.set_frosted(frosted)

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
        # Keep Qt's chosen side, recomputing height so shadow margins and viewport margins
        # never steal vertical space from visible rows (otherwise 2-item popups show 1 row + scrollbar).
        view_h_want = 0
        row_count = self.count()
        visible_rows = min(row_count, max(1, self.maxVisibleItems()))
        if row_count > 0:
            spacing = max(0, view.spacing())
            for row in range(visible_rows):
                rh = view.sizeHintForRow(row)
                if rh <= 0:
                    rh = max(30, view.fontMetrics().height() + 12)
                view_h_want += rh
            if visible_rows > 1:
                view_h_want += spacing * (visible_rows - 1)
            vm = view.viewportMargins()
            view_chrome = view.frameWidth() * 2 + vm.top() + vm.bottom()
            height = view_h_want + view_chrome + pad_t + pad_b
            height_limit = max(1, screen.height() - 16 + pad_t + pad_b)
            height = min(height, height_limit)
        else:
            height = popup.height()

        anchor_top_vis = popup.geometry().top() + pad_t
        anchor_bot_vis = popup.geometry().bottom() - pad_b
        y = popup.y()
        if anchor_top_vis >= anchor.bottom():
            y = min(anchor.bottom() + 1 + POPUP_GAP - pad_t, screen.bottom() - height + 1 + pad_b)
        elif anchor_bot_vis <= anchor.top():
            y = max(anchor.top() - height - POPUP_GAP + pad_b, screen.top() - pad_t)
        else:
            y = min(max(y, screen.top() - pad_t), screen.bottom() - height + 1 + pad_b)
        popup.setGeometry(x, y, width, height)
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
        if self._reveal_overlay is None or not shiboken6.isValid(self._reveal_overlay):
            popup.setWindowOpacity(1.0)
            return
        combo_top = self.mapToGlobal(QPoint(0, 0)).y()
        view_center_y = popup.y() + view.y() + view.height() / 2
        if view_center_y >= combo_top + self.height():
            from_top = True
        elif view_center_y <= combo_top:
            from_top = False
        else:
            popup.setWindowOpacity(1.0)
            return

        dpr = max(1.0, float(popup.devicePixelRatioF() or 1.0))
        snap = QPixmap(max(1, round(popup.width() * dpr)), max(1, round(popup.height() * dpr)))
        snap.setDevicePixelRatio(dpr)
        snap.fill(Qt.GlobalColor.transparent)
        if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
            self._popup_shadow.sync()
        was_hidden = not self._reveal_overlay.isHidden()
        self._reveal_overlay.hide()
        popup.render(snap, QPoint(0, 0), QRegion(popup.rect()), QWidget.RenderFlag.DrawChildren)
        if was_hidden:
            self._reveal_overlay.show()
        if snap.isNull():
            popup.setWindowOpacity(1.0)
            return

        self._animating_popup = True
        if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
            self._popup_shadow.hide()
        view.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        view.hide()
        self._reveal_overlay.start(snap, QRectF(view.geometry()), from_top=from_top)
        popup.setWindowOpacity(1.0)
        self._popup_spring.snap(0.0, notify=False)
        self._popup_spring.set_target(1.0)

    def _step_popup(self, progress: float) -> None:
        if not self._animating_popup or self._reveal_overlay is None or not shiboken6.isValid(self._reveal_overlay):
            self._finish_popup_animation()
            return
        view = self.view()
        if view is None or not view.window().isVisible():
            self._finish_popup_animation()
            return
        self._reveal_overlay.set_progress(progress)

    def _finish_popup_animation(self) -> None:
        if not self._animating_popup:
            return
        self._animating_popup = False
        self._popup_spring.stop()
        view = self.view()
        if self._reveal_overlay is not None and shiboken6.isValid(self._reveal_overlay):
            self._reveal_overlay.clear()
        if view is not None and shiboken6.isValid(view):
            view.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
            view.show()
            popup = view.window()
            popup.setWindowOpacity(1.0)
        if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
            self._popup_shadow.sync()

    def eventFilter(self, obj, event) -> bool:
        view = self.view()
        if view is not None and obj is view.window():
            event_type = event.type()
            if event_type in (QEvent.Type.Show, QEvent.Type.Resize) and not self._animating_popup:
                if self._popup_shadow is not None and shiboken6.isValid(self._popup_shadow):
                    self._popup_shadow.sync()
            elif event_type == QEvent.Type.Hide:
                self._finish_popup_animation()
                delegate = view.itemDelegate()
                if isinstance(delegate, _ComboItemDelegate):
                    delegate.reset_hover()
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
