@echo off
rem RoutePick: double-click to stop the API (8000) and web (5173) started by CHAY_DEMO.bat.
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\run_demo.ps1" -Stop
echo.
echo Da tat demo.
if /i not "%~1"=="nopause" timeout /t 3 >nul
exit /b 0
