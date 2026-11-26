@echo off
chcp 65001 >nul
cd /d "%~dp0"

if exist "dist\DiskLoader.exe" (
  start "" "dist\DiskLoader.exe"
  exit /b 0
)

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m disk_loader.gui
) else (
  python -m disk_loader.gui
)

if errorlevel 1 (
  echo.
  echo Если модули не найдены, выполните:
  echo   make install
  echo Для сборки .exe:
  echo   make exe
  pause
)
