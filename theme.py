"""Тема оформления Win2Lin Helper: цвета, шрифты, иконки и QSS.

Здесь нет бизнес-логики — только визуальный язык приложения в духе
тёмной темы Windows 11: графитовые поверхности, синие акценты и мягкие
скругления.
"""

from __future__ import annotations

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PyQt6.QtSvg import QSvgRenderer

# ---------------------------------------------------------------------------
# Палитра
# ---------------------------------------------------------------------------

COLORS = {
    "bg": "#0b0e14",
    "titlebar": "#0c0f15",
    "sidebar": "#0e1219",
    "surface": "#12171f",
    "card": "#151a22",
    "card_hover": "#1a222e",
    "card_alt": "#10151d",
    "input": "#0d1219",
    "border": "#222b39",
    "border_soft": "#1b2330",
    "border_strong": "#303d52",
    "text": "#eef2f8",
    "text_soft": "#c1ccdb",
    "secondary": "#9aa7ba",
    "muted": "#6e7b90",
    "faint": "#4c586b",
    "accent": "#4f9dff",
    "accent_light": "#8cc2ff",
    "accent_strong": "#2f7bf6",
    "accent_soft": "#1a2c47",
    "accent_border": "#2e5285",
    "success": "#4fe0ad",
    "success_soft": "#17362f",
    "success_border": "#285c50",
    "warning": "#f5b95f",
    "danger": "#ff7b7b",
    "code": "#a8d4ff",
    "code_muted": "#8fa3bf",
    "scroll_handle": "#2b3648",
    "scroll_handle_hover": "#3d4c63",
}

UI_FONT_STACK = ["Inter", "Segoe UI", "Noto Sans", "Liberation Sans", "DejaVu Sans"]
MONO_FONT_STACK = [
    "JetBrains Mono",
    "Cascadia Code",
    "Fira Code",
    "Consolas",
    "Noto Sans Mono",
    "DejaVu Sans Mono",
    "Liberation Mono",
    "Courier New",
]

_ui_family = "Noto Sans"
_mono_family = "JetBrains Mono"


def init_fonts() -> tuple[str, str]:
    """Выбирает лучшие доступные шрифты. Вызывается после создания QApplication."""
    global _ui_family, _mono_family
    families = set(QFontDatabase.families())
    _ui_family = next((f for f in UI_FONT_STACK if f in families), "Sans Serif")
    _mono_family = next((f for f in MONO_FONT_STACK if f in families), "Monospace")
    return _ui_family, _mono_family


def ui_family() -> str:
    return _ui_family


def mono_family() -> str:
    return _mono_family


def make_font(
    size: float,
    weight: QFont.Weight = QFont.Weight.Normal,
    *,
    mono: bool = False,
    spacing: float | None = None,
    italic: bool = False,
) -> QFont:
    """Создаёт QFont с пиксельным размером (так вёрстка одинаково точна на всех DPI)."""
    font = QFont(_mono_family if mono else _ui_family)
    font.setPixelSize(max(1, int(round(size))))
    font.setWeight(weight)
    font.setItalic(italic)
    if spacing is not None:
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    return font


def apply_font(
    widget,
    size: int,
    weight: QFont.Weight = QFont.Weight.Normal,
    *,
    mono: bool = False,
    spacing: float | None = None,
    italic: bool = False,
):
    widget.setFont(make_font(size, weight, mono=mono, spacing=spacing, italic=italic))
    return widget


# ---------------------------------------------------------------------------
# Векторные иконки (набор в стиле Lucide, лицензия ISC)
# ---------------------------------------------------------------------------

