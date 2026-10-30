@echo off
chcp 65001 >nul
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m disk_loader.gui
) else (
  python -m disk_loader.gui
)

if errorlevel 1 (
  echo.
  echo Если модули не найдены, выполните:
  echo   python -m pip install -r requirements.txt
  pause
)
