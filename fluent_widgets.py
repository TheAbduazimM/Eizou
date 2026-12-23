"""Fluidly animated Windows 11 Fluent Design widgets for PySide6."""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Property,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from assets import CHEVRON_DOWN_SVG, svg_to_pixmap


class FluentLineEdit(QLineEdit):
    """Windows 11 Fluent TextBox with center-expanding accent focus bar and paste signal."""

    pasted = Signal(str)

    def __init__(self, accent_color: str = "#B44CFF", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = QColor(accent_color)
        self._focus_progress = 0.0
        self.setFixedHeight(40)
        self.setTextMargins(8, 0, 8, 0)

        self._focus_anim = QPropertyAnimation(self, b"focusProgress", self)
        self._focus_anim.setDuration(220)
        self._focus_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.setStyleSheet(
            """
            FluentLineEdit {
                background-color: rgba(255, 255, 255, 0.035);
                border: 1px solid rgba(255, 255, 255, 0.28);
                border-radius: 6px;
                color: #F3F3F3;
                font-size: 14px;
                selection-background-color: %s;
                selection-color: #FFFFFF;
            }
            FluentLineEdit:hover {
                background-color: rgba(255, 255, 255, 0.055);
                border: 1px solid rgba(255, 255, 255, 0.40);
            }
            FluentLineEdit:focus {
                background-color: rgba(0, 0, 0, 0.28);
                border: 1px solid rgba(255, 255, 255, 0.34);
            }
            FluentLineEdit:disabled {
                color: rgba(255, 255, 255, 0.40);
                border: 1px solid rgba(255, 255, 255, 0.14);
            }
            """
            % accent_color
        )

    def _get_focus_progress(self) -> float:
        return self._focus_progress

    def _set_focus_progress(self, value: float) -> None:
        self._focus_progress = value
        self.update()

    focusProgress = Property(float, _get_focus_progress, _set_focus_progress)

    def focusInEvent(self, event: Any) -> None:
        super().focusInEvent(event)
        self._focus_anim.stop()
        self._focus_anim.setStartValue(self._focus_progress)
        self._focus_anim.setEndValue(1.0)
        self._focus_anim.start()

    def focusOutEvent(self, event: Any) -> None:
        super().focusOutEvent(event)
        self._focus_anim.stop()
        self._focus_anim.setStartValue(self._focus_progress)
        self._focus_anim.setEndValue(0.0)
        self._focus_anim.start()

    def keyPressEvent(self, event: Any) -> None:
        is_paste = event.matches(QKeySequence.StandardKey.Paste)
        super().keyPressEvent(event)
        if is_paste:
            self.pasted.emit(self.text())

    def contextMenuEvent(self, event: Any) -> None:
        before = self.text()
        super().contextMenuEvent(event)
        if self.text() != before:
            self.pasted.emit(self.text())

    def paintEvent(self, event: Any) -> None:
        super().paintEvent(event)
        if self._focus_progress > 0.01:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)

            full_w = max(0.0, self.width() - 8.0)
            bar_w = full_w * self._focus_progress
            x = (self.width() - bar_w) / 2.0

            grad = QLinearGradient(x, 0, x + bar_w, 0)
            c1 = self._accent.lighter(115)
            c2 = self._accent
            grad.setColorAt(0.0, c2)
            grad.setColorAt(0.5, c1)
            grad.setColorAt(1.0, c2)
            painter.setBrush(grad)
            painter.drawRoundedRect(QRectF(x, self.height() - 2.4, bar_w, 2.4), 1.2, 1.2)
            painter.end()