ICONS: dict[str, str] = {
    "apps": (
        '<rect x="3" y="3" width="7.5" height="7.5" rx="2"/>'
        '<rect x="13.5" y="3" width="7.5" height="7.5" rx="2"/>'
        '<rect x="3" y="13.5" width="7.5" height="7.5" rx="2"/>'
        '<rect x="13.5" y="13.5" width="7.5" height="7.5" rx="2"/>'
    ),
    "terminal": (
        '<rect x="2.5" y="4" width="19" height="16" rx="3"/>'
        '<path d="m7 9 3.2 3L7 15"/><path d="M12.5 15H17"/>'
    ),
    "folder": (
        '<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5h3.7l2 2.5h7.3A2.5 2.5 0 0 1 21 10v7.5a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5z"/>'
    ),
    "checklist": (
        '<path d="M9.5 6H20"/><path d="M9.5 12H20"/><path d="M9.5 18H20"/>'
        '<path d="m3 6 1.7 1.7L7.5 4.8"/><path d="m3 12 1.7 1.7 2.8-2.9"/>'
        '<path d="m3 18 1.7 1.7 2.8-2.9"/>'
    ),
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/>',
    "copy": (
        '<rect x="8" y="8" width="13" height="13" rx="2.5"/>'
        '<path d="M16 8V6.5A2.5 2.5 0 0 0 13.5 4h-7A2.5 2.5 0 0 0 4 6.5v7A2.5 2.5 0 0 0 6.5 16H8"/>'
    ),
    "check": '<path d="m5 12.5 4.5 4.5L19 6.5"/>',
    "check-circle": '<circle cx="12" cy="12" r="9.5"/><path d="m7.5 12.3 3 3 6-6.5"/>',
    "circle": '<circle cx="12" cy="12" r="9.5"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "minus": '<path d="M5 12h14"/>',
    "square": '<rect x="5" y="5" width="14" height="14" rx="1.8"/>',
    "restore": (
        '<rect x="4.5" y="8.5" width="11" height="11" rx="2"/>'
        '<path d="M8.5 8.5v-2A2.5 2.5 0 0 1 11 4h6.5A2.5 2.5 0 0 1 20 6.5V13a2.5 2.5 0 0 1-2.5 2.5h-2"/>'
    ),
    "arrow-right": '<path d="M4 12h15"/><path d="m13 6 6 6-6 6"/>',
    "chevron-right": '<path d="m9 5 7 7-7 7"/>',
    "chevron-down": '<path d="m5 9 7 7 7-7"/>',
    "refresh": (
        '<path d="M3.5 12a8.5 8.5 0 1 0 2.7-6.2L3 8.5"/>'
        '<path d="M3 3.5v5h5"/>'
    ),
    "info": '<circle cx="12" cy="12" r="9.5"/><path d="M12 11v5.5"/><path d="M12 7.5h.01"/>',
    "alert": (
        '<path d="M10.3 4.2 2.9 17a2 2 0 0 0 1.7 3h14.8a2 2 0 0 0 1.7-3L13.7 4.2a2 2 0 0 0-3.4 0Z"/>'
        '<path d="M12 9v4.5"/><path d="M12 16.8h.01"/>'
    ),
    "lightbulb": (
        '<path d="M9 18h6"/><path d="M10 21h4"/>'
        '<path d="M8.3 14.7a6.5 6.5 0 1 1 7.4 0c-.8.6-1.3 1.4-1.5 2.3h-4.4c-.2-.9-.7-1.7-1.5-2.3Z"/>'
    ),
    "windows": (
        '<path d="M3.5 4.8 11 3.7v8H3.5zM12.6 3.5 20.5 2.4v9.3h-7.9zM3.5 12.7H11v8l-7.5-1.1zM12.6 12.7h7.9v9.3l-7.9-1.1z" '
        'fill="{c}" stroke="none"/>'
    ),
    "linux": (
        '<path d="M9.2 9.2c0-3 1.1-5.2 2.8-5.2s2.8 2.2 2.8 5.2c0 1.6.8 2.6 1.9 4.1 1.1 1.5 1.6 3 1.1 4.3-.7 1.8-3.3 2.9-5.8 2.9s-5.1-1.1-5.8-2.9c-.5-1.3 0-2.8 1.1-4.3 1.1-1.5 1.9-2.5 1.9-4.1Z"/>'
        '<circle cx="10.6" cy="8.4" r=".7" fill="{c}" stroke="none"/><circle cx="13.4" cy="8.4" r=".7" fill="{c}" stroke="none"/>'
        '<path d="M10.7 10.6c.7.7 1.9.7 2.6 0"/><path d="M7.4 17.2c-.9.3-1.7.9-1.9 1.8"/>'
        '<path d="M16.6 17.2c.9.3 1.7.9 1.9 1.8"/>'
    ),
    "drive": (
        '<path d="M5.2 11.2 7.8 6a2 2 0 0 1 1.8-1.2h4.8A2 2 0 0 1 16.2 6l2.6 5.2"/>'
        '<rect x="3" y="11.2" width="18" height="7.3" rx="2.2"/>'
        '<path d="M7 14.9h.01"/><path d="M10.5 14.9h.01"/>'
    ),
    "home": (
        '<path d="M3.5 10.7 12 3.2l8.5 7.5"/>'
        '<path d="M5.5 9.6V20h13V9.6"/><path d="M9.5 20v-6h5v6"/>'
    ),
    "desktop": (
        '<rect x="2.5" y="4" width="19" height="13" rx="2.5"/>'
        '<path d="M8 21h8"/><path d="M12 17v4"/>'
    ),
    "document": (
        '<path d="M14 2.8H7a2 2 0 0 0-2 2v14.4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7.8z"/>'
        '<path d="M14 2.8v5h5"/><path d="M8.8 13h6.4"/><path d="M8.8 17h6.4"/>'
    ),
    "download": (
        '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M4 20h16"/>'
    ),
    "package": (
        '<path d="m12 2.6 8.5 4.7v9.4L12 21.4l-8.5-4.7V7.3z"/>'
        '<path d="M3.7 7.5 12 12.1l8.3-4.6"/><path d="M12 12.1v9.3"/>'
        '<path d="m7.8 5.1 8.4 4.7"/>'
    ),
    "sliders": (
        '<path d="M4 6h8"/><path d="M17 6h3"/><circle cx="14.5" cy="6" r="2.2"/>'
        '<path d="M4 12h3"/><path d="M12 12h8"/><circle cx="9.5" cy="12" r="2.2"/>'
        '<path d="M4 18h8"/><path d="M17 18h3"/><circle cx="14.5" cy="18" r="2.2"/>'
    ),
    "gamepad": (
        '<path d="M7 8h10a5 5 0 0 1 4.4 7.3l-.9 2a2.3 2.3 0 0 1-3.8.7L14.4 16H9.6l-2.3 2a2.3 2.3 0 0 1-3.8-.7l-.9-2A5 5 0 0 1 7 8Z"/>'
        '<path d="M8 11.2v3.6"/><path d="M6.2 13h3.6"/><path d="M15.3 12h.01"/><path d="M17.6 14h.01"/>'
    ),
    "trash": (
        '<path d="M4 7h16"/><path d="M9 7V4.5h6V7"/>'
        '<path d="m6.5 7 .8 12.2a2 2 0 0 0 2 1.8h5.4a2 2 0 0 0 2-1.8L17.5 7"/>'
        '<path d="M10 11v5.5"/><path d="M14 11v5.5"/>'
    ),
    "cpu": (
        '<rect x="6" y="6" width="12" height="12" rx="2.2"/>'
        '<rect x="9.5" y="9.5" width="5" height="5" rx="1"/>'
        '<path d="M9 2.5V6"/><path d="M15 2.5V6"/><path d="M9 18v3.5"/><path d="M15 18v3.5"/>'
        '<path d="M2.5 9H6"/><path d="M2.5 15H6"/><path d="M18 9h3.5"/><path d="M18 15h3.5"/>'
    ),
    "image": (
        '<rect x="3" y="4" width="18" height="16" rx="3"/>'
        '<circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-4.5-4.5L6 20"/>'
    ),
    "archive": (
        '<rect x="3" y="4" width="18" height="5" rx="1.6"/>'
        '<path d="M5 9v9a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9"/><path d="M10 13h4"/>'
    ),
    "globe": (
        '<circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19"/>'
        '<path d="M12 2.5a14.5 14.5 0 0 1 0 19"/><path d="M12 2.5a14.5 14.5 0 0 0 0 19"/>'
    ),
    "shield": (
        '<path d="M12 2.5 4 5.5v6c0 5 3.4 8.6 8 10.1 4.6-1.5 8-5.1 8-10.1v-6z"/>'
        '<path d="m8.5 12 2.5 2.5 4.5-5"/>'
    ),
    "clock": '<circle cx="12" cy="12" r="9.5"/><path d="M12 7v5.5l3.5 2"/>',
    "sparkles": (
        '<path d="m11 3 1.7 5 5 1.7-5 1.7L11 16.4l-1.7-5-5-1.7 5-1.7z"/>'
        '<path d="M18.5 15v4"/><path d="M16.5 17h4"/>'
    ),
    "layers": (
        '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 12.5 9 5 9-5"/><path d="m3 17 9 5 9-5"/>'
    ),
    "external": (
        '<path d="M14 4h6v6"/><path d="M20 4 10.5 13.5"/>'
        '<path d="M19 14v4.5a2 2 0 0 1-2 2H5.5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2H10"/>'
    ),
    "list": (
        '<path d="M8.5 6H20"/><path d="M8.5 12H20"/><path d="M8.5 18H20"/>'
        '<path d="M3.8 6h.01"/><path d="M3.8 12h.01"/><path d="M3.8 18h.01"/>'
    ),
    "mouse-pointer": (
        '<path d="m5 3 14 8-6.2 1.6L10 19z"/>'
    ),
}


