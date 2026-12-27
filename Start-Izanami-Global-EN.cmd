@echo off
setlocal
cd /d "%~dp0"
set IZANAMI_LANG=en

if not exist ".venv\Scripts\pythonw.exe" (
    echo [Setup] Creating isolated Python virtual environment (.venv)...
    python -m venv .venv
    if errorlevel 1 (
        echo [Error] Python 3.10+ is required on PATH. Download from https://www.python.org/
        pause
        exit /b 1
    )
    echo [Setup] Installing required packages...
    ".venv\Scripts\pip.exe" install --upgrade pip
    ".venv\Scripts\pip.exe" install -r requirements.txt
    if errorlevel 1 (
        echo [Error] Failed to install dependencies.
        pause
        exit /b 1
    )
)

start "" ".venv\Scripts\pythonw.exe" "gui_app.py"
