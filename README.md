# disk_loader — комплекс работы с образами дисков

Лабораторная работа: извлечение, создание, удаление и добавление/замена файлов в образах:

| Формат | Расширение | Файловая система | Модуль |
|--------|------------|------------------|--------|
| Флоппи 1.44 МБ | `.img` | FAT12 | `floppy` |
| CD/DVD | `.iso` | ISO 9660 + Joliet | `iso` |
| HDD (VHD) | `.vhd` | FAT16/FAT32 | `vhd-fat` |
| HDD (VHD) | `.vhd` | NTFS | `vhd-ntfs` |

## Требования

- Python 3.10+ (рекомендуется 3.11–3.12 в VirtualBox)
- Зависимости из `requirements.txt`
- Запуск через `make` (`Makefile`; на Windows без GNU Make — `make.cmd`)

## Установка и запуск (UI)

Работа с образами — через **графический интерфейс** (создание, список, извлечение, add/replace/delete).

```bash
cd disk_loader_shirokih

make install    # один раз: зависимости
make exe         # один раз: собрать dist/DiskLoader.exe
make run        # открыть UI (то же, что просто make)
```

На Windows в PowerShell: `.\make install`, `.\make exe`, `.\make run`.  
В cmd: `make run` (через `make.cmd`). Без make: `dist\DiskLoader.exe` или `run_gui.bat`.

В окне: выбрать формат (флоппи / ISO / VHD FAT / VHD NTFS) → указать файл образа → операции.

`make demo` — только автопроверка в консоли, **без UI**.

**Готовые образы для демо:** [samples/images/](samples/images/) — floppy / ISO / VHD-FAT / VHD-NTFS.  
**Пошаговый сценарий защиты (GUI):** [docs/DEMO.md](docs/DEMO.md).

## Быстрый старт (CLI)

```bash
# Справка
python -m disk_loader --help

# --- Флоппи ---
python -m disk_loader floppy create demos/floppy.img --label LABFLOPPY
python -m disk_loader floppy add demos/floppy.img samples/hello.txt
python -m disk_loader floppy list demos/floppy.img
python -m disk_loader floppy extract demos/floppy.img demos/out_floppy
python -m disk_loader floppy replace demos/floppy.img samples/hello2.txt --as hello.txt
python -m disk_loader floppy delete demos/floppy.img hello.txt

# --- ISO ---
python -m disk_loader iso create demos/cd.iso --label LABCD --add samples/hello.txt
python -m disk_loader iso list demos/cd.iso
python -m disk_loader iso extract demos/cd.iso demos/out_iso
python -m disk_loader iso add demos/cd.iso samples/hello2.txt --as notes.txt
python -m disk_loader iso delete demos/cd.iso notes.txt

# --- VHD FAT ---
python -m disk_loader vhd-fat create demos/disk_fat.vhd --size-mb 64 --label LABFAT
python -m disk_loader vhd-fat add demos/disk_fat.vhd samples/hello.txt
python -m disk_loader vhd-fat list demos/disk_fat.vhd
python -m disk_loader vhd-fat extract demos/disk_fat.vhd demos/out_vhd
python -m disk_loader vhd-fat replace demos/disk_fat.vhd samples/hello2.txt --as hello.txt
python -m disk_loader vhd-fat delete demos/disk_fat.vhd hello.txt

# --- VHD NTFS (форматирование удобнее в Linux VM) ---
python -m disk_loader vhd-ntfs create demos/disk_ntfs.vhd --size-mb 100 --no-format
# далее см. docs/VIRTUALBOX.md
```

## Демонстрационный скрипт

```bash
make demo
# или: python scripts/demo_all.py
```

Создаёт образы и прогоняет операции create / add / list / extract / replace / delete для floppy, ISO и VHD-FAT.

Пересборка готовых образов в `samples/images/`:

```bash
make images
make images-ntfs
# или: python scripts/make_demo_images.py && python scripts/build_ntfs_demo.py
```

## Структура проекта

```
Makefile / make.cmd       # цели install / gui / demo / …
disk_loader/              # пакет Python
  cli.py                  # argparse CLI
  gui.py                  # tkinter GUI (Windows)
  fat_ops.py              # floppy + VHD FAT (FATtools)
  iso_ops.py              # ISO (pycdlib)
  ntfs_ops.py             # VHD NTFS (+ монтирование)
scripts/
  demo_all.py             # автодемо CLI
  make_demo_images.py     # готовые floppy/ISO/FAT (+ stub NTFS)
  build_ntfs_demo.py      # NTFS через WSL mkntfs/ntfscp
samples/
  hello.txt, hello2.txt   # файлы для add/replace на защите
  images/                 # готовые демо-образы (.img/.iso/.vhd)
docs/
  DEMO.md                 # сценарий демонстрации GUI
  VIRTUALBOX.md           # инструкция по VirtualBox
run_gui.bat               # ярлык GUI без make
```

## Запуск в VirtualBox

Полная пошаговая инструкция: [docs/VIRTUALBOX.md](docs/VIRTUALBOX.md).

Кратко: Ubuntu 22.04/24.04 в VirtualBox → Shared Folder с проектом → `venv` + `pip install` → `demo_all.py` → для NTFS установить `ntfs-3g` / `qemu-utils` / `libguestfs-tools`.

## Примечания по NTFS

- Создание контейнера VHD и MBR-раздела типа 0x07 работает везде.
- Полноценные add/delete/replace для NTFS требуют монтирования тома (`ntfs-3g` / `guestmount` в Linux или `Mount-DiskImage` в Windows от администратора).
- Список/извлечение без монтирования возможны через встроенную read-only поддержку NTFS в FATtools (после форматирования).
