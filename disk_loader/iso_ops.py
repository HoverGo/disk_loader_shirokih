"""Операции с образами CD/DVD (ISO 9660 + Joliet) через pycdlib."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import List, Optional

import pycdlib

from .utils import as_path, ensure_parent, normalize_image_path


def _iso_name(name: str) -> str:
    """Имя для ISO9660 (верхний регистр, ;1)."""
    base = normalize_image_path(name).lstrip("/").upper()
    if not base.endswith(";1"):
        if "." in base:
            stem, ext = base.rsplit(".", 1)
            base = f"{stem[:8]}.{ext[:3]};1" if len(stem) > 8 or len(ext) > 3 else f"{base};1"
        else:
            base = f"{base[:8]};1" if len(base) > 8 else f"{base};1"
    return "/" + base


def _joliet_name(name: str) -> str:
    base = normalize_image_path(name).lstrip("/")
    return "/" + base


def create_iso(
    path: str | os.PathLike[str],
    vol_ident: str = "DISKLAB",
    files: Optional[List[str | os.PathLike[str]]] = None,
) -> Path:
    image = as_path(path)
    ensure_parent(image)
    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3, vol_ident=vol_ident[:32], joliet=3)
    for item in files or []:
        local = as_path(item)
        if not local.is_file():
            raise FileNotFoundError(local)
        iso.add_file(
            str(local),
            iso_path=_iso_name(local.name),
            joliet_path=_joliet_name(local.name),
        )
    iso.write(str(image))
    iso.close()
    return image


def list_files(image: str | os.PathLike[str]) -> List[str]:
    image_p = as_path(image)
    iso = pycdlib.PyCdlib()
    iso.open(str(image_p))
    names: List[str] = []
    try:
        # Joliet даёт «человеческие» имена
        for child in iso.list_children(joliet_path="/"):
            ident = child.file_identifier()
            if isinstance(ident, bytes):
                ident = ident.decode("utf-16-be", errors="replace")
            if ident in (".", ".."):
                continue
            names.append(ident.rstrip(";1"))
    except Exception:
        for child in iso.list_children(iso_path="/"):
            ident = child.file_identifier()
            if isinstance(ident, bytes):
                ident = ident.decode("ascii", errors="replace")
            if ident in (b".", b"..", ".", ".."):
                continue
            names.append(str(ident).rstrip(";1"))
    finally:
        iso.close()
    return names


def extract_all(image: str | os.PathLike[str], dest: str | os.PathLike[str]) -> Path:
    image_p = as_path(image)
    dest_p = as_path(dest)
    dest_p.mkdir(parents=True, exist_ok=True)
    iso = pycdlib.PyCdlib()
    iso.open(str(image_p))
    try:
        for child in iso.list_children(joliet_path="/"):
            ident = child.file_identifier()
            if isinstance(ident, bytes):
                ident = ident.decode("utf-16-be", errors="replace")
            if ident in (".", "..") or child.is_dir():
                continue
            out_name = ident.rstrip(";1")
            out = dest_p / out_name
            iso.get_file_from_iso(str(out), joliet_path="/" + ident)
    finally:
        iso.close()
    return dest_p


def add_file(
    image: str | os.PathLike[str],
    local_file: str | os.PathLike[str],
    image_name: Optional[str] = None,
) -> None:
    image_p = as_path(image)
    local = as_path(local_file)
    name = image_name or local.name
    iso = pycdlib.PyCdlib()
    iso.open(str(image_p))
    try:
        jpath = _joliet_name(name)
        ipath = _iso_name(name)
        # если файл уже есть — сначала удаляем
        try:
            iso.rm_file(iso_path=ipath, joliet_path=jpath)
        except Exception:
            pass
        iso.add_file(str(local), iso_path=ipath, joliet_path=jpath)
        _rewrite_and_close(iso, image_p)
    except Exception:
        iso.close()
        raise


def delete_file(image: str | os.PathLike[str], image_path: str) -> None:
    image_p = as_path(image)
    name = normalize_image_path(image_path).lstrip("/")
    iso = pycdlib.PyCdlib()
    iso.open(str(image_p))
    try:
        iso.rm_file(iso_path=_iso_name(name), joliet_path=_joliet_name(name))
        _rewrite_and_close(iso, image_p)
    except Exception:
        iso.close()
        raise


def replace_file(
    image: str | os.PathLike[str],
    local_file: str | os.PathLike[str],
    image_name: Optional[str] = None,
) -> None:
    add_file(image, local_file, image_name)


def _rewrite_and_close(iso: pycdlib.PyCdlib, image: Path) -> None:
    """Пишет ISO во временный файл, закрывает исходный и атомарно заменяет."""
    fd, tmp_name = tempfile.mkstemp(suffix=".iso", dir=str(image.parent))
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        iso.write(str(tmp))
        iso.close()
        os.replace(str(tmp), str(image))
    except Exception:
        try:
            iso.close()
        except Exception:
            pass
        if tmp.exists():
            tmp.unlink()
        raise