def icon_pixmap(name: str, color: str, size: int = 20, stroke: float = 1.8) -> QPixmap:
    """Рисует SVG-иконку в нужном цвете и размере (с запасом под HiDPI)."""
    body = ICONS.get(name, ICONS["circle"]).replace("{c}", color)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    dpr = 2
    pixmap = QPixmap(size * dpr, size * dpr)
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pixmap


def icon(name: str, color: str | None = None, size: int = 20, stroke: float = 1.8) -> QIcon:
    return QIcon(icon_pixmap(name, color or COLORS["secondary"], size, stroke))


def brand_pixmap(size: int = 36) -> QPixmap:
    """Логотип приложения: сине-голубой знак с буквой W и зелёной точкой."""
    dpr = 2
    pixmap = QPixmap(size * dpr, size * dpr)
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    rect = QRectF(0, 0, size, size)
    radius = size * 0.29
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    gradient = QLinearGradient(0, 0, size, size)
    gradient.setColorAt(0.0, QColor("#2f6df6"))
    gradient.setColorAt(0.55, QColor("#3f8dff"))
    gradient.setColorAt(1.0, QColor("#63c5ff"))
    p.fillPath(path, gradient)

    # Мягкий блик сверху
    gloss = QLinearGradient(0, 0, 0, size * 0.55)
    gloss.setColorAt(0.0, QColor(255, 255, 255, 38))
    gloss.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.save()
    p.setClipPath(path)
    p.fillRect(QRectF(0, 0, size, size * 0.55), gloss)
    p.restore()

    # Буква W
    font = QFont(_ui_family)
    font.setPixelSize(int(size * 0.52))
    font.setWeight(QFont.Weight.Black)
    p.setFont(font)
    p.setPen(QColor("#ffffff"))
    p.drawText(QRectF(-size * 0.02, -size * 0.06, size * 0.9, size * 0.9), Qt.AlignmentFlag.AlignCenter, "W")

    # Зелёная точка-индикатор «перехода»
    dot = size * 0.19
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#15251f"))
    p.drawEllipse(QRectF(size - dot - size * 0.09, size - dot - size * 0.09, dot + size * 0.07, dot + size * 0.07))
    p.setBrush(QColor("#5ff0bd"))
    p.drawEllipse(QRectF(size - dot - size * 0.065, size - dot - size * 0.065, dot, dot))
    p.end()
    return pixmap


