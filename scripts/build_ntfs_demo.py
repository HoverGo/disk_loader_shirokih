#!/usr/bin/env python3
"""Собирает demo_ntfs.vhd с реальной NTFS и файлами (через WSL mkntfs без root)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from FATtools import Volume, partutils, vhdutils  # noqa: E402
from FATtools.partutils import MBR  # noqa: E402

from disk_loader import ntfs_ops  # noqa: E402

OUT = ROOT / "samples" / "images"
VHD = OUT / "demo_ntfs.vhd"
PAYLOAD = ROOT / "samples" / "payload"


def create_container(size_mb: int = 32) -> tuple[int, int]:
    OUT.mkdir(parents=True, exist_ok=True)
    if VHD.exists():
        VHD.unlink()
    vhdutils.mk_fixed(str(VHD), size_mb << 20, overwrite="yes")
    disk = Volume.vopen(str(VHD), "r+b", what="disk")
    partutils.partition(disk, "mbr", options={"mbr_type": 0x07})
    Volume.vclose(disk)

    disk = Volume.vopen(str(VHD), "rb", what="disk")
    disk.seek(0)
    mbr = MBR(disk.read(512), disksize=disk.size)
    off = mbr.partitions[0].offset()
    size = mbr.partitions[0].size()
    Volume.vclose(disk)
    return off, size


def export_partition(offset: int, size: int, dest: Path) -> None:
    with open(VHD, "rb") as fp:
        fp.seek(offset)
        dest.write_bytes(fp.read(size))


def import_partition(offset: int, src: Path) -> None:
    data = src.read_bytes()
    with open(VHD, "r+b") as fp:
        fp.seek(offset)
        fp.write(data)


def _wslpath(win: Path) -> str:
    return subprocess.run(
        ["wsl", "-e", "wslpath", "-a", str(win.resolve())],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def ensure_mkntfs_in_wsl() -> tuple[str, str]:
    prep = ROOT / "scripts" / "wsl_prep_mkntfs.sh"
    prep.write_bytes(prep.read_text(encoding="utf-8").replace("\r\n", "\n").encode())
    wsl_prep = _wslpath(prep)
    r = subprocess.run(
        ["wsl", "-e", "bash", wsl_prep],
        check=True,
        capture_output=True,
        text=True,
    )
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("OK|")][-1]
    _, bin_path, lib_dir = line.split("|", 2)
    return bin_path, lib_dir


def mkfs_partition_file(part_file: Path, label: str = "DEMONTFS") -> None:
    bin_path, lib_dir = ensure_mkntfs_in_wsl()
    wsl_path = _wslpath(part_file)
    cmd = (
        f'export LD_LIBRARY_PATH="{lib_dir}:$LD_LIBRARY_PATH"; '
        f'"{bin_path}" -F -L "{label}" -Q "{wsl_path}"'
    )
    subprocess.run(["wsl", "-e", "bash", "-lc", cmd], check=True)


def _ntfs_tools(bin_path: str, lib_dir: str) -> tuple[str, str, str]:
    """Возвращает (sbin, ntfscp, ntfsls) как POSIX-пути внутри WSL."""
    sbin = bin_path.rsplit("/", 1)[0]
    root_prefix = bin_path.rsplit("/usr/", 1)[0]
    ntfscp = f"{sbin}/ntfscp"
    ntfsls = f"{root_prefix}/usr/bin/ntfsls"
    return sbin, ntfscp, ntfsls


def list_files_via_ntfsls(part_file: Path) -> list[str]:
    bin_path, lib_dir = ensure_mkntfs_in_wsl()
    _, _, ntfsls = _ntfs_tools(bin_path, lib_dir)
    part_wsl = _wslpath(part_file)
    cmd = (
        f'export LD_LIBRARY_PATH="{lib_dir}:$LD_LIBRARY_PATH"; '
        f'"{ntfsls}" "{part_wsl}"'
    )
    r = subprocess.run(
        ["wsl", "-e", "bash", "-lc", cmd],
        capture_output=True,
        text=True,
        check=True,
    )
    names = []
    for line in r.stdout.splitlines():
        name = line.strip().rstrip("/")
        if name and name not in {".", ".."} and not name.startswith("$"):
            names.append(name)
    return names


def add_files_via_ntfscp(part_file: Path, files: list[Path]) -> None:
    """Копирует файлы в NTFS-раздел через ntfscp (без FUSE/root)."""
    bin_path, lib_dir = ensure_mkntfs_in_wsl()
    # mkntfs в .../sbin/, ntfscp рядом; Path() на Windows ломает POSIX-пути
    _, ntfscp, _ = _ntfs_tools(bin_path, lib_dir)
    part_wsl = _wslpath(part_file)

    script_lines = [
        "set -e",
        f'export LD_LIBRARY_PATH="{lib_dir}:$LD_LIBRARY_PATH"',
        f'test -x "{ntfscp}"',
    ]
    for f in files:
        src = _wslpath(f)
        script_lines.append(f'"{ntfscp}" "{part_wsl}" "{src}" "{f.name}"')
    script_lines.append("echo COPIED_OK")

    r = subprocess.run(
        ["wsl", "-e", "bash", "-lc", "\n".join(script_lines)],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0 or "COPIED_OK" not in r.stdout:
        raise RuntimeError(f"ntfscp failed: {r.stderr or r.stdout}")


def add_files_via_wsl_fuse(part_file: Path, files: list[Path]) -> None:
    """Монтирует partition.raw через ntfs-3g (FUSE) и копирует файлы."""
    bin_path, lib_dir = ensure_mkntfs_in_wsl()
    # ntfs-3g лежит в usr/bin, а mkntfs — в usr/sbin
    root_prefix = bin_path.rsplit("/usr/", 1)[0]
    ntfs3g = f"{root_prefix}/usr/bin/ntfs-3g"
    part_wsl = _wslpath(part_file)
    copies = [(_wslpath(f), f.name) for f in files]

    script_lines = [
        "set -e",
        f'export LD_LIBRARY_PATH="{lib_dir}:$LD_LIBRARY_PATH"',
        "MNT=/tmp/disk_loader_ntfs_mnt",
        "mkdir -p \"$MNT\"",
        f'"{ntfs3g}" "{part_wsl}" "$MNT"',
    ]
    for src, name in copies:
        script_lines.append(f'cp "{src}" "$MNT/{name}"')
    script_lines += [
        'sync',
        'fusermount -u "$MNT" || umount "$MNT"',
        'echo COPIED_OK',
    ]
    r = subprocess.run(
        ["wsl", "-e", "bash", "-lc", "\n".join(script_lines)],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0 or "COPIED_OK" not in r.stdout:
        raise RuntimeError(f"FUSE copy failed: {r.stderr or r.stdout}")


def add_files_via_mount(part_file: Path, files: list[Path]) -> None:
    try:
        for f in files:
            ntfs_ops.add_file(VHD, f)
        return
    except Exception as exc:
        print("Windows mount add failed, trying WSL ntfscp:", exc)
    try:
        add_files_via_ntfscp(part_file, files)
    except Exception as exc:
        print("ntfscp failed, trying WSL FUSE:", exc)
        add_files_via_wsl_fuse(part_file, files)


def main() -> None:
    print("Creating VHD+MBR…")
    offset, size = create_container(32)
    print(f"  partition offset={offset}, size={size}")

    payload_files = []
    if PAYLOAD.exists():
        payload_files = sorted(p for p in PAYLOAD.iterdir() if p.is_file())
    if not payload_files:
        PAYLOAD.mkdir(parents=True, exist_ok=True)
        for name, text in {
            "readme.txt": "NTFS demo file\n",
            "info.txt": "disk_loader NTFS sample\n",
        }.items():
            p = PAYLOAD / name
            p.write_text(text, encoding="utf-8")
            payload_files.append(p)

    work = OUT / ".ntfs_work"
    work.mkdir(parents=True, exist_ok=True)
    part = work / "partition.raw"
    export_partition(offset, size, part)
    print("Formatting NTFS via WSL mkntfs…")
    mkfs_partition_file(part, "DEMONTFS")

    try:
        print("Adding files via WSL ntfscp…")
        try:
            add_files_via_ntfscp(part, payload_files)
        except Exception as first_exc:
            print("ntfscp failed, trying FUSE:", first_exc)
            add_files_via_wsl_fuse(part, payload_files)
        import_partition(offset, part)
        try:
            names = list_files_via_ntfsls(part)
        except Exception:
            try:
                names = ntfs_ops.list_files(VHD)
            except Exception:
                names = [p.name for p in payload_files]
        print("files:", names)
        (OUT / "demo_ntfs.READY.txt").write_text(
            "NTFS готов, файлы внутри образа.\n"
            f"Содержимое: {', '.join(names)}\n",
            encoding="utf-8",
        )
        ready_note = OUT / "demo_ntfs.README.txt"
        if ready_note.exists():
            ready_note.unlink()
    except Exception as exc:
        import_partition(offset, part)
        (OUT / "demo_ntfs.README.txt").write_text(
            "Образ demo_ntfs.vhd содержит отформатированную NTFS (пустой том).\n"
            "Файлы не добавлены (нужны ntfscp/FUSE или админ Windows).\n"
            "Добавьте вручную:\n"
            "  python -m disk_loader vhd-ntfs add samples/images/demo_ntfs.vhd samples/hello.txt\n"
            f"\nДетали: {exc}\n",
            encoding="utf-8",
        )
        print("NTFS volume imported; file copy issue:", exc)

    # убрать сырой раздел из репозитория
    shutil.rmtree(work, ignore_errors=True)
    print("Done:", VHD, VHD.stat().st_size)


if __name__ == "__main__":
    main()
