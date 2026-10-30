"""Операции с VHD + NTFS.

Создание контейнера — через FATtools (fixed VHD + MBR).
Форматирование и R/W файлов — через системные утилиты (Linux: mkfs.ntfs + ntfs-3g;
Windows: format после Mount-DiskImage при наличии прав администратора).

Чтение каталога/извлечение без монтирования — через FATtools (read-only NTFS).
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional

from FATtools import Volume, partutils, vhdutils

from .utils import as_path, ensure_parent, normalize_image_path


def create_vhd_ntfs(
    path: str | os.PathLike[str],
    size_mb: int = 100,
    label: str = "VHDNTFS",
    format_now: bool = True,
) -> Path:
    """Создаёт fixed VHD с MBR-разделом типа 0x07 (NTFS)."""
    if size_mb < 20:
        raise ValueError("Минимальный размер VHD NTFS — 20 МБ")
    image = as_path(path)
    ensure_parent(image)
    if image.exists():
        image.unlink()
    size = size_mb << 20
    vhdutils.mk_fixed(str(image), size, overwrite="yes")
    disk = Volume.vopen(str(image), "r+b", what="disk")
    # MBR primary; тип выставит get_min_mbrtype; принудительно NTFS после
    partutils.partition(disk, "mbr", options={"mbr_type": 0x07})
    Volume.vclose(disk)

    if format_now:
        try:
            format_ntfs(image, label=label)
        except Exception as exc:
            print(
                f"[!] VHD создан, но автоформатирование NTFS не удалось: {exc}\n"
                f"    Отформатируйте вручную (см. docs/VIRTUALBOX.md)."
            )
    return image


def format_ntfs(image: str | os.PathLike[str], label: str = "VHDNTFS") -> None:
    image_p = as_path(image)
    system = platform.system().lower()
    if system == "linux":
        _format_linux(image_p, label)
    elif system == "windows":
        _format_windows(image_p, label)
    else:
        raise RuntimeError(
            "Автоформатирование NTFS поддерживается на Linux/Windows. "
            "В VirtualBox используйте mkfs.ntfs (см. инструкцию)."
        )


def list_files(image: str | os.PathLike[str]) -> List[str]:
    """Список файлов (read-only через FATtools, если ФС уже NTFS)."""
    image_p = as_path(image)
    root = Volume.vopen(str(image_p), "rb")
    if isinstance(root, str):
        raise RuntimeError(
            f"Не удалось открыть NTFS в {image_p}: {root}. "
            "Возможно, раздел ещё не отформатирован."
        )
    try:
        return list(root.listdir())
    finally:
        try:
            Volume.vclose(root)
        except BaseException:
            try:
                root.close()
            except BaseException:
                pass


def extract_all(image: str | os.PathLike[str], dest: str | os.PathLike[str]) -> Path:
    image_p = as_path(image)
    dest_p = as_path(dest)
    dest_p.mkdir(parents=True, exist_ok=True)

    # Пробуем без монтирования
    try:
        root = Volume.vopen(str(image_p), "rb")
        if not isinstance(root, str):
            names = root.listdir()
            if names:
                Volume.copy_out(root, names, str(dest_p))
            Volume.vclose(root)
            return dest_p
    except Exception:
        pass

    with _mounted(image_p) as mnt:
        for item in Path(mnt).iterdir():
            if item.name.startswith("$"):
                continue
            target = dest_p / item.name
            if item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True)
            else:
                shutil.copy2(item, target)
    return dest_p


def add_file(
    image: str | os.PathLike[str],
    local_file: str | os.PathLike[str],
    image_name: Optional[str] = None,
) -> None:
    local = as_path(local_file)
    name = normalize_image_path(image_name or local.name).lstrip("/")
    with _mounted(as_path(image), writable=True) as mnt:
        dest = Path(mnt) / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local, dest)


def delete_file(image: str | os.PathLike[str], image_path: str) -> None:
    name = normalize_image_path(image_path).lstrip("/")
    with _mounted(as_path(image), writable=True) as mnt:
        target = Path(mnt) / name
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()


def replace_file(
    image: str | os.PathLike[str],
    local_file: str | os.PathLike[str],
    image_name: Optional[str] = None,
) -> None:
    local = as_path(local_file)
    name = image_name or local.name
    try:
        delete_file(image, name)
    except FileNotFoundError:
        pass
    add_file(image, local, name)


# --- helpers -----------------------------------------------------------------

class _mounted:
    def __init__(self, image: Path, writable: bool = False):
        self.image = image
        self.writable = writable
        self.mnt: Optional[Path] = None
        self._backend: Optional[str] = None
        self._dev: Optional[str] = None

    def __enter__(self) -> Path:
        self.mnt = Path(tempfile.mkdtemp(prefix="disk_loader_ntfs_"))
        system = platform.system().lower()
        if system == "linux":
            self._mount_linux()
        elif system == "windows":
            self._mount_windows()
        else:
            raise RuntimeError("Монтирование NTFS-образа не поддерживается на этой ОС")
        return self.mnt

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if platform.system().lower() == "linux":
                subprocess.run(["sudo", "umount", str(self.mnt)], check=False)
                if self._dev:
                    subprocess.run(["sudo", "qemu-nbd", "-d", self._dev], check=False)
            elif platform.system().lower() == "windows" and self._backend:
                subprocess.run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-Command",
                        f'Dismount-DiskImage -ImagePath "{self.image}"',
                    ],
                    check=False,
                )
        finally:
            if self.mnt and self.mnt.exists():
                try:
                    self.mnt.rmdir()
                except OSError:
                    pass

    def _mount_linux(self) -> None:
        # Предпочитаем guestmount (libguestfs), иначе qemu-nbd + ntfs-3g
        if shutil.which("guestmount"):
            opts = ["guestmount", "-a", str(self.image), "-m", "/dev/sda1"]
            if not self.writable:
                opts.append("--ro")
            opts.append(str(self.mnt))
            subprocess.run(opts, check=True)
            self._backend = "guestmount"
            return

        if not shutil.which("qemu-nbd"):
            raise RuntimeError(
                "Нужен guestmount или qemu-nbd+ntfs-3g. "
                "Установите: sudo apt install libguestfs-tools qemu-utils ntfs-3g"
            )
        subprocess.run(["sudo", "modprobe", "nbd", "max_part=8"], check=False)
        self._dev = "/dev/nbd0"
        subprocess.run(
            ["sudo", "qemu-nbd", "-c", self._dev, "-f", "vpc", str(self.image)],
            check=True,
        )
        part = f"{self._dev}p1"
        # ждём появления раздела
        subprocess.run(["sleep", "1"], check=False)
        mount_cmd = ["sudo", "mount", "-t", "ntfs-3g"]
        if not self.writable:
            mount_cmd += ["-o", "ro"]
        mount_cmd += [part, str(self.mnt)]
        subprocess.run(mount_cmd, check=True)
        self._backend = "qemu-nbd"

    def _mount_windows(self) -> None:
        # Mount-DiskImage требует VHD и часто — права администратора
        ps = f"""
        $ErrorActionPreference = 'Stop'
        $img = Mount-DiskImage -ImagePath '{self.image}' -PassThru
        $disk = $img | Get-Disk
        $part = $disk | Get-Partition | Where-Object {{ $_.Type -ne 'Reserved' }} | Select-Object -First 1
        if (-not $part.DriveLetter) {{
          $letter = (68..90 | ForEach-Object {{[char]$_}}) |
            Where-Object {{ -not (Get-PSDrive -Name $_ -ErrorAction SilentlyContinue) }} |
            Select-Object -First 1
          $part | Set-Partition -NewDriveLetter $letter
          $part = $disk | Get-Partition | Where-Object {{ $_.DriveLetter }}
        }}
        Write-Output ($part.DriveLetter + ':')
        """
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            check=True,
            capture_output=True,
            text=True,
        )
        letter = result.stdout.strip().splitlines()[-1].strip()
        # junction / symlink в temp через subst не нужен — копируем через букву
        # переназначаем self.mnt на букву диска
        if self.mnt and self.mnt.exists():
            try:
                self.mnt.rmdir()
            except OSError:
                pass
        self.mnt = Path(letter + os.sep)
        self._backend = letter


def _format_linux(image: Path, label: str) -> None:
    if shutil.which("guestfish"):
        script = f"""