class FluentRadioButton(QAbstractButton):
    """Spring-animated Windows 11 Fluent RadioButton."""

    def __init__(
        self,
        text: str = "",
        accent_color: str = "#B44CFF",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setText(text)
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._accent = QColor(accent_color)
        self._hovered = False
        self._check_progress = 0.0
        self._dot_scale = 0.0
        self.setFixedHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self._check_anim = QPropertyAnimation(self, b"checkProgress", self)
        self._check_anim.setDuration(240)
        self._check_anim.setEasingCurve(QEasingCurve.Type.OutBack)

        self._hover_anim = QPropertyAnimation(self, b"dotScale", self)
        self._hover_anim.setDuration(140)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.toggled.connect(self._on_toggled)

    def _get_check_progress(self) -> float:
        return self._check_progress

    def _set_check_progress(self, value: float) -> None:
        self._check_progress = value
        self.update()

    checkProgress = Property(float, _get_check_progress, _set_check_progress)

    def _get_dot_scale(self) -> float:
        return self._dot_scale

    def _set_dot_scale(self, value: float) -> None:
        self._dot_scale = value
        self.update()

    dotScale = Property(float, _get_dot_scale, _set_dot_scale)

    def _on_toggled(self, checked: bool) -> None:
        self._check_anim.stop()
        self._check_anim.setStartValue(self._check_progress)
        self._check_anim.setEndValue(1.0 if checked else 0.0)
        self._check_anim.start()

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self.font())
        return QSize(22 + 10 + fm.horizontalAdvance(self.text()) + 6, 28)

    def enterEvent(self, event: Any) -> None:
        self._hovered = True
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._dot_scale)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hovered = False
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._dot_scale)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        super().leaveEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        cy = self.height() / 2.0
        cx = 11.0
        radius = 10.0

        painter.setOpacity(1.0 if self.isEnabled() else 0.4)

        p = max(0.0, min(1.18, self._check_progress))
        clamped = min(1.0, p)

        # Base unchecked ring
        bg = QColor(255, 255, 255, int(18 * self._dot_scale)) if not self.isChecked() else QColor(0, 0, 0, 0)
        border = QColor("#C6C6C6") if self._hovered else QColor("#9A9A9A")
        painter.setBrush(bg)
        painter.setPen(QPen(border, 1.3))
        painter.drawEllipse(QPointF(cx, cy), radius - 0.65, radius - 0.65)

        # Animated accent fill + playful bouncy white dot
        if clamped > 0.01:
            fill = QColor(self._accent.lighter(112) if self._hovered else self._accent)
            fill.setAlphaF(clamped)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawEllipse(QPointF(cx, cy), radius * (0.72 + 0.28 * clamped), radius * (0.72 + 0.28 * clamped))

            target_dot = 3.4 if self.isDown() else (4.0 + 0.75 * self._dot_scale)
            inner_r = max(0.0, target_dot * p)
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawEllipse(QPointF(cx, cy), inner_r, inner_r)

        painter.setPen(QColor("#F2F2F2"))
        text_rect = QRectF(29, 0, self.width() - 29, self.height())
        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            self.text(),
        )
        painter.end()


class FluentCheckBox(QAbstractButton):
    """Spring-animated Windows 11 Fluent CheckBox with animated stroke checkmark."""

    def __init__(
        self,
        text: str = "",
        accent_color: str = "#B44CFF",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setText(text)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._accent = QColor(accent_color)
        self._hovered = False
        self._progress = 0.0
        self.setFixedHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self._anim = QPropertyAnimation(self, b"checkProgress", self)
        self._anim.setDuration(230)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._on_toggled)

    def _get_progress(self) -> float:
        return self._progress

    def _set_progress(self, value: float) -> None:
        self._progress = value
        self.update()

    checkProgress = Property(float, _get_progress, _set_progress)

    def _on_toggled(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._progress)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self.font())
        return QSize(20 + 11 + fm.horizontalAdvance(self.text()) + 6, 28)

    def enterEvent(self, event: Any) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(1.0 if self.isEnabled() else 0.42)

        box_size = 19.0
        bx = 1.0
        by = (self.height() - box_size) / 2.0
        box_rect = QRectF(bx, by, box_size, box_size)

        p = max(0.0, min(1.0, self._progress))

        # Unchecked outline
        bg = QColor(255, 255, 255, 16) if self._hovered else QColor(0, 0, 0, 28)
        border = QColor("#C6C6C6") if self._hovered else QColor("#9A9A9A")
        painter.setBrush(bg)
        painter.setPen(QPen(border, 1.25))
        painter.drawRoundedRect(box_rect, 4.5, 4.5)

        if p > 0.01:
            fill = QColor(self._accent.lighter(112) if self._hovered else self._accent)
            fill.setAlphaF(p)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(box_rect, 4.5, 4.5)

            # Animated progressive checkmark stroke
            pen = QPen(
                QColor("#FFFFFF"),
                2.0,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
            painter.setPen(pen)
            p1 = QPointF(bx + 4.5, by + 9.8)
            p2 = QPointF(bx + 8.0, by + 13.3)
            p3 = QPointF(bx + 14.6, by + 6.2)

            path = QPainterPath()
            path.moveTo(p1)
            if p <= 0.45:
                t = p / 0.45
                path.lineTo(QPointF(p1.x() + (p2.x() - p1.x()) * t, p1.y() + (p2.y() - p1.y()) * t))
            else:
                path.lineTo(p2)
                t = (p - 0.45) / 0.55
                path.lineTo(QPointF(p2.x() + (p3.x() - p2.x()) * t, p2.y() + (p3.y() - p2.y()) * t))
            painter.drawPath(path)

        painter.setPen(QColor("#F2F2F2"))
        text_rect = QRectF(30, 0, self.width() - 30, self.height())
        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            self.text(),
        )
        painter.end()


