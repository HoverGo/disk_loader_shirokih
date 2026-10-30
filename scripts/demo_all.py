#!/usr/bin/env python3
"""Демонстрация всех операций для floppy / ISO / VHD-FAT (и создание VHD-NTFS)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from disk_loader import fat_ops, iso_ops, ntfs_ops  # noqa: E402


def banner(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def main() -> None:
    work = ROOT / "demos" / "workdir"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    sample = work / "readme.txt"
    sample.write_text("Исходный файл лабораторной работы disk_loader\n", encoding="utf-8")
    sample2 = work / "readme_new.txt"
    sample2.write_text("ЗАМЕНЁННЫЙ контент\n", encoding="utf-8")

    # --- FLOPPY ---
    banner("1. Floppy FAT12")
    floppy = work / "floppy.img"
    fat_ops.create_floppy(floppy, label="LABFLOPPY")
    fat_ops.add_file(floppy, sample)
    print("list:", fat_ops.list_files(floppy))
    fat_ops.replace_file(floppy, sample2, "readme.txt")
    out_f = work / "out_floppy"
    fat_ops.extract_all(floppy, out_f)
    print("extracted:", (out_f / "readme.txt").read_text(encoding="utf-8", errors="replace"))
    fat_ops.delete_file(floppy, "readme.txt")
    print("after delete:", fat_ops.list_files(floppy))

    # --- ISO ---
    banner("2. ISO 9660 / Joliet")
    iso = work / "cd.iso"
    iso_ops.create_iso(iso, vol_ident="LABCD", files=[sample])
    print("list:", iso_ops.list_files(iso))
    iso_ops.replace_file(iso, sample2, "readme.txt")
    out_i = work / "out_iso"
    iso_ops.extract_all(iso, out_i)
    print("extracted files:", list(out_i.iterdir()))
    iso_ops.delete_file(iso, "readme.txt")
    print("after delete:", iso_ops.list_files(iso))
    iso_ops.add_file(iso, sample, "notes.txt")
    print("after add:", iso_ops.list_files(iso))

    # --- VHD FAT ---
    banner("3. VHD + FAT")
    vhd = work / "disk_fat.vhd"
    fat_ops.create_vhd_fat(vhd, size_mb=32, label="LABFAT")
    fat_ops.add_file(vhd, sample)
    print("list:", fat_ops.list_files(vhd))
    fat_ops.replace_file(vhd, sample2, "readme.txt")
    out_v = work / "out_vhd_fat"
    fat_ops.extract_all(vhd, out_v)
    print("extracted:", list(out_v.iterdir()))
    fat_ops.delete_file(vhd, "readme.txt")
    print("after delete:", fat_ops.list_files(vhd))

    # --- VHD NTFS (контейнер; format зависит от ОС) ---
    banner("4. VHD + NTFS (создание контейнера)")
    vhd_n = work / "disk_ntfs.vhd"
    ntfs_ops.create_vhd_ntfs(vhd_n, size_mb=50, label="LABNTFS", format_now=False)
    print(f"Создан пустой NTFS-контейнер: {vhd_n}")
    print("Форматирование и R/W — в VirtualBox (см. docs/VIRTUALBOX.md)")

    banner("Готово")
    print(f"Рабочие файлы: {work}")


if __name__ == "__main__":
    main()
