from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLayout


class FlowLayout(QLayout):
    """Wraps widgets left to right, with an optional cap on the preferred width."""

    def __init__(
        self,
        parent=None,
        spacing: int = 8,
        preferred_width: int = None,
        alignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft,
        h_spacing: int | None = None,
        v_spacing: int | None = None,
    ):
        super().__init__(parent)
        self._items = []
        self._spacing = spacing
        self._preferred_width = preferred_width
        self._alignment = alignment
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def spacing(self) -> int:
        return self._spacing

    def horizontal_spacing(self) -> int:
        return self._spacing if self._h_spacing is None else self._h_spacing

    def vertical_spacing(self) -> int:
        return self._spacing if self._v_spacing is None else self._v_spacing

    def setSpacing(self, spacing: int) -> None:
        self._spacing = spacing
        self._h_spacing = None
        self._v_spacing = None
        self.invalidate()

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._arrange(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._arrange(rect, apply=True)

    def sizeHint(self) -> QSize:
        minimum = self.minimumSize()
        if self._preferred_width is None:
            return minimum

        widths = [item.sizeHint().width() for item in self._items if not item.isEmpty()]
        margins = self.contentsMargins()
        single_row_width = sum(widths) + max(0, len(widths) - 1) * self.horizontal_spacing()
        single_row_width += margins.left() + margins.right()
        width = max(minimum.width(), min(single_row_width, self._preferred_width))
        return QSize(width, self.heightForWidth(width))

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            if not item.isEmpty():
                size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        return size + QSize(margins.left() + margins.right(), margins.top() + margins.bottom())

    def _arrange(self, rect: QRect, apply: bool) -> int:
        margins = self.contentsMargins()
        area = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        h_gap = self.horizontal_spacing()
        v_gap = self.vertical_spacing()
        max_w = area.width()

        rows = []
        row = []
        row_w = 0
        row_h = 0
        for item in self._items:
            # Layout activation can precede the widget's show event.
            if item.isEmpty():
                continue
            hint = item.sizeHint()
            next_w = hint.width() if not row else row_w + h_gap + hint.width()
            if row and next_w > max_w:
                rows.append((row, row_w, row_h))
                row = [(item, hint)]
                row_w = hint.width()
                row_h = hint.height()
            else:
                row.append((item, hint))
                row_w = next_w
                row_h = max(row_h, hint.height())
        if row:
            rows.append((row, row_w, row_h))

        align = Qt.AlignmentFlag(self._alignment)
        h_align = align & Qt.AlignmentFlag.AlignHorizontal_Mask
        v_align = align & Qt.AlignmentFlag.AlignVertical_Mask

        y = area.y()
        for idx, (row_items, rw, rh) in enumerate(rows):
            if apply:
                if h_align == Qt.AlignmentFlag.AlignHCenter:
                    x = area.x() + (area.width() - rw) // 2
                elif h_align == Qt.AlignmentFlag.AlignRight:
                    x = area.x() + (area.width() - rw)
                else:
                    x = area.x()
                for item, hint in row_items:
                    if v_align == Qt.AlignmentFlag.AlignVCenter:
                        iy = y + (rh - hint.height()) // 2
                    elif v_align == Qt.AlignmentFlag.AlignBottom:
                        iy = y + (rh - hint.height())
                    else:
                        iy = y
                    item.setGeometry(QRect(QPoint(x, iy), hint))
                    x += hint.width() + h_gap
            y += rh
            if idx < len(rows) - 1:
                y += v_gap
        return y - rect.y() + margins.bottom()
