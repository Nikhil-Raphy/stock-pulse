"""A wrapping flow layout (Qt's canonical example, typed and documented).

Places child widgets horizontally and wraps to the next row when a widget would
overflow the parent's width. Used by :class:`CardGrid` to make stock cards
reflow on window resize.

Adapted from the Qt example ``widgets/layouts/flowlayout``.
"""

from __future__ import annotations

from PySide6.QtCore import QMargins, QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QLayoutItem, QSizePolicy, QStyle, QWidget

__all__ = ["FlowLayout"]


class FlowLayout(QLayout):
    """A left-to-right, top-to-bottom flow layout with wrapping."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        margin: int = 12,
        h_spacing: int = 12,
        v_spacing: int = 12,
    ) -> None:
        """Create the layout with the given outer margin and per-axis spacings."""
        super().__init__(parent)
        self._items: list[QLayoutItem] = []
        self._h_space = h_spacing
        self._v_space = v_spacing
        self.setContentsMargins(QMargins(margin, margin, margin, margin))

    # ---- QLayout overrides ---------------------------------------------------

    def addItem(self, item: QLayoutItem) -> None:
        """Append ``item`` to the end of the flow."""
        self._items.append(item)

    def count(self) -> int:
        """Return the number of laid-out items."""
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:
        """Return the item at ``index`` or ``None`` if out of range."""
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int) -> QLayoutItem | None:
        """Remove and return the item at ``index``."""
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self) -> Qt.Orientation:
        """Flow layout does not expand (wraps instead)."""
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        """Height depends on width because wrapping."""
        return True

    def heightForWidth(self, width: int) -> int:
        """Return the height needed to lay out items inside ``width``."""
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect: QRect) -> None:
        """Lay out the items inside ``rect``."""
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:
        """Return the minimum size that fits every item on one row."""
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        """Return the size that fits the largest single child plus margins."""
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        size += QSize(m.left() + m.right(), m.top() + m.bottom())
        return size

    # ---- internals -----------------------------------------------------------

    def _do_layout(self, rect: QRect, *, test_only: bool) -> int:
        m = self.contentsMargins()
        effective = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y = effective.x(), effective.y()
        line_height = 0

        for item in self._items:
            widget = item.widget()
            hs = self._horizontal_spacing(widget)
            vs = self._vertical_spacing(widget)
            next_x = x + item.sizeHint().width() + hs
            if next_x - hs > effective.right() and line_height > 0:
                x = effective.x()
                y = y + line_height + vs
                next_x = x + item.sizeHint().width() + hs
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), item.sizeHint()))
            x = next_x
            line_height = max(line_height, item.sizeHint().height())

        return y + line_height - rect.y() + m.bottom()

    def _horizontal_spacing(self, widget: QWidget | None) -> int:
        if self._h_space >= 0:
            return self._h_space
        return self._smart_spacing(widget, QStyle.PixelMetric.PM_LayoutHorizontalSpacing)

    def _vertical_spacing(self, widget: QWidget | None) -> int:
        if self._v_space >= 0:
            return self._v_space
        return self._smart_spacing(widget, QStyle.PixelMetric.PM_LayoutVerticalSpacing)

    @staticmethod
    def _smart_spacing(widget: QWidget | None, metric: QStyle.PixelMetric) -> int:
        if widget is None:
            return -1
        parent = widget.parent()
        if parent is None:
            return -1
        if isinstance(parent, QWidget):
            return int(parent.style().pixelMetric(metric, None, parent))
        return int(QSizePolicy().horizontalPolicy())
