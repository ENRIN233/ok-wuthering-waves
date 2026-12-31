"""Table widget with the kit theme, rounded headers and overlay scrolling."""

from PySide6.QtCore import QEvent, QRect, QRectF, QSignalBlocker, Qt
from PySide6.QtGui import QBrush, QColor, QCursor, QFont, QFontMetrics, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QScrollBar,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionSlider,
    QStyleOptionViewItem,
    QTableWidget,
)

from ok.ui.qt.kit.spring import SPRING_MICRO, Spring
from ok.ui.qt.kit.surface import install_scroll_edge, lerp_color
from ok.ui.qt.kit.theme import theme

FRAME_WIDTH = 1
FRAME_RADIUS = 10
INNER_RADIUS = FRAME_RADIUS - FRAME_WIDTH
SELECTION_ALPHA = 0.18  # Matches the stylesheet's accent_soft_strong selection.


def _rounded_path(rect: QRectF, top_left: bool, top_right: bool, bottom_left: bool, bottom_right: bool,
                  radius: float = INNER_RADIUS) -> QPainterPath:
    """Return ``rect`` with only the requested corners rounded."""
    path = QPainterPath()
    path.addRect(rect)
    diameter = radius * 2
    corners = (
        (top_left, QRectF(rect.left(), rect.top(), radius, radius),
         QRectF(rect.left(), rect.top(), diameter, diameter)),
        (top_right, QRectF(rect.right() - radius, rect.top(), radius, radius),
         QRectF(rect.right() - diameter, rect.top(), diameter, diameter)),
        (bottom_left, QRectF(rect.left(), rect.bottom() - radius, radius, radius),
         QRectF(rect.left(), rect.bottom() - diameter, diameter, diameter)),
        (bottom_right, QRectF(rect.right() - radius, rect.bottom() - radius, radius, radius),
         QRectF(rect.right() - diameter, rect.bottom() - diameter, diameter, diameter)),
    )
    for rounded, square, circle in corners:
        if rounded:
            outside = QPainterPath()
            outside.addRect(square)
            arc = QPainterPath()
            arc.addEllipse(circle)
            path = path.subtracted(outside.subtracted(arc))
    return path


