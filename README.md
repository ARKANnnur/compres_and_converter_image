# TexShrink — Texture Optimizer for Godot
## Download

[Download Latest Release](https://github.com/ARKANnnur/compres_and_converter_image/releases/latest)

**English** · [Bahasa Indonesia](README.id.md)

Desktop app (PySide6) + CLI to **batch-compress and convert game textures**: drag & drop, quality trade-off controls, format conversion (PNG/JPG/WebP/KTX2), **PDF → JPG** and **Images → PDF**, **VRAM estimates**, **before/after preview with zoom + SSIM**, and **per-format badges** showing which format is right for Godot/game textures.

The UI is **bilingual (English / Bahasa Indonesia)** — switch instantly from the language selector in the top-right corner. A built-in **Guide & Marks** tab documents every format and Godot import setting.

![Main window (English)](docs/screenshot-kompres-en.png)
![Before/after preview + SSIM](docs/screenshot-preview-en.jpg)

## Download (ready-to-run app)

Prebuilt Linux x86_64 builds are in `dist/` (attach these to a GitHub **Release** rather than committing them):

| File | What it is | How to run |
|---|---|---|
| `dist/TexShrink-1.0.0-x86_64.AppImage` | Single-file AppImage (~14 MB, self-contained Python + Qt) | `chmod +x TexShrink-1.0.0-x86_64.AppImage && ./TexShrink-1.0.0-x86_64.AppImage` |
| `dist/TexShrink-1.0.0-linux-x86_64.tar.gz` | Portable folder (~15 MB compressed / ~36 MB extracted, no FUSE needed) | `tar -xzf TexShrink-1.0.0-linux-x86_64.tar.gz && ./TexShrink-1.0.0/TexShrink` |

The slim bundle includes only Python, PySide6 and Pillow (unused Qt plugins/libs and numpy are pruned at build time — see `scripts/prune_bundle.py`) — but **not** the external CLI tools (`magick`, `pngquant`, `oxipng`, `jpegoptim`, `cwebp`, `pdftoppm`/`pdfinfo`, optional `ktx`/`toktx`). Install those from your distro (see [Requirements](#requirements)); the status bar tells you which ones are missing.

> Or run straight from source — see [Run from source](#run-from-source).

## Features

- **Batch & drag-and-drop** — drop files/folders onto the window or use the dialogs; folders are scanned recursively (`.godot`, `.git`, `node_modules`, `optimized` skipped).
- **Quality presets**
  - `Balanced` — q85, PNG → pngquant palette, JPG/WebP re-encoded.
  - `Lossless (safe)` — PNG → oxipng, JPG → jpegoptim lossless, WebP → lossless with `-exact`.
  - `Maximum shrink` — q65, most aggressive.
  - `Custom` — free quality slider 10–100.
- **Per-file target format** (badged dropdown): Auto, PNG Lossless, PNG Palette 256 colors, WebP, JPG, KTX2 ETC1S, KTX2 UASTC.
- **Texture roles** (auto-detected from filename): Albedo/Color, Normal Map, **Data/Mask (linear: ORM, roughness, metallic, AO, height, mask…)**, UI/Sprite.
- **Safety rules**
  - Normal maps → PNG Lossless or KTX2 UASTC (linear). Blocked: JPG, PNG Palette, ETC1S, lossy WebP.
  - Data/Mask maps → PNG Lossless or KTX2 UASTC with **linear** transfer function. All lossy targets blocked; WebP only allowed in the Lossless preset.
  - Alpha sources are blocked from JPG (no silent flattening).
  - If the result isn't smaller than the source, the file is skipped and the original is untouched.
  - Output defaults to **`~/Pictures/optimaize/`**; other modes: `optimized/` next to each file, custom folder, or overwrite originals (with `.orig` backup).
  - Overwrite + format change asks for confirmation: originals are **not** deleted; converted results are written next to them, so `res://` references stay safe.
- **Rename results**
  - **Pattern rename** in the Output panel: tokens `{name}`, `{ext}`, `{parent}`, `{role}`, `{w}`, `{h}`, `{date}` (default `{name}{ext}`), e.g. `{name}_{w}x{h}{ext}` → `hero_512x512.webp`. Collisions inside a batch trigger a confirmation dialog.
  - **Manual rename after compressing**: **✏️ Rename**, right-click a row → *Rename result…*, or press **F2**. Renames the actual file on disk and updates the row.
- **Safe metadata handling**: when *Strip metadata* is on, EXIF orientation is applied and non-sRGB ICC profiles are converted to sRGB before stripping, so photos are not rotated or color-shifted. Lossless WebP uses `cwebp -exact` so RGB values under fully transparent pixels are preserved (channel-packing safe).
- **VRAM estimate per texture** in the table (*Est. VRAM*): BC1 4bpp / BC3 8bpp / RGTC/BC5 8bpp / RGBA8 uncompressed + full mipmap chain (×4/3), following the selected role. Actual VRAM depends on Godot's Import settings.
- **Dimension warnings**: detects dimensions that are not multiples of 4 and non-power-of-two (NPOT).
- **Before/after preview + SSIM** (🔍 Preview, double-click, right-click, or **F3**): side-by-side panes, zoom **Fit/50%/75%/100%/150%/200%/400%** + **Ctrl + scroll**, synchronized scrolling, **SSIM** score with a qualitative label, and before → after dimensions. KTX2 is supported via `ktx extract`. SSIM is cached into the row tooltip.
- **KTX2 / Basis Universal** via `ktx create` (primary) or `toktx` (fallback): ETC1S (qlevel 1–255; q85 ≈ 128) and UASTC (quality 0–4 + zstd), mipmaps included, transfer function automatically `srgb` for color and `linear` for normal/data.
- **PDF tab**: batch PDF → JPG (DPI, quality, page range like `1-3,5`, optional max KB per page) and Images → PDF (reorder pages, quality). Outputs go to `~/Pictures/optimaize/`.
- **Persistent state** in `~/.config/texshrink/settings.json`: preset, quality, target, role, max dimension, strip, output mode + chosen folder, backup, suffix, name pattern, PDF settings, language, and window geometry. Reopen the app and everything is as you left it.
- **Bilingual UI** (English / Indonesian) with instant switching; the in-app Guide & Marks tab is bilingual too.
- **CLI** (`cli.py`) for terminal/CI: `--preset`, `--target`, `--role`, `--output-mode`, `--name-pattern`, `--dry-run`, `--json`.
- **Desktop launcher** for KDE/Linux and tool availability in the status bar.

## Format marks for Godot / game textures

| Format | Mark | Best for | Godot notes |
|---|---|---|---|
| PNG Lossless (oxipng) | ✅ Safe | UI, pixel art, alpha sprites, normal maps, data maps | **Required for normal maps & data maps.** 100% quality, saves 5–30%. |
| PNG Palette (pngquant) | ✅ Saves space (stylized) | Flat / stylized / NPR textures | Saves 60–80%; ⚠️ avoid for smooth gradients, normal maps, data maps. |
| WebP | ⭐ Best for source | Albedo, backgrounds, alpha sprites | Lossy + alpha; fully supported by Godot 4. Import with Compress Mode Basis Universal / VRAM Compressed. |
| JPG | ⚠️ Situational | Opaque albedo, photos, backgrounds | Small & lossy; ❌ never for normal maps / data maps / alpha sprites. |
| KTX2 ETC1S (BasisLZ) | ⚠️ Experimental in Godot | Albedo/color (other engines), general export | Godot 4.7: the **KTX2 loader decompresses sRGB .ktx2 to RGBA8** → no VRAM savings yet. For albedo use PNG/WebP + Import **Basis Universal**. |
| KTX2 UASTC | ⚠️ Experimental · linear OK | Normal maps, data maps (linear) | Godot 4.7: **linear** KTX2 stays compressed (BPTC); sRGB (albedo) is decompressed to RGBA8. |
| TGA / BMP | ❌ Not for runtime | Working formats only | Uncompressed, large. Convert to PNG/WebP. |

### Test evidence: KTX2 in Godot 4.7.2 (512×512 + mipmaps)

| File | Godot class | Data format | Size |
|---|---|---|---|
| `tex.ktx2` ETC1S sRGB | `ImageTexture` | `RGBA8` (uncompressed) | 1.4 MB |
| `tex_uastc.ktx2` UASTC sRGB | `ImageTexture` | `RGBA8` (uncompressed) | 1.4 MB |
| `tex_lin.ktx2` ETC1S linear | `ImageTexture` | `BPTC_RGBA` (compressed) | 349 KB |
| `tex.png` (default) | `CompressedTexture2D` | imported by Godot | — |

Godot's KTX2 loader decompresses sRGB KTX2 textures (see [godot-proposals#13660](https://github.com/godotengine/godot-proposals/issues/13660)). Therefore:

- **Albedo/color**: use PNG/JPG/WebP and set Godot **Import → Compress Mode = Basis Universal** (multi-platform) or **VRAM Compressed**. That is the right VRAM-saving path in Godot 4.7.
- **Normal maps / linear data**: KTX2 UASTC stays compressed (BPTC) — safe to use.
- KTX2 export is still useful for normal/data maps, testing, or other engines.

> **Important:** source format only affects repo size & import speed. Shrinking the source **does not necessarily** shrink the exported `.ctex` / VRAM, because Godot re-imports images according to Import settings. **VRAM** is controlled in the **Import** panel:
> - **VRAM Compressed**: desktop defaults to **S3TC** (BC1 4bpp / BC3 8bpp), mobile defaults to **ETC2**; **BC7 (BPTC 8bpp) / ASTC only when High Quality is enabled** — not automatic.
> - **Basis Universal**: compressed to Basis on import; one result for all platforms.
> - **Normal Map**: tick in Import for normal maps. Do not tick for data maps; use a lossless source.

## Platform

- **Linux desktop (X11 / Wayland) — supported & tested** (Fedora 44 KDE Plasma, Python 3.14, PySide6 6.11, Wayland). Other distros should work as long as Python 3.10+ and the CLI tools below are available.
- **CLI (`cli.py`) — headless**: runs in a terminal, over SSH, or in CI without a display.
- **Windows / macOS — untested.** The core is portable (PySide6, `pathlib`, `subprocess` with argument lists, `shutil.which`), so it can theoretically run with Python + all CLI tools installed. Missing: launcher/shortcut support, platform-specific state paths, and smoke tests. Treat as experimental.
- **Web / mobile / Python-less — not supported.** This is a desktop Qt app calling external CLI binaries; no binaries are bundled.
- **Hardware:** CPU only, no GPU needed. Preview loads full images into memory (2048×2048 is fine; 8K+ can be heavy).

## Requirements

- Python 3.10+ with **PySide6** and **Pillow** (`pip install -r requirements.txt` or distro packages). `numpy` is only needed to run the unit tests, not the app.
- External CLI tools (called via subprocess):

| Tool | Fedora package | Used for |
|---|---|---|
| `magick` | `ImageMagick` | fallback encoder, resize, conversion |
| `pngquant` | `pngquant` | PNG palette (lossy) |
| `oxipng` | `oxipng` | PNG lossless |
| `jpegoptim` | `jpegoptim` | JPG lossless optimize |
| `cwebp` | `libwebp-tools` | WebP |
| `pdftoppm`, `pdfinfo` | `poppler-utils` | PDF → JPG |
| `ktx`, `toktx` (optional) | KTX-Software | KTX2 / Basis Universal (`ktx create` preferred) |

```bash
# Fedora
sudo dnf install python3-pyside6 python3-pillow python3-numpy ImageMagick pngquant \
    oxipng jpegoptim libwebp-tools poppler-utils

# Debian/Ubuntu (package names may vary by release)
sudo apt install python3-pyside6 python3-pil python3-numpy imagemagick pngquant \
    oxipng jpegoptim webp poppler-utils
```

### Install KTX-Software (no root)

```bash
VER=4.4.2
base="https://github.com/KhronosGroup/KTX-Software/releases/download/v$VER"
mkdir -p ~/.local/opt/ktx-$VER && cd ~/.local/opt/ktx-$VER
curl -fsSLO "$base/KTX-Software-$VER-Linux-x86_64.tar.bz2"
curl -fsSLO "$base/KTX-Software-$VER-Linux-x86_64.tar.bz2.sha1"
sha1sum -c KTX-Software-$VER-Linux-x86_64.tar.bz2.sha1
tar -xjf KTX-Software-$VER-Linux-x86_64.tar.bz2
mkdir -p ~/.local/bin
for b in ktx toktx; do
  ln -sf ~/.local/opt/ktx-$VER/KTX-Software-$VER-Linux-x86_64/bin/$b ~/.local/bin/$b
done
```

## Run from source

```bash
pip install -r requirements.txt
python3 main.py            # open the GUI
python3 main.py gambar/    # open the GUI and preload files/folders
```

### CLI (terminal / CI)

```bash
# compress a folder with the balanced preset → ~/Pictures/optimaize
python3 cli.py assets/textures --preset balanced

# output to optimized/ next to each file
python3 cli.py assets/textures --preset balanced --output-mode optimized

# lossless everything + dry-run to preview savings
python3 cli.py assets/textures --preset lossless --dry-run

# JSON output for CI (exit code 1 on errors)
python3 cli.py assets/textures --preset balanced --json

# convert to WebP q80 into a custom folder with a rename pattern
python3 cli.py raw/*.png --target webp --quality 80 --output-mode folder --output-dir out \
    --name-pattern '{name}_{w}x{h}{ext}'

# force a role & KTX2 target (normal map, linear)
python3 cli.py tex/*.png --target ktx2_uastc --role normal
```

Full options: `python3 cli.py --help`. See the [User Guide](docs/USER_GUIDE.md) for a walkthrough.

### Desktop launcher (KDE/Linux)

Create `~/.local/share/applications/texshrink.desktop` (copy to `~/Desktop/TexShrink.desktop` and `chmod +x`):

```ini
[Desktop Entry]
Type=Application
Version=1.0
Name=TexShrink
Comment=Texture optimizer for Godot (batch compress, convert, PDF, KTX2)
Exec=/usr/bin/python3 /path/to/compres_and_converter_image/main.py %F
Icon=/path/to/compres_and_converter_image/assets/icon.svg
Terminal=false
Categories=Graphics;2DGraphics;RasterGraphics;
StartupNotify=true
StartupWMClass=texshrink
MimeType=image/png;image/jpeg;image/webp;application/pdf;
```

## Building a release

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) and `scripts/build_release.sh`. The script runs PyInstaller (one-folder), wraps it into an AppImage with `appimagetool`, and creates a portable `.tar.gz`. Artifacts land in `dist/` (ignored by git — attach them to a GitHub Release).

## Usage in short

1. Drag files/folders onto the window (or **Add Files / Add Folder**).
2. Pick a **preset** + optional **Target format** (global or per row), **Texture role**, max dimensions, output location/pattern.
3. Check the **Status** column (warnings for unsafe combos and NPOT / non-multiple-of-4 sizes) and **Est. VRAM**.
4. Click **▶ Compress All**. Results go to `~/Pictures/optimaize/` by default.
5. Select a result row and click **🔍 Preview** (or F3) for before/after + SSIM.
6. Want a different name? Set **Result name pattern** before compressing, or afterwards use **✏️ Rename** / right-click / **F2**.
7. In Godot, configure **Import → Compress Mode** according to texture type (see the in-app Guide tab).

## Files & state

- **Default output:** `~/Pictures/optimaize/`
- **App state:** `~/.config/texshrink/settings.json` (created on close; delete to reset)
- **CLI default output** is also `~/Pictures/optimaize/`; use `--output-mode optimized|folder` for other locations.

## Project structure

```
main.py            # QApplication + MainWindow, 3 tabs: Compress | PDF | Guide + PreviewDialog
cli.py             # CLI for batch/CI (--preset, --dry-run, --json, ...)
i18n.py            # Indonesian ⇄ English translations (runtime language switch)
settings.py        # default output folder (~/Pictures/optimaize) + JSON state
engine.py          # Qt-free pipeline: compress/convert, PDF, KTX2, VRAM estimate
compare.py         # SSIM + image loader for previews (incl. KTX2 via ktx extract)
formats.py         # format registry, Godot badges/marks, roles & validation rules
workers.py         # QThread workers (parallel batch compress, PDF, images→PDF)
assets/icon.svg    # application icon
docs/              # screenshots, user guide, development notes
tests/test_engine.py  # unittest suite
requirements.txt   # Python dependencies
LICENSE            # MIT
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```

42 tests cover PNG palette/lossless compression, alpha & normal/data-map rules, WebP/JPG conversion, WebP lossless `-exact` (hidden RGB preserved), EXIF orientation → WebP, resize, overwrite+backup, overwrite+conversion keeping originals, suffix/folder output, dry-run, VRAM estimate, SSIM, KTX2 preview, PDF→JPG + max KB + page ranges, images→PDF, ETC1S qlevel mapping, KTX2 ETC1S/UASTC via `ktx create` (linear vs sRGB transfer), CLI (`--dry-run`, `--json`, real run, `--name-pattern`), default output folder, rename pattern rendering & collision detection, and settings round-trip.

## Engine used

- PNG lossless: `oxipng -q -o4 --strip safe` (fallback `magick`)
- PNG palette: `pngquant --quality=MIN-Q --speed 1 --strip --force` then `oxipng -o2`
- JPG: `magick -auto-orient -strip -sampling-factor 4:2:0 -interlace JPEG -quality Q` (lossless: `jpegoptim --strip-all`)
- WebP: `cwebp -q Q -m 6 -metadata none` (lossless: `cwebp -lossless -exact -z 9`)
- KTX2: `ktx create --format R8G8B8A8_SRGB|UNORM --assign-tf srgb|linear --generate-mipmap --encode basis-lz --qlevel N` or `--encode uastc --uastc-quality 0-4 --zstd 18`; fallback `toktx --t2 --encode etc1s|uastc ...`
- PDF → JPG: `pdftoppm -jpeg -jpegopt quality=Q -r DPI`, then `magick` / `jpeg:extent` when a max KB target is set
- Images → PDF: Pillow (`Image.save(..., "PDF")`)

## Notes & limitations

- **KTX2 sRGB in Godot 4.7** is still decompressed to RGBA8 by the KTX2 loader (see evidence above). Use Compress Mode **Basis Universal** for albedo until Godot's KTX2 loader is fixed.
- **Windows / macOS** are untested; no installers exist yet.
- Preview loads full images into memory (fine up to ~4K; 8K+ uses a lot of RAM).

## License

MIT — see [LICENSE](LICENSE). The app does **not** bundle third-party CLI tools; `ktx`, `magick`, etc. are called from the system and keep their own licenses (KTX-Software: Apache-2.0).
