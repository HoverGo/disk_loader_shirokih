"""Общие вспомогательные функции."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Iterable, List


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def as_path(value: str | os.PathLike[str]) -> Path:
    return Path(value).expanduser().resolve()


def list_local_files(src: Path) -> List[Path]:
    if src.is_file():
        return [src]
    if src.is_dir():
        return sorted(p for p in src.rglob("*") if p.is_file())
    raise FileNotFoundError(f"Не найден путь: {src}")


def copy_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def normalize_image_path(path: str) -> str:
    """Нормализует путь внутри образа (POSIX-стиль, без ведущего / для FAT)."""
    p = path.replace("\\", "/").strip()
    while "//" in p:
        p = p.replace("//", "/")
    if p.startswith("./"):
        p = p[2:]
    return p


def human_size(num: int) -> str:
    units = ["B", "KiB", "MiB", "GiB"]
    value = float(num)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} {unit}"
        value /= 1024
    return f"{num} B"


def print_entries(entries: Iterable[str]) -> None:
    items = list(entries)
    if not items:
        print("(пусто)")
        return
    for name in items:
        print(name)
