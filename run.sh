#!/usr/bin/env bash
# Запуск Win2Lin Helper одной командой.
# Если установлен uv — PyQt6 подтянется автоматически во временное окружение.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

if command -v uv >/dev/null 2>&1; then
    exec uv run --quiet --with 'PyQt6>=6.6,<7' python main.py "$@"
fi

if python3 -c 'import PyQt6' >/dev/null 2>&1; then
    exec python3 main.py "$@"
fi

cat >&2 <<'EOF'
Не найдены ни uv, ни PyQt6.

Установите один из вариантов:
  1) uv (рекомендуется):  curl -LsSf https://astral.sh/uv/install.sh | sh
     затем снова запустите:  ./run.sh
  2) PyQt6 вручную:       python3 -m pip install -r requirements.txt
     затем:                 python3 main.py
EOF
exit 1
