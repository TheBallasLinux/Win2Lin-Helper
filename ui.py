"""Интерфейс Win2Lin Helper: главное окно и четыре раздела-гида."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PyQt6.QtCore import QEvent, QPointF, QRect, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QFont,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QRadialGradient,
    QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizeGrip,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from storage import ProgressStore
from theme import COLORS, icon, icon_pixmap, make_font
from widgets import (
    CheckCircle,
    ConfirmDialog,
    CopyButton,
    FilterBar,
    FlowLayout,
    IconTile,
    Monogram,
    ProgressRing,
    SearchBar,
    Sidebar,
    TitleBar,
    Toast,
    ignore_mouse,
    make_icon_label,
    make_label,
    repolish,
)


# ---------------------------------------------------------------------------
# Общие помощники
# ---------------------------------------------------------------------------

def plural_ru(number: int, one: str, few: str, many: str) -> str:
    """Русская форма множественного числа: 1 шаг, 2 шага, 5 шагов."""
    n = abs(int(number))
    if 11 <= n % 100 <= 14:
        return many
    if n % 10 == 1:
        return one
    if 2 <= n % 10 <= 4:
        return few
    return many


def _normalize(text: str) -> str:
    return " ".join(text.casefold().replace("ё", "е").split())


def _tokens(query: str) -> list[str]:
    return [token for token in _normalize(query).split(" ") if token]


def _clear_layout(layout) -> None:
    """Удаляет все виджеты и вложенные layout'ы из layout'а."""
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        child_layout = item.layout()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        elif child_layout is not None:
            _clear_layout(child_layout)


class ElidedLabel(QLabel):
    """QLabel, который аккуратно сокращает длинный текст многоточием."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._full_text = text
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setText(text)
        self.setToolTip(text)

    def set_full_text(self, text: str) -> None:
        self._full_text = text
        self.setToolTip(text)
        self._refresh()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._refresh()

    def _refresh(self) -> None:
        width = max(0, self.width())
        elided = self.fontMetrics().elidedText(self._full_text, Qt.TextElideMode.ElideRight, width)
        if elided != self.text():
            self.setText(elided)


def make_page_header(title: str, subtitle: str, right: QWidget | None = None) -> QWidget:
    header = QWidget()
    header.setObjectName("PageHeader")
    layout = QHBoxLayout(header)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(18)

    column = QVBoxLayout()
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(5)
    column.addWidget(make_label(title, size=26, weight=QFont.Weight.Bold, object_name="PageTitle"))
    subtitle_label = make_label(subtitle, size=13, object_name="PageSubtitle", wrap=True)
    subtitle_label.setTextFormat(Qt.TextFormat.PlainText)
    column.addWidget(subtitle_label)
    layout.addLayout(column, 1)

    if right is not None:
        layout.addWidget(right, 0, Qt.AlignmentFlag.AlignVCenter)
    return header


def make_section_header(title: str, hint: str = "") -> QWidget:
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(12)
    layout.addWidget(make_label(title, size=16, weight=QFont.Weight.Bold, object_name="SectionTitle"))
    if hint:
        layout.addStretch(1)
        hint_label = make_label(hint, size=11.5, weight=QFont.Weight.Normal, object_name="MutedText")
        layout.addWidget(hint_label, 0, Qt.AlignmentFlag.AlignVCenter)
    else:
        layout.addStretch(1)
    return row


