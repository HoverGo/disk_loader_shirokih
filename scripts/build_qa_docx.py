"""Сборка файла с ответами на типичные вопросы."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Voprosy_i_otvety.docx"


QA = [
    (
        "Чем образ диска отличается от обычной папки?",
        "Образ - это один файл, внутри которого лежит разметка диска и файловая система. "
        "ОС сама не показывает файлы из образа в Проводнике, пока образ не смонтируют "
        "или не прочитают специальной программой. Обычная папка - это уже видимая "
        "структура каталогов файловой системы ОС.",
    ),
    (
        "Что такое FAT12, ISO 9660 и NTFS?",
        "Это способы организации файлов на носителе. FAT12 historically используется "
        "на дискетах (в т.ч. 1.44 МБ). ISO 9660 - стандарт файловой системы CD/DVD. "
        "NTFS - основная файловая система современных дисков Windows.",
    ),
    (
        "Зачем нужен Joliet?",
        "В базовом ISO 9660 имена ограничены правилами вроде 8.3 и часто выглядят "
        "как README.TXT;1. Joliet - расширение, которое даёт нормальные длинные имена "
        "(например readme.txt). В проекте файл добавляется сразу в оба пространства имён.",
    ),
    (
        "Что такое VHD?",
        "VHD (Virtual Hard Disk) - файл-контейнер «виртуального жёсткого диска». "
        "Внутри него есть разделы (через MBR) и файловая система (FAT или NTFS), "
        "как на обычном HDD. В проекте создаётся fixed VHD фиксированного размера.",
    ),
    (
        "Почему размер флоппи-образа фиксированный?",
        "Это стандарт дискеты 1.44 МБ: 80 дорожек x 18 секторов x 2 стороны x 512 байт "
        "= 1 474 560 байт. create_floppy создаёт файл именно такого размера и "
        "форматирует его в FAT12.",
    ),
    (
        "Как программа взаимодействует с операционной системой?",
        "Для FAT и ISO ОС даёт только доступ к файлу образа: библиотека сама разбирает "
        "структуры ФС внутри файла, буква диска не нужна, права администратора не "
        "требуются. Для записи в NTFS используется монтирование средствами ОС "
        "(на Windows - Mount-DiskImage, на Linux - ntfs-3g/guestmount): VHD временно "
        "становится томом, файлы копируются обычным способом, затем образ отмонтируется. "
        "На Windows для этого обычно нужны права администратора.",
    ),
    (
        "Как код взаимодействует с образами на уровне библиотек?",
        "Код почти никогда не работает с «буквой диска». Он открывает файл образа и "
        "вызывает методы библиотек. FATtools: Volume.vopen открывает raw/VHD и том ФС; "
        "fat_mkfs форматирует FAT; copy_in/copy_out копируют файлы внутрь/наружу; "
        "listdir/erase/mkdir работают с каталогом. pycdlib: new/open создают или читают "
        "ISO; add_file/rm_file/list_children/get_file_from_iso/write меняют и сохраняют "
        ".iso. Для NTFS создание контейнера - через FATtools, запись файлов - через mount ОС.",
    ),
    (
        "Что конкретно делают ключевые методы FATtools?",
        "Volume.vopen - открыть диск/раздел/том в файле образа. Volume.vclose - закрыть "
        "и сбросить буферы. mkfat.fat_mkfs - записать структуры FAT (boot, таблицы, "
        "корневой каталог). vhdutils.mk_fixed - создать fixed VHD с footer conectix. "
        "partutils.partition - записать MBR и раздел. listdir/opendir/mkdir/erase - "
        "работа с каталогом. copy_in - с диска ОС внутрь образа; copy_out - из образа "
        "в папку ОС.",
    ),
    (
        "Что конкретно делают ключевые методы pycdlib?",
        "PyCdlib.new - инициализировать пустой ISO с Joliet. open - разобрать "
        "существующий .iso. add_file - добавить локальный файл под именами ISO9660 и "
        "Joliet. list_children - список каталога. get_file_from_iso - извлечь файл на "
        "диск ОС. rm_file - удалить файл из образа. write - сериализовать образ в файл. "
        "В проекте после изменения ISO пишется во временный файл и атомарно заменяется "
        "через os.replace.",
    ),
    (
        "Как добавляется файл в FAT-образ?",
        "Открывается том через Volume.vopen в режиме записи. При необходимости "
        "создаются подкаталоги (mkdir). Если имя уже занято - erase. Затем "
        "Volume.copy_in копирует байты локального файла в кластеры образа и обновляет "
        "каталог и таблицы FAT. Для ОС меняется только файл .img/.vhd.",
    ),
    (
        "Как добавляется или удаляется файл в ISO?",
        "pycdlib открывает .iso, при добавлении вызывает add_file (и при конфликте "
        "сначала rm_file), при удалении - rm_file. Затем образ перезаписывается "
        "целиком через временный файл. Оптический привод не нужен.",
    ),
    (
        "Почему NTFS реализован сложнее, чем FAT и ISO?",
        "Надёжная запись NTFS требует корректной работы с MFT и служебными структурами. "
        "В проекте запись сделана через монтирование тома ОС, а не через полноценную "
        "ручную модификацию NTFS библиотекой. Это надёжнее, но зависит от прав и "
        "системных утилит.",
    ),
    (
        "Почему list/extract для NTFS может не работать без прав администратора?",
        "Чтение без mount идёт через FATtools и на части систем Windows нестабильно. "
        "Запасной путь - Mount-DiskImage, а он на Windows требует повышенных прав. "
        "Сам файл демо-образа при этом может быть корректным (рядом есть "
        "demo_ntfs.READY.txt).",
    ),
    (
        "Что делает операция replace?",
        "Замена содержимого файла внутри образа: обычно удаление старого имени "
        "(если было) и добавление нового содержимого под тем же или указанным именем. "
        "В ISO replace фактически сводится к add_file с предварительным удалением.",
    ),
    (
        "Собственный код это или только обёртка над библиотеками?",
        "Собственный каркас: CLI, GUI, единый набор операций для четырёх форматов, "
        "создание VHD и разделов, сценарии демо, обвязка монтирования NTFS, сборка "
        "через make/exe. Низкоуровневый разбор FAT/ISO выполняет FATtools и pycdlib - "
        "это ожидаемо для задачи работы с образами.",
    ),
    (
        "Какие библиотеки используются и зачем?",
        "FATtools - FAT, fixed VHD, MBR-разделы, ограниченное чтение NTFS. "
        "pycdlib - ISO 9660 и Joliet. tkinter - GUI. PyInstaller - только опциональная "
        "сборка одного .exe, к логике лабораторной не относится.",
    ),
    (
        "Где в коде какая логика?",
        "gui.py / cli.py - интерфейс. fat_ops.py - флоппи и VHD+FAT. iso_ops.py - ISO. "
        "ntfs_ops.py - VHD+NTFS и mount. utils.py - вспомогательные функции. "
        "samples/images - готовые демо-образы.",
    ),
    (
        "Как запустить и что показать?",
        "make install, затем make run. Открыть demo_floppy.img / demo_cd.iso / "
        "demo_fat.vhd из samples/images, показать list, extract, add, replace, delete. "
        "Для NTFS показать готовый demo_ntfs.vhd и объяснить ограничение записи без "
        "mount/админа. Создание нового образа - отдельная кнопка с полями папки и имени.",
    ),
    (
        "Чем fixed VHD отличается от динамического?",
        "Fixed VHD сразу занимает на диске весь заявленный размер. Динамический растёт "
        "по мере записи. В проекте используется fixed: проще и предсказуемее для "
        "лабораторных операций.",
    ),
    (
        "Что происходит при создании VHD+FAT по шагам?",
        "1) vhdutils.mk_fixed создаёт файл VHD. 2) Volume.vopen(..., what=\"disk\") "
        "открывает его как диск. 3) partutils.partition пишет MBR и раздел. "
        "4) Volume.vopen(..., what=\"partition0\") открывает раздел. "
        "5) mkfat.fat_mkfs форматирует раздел в FAT.",
    ),
]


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

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("Disk Loader")
    r.bold = True
    r.font.size = Pt(18)
    r.font.name = "Times New Roman"
    for run in title.runs:
        run.font.color.rgb = RGBColor(0, 0, 0)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("Типичные вопросы и ответы")
    r.font.size = Pt(14)
    r.font.name = "Times New Roman"

    intro = doc.add_paragraph()
    r = intro.add_run(
        "Краткие ответы по проекту работы с образами дисков (FAT12, ISO 9660, "
        "VHD FAT/NTFS): архитектура, взаимодействие с ОС, методы библиотек, "
        "ограничения NTFS."
    )
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)

    for i, (q, a) in enumerate(QA, start=1):
        heading = doc.add_heading(f"{i}. {q}", level=2)
        for run in heading.runs:
            run.font.color.rgb = RGBColor(0, 0, 0)
            run.font.name = "Times New Roman"

        p = doc.add_paragraph()
        run = p.add_run(a)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)

    doc.save(OUT)
    print(f"saved: {OUT}")
    print(f"size: {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
