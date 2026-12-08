@echo off
:: Launches JARVIS without a visible console window (for startup use)
cd /d "%~dp0"
start "" pythonw.exe main.py