run
part-init /dev/sda mbr
part-add /dev/sda p 2048 -1
part-set-mbr-id /dev/sda 1 0x07
mkfs ntfs /dev/sda1 label:{label}
"""
        subprocess.run(
            ["guestfish", "-a", str(image)],
            input=script,
            text=True,
            check=True,
        )
        return

    # fallback: qemu-nbd + mkfs.ntfs
    if not shutil.which("mkfs.ntfs") and not shutil.which("mkntfs"):
        raise RuntimeError("Установите ntfs-3g (mkfs.ntfs) или libguestfs-tools")
    mkfs = "mkfs.ntfs" if shutil.which("mkfs.ntfs") else "mkntfs"
    subprocess.run(["sudo", "modprobe", "nbd", "max_part=8"], check=False)
    subprocess.run(
        ["sudo", "qemu-nbd", "-c", "/dev/nbd0", "-f", "vpc", str(image)],
        check=True,
    )
    try:
        subprocess.run(["sleep", "1"], check=False)
        subprocess.run(
            ["sudo", mkfs, "-F", "-L", label, "/dev/nbd0p1"],
            check=True,
        )
    finally:
        subprocess.run(["sudo", "qemu-nbd", "-d", "/dev/nbd0"], check=False)


def _format_windows(image: Path, label: str) -> None:
    ps = f"""
    $ErrorActionPreference = 'Stop'
    $img = Mount-DiskImage -ImagePath '{image}' -PassThru
    $diskNumber = ($img | Get-Disk).Number
    Get-Partition -DiskNumber $diskNumber | Remove-Partition -Confirm:$false -ErrorAction SilentlyContinue
    New-Partition -DiskNumber $diskNumber -UseMaximumSize -AssignDriveLetter | Out-Null
    $letter = (Get-Partition -DiskNumber $diskNumber | Where-Object DriveLetter).DriveLetter
    Format-Volume -DriveLetter $letter -FileSystem NTFS -NewFileSystemLabel '{label}' -Confirm:$false | Out-Null
    Dismount-DiskImage -ImagePath '{image}'
    """
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
