# TexShrink — User Guide (English)

[Bahasa Indonesia](PANDUAN.id.md)

This guide walks through every part of TexShrink. For install instructions and release downloads, see [README.md](../README.md).

![Main window](screenshot-kompres-en.png)

## 1. Quick start

1. Launch TexShrink (AppImage, portable folder, or `python3 main.py`).
2. Drag image files/folders onto the window — or use **Add Files** / **Add Folder**. Folders are scanned recursively; `.godot`, `.git`, `node_modules` and `optimized` folders are skipped.
3. Leave the preset on **Balanced** (q85) for a first run. Optionally adjust **Target format**, **Texture role**, **Max dimensions**, output location and naming.
4. Check the **Status** column for warnings, then click **▶ Compress All**.
5. Results land in **`~/Pictures/optimaize/`** by default. Click **📂 Open Output Folder** to open it, select a row and press **🔍 Preview** (or F3) to compare before/after with SSIM.
6. In Godot, configure the texture's **Import** panel (see §8).

The app remembers everything (preset, quality, role, output location, patterns, PDF settings, language, window size) in `~/.config/texshrink/settings.json`. Delete that file to reset to defaults.

## 2. Switching language

Use the **Language** selector in the top-right corner: **🇬🇧 English** / **🇮🇩 Indonesia**. The whole UI (including the in-app Guide & Marks tab and dialogs) switches instantly and the choice is saved. The table queue is cleared when switching because each tab is rebuilt in the new language — your settings stay.

## 3. The Compress tab

### 3.1 Left panel — Quality & Format

| Control | What it does |
|---|---|
| **Preset** | `Balanced` (q85, PNG → pngquant palette, JPG/WebP re-encoded), `Lossless` (100% quality: PNG oxipng, JPG jpegoptim lossless, WebP lossless `-exact`), `Maximum shrink` (q65), `Custom`. |
| **Quality** slider | 10–100. PNG palette: pngquant range `Q-20..Q`; JPG/WebP: encode quality `Q`; KTX2 ETC1S: `Q` maps to qlevel 1–255 (q85 → 128, q100 → 255); KTX2 UASTC: `Q` maps to 0–4 (q85 → 2). |
| **Target format** | Applied to all rows (you can still change each row afterwards). `Auto` follows the source: PNG → palette (or lossless under the Lossless preset), JPG → JPG, WebP → WebP, other formats → PNG Lossless; Normal/Data roles force PNG Lossless. |
| **Texture role** | `Auto` detects from the filename (see §3.3). You can force Albedo, Normal Map, Data/Mask, or UI/Sprite. |
| **Max dimensions** | Downscale the longest side to 4096/2048/1024/512 px (aspect preserved, never upscales). |
| **Strip metadata** | Removes EXIF/text chunks. When enabled, EXIF orientation is applied first and non-sRGB ICC profiles are converted to sRGB, so images are neither rotated nor color-shifted. |

The box below **Target format** shows the badge, description and Godot note for the selected format.

### 3.2 Output panel

| Control | What it does |
|---|---|
| **Location** | `Default folder — ~/Pictures/optimaize` (default), `optimized/ folder next to file`, `Custom folder…`, `Overwrite originals` (keeps `.orig` backups). |
| **Folder** | Shows the active path; editable when Location = Custom folder (remembered). |
| **Back up .orig** | Only for Overwrite mode. Original is copied to `file.ext.orig` before it is replaced. |
| **Name suffix** | Inserted before the extension of every result, e.g. `_opt`. |
| **Result name pattern** | Renames results while compressing. Tokens: `{name}` original stem, `{ext}` output extension (with dot), `{parent}` source folder name, `{role}`, `{w}`, `{h}`, `{date}` (YYYYMMDD). Default `{name}{ext}`. If the rendered name has no extension, the target extension is appended. Invalid filename characters (`< > : " / \ | ? *`) become `_`. |

If two files in a batch resolve to the same output name, a confirmation dialog lists the collisions before anything is written.

