#!/usr/bin/env python3
"""Генерирует готовые демонстрационные образы в samples/images/."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from disk_loader import fat_ops, iso_ops, ntfs_ops  # noqa: E402

OUT = ROOT / "samples" / "images"
PAYLOAD = ROOT / "samples" / "payload"


def prepare_payload() -> dict[str, Path]:
    if PAYLOAD.exists():
        shutil.rmtree(PAYLOAD)
    PAYLOAD.mkdir(parents=True)

    files = {
        "readme.txt": (
            "Демонстрационный файл лабораторной disk_loader\n"
            "Форматы: floppy / ISO / VHD-FAT / VHD-NTFS\n"
        ),
        "info.txt": "Метка: DEMO\nКурс: работа с образами дисков\n",
        "data.bin": bytes(range(256)) + b"DISK-LOADER-DEMO",
    }
    paths = {}
    for name, content in files.items():
        path = PAYLOAD / name
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        paths[name] = path
    return paths


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    files = prepare_payload()

    print("1/4 Floppy FAT12…")
    floppy = OUT / "demo_floppy.img"
    fat_ops.create_floppy(floppy, label="DEMOFLP")
    fat_ops.add_file(floppy, files["readme.txt"])
    fat_ops.add_file(floppy, files["info.txt"])
    print("   ", fat_ops.list_files(floppy))

    print("2/4 ISO 9660…")
    iso = OUT / "demo_cd.iso"
    iso_ops.create_iso(
        iso,
        vol_ident="DEMOCD",
        files=[files["readme.txt"], files["info.txt"]],
    )
    print("   ", iso_ops.list_files(iso))

    print("3/4 VHD + FAT…")
    vhd_fat = OUT / "demo_fat.vhd"
    fat_ops.create_vhd_fat(vhd_fat, size_mb=16, label="DEMOFAT")
    fat_ops.add_file(vhd_fat, files["readme.txt"])
    fat_ops.add_file(vhd_fat, files["info.txt"])
    fat_ops.add_file(vhd_fat, files["data.bin"])
    print("   ", fat_ops.list_files(vhd_fat))

    print("4/4 VHD + NTFS…")
    vhd_ntfs = OUT / "demo_ntfs.vhd"
    # Сначала контейнер; форматирование по возможности
    ntfs_ops.create_vhd_ntfs(vhd_ntfs, size_mb=32, label="DEMONTFS", format_now=True)
    try:
        ntfs_ops.add_file(vhd_ntfs, files["readme.txt"])
        ntfs_ops.add_file(vhd_ntfs, files["info.txt"])
        print("   ", ntfs_ops.list_files(vhd_ntfs))
        (OUT / "demo_ntfs.READY.txt").write_text(
            "NTFS отформатирован, файлы добавлены.\n", encoding="utf-8"
        )
    except Exception as exc:
        print(f"   [!] Файлы в NTFS не добавлены автоматически: {exc}")
        (OUT / "demo_ntfs.README.txt").write_text(
            "Контейнер demo_ntfs.vhd создан (MBR, тип 0x07).\n"
            "На Windows от администратора или в Ubuntu VM:\n"
            "  python -m disk_loader vhd-ntfs create ... (уже есть файл)\n"
            "  # форматирование см. docs/VIRTUALBOX.md и docs/DEMO.md\n"
            f"Причина: {exc}\n",
            encoding="utf-8",
        )

    # манифест
    lines = ["# Демонстрационные образы\n", "| Файл | Описание |\n|------|----------|\n"]
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p.suffix.lower() in {".img", ".iso", ".vhd"}:
            lines.append(f"| `{p.name}` | {p.stat().st_size} байт |\n")
    (OUT / "MANIFEST.md").write_text("".join(lines), encoding="utf-8")
    print("Готово:", OUT)


if __name__ == "__main__":
    main()
