from PySide6.QtCore import QEvent, QPoint, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QImage, QLinearGradient, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                               QSizePolicy, QVBoxLayout, QWidget)

from ok.ui.qt.kit.icons import icon as kit_icon, is_single_color, tinted_icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import SlidingIndicator, paint_rounded
from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll
from ok.ui.qt.kit.spring import SPRING_MICRO, SPRING_SNAPPY, RectSpring, Spring, should_skip_motion
from ok.ui.qt.kit.theme import set_style_property, theme

_GEOMETRY_EVENTS = (QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.Hide)
ICON_FILL_EDGE = 0.35
HIT_PADDING = 9


def _prepare_blend_image(pixmap: QPixmap) -> QImage:
    image = pixmap.toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(1.0)
    return image


def _diagonal_blend_images(base: QImage, top: QImage, dpr: float, progress: float) -> QPixmap:
    """``top`` revealed over ``base`` from the bottom-left corner using pre-converted ARGB32 images."""
    width, height = top.width(), top.height()
    end = progress * (1.0 + ICON_FILL_EDGE)

    def coverage(position: float) -> float:
        return min(1.0, max(0.0, (end - position) / ICON_FILL_EDGE))

    mask = QLinearGradient(0, height, width, 0)
    for position in sorted({0.0, 1.0, *(p for p in (end - ICON_FILL_EDGE, end) if 0.0 < p < 1.0)}):
        mask.setColorAt(position, QColor(0, 0, 0, round(255 * coverage(position))))

    revealed = top.copy()
    painter = QPainter(revealed)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
    painter.fillRect(revealed.rect(), mask)
    painter.end()

    result = base.copy()
    painter = QPainter(result)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
    painter.fillRect(result.rect(), mask)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    painter.drawImage(0, 0, revealed)
    painter.end()

    pixmap = QPixmap.fromImage(result)
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


def _diagonal_blend(base: QPixmap, top: QPixmap, progress: float) -> QPixmap:
    return _diagonal_blend_images(_prepare_blend_image(base), _prepare_blend_image(top), top.devicePixelRatio(), progress)


EXPANDED_WIDTH = 220
COMPACT_WIDTH = 62
ICON_TEXT_SPACING = 10
NAV_INDICATOR_DURATION = 145
SIDEBAR_PADDING = 10
BRAND_BAR_HEIGHT = 52
# Centers the 18px icon in a COMPACT_WIDTH rail, so the icon never jumps horizontally.
ICON_LEFT = (COMPACT_WIDTH - 2 * SIDEBAR_PADDING - 18) // 2
BRAND_ICON_LEFT = (COMPACT_WIDTH - 2 * SIDEBAR_PADDING - 22) // 2


