@echo off
setlocal
cd /d "%~dp0"
set IZANAMI_LANG=en

if exist ".venv\Scripts\pythonw.exe" goto :launch

echo [Setup] Creating Python virtual environment in .venv ...
python -m venv .venv
if errorlevel 1 (
    echo [Error] Python 3.10+ is required on PATH. Download from https://www.python.org/
    pause
    exit /b 1
)

echo [Setup] Installing required packages ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [Error] Failed to install dependencies.
    pause
    exit /b 1
)

:launch
start "" ".venv\Scripts\pythonw.exe" "gui_app.py"