def app_icon(size: int = 64) -> QIcon:
    """Иконка окна для панели задач и заголовка."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), size * 0.24, size * 0.24)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#2f6df6"))
    grad.setColorAt(0.55, QColor("#3f8dff"))
    grad.setColorAt(1.0, QColor("#63c5ff"))
    p.fillPath(path, grad)
    font = QFont(_ui_family)
    font.setPixelSize(int(size * 0.56))
    font.setWeight(QFont.Weight.Black)
    p.setFont(font)
    p.setPen(QColor("#ffffff"))
    p.drawText(QRectF(-size * 0.02, -size * 0.04, size * 0.9, size * 0.88), Qt.AlignmentFlag.AlignCenter, "W")
    dot = size * 0.18
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#5ff0bd"))
    p.drawEllipse(QRectF(size - dot - size * 0.1, size - dot - size * 0.1, dot, dot))
    p.end()
    return QIcon(pm)


# ---------------------------------------------------------------------------
# Глобальная таблица стилей
# ---------------------------------------------------------------------------

STYLESHEET = f"""
* {{
    outline: 0;
}}

QWidget {{
    color: {COLORS["text"]};
}}

QMainWindow, QDialog {{
    background: {COLORS["bg"]};
}}

QToolTip {{
    background-color: #1a2230;
    color: {COLORS["text"]};
    border: 1px solid {COLORS["border_strong"]};
    padding: 6px 9px;
    border-radius: 6px;
}}