class NavItem(QPushButton):
    """One navigation entry with tactile pointer-down response and selection sweep."""

    def __init__(self, key: str, text: str, icon=None, parent=None):
        super().__init__(parent)
        self.key = key
        self._press_p = 0.0
        self._last_sink = 0
        self._keyboard_focus = False
        self._set_source(icon)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(36)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setToolTip(text)

        self.icon_label = QLabel(self)
        self.icon_label.setFixedSize(18, 18)
        self.text_label = QLabel(text, self)
        self.text_label.setObjectName("navText")
        self.dot = QLabel(self)
        self.dot.setObjectName("navDot")
        self.dot.setFixedSize(7, 7)
        self.dot.hide()
        for label in (self.icon_label, self.text_label, self.dot):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(ICON_LEFT, 0, 12, 0)
        layout.setSpacing(ICON_TEXT_SPACING)
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label, 1)
        layout.addStretch(0)
        layout.addWidget(self.dot)

        self._fill_from = None
        self._fill_to = None
        self._fill_to_pixmap = None
        self._fill_dpr = 1.0
        self._icon_cache = {}
        self._icon_cache_dpr = 0.0
        self._fill_spring = Spring(0.0, SPRING_SNAPPY, on_update=self._paint_fill, owner=self)
        self._press_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_press_step, owner=self)
        self.pressed.connect(lambda: self._press_spring.set_target(1.0))
        self.released.connect(lambda: self._press_spring.set_target(0.0))

        self.toggled.connect(self._on_toggled)
        theme.changed.connect(self._on_theme_changed_icon)
        self._refresh_icon()

    def _on_press_step(self, value: float) -> None:
        self._press_p = float(value)
        sink = 1 if self._press_p >= 0.45 else 0
        if sink != self._last_sink:
            self._last_sink = sink
            self.layout().setContentsMargins(ICON_LEFT, sink, 12, 0)
        self.update()

    def hitButton(self, pos) -> bool:
        return self.rect().adjusted(-HIT_PADDING, -HIT_PADDING, HIT_PADDING, HIT_PADDING).contains(pos)

    def mousePressEvent(self, event) -> None:
        if self._keyboard_focus:
            self._keyboard_focus = False
            self.update()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._press_spring.set_target(1.0 if self.hitButton(event.position().toPoint()) else 0.0)
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        if not self.isDown():
            self._press_spring.set_target(0.0)

    def focusInEvent(self, event) -> None:
        self._keyboard_focus = event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event) -> None:
        self._keyboard_focus = False
        super().focusOutEvent(event)
        self.update()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange and not self.isEnabled():
            self._keyboard_focus = False
            self._press_spring.snap(0.0)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        show_focus = self.hasFocus() and self.focusPolicy() != Qt.FocusPolicy.NoFocus and self._keyboard_focus
        if (not self.isEnabled() or self._press_p <= 0.01) and not show_focus:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.isEnabled() and self._press_p > 0.01:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, round((36 if theme.is_dark() else 18) * self._press_p)))
            painter.drawRoundedRect(rect, 9.0, 9.0)
        if show_focus:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(theme.accent(), 1.5))
            painter.drawRoundedRect(rect.adjusted(0.75, 0.75, -0.75, -0.75), 8.25, 8.25)

    def text(self) -> str:
        return self.text_label.text()

    def setText(self, text: str) -> None:
        self.text_label.setText(text)
        self.setToolTip(text)

    def set_icon(self, icon) -> None:
        self._set_source(icon)
        self._refresh_icon()

    def _on_theme_changed_icon(self) -> None:
        self._icon_cache.clear()
        self._refresh_icon()

    def _set_source(self, icon) -> None:
        self._icon_source = icon
        self._tinted = isinstance(icon, str) or (isinstance(icon, QIcon) and is_single_color(icon))
        if hasattr(self, "_icon_cache"):
            self._icon_cache.clear()

    def set_badge(self, visible: bool) -> None:
        self.dot.setVisible(visible)

    def set_compact(self, compact: bool) -> None:
        self.text_label.setVisible(not compact)

    def _on_toggled(self, checked: bool) -> None:
        set_style_property(self.text_label, "selected", checked)
        if checked and self._tinted and self.isVisible():
            self._fill_spring.stop()
            base_pixmap = self._icon_pixmap(False)
            top_pixmap = self._icon_pixmap(True)
            self._fill_from = _prepare_blend_image(base_pixmap)
            self._fill_to = _prepare_blend_image(top_pixmap)
            self._fill_to_pixmap = top_pixmap
            self._fill_dpr = top_pixmap.devicePixelRatio()
            self._fill_spring.snap(0.0, notify=False)
            self._paint_fill(0.0)
            self._fill_spring.set_target(1.0)
        else:
            self._refresh_icon()

    def _icon_pixmap(self, selected: bool):
        dpr = self.devicePixelRatioF()
        if dpr != self._icon_cache_dpr:
            self._icon_cache.clear()
            self._icon_cache_dpr = dpr
        cached = self._icon_cache.get(selected)
        if cached is not None:
            return cached
        source = self._icon_source
        color = "accent" if selected else "text_secondary"
        if isinstance(source, str):
            qicon = kit_icon(source, color, 1.75)
        elif self._tinted:
            qicon = tinted_icon(source, color)
        else:
            qicon = source
        pix = qicon.pixmap(QSize(18, 18), dpr)
        self._icon_cache[selected] = pix
        return pix

    def _refresh_icon(self) -> None:
        self._fill_spring.stop()
        self._fill_from = self._fill_to = self._fill_to_pixmap = None
        if self._icon_source is None:
            self.icon_label.clear()
            return
        self.icon_label.setPixmap(self._icon_pixmap(self.isChecked()))

    def _paint_fill(self, value) -> None:
        if self._fill_from is None:
            return
        progress = float(value)
        if progress >= 0.995:
            self.icon_label.setPixmap(self._fill_to_pixmap)
            self._fill_from = self._fill_to = self._fill_to_pixmap = None
            return
        self.icon_label.setPixmap(
            _diagonal_blend_images(self._fill_from, self._fill_to, self._fill_dpr, max(0.0, progress))
        )