class _RotatingChevron(QWidget):
    """Smoothly rotating Fluent chevron indicator."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._angle = 0.0
        self._pixmap = svg_to_pixmap(CHEVRON_DOWN_SVG, 15, "#D0D0D0")
        self.setFixedSize(16, 16)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._anim = QPropertyAnimation(self, b"angle", self)
        self._anim.setDuration(190)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _get_angle(self) -> float:
        return self._angle

    def _set_angle(self, value: float) -> None:
        self._angle = value
        self.update()

    angle = Property(float, _get_angle, _set_angle)

    def set_opened(self, opened: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._angle)
        self._anim.setEndValue(180.0 if opened else 0.0)
        self._anim.start()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.translate(self.width() / 2.0, self.height() / 2.0)
        painter.rotate(self._angle)
        painter.drawPixmap(QPointF(-7.5, -7.5), self._pixmap)
        painter.end()


class _ComboPopupItem(QPushButton):
    """Single item inside FluentComboBox dropdown with Win11 left accent pill."""

    def __init__(
        self,
        text: str,
        selected: bool,
        accent_color: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(text, parent)
        self._selected = selected
        self._accent = QColor(accent_color)
        self._hovered = False
        self.setFixedHeight(36)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def enterEvent(self, event: Any) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(4, 2, self.width() - 8, self.height() - 4)
        if self._selected and self._hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 28))
            painter.drawRoundedRect(rect, 5.5, 5.5)
        elif self._selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 19))
            painter.drawRoundedRect(rect, 5.5, 5.5)
        elif self._hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 16))
            painter.drawRoundedRect(rect, 5.5, 5.5)

        if self._selected:
            pill_h = 16.0
            pill_y = (self.height() - pill_h) / 2.0
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._accent)
            painter.drawRoundedRect(QRectF(7.0, pill_y, 3.2, pill_h), 1.6, 1.6)

        painter.setPen(QColor("#F3F3F3"))
        text_rect = QRectF(17, 0, self.width() - 26, self.height())
        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            self.text(),
        )
        painter.end()


class _ComboPopup(QWidget):
    """Floating Win11 Fluent dropdown card with smooth slide + fade open animation."""

    item_chosen = Signal(int)
    closed = Signal()

    def __init__(
        self,
        items: list[str],
        selected_index: int,
        accent_color: str,
        width: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            parent,
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 4, 6, 10)

        card = QFrame(self)
        card.setObjectName("comboPopupCard")
        card.setStyleSheet(
            """
            #comboPopupCard {
                background-color: #2C2C2C;
                border: 1px solid rgba(255, 255, 255, 0.13);
                border-radius: 9px;
            }
            """
        )

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 7)
        shadow.setColor(QColor(0, 0, 0, 150))
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(2, 4, 2, 4)
        card_layout.setSpacing(2)

        for idx, label in enumerate(items):
            btn = _ComboPopupItem(label, idx == selected_index, accent_color, card)
            btn.clicked.connect(lambda _checked=False, i=idx: self._select(i))
            card_layout.addWidget(btn)

        outer.addWidget(card)
        self.setFixedWidth(width + 12)
        self.adjustSize()

        self._open_anim_group: QParallelAnimationGroup | None = None

    def show_animated(self, target_pos: QPoint) -> None:
        start_pos = QPoint(target_pos.x(), target_pos.y() - 10)
        self.move(start_pos)
        self.setWindowOpacity(0.0)
        self.show()

        pos_anim = QPropertyAnimation(self, b"pos", self)
        pos_anim.setDuration(175)
        pos_anim.setStartValue(start_pos)
        pos_anim.setEndValue(target_pos)
        pos_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        op_anim = QPropertyAnimation(self, b"windowOpacity", self)
        op_anim.setDuration(150)
        op_anim.setStartValue(0.0)
        op_anim.setEndValue(1.0)
        op_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        group = QParallelAnimationGroup(self)
        group.addAnimation(pos_anim)
        group.addAnimation(op_anim)
        self._open_anim_group = group
        group.start()

    def _select(self, index: int) -> None:
        self.item_chosen.emit(index)
        self.close()

    def closeEvent(self, event: Any) -> None:
        self.closed.emit()
        super().closeEvent(event)


class FluentComboBox(QWidget):
    """Windows 11 Fluent ComboBox with animated rotating chevron & slide-in flyout."""

    currentIndexChanged = Signal(int)

    def __init__(self, accent_color: str = "#B44CFF", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = accent_color
        self._items: list[tuple[str, Any]] = []
        self._current_index: int = -1
        self._popup: _ComboPopup | None = None
        self._is_open = False

        self.setFixedHeight(38)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._btn = QPushButton(self)
        self._btn.setFixedHeight(38)
        self._btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn.clicked.connect(self._toggle_popup)
        self._btn.setStyleSheet(
            """
            QPushButton {
                background-color: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.09);
                border-bottom: 1px solid rgba(255, 255, 255, 0.14);
                border-radius: 6px;
                text-align: left;
                padding: 0px 12px;
                color: #F2F2F2;
                font-size: 13.5px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.095);
            }
            QPushButton:pressed {
                background-color: rgba(255, 255, 255, 0.04);
            }
            QPushButton:disabled {
                color: rgba(255, 255, 255, 0.40);
                background-color: rgba(255, 255, 255, 0.03);
            }
            """
        )

        btn_layout = QHBoxLayout(self._btn)
        btn_layout.setContentsMargins(12, 0, 10, 0)
        btn_layout.setSpacing(6)

        self._label = QLabel("", self._btn)
        self._label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._label.setStyleSheet("color: #F2F2F2; font-size: 13.5px; background: transparent;")

        self._chevron = _RotatingChevron(self._btn)

        btn_layout.addWidget(self._label, 1)
        btn_layout.addWidget(self._chevron, 0)

        layout.addWidget(self._btn)

    def clear(self) -> None:
        self._items.clear()
        self._current_index = -1
        self._label.setText("")

    def addItem(self, text: str, data: Any = None) -> None:
        self._items.append((text, data))
        if self._current_index == -1:
            self._current_index = 0
            self._label.setText(text)

    def count(self) -> int:
        return len(self._items)

    def currentIndex(self) -> int:
        return self._current_index

    def currentData(self) -> Any:
        if 0 <= self._current_index < len(self._items):
            return self._items[self._current_index][1]
        return None

    def currentText(self) -> str:
        if 0 <= self._current_index < len(self._items):
            return self._items[self._current_index][0]
        return ""

    def findData(self, data: Any) -> int:
        for i, (_, item_data) in enumerate(self._items):
            if item_data == data:
                return i
        return -1

    def setCurrentIndex(self, index: int, emit_signal: bool = True) -> None:
        if 0 <= index < len(self._items):
            changed = index != self._current_index
            self._current_index = index
            self._label.setText(self._items[index][0])
            if changed and emit_signal:
                self.currentIndexChanged.emit(index)

    def setEnabled(self, enabled: bool) -> None:
        super().setEnabled(enabled)
        self._btn.setEnabled(enabled)

    def _toggle_popup(self) -> None:
        if not self._items:
            return
        if self._is_open and self._popup is not None:
            self._popup.close()
            return

        labels = [text for text, _ in self._items]
        self._popup = _ComboPopup(
            labels,
            self._current_index,
            self._accent,
            self.width(),
            self,
        )
        self._popup.item_chosen.connect(self._on_item_chosen)
        self._popup.closed.connect(self._on_popup_closed)

        pos = self.mapToGlobal(QPoint(-6, self.height() + 2))
        self._is_open = True
        self._chevron.set_opened(True)
        self._popup.show_animated(pos)

    def _on_item_chosen(self, index: int) -> None:
        self.setCurrentIndex(index, emit_signal=True)

    def _on_popup_closed(self) -> None:
        self._is_open = False
        self._chevron.set_opened(False)
        self._popup = None


class FluentActionButton(QPushButton):
    """Playful primary action button with smooth glow, hover sheen, and ready-state shimmer."""

    def __init__(self, accent_color: str = "#B44CFF", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = QColor(accent_color)
        self._hovered = False
        self._pressed = False
        self._ready = False
        self._cancelling = False
        self._hover_t = 0.0
        self._shimmer_x = -0.4

        self.setFixedHeight(48)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._hover_anim = QPropertyAnimation(self, b"hoverT", self)
        self._hover_anim.setDuration(180)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._shimmer_timer = QTimer(self)
        self._shimmer_timer.setInterval(16)
        self._shimmer_timer.timeout.connect(self._tick_shimmer)

    def _get_hover_t(self) -> float:
        return self._hover_t

    def _set_hover_t(self, val: float) -> None:
        self._hover_t = val
        self.update()

    hoverT = Property(float, _get_hover_t, _set_hover_t)

    def set_ready(self, ready: bool) -> None:
        if self._ready == ready:
            return
        self._ready = ready
        if ready and not self._cancelling:
            self._shimmer_x = -0.35
            self._shimmer_timer.start()
        else:
            self._shimmer_timer.stop()
        self.update()

    def set_cancelling(self, cancelling: bool) -> None:
        self._cancelling = cancelling
        if cancelling:
            self._shimmer_timer.stop()
        elif self._ready:
            self._shimmer_x = -0.35
            self._shimmer_timer.start()
        self.update()

    def _tick_shimmer(self) -> None:
        self._shimmer_x += 0.014
        if self._shimmer_x > 2.6:
            self._shimmer_x = -0.4
        self.update()

    def enterEvent(self, event: Any) -> None:
        self._hovered = True
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hovered = False
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        super().leaveEvent(event)

    def mousePressEvent(self, event: Any) -> None:
        self._pressed = True
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: Any) -> None:
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        inset = 1.2 if self._pressed else 0.0
        rect = QRectF(inset, inset, self.width() - inset * 2, self.height() - inset * 2)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 7.0, 7.0)
        painter.setClipPath(clip)

        if self._cancelling:
            base = QColor(215, 58, 73, int(62 + 28 * self._hover_t))
            border = QColor(255, 115, 128, 110)
            painter.setBrush(base)
            painter.setPen(QPen(border, 1.0))
            painter.drawRoundedRect(rect, 7.0, 7.0)
        elif self._ready:
            # Vibrant playful Fluent accent gradient when a video is ready to download
            grad = QLinearGradient(0, 0, self.width(), self.height())
            c_left = self._accent.darker(108 if not self._hovered else 98)
            c_right = QColor(self._accent)
            h, s, l, _ = c_right.getHslF()
            c_right.setHslF((h + 0.055) % 1.0, min(1.0, s * 1.05), min(0.72, l + 0.05 * self._hover_t))
            grad.setColorAt(0.0, c_left)
            grad.setColorAt(1.0, c_right)
            painter.setBrush(grad)
            painter.setPen(QPen(QColor(255, 255, 255, 55), 1.0))
            painter.drawRoundedRect(rect, 7.0, 7.0)

            # Travelling glossy shimmer band
            if -0.4 <= self._shimmer_x <= 1.4:
                sx = self._shimmer_x * self.width()
                shimmer = QLinearGradient(sx - 70, 0, sx + 70, 30)
                shimmer.setColorAt(0.0, QColor(255, 255, 255, 0))
                shimmer.setColorAt(0.5, QColor(255, 255, 255, 42))
                shimmer.setColorAt(1.0, QColor(255, 255, 255, 0))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(shimmer)
                painter.drawRect(rect)
        else:
            alpha = int(16 + 13 * self._hover_t)
            if self._pressed:
                alpha = 11
            painter.setBrush(QColor(255, 255, 255, alpha))
            painter.setPen(QPen(QColor(255, 255, 255, int(24 + 18 * self._hover_t)), 1.0))
            painter.drawRoundedRect(rect, 7.0, 7.0)

        painter.setClipping(False)
        font = QFont(self.font())
        font.setPointSize(10)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(QColor("#FFFFFF") if self.isEnabled() else QColor(255, 255, 255, 110))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())
        painter.end()


class FluentProgressBar(QWidget):
    """Smoothly interpolated 5px Windows 11 ProgressBar with luminous travelling sheen."""

    def __init__(self, accent_color: str = "#B44CFF", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = QColor(accent_color)
        self._value = 0.0
        self._display_value = 0.0
        self._indeterminate = False
        self._success_mode = False
        self._phase = 0.0
        self.setFixedHeight(7)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def setValue(self, value: float) -> None:
        self._indeterminate = False
        self._success_mode = False
        self._value = max(0.0, min(100.0, float(value)))
        if not self._timer.isActive():
            self._timer.start()

    def setSuccess(self) -> None:
        self._indeterminate = False
        self._success_mode = True
        self._value = 100.0
        self._display_value = 100.0
        self._timer.stop()
        self.update()

    def setIndeterminate(self, active: bool) -> None:
        self._indeterminate = active
        self._success_mode = False
        if active:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.022) % 1.6
        if not self._indeterminate:
            diff = self._value - self._display_value
            if abs(diff) < 0.15:
                self._display_value = self._value
            else:
                self._display_value += diff * 0.22
        self.update()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)

        bar_h = 5.0
        y = (self.height() - bar_h) / 2.0
        w = float(self.width())

        painter.setBrush(QColor(255, 255, 255, 34))
        painter.drawRoundedRect(QRectF(0, y, w, bar_h), 2.5, 2.5)

        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, y, w, bar_h), 2.5, 2.5)
        painter.setClipPath(clip)

        base_color = QColor("#4ADE80") if self._success_mode else self._accent

        if self._indeterminate:
            seg_w = w * 0.36
            x = (self._phase - 0.36) * w
            grad = QLinearGradient(x, 0, x + seg_w, 0)
            c_edge = QColor(base_color)
            c_edge.setAlpha(40)
            grad.setColorAt(0.0, c_edge)
            grad.setColorAt(0.5, base_color.lighter(115))
            grad.setColorAt(1.0, c_edge)
            painter.setBrush(grad)
            painter.drawRoundedRect(QRectF(x, y, seg_w, bar_h), 2.5, 2.5)
        else:
            fill_w = w * (self._display_value / 100.0)
            if fill_w > 0:
                fill_rect = QRectF(0, y, max(fill_w, 5.0), bar_h)
                painter.setBrush(base_color)
                painter.drawRoundedRect(fill_rect, 2.5, 2.5)

                if not self._success_mode and fill_w > 24:
                    sx = (self._phase / 1.6) * fill_w
                    sheen = QLinearGradient(sx - 35, 0, sx + 35, 0)
                    sheen.setColorAt(0.0, QColor(255, 255, 255, 0))
                    sheen.setColorAt(0.5, QColor(255, 255, 255, 115))
                    sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
                    painter.setBrush(sheen)
                    painter.drawRoundedRect(fill_rect, 2.5, 2.5)

        painter.end()


class _ShimmerSkeleton(QWidget):
    """Playful animated Fluent loading shimmer for the video preview card."""

    def __init__(self, accent_color: str = "#B44CFF", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = QColor(accent_color)
        self._phase = -0.5
        self.setFixedHeight(86)
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def start(self) -> None:
        self._phase = -0.5
        if not self._timer.isActive():
            self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def _tick(self) -> None:
        self._phase += 0.025
        if self._phase > 1.7:
            self._phase = -0.5
        self.update()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)

        w = float(self.width())
        gx = self._phase * w
        grad = QLinearGradient(gx - 90, 0, gx + 90, 20)
        base = QColor(255, 255, 255, 18)
        glow = QColor(self._accent)
        glow.setAlpha(46)
        hi = QColor(255, 255, 255, 42)
        grad.setColorAt(0.0, base)
        grad.setColorAt(0.45, glow)
        grad.setColorAt(0.55, hi)
        grad.setColorAt(1.0, base)

        painter.setBrush(grad)
        # 16:9 Thumbnail skeleton
        painter.drawRoundedRect(QRectF(0, 7, 128, 72), 7.0, 7.0)
        # Title lines skeletons
        tx = 142.0
        tw = max(80.0, w - tx - 8.0)
        painter.drawRoundedRect(QRectF(tx, 12, tw * 0.92, 13), 4.0, 4.0)
        painter.drawRoundedRect(QRectF(tx, 31, tw * 0.64, 13), 4.0, 4.0)
        # Channel + metadata pill skeletons
        painter.drawRoundedRect(QRectF(tx, 54, 96, 10), 4.0, 4.0)
        painter.drawRoundedRect(QRectF(tx, 69, 46, 12), 6.0, 6.0)
        painter.drawRoundedRect(QRectF(tx + 54, 69, 60, 12), 6.0, 6.0)
        painter.end()


class _RoundedThumbLabel(QWidget):
    """16:9 video thumbnail with rounded corners, subtle shine, and duration badge."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self._duration: str = ""
        self.setFixedSize(128, 72)

    def set_thumbnail(self, pixmap: QPixmap | None, duration: str = "") -> None:
        self._pixmap = pixmap
        self._duration = duration
        self.update()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        rect = QRectF(0, 0, self.width(), self.height())
        clip = QPainterPath()
        clip.addRoundedRect(rect, 7.0, 7.0)
        painter.setClipPath(clip)

        if self._pixmap and not self._pixmap.isNull():
            scaled = self._pixmap.scaled(
                self.size() * 2,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            sx = (scaled.width() - self.width() * 2) // 2
            sy = (scaled.height() - self.height() * 2) // 2
            cropped = scaled.copy(sx, sy, self.width() * 2, self.height() * 2)
            cropped.setDevicePixelRatio(2.0)
            painter.drawPixmap(0, 0, cropped)
        else:
            painter.fillRect(rect, QColor("#2A2A2A"))

        # Subtle top glossy highlight border
        painter.setPen(QPen(QColor(255, 255, 255, 34), 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 7.0, 7.0)

        # Duration badge pill in bottom-right corner
        if self._duration:
            font = QFont(self.font())
            font.setPointSize(8)
            font.setWeight(QFont.Weight.DemiBold)
            painter.setFont(font)
            fm = QFontMetrics(font)
            tw = fm.horizontalAdvance(self._duration)
            bw = tw + 10
            bh = 17
            bx = self.width() - bw - 5
            by = self.height() - bh - 5
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, 195))
            painter.drawRoundedRect(QRectF(bx, by, bw, bh), 4.0, 4.0)
            painter.setPen(QColor("#FFFFFF"))
            painter.drawText(QRectF(bx, by, bw, bh), Qt.AlignmentFlag.AlignCenter, self._duration)

        painter.end()