def make_scroll(content: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    area.setWidget(content)
    area.viewport().setAutoFillBackground(False)
    return area


def make_empty_state(
    title: str,
    text: str,
    *,
    hint: str = "",
    button_text: str | None = None,
    on_click: Callable[[], None] | None = None,
    icon_name: str = "search",
) -> QWidget:
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(24, 24, 24, 24)
    layout.setSpacing(0)
    layout.addStretch(1)

    tile = IconTile(icon_name, "#7fb7ff", 66, radius=20)
    layout.addWidget(tile, 0, Qt.AlignmentFlag.AlignHCenter)
    layout.addSpacing(16)

    title_label = make_label(title, size=18, weight=QFont.Weight.Bold, object_name="PageTitle")
    title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    title_label.setWordWrap(True)
    layout.addWidget(title_label)
    layout.addSpacing(8)

    text_label = make_label(text, size=12.5, weight=QFont.Weight.Normal, object_name="SecondaryText", wrap=True)
    text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    text_label.setTextFormat(Qt.TextFormat.PlainText)
    text_label.setFixedWidth(430)
    layout.addWidget(text_label, 0, Qt.AlignmentFlag.AlignHCenter)

    if hint:
        layout.addSpacing(10)
        hint_label = make_label(hint, size=12, weight=QFont.Weight.Medium, color="#93c3ff", wrap=True)
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint_label.setFixedWidth(430)
        layout.addWidget(hint_label, 0, Qt.AlignmentFlag.AlignHCenter)

    if button_text and on_click is not None:
        layout.addSpacing(18)
        button = QPushButton(button_text)
        button.setObjectName("GhostButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setIcon(icon("refresh", "#c5d1e2", 15))
        button.setIconSize(QSize(15, 15))
        button.setFont(make_font(12, QFont.Weight.DemiBold))
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(on_click)
        layout.addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)

    layout.addStretch(1)
    return widget


# ---------------------------------------------------------------------------
# Фон рабочей области с мягкими цветовыми акцентами
# ---------------------------------------------------------------------------

class ContentHost(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ContentHost")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()

        base = QLinearGradient(0, 0, rect.width(), rect.height())
        base.setColorAt(0.0, QColor("#0e131c"))
        base.setColorAt(0.55, QColor("#0c1016"))
        base.setColorAt(1.0, QColor("#0d1118"))
        painter.fillRect(rect, base)

        radius = max(rect.width(), 700) * 0.58
        glow = QRadialGradient(QPointF(rect.width() * 0.88, -40), radius)
        glow.setColorAt(0.0, QColor(59, 130, 246, 46))
        glow.setColorAt(0.45, QColor(59, 130, 246, 12))
        glow.setColorAt(1.0, QColor(59, 130, 246, 0))
        painter.fillRect(rect, glow)

        glow2 = QRadialGradient(QPointF(rect.width() * 0.12, rect.height() * 1.08), radius * 0.92)
        glow2.setColorAt(0.0, QColor(96, 86, 255, 26))
        glow2.setColorAt(0.5, QColor(96, 86, 255, 7))
        glow2.setColorAt(1.0, QColor(96, 86, 255, 0))
        painter.fillRect(rect, glow2)
        painter.end()


# ---------------------------------------------------------------------------
# Раздел 1. Аналоги программ
# ---------------------------------------------------------------------------

class AppListItem(QFrame):
    clicked = pyqtSignal()

    def __init__(self, app: dict, color: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ResultItem")
        self.setFixedHeight(64)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setProperty("selected", False)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(9, 7, 8, 7)
        layout.setSpacing(10)

        tile = Monogram(app["monogram"], color, 40, radius=11, font_size=14)
        layout.addWidget(tile)

        text_column = QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(2)

        name_label = ElidedLabel(app["windows_name"])
        name_label.setFont(make_font(12.5, QFont.Weight.DemiBold))
        name_label.setStyleSheet(f"color: {COLORS['text']};")
        text_column.addWidget(name_label)

        replacements = ", ".join(alt["name"] for alt in app["alternatives"])
        sub_label = ElidedLabel(f"Замена: {replacements}")
        sub_label.setFont(make_font(11, QFont.Weight.Normal))
        sub_label.setStyleSheet(f"color: {COLORS['muted']};")
        text_column.addWidget(sub_label)
        layout.addLayout(text_column, 1)

        self._arrow = QLabel()
        self._arrow.setFixedSize(18, 18)
        self._arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._arrow)

        ignore_mouse(tile, name_label, sub_label, self._arrow)
        self.set_selected(False)

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", selected)
        self._arrow.setPixmap(icon_pixmap("chevron-right", "#9dcbff" if selected else "#56677f", 15, 2.0))
        repolish(self)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)


class AlternativeCard(QFrame):
    def __init__(
        self,
        alt: dict,
        index: int,
        color: str,
        on_copied: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("AltCard")
        self.setProperty("primary", index == 0)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 15)
        layout.setSpacing(0)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(12)
        monogram = Monogram(alt["monogram"], color, 42, radius=12, font_size=15)
        top.addWidget(monogram, 0, Qt.AlignmentFlag.AlignTop)

        info = QVBoxLayout()
        info.setContentsMargins(0, 0, 0, 0)
        info.setSpacing(3)

        # FlowLayout переносит бейджи на вторую строку, если карточка узкая.
        title_row = FlowLayout(h_spacing=8, v_spacing=5)
        title_row.addWidget(make_label(alt["name"], size=16, weight=QFont.Weight.Bold))
        if index == 0:
            badge = make_label("Основная замена", size=9.5, weight=QFont.Weight.DemiBold, object_name="PrimaryBadge")
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            title_row.addWidget(badge)
        license_name = "LicenseBadge" if "Свободное" in alt["license"] else "LicenseBadgeFree"
        license_badge = make_label(alt["license"], size=9.5, weight=QFont.Weight.DemiBold, object_name=license_name)
        license_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_row.addWidget(license_badge)
        info.addLayout(title_row)

        tagline = make_label(alt["tagline"], size=12, weight=QFont.Weight.Medium, object_name="AltTagline", wrap=True)
        tagline.setTextFormat(Qt.TextFormat.PlainText)
        info.addWidget(tagline)
        top.addLayout(info, 1)
        layout.addLayout(top)

        layout.addSpacing(10)
        description = make_label(alt["description"], size=12, object_name="AltDescription", wrap=True)
        description.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(description)
        layout.addSpacing(12)

        command_box = QFrame()
        command_box.setObjectName("CommandBox")
        box_layout = QVBoxLayout(command_box)
        box_layout.setContentsMargins(12, 10, 12, 12)
        box_layout.setSpacing(7)

        command_top = QHBoxLayout()
        command_top.setContentsMargins(0, 0, 0, 0)
        command_top.setSpacing(7)
        command_top.addWidget(make_icon_label("terminal", "#7ea3d6", 14))
        package_label = ElidedLabel(f"{alt['package_manager']} · команда установки")
        package_label.setObjectName("CommandLabel")
        package_label.setFont(make_font(10, QFont.Weight.DemiBold))
        command_top.addWidget(package_label, 1)
        copy_button = CopyButton(on_copied=on_copied)
        copy_button.set_command(alt["command"])
        command_top.addWidget(copy_button)
        box_layout.addLayout(command_top)

        command_label = make_label(alt["command"], size=12.5, mono=True, object_name="CommandText", wrap=True, selectable=True)
        command_label.setTextFormat(Qt.TextFormat.PlainText)
        box_layout.addWidget(command_label)

        if alt.get("note"):
            note = make_label("Подсказка: " + alt["note"], size=11, object_name="NoteText", wrap=True)
            note.setTextFormat(Qt.TextFormat.PlainText)
            box_layout.addWidget(note)

        layout.addWidget(command_box)


class AnalogPage(QWidget):
    toast = pyqtSignal(str, str)

    POPULAR_QUERIES = ("Photoshop", "WinRAR", "Notepad++", "Total Commander", "Rufus", "Premiere Pro")

    def __init__(self, data: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self.apps: list[dict] = data["apps"]
        self.categories: list[dict] = data["categories"]
        self.category_by_id = {category["id"]: category for category in self.categories}
        self.category_name = {category["id"]: category["name"] for category in self.categories}
        self._query = ""
        self._category = "all"
        self._selected_id: str | None = None
        self._filtered: list[dict] = []
        self._list_items: dict[str, AppListItem] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 22)
        layout.setSpacing(0)

        alternatives_count = sum(len(app["alternatives"]) for app in self.apps)
        badge_text = (
            f"{len(self.apps)} {plural_ru(len(self.apps), 'программа', 'программы', 'программ')} · "
            f"{alternatives_count} {plural_ru(alternatives_count, 'аналог', 'аналога', 'аналогов')}"
        )
        count_badge = make_label(badge_text, size=11, weight=QFont.Weight.DemiBold, object_name="CountBadge")
        count_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(
            make_page_header(
                "Аналоги программ",
                "Введите привычное название из Windows — покажем бесплатные аналоги для Linux и команду установки.",
                right=count_badge,
            )
        )
        layout.addSpacing(18)

        self.search = SearchBar("Введите название программы из Windows — например, Photoshop или WinRAR")
        self.search.textChanged.connect(self._on_query_changed)
        self.search.returnPressed.connect(self._select_first_result)
        layout.addWidget(self.search)
        layout.addSpacing(11)

        filter_items = [{"id": "all", "name": "Все"}] + [{"id": category["id"], "name": category["name"]} for category in self.categories]
        self.filter_bar = FilterBar(filter_items, "all")
        self.filter_bar.changed.connect(self._on_category_changed)
        layout.addWidget(self.filter_bar)
        layout.addSpacing(9)

        popular_row = QHBoxLayout()
        popular_row.setContentsMargins(0, 0, 0, 0)
        popular_row.setSpacing(2)
        popular_label = make_label("Часто ищут:", size=11.5, weight=QFont.Weight.Medium, color=COLORS["muted"])
        popular_row.addWidget(popular_label)
        popular_row.addSpacing(4)
        for query in self.POPULAR_QUERIES:
            chip = QPushButton(query)
            chip.setObjectName("QuickChip")
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            chip.setFont(make_font(11.5, QFont.Weight.Medium))
            chip.clicked.connect(lambda _checked=False, q=query: self._apply_quick_search(q))
            popular_row.addWidget(chip)
        popular_row.addStretch(1)
        layout.addLayout(popular_row)
        layout.addSpacing(14)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(16)

        # Левая панель — результаты поиска
        results_panel = QFrame()
        results_panel.setObjectName("ResultsPanel")
        results_panel.setFixedWidth(320)
        panel_layout = QVBoxLayout(results_panel)
        panel_layout.setContentsMargins(10, 12, 10, 10)
        panel_layout.setSpacing(8)

        panel_header = QHBoxLayout()
        panel_header.setContentsMargins(6, 0, 6, 0)
        panel_header.setSpacing(8)
        panel_header.addWidget(make_label("Результаты", size=12.5, weight=QFont.Weight.DemiBold))
        panel_header.addStretch(1)
        self.results_count = make_label("", size=11, weight=QFont.Weight.Medium, color=COLORS["muted"])
        panel_header.addWidget(self.results_count)
        panel_layout.addLayout(panel_header)

        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(0, 0, 2, 0)
        self.results_layout.setSpacing(3)
        self.results_layout.addStretch(1)
        self.results_scroll = QScrollArea()
        self.results_scroll.setWidgetResizable(True)
        self.results_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.results_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.results_scroll.setWidget(self.results_container)
        self.results_scroll.viewport().setAutoFillBackground(False)
        panel_layout.addWidget(self.results_scroll, 1)
        body.addWidget(results_panel)

        # Правая панель — подробности о выбранной программе
        self.detail_container = QWidget()
        self.detail_layout = QVBoxLayout(self.detail_container)
        self.detail_layout.setContentsMargins(4, 0, 8, 8)
        self.detail_layout.setSpacing(0)
        self.detail_scroll = make_scroll(self.detail_container)
        body.addWidget(self.detail_scroll, 1)

        layout.addLayout(body, 1)

        self._refresh(select_first=False)

    # ------------------------------------------------------------------ поиск

    def focus_search(self) -> None:
        self.search.focus_input(select_all=True)

    def _apply_quick_search(self, query: str) -> None:
        self._category = "all"
        self.filter_bar.set_current("all", emit=False)
        self.search.set_text(query)
        self.search.focus_input(select_all=True)

    def _on_query_changed(self, text: str) -> None:
        self._query = text.strip()
        self._refresh(select_first=True)

    def _on_category_changed(self, key: str) -> None:
        self._category = key
        self._refresh(select_first=True)

    def _reset_filters(self) -> None:
        self._query = ""
        self._category = "all"
        self.search.set_text("")
        self.filter_bar.set_current("all", emit=False)
        self._refresh(select_first=True)
        self.search.focus_input()

    def _select_first_result(self) -> None:
        if self._filtered:
            self._select(self._filtered[0]["id"])

    def _score(self, app: dict, tokens: Sequence[str]) -> int:
        direct = _normalize(" ".join([app["windows_name"], app["short_name"], *app.get("aliases", [])]))
        alternatives = _normalize(" ".join(alt["name"] for alt in app["alternatives"]))
        category = _normalize(self.category_name.get(app["category"], ""))
        total = 0
        for token in tokens:
            if token in direct:
                total += 120
                if direct.startswith(token):
                    total += 40
            elif token in alternatives:
                total += 65
            elif token in category:
                total += 25
            else:
                return -1
        return total

    def _filtered_apps(self) -> list[dict]:
        tokens = _tokens(self._query)
        result: list[tuple[int, int, dict]] = []
        for index, app in enumerate(self.apps):
            if self._category != "all" and app["category"] != self._category:
                continue
            if tokens:
                score = self._score(app, tokens)
                if score < 0:
                    continue
            else:
                score = 0
            result.append((score, index, app))
        if tokens:
            result.sort(key=lambda entry: (-entry[0], entry[1]))
        return [entry[2] for entry in result]

    # --------------------------------------------------------------- отрисовка

    def _refresh(self, *, select_first: bool) -> None:
        self._filtered = self._filtered_apps()
        ids = [app["id"] for app in self._filtered]

        if select_first or self._selected_id not in ids:
            self._selected_id = ids[0] if ids else None
        if not ids:
            self._selected_id = None

        # Список слева
        _clear_layout(self.results_layout)
        self._list_items = {}
        for app in self._filtered:
            color = self.category_by_id[app["category"]]["color"]
            item = AppListItem(app, color)
            item.set_selected(app["id"] == self._selected_id)
            item.clicked.connect(lambda app_id=app["id"]: self._select(app_id))
            self.results_layout.addWidget(item)
            self._list_items[app["id"]] = item
        self.results_layout.addStretch(1)

        is_filtered = bool(self._query) or self._category != "all"
        if is_filtered:
            self.results_count.setText(f"{len(self._filtered)} из {len(self.apps)}")
        else:
            self.results_count.setText(str(len(self._filtered)))

        # Подробности справа
        _clear_layout(self.detail_layout)
        selected = next((app for app in self._filtered if app["id"] == self._selected_id), None)
        if selected is None:
            self.detail_layout.addWidget(
                make_empty_state(
                    "Ничего не найдено",
                    "Попробуйте другое название или снимите фильтр по категории. Поиск понимает русские и английские названия.",
                    hint="Например: Photoshop, WinRAR, Notepad++ или Rufus",
                    button_text="Сбросить поиск и фильтры",
                    on_click=self._reset_filters,
                ),
                1,
            )
        else:
            self._fill_detail(selected)

        QTimer.singleShot(0, lambda: self.results_scroll.verticalScrollBar().setValue(0))
        QTimer.singleShot(0, lambda: self.detail_scroll.verticalScrollBar().setValue(0))

    def _select(self, app_id: str) -> None:
        if app_id == self._selected_id:
            return
        self._selected_id = app_id
        for key, item in self._list_items.items():
            item.set_selected(key == app_id)
        selected = next((app for app in self._filtered if app["id"] == app_id), None)
        if selected is None:
            return
        _clear_layout(self.detail_layout)
        self._fill_detail(selected)
        QTimer.singleShot(0, lambda: self.detail_scroll.verticalScrollBar().setValue(0))

    def _fill_detail(self, app: dict) -> None:
        category = self.category_by_id[app["category"]]

        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 2, 0, 0)
        header_layout.setSpacing(14)

        tile = Monogram(app["monogram"], category["color"], 60, radius=17, font_size=21)
        header_layout.addWidget(tile, 0, Qt.AlignmentFlag.AlignTop)

        title_column = QVBoxLayout()
        title_column.setContentsMargins(0, 0, 0, 0)
        title_column.setSpacing(5)
        title = make_label(app["windows_name"], size=23, weight=QFont.Weight.Bold, object_name="PageTitle", wrap=True)
        title.setTextFormat(Qt.TextFormat.PlainText)
        title_column.addWidget(title)

        meta_row = QHBoxLayout()
        meta_row.setContentsMargins(0, 0, 0, 0)
        meta_row.setSpacing(8)
        category_badge = make_label(category["name"], size=10, weight=QFont.Weight.DemiBold, object_name="CategoryBadge")
        category_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        meta_row.addWidget(category_badge)
        meta_row.addWidget(make_label("привычная программа из Windows", size=11.5, color=COLORS["muted"]))
        meta_row.addStretch(1)
        title_column.addLayout(meta_row)
        header_layout.addLayout(title_column, 1)
        self.detail_layout.addWidget(header)

        self.detail_layout.addSpacing(13)
        summary = make_label(app["summary"], size=13, object_name="DetailDescription", wrap=True)
        summary.setTextFormat(Qt.TextFormat.PlainText)
        self.detail_layout.addWidget(summary)
        self.detail_layout.addSpacing(19)

        section = QHBoxLayout()
        section.setContentsMargins(0, 0, 0, 0)
        section.setSpacing(9)
        section.addWidget(make_label("Лучшие бесплатные аналоги", size=15, weight=QFont.Weight.Bold))
        count = len(app["alternatives"])
        section.addWidget(make_label(f"{count} {plural_ru(count, 'вариант', 'варианта', 'вариантов')}", size=11.5, color=COLORS["muted"]))
        section.addStretch(1)
        self.detail_layout.addLayout(section)
        self.detail_layout.addSpacing(11)

        for index, alt in enumerate(app["alternatives"]):
            card = AlternativeCard(alt, index, category["color"], self._notify_copied)
            self.detail_layout.addWidget(card)
            if index < len(app["alternatives"]) - 1:
                self.detail_layout.addSpacing(11)
        self.detail_layout.addStretch(1)

    def _notify_copied(self) -> None:
        self.toast.emit("Команда скопирована в буфер обмена", "success")