QWidget#WindowFrame {{
    background: {COLORS["bg"]};
    border: 1px solid {COLORS["border"]};
}}

/* ----------------------------- Заголовок окна ---------------------------- */

QFrame#TitleBar {{
    background: {COLORS["titlebar"]};
    border-bottom: 1px solid {COLORS["border_soft"]};
}}

QLabel#AppTitle {{
    color: {COLORS["text"]};
}}

QLabel#TitleHint {{
    color: {COLORS["muted"]};
}}

QLabel#VersionPill {{
    background: #151e2c;
    border: 1px solid #24344c;
    border-radius: 8px;
    color: #8fb8f0;
    padding: 2px 7px;
}}

QPushButton#WinBtn, QPushButton#WinClose {{
    background: transparent;
    border: none;
    border-radius: 0px;
}}

QPushButton#WinBtn:hover {{
    background: #1b2330;
}}

QPushButton#WinBtn:pressed {{
    background: #242f40;
}}

QPushButton#WinClose:hover {{
    background: #e5484d;
}}

QPushButton#WinClose:pressed {{
    background: #c93b40;
}}

/* -------------------------------- Сайдбар -------------------------------- */

QFrame#Sidebar {{
    background: {COLORS["sidebar"]};
    border-right: 1px solid {COLORS["border_soft"]};
}}

QLabel#SidebarEyebrow {{
    color: #6ea9f5;
}}

QLabel#SidebarTitle {{
    color: {COLORS["text"]};
}}

QLabel#SidebarSubtitle {{
    color: {COLORS["secondary"]};
}}

QLabel#SidebarSection {{
    color: {COLORS["muted"]};
}}

QPushButton#NavButton {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 10px;
    color: #a7b3c6;
    text-align: left;
    padding: 11px 12px 11px 12px;
}}

QPushButton#NavButton:hover {{
    background: #141b26;
    color: {COLORS["text"]};
}}

QPushButton#NavButton[active="true"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 #1a2f4f, stop:1 #152238);
    border: 1px solid #29466f;
    border-left: 3px solid #5aa7ff;
    color: #ffffff;
    padding-left: 10px;
}}

QFrame#SidebarProgress {{
    background: #121924;
    border: 1px solid {COLORS["border"]};
    border-radius: 14px;
}}

QFrame#SidebarProgress:hover {{
    background: #141d2b;
    border-color: #33455f;
}}

QLabel#SidebarProgressTitle {{
    color: {COLORS["text"]};
}}

QLabel#SidebarProgressCount {{
    color: #8cc2ff;
}}

QLabel#SidebarProgressMeta {{
    color: {COLORS["muted"]};
}}

QLabel#SidebarLink {{
    color: #7db8ff;
}}

QProgressBar#SidebarProgressBar {{
    background: #0b1018;
    border: none;
    border-radius: 3px;
    min-height: 6px;
    max-height: 6px;
}}

QProgressBar#SidebarProgressBar::chunk {{
    border-radius: 3px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3b82f6, stop:1 #5cc8ff);
}}

QLabel#SidebarFooter {{
    color: {COLORS["muted"]};
}}

/* ------------------------------ Контент ---------------------------------- */

QFrame#ContentHost {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 #0d1118, stop:0.5 #0c1016, stop:1 #0d1119);
}}

QLabel#PageTitle {{
    color: {COLORS["text"]};
}}

QLabel#PageSubtitle {{
    color: {COLORS["secondary"]};
}}

QLabel#SectionTitle {{
    color: {COLORS["text"]};
}}

QLabel#MutedText {{
    color: {COLORS["muted"]};
}}

QLabel#SecondaryText {{
    color: {COLORS["secondary"]};
}}

QLabel#CountBadge {{
    background: #141b26;
    border: 1px solid {COLORS["border"]};
    border-radius: 14px;
    color: #9fb0c8;
    padding: 6px 12px;
}}

