# Инструкция: VirtualBox + тестирование лабораторной

Цель — перенести проект в виртуальную машину Linux и проверить все операции с образами (включая NTFS).

## 1. Подготовка хоста (Windows)

1. Установите [Oracle VirtualBox](https://www.virtualbox.org/) и **VirtualBox Extension Pack** (той же версии).
2. Скачайте ISO Ubuntu Desktop 22.04 или 24.04 LTS: https://ubuntu.com/download/desktop
3. Убедитесь, что проект лежит, например, в:
   `C:\stud\5kurs\1semestr\shirokih\disk_load`
   (или клон репозитория `disk_loader_shirokih`).

## 2. Создание виртуальной машины

1. VirtualBox → **Создать**.
2. Параметры:
   - Имя: `disk-loader-lab`
   - Тип: Linux, Ubuntu (64-bit)
   - ОЗУ: **4096 МБ** (минимум 2048)
   - Жёсткий диск: **VDI**, динамический, **25–40 ГБ**
3. После создания откройте **Настройки** ВМ:
   - **Система → Процессор**: 2 CPU
   - **Дисплей**: Video Memory 64–128 МБ, включить 3D по желанию
   - **Носители**: в контроллер IDE/SATA добавьте скачанный Ubuntu ISO
   - **Сеть**: NAT (по умолчанию достаточно для `apt` и `pip`)

## 3. Shared Folder (общая папка с проектом)

Так проще всего «засунуть» код в виртуалку без USB/архивов.

1. Пока ВМ **выключена**: Настройки → **Общие папки** → добавляете папку:
   - Путь на хосте: каталог проекта (`...\disk_load` или клон git)
   - Имя папки: `disk_load`
   - ☑ Автоподключение
   - ☑ Создать постоянной
2. Установите Ubuntu (обычная графическая установка).
3. После первого входа установите Guest Additions:

```bash
sudo apt update
sudo apt install -y build-essential dkms linux-headers-$(uname -r)
```

Меню ВМ → **Devices → Insert Guest Additions CD image** → в терминале:

```bash
sudo mount /dev/cdrom /mnt
sudo bash /mnt/VBoxLinuxAdditions.run
sudo reboot
```

4. Добавьте пользователя в группу `vboxsf` и перелогиньтесь:

```bash
sudo usermod -aG vboxsf $USER
# выйти из сессии и войти снова
```

5. Общая папка обычно монтируется в:

```bash
ls /media/sf_disk_load
# или
ls /mnt/disk_load
```

Скопируйте проект в домашний каталог (так нет проблем с правами/`venv`):

```bash
cp -a /media/sf_disk_load ~/disk_load
cd ~/disk_load
```

### Альтернатива без Shared Folder

- **Drag & Drop** / **Shared Clipboard** (Devices → Shared Clipboard → Bidirectional) — неудобно для большого проекта.
- Git внутри ВМ:

```bash
sudo apt install -y git
git clone https://github.com/HoverGo/disk_loader_shirokih.git
cd disk_loader_shirokih
```

- Либо сделать ZIP на хосте и примонтировать через Devices → Optical / USB.

## 4. Установка Python и зависимостей в Ubuntu

```bash
cd ~/disk_load   # или ~/disk_loader_shirokih
sudo apt update
sudo apt install -y python3 python3-venv python3-pip \
  ntfs-3g qemu-utils libguestfs-tools

python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

Пакеты `ntfs-3g`, `qemu-utils`, `libguestfs-tools` нужны для **VHD+NTFS** (форматирование и монтирование).

## 5. Тестирование

### 5.0. GUI на Windows (хост, для демонстрации)

На Windows-хосте (без VirtualBox) можно показать все операции через интерфейс:

```bat
cd disk_load
pip install -r requirements.txt
run_gui.bat
```

Сценарий демо: создать флоппи → добавить `samples\hello.txt` → список → заменить на `hello2.txt` → извлечь → удалить; то же для ISO и VHD FAT.

### 5.1. Автодемо (floppy / ISO / VHD-FAT)

```bash
source .venv/bin/activate
python scripts/demo_all.py
```

Ожидаемый результат: в `demos/workdir/` появятся `floppy.img`, `cd.iso`, `disk_fat.vhd`, `disk_ntfs.vhd` и каталоги извлечения; в консоли — списки файлов и этапы операций.

### 5.2. Ручная проверка CLI

```bash
mkdir -p samples demos
echo 'hello lab' > samples/hello.txt
echo 'hello v2' > samples/hello2.txt

# Floppy
python -m disk_loader floppy create demos/f.img
python -m disk_loader floppy add demos/f.img samples/hello.txt
python -m disk_loader floppy list demos/f.img
python -m disk_loader floppy extract demos/f.img demos/out_f
python -m disk_loader floppy replace demos/f.img samples/hello2.txt --as hello.txt
python -m disk_loader floppy delete demos/f.img hello.txt

# ISO
python -m disk_loader iso create demos/c.iso --add samples/hello.txt
python -m disk_loader iso list demos/c.iso
python -m disk_loader iso extract demos/c.iso demos/out_c

# VHD FAT
python -m disk_loader vhd-fat create demos/fat.vhd --size-mb 32
python -m disk_loader vhd-fat add demos/fat.vhd samples/hello.txt
python -m disk_loader vhd-fat list demos/fat.vhd
python -m disk_loader vhd-fat extract demos/fat.vhd demos/out_fat
```

### 5.3. VHD + NTFS в Linux VM

```bash
# Создать контейнер без автоформата, затем отформатировать через guestfish/qemu-nbd
python -m disk_loader vhd-ntfs create demos/ntfs.vhd --size-mb 100 --no-format

# Вариант A: guestfish (если установлен libguestfs-tools)
guestfish -a demos/ntfs.vhd <<'EOF'
run
list-partitions
mkfs ntfs /dev/sda1 label:LABNTFS
EOF

# Если раздел ещё не создан (редко) — part-init / part-add, см. ниже.
```

Если `list-partitions` пуст, разметьте диск:

```bash
guestfish -a demos/ntfs.vhd <<'EOF'
run
part-init /dev/sda mbr
part-add /dev/sda p 2048 -1
part-set-mbr-id /dev/sda 1 0x07
mkfs ntfs /dev/sda1 label:LABNTFS
EOF
```

Либо сразу с автоформатом (скрипт сам вызовет guestfish/qemu-nbd):

```bash
python -m disk_loader vhd-ntfs create demos/ntfs2.vhd --size-mb 100
```

Операции с файлами (нужен `sudo` для nbd/mount или права на guestmount):

```bash
python -m disk_loader vhd-ntfs add demos/ntfs.vhd samples/hello.txt
python -m disk_loader vhd-ntfs list demos/ntfs.vhd
python -m disk_loader vhd-ntfs extract demos/ntfs.vhd demos/out_ntfs
python -m disk_loader vhd-ntfs replace demos/ntfs.vhd samples/hello2.txt --as hello.txt
python -m disk_loader vhd-ntfs delete demos/ntfs.vhd hello.txt
```

### 5.4. Проверка образа «глазами» ОС (опционально)

**ISO:**

```bash
mkdir /tmp/iso && sudo mount -o loop demos/c.iso /tmp/iso
ls /tmp/iso
sudo umount /tmp/iso
```

**VHD FAT через qemu-nbd:**

```bash
sudo modprobe nbd max_part=8
sudo qemu-nbd -c /dev/nbd0 -f vpc demos/fat.vhd
sudo mkdir -p /mnt/vhd && sudo mount /dev/nbd0p1 /mnt/vhd
ls /mnt/vhd
sudo umount /mnt/vhd
sudo qemu-nbd -d /dev/nbd0
```

**Подключение VHD к другой ВМ VirtualBox:**  
Настройки второй ВМ → Носители → Добавить жёсткий диск → выбрать `disk_fat.vhd` / `ntfs.vhd` (тип VPC/VHD). Загрузиться и посмотреть раздел в «Диски».

## 6. Что сдавать / показывать преподавателю

1. Исходники репозитория и `README.md`.
2. Вывод `python scripts/demo_all.py`.
3. Примеры команд CLI для каждого формата.
4. Для NTFS — скрин/лог форматирования и `list`/`extract` в Ubuntu VM.
5. (По желанию) монтирование ISO/VHD штатными средствами Linux.

## 7. Типичные проблемы

| Проблема | Решение |
|----------|---------|
| Shared Folder пустая / Permission denied | Guest Additions + группа `vboxsf` + перелогин; или `cp` в `$HOME` |
| `pip`/`venv` ошибки на Python 3.14 хоста | В VM используйте системный Python 3.10–3.12 |
| NTFS add/delete не работает | Нужны root + `qemu-nbd`/`guestmount`; проверьте `ls /dev/nbd0p1` |
| `FATtools` / `fs` ImportError `pkg_resources` | `pip install 'setuptools<81'` (уже в requirements) |
| Медленный apt в NAT | Проверьте сеть ВМ; при необходимости смените зеркало Ubuntu |

## 8. Минимальный чек-лист теста

- [ ] `floppy`: create → add → list → extract → replace → delete  
- [ ] `iso`: create → list → extract → add → replace → delete  
- [ ] `vhd-fat`: create → add → list → extract → replace → delete  
- [ ] `vhd-ntfs`: create → format → add → list → extract → replace → delete  
- [ ] (опционально) mount ISO/VHD средствами ОС совпадает с выводом `list`/`extract`
