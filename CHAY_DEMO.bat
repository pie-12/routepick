@echo off
rem RoutePick: double-click to start API (8000) + web (5173) and open the browser.
rem Optional arguments (for testing): nopause  nobrowser
setlocal
cd /d "%~dp0"

set "PAUSE_AT_END=1"
set "PS_EXTRA="
:parse
if "%~1"=="" goto parsed
if /i "%~1"=="nopause" set "PAUSE_AT_END=0"
if /i "%~1"=="nobrowser" set "PS_EXTRA=-NoBrowser"
shift
goto parse
:parsed

echo ==============================================
echo   RoutePick - khoi dong demo
echo ==============================================

where python >nul 2>&1
if errorlevel 1 (
  echo [LOI] Khong tim thay python trong PATH. Cai Python 3.11 roi chay lai.
  goto fail
)
where node >nul 2>&1
if errorlevel 1 (
  echo [LOI] Khong tim thay node/npm trong PATH. Cai Node.js roi chay lai.
  goto fail
)
if not exist "benchmark\build\routepick_bench.exe" (
  echo [LOI] Thieu benchmark\build\routepick_bench.exe. Chay scripts\build_bench.ps1 truoc.
  goto fail
)
if not exist "web\node_modules" (
  echo Lan dau chay: dang cai thu vien web ^(npm install^), vui long cho...
  pushd web
  call npm install
  popd
  if errorlevel 1 goto fail
)

powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\run_demo.ps1" %PS_EXTRA%
if errorlevel 1 goto fail

echo.
echo Demo dang chay o http://localhost:5173
echo Muon tat: bam doi file TAT_DEMO.bat
echo.
if "%PAUSE_AT_END%"=="1" timeout /t 6 >nul
exit /b 0

:fail
echo.
echo [!] Khoi dong that bai. Doc thong bao o tren.
if "%PAUSE_AT_END%"=="1" pause
exit /b 1
