# disk_loader — цели для установки и запуска UI
# Windows без GNU Make: make.cmd (cmd: make run; PowerShell: .\make run)

.PHONY: help run venv install install-build gui demo cli-help images images-ntfs exe clean

ifeq ($(OS),Windows_NT)
  PYTHON ?= python
  VENV_PY := .venv/Scripts/python.exe
  EXE_OUT := dist/DiskLoader.exe
else
  PYTHON ?= python3
  VENV_PY := .venv/bin/python
  EXE_OUT := dist/DiskLoader
endif

# По умолчанию — открыть UI
.DEFAULT_GOAL := run

help:
	@echo Работа с образами (UI):
	@echo   make run          - открыть интерфейс (exe или Python)
	@echo   make exe           - собрать dist/DiskLoader.exe
	@echo   make install      - установить зависимости
	@echo.
	@echo Дополнительно:
	@echo   make demo         - автопроверка CLI без окна
	@echo   make cli-help     - справка командной строки
	@echo   make images       - пересобрать samples/images
	@echo   make images-ntfs  - NTFS-демо (WSL/Linux)
	@echo   make clean

run:
ifeq ($(OS),Windows_NT)
	@if exist "$(EXE_OUT)" (start "" "$(EXE_OUT)") else ($(MAKE) --no-print-directory _run_py)
else
	@if [ -x "$(EXE_OUT)" ]; then "$(EXE_OUT)"; else $(MAKE) --no-print-directory _run_py; fi
endif

.PHONY: _run_py
_run_py:
	@$(MAKE) --no-print-directory _require-venv
	$(VENV_PY) -m disk_loader.gui

# устаревший алиас
gui: run

venv:
	$(PYTHON) -m venv .venv

install: venv
	$(VENV_PY) -m pip install -U pip
	$(VENV_PY) -m pip install -r requirements.txt

install-build: venv
	$(VENV_PY) -m pip install -U pip
	$(VENV_PY) -m pip install -r requirements-build.txt

demo:
	@$(MAKE) --no-print-directory _require-venv
	$(VENV_PY) scripts/demo_all.py

cli-help:
	@$(MAKE) --no-print-directory _require-venv
	$(VENV_PY) -m disk_loader --help

images:
	@$(MAKE) --no-print-directory _require-venv
	$(VENV_PY) scripts/make_demo_images.py

images-ntfs:
	@$(MAKE) --no-print-directory _require-venv
	$(VENV_PY) scripts/build_ntfs_demo.py

exe: install-build
	$(VENV_PY) -m PyInstaller \
		--noconfirm \
		--clean \
		--windowed \
		--onefile \
		--name DiskLoader \
		--paths . \
		--collect-all FATtools \
		--collect-all pycdlib \
		--collect-all fs \
		--collect-all pyfatfs \
		--hidden-import disk_loader \
		--hidden-import disk_loader.gui \
		--hidden-import disk_loader.fat_ops \
		--hidden-import disk_loader.iso_ops \
		--hidden-import disk_loader.ntfs_ops \
		--hidden-import disk_loader.utils \
		scripts/gui_entry.py
	@echo Built: $(EXE_OUT)
	@echo Запуск UI: make run   или   $(EXE_OUT)

.PHONY: _require-venv
_require-venv:
ifeq ($(OS),Windows_NT)
	@if not exist "$(VENV_PY)" (echo [.venv not found] Run: make install & exit /b 1)
else
	@test -x "$(VENV_PY)" || (echo "[.venv not found] Run: make install"; exit 1)
endif

clean:
ifeq ($(OS),Windows_NT)
	-if exist .venv rmdir /s /q .venv
	-if exist demos\workdir rmdir /s /q demos\workdir
	-if exist demos\verify rmdir /s /q demos\verify
	-if exist build rmdir /s /q build
	-if exist dist rmdir /s /q dist
	-if exist DiskLoader.spec del /q DiskLoader.spec
else
	rm -rf .venv demos/workdir demos/verify build dist DiskLoader.spec
endif
