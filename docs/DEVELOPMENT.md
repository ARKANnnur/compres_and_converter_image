# Development & Release Build Guide

## Layout

| File | Responsibility |
|---|---|
| `main.py` | Qt GUI: `MainWindow` (language selector, tabs, state persistence), `CompressTab`, `PdfTab`, `PreviewDialog`, `_translate_widget_tree`. |
| `formats.py` | Format registry (`TARGETS`, `ROLES`), Godot badges/marks, auto role detection, safety validation, dimension warnings, guide HTML (ID/EN). |
| `engine.py` | Qt-free pipeline: image metadata, encoders (`pngquant`, `oxipng`, `magick`, `jpegoptim`, `cwebp`, `ktx create`/`toktx`), output naming & `render_filename`, EXIF/ICC normalization, PDF render/convert, VRAM estimate. |
| `compare.py` | SSIM calculation and image loading for previews (KTX2 via `ktx extract`). |
| `workers.py` | `QThread` workers: parallel `CompressWorker`, sequential `PdfWorker`, `ImagesToPdfWorker`. |
| `settings.py` | Default output dir (`~/Pictures/optimaize`), JSON state at `~/.config/texshrink/settings.json`. |
| `i18n.py` | Runtime language (`id`/`en`) + `tr(text, **fmt)` dictionary used by GUI and format metadata. |
| `cli.py` | Headless batch tool sharing `engine.py`. |
| `tests/test_engine.py` | 40 unit tests (`unittest`), no Qt required. |

### Adding a UI string (i18n)

- Static widget text in `main.py` can stay Indonesian: `_translate_widget_tree(root)` translates known literals via the `EN` dict in `i18n.py` when the language is English.
- Dynamic text (statuses, dialogs, f-strings) must call `tr("template {var}", var=...)` and have a matching entry in `i18n.EN`.
- Format metadata is accessed through `formats.t_label/t_badge/t_desc/t_godot` and `role_label`; the guide uses `formats.guide_html()` (`GUIDE_HTML` / `GUIDE_HTML_EN`).
- When switching language, `MainWindow._on_language_changed` saves state, rebuilds the central widget, and re-applies state (queue is cleared).

### Engine gotchas to preserve

- `ktx create` **must** receive `--assign-tf linear|srgb`; without it, 8-bit PNG inputs are treated as sRGB and converted, corrupting linear normal/data maps.
- `ktx create` argument order: `[options] input output`. `toktx`: `[options] output input`.
- Lossless WebP needs `cwebp -exact` to preserve RGB under fully transparent pixels.
- When stripping metadata, EXIF orientation and ICC→sRGB conversion run first (`engine._normalize_source`).
- Godot 4.7 decompresses sRGB `.ktx2` to RGBA8; keep KTX2 badges marked experimental and recommend Import → Compress Mode = Basis Universal for albedo.

## Run tests

```bash
python3 -m unittest discover -s tests -v
```

Tests create their own temp dirs and patch `settings.DEFAULT_OUTPUT_DIR` / `CONFIG_*` so they never touch real user state. KTX2 tests are skipped when `ktx`/`toktx` is unavailable. `magick`, `pngquant`, `oxipng`, `cwebp`, `pdftoppm`, `pdfinfo` are required for the full suite.

## Build downloadable releases

Requirements:

- `pyinstaller` (`python3 -m pip install --user pyinstaller`)
- `appimagetool-x86_64.AppImage` (optional, for the AppImage) — download from
  <https://github.com/AppImage/appimagetool/releases> and place it at
  `~/.local/opt/appimagetool/appimagetool-x86_64.AppImage` (or set `APPIMAGETOOL=/path/to/appimagetool`).
- `magick` to rasterize `assets/icon.svg` (a fallback `assets/icon.png` is included).

```bash
./scripts/build_release.sh
# optionally: VERSION=1.1.0 ./scripts/build_release.sh
```

Outputs (ignored by git via `.gitignore`):

- `dist/TexShrink-<ver>-x86_64.AppImage` — single-file app (PyInstaller one-folder wrapped in an AppDir).
- `dist/TexShrink-<ver>-linux-x86_64.tar.gz` — portable folder.
- `build/` — PyInstaller work dir, AppDir, staging area.

Upload `dist/*` to a GitHub Release; do not commit them to git history.

### How the bundle works

- PyInstaller bundles Python, PySide6, Pillow and the app modules (`numpy`, `yaml`, `psutil`, `scipy` are excluded; SSIM in `compare.py` is pure Python/Pillow). `scripts/prune_bundle.py` then removes unused Qt plugins (`imageformats`, `platformthemes`, `styles`), extra PySide6 modules, and top-level shared libraries no remaining ELF file references (checked with `ldd`), keeping `libpython*` explicitly. Result: ~36 MB extracted, ~14 MB AppImage. `main.py` resolves assets from `sys._MEIPASS` when frozen and prepends `~/.local/bin` to `PATH` so `ktx`/`toktx` installed per-user are found.
- External CLI tools (`magick`, `pngquant`, `oxipng`, `jpegoptim`, `cwebp`, `pdftoppm`, `pdfinfo`, `ktx`/`toktx`) are **not** bundled. The status bar reports missing tools; README lists install commands.
- The AppImage requires FUSE; the `.tar.gz` is the fallback for systems without FUSE.

## Git / GitHub checklist

- Commit source, tests, `i18n.py`, `assets/`, `docs/`, `README.md`, `README.id.md`, `LICENSE`, `requirements.txt`, `.gitignore`, `scripts/`.
- Do **not** commit `build/`, `dist/`, `__pycache__/`, `*.orig`.
- Suggested first push:

```bash
git init -b main
git add .
git commit -m "Initial commit: TexShrink texture optimizer for Godot"
gh repo create texshrink --public --source=. --push
gh release create v1.0.0 dist/TexShrink-1.0.0-x86_64.AppImage \
  dist/TexShrink-1.0.0-linux-x86_64.tar.gz -t "TexShrink 1.0.0"
```

- Optional CI: run `python3 -m unittest discover -s tests` on Ubuntu with packages `python3-pyside6 python3-pil python3-numpy imagemagick pngquant oxipng jpegoptim webp poppler-utils`.