Overwrite + format conversion (e.g. PNG → WebP in Overwrite mode) never deletes the original; it writes the converted file next to it and asks for confirmation first, so `res://` references stay valid.

### 3.3 Texture roles

Auto detection from the filename (case-insensitive tokens):

- **Normal Map**: tokens `normal`, `nrm`, `nor`, `nml`, `bump`, `normalmap`, suffix `_n`, or endings like `_normal`, `_nrm`, `_bump`.
- **Data / Mask (linear)**: `orm`, `roughness`, `metallic`, `metalness`, `ao`, `ambientocclusion`, `occlusion`, `height`, `displacement`, `disp`, `mask`, `packed`, `smoothness`, `specular`, `data`, `mra`, `mrao`, `arm`, plus `_orm`, `_roughness`, `_ao`, `_height`, `_mask`, … suffixes.
- **Albedo / Color**: everything else.
- **UI / Sprite**: only when selected manually.

Safety rules enforced by the status column and at run time:

| Role | Allowed | Blocked |
|---|---|---|
| Normal Map | PNG Lossless, KTX2 UASTC, WebP (Lossless preset only) | JPG, PNG Palette, KTX2 ETC1S, lossy WebP |
| Data / Mask | PNG Lossless, KTX2 UASTC, WebP (Lossless preset only) | JPG, PNG Palette, KTX2 ETC1S, lossy WebP |
| Any role | — | JPG when the source has a real alpha channel |
| Any role, KTX2 | requires `ktx`/`toktx` | — |

### 3.4 Table columns

| Column | Meaning |
|---|---|
| **File** | Source filename; tooltip shows full path and auto-detected role. |
| **Dimensions** | Source width × height. |
| **Size** | Source file size. |
| **Est. VRAM** | Estimated GPU memory if imported as VRAM Compressed with full mipmaps (×4/3): BC1 4 bpp (opaque albedo), BC3 8 bpp (alpha albedo), RGTC/BC5 8 bpp (normal/data), RGBA8 32 bpp (UI). Tooltip explains assumptions. |
| **Target** | Per-row target format dropdown (starts from the global Target format). |
| **Result** | Output file size (after compressing). |
| **Status** | Ready / Skipped / error messages, warnings for unsafe combinations, dimensions not divisible by 4, and NPOT. |

### 3.5 After compressing

- **Result tooltip** shows original → result sizes, percentage saved and output path; after opening Preview it also shows the SSIM score.
- **🔍 Preview** (or double-click a row, right-click → Preview, F3): see §4.
- **✏️ Rename** (or right-click → Rename result…, F2): renames the output file on disk. If you omit an extension the current one is kept; overwriting an existing file asks for confirmation. The row's path is updated (preview/rename keep working).
- **Summary line**: total before → after, savings %, counts of skipped/failed/cancelled files, plus a hint for Preview.

## 4. Before/After Preview + SSIM

Requirements: the row has a successful result and the output file still exists on disk.

Controls:
- **Zoom**: Fit, 50%, 75%, 100%, 150%, 200%, 400%. **Ctrl + mouse wheel** zooms in/out over either pane.
- Scroll either pane: the other pane follows (synchronized).
- **SSIM** (global, luminance, Gaussian 11×11, σ=1.5; images larger than 192 px are downscaled for speed; implemented in pure Python/Pillow, no numpy needed):
  - ≥ 0.995 → *identical/nearly identical*
  - ≥ 0.97 → *good*
  - ≥ 0.90 → *visible difference — check visually*
  - < 0.90 → *significant quality loss*
- Dimensions before → after. If dimensions differ (resize), the after image is scaled to the before size for SSIM.
- KTX2 results are decoded with `ktx extract --level 0`.
- If a file is missing or unreadable, each pane shows a specific reason instead of a blank panel; if the result file is missing, TexShrink warns before opening the dialog.

## 5. PDF tab

