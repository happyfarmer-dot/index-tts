@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ==========================================
echo   IndexTTS-2.5 One-Click Launcher
echo ==========================================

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

:: 3. Launch WebUI (auto-downloads IndexTTS-2.5 checkpoints & examples on first run)
echo [3/3] Starting IndexTTS WebUI...
echo       Once ready, open http://127.0.0.1:7860 in your browser.
echo       ^(First run will automatically download IndexTTS-2.5 model weights.^)
echo.

uv run webui.py %*
if errorlevel 1 (
    echo.
    echo WebUI exited with an error.
    pause
    exit /b 1
)
