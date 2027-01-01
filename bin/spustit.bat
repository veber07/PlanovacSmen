@echo off
rem Autor: Martin Veber, C4a
chcp 65001 >nul
cd /d "%~dp0.."
python --version >nul 2>&1
if errorlevel 1 (
  py src\main.py
) else (
  python src\main.py
)
pause
