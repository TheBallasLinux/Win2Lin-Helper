@echo off
rem Win2Lin Helper - launcher for Windows.
rem Checks Python, creates .venv, installs requirements and starts main.py via pythonw.
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

set "VENV_PYTHON=.venv\Scripts\python.exe"
set "VENV_PYTHONW=.venv\Scripts\pythonw.exe"

if exist "%VENV_PYTHON%" goto :check_deps

rem --- Ищем Python 3.10+ для создания виртуального окружения ---
set "BOOTSTRAP="
where py >nul 2>&1
if not errorlevel 1 set "BOOTSTRAP=py -3"

if not defined BOOTSTRAP (
    where python >nul 2>&1
    if not errorlevel 1 set "BOOTSTRAP=python"
)
if not defined BOOTSTRAP (
    where python3 >nul 2>&1
    if not errorlevel 1 set "BOOTSTRAP=python3"
)
if not defined BOOTSTRAP goto :no_python

%BOOTSTRAP% -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 goto :old_python

echo [Win2Lin Helper] Создаю виртуальное окружение .venv...
%BOOTSTRAP% -m venv ".venv"
if errorlevel 1 goto :venv_error

:check_deps
if not exist "%VENV_PYTHON%" goto :venv_error
if not exist "%VENV_PYTHONW%" goto :venv_error

"%VENV_PYTHON%" -c "import PyQt6" >nul 2>&1
if not errorlevel 1 goto :run

echo [Win2Lin Helper] Устанавливаю зависимости из requirements.txt...
"%VENV_PYTHON%" -m pip install --disable-pip-version-check -r "requirements.txt"
if errorlevel 1 goto :pip_error

:run
echo [Win2Lin Helper] Запускаю приложение...
start "" "%VENV_PYTHONW%" "%~dp0main.py"
if errorlevel 1 goto :launch_error
endlocal
exit /b 0

:no_python
echo.
echo [Ошибка] Python не найден.
echo Установите Python 3.10 или новее с https://www.python.org/downloads/windows/
echo При установке отметьте пункт "Add python.exe to PATH", затем запустите run.bat снова.
echo.
pause
exit /b 1

:old_python
echo.
echo [Ошибка] Найден Python старее версии 3.10.
echo Установите Python 3.10 или новее с https://www.python.org/downloads/windows/
echo.
pause
exit /b 1

:venv_error
echo.
echo [Ошибка] Не удалось создать или найти виртуальное окружение .venv.
echo Удалите папку .venv рядом с run.bat и запустите скрипт снова.
echo.
pause
exit /b 1

:pip_error
echo.
echo [Ошибка] Не удалось установить зависимости.
echo Проверьте подключение к интернету и запустите run.bat снова.
echo.
pause
exit /b 1

:launch_error
echo.
echo [Ошибка] Не удалось запустить main.py через pythonw.
echo Удалите папку .venv рядом с run.bat и запустите скрипт снова.
echo.
pause
exit /b 1
