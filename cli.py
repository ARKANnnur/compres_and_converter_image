#!/usr/bin/env python3
"""TexShrink CLI — batch kompres/konversi texture dari terminal atau CI.

Contoh:
  python3 cli.py assets/textures --preset balanced
  python3 cli.py tex/ --preset lossless --dry-run --json
  python3 cli.py raw.png --target webp --quality 80 --output-mode folder --output-dir out
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import engine
import formats

PRESET_QUALITY = {"balanced": 85, "lossless": 100, "max": 65}


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="texshrink-cli",
        description="Kompres/konversi texture batch (mesin yang sama dengan GUI TexShrink).",
    )
    ap.add_argument("paths", nargs="+", help="file atau folder gambar")
    ap.add_argument("--preset", choices=list(PRESET_QUALITY), default="balanced")
    ap.add_argument("--quality", type=int, default=None,
                    help="1-100; override kualitas preset (preset tidak lagi lossless)")
    ap.add_argument("--target", choices=[t.key for t in formats.TARGETS], default="auto")
    ap.add_argument("--role", choices=[r[0] for r in formats.ROLES], default="auto")
    ap.add_argument("--max-dim", type=int, default=0,
                    help="resize sisi terpanjang ke maks N px (0 = tidak diubah)")
    ap.add_argument("--output-mode", choices=["default", "optimized", "folder", "overwrite"],
                    default="default",
                    help="default = ~/Pictures/optimaize (default), optimized = folder optimized/ di sebelah file")
    ap.add_argument("--output-dir", default=None, help="folder output (untuk --output-mode folder)")
    ap.add_argument("--suffix", default="", help="suffix nama file output, mis. _opt")
    ap.add_argument("--name-pattern", default="{name}{ext}",
                    help="pola rename hasil; token: {name} {ext} {parent} {role} {w} {h} {date} "
                         "(default: {name}{ext})")
    ap.add_argument("--no-strip", action="store_true", help="jangan buang metadata")
    ap.add_argument("--no-backup", action="store_true",
                    help="jangan simpan .orig saat --output-mode overwrite")
    ap.add_argument("--dry-run", action="store_true", help="hitung hasil tanpa menulis file")
    ap.add_argument("--json", action="store_true", help="output JSON (untuk CI)")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    files = engine.collect_images(args.paths)
    if not files:
        print("error: tidak ada gambar yang ditemukan (.png/.jpg/.webp/.bmp/.tga/.tif)", file=sys.stderr)
        return 2
    quality = args.quality if args.quality is not None else PRESET_QUALITY[args.preset]
    if not 1 <= quality <= 100:
        print("error: --quality harus 1-100", file=sys.stderr)
        return 2
    lossless = args.preset == "lossless" and args.quality is None
    if args.output_mode == "folder" and not args.output_dir:
        print("error: --output-mode folder butuh --output-dir", file=sys.stderr)
        return 2

    opts = engine.CompressOptions(
        quality=quality,
        target=args.target,
        role=args.role,
        max_dim=max(0, args.max_dim),
        strip=not args.no_strip,
        lossless=lossless,
        output_mode=args.output_mode,
        output_dir=args.output_dir,
        backup=not args.no_backup,
        suffix=args.suffix,
        name_pattern=args.name_pattern,
        dry_run=args.dry_run,
    )

    results: list[engine.JobResult] = []
    for f in files:
        res = engine.process_image(f, opts)
        results.append(res)
        if not args.json:
            name = Path(res.src).name
            if res.status == "ok":
                pct = round((res.before - res.after) * 100 / res.before) if res.before else 0
                dst = f" → {res.out}" if res.out else " (dry-run)"
                print(f"OK     {name}: {engine.human_bytes(res.before)} → "
                      f"{engine.human_bytes(res.after)} (−{pct}%) [{res.target}]{dst}")
            elif res.status == "skipped":
                print(f"SKIP   {name}: {res.message}")
            else:
                print(f"ERROR  {name}: {res.message}")

    ok = [r for r in results if r.status == "ok"]
    skipped = [r for r in results if r.status == "skipped"]
    errors = [r for r in results if r.status not in ("ok", "skipped")]
    before = sum(r.before for r in ok)
    after = sum(r.after for r in ok)
    pct = round((before - after) * 100 / before) if before else 0
    summary = {
        "files": len(files),
        "ok": len(ok),
        "skipped": len(skipped),
        "errors": len(errors),
        "bytes_before": before,
        "bytes_after": after,
        "saved_percent": pct,
        "dry_run": bool(args.dry_run),
    }

    if args.json:
        print(json.dumps({"summary": summary,
                          "results": [r.__dict__ for r in results]}, indent=2))
    else:
        mode = " (dry-run)" if args.dry_run else ""
        print(f"\nTotal: {len(files)} file · {len(ok)} ok · {len(skipped)} dilewati · "
              f"{len(errors)} gagal · {engine.human_bytes(before)} → "
              f"{engine.human_bytes(after)} (−{pct}%){mode}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