# ---------------------------------------------------------------------------
# Раздел 2. Шпаргалка по терминалу
# ---------------------------------------------------------------------------

class TerminalRow(QFrame):
    def __init__(
        self,
        row: dict,
        on_copied: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("CheatRow")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 11, 8, 11)
        layout.setSpacing(14)

        # Действие
        action_cell = QWidget()
        action_layout = QVBoxLayout(action_cell)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(0)
        action_label = make_label(row["action"], size=12.5, weight=QFont.Weight.DemiBold, object_name="RowAction", wrap=True)
        action_label.setTextFormat(Qt.TextFormat.PlainText)
        action_layout.addWidget(action_label)
        action_layout.addStretch(1)
        layout.addWidget(action_cell, 28)

        # Команда Windows
        windows_cell = QWidget()
        windows_layout = QVBoxLayout(windows_cell)
        windows_layout.setContentsMargins(0, 0, 0, 0)
        windows_layout.setSpacing(0)
        windows_label = make_label(row["windows"], size=11.2, mono=True, object_name="RowWindows", wrap=True, selectable=True)
        windows_label.setTextFormat(Qt.TextFormat.PlainText)
        windows_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        windows_layout.addWidget(windows_label)
        windows_layout.addStretch(1)
        layout.addWidget(windows_cell, 30)

        # Команда Linux + копирование
        linux_cell = QWidget()
        linux_layout = QVBoxLayout(linux_cell)
        linux_layout.setContentsMargins(0, 0, 0, 0)
        linux_layout.setSpacing(4)

        command_box = QFrame()
        command_box.setObjectName("InlineCommand")
        command_box.setProperty("accent", True)
        box_layout = QHBoxLayout(command_box)
        box_layout.setContentsMargins(11, 7, 6, 7)
        box_layout.setSpacing(6)

        command_label = make_label(row["linux"], size=12, mono=True, object_name="InlineCommandText", wrap=True, selectable=True)
        command_label.setTextFormat(Qt.TextFormat.PlainText)
        command_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        box_layout.addWidget(command_label, 1)

        copy_button = CopyButton(icon_only=True, tooltip=f"Скопировать команду: {row['linux']}", on_copied=on_copied)
        copy_button.set_command(row["linux"])
        box_layout.addWidget(copy_button, 0, Qt.AlignmentFlag.AlignVCenter)
        linux_layout.addWidget(command_box)

        if row.get("note"):
            note = make_label(row["note"], size=11, object_name="RowNote", wrap=True)
            note.setTextFormat(Qt.TextFormat.PlainText)
            note.setContentsMargins(2, 0, 2, 0)
            linux_layout.addWidget(note)

        linux_layout.addStretch(1)
        layout.addWidget(linux_cell, 42)


