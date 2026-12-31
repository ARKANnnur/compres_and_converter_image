#!/usr/bin/env python3
"""prune_bundle.py — buang Qt plugin/lib yang tidak dipakai dari hasil PyInstaller.

Pemakaian: python3 scripts/prune_bundle.py dist/TexShrink

Yang dibuang:
- plugin imageformats (Qt tidak dipakai memuat gambar — preview pakai Pillow),
  platformthemes (menarik BreezeIcons/GTK3 ±35 MB), styles.
- modul Python PySide6 selain QtCore/QtGui/QtWidgets.
- library top-level di _internal yang tidak lagi direferensikan ELF lain (dicek via ldd).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def is_elf(p: Path) -> bool:
    try:
        with open(p, "rb") as fh:
            return fh.read(4) == b"\x7fELF"
    except OSError:
        return False


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    dist = Path(sys.argv[1]).resolve()
    internal = dist / "_internal"
    if not internal.is_dir():
        print(f"bukan bundle PyInstaller: {dist}", file=sys.stderr)
        return 1

    # 1) plugin & direktori Qt yang tidak dipakai
    for rel in (
        "PySide6/Qt/plugins/imageformats",
        "PySide6/Qt/plugins/platformthemes",
        "PySide6/Qt/plugins/styles",
        "PySide6/Qt/translations",
        "PySide6/Qt/qml",
        "PySide6/translations",
    ):
        shutil.rmtree(internal / rel, ignore_errors=True)

    # 2) modul Python PySide6 berlebih (aplikasi cuma pakai Core/Gui/Widgets)
    pyside = internal / "PySide6"
    if pyside.is_dir():
        for f in pyside.glob("Qt*.so"):
            if not f.name.startswith(("QtCore.", "QtGui.", "QtWidgets.")):
                f.unlink(missing_ok=True)

    # 3) closure ldd: library top-level yang tidak direferensikan file ELF lain
    elf_files = [p for p in internal.rglob("*") if p.is_file() and is_elf(p)]
    needed: set[str] = set()
    for p in elf_files:
        try:
            r = subprocess.run(["ldd", str(p)], capture_output=True, text=True, timeout=30)
            out = r.stdout
        except Exception:
            continue
        for line in out.splitlines():
            line = line.strip()
            if "=>" in line:
                rest = line.split("=>", 1)[1].strip()
                path = rest.split(" (")[0].strip()
                if path.startswith(str(internal) + os.sep):
                    needed.add(Path(path).name)
            elif line.startswith(str(internal) + os.sep):
                needed.add(Path(line.split(" (")[0].strip()).name)

    removed = 0
    for p in internal.iterdir():
        if not p.is_file():
            continue
        name = p.name
        is_lib = name.startswith("lib") or ".so" in name
        if not is_lib:
            continue
        if name.startswith("libpython"):
            continue  # di-dlopen oleh bootloader PyInstaller, bukan DT_NEEDED
        if is_elf(p) and name not in needed:
            try:
                p.unlink()
                removed += 1
            except OSError:
                pass

    total = sum(f.stat().st_size for f in dist.rglob("*") if f.is_file())
    print(f"prune: {removed} lib dibuang, sisa {total / 1048576:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
