"""Загрузка базы знаний и сохранение прогресса Win2Lin Helper."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


def _bundle_dir() -> Path:
    """Папка с ресурсами: рядом с исходниками или внутри сборки PyInstaller."""
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


BASE_DIR = _bundle_dir()
DATA_FILE = BASE_DIR / "data.json"


class DataError(RuntimeError):
    """Понятная ошибка в data.json, которую можно показать пользователю."""


def default_state_path() -> Path:
    """Путь к файлу прогресса.

    Linux: ~/.local/share/win2lin-helper/progress.json
    Windows: %LOCALAPPDATA%\\Win2Lin-Helper\\progress.json
    """
    # Переменные окружения удобны для тестов и переносимых сборок.
    override = os.environ.get("WIN2LIN_HELPER_STATE") or os.environ.get("WIN2LIN_STATE_FILE")
    if override:
        return Path(override).expanduser()

    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            base = Path(local_app_data)
        else:
            base = Path.home() / "AppData" / "Local"
        return base / "Win2Lin-Helper" / "progress.json"

    xdg_data_home = os.environ.get("XDG_DATA_HOME")
    if xdg_data_home:
        base = Path(xdg_data_home).expanduser()
    else:
        base = Path.home() / ".local" / "share"
    return base / "win2lin-helper" / "progress.json"


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise DataError(message)


def _validate(data: Any) -> dict[str, Any]:
    _require(isinstance(data, dict), "Корень файла должен быть объектом JSON.")

    for key in ("categories", "apps", "terminal_categories", "terminal", "filesystem", "checklist"):
        _require(key in data, f"В data.json нет обязательного раздела «{key}».")
        if key != "filesystem":
            _require(isinstance(data[key], list) and data[key], f"Раздел «{key}» должен быть непустым списком.")

    # Категории и приложения
    categories = data["categories"]
    category_ids: set[str] = set()
    for index, category in enumerate(categories, start=1):
        _require(isinstance(category, dict), f"Категория №{index} должна быть объектом.")
        for field in ("id", "name", "color"):
            _require(bool(category.get(field)), f"У категории №{index} не заполнено поле «{field}».")
        _require(category["id"] not in category_ids, f"Категория «{category['id']}» указана дважды.")
        category_ids.add(category["id"])

    apps = data["apps"]
    app_ids: set[str] = set()
    for index, app in enumerate(apps, start=1):
        _require(isinstance(app, dict), f"Программа №{index} должна быть объектом.")
        for field in ("id", "windows_name", "short_name", "summary", "category", "monogram"):
            _require(bool(app.get(field)), f"У программы №{index} не заполнено поле «{field}».")
        _require(app["id"] not in app_ids, f"Программа с id «{app['id']}» указана дважды.")
        app_ids.add(app["id"])
        _require(app["category"] in category_ids, f"У программы «{app['id']}» неизвестная категория «{app['category']}».")
        _require(isinstance(app.get("aliases"), list), f"У программы «{app['id']}» поле aliases должно быть списком.")
        alternatives = app.get("alternatives")
        _require(isinstance(alternatives, list) and alternatives, f"У программы «{app['id']}» нет ни одного аналога.")
        for alt in alternatives:
            for field in ("name", "monogram", "tagline", "description", "license", "package_manager", "command"):
                _require(isinstance(alt, dict) and bool(alt.get(field)), f"У аналога программы «{app['id']}» не заполнено поле «{field}».")

    # Терминал
    terminal_category_ids: set[str] = set()
    for index, category in enumerate(data["terminal_categories"], start=1):
        _require(isinstance(category, dict) and category.get("id") and category.get("name"), f"Категория терминала №{index} заполнена не полностью.")
        terminal_category_ids.add(category["id"])
    _require("all" in terminal_category_ids, "В terminal_categories нужна категория с id «all».")
    row_ids: set[str] = set()
    for index, row in enumerate(data["terminal"], start=1):
        _require(isinstance(row, dict), f"Команда терминала №{index} должна быть объектом.")
        for field in ("id", "category", "action", "windows", "linux"):
            _require(bool(row.get(field)), f"У команды терминала №{index} не заполнено поле «{field}».")
        _require(row["id"] not in row_ids, f"Команда с id «{row['id']}» указана дважды.")
        row_ids.add(row["id"])
        _require(row["category"] in terminal_category_ids, f"У команды «{row['id']}» неизвестная категория «{row['category']}».")

    # Файловая система
    filesystem = data["filesystem"]
    _require(isinstance(filesystem, dict), "Раздел filesystem должен быть объектом.")
    for key in ("hero", "rules", "map", "storage"):
        _require(key in filesystem, f"В разделе filesystem нет ключа «{key}».")
    _require(isinstance(filesystem["rules"], list) and filesystem["rules"], "Список правил файловой системы пуст.")
    _require(isinstance(filesystem["map"], list) and filesystem["map"], "Карта папок пуста.")
    _require(isinstance(filesystem["storage"], list) and filesystem["storage"], "Карточки хранения пусты.")
    for index, row in enumerate(filesystem["map"], start=1):
        for field in ("id", "icon", "windows", "windows_label", "linux", "linux_label", "copy", "explanation"):
            _require(isinstance(row, dict) and bool(row.get(field)), f"В карте папок запись №{index} не содержит поле «{field}».")
    for index, card in enumerate(filesystem["storage"], start=1):
        for field in ("id", "icon", "color", "title", "text", "paths"):
            _require(isinstance(card, dict) and bool(card.get(field)), f"Карточка «Куда что сохраняется» №{index} не содержит поле «{field}».")
        for path in card["paths"]:
            _require(isinstance(path, dict) and path.get("label") and path.get("value"), f"В карточке «{card['title']}» путь заполнен не полностью.")

    # Чек-лист
    checklist_ids: set[str] = set()
    for index, item in enumerate(data["checklist"], start=1):
        _require(isinstance(item, dict), f"Пункт чек-листа №{index} должен быть объектом.")
        for field in ("id", "category", "title", "description", "time", "commands"):
            _require(bool(item.get(field)), f"У пункта чек-листа №{index} не заполнено поле «{field}».")
        _require(item["id"] not in checklist_ids, f"Пункт чек-листа с id «{item['id']}» указан дважды.")
        checklist_ids.add(item["id"])
        _require(isinstance(item["commands"], list), f"У пункта «{item['id']}» поле commands должно быть списком.")
        for command in item["commands"]:
            _require(isinstance(command, dict) and command.get("label") and command.get("command"), f"У пункта «{item['id']}» команда заполнена не полностью.")

    return data


def load_data(path: Path | None = None) -> dict[str, Any]:
    """Читает и проверяет data.json. При ошибке выбрасывает DataError с понятным текстом."""
    source = Path(path) if path is not None else DATA_FILE
    try:
        raw = source.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise DataError(f"Файл не найден: {source}") from exc
    except OSError as exc:
        raise DataError(f"Не удалось прочитать файл {source}: {exc}") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise DataError(f"Некорректный JSON в {source.name}: строка {exc.lineno}, столбец {exc.colno} ({exc.msg}).") from exc

    return _validate(data)


class ProgressStore:
    """Хранит отметки чек-листа в небольшом JSON-файле в домашней папке пользователя."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path is not None else default_state_path()

    def load(self, valid_ids: Iterable[str] | None = None) -> set[str]:
        """Возвращает множество выполненных id. Повреждённый файл не роняет приложение."""
        try:
            raw = self.path.read_text(encoding="utf-8")
            payload = json.loads(raw)
        except (FileNotFoundError, OSError, json.JSONDecodeError, ValueError):
            return set()

        completed = payload.get("completed", []) if isinstance(payload, dict) else []
        if not isinstance(completed, list):
            return set()
        result = {str(item) for item in completed}
        if valid_ids is not None:
            result &= set(valid_ids)
        return result

    def save(self, completed: Iterable[str]) -> Path:
        """Атомарно сохраняет прогресс и возвращает путь к файлу."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "app": "Win2Lin Helper",
            "completed": sorted(set(completed)),
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

        fd, temp_name = tempfile.mkstemp(prefix=".progress-", suffix=".tmp", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.path)
        except Exception:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise
        return self.path