class TerminalPage(QWidget):
    toast = pyqtSignal(str, str)

    def __init__(self, data: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self.rows: list[dict] = data["terminal"]
        self.categories: list[dict] = data["terminal_categories"]
        self.category_name = {category["id"]: category["name"] for category in self.categories}
        self._query = ""
        self._category = "all"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 20)
        layout.setSpacing(0)

        self.count_badge = make_label("", size=11, weight=QFont.Weight.DemiBold, object_name="CountBadge")
        self.count_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(
            make_page_header(
                "Шпаргалка по терминалу",
                "Привычные команды Windows и их аналоги в Linux. Нажмите на иконку копирования, чтобы перенести команду в буфер обмена.",
                right=self.count_badge,
            )
        )
        layout.addSpacing(16)

        self.search = SearchBar("Поиск по действию или команде — например, «IP», «архив» или «удалить»")
        self.search.textChanged.connect(self._on_query_changed)
        layout.addWidget(self.search)
        layout.addSpacing(10)

        self.filter_bar = FilterBar(self.categories, "all")
        self.filter_bar.changed.connect(self._on_category_changed)
        layout.addWidget(self.filter_bar)
        layout.addSpacing(13)

        # Шапка таблицы
        table_header = QFrame()
        table_header.setObjectName("TableHeader")
        header_layout = QHBoxLayout(table_header)
        header_layout.setContentsMargins(15, 0, 9, 0)
        header_layout.setSpacing(14)
        for text, stretch, icon_name in (("ДЕЙСТВИЕ", 28, None), ("WINDOWS", 30, "windows"), ("LINUX", 42, "linux")):
            cell = QWidget()
            cell_layout = QHBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(6)
            if icon_name:
                cell_layout.addWidget(make_icon_label(icon_name, "#7c8da6", 13))
            header_label = make_label(text, size=9, weight=QFont.Weight.Bold, object_name="TableHeaderLabel", spacing=1.2)
            cell_layout.addWidget(header_label)
            cell_layout.addStretch(1)
            header_layout.addWidget(cell, stretch)
        layout.addWidget(table_header)
        layout.addSpacing(7)

        self.table_container = QWidget()
        self.table_layout = QVBoxLayout(self.table_container)
        self.table_layout.setContentsMargins(0, 0, 2, 8)
        self.table_layout.setSpacing(6)
        self.table_scroll = QScrollArea()
        self.table_scroll.setWidgetResizable(True)
        self.table_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.table_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table_scroll.setWidget(self.table_container)
        self.table_scroll.viewport().setAutoFillBackground(False)
        layout.addWidget(self.table_scroll, 1)
        layout.addSpacing(11)

        tip = QFrame()
        tip.setObjectName("TipBanner")
        tip_layout = QHBoxLayout(tip)
        tip_layout.setContentsMargins(13, 9, 13, 9)
        tip_layout.setSpacing(9)
        tip_layout.addWidget(make_icon_label("lightbulb", "#f5b95f", 16), 0, Qt.AlignmentFlag.AlignTop)
        tip_label = make_label(
            "Пароль после sudo не отображается на экране — просто введите его и нажмите Enter. "
            "Вставлять команды в терминал Linux нужно через Ctrl+Shift+V, а не Ctrl+V.",
            size=11.5,
            object_name="TipText",
            wrap=True,
        )
        tip_label.setTextFormat(Qt.TextFormat.PlainText)
        tip_layout.addWidget(tip_label, 1)
        layout.addWidget(tip)

        self._refresh()

    def focus_search(self) -> None:
        self.search.focus_input(select_all=True)

    def _on_query_changed(self, text: str) -> None:
        self._query = text.strip()
        self._refresh()

    def _on_category_changed(self, key: str) -> None:
        self._category = key
        self._refresh()

    def _matches(self, row: dict, tokens: Sequence[str]) -> bool:
        if self._category != "all" and row["category"] != self._category:
            return False
        if not tokens:
            return True
        haystack = _normalize(
            " ".join(
                [
                    row["action"],
                    row["windows"],
                    row["linux"],
                    row.get("note", ""),
                    self.category_name.get(row["category"], ""),
                ]
            )
        )
        return all(token in haystack for token in tokens)

    def _refresh(self) -> None:
        tokens = _tokens(self._query)
        filtered = [row for row in self.rows if self._matches(row, tokens)]

        _clear_layout(self.table_layout)
        for row in filtered:
            self.table_layout.addWidget(TerminalRow(row, self._notify_copied))
        if not filtered:
            self.table_layout.addWidget(
                make_empty_state(
                    "Команды не найдены",
                    "Попробуйте изменить запрос или выбрать другую категорию — в шпаргалке собраны десятки полезных команд.",
                    button_text="Сбросить поиск и фильтр",
                    on_click=self._reset_filters,
                ),
                1,
            )
        else:
            self.table_layout.addStretch(1)

        if self._category == "all" and not self._query:
            total = len(self.rows)
            self.count_badge.setText(f"{total} {plural_ru(total, 'команда', 'команды', 'команд')}")
        else:
            self.count_badge.setText(f"Найдено: {len(filtered)}")
        QTimer.singleShot(0, lambda: self.table_scroll.verticalScrollBar().setValue(0))

    def _reset_filters(self) -> None:
        self._query = ""
        self._category = "all"
        self.search.set_text("")
        self.filter_bar.set_current("all", emit=False)
        self._refresh()
        self.search.focus_input()

    def _notify_copied(self) -> None:
        self.toast.emit("Команда скопирована в буфер обмена", "success")


