@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

set "TARGET=%~1"
if "%TARGET%"=="" set "TARGET=run"

set "PY=python"

if /i "%TARGET%"=="help" goto help
if /i "%TARGET%"=="run" goto run
if /i "%TARGET%"=="gui" goto run
if /i "%TARGET%"=="venv" goto venv
if /i "%TARGET%"=="install" goto install
if /i "%TARGET%"=="install-build" goto install_build
if /i "%TARGET%"=="exe" goto exe
if /i "%TARGET%"=="demo" goto demo
if /i "%TARGET%"=="cli-help" goto cli_help
if /i "%TARGET%"=="images" goto images
if /i "%TARGET%"=="images-ntfs" goto images_ntfs
if /i "%TARGET%"=="clean" goto clean

echo Unknown target: %TARGET%
echo.
goto help

:help
echo Работа с образами (UI):
echo   make / make run   - открыть интерфейс (exe или Python)
echo   make exe           - собрать dist\DiskLoader.exe
echo   make install      - установить зависимости
echo.
echo Дополнительно:
echo   make demo         - автопроверка CLI без окна
echo   make cli-help     - справка командной строки
echo   make images       - пересобрать samples\images
echo   make images-ntfs  - NTFS-демо (WSL/Linux)
echo   make clean
echo.
echo Windows:  make ^<target^>   или   .\make.cmd ^<target^>
exit /b 0

:run
if exist "dist\DiskLoader.exe" (
  start "" "dist\DiskLoader.exe"
  exit /b 0
)
call :need_venv
if errorlevel 1 (
  echo.
  echo Нет .venv и нет dist\DiskLoader.exe
  echo Сначала: make install   или   make exe
  exit /b 1
)
".venv\Scripts\python.exe" -m disk_loader.gui
exit /b %ERRORLEVEL%

:venv
%PY% -m venv .venv
exit /b %ERRORLEVEL%

:install
call :venv
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install -U pip
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install -r requirements.txt
exit /b %ERRORLEVEL%

:install_build
call :venv
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install -U pip
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install -r requirements-build.txt
exit /b %ERRORLEVEL%

:need_venv
if not exist ".venv\Scripts\python.exe" (
  echo [.venv not found] Run: make install
  exit /b 1
)
exit /b 0

:exe
call :install_build
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onefile --name DiskLoader --paths . --collect-all FATtools --collect-all pycdlib --collect-all fs --collect-all pyfatfs --hidden-import disk_loader --hidden-import disk_loader.gui --hidden-import disk_loader.fat_ops --hidden-import disk_loader.iso_ops --hidden-import disk_loader.ntfs_ops --hidden-import disk_loader.utils scripts/gui_entry.py
if errorlevel 1 exit /b 1
echo Built: dist\DiskLoader.exe
echo Запуск UI: make run
exit /b 0

:demo
call :need_venv
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" scripts\demo_all.py
exit /b %ERRORLEVEL%

:cli_help
call :need_venv
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m disk_loader --help
exit /b %ERRORLEVEL%

:images
call :need_venv
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" scripts\make_demo_images.py
exit /b %ERRORLEVEL%

:images_ntfs
call :need_venv
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" scripts\build_ntfs_demo.py
exit /b %ERRORLEVEL%

:clean
if exist .venv rmdir /s /q .venv
if exist demos\workdir rmdir /s /q demos\workdir
if exist demos\verify rmdir /s /q demos\verify
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist DiskLoader.spec del /q DiskLoader.spec
echo cleaned
exit /b 0
