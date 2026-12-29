#!/usr/bin/env python3
"""Win2Lin Helper — настольный гид по переходу с Windows на Linux.

Точка входа: создаёт QApplication, загружает тему, data.json и прогресс,
затем открывает главное окно.
"""

from __future__ import annotations

import sys


def main() -> int:
    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QGuiApplication
        from PyQt6.QtWidgets import QApplication, QMessageBox
    except ImportError:
        print(
            "Win2Lin Helper требует PyQt6.\n"
            "Запустите приложение одной командой:  ./run.sh\n"
            "Или установите зависимость вручную:  pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    # До создания QApplication: корректный дробный масштаб на HiDPI-экранах.
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

    app = QApplication(sys.argv)
    app.setApplicationName("Win2Lin Helper")
    app.setApplicationDisplayName("Win2Lin Helper")
    app.setOrganizationName("Win2Lin")
    app.setDesktopFileName("win2lin-helper")
    app.setStyle("Fusion")

    # Импорты после проверки PyQt6 — чтобы без зависимости выводилась понятная подсказка.
    from storage import DataError, ProgressStore, load_data
    from theme import STYLESHEET, app_icon, init_fonts, make_font
    from ui import MainWindow

    init_fonts()
    app.setFont(make_font(13))
    app.setStyleSheet(STYLESHEET)
    app.setWindowIcon(app_icon(64))

    try:
        data = load_data()
    except DataError as exc:
        QMessageBox.critical(
            None,
            "Win2Lin Helper — ошибка данных",
            "Не удалось загрузить базу знаний.\n\n"
            f"{exc}\n\n"
            "Исправьте файл data.json и запустите приложение снова.",
        )
        return 1

    store = ProgressStore()
    window = MainWindow(data, store)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