# ---------------------------------------------------------------------------
# Раздел 3. Где мои файлы?
# ---------------------------------------------------------------------------

class MappingRow(QFrame):
    def __init__(self, row: dict, on_copied: Callable[[], None], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("MappingRow")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 12, 12)
        layout.setSpacing(12)

        # Windows-путь
        windows_column = QHBoxLayout()
        windows_column.setContentsMargins(0, 0, 0, 0)
        windows_column.setSpacing(10)
        windows_column.addWidget(IconTile(row["icon"], "#93a4bd", 32, radius=10), 0, Qt.AlignmentFlag.AlignTop)

        windows_text = QVBoxLayout()
        windows_text.setContentsMargins(0, 0, 0, 0)
        windows_text.setSpacing(3)
        windows_text.addWidget(make_label(row["windows_label"], size=10.5, weight=QFont.Weight.Medium, color="#7f8ea5"))
        win_path = make_label(row["windows"], size=11.5, weight=QFont.Weight.Medium, mono=True, object_name="WinPath", wrap=True, selectable=True)
        win_path.setTextFormat(Qt.TextFormat.PlainText)
        windows_text.addWidget(win_path)
        windows_column.addLayout(windows_text, 1)
        layout.addLayout(windows_column, 36)

        arrow = QLabel()
        arrow.setObjectName("ArrowCircle")
        arrow.setFixedSize(34, 34)
        arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow.setPixmap(icon_pixmap("arrow-right", "#8cc2ff", 16, 2.0))
        arrow.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(arrow, 0, Qt.AlignmentFlag.AlignVCenter)

        # Linux-путь и пояснение
        linux_widget = QWidget()
        linux_layout = QVBoxLayout(linux_widget)
        linux_layout.setContentsMargins(0, 0, 0, 0)
        linux_layout.setSpacing(6)

        linux_top = QHBoxLayout()
        linux_top.setContentsMargins(0, 0, 0, 0)
        linux_top.setSpacing(10)
        linux_top.addWidget(IconTile(row["icon"], "#6fb5ff", 32, radius=10), 0, Qt.AlignmentFlag.AlignTop)

        linux_text = QVBoxLayout()
        linux_text.setContentsMargins(0, 0, 0, 0)
        linux_text.setSpacing(3)
        linux_text.addWidget(make_label(row["linux_label"], size=10.5, weight=QFont.Weight.Medium, color="#7fb7ff"))
        lin_path = make_label(row["linux"], size=12, weight=QFont.Weight.DemiBold, mono=True, object_name="LinPath", wrap=True, selectable=True)
        lin_path.setTextFormat(Qt.TextFormat.PlainText)
        linux_text.addWidget(lin_path)
        linux_top.addLayout(linux_text, 1)

        copy_button = CopyButton(icon_only=True, tooltip=f"Скопировать путь: {row['copy']}", on_copied=on_copied)
        copy_button.set_command(row["copy"])
        linux_top.addWidget(copy_button, 0, Qt.AlignmentFlag.AlignTop)
        linux_layout.addLayout(linux_top)

        explanation_row = QHBoxLayout()
        explanation_row.setContentsMargins(0, 0, 8, 0)
        explanation_row.setSpacing(0)
        explanation_row.addSpacing(42)
        explanation = make_label(row["explanation"], size=11.3, object_name="MappingExplanation", wrap=True)
        explanation.setTextFormat(Qt.TextFormat.PlainText)
        explanation_row.addWidget(explanation, 1)
        linux_layout.addLayout(explanation_row)
        layout.addWidget(linux_widget, 50)