class NavigationView(QWidget):
    """Full-height translucent Apple sidebar with top brand header, fluid indicator, and zero-jank collapse."""

    current_changed = Signal(str)
    compact_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("kitSidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._items = {}
        self._sections = {}
        self._compact = False
        self._brand_icon_source = None
        self._brand_badge_text = ""

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._group.buttonClicked.connect(lambda button: self.current_changed.emit(button.key))
        self._indicator = SlidingIndicator(self, self._indicator_rect, NAV_INDICATOR_DURATION)
        self._compact_glide = RectSpring(
            SPRING_SNAPPY,
            on_update=lambda _rect: self._update_indicator_region(),
            on_rest=self._on_compact_glide_rest,
            owner=self,
        )
        self._last_indicator_rect: QRectF | None = None
        self._group.buttonToggled.connect(self._on_item_toggled)
        theme.changed.connect(self.update)

        # Unified top brand bar (hidden until TitleBar delegates brand info in unified shell mode)
        self.brand_header = QWidget(self)
        self.brand_header.setFixedHeight(BRAND_BAR_HEIGHT - 8)
        self.brand_header.hide()
        self.brand_icon_label = QLabel(self.brand_header)
        self.brand_icon_label.setFixedSize(22, 22)
        self.brand_icon_label.setScaledContents(True)
        self.brand_title_label = Label("", "strong", self.brand_header)
        self.brand_badge_label = Label("", "caption", self.brand_header, tabular=True)
        self.brand_badge_label.setObjectName("brandSubBadge")
        self.brand_badge_label.hide()
        for w in (self.brand_icon_label, self.brand_title_label, self.brand_badge_label):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        brand_text_col = QVBoxLayout()
        brand_text_col.setContentsMargins(0, 0, 0, 0)
        brand_text_col.setSpacing(0)
        brand_text_col.addWidget(self.brand_title_label)
        brand_text_col.addWidget(self.brand_badge_label)
        brand_layout = QHBoxLayout(self.brand_header)
        brand_layout.setContentsMargins(BRAND_ICON_LEFT, 2, 4, 2)
        brand_layout.setSpacing(9)
        brand_layout.addWidget(self.brand_icon_label, 0, Qt.AlignmentFlag.AlignVCenter)
        brand_layout.addLayout(brand_text_col, 1)

        scroll = QScrollArea(self)
        self._scroll = scroll
        scroll.verticalScrollBar().valueChanged.connect(self._on_scroll)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        install_smooth_scroll(scroll)
        contents = QWidget()
        contents.setObjectName("scrollContents")
        scroll.setWidget(contents)
        self._sections_layout = QVBoxLayout(contents)
        self._sections_layout.setContentsMargins(0, 0, 0, 0)
        self._sections_layout.setSpacing(0)
        self._sections_layout.addStretch(1)

        self._bottom = QVBoxLayout()
        self._bottom.setContentsMargins(0, 0, 0, 0)
        self._bottom.setSpacing(2)
        separator = QFrame(self)
        separator.setObjectName("navSeparator")
        separator.setFixedHeight(1)

        self.collapse_button = NavItem("__collapse__", self.tr("Collapse"), "panel", self)
        self.collapse_button.setCheckable(False)
        self.collapse_button.clicked.connect(lambda: self.set_compact(not self._compact))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SIDEBAR_PADDING, 8, SIDEBAR_PADDING, 10)
        layout.setSpacing(6)
        layout.addWidget(self.brand_header)
        layout.addWidget(scroll, 1)
        layout.addWidget(separator)
        layout.addLayout(self._bottom)
        layout.addWidget(self.collapse_button)
        self.setFixedWidth(EXPANDED_WIDTH)

    # --- unified shell brand header & native window drag -----------------------

    def set_brand_title(self, title: str) -> None:
        self.brand_title_label.setText(title or "")
        self.brand_header.setVisible(bool(title or self._brand_icon_source is not None))
        self._sync_brand_compact()

    def set_brand_badge(self, badge: str) -> None:
        self._brand_badge_text = badge or ""
        self.brand_badge_label.setText(self._brand_badge_text)
        self._sync_brand_compact()

    def set_brand_icon(self, icon) -> None:
        self._brand_icon_source = icon
        if icon is not None and not icon.isNull():
            self.brand_icon_label.setPixmap(icon.pixmap(QSize(22, 22), self.devicePixelRatioF()))
            self.brand_header.show()
        self._sync_brand_compact()

    def _sync_brand_compact(self) -> None:
        self.brand_title_label.setVisible(not self._compact and bool(self.brand_title_label.text()))
        self.brand_badge_label.setVisible(not self._compact and bool(self._brand_badge_text))

    def is_drag_area(self, pos: QPoint) -> bool:
        """Allow dragging the window from the top brand strip or empty sidebar chrome."""
        if not self.rect().contains(pos):
            return False
        if self.brand_header.isVisible() and pos.y() <= self.brand_header.geometry().bottom() + 6:
            child = self.childAt(pos)
            return not isinstance(child, QAbstractButton)
        return False

    # --- items & sections ------------------------------------------------------

    def add_section(self, key: str, title: str = None) -> None:
        if key in self._sections:
            return
        box = QWidget()
        box_layout = QVBoxLayout(box)
        box_layout.setContentsMargins(0, 0, 0, 10)
        box_layout.setSpacing(2)
        header = Label(title or "", "section", box)
        header.setContentsMargins(12, 6, 0, 6)
        header.setProperty("fullText", header.text())
        header.setVisible(bool(title))
        if title:
            header.setFixedHeight(header.sizeHint().height())
        box_layout.addWidget(header)
        box.hide()
        box.installEventFilter(self)
        self._sections[key] = (box, box_layout, header)
        self._sections_layout.insertWidget(self._sections_layout.count() - 1, box)

    def add_item(self, key: str, text: str, icon=None, section: str = None, bottom: bool = False) -> NavItem:
        if key in self._items:
            raise ValueError(f"duplicate navigation key: {key!r}")
        item = NavItem(key, text, icon, self)
        item.set_compact(self._compact)
        self._items[key] = item
        self._group.addButton(item)
        item.installEventFilter(self)
        if bottom:
            self._bottom.addWidget(item)
        else:
            if section not in self._sections:
                self.add_section(section)
            box, box_layout, _header = self._sections[section]
            box_layout.addWidget(item)
            box.show()
        return item

    def remove_item(self, key: str) -> None:
        item = self._items.pop(key, None)
        if item is None:
            return
        self._group.removeButton(item)
        if self._indicator.item() is item:
            self._compact_glide.clear()
            self._indicator.set_item(self._group.checkedButton(), animate=False)
            self._update_indicator_region()
        container = item.parentWidget()
        item.setParent(None)
        item.deleteLater()
        for box, box_layout, _header in self._sections.values():
            if box is container:
                box.setVisible(box_layout.count() > 1)

    def item(self, key: str) -> NavItem:
        return self._items[key]

    def has_item(self, key: str) -> bool:
        return key in self._items

    def keys(self) -> list:
        return list(self._items)

    def current_key(self):
        button = self._group.checkedButton()
        return button.key if button else None

    def set_current(self, key: str) -> None:
        if key in self._items:
            self._items[key].setChecked(True)

    def set_badge(self, key: str, visible: bool) -> None:
        if key in self._items:
            self._items[key].set_badge(visible)

    def is_compact(self) -> bool:
        return self._compact

    def set_compact(self, compact: bool, animate: bool = True) -> None:
        """Switch between the full sidebar and the icon rail in a single zero-thrash layout pass.

        Eliminates 150ms of per-frame whole-window layout recalculation while
        spring-gliding the selection pill to its new width.
        """
        if compact == self._compact:
            return
        prev_rect = self._active_indicator_rect()
        self._compact = compact
        self.collapse_button.setText(self.tr("Expand") if compact else self.tr("Collapse"))
        target = COMPACT_WIDTH if compact else EXPANDED_WIDTH
        if compact:
            self._show_text(False)
        self.setFixedWidth(target)
        if not compact:
            self._show_text(True)
        self._sync_brand_compact()

        checked = self._group.checkedButton()
        if checked is not None and animate and self.isVisible() and prev_rect is not None and not should_skip_motion(self):
            animate_from = getattr(self._indicator, "animate_from", None)
            if callable(animate_from):
                self._compact_glide.clear()
                animate_from(prev_rect, checked)
            else:
                self._compact_glide.snap(prev_rect)
                self._compact_glide.set_target(self._indicator_rect(checked), animate=True)
        else:
            self._compact_glide.clear()
        self.update()
        self.compact_changed.emit(compact)

    # --- selection highlight ---------------------------------------------------

    def _active_indicator_rect(self) -> QRectF | None:
        if self._compact_glide.is_running():
            return self._compact_glide.rect()
        return self._indicator.rect()

    def _on_compact_glide_rest(self) -> None:
        self._compact_glide.clear()
        self._update_indicator_region()

    def _indicator_clip(self) -> QRectF:
        viewport = self._scroll.viewport()
        top = viewport.mapTo(self, QPoint(0, 0)).y()
        item = self._indicator.item()
        if self._indicator.is_animating() or self._compact_glide.is_running() or (item is not None and item.parentWidget() is self):
            return QRectF(0, top, self.width(), self.height() - top)
        return QRectF(0, top, self.width(), viewport.height())

    def _update_indicator_region(self) -> None:
        clip = self._indicator_clip()
        cur = self._active_indicator_rect()
        cur_vis = cur.intersected(clip) if cur is not None else QRectF()
        prev_vis = self._last_indicator_rect if self._last_indicator_rect is not None else QRectF()
        dirty = QRectF()
        for r in (prev_vis, cur_vis):
            if not r.isEmpty():
                dirty = r if dirty.isEmpty() else dirty.united(r)
        if not dirty.isEmpty():
            self.update(dirty.adjusted(-4, -4, 4, 4).toAlignedRect())

    def _on_scroll(self, *_args) -> None:
        item = self._indicator.item()
        if item is None or item.parentWidget() is self:
            return
        self._update_indicator_region()

    def _on_item_toggled(self, button, checked: bool) -> None:
        if checked:
            self._compact_glide.clear()
            self._indicator.set_item(button)

    def _indicator_rect(self, item) -> QRectF:
        return QRectF(QRect(item.mapTo(self, QPoint(0, 0)), item.size()))

    def eventFilter(self, watched, event) -> bool:
        if event.type() in _GEOMETRY_EVENTS:
            cur = self._indicator.item()
            if cur is not None and (watched is cur or watched is cur.parentWidget()):
                self._update_indicator_region()
        return super().eventFilter(watched, event)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        rect = self._active_indicator_rect()
        if rect is None:
            self._last_indicator_rect = None
            return
        rect = rect.intersected(self._indicator_clip())
        if rect.isEmpty():
            self._last_indicator_rect = None
            return
        self._last_indicator_rect = QRectF(rect)
        accent = theme.color("accent")
        dark = theme.is_dark()
        fill = QColor(accent)
        fill.setAlphaF(0.16 if dark else 0.13)
        border = QColor(accent)
        border.setAlphaF(0.42 if dark else 0.34)
        paint_rounded(self, rect, 9, fill, border, specular=0.14 if dark else 0.5)

    def _show_text(self, visible: bool) -> None:
        for item in list(self._items.values()) + [self.collapse_button]:
            item.set_compact(not visible)
        for _box, _layout, header in self._sections.values():
            header.setText(header.property("fullText") if visible else "")