/* ------------------------------ Поиск и чипы ----------------------------- */

QFrame#SearchBar {{
    background: #10161f;
    border: 1px solid #263244;
    border-radius: 13px;
}}

QFrame#SearchBar[focused="true"] {{
    background: #111925;
    border: 1px solid #4f8fe8;
}}

QLineEdit#SearchInput {{
    background: transparent;
    border: none;
    color: {COLORS["text"]};
    selection-background-color: #2f6fd0;
    selection-color: #ffffff;
}}

QLabel#KeyHint {{
    background: #18212f;
    border: 1px solid #2a384d;
    border-radius: 7px;
    color: #8798b1;
    padding: 3px 7px;
}}

QPushButton#Chip {{
    background: #121821;
    border: 1px solid #232e3e;
    border-radius: 16px;
    color: #9eacbf;
    padding: 6px 14px;
}}

QPushButton#Chip:hover {{
    background: #182231;
    border-color: #33465f;
    color: {COLORS["text"]};
}}

QPushButton#Chip[active="true"] {{
    background: #1a3355;
    border-color: #3a6db0;
    color: #e2f0ff;
}}

QPushButton#QuickChip {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 9px;
    color: #8ea1bd;
    padding: 3px 7px;
}}

QPushButton#QuickChip:hover {{
    background: #162131;
    border-color: #273952;
    color: #b9d8ff;
}}

/* ------------------------------ Кнопки ----------------------------------- */

QPushButton#PrimaryButton {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3f8cff, stop:1 #2f76ec);
    border: 1px solid #5a9cff;
    border-radius: 10px;
    color: #ffffff;
    padding: 9px 16px;
}}

QPushButton#PrimaryButton:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #58a0ff, stop:1 #3c83f5);
}}

QPushButton#PrimaryButton:pressed {{
    background: #2a6ad6;
}}

QPushButton#GhostButton {{
    background: #131a24;
    border: 1px solid #273346;
    border-radius: 10px;
    color: #c5d1e2;
    padding: 9px 14px;
}}

QPushButton#GhostButton:hover {{
    background: #1a2433;
    border-color: #3a4c66;
    color: #ffffff;
}}

QPushButton#GhostButton:pressed {{
    background: #111924;
}}

QPushButton#GhostButton:disabled {{
    background: #10151d;
    border-color: #1d2633;
    color: #536075;
}}

QPushButton#DangerButton {{
    background: #3b2127;
    border: 1px solid #6a3540;
    border-radius: 10px;
    color: #ffd9dd;
    padding: 9px 16px;
}}

QPushButton#DangerButton:hover {{
    background: #502a32;
    border-color: #8b4451;
}}

QPushButton#CopyButton {{
    background: #1d3a61;
    border: 1px solid #36649f;
    border-radius: 9px;
    color: #eaf4ff;
    padding: 9px 14px;
}}

QPushButton#CopyButton:hover {{
    background: #264c7e;
    border-color: #5186c8;
}}

QPushButton#CopyButton:pressed {{
    background: #193252;
}}

QPushButton#CopyButton[copied="true"] {{
    background: #173a32;
    border-color: #2e6d5e;
    color: #9af2d5;
}}

QPushButton#CopyIconButton {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
}}

QPushButton#CopyIconButton:hover {{
    background: #1c2c44;
    border-color: #2f4b70;
}}

QPushButton#CopyIconButton:pressed {{
    background: #142238;
}}

QPushButton#CopyIconButton[copied="true"] {{
    background: #173a32;
    border-color: #2e6d5e;
}}

QPushButton#IconButton {{
    background: transparent;
    border: none;
    border-radius: 8px;
}}

QPushButton#IconButton:hover {{
    background: #1e2836;
}}

/* ------------------------------ Скроллбары ------------------------------- */

QScrollArea {{
    background: transparent;
    border: none;
}}

QScrollArea > QWidget > QWidget {{
    background: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px 1px 2px 1px;
}}

QScrollBar::handle:vertical {{
    background: {COLORS["scroll_handle"]};
    border-radius: 4px;
    min-height: 36px;
}}

QScrollBar::handle:vertical:hover {{
    background: {COLORS["scroll_handle_hover"]};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
    background: transparent;
}}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}