class Table(QTableWidget):
    """A styled table that keeps the native QTableWidget model and interaction.

    Colors, frame and padding come from the kit stylesheet; this class only
    adds the rounded clipping, row hover and the overlay vertical scrollbar.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._hovered_row = -1
        self._round_top = False
        self._round_bottom = False
        self._viewport_clip = None
        self._last_visible_column: int | None = None
        self._tabular_columns: set[int] = set()
        self._header_bound = None
        self._scrollbar_overlay = _TableScrollBar(self)
        self._scrollbar_overlay.hide()
        self.setMouseTracking(True)
        self.setShowGrid(False)
        self.setVerticalScrollMode(self.ScrollMode.ScrollPerPixel)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll = self.verticalScrollBar()
        scroll.rangeChanged.connect(self._sync_scrollbar)
        scroll.valueChanged.connect(self._scrollbar_overlay.setValue)
        self._scrollbar_overlay.valueChanged.connect(scroll.setValue)
        self.setHorizontalHeader(_TableHeader(self))
        self.setItemDelegate(_TableItemDelegate(self))
        # The stylesheet would paint selections unclipped; the delegate draws them inside the frame.
        self.setStyleSheet("QTableWidget { selection-background-color: transparent; }")
        install_scroll_edge(self)

    @property
    def tabular_columns(self) -> set[int]:
        return set(self._tabular_columns)

    @tabular_columns.setter
    def tabular_columns(self, columns) -> None:
        updated = set(columns) if columns is not None else set()
        if updated != self._tabular_columns:
            self._tabular_columns = updated
            self.viewport().update()

    def set_tabular_columns(self, columns) -> None:
        self.tabular_columns = columns

    @property
    def last_visible_column(self) -> int:
        if self._last_visible_column is None:
            self._refresh_last_visible_column()
        return self._last_visible_column

    def setHorizontalHeader(self, header):
        self._unbind_header_signals()
        super().setHorizontalHeader(header)
        self._bind_header_signals(header)
        self._invalidate_last_visible_column()

    def _bind_header_signals(self, header) -> None:
        if header is None:
            return
        self._header_bound = header
        header.sectionCountChanged.connect(self._invalidate_last_visible_column)
        header.sectionMoved.connect(self._invalidate_last_visible_column)
        header.sectionResized.connect(self._on_header_section_resized)

    def _unbind_header_signals(self) -> None:
        header = self._header_bound
        self._header_bound = None
        if header is None:
            return
        for sig, slot in (
            (header.sectionCountChanged, self._invalidate_last_visible_column),
            (header.sectionMoved, self._invalidate_last_visible_column),
            (header.sectionResized, self._on_header_section_resized),
        ):
            try:
                sig.disconnect(slot)
            except (RuntimeError, TypeError):
                pass

    def _on_header_section_resized(self, _logical: int, old_size: int, new_size: int) -> None:
        if old_size == 0 or new_size == 0:
            self._invalidate_last_visible_column()

    def _invalidate_last_visible_column(self, *_args) -> None:
        self._last_visible_column = None

    def _refresh_last_visible_column(self) -> int:
        header = self.horizontalHeader()
        last = -1
        for visual in range(header.count() - 1, -1, -1):
            logical = header.logicalIndex(visual)
            if not header.isSectionHidden(logical):
                last = logical
                break
        self._last_visible_column = last
        return last

    def viewportEvent(self, event):
        if event.type() in (QEvent.Type.Enter, QEvent.Type.MouseMove):
            self._set_hovered_row(self.rowAt(event.position().toPoint().y()))
        elif event.type() == QEvent.Type.Leave:
            self._set_hovered_row(-1)
        return super().viewportEvent(event)

    def updateGeometries(self):
        super().updateGeometries()
        self._sync_scrollbar()
        overlay = self._scrollbar_overlay
        bounds = self.viewport().geometry()
        width = overlay.sizeHint().width()
        overlay.setGeometry(bounds.right() + 1 - width, bounds.top(), width, bounds.height())
        overlay.raise_()
        self._invalidate_last_visible_column()
        self._update_viewport_clip()

    def _sync_scrollbar(self, *_):
        # Mirror the table's vertical controller in a scrollbar over its right edge.
        scroll = self.verticalScrollBar()
        overlay = self._scrollbar_overlay
        with QSignalBlocker(overlay):
            overlay.setPageStep(scroll.pageStep())
            overlay.setSingleStep(scroll.singleStep())
            overlay.setRange(scroll.minimum(), scroll.maximum())
            overlay.setValue(scroll.value())
        visible = scroll.maximum() > scroll.minimum()
        if visible == overlay.isHidden():
            overlay.setVisible(visible)
            # Cells under the scrollbar inset their content while it is shown.
            self.viewport().update()

    def _update_viewport_clip(self):
        # Round only the viewport corners that meet the frame's rounded corners.
        no_left = not self.verticalHeader().isVisibleTo(self)
        self._round_top = not self.horizontalHeader().isVisibleTo(self)
        self._round_bottom = not self.horizontalScrollBar().isVisibleTo(self)
        if not (self._round_top or self._round_bottom):
            self._viewport_clip = None
            return
        self._viewport_clip = _rounded_path(
            QRectF(self.viewport().rect()),
            self._round_top and no_left, self._round_top,
            self._round_bottom and no_left, self._round_bottom,
        )

    def _cell_clip(self, cell: QRect):
        """The rounded clip for a cell touching a rounded corner, else None."""
        if self._viewport_clip is None:
            return None
        height = self.viewport().height()
        if (self._round_top and cell.top() < INNER_RADIUS) or (
                self._round_bottom and cell.bottom() >= height - INNER_RADIUS):
            return self._viewport_clip
        return None

    def _overlay_inset(self, cell: QRect) -> int:
        """Pixels of ``cell`` covered by the overlay scrollbar."""
        overlay = self._scrollbar_overlay
        if overlay.isHidden():
            return 0
        return max(0, cell.right() + 1 - (self.viewport().width() - overlay.width()))

    def _is_last_column(self, column: int) -> bool:
        return column == self.last_visible_column

    def scrollContentsBy(self, dx, dy):
        super().scrollContentsBy(dx, dy)
        viewport = self.viewport()
        if self._viewport_clip is not None:
            # Qt blits scrolled pixels, carrying clipped corners into the view; repaint those bands.
            if dx:
                viewport.update()
            elif dy:
                band = INNER_RADIUS + abs(dy)
                width, height = viewport.width(), viewport.height()
                if self._round_top:
                    viewport.update(0, 0, width, band)
                if self._round_bottom:
                    viewport.update(0, height - band, width, band)
        if viewport.underMouse():
            self._set_hovered_row(self.rowAt(viewport.mapFromGlobal(QCursor.pos()).y()))

    def _set_hovered_row(self, row):
        if self._hovered_row == row:
            return
        old_row, self._hovered_row = self._hovered_row, row
        viewport = self.viewport()
        width = viewport.width()
        height = viewport.height()
        if width <= 0 or height <= 0:
            return
        for r in (old_row, row):
            if r < 0 or r >= self.rowCount():
                continue
            y = self.rowViewportPosition(r)
            rh = self.rowHeight(r)
            if rh <= 0:
                continue
            top = max(0, y - 2)
            bottom = min(height, y + rh + 2)
            if bottom > top:
                viewport.update(0, top, width, bottom - top)


class _TableScrollBar(QScrollBar):
    """Overlay vertical scrollbar matching the global 10px arrowless capsule with hover expand."""

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Vertical, parent)
        self.setStyleSheet("""
            QScrollBar:vertical { background: transparent; width: 10px; margin: 2px 0; }
            QScrollBar::handle:vertical { min-height: 32px; margin: 0; }
            QScrollBar::sub-line:vertical, QScrollBar::add-line:vertical {
                width: 0; height: 0; border: 0;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
        """)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self._expand_p = 0.0
        self._expand_spring = Spring(0.0, SPRING_MICRO, on_update=self._on_expand_step, owner=self)
        self.sliderReleased.connect(self._sync_expand)
        theme.changed.connect(self.update)

    def _on_expand_step(self, value: float):
        self._expand_p = max(0.0, min(1.0, float(value)))
        self.update()

    def _sync_expand(self):
        self._expand_spring.set_target(1.0 if (self.underMouse() or self.isSliderDown()) else 0.0)

    def enterEvent(self, event):
        super().enterEvent(event)
        self._sync_expand()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._sync_expand()

    def paintEvent(self, _event):
        option = QStyleOptionSlider()
        self.initStyleOption(option)
        control = QStyle.ComplexControl.CC_ScrollBar
        sub = QStyle.SubControl
        style = self.style()
        slider = QRectF(style.subControlRect(control, option, sub.SC_ScrollBarSlider, self))
        e = self._expand_p

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        if e > 0.02:
            track_col = theme.color("control" if theme.is_dark() else "control_hover")
            track_col.setAlphaF(track_col.alphaF() * e)
            painter.setBrush(track_col)
            track_rect = QRectF(self.rect()).adjusted(1, 2, -1, -2)
            painter.drawRoundedRect(track_rect, track_rect.width() / 2.0, track_rect.width() / 2.0)
        width = 3.0 + 3.0 * e
        center_rest = slider.right() - 2.5
        center_exp = slider.center().x()
        center_x = center_rest + (center_exp - center_rest) * e
        slider = QRectF(center_x - width / 2.0, slider.top(), width, slider.height())
        thumb_col = lerp_color(theme.color("text_tertiary"), theme.color("text_secondary"), e)
        painter.setBrush(thumb_col)
        painter.drawRoundedRect(slider, slider.width() / 2.0, slider.width() / 2.0)


class _TableItemDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        table = self.parent()
        option = QStyleOptionViewItem(option)
        self.initStyleOption(option, index)
        cell = QRect(option.rect)
        viewport = table.viewport().rect()
        painter.save()
        clip = table._cell_clip(cell)
        if clip is not None:
            antialiasing = QPainter.RenderHint.Antialiasing
            was_antialiased = painter.testRenderHint(antialiasing)
            painter.setRenderHint(antialiasing)
            painter.setClipPath(clip, Qt.ClipOperation.IntersectClip)
            painter.setRenderHint(antialiasing, was_antialiased)

        # Paint the background across the whole cell, then the content beside the scrollbar.
        state = QStyle.StateFlag
        features = QStyleOptionViewItem.ViewItemFeature
        if option.state & state.State_Selected:
            background = QColor(theme.accent())
            background.setAlphaF(SELECTION_ALPHA)
            background = QBrush(background)
        elif index.row() == table._hovered_row:
            background = QBrush(theme.color("control" if theme.is_dark() else "control_hover"))
        elif option.backgroundBrush.style() != Qt.BrushStyle.NoBrush:
            background = option.backgroundBrush
        elif option.features & features.Alternate:
            background = option.palette.alternateBase()
        else:
            background = None
        if background is not None:
            painter.fillRect(cell, background)
        option.state &= ~(state.State_Selected | state.State_HasFocus | state.State_MouseOver)
        option.features &= ~features.Alternate
        option.backgroundBrush = QBrush()
        tabular = table._tabular_columns
        if tabular and index.column() in tabular and hasattr(QFont, "Tag") and hasattr(option.font, "setFeature"):
            tnum_font = QFont(option.font)
            tnum_font.setFeature(QFont.Tag("tnum"), 1)
            option.font = tnum_font
            option.fontMetrics = QFontMetrics(tnum_font)
        option.rect = cell.adjusted(0, 0, -table._overlay_inset(cell), 0)
        option.widget.style().drawControl(
            QStyle.ControlElement.CE_ItemViewItem, option, painter, option.widget
        )

        # Inner dividers only: none right of the last column or along the frame.
        painter.setPen(theme.color("border"))
        if not table._is_last_column(index.column()) and cell.right() < viewport.right():
            painter.drawLine(cell.topRight(), cell.bottomRight())
        if cell.bottom() < viewport.bottom():
            painter.drawLine(cell.bottomLeft(), cell.bottomRight())
        painter.restore()


class _TableHeader(QHeaderView):
    """Header with a rounded top surface and no dividers between sections."""

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        # Sections keep Qt's painting (text, icons, sort indicator) over a surface drawn below.
        self.setStyleSheet(
            "QHeaderView { background: transparent; border: 0; border-radius: 0; }"
            "QHeaderView::section { background: transparent; border: 0; }"
        )
        self.viewport().setAutoFillBackground(False)
        self._bg_path_cache = (None, None)

    def paintEvent(self, event):
        rect = self.viewport().rect()
        table = self.parentWidget()
        round_left = table is None or not table.verticalHeader().isVisibleTo(table)
        key = (rect.width(), rect.height(), round_left)
        if self._bg_path_cache[0] != key:
            self._bg_path_cache = (key, _rounded_path(QRectF(rect), round_left, True, False, False))
        path = self._bg_path_cache[1]
        # Paint the rounded surface in viewport coordinates, independently of section widths.
        with QPainter(self.viewport()) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.fillPath(path, theme.color("surface_alt"))
            # A 1px line on integer coordinates must not be antialiased, or it blurs over two rows.
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            painter.setPen(theme.color("border"))
            painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        super().paintEvent(event)


def style_item_view(view: QAbstractItemView) -> None:
    """Apply rounded kit header and smooth scroll-per-pixel defaults to a QTableView/QTableWidget."""
    if hasattr(view, "setShowGrid"):
        view.setShowGrid(False)
    view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    if hasattr(view, "setHorizontalHeader") and not isinstance(view.horizontalHeader(), _TableHeader):
        old = view.horizontalHeader()
        col_count = old.count()
        default_align = old.defaultAlignment()
        highlight_sections = old.highlightSections()
        stretch_last = old.stretchLastSection()
        default_size = old.defaultSectionSize()
        min_size = old.minimumSectionSize()
        max_size = old.maximumSectionSize()
        cascading = old.cascadingSectionResizes()
        clickable = old.sectionsClickable()
        movable = old.sectionsMovable()
        sort_shown = old.isSortIndicatorShown()
        section_states = [
            (col, old.sectionResizeMode(col), old.sectionSize(col), old.isSectionHidden(col))
            for col in range(col_count)
        ]
        header = _TableHeader(view)
        header.setDefaultAlignment(default_align)
        header.setHighlightSections(highlight_sections)
        header.setStretchLastSection(stretch_last)
        header.setDefaultSectionSize(default_size)
        header.setMinimumSectionSize(min_size)
        header.setMaximumSectionSize(max_size)
        header.setCascadingSectionResizes(cascading)
        header.setSectionsClickable(clickable)
        header.setSectionsMovable(movable)
        header.setSortIndicatorShown(sort_shown)
        view.setHorizontalHeader(header)
        for col, mode, size, hidden in section_states:
            header.setSectionResizeMode(col, mode)
            if mode in (QHeaderView.ResizeMode.Interactive, QHeaderView.ResizeMode.Fixed) and size > 0:
                header.resizeSection(col, size)
            if hidden:
                header.setSectionHidden(col, True)
    install_scroll_edge(view)
