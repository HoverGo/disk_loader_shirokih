"""Операции с FAT-томами через FATtools (floppy raw и VHD)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import List, Optional

from FATtools import Volume, mkfat, partutils, vhdutils

from .utils import as_path, ensure_parent, normalize_image_path


FLOPPY_1440_SIZE = 1474560  # 80×18×2×512


def _open_root(image: Path, mode: str = "r+b"):
    root = Volume.vopen(str(image), mode)
    if isinstance(root, str):
        raise RuntimeError(f"Не удалось открыть ФС в образе {image}: {root}")
    return root


def create_floppy(path: str | os.PathLike[str], label: str = "FLOPPY") -> Path:
    """Создаёт пустой образ дискеты 1.44 МБ (FAT12)."""
    image = as_path(path)
    ensure_parent(image)
    with open(image, "wb") as fp:
        fp.truncate(FLOPPY_1440_SIZE)
    disk = Volume.vopen(str(image), "r+b", what="disk")
    params = {"label": label[:11].upper()}
    mkfat.fat_mkfs(disk, FLOPPY_1440_SIZE, params=params)
    Volume.vclose(disk)
    return image


def create_vhd_fat(
    path: str | os.PathLike[str],
    size_mb: int = 64,
    label: str = "VHDFAT",
) -> Path:
    """Создаёт fixed VHD с одной MBR-партицией и ФС FAT."""
    if size_mb < 8:
        raise ValueError("Минимальный размер VHD FAT — 8 МБ")
    image = as_path(path)
    ensure_parent(image)
    if image.exists():
        image.unlink()
    size = size_mb << 20
    vhdutils.mk_fixed(str(image), size, overwrite="yes")
    disk = Volume.vopen(str(image), "r+b", what="disk")
    partutils.partition(disk, "mbr")
    Volume.vclose(disk)

    part = Volume.vopen(str(image), "r+b", what="partition0")
    mkfat.fat_mkfs(part, part.size, params={"label": label[:11].upper()})
    Volume.vclose(part)
    return image


def list_files(image: str | os.PathLike[str]) -> List[str]:
    root = _open_root(as_path(image), "rb")
    try:
        names: List[str] = []

        def walk(table, prefix: str = "") -> None:
            for name in table.listdir():
                rel = f"{prefix}{name}" if not prefix else f"{prefix}/{name}"
                names.append(rel)
                try:
                    sub = table.opendir(name)
                except Exception:
                    sub = None
                if sub is not None:
                    try:
                        walk(sub, rel)
                    finally:
                        try:
                            sub.close()
                        except Exception:
                            pass

        walk(root)
        return names
    finally:
        Volume.vclose(root)


def extract_all(image: str | os.PathLike[str], dest: str | os.PathLike[str]) -> Path:
    image_p = as_path(image)
    dest_p = as_path(dest)
    dest_p.mkdir(parents=True, exist_ok=True)
    root = _open_root(image_p, "rb")
    try:
        names = root.listdir()
        if names:
            Volume.copy_out(root, names, str(dest_p))
        return dest_p
    finally:
        Volume.vclose(root)


def add_file(
    image: str | os.PathLike[str],
    local_file: str | os.PathLike[str],
    image_name: Optional[str] = None,
) -> None:
    image_p = as_path(image)
    local = as_path(local_file)
    if not local.is_file():
        raise FileNotFoundError(local)

    root = _open_root(image_p, "r+b")
    try:
        target_name = image_name or local.name
        target_name = normalize_image_path(target_name).lstrip("/")
        # поддержка подкаталогов: DIR/FILE.TXT
        if "/" in target_name:
            dir_part, file_part = target_name.rsplit("/", 1)
            cur = root
            for part in dir_part.split("/"):
                if not part:
                    continue
                try:
                    nxt = cur.opendir(part)
                except Exception:
                    nxt = None
                cur = nxt if nxt is not None else cur.mkdir(part)
            dest_table, dest_name = cur, file_part
        else:
            dest_table, dest_name = root, target_name

        if dest_name in dest_table.listdir():
            dest_table.erase(dest_name)

        # copy_in берёт имя из basename локального файла —
        # кладём данные во временный файл с нужным именем
        with tempfile.TemporaryDirectory() as tmpdir:
            staged = Path(tmpdir) / dest_name
            staged.write_bytes(local.read_bytes())
            Volume.copy_in([str(staged)], dest_table)
    finally:
        Volume.vclose(root)


def delete_file(image: str | os.PathLike[str], image_path: str) -> None:
    image_p = as_path(image)
    name = normalize_image_path(image_path).lstrip("/")
    root = _open_root(image_p, "r+b")
    try:
        if "/" in name:
            dir_part, file_part = name.rsplit("/", 1)
            cur = root
            for part in dir_part.split("/"):
                cur = cur.opendir(part)
            cur.erase(file_part)
        else:
            root.erase(name)
    finally:
        Volume.vclose(root)


def replace_file(
    image: str | os.PathLike[str],
    local_file: str | os.PathLike[str],
    image_name: Optional[str] = None,
) -> None:
    """Замена = удаление (если есть) + добавление."""
    local = as_path(local_file)
    target = image_name or local.name
    try:
        delete_file(image, target)
    except Exception:
        pass
    add_file(image, local, target)