class StorageCard(QFrame):
    def __init__(self, card: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("StorageCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 15)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(10)
        top.addWidget(IconTile(card["icon"], card["color"], 36, radius=11))
        top.addWidget(make_label(card["title"], size=14, weight=QFont.Weight.Bold, object_name="StorageTitle"))
        top.addStretch(1)
        layout.addLayout(top)
        layout.addSpacing(1)

        text = make_label(card["text"], size=12, object_name="StorageText", wrap=True)
        text.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(text)
        layout.addSpacing(3)

        for path in card["paths"]:
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)
            label = make_label(path["label"], size=10.7, weight=QFont.Weight.Medium, color="#7f8fa8")
            label.setFixedWidth(128)
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            row.addWidget(label, 0, Qt.AlignmentFlag.AlignTop)
            value = make_label(path["value"], size=10.5, mono=True, color="#9dcdff", wrap=True, selectable=True)
            value.setTextFormat(Qt.TextFormat.PlainText)
            row.addWidget(value, 1)
            layout.addLayout(row)
            layout.addSpacing(2)

        if card.get("tip"):
            layout.addSpacing(3)
            tip = make_label(card["tip"], size=11, wrap=True)
            tip.setTextFormat(Qt.TextFormat.PlainText)
            tip.setStyleSheet(
                "background: #0e1928; border: 1px solid #203650; border-radius: 9px; "
                "padding: 8px 10px; color: #9bb8dc;"
            )
            layout.addWidget(tip)

        layout.addStretch(1)


class FilesPage(QWidget):
    toast = pyqtSignal(str, str)

    def __init__(self, data: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self.filesystem: dict = data["filesystem"]

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 26, 32, 0)
        root.setSpacing(0)
        root.addWidget(
            make_page_header(
                "Где мои файлы?",
                "Наглядная карта папок: что стало с диском C:, Program Files, AppData и Рабочим столом — и куда сохраняются игры, конфиги и загрузки.",
            )
        )
        root.addSpacing(16)

        content = QWidget()
        content.setObjectName("ScrollContent")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 10, 24)
        layout.setSpacing(0)

        layout.addWidget(self._build_hero())
        layout.addSpacing(12)
        layout.addLayout(self._build_rules())
        layout.addSpacing(20)
        layout.addWidget(make_section_header("Карта папок: Windows → Linux", "Слева — привычные пути Windows, справа — Linux"))
        layout.addSpacing(10)
        for index, row in enumerate(self.filesystem["map"]):
            layout.addWidget(MappingRow(row, self._notify_copied))
            if index < len(self.filesystem["map"]) - 1:
                layout.addSpacing(8)

        layout.addSpacing(22)
        layout.addWidget(make_section_header("Куда что сохраняется", "Пути можно выделять мышью и копировать"))
        layout.addSpacing(10)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)
        for index, card in enumerate(self.filesystem["storage"]):
            grid.addWidget(StorageCard(card), index // 2, index % 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)
        layout.addStretch(1)

        root.addWidget(make_scroll(content), 1)

    def _build_hero(self) -> QFrame:
        hero_data = self.filesystem["hero"]
        hero = QFrame()
        hero.setObjectName("HeroCard")
        layout = QHBoxLayout(hero)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(18)

        layout.addWidget(IconTile("linux", "#8fc5ff", 64, radius=20), 0, Qt.AlignmentFlag.AlignTop)

        column = QVBoxLayout()
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(make_label(hero_data["eyebrow"], size=9.5, weight=QFont.Weight.Bold, color="#7fb7ff", spacing=1.3))
        column.addSpacing(6)
        column.addWidget(make_label(hero_data["title"], size=22, weight=QFont.Weight.Bold, object_name="HeroTitle"))
        column.addSpacing(6)
        hero_text = make_label(hero_data["text"], size=12.5, object_name="HeroText", wrap=True)
        hero_text.setTextFormat(Qt.TextFormat.PlainText)
        column.addWidget(hero_text)
        column.addSpacing(12)

        path_row = QHBoxLayout()
        path_row.setContentsMargins(0, 0, 0, 0)
        path_row.setSpacing(6)
        path_row.addWidget(self._path_chip("/", accent=True))
        path_row.addWidget(self._path_arrow())
        path_row.addWidget(self._path_chip("home"))
        path_row.addWidget(self._path_arrow())
        path_row.addWidget(self._path_chip("ваше_имя"))
        path_row.addSpacing(5)
        path_row.addWidget(make_label("=", size=12, weight=QFont.Weight.Bold, color="#7b9dc9"))
        path_row.addSpacing(3)
        path_row.addWidget(self._path_chip("~", accent=True))
        path_row.addSpacing(9)
        path_row.addWidget(make_label("домашняя папка", size=11, color="#9bb4d4"))
        path_row.addStretch(1)
        column.addLayout(path_row)
        layout.addLayout(column, 1)
        return hero

    @staticmethod
    def _path_chip(text: str, *, accent: bool = False) -> QLabel:
        label = make_label(text, size=11.5, weight=QFont.Weight.DemiBold, mono=True)
        if accent:
            label.setStyleSheet(
                "background: #17375e; border: 1px solid #3868a5; border-radius: 8px; "
                "color: #d6ebff; padding: 4px 10px;"
            )
        else:
            label.setStyleSheet(
                "background: #101d2f; border: 1px solid #263f61; border-radius: 8px; "
                "color: #a9c6ea; padding: 4px 10px;"
            )
        return label

    @staticmethod
    def _path_arrow() -> QLabel:
        label = make_label("→", size=12, weight=QFont.Weight.Bold, color="#5f8dc8")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return label

    def _build_rules(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        for rule in self.filesystem["rules"]:
            card = QFrame()
            card.setObjectName("RuleCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(13, 11, 13, 11)
            card_layout.setSpacing(3)
            card_layout.addWidget(make_label(rule["token"], size=17, weight=QFont.Weight.Bold, mono=True, object_name="RuleToken"))
            card_layout.addWidget(make_label(rule["title"], size=12, weight=QFont.Weight.DemiBold, object_name="RuleTitle"))
            text = make_label(rule["text"], size=10.5, object_name="RuleText", wrap=True)
            text.setTextFormat(Qt.TextFormat.PlainText)
            card_layout.addWidget(text)
            card_layout.addStretch(1)
            row.addWidget(card, 1)
        return row

    def _notify_copied(self) -> None:
        self.toast.emit("Путь скопирован в буфер обмена", "success")


# ---------------------------------------------------------------------------
# Раздел 4. Быстрая настройка
# ---------------------------------------------------------------------------

class ChecklistItemCard(QFrame):
    toggled = pyqtSignal(bool)

    def __init__(
        self,
        item: dict,
        index: int,
        checked: bool,
        on_copied: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.item = item
        self._checked = checked
        self.setObjectName("CheckItem")
        self.setProperty("done", checked)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(13)

        self.circle = CheckCircle(checked)
        self.circle.toggled.connect(self._on_circle_toggled)
        top.addWidget(self.circle, 0, Qt.AlignmentFlag.AlignTop)

        text_column = QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(4)

        meta_row = QHBoxLayout()
        meta_row.setContentsMargins(0, 0, 0, 0)
        meta_row.setSpacing(8)
        meta = make_label(f"ШАГ {index:02d}  ·  {item['category'].upper()}", size=9, weight=QFont.Weight.Bold, color="#6f87a8", spacing=1.0)
        meta_row.addWidget(meta)
        meta_row.addStretch(1)
        time_badge = make_label(item["time"], size=10, weight=QFont.Weight.Medium, object_name="CheckTime")
        time_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        meta_row.addWidget(time_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        text_column.addLayout(meta_row)

        self.title_label = make_label(item["title"], size=14, weight=QFont.Weight.DemiBold, object_name="CheckTitle", wrap=True)
        self.title_label.setProperty("done", checked)
        self.title_label.setTextFormat(Qt.TextFormat.PlainText)
        text_column.addWidget(self.title_label)

        description = make_label(item["description"], size=12, object_name="CheckDescription", wrap=True)
        description.setTextFormat(Qt.TextFormat.PlainText)
        text_column.addWidget(description)
        top.addLayout(text_column, 1)
        layout.addLayout(top)

        commands_layout = QVBoxLayout()
        commands_layout.setContentsMargins(41, 0, 0, 0)
        commands_layout.setSpacing(6)
        self._command_boxes: list[QFrame] = []
        for command in item["commands"]:
            box = QFrame()
            box.setObjectName("CheckCommandBox")
            box.setProperty("done", checked)
            box_layout = QHBoxLayout(box)
            box_layout.setContentsMargins(11, 7, 7, 7)
            box_layout.setSpacing(8)

            command_column = QVBoxLayout()
            command_column.setContentsMargins(0, 0, 0, 0)
            command_column.setSpacing(1)
            label = make_label(command["label"], size=9.8, weight=QFont.Weight.Medium, color="#7f93ad")
            command_text = make_label(command["command"], size=11.5, mono=True, object_name="CheckCommandText", wrap=True)
            command_text.setTextFormat(Qt.TextFormat.PlainText)
            command_column.addWidget(label)
            command_column.addWidget(command_text)
            box_layout.addLayout(command_column, 1)

            copy_button = CopyButton(icon_only=True, tooltip=f"Скопировать команду: {command['command']}", on_copied=on_copied)
            copy_button.set_command(command["command"])
            box_layout.addWidget(copy_button, 0, Qt.AlignmentFlag.AlignVCenter)

            commands_layout.addWidget(box)
            self._command_boxes.append(box)
            ignore_mouse(label, command_text)
        layout.addLayout(commands_layout)

        ignore_mouse(meta, time_badge, self.title_label, description)

    # ------------------------------------------------------------------ логика

    def _apply_checked(self, checked: bool) -> None:
        self._checked = checked
        self.setProperty("done", checked)
        repolish(self)
        self.title_label.setProperty("done", checked)
        repolish(self.title_label)
        for box in self._command_boxes:
            box.setProperty("done", checked)
            repolish(box)
        self.circle.set_checked(checked)

    def set_checked_from_page(self, checked: bool) -> None:
        """Обновляет вид без сигнала (сброс или откат при ошибке сохранения)."""
        self._apply_checked(checked)

    def _on_circle_toggled(self, checked: bool) -> None:
        self._apply_checked(checked)
        self.toggled.emit(checked)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            checked = not self._checked
            self._apply_checked(checked)
            self.toggled.emit(checked)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class ChecklistPage(QWidget):
    toast = pyqtSignal(str, str)
    progressChanged = pyqtSignal(int, int)

    def __init__(self, items: list[dict], store: ProgressStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self.items: list[dict] = items
        self.store = store
        valid_ids = {item["id"] for item in items}
        self.done: set[str] = self.store.load(valid_ids)
        self.cards: list[ChecklistItemCard] = []
        self.cards_by_id: dict[str, ChecklistItemCard] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 0)
        layout.setSpacing(0)

        self.reset_button = QPushButton("Сбросить прогресс")
        self.reset_button.setObjectName("GhostButton")
        self.reset_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_button.setIcon(icon("refresh", "#b8c7dc", 15))
        self.reset_button.setIconSize(QSize(15, 15))
        self.reset_button.setFont(make_font(12, QFont.Weight.Medium))
        self.reset_button.setFixedHeight(38)
        self.reset_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.reset_button.setToolTip("Снять все отметки и очистить сохранённый прогресс")
        self.reset_button.clicked.connect(self._on_reset_clicked)
        layout.addWidget(
            make_page_header(
                "Быстрая настройка",
                "Чек-лист первых шагов после установки Linux. Отмечайте выполненные пункты — прогресс сохраняется автоматически.",
                right=self.reset_button,
            )
        )
        layout.addSpacing(16)

        layout.addWidget(self._build_hero())
        layout.addSpacing(16)

        self.scroll_content = QWidget()
        self.scroll_content.setObjectName("ScrollContent")
        scroll_layout = QVBoxLayout(self.scroll_content)
        scroll_layout.setContentsMargins(0, 0, 10, 24)
        scroll_layout.setSpacing(10)
        for index, item in enumerate(self.items, start=1):
            card = ChecklistItemCard(item, index, item["id"] in self.done, self._notify_copied)
            card.toggled.connect(lambda checked, item_id=item["id"]: self._on_item_toggled(item_id, checked))
            scroll_layout.addWidget(card)
            self.cards.append(card)
            self.cards_by_id[item["id"]] = card
        scroll_layout.addStretch(1)

        self.scroll = make_scroll(self.scroll_content)
        layout.addWidget(self.scroll, 1)

        self._hero_card.setToolTip(f"Прогресс сохраняется в файл:\n{self.store.path}")
        self._update_progress(animate=False)

    # ------------------------------------------------------------------ герой

    def _build_hero(self) -> QFrame:
        self._hero_card = QFrame()
        self._hero_card.setObjectName("HeroProgressCard")
        layout = QHBoxLayout(self._hero_card)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(22)

        self.ring = ProgressRing(112)
        layout.addWidget(self.ring, 0, Qt.AlignmentFlag.AlignVCenter)

        column = QVBoxLayout()
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        self.hero_title = make_label("", size=18, weight=QFont.Weight.Bold, object_name="ProgressHeroTitle")
        column.addWidget(self.hero_title)
        column.addSpacing(5)
        self.hero_text = make_label("", size=12, object_name="ProgressHeroText", wrap=True)
        self.hero_text.setTextFormat(Qt.TextFormat.PlainText)
        column.addWidget(self.hero_text)
        column.addSpacing(13)

        self.hero_bar = QProgressBar()
        self.hero_bar.setObjectName("HeroProgress")
        self.hero_bar.setRange(0, max(1, len(self.items)))
        self.hero_bar.setTextVisible(False)
        self.hero_bar.setFixedHeight(10)
        column.addWidget(self.hero_bar)
        column.addSpacing(8)

        meta = QHBoxLayout()
        meta.setContentsMargins(0, 0, 0, 0)
        meta.setSpacing(8)
        self.hero_meta_left = make_label("", size=11.5, weight=QFont.Weight.DemiBold, color="#a9ccff")
        self.hero_meta_right = make_label("", size=11.5, weight=QFont.Weight.Medium, color="#8ea5c4")
        meta.addWidget(self.hero_meta_left)
        meta.addStretch(1)
        meta.addWidget(self.hero_meta_right)
        column.addLayout(meta)
        layout.addLayout(column, 1)
        return self._hero_card

    def _update_progress(self, *, animate: bool = True) -> None:
        done = len(self.done)
        total = len(self.items)
        percent = (done / total * 100.0) if total else 0.0
        self.ring.set_progress(percent, animate=animate)
        self.hero_bar.setRange(0, max(1, total))
        self.hero_bar.setValue(done)

        steps_word = plural_ru(total, "шаг", "шага", "шагов")
        if total == 0:
            title = "Чек-лист пуст"
            text = "Добавьте пункты в раздел checklist файла data.json."
            meta_right = ""
        elif done == 0:
            title = "Начните с первого шага"
            text = (
                "Отмечайте выполненные пункты — прогресс сохраняется автоматически. "
                "Начните с обновления системы, а потом двигайтесь по списку вниз."
            )
            meta_right = f"Осталось {total} {steps_word}"
        elif done >= total:
            title = "Всё готово! Linux настроен"
            text = (
                "Вы прошли все первые шаги. Теперь можно спокойно пользоваться системой, "
                "а если что-то понадобится — загляните в другие разделы."
            )
            meta_right = "Готово!"
        else:
            title = "Отличное начало!" if done < total * 0.6 else "Вы почти у цели!"
            text = (
                f"Пройдено {done} из {total} {steps_word}. Отмечайте следующие пункты, когда справитесь с ними, "
                "— прогресс сохранится сам."
            )
            remaining = total - done
            if remaining == 1:
                meta_right = "Остался 1 шаг"
            else:
                meta_right = f"Осталось {remaining} {plural_ru(remaining, 'шаг', 'шага', 'шагов')}"

        self.hero_title.setText(title)
        self.hero_text.setText(text)
        self.hero_meta_left.setText(f"{done} из {total} {steps_word}")
        self.hero_meta_right.setText(meta_right)
        if done >= total and total > 0:
            self.hero_meta_right.setStyleSheet("color: #7fe7c8;")
        else:
            self.hero_meta_right.setStyleSheet("color: #8ea5c4;")
        self.reset_button.setEnabled(done > 0)
        self.progressChanged.emit(done, total)

    # --------------------------------------------------------------- действия

    def _on_item_toggled(self, item_id: str, checked: bool) -> None:
        snapshot = set(self.done)
        if checked:
            self.done.add(item_id)
        else:
            self.done.discard(item_id)

        try:
            self.store.save(self.done)
        except OSError:
            self.done = snapshot
            card = self.cards_by_id.get(item_id)
            if card is not None:
                card.set_checked_from_page(item_id in self.done)
            self.toast.emit("Не удалось сохранить прогресс. Проверьте доступ к папке данных.", "error")
            return

        self._update_progress(animate=True)
        if checked and len(self.done) == len(self.items) and self.items:
            self.toast.emit("Отлично! Все шаги выполнены — Linux готов к работе.", "success")

    def _reset_progress(self) -> None:
        """Сбрасывает отметки и файл прогресса (без диалога подтверждения)."""
        snapshot = set(self.done)
        self.done.clear()
        try:
            self.store.save(self.done)
        except OSError:
            self.done = snapshot
            self.toast.emit("Не удалось сохранить прогресс. Проверьте доступ к папке данных.", "error")
            return
        for card in self.cards:
            card.set_checked_from_page(False)
        self._update_progress(animate=True)
        self.toast.emit("Прогресс сброшен", "success")

    def _on_reset_clicked(self) -> None:
        if not self.done:
            return
        dialog = ConfirmDialog(
            self.window(),
            "Сбросить прогресс?",
            "Все отметки будут сняты, а сохранённый прогресс обнулён. Это действие нельзя отменить.",
            confirm_text="Сбросить",
            cancel_text="Отмена",
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._reset_progress()

    def _notify_copied(self) -> None:
        self.toast.emit("Команда скопирована в буфер обмена", "success")


# ---------------------------------------------------------------------------
# Главное окно
# ---------------------------------------------------------------------------

class MainWindow(QWidget):
    def __init__(self, data: dict, store: ProgressStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.data = data
        self.store = store
        self._current_key = "analogs"

        self.setObjectName("WindowFrame")
        self.setWindowTitle("Win2Lin Helper — переход с Windows на Linux")
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setMinimumSize(1080, 660)
        self._apply_initial_geometry()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.title_bar = TitleBar()
        self.title_bar.minimize_requested.connect(self.showMinimized)
        self.title_bar.maximize_requested.connect(self.toggle_maximized)
        self.title_bar.close_requested.connect(self.close)
        outer.addWidget(self.title_bar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.sidebar = Sidebar(len(data["checklist"]))
        self.sidebar.navigate.connect(self.navigate_to)
        self.sidebar.progress_clicked.connect(lambda: self.navigate_to("checklist"))
        body.addWidget(self.sidebar)

        self.content_host = ContentHost()
        content_layout = QVBoxLayout(self.content_host)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        self.stack = QStackedWidget()
        self.stack.setObjectName("PageStack")
        content_layout.addWidget(self.stack)
        body.addWidget(self.content_host, 1)
        outer.addLayout(body, 1)

        # Страницы
        self.analogs = AnalogPage(data)
        self.terminal = TerminalPage(data)
        self.files = FilesPage(data)
        self.checklist = ChecklistPage(data["checklist"], store)
        self.pages: dict[str, QWidget] = {
            "analogs": self.analogs,
            "terminal": self.terminal,
            "files": self.files,
            "checklist": self.checklist,
        }
        for page in self.pages.values():
            self.stack.addWidget(page)
            page.toast.connect(self.show_toast)

        self.checklist.progressChanged.connect(self.sidebar.set_progress)
        self.sidebar.set_progress(len(self.checklist.done), len(self.checklist.items))

        # Горячие клавиши
        for index, key in enumerate(("analogs", "terminal", "files", "checklist"), start=1):
            shortcut = QShortcut(QKeySequence(f"Ctrl+{index}"), self)
            shortcut.activated.connect(lambda k=key: self.navigate_to(k))
            label = self.sidebar.nav_buttons[key].text()
            self.sidebar.nav_buttons[key].setToolTip(f"{label}  ·  Ctrl+{index}")
        search_shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
        search_shortcut.activated.connect(self._focus_search)

        # Тост и ручка изменения размера
        self.toast = Toast(self)
        self.size_grip = QSizeGrip(self)
        self.size_grip.setFixedSize(16, 16)
        self.size_grip.setStyleSheet("background: transparent;")

        self.navigate_to("analogs")

        # Изменение размера окна без системной рамки: тянем за любой край или угол.
        self._resize_margin = 6
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    # -------------------------------------------------------------- геометрия

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        """Ловит нажатие у края окна и передаёт его оконной системе для ресайза."""
        if (
            event.type() == QEvent.Type.MouseButtonPress
            and event.button() == Qt.MouseButton.LeftButton
            and self.isVisible()
            and not self.isMaximized()
            and not self.isFullScreen()
            and isinstance(watched, QWidget)
            and watched.window() is self
        ):
            local = self.mapFromGlobal(event.globalPosition().toPoint())
            if self.rect().contains(local):
                edges = Qt.Edge(0)
                margin = self._resize_margin
                if local.x() <= margin:
                    edges |= Qt.Edge.LeftEdge
                elif local.x() >= self.width() - margin:
                    edges |= Qt.Edge.RightEdge
                if local.y() <= margin:
                    edges |= Qt.Edge.TopEdge
                elif local.y() >= self.height() - margin:
                    edges |= Qt.Edge.BottomEdge
                if edges:
                    handle = self.windowHandle()
                    if handle is not None and handle.startSystemResize(edges):
                        return True
        return super().eventFilter(watched, event)

    def _apply_initial_geometry(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            self.resize(1360, 860)
            return
        available = screen.availableGeometry()
        width = min(1400, max(1080, available.width() - 64))
        height = min(900, max(660, available.height() - 72))
        self.resize(width, height)
        self.move(
            available.x() + max(0, (available.width() - width) // 2),
            available.y() + max(0, (available.height() - height) // 2),
        )

    def toggle_maximized(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self.title_bar.set_maximized(self.isMaximized())
        if hasattr(self, "size_grip"):
            self.size_grip.setVisible(not self.isMaximized())

    def changeEvent(self, event) -> None:  # noqa: N802
        if event.type() == QEvent.Type.WindowStateChange:
            if hasattr(self, "title_bar"):
                self.title_bar.set_maximized(self.isMaximized())
            if hasattr(self, "size_grip"):
                self.size_grip.setVisible(not self.isMaximized())
        super().changeEvent(event)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "size_grip"):
            self.size_grip.move(self.width() - self.size_grip.width() - 3, self.height() - self.size_grip.height() - 3)
        if hasattr(self, "toast") and self.toast.isVisible():
            self.toast.reposition()

    # --------------------------------------------------------------- навигация

    def navigate_to(self, key: str) -> None:
        page = self.pages.get(key)
        if page is None:
            return
        self._current_key = key
        self.stack.setCurrentWidget(page)
        self.sidebar.set_active(key)

    def _focus_search(self) -> None:
        page = self.stack.currentWidget()
        if hasattr(page, "focus_search"):
            page.focus_search()
            return
        self.navigate_to("analogs")
        self.analogs.focus_search()

    def show_toast(self, message: str, kind: str = "success") -> None:
        self.toast.show_message(message, kind)
