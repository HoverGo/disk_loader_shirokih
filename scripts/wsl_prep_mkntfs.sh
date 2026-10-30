#!/usr/bin/env bash
set -euo pipefail
WORK=/tmp/disk_loader_ntfs
mkdir -p "$WORK"
cd "$WORK"
apt-get download ntfs-3g >/dev/null
apt-get download libntfs-3g89t64 >/dev/null 2>&1 || apt-get download libntfs-3g89 >/dev/null 2>&1 || true
apt-get download 'libntfs-3g*' >/dev/null 2>&1 || true
rm -rf root
mkdir root
for d in *.deb; do
  dpkg-deb -x "$d" root || true
done
BIN=$(find "$WORK/root" -type f -name mkntfs | head -n1)
LIB=$(find "$WORK/root" -name 'libntfs-3g.so*' | head -n1)
LIBDIR=$(dirname "$LIB")
chmod +x "$BIN"
export LD_LIBRARY_PATH="$LIBDIR:${LD_LIBRARY_PATH:-}"
echo "BIN=$BIN"
echo "LIBDIR=$LIBDIR"
ldd "$BIN" || true
# smoke: show help
"$BIN" --help 2>&1 | head -n 3 || true
echo "OK|$BIN|$LIBDIR"
