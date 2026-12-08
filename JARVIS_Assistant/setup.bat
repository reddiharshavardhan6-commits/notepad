@echo off
title JARVIS Assistant - Setup
echo.
echo  ============================================
echo   J.A.R.V.I.S. Assistant - Setup
echo  ============================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10+ from python.org
    pause
    exit /b 1
)

echo [OK] Python found:
python --version
echo.

echo [INFO] Installing required packages...
echo.

pip install PySide6 pyttsx3 SpeechRecognition psutil winotify pywin32

echo.
echo [INFO] Checking optional packages...
pip install PyAudio 2>nul || echo [WARN] PyAudio failed to install - voice input will be limited

echo.
echo  ============================================
echo   Setup complete!
echo   Run launch.bat to start JARVIS.
echo  ============================================
echo.
pause