/* ------------------------------ Аналоги ---------------------------------- */

QFrame#ResultsPanel {{
    background: #10151d;
    border: 1px solid {COLORS["border"]};
    border-radius: 15px;
}}

QFrame#ResultItem {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 11px;
}}

QFrame#ResultItem:hover {{
    background: #151d29;
}}

QFrame#ResultItem[selected="true"] {{
    background: #17273f;
    border: 1px solid #2c5082;
}}

QFrame#AltCard {{
    background: #131922;
    border: 1px solid #222c3b;
    border-radius: 14px;
}}

QFrame#AltCard[primary="true"] {{
    background: #141c28;
    border: 1px solid #2a4369;
}}

QFrame#AltCard:hover {{
    border-color: #33465f;
}}

QFrame#AltCard[primary="true"]:hover {{
    border-color: #3b5e93;
}}

QLabel#PrimaryBadge {{
    background: #1b3659;
    border: 1px solid #315a91;
    border-radius: 9px;
    color: #a8d0ff;
    padding: 2px 8px;
}}

QLabel#LicenseBadge {{
    background: #16251f;
    border: 1px solid #27473e;
    border-radius: 9px;
    color: #8fe0c3;
    padding: 2px 8px;
}}

QLabel#LicenseBadgeFree {{
    background: #1c2432;
    border: 1px solid #2e3d54;
    border-radius: 9px;
    color: #b7c8e2;
    padding: 2px 8px;
}}

QLabel#CategoryBadge {{
    background: #172131;
    border: 1px solid #293a53;
    border-radius: 9px;
    color: #9fc3f5;
    padding: 3px 9px;
}}

QFrame#CommandBox {{
    background: #0c1118;
    border: 1px solid #202b3b;
    border-radius: 11px;
}}

QLabel#CommandLabel {{
    color: {COLORS["muted"]};
}}

QLabel#CommandText {{
    color: {COLORS["code"]};
}}

QLabel#NoteText {{
    color: #c7a76a;
}}

QLabel#AltTagline {{
    color: #a9c8f5;
}}

QLabel#DetailDescription {{
    color: #b3bfd1;
}}

QLabel#AltDescription {{
    color: #a6b3c6;
}}

/* ------------------------------ Терминал --------------------------------- */

QFrame#TableHeader {{
    background: transparent;
}}

QLabel#TableHeaderLabel {{
    color: {COLORS["muted"]};
}}

QFrame#CheatRow {{
    background: #111720;
    border: 1px solid #1f2937;
    border-radius: 12px;
}}

QFrame#CheatRow:hover {{
    background: #151e2a;
    border-color: #2c3b51;
}}

QLabel#RowAction {{
    color: {COLORS["text"]};
}}

QLabel#RowWindows {{
    color: #b3bfd2;
}}

QFrame#InlineCommand {{
    background: #0b1118;
    border: 1px solid #1e2a3a;
    border-radius: 9px;
}}

QFrame#InlineCommand[accent="true"] {{
    background: #0d1622;
    border-color: #223a58;
}}

QLabel#InlineCommandText {{
    color: {COLORS["code"]};
}}

QLabel#InlineWindowsText {{
    color: #a9b6ca;
}}

QLabel#RowNote {{
    color: #8391a7;
}}

QFrame#TipBanner {{
    background: #101a26;
    border: 1px solid #22364f;
    border-radius: 11px;
}}

QLabel#TipText {{
    color: #a9bfdb;
}}

/* ---------------------------- Файловая система --------------------------- */

QFrame#HeroCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 #172741, stop:0.55 #131d2e, stop:1 #121923);
    border: 1px solid #2a4267;
    border-radius: 17px;
}}

QLabel#HeroTitle {{
    color: #ffffff;
}}

QLabel#HeroText {{
    color: #b9cbe3;
}}

QFrame#RuleCard {{
    background: #121821;
    border: 1px solid #212b3a;
    border-radius: 12px;
}}

QLabel#RuleToken {{
    color: #8cc2ff;
}}

QLabel#RuleTitle {{
    color: {COLORS["text"]};
}}

QLabel#RuleText {{
    color: {COLORS["muted"]};
}}

