#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VHD="$ROOT/samples/images/demo_ntfs.vhd"
WORK="$ROOT/samples/images/.ntfs_work"
EXTRACT="$WORK/ntfs_extract"

mkdir -p "$EXTRACT"
cd "$EXTRACT"

if ! ls ntfs-3g_*.deb >/dev/null 2>&1; then
  apt-get download ntfs-3g
fi
dpkg-deb -x ntfs-3g_*.deb root
MKNTFS="$(find root -type f -name mkntfs | head -n1)"
if [[ -z "$MKNTFS" ]]; then
  echo "mkntfs not found in deb" >&2
  exit 1
fi
chmod +x "$MKNTFS"
# libntfs may be needed
export LD_LIBRARY_PATH="$(dirname "$MKNTFS")/../lib:$(find root -type d -name lib* | tr '\n' ':')$LD_LIBRARY_PATH"

python3 - <<'PY'
from FATtools import Volume
import os, sys
root = os.environ.get("ROOT_DIR")
vhd = os.path.join(root, "samples/images/demo_ntfs.vhd")
part_path = os.path.join(root, "samples/images/.ntfs_work/partition.raw")
disk = Volume.vopen(vhd, "rb", what="disk")
part = Volume.vopen(vhd, "rb", what="partition0")
print("part size", part.size, "offset", part.tell() if False else "n/a")
# get offset from partition object
offset = part.disk.tell.__self__.offset if False else None
# FATtools disk.partition has .offset attribute via seek base
base = getattr(part, "base", None) or getattr(part, "offset", None)
print("attrs", [a for a in dir(part) if not a.startswith("_")])
size = part.size
# read via low-level: open disk, find mbr partition offset
from FATtools.partutils import MBR
disk.seek(0)
mbr = MBR(disk.read(512), disksize=disk.size)
off = mbr.partitions[0].offset()
psz = mbr.partitions[0].size()
print("mbr off", off, "size", psz)
disk.seek(off)
data = disk.read(psz)
open(part_path, "wb").write(data)
open(os.path.join(root, "samples/images/.ntfs_work/meta.txt"), "w").write(f"{off}\n{psz}\n")
Volume.vclose(disk)
print("exported", part_path, len(data))
PY

# The python above needs ROOT_DIR and FATtools - may not be in WSL.
# Fallback: pure offset read with Python stdlib + struct for VHD/MBR
