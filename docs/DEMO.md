# Демонстрация лабораторной (Windows GUI)

Пошаговый сценарий защиты с готовыми образами из `samples/images/` и тестовыми файлами `samples/hello.txt`, `samples/hello2.txt`.

## Подготовка (1–2 минуты)

1. Откройте PowerShell или cmd в корне проекта.
2. Установите зависимости (один раз):

```bat
make install
```

PowerShell: `.\make install`. Без make: `python -m pip install -r requirements.txt`.

3. Запустите UI:

```bat
make run
```

Или один раз соберите `.exe`:

```bat
make exe
make run
```

PowerShell: `.\make run` / `.\make exe`. Альтернатива: `dist\DiskLoader.exe` или `run_gui.bat`.

4. В окне слева выберите **формат**, справа укажите путь к образу и рабочую папку для извлечения.

Готовые образы:

| Формат в GUI | Файл | Содержимое |
|--------------|------|------------|
| Флоппи (FAT12) | `samples/images/demo_floppy.img` | `readme.txt`, `info.txt` |
| CD/DVD (ISO) | `samples/images/demo_cd.iso` | `readme.txt`, `info.txt` |
| HDD VHD + FAT | `samples/images/demo_fat.vhd` | `readme.txt`, `info.txt`, `data.bin` |
| HDD VHD + NTFS | `samples/images/demo_ntfs.vhd` | `readme.txt`, `info.txt`, `data.bin` |

---

## 1. Флоппи (FAT12)

1. Формат: **Флоппи (FAT12, .img)**.
2. Образ: `samples/images/demo_floppy.img`.
3. **Список файлов** → должны появиться `readme.txt`, `info.txt`.
4. Папка извлечения: например `demos/workdir/out_floppy` → **Извлечь всё**.
5. **Добавить файл**: `samples/hello.txt` (в образе появится `hello.txt`).
6. **Заменить**: выберите `hello.txt` в списке, укажите `samples/hello2.txt` → содержимое обновится.
7. **Удалить**: удалите `hello.txt`, снова сделайте **Список** — файла нет.

Опционально: **Создать образ** в новый файл (например `demos/my_floppy.img`) и повторите add/list.

---

## 2. ISO 9660

1. Формат: **CD/DVD (ISO 9660, .iso)**.
2. Образ: `samples/images/demo_cd.iso`.
3. **Список** → `readme.txt`, `info.txt`.
4. **Извлечь** в `demos/workdir/out_iso`.
5. **Добавить** `samples/hello.txt` (как `hello.txt` или с другим именем через поле «имя в образе»).
6. **Удалить** добавленный файл, проверьте **Список**.

Для создания нового ISO: **Создать образ** → укажите путь `demos/my_cd.iso` и при необходимости добавьте файлы через GUI/CLI.

---

## 3. VHD + FAT

1. Формат: **HDD VHD + FAT**.
2. Образ: `samples/images/demo_fat.vhd` (~16 МБ).
3. **Список** → `readme.txt`, `info.txt`, `data.bin`.
4. **Извлечь** в `demos/workdir/out_vhd_fat`.
5. **Добавить** `samples/hello.txt`.
6. **Заменить** `hello.txt` на `samples/hello2.txt`.
7. **Удалить** `hello.txt`.

---

## 4. VHD + NTFS

1. Формат: **HDD VHD + NTFS**.
2. Образ: `samples/images/demo_ntfs.vhd` (~32 МБ, метка `DEMONTFS`).
3. **Список файлов** — через FATtools (read-only) или после монтирования. В готовом демо внутри: `readme.txt`, `info.txt`, `data.bin`.
4. **Извлечь** — обычно работает без прав администратора (read-only NTFS).
5. **Добавить / заменить / удалить** на Windows требуют:
   - запуск от **администратора** (`Mount-DiskImage`), или
   - Linux/WSL с `ntfs-3g` / `ntfscp` (см. [VIRTUALBOX.md](VIRTUALBOX.md)).

Если список в GUI пуст, а файл `demo_ntfs.READY.txt` есть рядом с образом — том отформатирован и файлы записаны при сборке; для R/W-операций используйте CLI в Linux VM.

Проверка CLI (если GUI-список ограничен):

```bat
python -m disk_loader vhd-ntfs list samples/images/demo_ntfs.vhd
python -m disk_loader vhd-ntfs extract samples/images/demo_ntfs.vhd demos/workdir/out_ntfs
```

---

## Рекомендуемый порядок на защите (~5–7 минут)

1. Запустить `make run` (или `dist\DiskLoader.exe` / `run_gui.bat`).
2. Пройти **флоппи** (list → extract → add → replace → delete).
3. Кратко **ISO** (list → add → delete).
4. **VHD FAT** (list → extract → add).
5. **VHD NTFS**: показать готовый образ, list/extract; при необходимости пояснить ограничение R/W без админа и сослаться на VirtualBox.

---

## Пересборка демо-образов

```bat
make images
make images-ntfs
```

- `make_demo_images.py` — floppy / ISO / VHD-FAT (+ попытка NTFS через Windows).
- `build_ntfs_demo.py` — форматирование NTFS через WSL `mkntfs` и запись файлов через `ntfscp`.

Подробнее про Linux/VirtualBox: [VIRTUALBOX.md](VIRTUALBOX.md).  
Каталог образов: [samples/images/README.md](../samples/images/README.md).
