@echo off
setlocal

rem ===== Locate repo root (this script's own folder) =====
set "REPO=%~dp0"
if "%REPO:~-1%"=="\" set "REPO=%REPO:~0,-1%"

rem ===== Make [import auto_game_unified] work from this checkout =====
rem The code imports the package by that fixed name, but this folder is
rem named in Chinese. A junction under %%TEMP%% maps the package name to
rem the repo root, and PYTHONPATH carries it into the task worker process.
set "SHIM=%TEMP%\arky_assistant_shim"
if not exist "%SHIM%\auto_game_unified\__init__.py" (
    mkdir "%SHIM%" 2>nul
    rmdir "%SHIM%\auto_game_unified" 2>nul
    mklink /J "%SHIM%\auto_game_unified" "%REPO%" >nul 2>&1
)
if not exist "%SHIM%\auto_game_unified\__init__.py" (
    echo [启动失败] 无法创建目录联接，请右键本脚本，选择「以管理员身份运行」一次；仍失败请联系维护者。
    pause
    exit /b 1
)
if defined PYTHONPATH ( set "PYTHONPATH=%SHIM%;%PYTHONPATH%" ) else ( set "PYTHONPATH=%SHIM%" )

rem ===== Pick interpreter: repo venv first once repaired, else system pythonw =====
set "PYW="
if exist "%REPO%\.venv\Scripts\pythonw.exe" set "PYW=%REPO%\.venv\Scripts\pythonw.exe"
if not defined PYW (
    where pythonw.exe >nul 2>nul
    if not errorlevel 1 set "PYW=pythonw.exe"
)

rem ===== Launch desktop without console; log: runtime_logs\desktop_qt_launch.log =====
if defined PYW (
    start "" "%PYW%" -m auto_game_unified.desktop_qt.launch
    exit /b 0
)

rem ===== Fallback: console python so errors stay visible =====
where python.exe >nul 2>nul
if errorlevel 1 (
    echo [启动失败] 未找到 Python，请先安装 Python 3.11 以上版本并勾选加入 PATH。
    pause
    exit /b 1
)
python -m auto_game_unified.desktop_qt.launch
exit /b %errorlevel%
