"""Сборка технической документации (Word) в корне проекта."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Disk_Loader_Dokumentaciya.docx"


def main() -> None:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2)

    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)

    def h(text: str, level: int = 1) -> None:
        p = doc.add_heading(text, level=level)
        for run in p.runs:
            run.font.color.rgb = RGBColor(0, 0, 0)

    def para(text: str, bold: bool = False) -> None:
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.bold = bold
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)

    def bullet(text: str) -> None:
        p = doc.add_paragraph(text, style="List Bullet")
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)

    def add_table(headers: list[str], rows: list[list[str]]) -> None:
        table = doc.add_table(rows=1 + len(rows), cols=len(headers))
        table.style = "Table Grid"
        for i, htxt in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = htxt
            for run in cell.paragraphs[0].runs:
                run.bold = True
                run.font.name = "Times New Roman"
                run.font.size = Pt(11)
        for r_i, row in enumerate(rows):
            for c_i, val in enumerate(row):
                cell = table.rows[r_i + 1].cells[c_i]
                cell.text = val
                for run in cell.paragraphs[0].runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(11)
        doc.add_paragraph()

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("Disk Loader")
    r.bold = True
    r.font.size = Pt(20)
    r.font.name = "Times New Roman"

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("Техническая документация")
    r.font.size = Pt(14)
    r.font.name = "Times New Roman"

    sub2 = doc.add_paragraph()
    sub2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub2.add_run(
        "Комплекс программ для работы с образами дисков: "
        "флоппи (FAT12), CD/DVD (ISO 9660), HDD VHD (FAT/NTFS)"
    )
    r.font.size = Pt(12)
    r.font.name = "Times New Roman"

    para(
        "Документ описывает назначение системы, архитектуру, взаимодействие с "
        "операционной системой, программный интерфейс модулей и конкретную роль "
        "методов используемых библиотек."
    )

    # ----- 1 -----
    h("1. Назначение")
    para(
        "Disk Loader - программный комплекс для создания и модификации файлов-образов "
        "накопителей. Образ диска - это обычный файл на компьютере, внутри которого "
        "расположена разметка «виртуального диска» и файловая система. Проводник ОС "
        "сам по себе содержимое такого файла не показывает (кроме случая явного "
        "монтирования). Программа читает и изменяет структуры файловой системы "
        "внутри файла-образа."
    )
    para("Поддерживаемые форматы:")
    add_table(
        ["Тип носителя", "Расширение", "Файловая система", "Модуль"],
        [
            ["Дискета 1.44 МБ", ".img", "FAT12", "floppy / fat_ops"],
            ["CD/DVD", ".iso", "ISO 9660 + Joliet", "iso / iso_ops"],
            ["HDD (VHD)", ".vhd", "FAT16/FAT32", "vhd-fat / fat_ops"],
            ["HDD (VHD)", ".vhd", "NTFS", "vhd-ntfs / ntfs_ops"],
        ],
    )
    para(
        "Для каждого формата реализованы операции: создание образа, просмотр списка "
        "файлов, извлечение, добавление, замена и удаление файлов."
    )

    # ----- 2 -----
    h("2. Установка и запуск")
    para("Требования: Python 3.10+, зависимости из requirements.txt.")
    bullet("make install - создание виртуального окружения и установка зависимостей")
    bullet("make run - запуск графического интерфейса")
    bullet("make exe - сборка одного исполняемого файла dist/DiskLoader.exe")
    bullet("make demo - автоматический прогон операций в консоли")
    bullet("make cli-help - справка командной строки")
    para(
        "На Windows без GNU Make используется make.cmd (из cmd: make run; "
        "из PowerShell: .\\make run). Альтернативы: run_gui.bat, "
        "python -m disk_loader.gui, dist\\DiskLoader.exe."
    )
    para("Примеры CLI:")
    bullet("python -m disk_loader floppy list samples/images/demo_floppy.img")
    bullet("python -m disk_loader iso extract samples/images/demo_cd.iso demos/out")
    bullet("python -m disk_loader vhd-fat add demos/disk.vhd samples/hello.txt")

    # ----- 3 -----
    h("3. Архитектура")
    para("Система построена послойно:")
    bullet(
        "Уровень интерфейса: gui.py (tkinter) и cli.py (argparse). "
        "Только сбор параметров и вызов операций."
    )
    bullet(
        "Уровень операций: fat_ops.py, iso_ops.py, ntfs_ops.py - единый набор "
        "функций create / list_files / extract_all / add_file / delete_file / replace_file."
    )
    bullet(
        "Уровень библиотек: FATtools (FAT, VHD, частично NTFS), pycdlib (ISO 9660/Joliet)."
    )
    bullet(
        "Уровень ОС: для записи в NTFS используется монтирование тома "
        "(Windows Mount-DiskImage / Linux ntfs-3g или guestmount)."
    )
    para(
        "Графический интерфейс и CLI вызывают одни и те же функции модулей операций. "
        "Тяжёлые действия в GUI выполняются в фоновом потоке, чтобы окно не блокировалось."
    )

    h("3.1. Структура проекта", 2)
    add_table(
        ["Путь", "Назначение"],
        [
            ["disk_loader/gui.py", "Графический интерфейс"],
            ["disk_loader/cli.py", "Командная строка"],
            ["disk_loader/fat_ops.py", "Флоппи FAT12 и VHD+FAT"],
            ["disk_loader/iso_ops.py", "Образы ISO 9660 + Joliet"],
            ["disk_loader/ntfs_ops.py", "VHD+NTFS, монтирование"],
            ["disk_loader/utils.py", "Пути, размеры, нормализация имён"],
            ["samples/images/", "Готовые демонстрационные образы"],
            ["samples/hello.txt, hello2.txt", "Тестовые файлы для add/replace"],
            ["scripts/demo_all.py", "Автоматический прогон операций"],
            ["Makefile, make.cmd", "Цели сборки и запуска"],
        ],
    )

    # ----- 4 -----
    h("4. Взаимодействие с операционной системой")
    para(
        "В типичном сценарии программа работает не с буквой диска ОС, а с файлом "
        "образа (.img / .iso / .vhd). Роль ОС зависит от формата."
    )

    h("4.1. Общие сервисы ОС", 2)
    bullet(
        "Создание, чтение и запись файла образа - стандартный файловый API "
        "(через Python open / pathlib)."
    )
    bullet("Диалоги выбора файла и папки - системные окна (tkinter.filedialog).")
    bullet(
        "Извлечение содержимого - запись обычных файлов в выбранный каталог файловой "
        "системы ОС."
    )

    h("4.2. FAT и ISO - без монтирования", 2)
    para(
        "Для флоппи, VHD+FAT и ISO программа открывает файл образа и поручает "
        "библиотеке разобрать структуры файловой системы внутри файла "
        "(таблицы FAT и каталоги, либо дескрипторы ISO/Joliet)."
    )
    bullet("ОС не назначает образу букву диска.")
    bullet("Права администратора не требуются.")
    bullet(
        "Изменение образа для ОС выглядит как изменение одного файла; "
        "Проводник содержимое «внутри» не показывает."
    )

    h("4.3. VHD+NTFS - с участием ОС", 2)
    para(
        "Создание контейнера VHD и MBR-раздела типа 0x07 выполняется библиотекой "
        "FATtools на уровне файла. Полноценное форматирование NTFS и запись файлов "
        "надёжнее выполнять через монтирование:"
    )
    bullet(
        "Windows: Mount-DiskImage (PowerShell) подключает VHD как диск, появляется "
        "буква тома; файлы копируются обычными средствами; затем Dismount-DiskImage. "
        "Требуются права администратора."
    )
    bullet(
        "Linux: guestmount либо qemu-nbd + ntfs-3g монтируют раздел в каталог; "
        "копирование через shutil; затем umount."
    )
    para(
        "Чтение каталога NTFS без монтирования пытается выполнить FATtools "
        "(режим только чтения); на части конфигураций Windows это может быть "
        "нестабильно."
    )

    para("Краткий итог:", bold=True)
    bullet("FAT/ISO: ОС предоставляет доступ к файлу; логика ФС - внутри программы.")
    bullet(
        "NTFS (запись): ОС временно превращает файл VHD в том; программа копирует "
        "файлы средствами ОС."
    )

    # ----- 5 -----
    h("5. Программный интерфейс операций")
    para(
        "Независимо от формата смысловой набор функций одинаков. Реализации "
        "находятся в fat_ops, iso_ops и ntfs_ops."
    )
    add_table(
        ["Функция", "Назначение"],
        [
            ["create_* / create_iso / create_vhd_*", "Создать новый файл-образ"],
            ["list_files(image)", "Список имён файлов внутри образа"],
            ["extract_all(image, dest)", "Извлечь содержимое в каталог ОС"],
            ["add_file(image, local, name=None)", "Добавить локальный файл в образ"],
            ["delete_file(image, name)", "Удалить файл из образа"],
            [
                "replace_file(image, local, name=None)",
                "Заменить содержимое (обычно удаление + добавление)",
            ],
        ],
    )

    h("5.1. Графический интерфейс", 2)
    bullet(
        "Поле «Файл образа» и кнопка «Обзор...» - выбор существующего образа "
        "для list / extract / add / replace / delete."
    )
    bullet(
        "Кнопка «Создать новый образ» открывает отдельное окно с полями «Папка» и "
        "«Имя файла»; поля текущего образа при этом не подменяются."
    )
    bullet(
        "При смене типа образа слева сбрасываются путь к образу, локальный файл, "
        "имя внутри образа и список содержимого."
    )
    bullet(
        "Параметры создания (метка тома, размер VHD, опция NTFS без format) "
        "задаются на левой панели."
    )

    # ----- 6 -----
    h("6. Как код взаимодействует с образами")
    para(
        "Ниже - конкретная роль методов библиотек и порядок вызовов в модулях проекта."
    )

    h("6.1. FATtools (флоппи и VHD+FAT)", 2)
    para(
        "FATtools работает с образом как с потоком секторов. Библиотека интерпретирует "
        "boot-сектор, таблицы FAT, каталоги и цепочки кластеров."
    )
    add_table(
        ["Метод FATtools", "Что делает"],
        [
            [
                "Volume.vopen(path, mode, what=...)",
                "Открывает файл. По расширению .vhd выбирает VHD-контейнер, иначе raw. "
                "what=\"disk\" - сырой диск; по умолчанию ищет файловую систему "
                "(у флоппи без MBR, у VHD - на разделе). Возвращает объект тома "
                "(корневой каталог) или disk.",
            ],
            ["Volume.vclose(...)", "Закрывает том/диск, сбрасывает буферы в файл."],
            [
                "mkfat.fat_mkfs(stream, size, params)",
                "Форматирует поток в FAT12/16/32: boot, таблицы FAT, корневой каталог, "
                "метка тома. Для размера дискеты 1.44 МБ выбирается FAT12.",
            ],
            [
                "vhdutils.mk_fixed(name, size)",
                "Создаёт fixed VHD: выделяет файл нужного размера и пишет footer "
                "conectix (формат Microsoft VHD).",
            ],
            [
                "partutils.partition(disk, \"mbr\")",
                "Записывает MBR и один primary-раздел внутри VHD.",
            ],
            ["root.listdir()", "Читает записи каталога FAT, возвращает имена."],
            [
                "root.opendir(name) / root.mkdir(name)",
                "Открыть или создать подкаталог.",
            ],
            [
                "root.erase(name)",
                "Удалить файл или каталог: правит каталог и освобождает кластеры в FAT.",
            ],
            [
                "dest.create(name, clusters)",
                "Создать файл и заранее выделить нужное число кластеров.",
            ],
            [
                "Volume.copy_in([файлы], dest_dir)",
                "Копирование с диска ОС внутрь образа: чтение локального файла кусками, "
                "create + write в виртуальный каталог, обновление FAT.",
            ],
            [
                "Volume.copy_out(root, names, папка)",
                "Копирование из образа на диск ОС: чтение кластеров файлов и запись "
                "обычных файлов в каталог.",
            ],
        ],
    )

    para("Порядок вызовов в fat_ops:", bold=True)
    bullet(
        "create_floppy: open/truncate файла 1 474 560 байт "
        "(80 x 18 x 2 x 512) -> vopen(what=\"disk\") -> fat_mkfs -> vclose."
    )
    bullet(
        "create_vhd_fat: mk_fixed -> vopen(disk) -> partition -> "
        "vopen(partition0) -> fat_mkfs -> vclose."
    )
    bullet("list_files: vopen -> listdir (с рекурсивным обходом через opendir).")
    bullet(
        "add_file: vopen(r+b) -> при необходимости mkdir -> erase при конфликте "
        "имени -> временный файл с нужным basename -> copy_in."
    )
    bullet("delete_file: erase.")
    bullet("extract_all: listdir + copy_out.")
    bullet("replace_file: delete_file (если был) + add_file.")
    para(
        "Взаимодействие с ОС ограничено доступом к файлу .img/.vhd. "
        "Монтирование не используется."
    )

    h("6.2. pycdlib (ISO 9660 + Joliet)", 2)
    para(
        "pycdlib хранит и сериализует структуру CD/DVD-образа. Каждый файл может "
        "иметь два имени: короткое ISO9660 (например /README.TXT;1) и длинное Joliet."
    )
    add_table(
        ["Метод pycdlib", "Что делает"],
        [
            ["PyCdlib()", "Создаёт объект работы с ISO."],
            [
                "iso.new(..., joliet=3, vol_ident=...)",
                "Инициализирует пустой образ: primary volume descriptor, дерево Joliet, "
                "пустой корень.",
            ],
            [
                "iso.open(path)",
                "Читает существующий .iso, разбирает дескрипторы и каталоги.",
            ],
            [
                "iso.add_file(local, iso_path=..., joliet_path=...)",
                "Добавляет содержимое локального файла в образ под обоими именами.",
            ],
            [
                "iso.list_children(joliet_path=\"/\")",
                "Перечисляет записи каталога (имя, файл/каталог).",
            ],
            [
                "iso.get_file_from_iso(out_path, joliet_path=...)",
                "Извлекает данные файла из ISO и записывает обычный файл на диск ОС.",
            ],
            [
                "iso.rm_file(iso_path=..., joliet_path=...)",
                "Удаляет файл из обоих пространств имён.",
            ],
            [
                "iso.write(path)",
                "Сериализует структуру в файл .iso (логические сектора и каталоги).",
            ],
            ["iso.close()", "Освобождает ресурсы."],
        ],
    )
    para(
        "После add/delete модуль iso_ops вызывает _rewrite_and_close: iso.write во "
        "временный файл, затем os.replace поверх исходного .iso (атомарная замена). "
        "Оптический привод не требуется: используется только файл .iso."
    )

    h("6.3. NTFS (ntfs_ops + FATtools + ОС)", 2)
    add_table(
        ["Этап", "Реализация"],
        [
            [
                "Создание контейнера",
                "FATtools: mk_fixed + partition с типом раздела 0x07 (NTFS).",
            ],
            [
                "Форматирование",
                "Linux: mkfs.ntfs; Windows: Mount-DiskImage + Format-Volume "
                "(нужны права администратора).",
            ],
            [
                "list_files / extract (без mount)",
                "Попытка Volume.vopen и read-only доступа FATtools к NTFS.",
            ],
            [
                "extract (запасной путь)",
                "Монтирование тома и копирование через shutil.",
            ],
            [
                "add / delete / replace",
                "Контекстный менеджер _mounted: mount -> операции с файлами тома -> umount.",
            ],
        ],
    )
    para(
        "Запись в NTFS в проекте намеренно опирается на монтирование ОС, а не на "
        "полноценную ручную модификацию MFT библиотекой. Это повышает надёжность, "
        "но на Windows требует повышенных привилегий."
    )

    # ----- 7 -----
    h("7. Демонстрационные данные")
    para("В каталоге samples/images/ поставляются готовые образы:")
    add_table(
        ["Файл", "Содержимое"],
        [
            ["demo_floppy.img", "readme.txt, info.txt"],
            ["demo_cd.iso", "readme.txt, info.txt"],
            ["demo_fat.vhd", "readme.txt, info.txt, data.bin"],
            ["demo_ntfs.vhd", "readme.txt, info.txt, data.bin (см. demo_ntfs.READY.txt)"],
        ],
    )
    para(
        "Тестовые файлы для добавления и замены: samples/hello.txt, samples/hello2.txt. "
        "Пересборка образов: make images, make images-ntfs."
    )

    # ----- 8 -----
    h("8. Зависимости")
    bullet("pycdlib - работа с ISO 9660 и Joliet")
    bullet("FATtools - FAT, fixed VHD, разделы MBR, ограниченная поддержка NTFS")
    bullet("fs, pyfatfs, setuptools - зависимости стека FATtools")
    bullet("tkinter - графический интерфейс (входит в поставку CPython)")
    bullet("PyInstaller - опционально, только для сборки .exe")
    para(
        "Низкоуровневый разбор форматов файловых систем выполняется библиотеками. "
        "Собственный код проекта реализует единый слой операций, интерфейсы, "
        "сценарии создания контейнеров и обвязку монтирования NTFS."
    )

    # ----- 9 -----
    h("9. Ограничения")
    bullet(
        "Запись в VHD+NTFS на Windows без прав администратора, как правило, недоступна."
    )
    bullet(
        "Read-only список NTFS через FATtools может не сработать на конкретной "
        "конфигурации; тогда нужен mount."
    )
    bullet(
        "Операции с ISO при изменении содержимого перезаписывают файл образа целиком "
        "(через временный файл)."
    )
    bullet(
        "Имена в пространстве ISO9660 ограничены правилами 8.3 и суффиксом ;1; "
        "человекочитаемые имена обеспечиваются Joliet."
    )

    # ----- 10 -----
    h("10. Типовой рабочий сценарий")
    bullet("Установить зависимости: make install")
    bullet("Запустить UI: make run")
    bullet(
        "Выбрать тип образа, открыть файл из samples/images через «Обзор...», "
        "выполнить «Список файлов»"
    )
    bullet("При необходимости извлечь файлы в каталог, добавить или заменить hello.txt")
    bullet(
        "Для создания нового образа использовать «Создать новый образ» "
        "(отдельные поля папки и имени файла)"
    )
    bullet(
        "Для VHD+NTFS учитывать необходимость монтирования и прав администратора "
        "при операциях записи"
    )

    doc.save(OUT)
    print(f"saved: {OUT}")
    print(f"size: {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
