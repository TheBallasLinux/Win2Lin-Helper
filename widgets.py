"""Переиспользуемые виджеты Win2Lin Helper.

Здесь собраны «кирпичики» интерфейса: боковое меню, строка поиска, чипы
фильтров, кнопки копирования, тосты, прогресс-кольцо и диалог подтверждения.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    pyqtProperty,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLayoutItem,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from theme import (
    COLORS,
    apply_font,
    brand_pixmap,
    icon,
    icon_pixmap,
    make_font,
)


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------

def repolish(widget: QWidget) -> None:
    """Перечитывает QSS после изменения динамического свойства."""
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


def make_label(
    text: str = "",
    *,
    size: int = 13,
    weight: QFont.Weight = QFont.Weight.Normal,
    color: str | None = None,
    object_name: str | None = None,
    wrap: bool = False,
    selectable: bool = False,
    mono: bool = False,
    spacing: float | None = None,
    parent: QWidget | None = None,
) -> QLabel:
    label = QLabel(text, parent)
    apply_font(label, size, weight, mono=mono, spacing=spacing)
    if object_name:
        label.setObjectName(object_name)
    if color:
        label.setStyleSheet(f"color: {color};")
    label.setWordWrap(wrap)
    if selectable:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setCursor(Qt.CursorShape.IBeamCursor)
    return label


def make_icon_label(
    name: str,
    color: str | None = None,
    size: int = 18,
    stroke: float = 1.8,
    parent: QWidget | None = None,
) -> QLabel:
    label = QLabel(parent)
    label.setPixmap(icon_pixmap(name, color or COLORS["secondary"], size, stroke))
    label.setFixedSize(size, size)
    label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    return label


def ignore_mouse(*widgets: QWidget) -> None:
    for widget in widgets:
        widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)


# ---------------------------------------------------------------------------
# FlowLayout — переносит чипы на новую строку при нехватке ширины
# ---------------------------------------------------------------------------

class FlowLayout(QLayout):
    def __init__(self, parent: QWidget | None = None, h_spacing: int = 8, v_spacing: int = 8):
        super().__init__(parent)
        self._items: list[QLayoutItem] = []
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item: QLayoutItem) -> None:  # noqa: N802 (Qt API)
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int) -> QLayoutItem | None:  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            widget = item.widget()
            if widget is not None and widget.isHidden():
                continue
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        margins = self.contentsMargins()
        effective = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        x = effective.x()
        y = effective.y()
        line_height = 0
        for item in self._items:
            widget = item.widget()
            if widget is not None and widget.isHidden():
                continue
            hint = item.sizeHint()
            next_x = x + hint.width() + self._h_spacing
            if next_x - self._h_spacing > effective.right() + 1 and line_height > 0:
                x = effective.x()
                y += line_height + self._v_spacing
                next_x = x + hint.width() + self._h_spacing
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_height = max(line_height, hint.height())
        return y + line_height - rect.y() + margins.bottom()


def flow_container(layout: QLayout) -> QWidget:
    """Оборачивает FlowLayout в виджет с корректным heightForWidth."""
    container = QWidget()
    container.setLayout(layout)
    policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
    policy.setHeightForWidth(True)
    container.setSizePolicy(policy)
    return container


# ---------------------------------------------------------------------------
# Мелкие визуальные элементы
# ---------------------------------------------------------------------------

class Monogram(QWidget):
    """Цветная плитка с буквами вместо логотипа программы."""

    def __init__(
        self,
        text: str,
        color: str,
        size: int = 42,
        *,
        radius: int | None = None,
        font_size: int | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._text = text
        self._color = QColor(color)
        self._radius = radius if radius is not None else max(8, int(size * 0.28))
        self._font_size = font_size if font_size is not None else max(11, int(size * 0.34))
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        rect = QRectF(0.6, 0.6, self.width() - 1.2, self.height() - 1.2)
        background = QColor(self._color)
        background.setAlpha(34)
        border = QColor(self._color)
        border.setAlpha(84)

        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        top = QColor(self._color)
        top.setAlpha(58)
        bottom = QColor(self._color)
        bottom.setAlpha(24)
        gradient.setColorAt(0.0, top)
        gradient.setColorAt(1.0, bottom)
        painter.fillPath(path, gradient)
        painter.setPen(QPen(border, 1))
        painter.drawPath(path)

        painter.setFont(make_font(self._font_size, QFont.Weight.Bold))
        painter.setPen(self._color.lighter(122))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._text)
        painter.end()


class IconTile(QWidget):
    """Цветная плитка с векторной иконкой внутри."""

    def __init__(
        self,
        icon_name: str,
        color: str,
        size: int = 34,
        *,
        radius: int | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_name = icon_name
        self._color = color
        self._radius = radius if radius is not None else max(8, int(size * 0.3))
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = QRectF(0.6, 0.6, self.width() - 1.2, self.height() - 1.2)
        color = QColor(self._color)
        background = QColor(color)
        background.setAlpha(30)
        border = QColor(color)
        border.setAlpha(76)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)
        painter.fillPath(path, background)
        painter.setPen(QPen(border, 1))
        painter.drawPath(path)

        glyph = max(12, int(self.width() * 0.54))
        pixmap = icon_pixmap(self._icon_name, self._color, glyph, 1.9)
        logical = pixmap.width() / pixmap.devicePixelRatio()
        x = (self.width() - logical) / 2
        y = (self.height() - logical) / 2
        painter.drawPixmap(QRectF(x, y, logical, logical), pixmap, QRectF(0, 0, pixmap.width(), pixmap.height()))
        painter.end()


class ClickableFrame(QFrame):
    """QFrame, реагирующий на левый клик (для карточек и строк списка)."""

    clicked = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


# ---------------------------------------------------------------------------
# Заголовок окна
# ---------------------------------------------------------------------------

class TitleBar(QFrame):
    minimize_requested = pyqtSignal()
    maximize_requested = pyqtSignal()
    close_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TitleBar")
        self.setFixedHeight(46)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 0, 0)
        layout.setSpacing(0)

        brand = QWidget()
        brand.setFixedWidth(254)
        brand_layout = QHBoxLayout(brand)
        brand_layout.setContentsMargins(0, 0, 0, 0)
        brand_layout.setSpacing(9)

        logo = QLabel()
        logo.setPixmap(brand_pixmap(27))
        logo.setFixedSize(27, 27)
        brand_layout.addWidget(logo)

        title = make_label("Win2Lin Helper", size=13, weight=QFont.Weight.Bold, object_name="AppTitle")
        brand_layout.addWidget(title)

        pill = make_label("v1.0", size=9, weight=QFont.Weight.DemiBold, object_name="VersionPill")
        pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_layout.addWidget(pill)
        brand_layout.addStretch(1)
        layout.addWidget(brand)

        hint = make_label("Переход с Windows на Linux без паники", size=11.5, object_name="TitleHint")
        layout.addWidget(hint)
        layout.addStretch(1)

        self._buttons: list[QPushButton] = []
        self.min_btn = self._window_button("minus", "Свернуть")
        self.max_btn = self._window_button("square", "Развернуть")
        self.close_btn = self._window_button("x", "Закрыть", close=True, icon_size=17)
        for btn, signal in (
            (self.min_btn, self.minimize_requested),
            (self.max_btn, self.maximize_requested),
            (self.close_btn, self.close_requested),
        ):
            btn.clicked.connect(signal.emit)
            layout.addWidget(btn)

        self._drag_offset: QPoint | None = None

    def _window_button(self, icon_name: str, tooltip: str, *, close: bool = False, icon_size: int = 16) -> QPushButton:
        button = QPushButton(self)
        button.setObjectName("WinClose" if close else "WinBtn")
        button.setFixedSize(46, 45)
        button.setIcon(icon(icon_name, "#d5dfed", icon_size, 1.9))
        button.setIconSize(QSize(icon_size, icon_size))
        button.setToolTip(tooltip)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        return button

    def set_maximized(self, maximized: bool) -> None:
        self.max_btn.setIcon(icon("restore" if maximized else "square", "#d5dfed", 16, 1.9))
        self.max_btn.setToolTip("Восстановить" if maximized else "Развернуть")

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            window = self.window()
            handle = window.windowHandle()
            if handle is not None and handle.startSystemMove():
                self._drag_offset = None
            else:
                self._drag_offset = event.globalPosition().toPoint() - window.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximize_requested.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


# ---------------------------------------------------------------------------
# Боковое меню
# ---------------------------------------------------------------------------

class NavButton(QPushButton):
    def __init__(self, key: str, text: str, icon_name: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.key = key
        self._icon_name = icon_name
        self.setObjectName("NavButton")
        self.setFixedHeight(46)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(20, 20))
        apply_font(self, 13, QFont.Weight.DemiBold)
        self.set_active(False)

    def set_active(self, active: bool) -> None:
        self.setProperty("active", active)
        color = "#9bcbff" if active else "#8492a8"
        self.setIcon(icon(self._icon_name, color, 20))
        repolish(self)


class Sidebar(QFrame):
    navigate = pyqtSignal(str)
    progress_clicked = pyqtSignal()

    NAV_ITEMS = (
        ("analogs", "Аналоги программ", "apps"),
        ("terminal", "Шпаргалка по терминалу", "terminal"),
        ("files", "Где мои файлы?", "folder"),
        ("checklist", "Быстрая настройка", "checklist"),
    )

    def __init__(self, total_steps: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(268)
        self._total_steps = max(1, total_steps)
        self.nav_buttons: dict[str, NavButton] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 22, 20, 18)
        layout.setSpacing(0)

        eyebrow = make_label("ВАШ ПЕРЕХОД", size=9, weight=QFont.Weight.Bold, object_name="SidebarEyebrow", spacing=1.5)
        layout.addWidget(eyebrow)
        layout.addSpacing(7)

        title = make_label("С чего начнём?", size=21, weight=QFont.Weight.Bold, object_name="SidebarTitle")
        layout.addWidget(title)
        layout.addSpacing(6)

        subtitle = make_label(
            "Четыре раздела, которые помогут освоиться на Linux без лишней теории.",
            size=12,
            color=COLORS["secondary"],
            object_name="SidebarSubtitle",
            wrap=True,
        )
        layout.addWidget(subtitle)
        layout.addSpacing(24)

        section = make_label("РАЗДЕЛЫ", size=9, weight=QFont.Weight.Bold, object_name="SidebarSection", spacing=1.4)
        layout.addWidget(section)
        layout.addSpacing(9)

        for key, label, icon_name in self.NAV_ITEMS:
            button = NavButton(key, label, icon_name)
            button.clicked.connect(lambda _checked=False, k=key: self.navigate.emit(k))
            layout.addWidget(button)
            layout.addSpacing(6)
            self.nav_buttons[key] = button

        layout.addStretch(1)

        # Мини-карточка прогресса
        self.progress_card = ClickableFrame()
        self.progress_card.setObjectName("SidebarProgress")
        self.progress_card.setToolTip("Открыть чек-лист быстрой настройки")
        self.progress_card.clicked.connect(self.progress_clicked.emit)
        card_layout = QVBoxLayout(self.progress_card)
        card_layout.setContentsMargins(14, 12, 14, 12)
        card_layout.setSpacing(8)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(6)
        top.addWidget(make_icon_label("check-circle", "#7db8ff", 14))
        top.addWidget(make_label("ПЕРВЫЕ ШАГИ", size=8, weight=QFont.Weight.Bold, color="#7db8ff", spacing=1.2))
        top.addStretch(1)
        card_layout.addLayout(top)

        self.progress_title = make_label("Настройка Linux", size=13, weight=QFont.Weight.DemiBold, object_name="SidebarProgressTitle")
        card_layout.addWidget(self.progress_title)

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("SidebarProgressBar")
        self.progress_bar.setRange(0, self._total_steps)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(6)
        card_layout.addWidget(self.progress_bar)
        card_layout.addSpacing(1)

        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.setSpacing(4)
        self.progress_meta = make_label("0 из 10 выполнено", size=11, object_name="SidebarProgressMeta")
        self.progress_link = make_label("Открыть →", size=11, weight=QFont.Weight.DemiBold, object_name="SidebarLink")
        bottom.addWidget(self.progress_meta)
        bottom.addStretch(1)
        bottom.addWidget(self.progress_link)
        card_layout.addLayout(bottom)

        ignore_mouse(
            self.progress_title,
            self.progress_bar,
            self.progress_meta,
            self.progress_link,
            self.progress_card.findChild(QLabel) or self.progress_title,
        )
        layout.addWidget(self.progress_card)
        layout.addSpacing(15)

        footer = QHBoxLayout()
        footer.setContentsMargins(2, 0, 0, 0)
        footer.setSpacing(7)
        dot = make_label("●", size=9, color=COLORS["success"])
        dot.setFixedWidth(10)
        footer.addWidget(dot)
        footer.addWidget(make_label("v1.0 · всё работает локально", size=10.5, object_name="SidebarFooter"))
        footer.addStretch(1)
        layout.addLayout(footer)

        self.set_progress(0)

    def set_active(self, key: str) -> None:
        for nav_key, button in self.nav_buttons.items():
            button.set_active(nav_key == key)

    def set_progress(self, done: int, total: int | None = None) -> None:
        if total is not None:
            self._total_steps = max(1, total)
            self.progress_bar.setRange(0, self._total_steps)
        done = max(0, min(done, self._total_steps))
        self.progress_bar.setValue(done)
        self.progress_meta.setText(f"{done} из {self._total_steps} выполнено")
        if done >= self._total_steps:
            self.progress_title.setText("Linux готов к работе!")
            self.progress_link.setText("Готово ✓")
            self.progress_link.setStyleSheet("color: #7fe7c8;")
        else:
            self.progress_title.setText("Настройка Linux")
            self.progress_link.setText("Открыть →")
            self.progress_link.setStyleSheet("")


# ---------------------------------------------------------------------------
# Поиск, чипы, кнопки копирования
# ---------------------------------------------------------------------------

class SearchBar(QFrame):
    textChanged = pyqtSignal(str)

    def __init__(self, placeholder: str, *, hint: str = "Ctrl K", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SearchBar")
        self.setFixedHeight(54)
        self.setProperty("focused", False)
        self.setCursor(Qt.CursorShape.IBeamCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 10, 0)
        layout.setSpacing(10)

        layout.addWidget(make_icon_label("search", "#7ea3d6", 20))

        self.input = QLineEdit()
        self.input.setObjectName("SearchInput")
        self.input.setPlaceholderText(placeholder)
        self.input.setFont(make_font(13, QFont.Weight.Normal))
        self.input.setMaxLength(90)
        self.input.setClearButtonEnabled(False)
        self.input.installEventFilter(self)
        self.input.textChanged.connect(self._on_text_changed)
        self.input.returnPressed.connect(self._on_return)
        layout.addWidget(self.input, 1)

        self.hint = make_label(hint, size=9.5, weight=QFont.Weight.DemiBold, object_name="KeyHint")
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ignore_mouse(self.hint)
        layout.addWidget(self.hint)

        self.clear_button = QPushButton()
        self.clear_button.setObjectName("IconButton")
        self.clear_button.setFixedSize(30, 30)
        self.clear_button.setIcon(icon("x", "#8d9bb0", 15))
        self.clear_button.setIconSize(QSize(15, 15))
        self.clear_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_button.setToolTip("Очистить поиск")
        self.clear_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.clear_button.hide()
        self.clear_button.clicked.connect(self._clear)
        layout.addWidget(self.clear_button)

    def _on_text_changed(self, text: str) -> None:
        has_text = bool(text)
        self.hint.setVisible(not has_text)
        self.clear_button.setVisible(has_text)
        self.textChanged.emit(text)

    def _clear(self) -> None:
        self.input.clear()
        self.input.setFocus()

    def _on_return(self) -> None:
        # Сигнал-заглушка: страница сама решает, что делать с выбором.
        self.returnPressed.emit()

    returnPressed = pyqtSignal()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if watched is self.input:
            if event.type() == QEvent.Type.FocusIn:
                self.setProperty("focused", True)
                repolish(self)
            elif event.type() == QEvent.Type.FocusOut:
                self.setProperty("focused", False)
                repolish(self)
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self.input.setFocus()
        super().mousePressEvent(event)

    def text(self) -> str:
        return self.input.text()

    def set_text(self, text: str) -> None:
        self.input.setText(text)

    def focus_input(self, select_all: bool = False) -> None:
        self.input.setFocus()
        if select_all:
            self.input.selectAll()


class FilterBar(QWidget):
    changed = pyqtSignal(str)

    def __init__(self, items: Sequence[dict], current: str = "all", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._buttons: dict[str, QPushButton] = {}
        self._current = ""
        self._layout = FlowLayout(self, h_spacing=8, v_spacing=8)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

        for item in items:
            key = str(item["id"])
            button = QPushButton(str(item["name"]))
            button.setObjectName("Chip")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFixedHeight(32)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setFont(make_font(12, QFont.Weight.Medium))
            button.setProperty("active", False)
            button.clicked.connect(lambda _checked=False, k=key: self.select(k))
            self._layout.addWidget(button)
            self._buttons[key] = button

        self.set_current(current if current in self._buttons else "all", emit=False)

    def select(self, key: str) -> None:
        if key == self._current or key not in self._buttons:
            return
        self.set_current(key, emit=True)

    def set_current(self, key: str, *, emit: bool = False) -> None:
        if key not in self._buttons:
            key = "all" if "all" in self._buttons else next(iter(self._buttons), "")
        self._current = key
        for button_key, button in self._buttons.items():
            button.setProperty("active", button_key == key)
            repolish(button)
        if emit:
            self.changed.emit(key)

    def current(self) -> str:
        return self._current


class CopyButton(QPushButton):
    """Кнопка копирования в буфер обмена с состоянием «Скопировано»."""

    copied = pyqtSignal(str)

    DEFAULT_TEXT = "Скопировать команду установки"

    def __init__(
        self,
        text: str | None = None,
        *,
        icon_only: bool = False,
        tooltip: str = "Скопировать команду",
        on_copied: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_only = icon_only
        self._default_text = text or self.DEFAULT_TEXT
        self._tooltip = tooltip
        self._command = ""
        self._on_copied = on_copied
        self._copied = False

        self.setObjectName("CopyIconButton" if icon_only else "CopyButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setProperty("copied", False)

        if icon_only:
            self.setFixedSize(32, 32)
            self.setIconSize(QSize(17, 17))
            self.setIcon(icon("copy", "#8bb8f0", 17))
            self.setToolTip(tooltip)
        else:
            self.setText(self._default_text)
            self.setIcon(icon("copy", "#dcecff", 16))
            self.setIconSize(QSize(16, 16))
            self.setFont(make_font(12, QFont.Weight.DemiBold))
            self.setMinimumHeight(38)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._reset)
        self.clicked.connect(self._copy)

    def set_command(self, command: str) -> None:
        self._command = command
        self._reset()

    def _copy(self) -> None:
        if not self._command:
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._command)
        self._set_copied(True)
        self.copied.emit(self._command)
        if self._on_copied is not None:
            self._on_copied()
        self._timer.start(1800)

    def _set_copied(self, copied: bool) -> None:
        self._copied = copied
        self.setProperty("copied", copied)
        repolish(self)
        color = "#99f3d6" if copied else ("#dcecff" if not self._icon_only else "#8bb8f0")
        self.setIcon(icon("check" if copied else "copy", color, 17 if self._icon_only else 16))
        if self._icon_only:
            self.setToolTip("Скопировано!" if copied else self._tooltip)
        else:
            self.setText("Скопировано" if copied else self._default_text)

    def _reset(self) -> None:
        self._set_copied(False)


# ---------------------------------------------------------------------------
# Прогресс-кольцо и круглый чекбокс
# ---------------------------------------------------------------------------

class ProgressRing(QWidget):
    def __init__(self, size: int = 108, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value = 0.0
        self._size = size
        self.setFixedSize(size, size)
        self._animation = QPropertyAnimation(self, b"value", self)
        self._animation.setDuration(520)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)

    def get_value(self) -> float:
        return self._value

    def set_value(self, value: float) -> None:
        self._value = max(0.0, min(100.0, float(value)))
        self.update()

    value = pyqtProperty(float, fget=get_value, fset=set_value)

    def set_progress(self, percent: float, animate: bool = True) -> None:
        self._animation.stop()
        percent = max(0.0, min(100.0, float(percent)))
        if animate and self.isVisible():
            self._animation.setStartValue(self._value)
            self._animation.setEndValue(percent)
            self._animation.start()
        else:
            self.set_value(percent)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        pen_width = 9
        margin = pen_width / 2 + 3
        rect = QRectF(margin, margin, self.width() - margin * 2, self.height() - margin * 2)

        track_pen = QPen(QColor("#1b2738"), pen_width)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track_pen)
        painter.drawArc(rect, 0, 360 * 16)

        value = max(0.0, min(100.0, self._value))
        if value > 0.01:
            if value >= 99.95:
                color = QColor(COLORS["success"])
            else:
                gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
                gradient.setColorAt(0.0, QColor("#3b82f6"))
                gradient.setColorAt(1.0, QColor("#65d3ff"))
                color = QColor("#4f9dff")
            arc_pen = QPen(color, pen_width)
            if value < 99.95:
                gradient_pen = QLinearGradient(rect.topLeft(), rect.bottomRight())
                gradient_pen.setColorAt(0.0, QColor("#3b82f6"))
                gradient_pen.setColorAt(1.0, QColor("#65d3ff"))
                arc_pen = QPen(gradient_pen, pen_width)
            arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(arc_pen)
            span = int(round(-value / 100.0 * 360 * 16))
            painter.drawArc(rect, 90 * 16, span)

        percent = int(round(value))
        painter.setPen(QColor("#ffffff"))
        painter.setFont(make_font(23, QFont.Weight.Bold))
        painter.drawText(QRectF(0, self.height() / 2 - 23, self.width(), 28), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, f"{percent}%")

        painter.setPen(QColor("#8ea5c4"))
        painter.setFont(make_font(9, QFont.Weight.Medium))
        painter.drawText(QRectF(0, self.height() / 2 + 7, self.width(), 18), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, "ГОТОВО")
        painter.end()


class CheckCircle(QWidget):
    toggled = pyqtSignal(bool)

    def __init__(self, checked: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._checked = checked
        self._hover = False
        self.setFixedSize(28, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setToolTip("Отметить шаг" if not checked else "Снять отметку")

    def is_checked(self) -> bool:
        return self._checked

    def set_checked(self, checked: bool) -> None:
        self._checked = checked
        self.setToolTip("Снять отметку" if checked else "Отметить шаг")
        self.update()

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self._checked = not self._checked
            self.setToolTip("Снять отметку" if self._checked else "Отметить шаг")
            self.update()
            self.toggled.emit(self._checked)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(2.5, 2.5, 23, 23)
        if self._checked:
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0.0, QColor("#2fbf93"))
            grad.setColorAt(1.0, QColor("#63e7ba"))
            painter.setBrush(grad)
            painter.setPen(QPen(QColor("#7af0c8"), 1.2))
            painter.drawEllipse(rect)
            pen = QPen(QColor("#0b201b"), 2.4)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            path = QPainterPath()
            path.moveTo(8.2, 14.4)
            path.lineTo(12.1, 18.2)
            path.lineTo(19.6, 10.2)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
        else:
            if self._hover:
                background = QColor("#1a2a42")
                border = QColor("#5b9ce8")
            else:
                background = QColor("#111823")
                border = QColor("#3a4a61")
            painter.setBrush(background)
            painter.setPen(QPen(border, 1.7))
            painter.drawEllipse(rect)
        painter.end()


# ---------------------------------------------------------------------------
# Тост и диалог подтверждения
# ---------------------------------------------------------------------------

class Toast(QFrame):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.hide()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 17, 10)
        layout.setSpacing(9)
        self._icon = QLabel()
        self._icon.setFixedSize(18, 18)
        layout.addWidget(self._icon)
        self._label = make_label("", size=12, weight=QFont.Weight.DemiBold, object_name="ToastText")
        layout.addWidget(self._label)

        self._effect = QGraphicsOpacityEffect(self)
        self._effect.setOpacity(0.0)
        self.setGraphicsEffect(self._effect)

        self._fade_in = QPropertyAnimation(self._effect, b"opacity", self)
        self._fade_in.setDuration(150)
        self._fade_in.setStartValue(0.0)
        self._fade_in.setEndValue(1.0)

        self._fade_out = QPropertyAnimation(self._effect, b"opacity", self)
        self._fade_out.setDuration(200)
        self._fade_out.setStartValue(1.0)
        self._fade_out.setEndValue(0.0)
        self._fade_out.finished.connect(self.hide)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._start_fade_out)

    def show_message(self, message: str, kind: str = "success", duration: int = 2100) -> None:
        self._timer.stop()
        self._fade_in.stop()
        self._fade_out.stop()
        self.setProperty("kind", kind)
        repolish(self)
        if kind == "error":
            self._icon.setPixmap(icon_pixmap("alert", COLORS["warning"], 18))
        else:
            self._icon.setPixmap(icon_pixmap("check-circle", COLORS["success"], 18))
        self._label.setText(message)
        self.adjustSize()
        self.reposition()
        self._effect.setOpacity(0.0)
        self.show()
        self.raise_()
        self._fade_in.start()
        self._timer.start(duration)

    def _start_fade_out(self) -> None:
        self._fade_out.start()

    def reposition(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        x = (parent.width() - self.width()) // 2
        y = parent.height() - self.height() - 26
        self.move(max(0, x), max(0, y))


class ConfirmDialog(QDialog):
    def __init__(
        self,
        parent: QWidget,
        title: str,
        text: str,
        *,
        confirm_text: str = "Сбросить",
        cancel_text: str = "Отмена",
    ) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setModal(True)
        self.setFixedWidth(440)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QFrame()
        card.setObjectName("DialogCard")
        outer.addWidget(card)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(0)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(12)
        badge = QFrame()
        badge.setFixedSize(40, 40)
        badge.setStyleSheet("QFrame { background: #3a2a1c; border: 1px solid #6a4d2e; border-radius: 12px; }")
        badge_layout = QHBoxLayout(badge)
        badge_layout.setContentsMargins(0, 0, 0, 0)
        badge_layout.addWidget(make_icon_label("alert", "#f5b95f", 20), alignment=Qt.AlignmentFlag.AlignCenter)
        top.addWidget(badge)
        title_label = make_label(title, size=17, weight=QFont.Weight.Bold, object_name="DialogTitle")
        top.addWidget(title_label)
        top.addStretch(1)
        layout.addLayout(top)
        layout.addSpacing(14)

        text_label = make_label(text, size=12.5, object_name="DialogText", wrap=True)
        layout.addWidget(text_label)
        layout.addSpacing(22)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(10)
        buttons.addStretch(1)
        cancel = QPushButton(cancel_text)
        cancel.setObjectName("GhostButton")
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.setMinimumSize(112, 38)
        cancel.setFont(make_font(12.5, QFont.Weight.DemiBold))
        cancel.setAutoDefault(False)
        cancel.setDefault(False)
        cancel.clicked.connect(self.reject)
        confirm = QPushButton(confirm_text)
        confirm.setObjectName("DangerButton")
        confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        confirm.setMinimumSize(130, 38)
        confirm.setFont(make_font(12.5, QFont.Weight.DemiBold))
        confirm.setAutoDefault(False)
        confirm.setDefault(False)
        confirm.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(confirm)
        layout.addLayout(buttons)

        self._cancel_button = cancel
        cancel.setFocus()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        parent = self.parentWidget()
        if parent is not None:
            self.adjustSize()
            center = parent.mapToGlobal(parent.rect().center())
            self.move(center.x() - self.width() // 2, center.y() - self.height() // 2)
        self._cancel_button.setFocus()
