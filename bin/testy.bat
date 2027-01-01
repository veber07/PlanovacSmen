@echo off
rem Autor: Martin Veber, C4a
chcp 65001 >nul
cd /d "%~dp0.."
python --version >nul 2>&1
if errorlevel 1 (
  py -m unittest discover -s test -v
) else (
  python -m unittest discover -s test -v
)
pause