### PDF → JPG
- Add PDFs with **➕ Add PDFs** or drag & drop them on the PDF tab.
- **DPI** (72–600, default 150), **JPG quality** (40–100, default 85), **Max KB / page** (0 = unlimited; otherwise pages are resized/re-encoded until ≤ the limit), **Pages** (empty = all; e.g. `1-3,5`).
- Output: `~/Pictures/optimaize/<pdf-name>/page-01.jpg`, `page-02.jpg`, … (zero-padded).

### Images → PDF
- Add images, reorder with **↑ Up / ↓ Down** (list order = page order).
- **Quality** slider, then **📄 Create PDF…** — the save dialog starts in `~/Pictures/optimaize/`. Transparent areas are flattened onto white.

## 6. CLI reference

```bash
python3 cli.py [paths...] [options]
```

| Option | Default | Notes |
|---|---|---|
| `--preset {balanced,lossless,max}` | `balanced` | Sets quality 85 / 100 / 65. |
| `--quality N` | preset value | 1–100; overrides preset (lossless flag turns off). |
| `--target {auto,png_lossless,png_palette,webp,jpg,ktx2_etc1s,ktx2_uastc}` | `auto` | Per-run target. |
| `--role {auto,albedo,normal,data,ui}` | `auto` | Auto detects from filename. |
| `--max-dim N` | `0` | Downscale longest side. |
| `--output-mode {default,optimized,folder,overwrite}` | `default` | `default` = `~/Pictures/optimaize`. |
| `--output-dir PATH` | — | Required for `--output-mode folder`. |
| `--name-pattern PATTERN` | `{name}{ext}` | Same tokens as GUI. |
| `--suffix STR` | empty | Inserted before extension. |
| `--no-strip` | off | Keep metadata. |
| `--no-backup` | off | Don't write `.orig` in overwrite mode. |
| `--dry-run` | off | Compute sizes without writing files. |
| `--json` | off | Machine-readable output. |

Exit code: `0` success (skips allowed), `1` if any file errored, `2` bad arguments/no files.

Example CI check:

```bash
python3 cli.py assets/textures --preset lossless --dry-run --json
```

## 7. Godot import cheat sheet

1. Select a texture → **Import** panel.
2. **Albedo / color**: Compress Mode **Basis Universal** (one source for desktop/mobile/web) or **VRAM Compressed** (S3TC default on desktop, ETC2 on mobile; enable **High Quality** for BC7/ASTC). For UI / pixel art use **Lossless**.
3. **Normal map**: source PNG Lossless or linear KTX2 UASTC; tick **Normal Map** in Import.
4. **Data map** (ORM, roughness, metallic, AO, height): source PNG Lossless (or linear KTX2 UASTC); do **not** tick Normal Map; avoid lossy compression.
5. **KTX2 caveat (Godot 4.7)**: the KTX2 loader decompresses sRGB `.ktx2` to RGBA8. Use KTX2 only for linear data (normal/data) or for other engines until Godot fixes this.
6. Shrinking a source file does not automatically shrink the exported `.ctex`/VRAM — the Import settings decide that.

## 8. Troubleshooting

| Symptom | Fix |
|---|---|
| Status bar says **Missing tools** | Install the listed packages (see README Requirements). KTX2 options also need `ktx`/`toktx`. |
| KTX2 options disabled | Install KTX-Software. `ktx create` is preferred; `toktx` is used as fallback. |
| Preview says **Result file not found** | The output was moved/renamed/deleted outside TexShrink. Compress again or move it back. |
| A file is **Skipped — not smaller than original** | Same-format compression didn't beat the source (already optimized). The original is untouched; try another format (e.g. WebP). |
| Warning **Dimensions are not a multiple of 4** | Block compression (BC/ETC/KTX2) will pad; set Max dimensions to 4096/2048/1024/512 or resize the source. |
| Language change refused | A batch is still running; wait for it to finish/cancel first. |
| Reset all settings | Delete `~/.config/texshrink/settings.json`. |

## 9. Where things are stored

- Output default: `~/Pictures/optimaize/`
- Settings/state: `~/.config/texshrink/settings.json`
- Optional KTX-Software: `~/.local/opt/ktx-<version>/`, symlinked into `~/.local/bin/`