class VideoPreviewCard(QFrame):
    """Expandable, animated video preview card with shimmer skeleton and rich metadata."""

    dismissed = Signal()

    def __init__(self, accent_color: str = "#B44CFF", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = accent_color
        self._target_height = 110
        self.setObjectName("videoPreviewCard")
        self.setMaximumHeight(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._height_anim = QPropertyAnimation(self, b"maximumHeight", self)
        self._height_anim.setDuration(290)
        self._height_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._height_anim.finished.connect(self._on_anim_finished)
        self._collapsing = False
        self._content_fade_anim: QPropertyAnimation | None = None

        ac = QColor(accent_color)
        ar, ag, ab = ac.red(), ac.green(), ac.blue()
        self.setStyleSheet(
            f"""
            #videoPreviewCard {{
                background-color: rgba(255, 255, 255, 0.045);
                border: 1px solid rgba(255, 255, 255, 0.11);
                border-radius: 10px;
            }}
            #previewTitle {{
                color: #FFFFFF;
                font-size: 13px;
                font-weight: 600;
            }}
            #previewChannel {{
                color: #AFAFAF;
                font-size: 12px;
            }}
            #previewBadge {{
                background-color: rgba(255, 255, 255, 0.08);
                border: 1px solid rgba(255, 255, 255, 0.10);
                border-radius: 9px;
                color: #EAEAEA;
                font-size: 11px;
                font-weight: 600;
                padding: 1px 7px;
            }}
            #previewAccentBadge {{
                background-color: rgba({ar}, {ag}, {ab}, 0.22);
                border: 1px solid rgba({ar}, {ag}, {ab}, 0.62);
                border-radius: 9px;
                color: #FFFFFF;
                font-size: 11px;
                font-weight: 600;
                padding: 1px 7px;
            }}
            #previewCloseBtn {{
                background: transparent;
                border: none;
                border-radius: 10px;
                color: #8F8F8F;
                font-size: 14px;
                font-weight: 600;
            }}
            #previewCloseBtn:hover {{
                background-color: rgba(255, 255, 255, 0.10);
                color: #FFFFFF;
            }}
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(11, 10, 10, 10)
        root.setSpacing(0)

        self._stack = QStackedWidget(self)
        self._stack.setStyleSheet("background: transparent;")
        root.addWidget(self._stack)

        # Page 0: Animated loading shimmer skeleton
        self._skeleton = _ShimmerSkeleton(accent_color, self)
        self._stack.addWidget(self._skeleton)

        # Page 1: Loaded rich preview
        content = QWidget(self)
        content.setStyleSheet("background: transparent;")
        row = QHBoxLayout(content)
        row.setContentsMargins(0, 6, 0, 6)
        row.setSpacing(12)

        self._thumb = _RoundedThumbLabel(content)
        row.addWidget(self._thumb, 0, Qt.AlignmentFlag.AlignVCenter)

        meta_col = QVBoxLayout()
        meta_col.setContentsMargins(0, 0, 0, 0)
        meta_col.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(6)

        self._title_lbl = QLabel("", content)
        self._title_lbl.setObjectName("previewTitle")
        self._title_lbl.setWordWrap(True)
        self._title_lbl.setMaximumHeight(36)
        top_row.addWidget(self._title_lbl, 1)

        self._close_btn = QPushButton("×", content)
        self._close_btn.setObjectName("previewCloseBtn")
        self._close_btn.setFixedSize(22, 22)
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_btn.clicked.connect(self._on_close_clicked)
        top_row.addWidget(self._close_btn, 0, Qt.AlignmentFlag.AlignTop)
        meta_col.addLayout(top_row)

        self._channel_lbl = QLabel("", content)
        self._channel_lbl.setObjectName("previewChannel")
        meta_col.addWidget(self._channel_lbl)

        meta_col.addStretch(1)

        badges_row = QHBoxLayout()
        badges_row.setContentsMargins(0, 0, 0, 0)
        badges_row.setSpacing(6)

        self._res_badge = QLabel("", content)
        self._res_badge.setObjectName("previewAccentBadge")
        badges_row.addWidget(self._res_badge)

        self._views_badge = QLabel("", content)
        self._views_badge.setObjectName("previewBadge")
        badges_row.addWidget(self._views_badge)

        badges_row.addStretch(1)
        meta_col.addLayout(badges_row)

        row.addLayout(meta_col, 1)
        self._content_widget = content
        self._stack.addWidget(content)
        self.hide()

    def _on_close_clicked(self) -> None:
        self.collapse()
        self.dismissed.emit()

    def _animate_height(self, target_h: int, collapsing: bool) -> None:
        self._collapsing = collapsing
        self._height_anim.stop()
        self._height_anim.setStartValue(self.maximumHeight())
        self._height_anim.setEndValue(target_h)
        self._height_anim.start()

    def _on_anim_finished(self) -> None:
        if self._collapsing:
            self._skeleton.stop()
            self.hide()

    def _pulse_content_reveal(self) -> None:
        # Use a temporary single-level opacity effect on content, then clear it
        # when done so ClearType stays crisp and page transitions never nest effects.
        effect = QGraphicsOpacityEffect(self._content_widget)
        effect.setOpacity(0.0)
        self._content_widget.setGraphicsEffect(effect)

        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(260)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(lambda: self._content_widget.setGraphicsEffect(None))
        self._content_fade_anim = anim
        anim.start()

    def show_loading(self) -> None:
        self._content_widget.setGraphicsEffect(None)
        self._stack.setCurrentIndex(0)
        self._skeleton.start()
        self.show()
        self._animate_height(self._target_height, collapsing=False)

    def show_preview(
        self,
        *,
        title: str,
        channel: str,
        duration: str,
        max_res: str,
        views: str,
        thumbnail: QPixmap | None,
    ) -> None:
        self._skeleton.stop()
        self._thumb.set_thumbnail(thumbnail, duration)

        clean_title = title.strip()
        if len(clean_title) > 66:
            clean_title = clean_title[:63].rstrip() + "..."
        self._title_lbl.setText(clean_title)
        self._title_lbl.setToolTip(title)

        self._channel_lbl.setText(channel)

        if max_res:
            self._res_badge.setText(max_res)
            self._res_badge.show()
        else:
            self._res_badge.hide()

        if views:
            self._views_badge.setText(views)
            self._views_badge.show()
        else:
            self._views_badge.hide()

        self._stack.setCurrentIndex(1)
        self.show()
        if self.maximumHeight() < self._target_height:
            self._animate_height(self._target_height, collapsing=False)
        self._pulse_content_reveal()

    def collapse(self) -> None:
        if not self.isVisible() and self.maximumHeight() == 0:
            return
        self._content_widget.setGraphicsEffect(None)
        self._animate_height(0, collapsing=True)


class AnimatedStackedWidget(QStackedWidget):
    """QStackedWidget with fluid horizontal slide + opacity transitions."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._animating = False
        self._anim_group: QParallelAnimationGroup | None = None

    def slide_to_widget(self, target: QWidget, direction: int = 1) -> None:
        """Slide smoothly to `target` (direction=1 slides left, -1 slides right)."""
        current = self.currentWidget()
        if current is None or current is target or self._animating:
            self.setCurrentWidget(target)
            return

        w = self.width()
        h = self.height()
        offset = int(w * 0.22) * (1 if direction >= 0 else -1)

        target.setGeometry(0, 0, w, h)
        target.move(offset, 0)
        target.show()
        target.raise_()

        cur_op = QGraphicsOpacityEffect(current)
        tgt_op = QGraphicsOpacityEffect(target)
        current.setGraphicsEffect(cur_op)
        target.setGraphicsEffect(tgt_op)
        cur_op.setOpacity(1.0)
        tgt_op.setOpacity(0.0)

        p_cur = QPropertyAnimation(current, b"pos", self)
        p_cur.setDuration(250)
        p_cur.setStartValue(QPoint(0, 0))
        p_cur.setEndValue(QPoint(-offset // 2, 0))
        p_cur.setEasingCurve(QEasingCurve.Type.OutCubic)

        o_cur = QPropertyAnimation(cur_op, b"opacity", self)
        o_cur.setDuration(210)
        o_cur.setStartValue(1.0)
        o_cur.setEndValue(0.0)
        o_cur.setEasingCurve(QEasingCurve.Type.OutCubic)

        p_tgt = QPropertyAnimation(target, b"pos", self)
        p_tgt.setDuration(270)
        p_tgt.setStartValue(QPoint(offset, 0))
        p_tgt.setEndValue(QPoint(0, 0))
        p_tgt.setEasingCurve(QEasingCurve.Type.OutCubic)

        o_tgt = QPropertyAnimation(tgt_op, b"opacity", self)
        o_tgt.setDuration(250)
        o_tgt.setStartValue(0.0)
        o_tgt.setEndValue(1.0)
        o_tgt.setEasingCurve(QEasingCurve.Type.OutCubic)

        group = QParallelAnimationGroup(self)
        group.addAnimation(p_cur)
        group.addAnimation(o_cur)
        group.addAnimation(p_tgt)
        group.addAnimation(o_tgt)

        def finish() -> None:
            current.setGraphicsEffect(None)
            target.setGraphicsEffect(None)
            current.move(0, 0)
            target.move(0, 0)
            self.setCurrentWidget(target)
            self._animating = False

        group.finished.connect(finish)
        self._animating = True
        self._anim_group = group
        group.start()


class AmbientHeaderBackdrop(QWidget):
    """Subtle, playful breathing Windows 11 Bloom radial glow painted behind the window."""

    def __init__(self, accent_color: str = "#B44CFF", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = QColor(accent_color)
        self._phase = 0.0
        self._intensity = 1.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_boosted(self, boosted: bool) -> None:
        self._intensity = 1.65 if boosted else 1.0
        self.update()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.03) % (math.pi * 2)
        self.update()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)

        w = float(self.width())
        cx = w * (0.5 + 0.07 * math.sin(self._phase))
        cy = 34.0 + 6.0 * math.cos(self._phase * 0.8)
        radius = max(210.0, w * 0.56)

        grad = QRadialGradient(cx, cy, radius)
        c_center = QColor(self._accent)
        c_center.setAlpha(int(min(68, (28 + 8 * math.sin(self._phase)) * self._intensity)))
        c_mid = QColor(self._accent)
        h, s, l, _ = c_mid.getHslF()
        c_mid.setHslF((h + 0.09) % 1.0, s, l)
        c_mid.setAlpha(int(min(32, 12 * self._intensity)))
        c_edge = QColor(0, 0, 0, 0)

        grad.setColorAt(0.0, c_center)
        grad.setColorAt(0.5, c_mid)
        grad.setColorAt(1.0, c_edge)

        painter.setBrush(grad)
        painter.drawRect(self.rect())
        painter.end()
