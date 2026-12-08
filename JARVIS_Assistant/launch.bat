@echo off
title JARVIS Assistant
echo.
echo  ============================================
echo   J.A.R.V.I.S. Assistant - Starting...
echo  ============================================
echo.

cd /d "%~dp0"

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Run setup.bat first.
    pause
    exit /b 1
)

:: Check PySide6
python -c "import PySide6" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] PySide6 not installed. Run setup.bat first.
    pause
    exit /b 1
)

echo [OK] Starting JARVIS...
echo [INFO] The orb will appear at the right edge of your screen.
echo [INFO] Close this window to stop JARVIS, or use the system tray.
echo.

python main.py
if errorlevel 1 (
    echo.
    echo [ERROR] JARVIS exited with an error.
    echo Check data\jarvis.log for details.
    pause
)
