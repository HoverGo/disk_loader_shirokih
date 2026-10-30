"""Единый CLI: floppy / iso / vhd-fat / vhd-ntfs."""

from __future__ import annotations

import argparse
import sys

from . import __version__, fat_ops, iso_ops, ntfs_ops
from .utils import human_size, print_entries


def _add_common_ops(sub: argparse._SubParsersAction, fmt: str) -> None:
    p_create = sub.add_parser("create", help="Создать новый образ")
    p_create.add_argument("image", help="Путь к файлу образа")
    if fmt == "floppy":
        p_create.add_argument("--label", default="FLOPPY", help="Метка тома")
    elif fmt == "iso":
        p_create.add_argument("--label", default="DISKLAB", help="Volume ID")
        p_create.add_argument(
            "--add",
            nargs="*",
            default=[],
            help="Файлы для добавления при создании",
        )
    elif fmt == "vhd-fat":
        p_create.add_argument("--size-mb", type=int, default=64)
        p_create.add_argument("--label", default="VHDFAT")
    elif fmt == "vhd-ntfs":
        p_create.add_argument("--size-mb", type=int, default=100)
        p_create.add_argument("--label", default="VHDNTFS")
        p_create.add_argument(
            "--no-format",
            action="store_true",
            help="Только создать VHD+MBR, без mkfs.ntfs",
        )

    p_list = sub.add_parser("list", help="Список файлов в образе")
    p_list.add_argument("image")

    p_extract = sub.add_parser("extract", help="Извлечь файлы в каталог")
    p_extract.add_argument("image")
    p_extract.add_argument("dest")

    p_add = sub.add_parser("add", help="Добавить файл в образ")
    p_add.add_argument("image")
    p_add.add_argument("local_file")
    p_add.add_argument("--as", dest="as_name", default=None, help="Имя внутри образа")

    p_del = sub.add_parser("delete", help="Удалить файл из образа")
    p_del.add_argument("image")
    p_del.add_argument("name")

    p_rep = sub.add_parser("replace", help="Заменить файл в образе")
    p_rep.add_argument("image")
    p_rep.add_argument("local_file")
    p_rep.add_argument("--as", dest="as_name", default=None)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="disk-loader",
        description=(
            "Комплекс программ для работы с образами дисков: "
            "флоппи (FAT12), CD/DVD (ISO9660), HDD VHD (FAT/NTFS)."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    fmt = parser.add_subparsers(dest="format", required=True)

    for name, help_text in [
        ("floppy", "Образы флоппи-дисков 1.44 МБ (FAT12, .img)"),
        ("iso", "Образы CD/DVD (ISO 9660 + Joliet, .iso)"),
        ("vhd-fat", "Образы HDD VHD с файловой системой FAT"),
        ("vhd-ntfs", "Образы HDD VHD с файловой системой NTFS"),
    ]:
        p = fmt.add_parser(name, help=help_text)
        ops = p.add_subparsers(dest="command", required=True)
        _add_common_ops(ops, name)

    return parser


def _run_floppy(args: argparse.Namespace) -> None:
    if args.command == "create":
        path = fat_ops.create_floppy(args.image, label=args.label)
        print(f"Создан флоппи-образ: {path} ({human_size(path.stat().st_size)})")
    elif args.command == "list":
        print_entries(fat_ops.list_files(args.image))
    elif args.command == "extract":
        dest = fat_ops.extract_all(args.image, args.dest)
        print(f"Извлечено в {dest}")
    elif args.command == "add":
        fat_ops.add_file(args.image, args.local_file, args.as_name)
        print("Файл добавлен")
    elif args.command == "delete":
        fat_ops.delete_file(args.image, args.name)
        print("Файл удалён")
    elif args.command == "replace":
        fat_ops.replace_file(args.image, args.local_file, args.as_name)
        print("Файл заменён")


def _run_iso(args: argparse.Namespace) -> None:
    if args.command == "create":
        path = iso_ops.create_iso(args.image, vol_ident=args.label, files=args.add)
        print(f"Создан ISO: {path} ({human_size(path.stat().st_size)})")
    elif args.command == "list":
        print_entries(iso_ops.list_files(args.image))
    elif args.command == "extract":
        dest = iso_ops.extract_all(args.image, args.dest)
        print(f"Извлечено в {dest}")
    elif args.command == "add":
        iso_ops.add_file(args.image, args.local_file, args.as_name)
        print("Файл добавлен")
    elif args.command == "delete":
        iso_ops.delete_file(args.image, args.name)
        print("Файл удалён")
    elif args.command == "replace":
        iso_ops.replace_file(args.image, args.local_file, args.as_name)
        print("Файл заменён")


def _run_vhd_fat(args: argparse.Namespace) -> None:
    if args.command == "create":
        path = fat_ops.create_vhd_fat(args.image, size_mb=args.size_mb, label=args.label)
        print(f"Создан VHD (FAT): {path} ({human_size(path.stat().st_size)})")
    elif args.command == "list":
        print_entries(fat_ops.list_files(args.image))
    elif args.command == "extract":
        dest = fat_ops.extract_all(args.image, args.dest)
        print(f"Извлечено в {dest}")
    elif args.command == "add":
        fat_ops.add_file(args.image, args.local_file, args.as_name)
        print("Файл добавлен")
    elif args.command == "delete":
        fat_ops.delete_file(args.image, args.name)
        print("Файл удалён")
    elif args.command == "replace":
        fat_ops.replace_file(args.image, args.local_file, args.as_name)
        print("Файл заменён")


def _run_vhd_ntfs(args: argparse.Namespace) -> None:
    if args.command == "create":
        path = ntfs_ops.create_vhd_ntfs(
            args.image,
            size_mb=args.size_mb,
            label=args.label,
            format_now=not args.no_format,
        )
        print(f"Создан VHD (NTFS): {path} ({human_size(path.stat().st_size)})")
    elif args.command == "list":
        print_entries(ntfs_ops.list_files(args.image))
    elif args.command == "extract":
        dest = ntfs_ops.extract_all(args.image, args.dest)
        print(f"Извлечено в {dest}")
    elif args.command == "add":
        ntfs_ops.add_file(args.image, args.local_file, args.as_name)
        print("Файл добавлен")
    elif args.command == "delete":
        ntfs_ops.delete_file(args.image, args.name)
        print("Файл удалён")
    elif args.command == "replace":
        ntfs_ops.replace_file(args.image, args.local_file, args.as_name)
        print("Файл заменён")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    runners = {
        "floppy": _run_floppy,
        "iso": _run_iso,
        "vhd-fat": _run_vhd_fat,
        "vhd-ntfs": _run_vhd_ntfs,
    }
    try:
        runners[args.format](args)
    except Exception as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