QFrame#MappingRow {{
    background: #121821;
    border: 1px solid #202a38;
    border-radius: 13px;
}}

QFrame#MappingRow:hover {{
    background: #151d28;
    border-color: #2e3e55;
}}

QLabel#WinPath {{
    color: #d7e0ed;
}}

QLabel#LinPath {{
    color: #9dcdff;
}}

QLabel#MappingLabel {{
    color: {COLORS["muted"]};
}}

QLabel#MappingNote {{
    color: #a5b2c5;
}}

QLabel#MappingExplanation {{
    color: #8d9bb0;
}}

QLabel#ArrowCircle {{
    background: #172231;
    border: 1px solid #283a53;
    border-radius: 15px;
}}

QFrame#StorageCard {{
    background: #121821;
    border: 1px solid #212b39;
    border-radius: 14px;
}}

QLabel#StorageTitle {{
    color: {COLORS["text"]};
}}

QLabel#StorageText {{
    color: #a1aec1;
}}

QLabel#InlineCode {{
    background: #0c121a;
    border: 1px solid #1f2b3b;
    border-radius: 6px;
    color: #9dcdff;
    padding: 3px 7px;
}}

/* ------------------------------ Чек-лист --------------------------------- */

QFrame#HeroProgressCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 #172640, stop:0.6 #131c2b, stop:1 #121821);
    border: 1px solid #2a4164;
    border-radius: 17px;
}}

QLabel#ProgressHeroTitle {{
    color: #ffffff;
}}

QLabel#ProgressHeroText {{
    color: #b4c5dc;
}}

QLabel#ProgressHeroMeta {{
    color: #8ea5c4;
}}

QProgressBar#HeroProgress {{
    background: #0c121a;
    border: none;
    border-radius: 5px;
    min-height: 10px;
    max-height: 10px;
}}

QProgressBar#HeroProgress::chunk {{
    border-radius: 5px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3b82f6, stop:1 #62d2ff);
}}

QFrame#CheckItem {{
    background: #121821;
    border: 1px solid #212b39;
    border-radius: 14px;
}}

QFrame#CheckItem:hover {{
    border-color: #2e3e55;
    background: #141b25;
}}

QFrame#CheckItem[done="true"] {{
    background: #101a1c;
    border-color: #20423d;
}}

QLabel#CheckMeta {{
    color: {COLORS["muted"]};
}}

QLabel#CheckTitle {{
    color: {COLORS["text"]};
}}

QLabel#CheckTitle[done="true"] {{
    color: #a9c4c0;
}}

QLabel#CheckDescription {{
    color: #9ba9bd;
}}

QLabel#CheckTime {{
    background: #171f2b;
    border: 1px solid #273447;
    border-radius: 9px;
    color: #94a6bf;
    padding: 3px 9px;
}}

QLabel#CheckCommandLabel {{
    color: {COLORS["muted"]};
}}

QFrame#CheckCommandBox {{
    background: #0c1118;
    border: 1px solid #1e2939;
    border-radius: 9px;
}}

QFrame#CheckCommandBox[done="true"] {{
    background: #0b1215;
    border-color: #1b3030;
}}

QLabel#CheckCommandText {{
    color: {COLORS["code"]};
}}

/* ------------------------------ Диалоги и тосты -------------------------- */

QFrame#DialogCard {{
    background: #141a24;
    border: 1px solid #2e3c52;
    border-radius: 16px;
}}

QLabel#DialogTitle {{
    color: {COLORS["text"]};
}}

QLabel#DialogText {{
    color: {COLORS["secondary"]};
}}

QFrame#Toast {{
    background: #172724;
    border: 1px solid #2d5c51;
    border-radius: 12px;
}}

QFrame#Toast[kind="error"] {{
    background: #2b1e1d;
    border: 1px solid #66443c;
}}

QLabel#ToastText {{
    color: #dff8f1;
}}

QMessageBox {{
    background: #121821;
}}

QMessageBox QLabel {{
    color: #eef2f8;
}}

QMessageBox QPushButton {{
    background: #1d3a61;
    border: 1px solid #36649f;
    border-radius: 8px;
    color: #eaf4ff;
    padding: 7px 18px;
    min-width: 80px;
}}

QMessageBox QPushButton:hover {{
    background: #264c7e;
}}
"""
