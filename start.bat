@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==========================================
echo   IndexTTS-2.5 One-Click Launcher
echo ==========================================

:: Parse optional --no-share and --pro flags
set "USE_SHARE=1"
set "APP_SCRIPT=easy_webui.py"
set "EXTRA_ARGS="
for %%A in (%*) do (
    if "%%~A"=="--no-share" (
        set "USE_SHARE=0"
    ) else if "%%~A"=="--pro" (
        set "APP_SCRIPT=webui.py"
    ) else (
        set "EXTRA_ARGS=!EXTRA_ARGS! %%A"
    )
)

:: 1. Ensure uv is installed
where uv >nul 2>&1
if errorlevel 1 (
    echo [1/3] uv not found. Installing uv...
    where pip >nul 2>&1
    if errorlevel 1 (
        powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
        set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin;%PATH%"
    ) else (
        pip install -U uv
    )
    where uv >nul 2>&1
    if errorlevel 1 (
        echo Error: Failed to install uv. Please install it manually:
        echo https://docs.astral.sh/uv/getting-started/installation/
        pause
        exit /b 1
    )
)

:: 2. Install / sync dependencies if .venv is missing
if not exist ".venv" (
    echo [2/3] Setting up virtual environment and installing dependencies...
    uv sync --extra webui
    if errorlevel 1 (
        echo Error: Failed to install dependencies.
        pause
        exit /b 1
    )
) else (
    echo [2/3] Virtual environment found ^(.venv^). Skipping dependency install.
    echo       ^(Run "uv sync --extra webui" manually if you need to update packages.^)
)

:: Detect LAN IP for same-Wi-Fi mobile access
set "LAN_IP="
for /f "tokens=2 delims=:" %%I in ('ipconfig ^| findstr /R /C:"IPv4"') do (
    if not defined LAN_IP (
        set "LAN_IP=%%I"
        set "LAN_IP=!LAN_IP: =!"
    )
)

:: 3. Launch WebUI (auto-downloads IndexTTS-2.5 checkpoints & examples on first run)
echo [3/3] Starting IndexTTS WebUI...
echo       - Local PC:          http://127.0.0.1:7860
if defined LAN_IP (
    echo       - Same Wi-Fi Mobile: http://!LAN_IP!:7860
)
if "!USE_SHARE!"=="1" (
    echo       - Mobile Public URL: Wait for the "https://xxxx.gradio.live" link below
    echo         ^(Works on any mobile browser over 4G/5G or Wi-Fi; pass --no-share to disable^)
)
echo       ^(First run will automatically download IndexTTS-2.5 model weights.^)
echo.

if "!USE_SHARE!"=="1" (
    uv run !APP_SCRIPT! --host 0.0.0.0 --share !EXTRA_ARGS!
) else (
    uv run !APP_SCRIPT! --host 0.0.0.0 !EXTRA_ARGS!
)

if errorlevel 1 (
    echo.
    echo WebUI exited with an error.
    pause
    exit /b 1
)
