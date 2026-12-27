@echo off
setlocal
set "CHROME="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined CHROME if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not defined CHROME if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set "CHROME=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"

if not defined CHROME (
    echo [Error] Google Chrome was not found in standard install paths.
    echo Please install Google Chrome or launch it manually with:
    echo   chrome.exe --remote-debugging-port=19222
    pause
    exit /b 1
)

set "PROFILE=%LOCALAPPDATA%\IzanamiLab-ChromeProfile"
echo Launching Chrome with CDP port 19222 for Johren Sync and Battle API Logger...
start "" "%CHROME%" --remote-debugging-port=19222 --user-data-dir="%PROFILE%" "https://www.johren.games/games/muvluv-ggx/"
