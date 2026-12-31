# TexShrink — Texture Optimizer untuk Godot

[English](README.md) · **Bahasa Indonesia**

Aplikasi desktop (PySide6) + CLI untuk **kompres & konversi texture batch** buat game Godot: drag & drop, kontrol trade-off kualitas, konversi format (PNG/JPG/WebP/KTX2), **PDF → JPG** dan **Gambar → PDF**, **estimasi VRAM**, **preview before/after dengan zoom + SSIM**, dan **mark per format** yang nunjukin format mana yang cocok buat texture Godot.

UI-nya **bilingual (English / Bahasa Indonesia)** — ganti langsung lewat selector bahasa di kanan atas. Tab **Panduan / Guide** bawaan menjelaskan tiap format dan setting Import Godot.

![Jendela utama (Bahasa Indonesia)](docs/screenshot-kompres.png)
![Preview sebelum/sesudah + SSIM](docs/screenshot-preview.jpg)

## Download (aplikasi siap pakai)

Build Linux x86_64 siap jalan ada di `dist/` (upload ke GitHub **Releases**, jangan di-commit):

| File | Isi | Cara jalan |
|---|---|---|
| `dist/TexShrink-1.0.0-x86_64.AppImage` | AppImage satu file (~14 MB, Python + Qt terbundel) | `chmod +x TexShrink-1.0.0-x86_64.AppImage && ./TexShrink-1.0.0-x86_64.AppImage` |
| `dist/TexShrink-1.0.0-linux-x86_64.tar.gz` | Folder portabel (~15 MB terkompresi / ~36 MB diekstrak, tidak butuh FUSE) | `tar -xzf TexShrink-1.0.0-linux-x86_64.tar.gz && ./TexShrink-1.0.0/TexShrink` |

Bundle slim sudah berisi Python, PySide6, dan Pillow saja (plugin/lib Qt yang tidak terpakai + numpy dibuang saat build — lihat `scripts/prune_bundle.py`) — tapi **tidak** membundel CLI tool eksternal (`magick`, `pngquant`, `oxipng`, `jpegoptim`, `cwebp`, `pdftoppm`/`pdfinfo`, opsional `ktx`/`toktx`). Install dari distro kamu (lihat [Prasyarat](#prasyarat)); status bar nunjukin tool mana yang belum ada.

> Atau jalankan dari source — lihat [Menjalankan dari source](#menjalankan-dari-source).

## Fitur

- **Batch & drag-and-drop** — tarik file/folder ke jendela atau pakai dialog; folder di-scan rekursif (`.godot`, `.git`, `node_modules`, `optimized` dilewati).
- **Preset kualitas**: `Seimbang` (q85), `Lossless (aman)` (kualitas 100%), `Kecil maksimal` (q65), `Custom` (slider 10–100).
- **Target format per file** (dropdown ber-badge): Auto, PNG Lossless, PNG Palette 256 warna, WebP, JPG, KTX2 ETC1S, KTX2 UASTC.
- **Texture role** (auto-deteksi dari nama file): Albedo/Color, Normal Map, **Data/Mask (linear: ORM, roughness, metallic, AO, height, mask…)**, UI/Sprite.
- **Aturan aman**: normal map → PNG Lossless / KTX2 UASTC (linear); data map → lossless + linear; sumber ber-alpha diblok ke JPG; hasil tidak lebih kecil → dilewati; output default **`~/Pictures/optimaize/`** (opsi lain: `optimized/` di sebelah file, folder pilihan, timpa asli + backup `.orig`); timpa asli + ganti ekstensi minta konfirmasi (file asli tidak dihapus).
- **Rename hasil**: pola nama (`{name}`, `{ext}`, `{parent}`, `{role}`, `{w}`, `{h}`, `{date}`) + rename manual setelah kompres (tombol **✏️ Rename**, klik kanan, atau **F2**). Nama bentrok dalam batch memunculkan konfirmasi.
- **Metadata aman**: EXIF orientation diterapkan & ICC non-sRGB dikonversi ke sRGB sebelum strip; WebP lossless pakai `-exact` (RGB piksel transparan penuh dipertahankan).
- **Estimasi VRAM** per texture (BC1 4bpp / BC3 8bpp / RGTC 8bpp / RGBA8 + mipmap ×4/3) dan **peringatan dimensi** (bukan kelipatan 4 / NPOT).
- **Preview before/after + SSIM** (🔍 Preview, double-click, klik kanan, atau **F3**): zoom Fit/50%/75%/100%/150%/200%/400% + **Ctrl + scroll**, scroll tersinkron, skor SSIM + label, dimensi sebelum → sesudah; KTX2 didukung via `ktx extract`.
- **KTX2 / Basis Universal** via `ktx create` (utama) / `toktx` (fallback): ETC1S (qlevel 1–255; q85 ≈ 128) dan UASTC (0–4 + zstd), mipmap, transfer function `srgb` untuk color dan `linear` untuk normal/data.
- **Tab PDF**: batch PDF → JPG (DPI, kualitas, range halaman, max KB/halaman) dan Gambar → PDF (urut halaman, kualitas). Output ke `~/Pictures/optimaize/`.
- **State tersimpan** di `~/.config/texshrink/settings.json`: preset, kualitas, target, role, max dimensi, strip, lokasi + folder pilihan, backup, suffix, pola nama, setting PDF, **bahasa**, geometri jendela.
- **UI bilingual** (English / Indonesia) dengan ganti bahasa instan; panduan dalam aplikasi juga dua bahasa.
- **CLI** (`cli.py`) untuk terminal/CI: `--preset`, `--target`, `--role`, `--output-mode`, `--name-pattern`, `--dry-run`, `--json`.
- **Launcher Desktop** KDE/Linux + indikator ketersediaan tool di status bar.

## Mark format untuk Godot/game

| Format | Mark | Cocok untuk | Catatan Godot |
|---|---|---|---|
| PNG Lossless (oxipng) | ✅ Aman | UI, pixel art, sprite ber-alpha, normal map, data map | **Wajib untuk normal map & data map.** Kualitas 100%, hemat 5–30%. |
| PNG Palette (pngquant) | ✅ Hemat (stylized) | Texture flat / stylized / NPR | Hemat 60–80%; ⚠️ hindari gradient halus, normal map, data map. |
| WebP | ⭐ Terbaik untuk source | Albedo, background, sprite ber-alpha | Lossy + alpha; didukung Godot 4. Impor dengan Compress Mode Basis Universal / VRAM Compressed. |
| JPG | ⚠️ Situasional | Albedo tanpa transparansi, foto, background | Kecil & lossy; ❌ jangan normal map / data map / sprite alpha. |
| KTX2 ETC1S (BasisLZ) | ⚠️ Eksperimental di Godot | Albedo/color (engine lain), export umum | Godot 4.7: **.ktx2 sRGB di-decompress jadi RGBA8** oleh loader KTX2 → belum hemat VRAM. |
| KTX2 UASTC | ⚠️ Eksperimental · linear OK | Normal map, data map (linear) | Godot 4.7: KTX2 **linear** tetap compressed (BPTC); sRGB (albedo) di-decompress RGBA8. |
| TGA / BMP | ❌ Jangan untuk runtime | Format kerja saja | Uncompressed, besar. Konversi ke PNG/WebP. |

### Bukti tes: KTX2 di Godot 4.7.2 (512×512 + mipmap)

| File | Class di Godot | Format data | Ukuran |
|---|---|---|---|
| `tex.ktx2` ETC1S sRGB | `ImageTexture` | `RGBA8` (uncompressed) | 1.4 MB |
| `tex_uastc.ktx2` UASTC sRGB | `ImageTexture` | `RGBA8` (uncompressed) | 1.4 MB |
| `tex_lin.ktx2` ETC1S linear | `ImageTexture` | `BPTC_RGBA` (compressed) | 349 KB |
| `tex.png` (default) | `CompressedTexture2D` | di-import Godot | — |

Lihat [godot-proposals#13660](https://github.com/godotengine/godot-proposals/issues/13660). Jadi untuk **albedo/color** pakai PNG/JPG/WebP lalu di Godot **Import → Compress Mode = Basis Universal** (atau **VRAM Compressed**). **VRAM Compressed** defaultnya S3TC/ETC2; **BC7/ASTC hanya kalau High Quality diaktifkan**. Untuk **normal map / data linear**, KTX2 UASTC tetap compressed (BPTC) — aman.

> **Penting:** file source hanya mempengaruhi ukuran repo & kecepatan impor. Mengecilkan source **belum tentu** mengecilkan hasil export (`.ctex` / VRAM) karena Godot meng-impor ulang gambar sesuai setting Import.

## Platform

- **Linux desktop (X11 / Wayland) — didukung & teruji** (Fedora 44 KDE, Python 3.14, PySide6 6.11, Wayland).
- **CLI (`cli.py`) — headless**: jalan di terminal/SSH/CI tanpa display.
- **Windows / macOS — belum teruji** (kode portable, tapi belum ada launcher/installer & smoke test).
- **Web / mobile / tanpa Python — tidak didukung.** Tidak ada binary yang dibundel selain AppImage/tar.gz Linux.
- **Hardware:** CPU saja; preview memuat gambar penuh ke RAM (8K+ bisa berat).

## Prasyarat

- Python 3.10+, PySide6, Pillow (`pip install -r requirements.txt`). `numpy` cuma dibutuhkan untuk unit test, bukan aplikasinya.
- CLI: `magick` (ImageMagick), `pngquant`, `oxipng`, `jpegoptim`, `cwebp` (libwebp-tools), `pdftoppm`/`pdfinfo` (poppler-utils), opsional `ktx`/`toktx` (KTX-Software).

```bash
# Fedora
sudo dnf install python3-pyside6 python3-pillow python3-numpy ImageMagick pngquant \
    oxipng jpegoptim libwebp-tools poppler-utils
```

Install KTX-Software (tanpa root):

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

## Menjalankan dari source

```bash
pip install -r requirements.txt
python3 main.py            # buka GUI
python3 main.py gambar/    # buka GUI + langsung muat file/folder
```

### CLI

```bash
python3 cli.py assets/textures --preset balanced          # default → ~/Pictures/optimaize
python3 cli.py assets/textures --preset balanced --output-mode optimized
python3 cli.py assets/textures --preset lossless --dry-run
python3 cli.py assets/textures --preset balanced --json   # untuk CI (exit 1 kalau error)
python3 cli.py raw/*.png --target webp --quality 80 --output-mode folder --output-dir out \
    --name-pattern '{name}_{w}x{h}{ext}'
python3 cli.py tex/*.png --target ktx2_uastc --role normal
```

Panduan lengkap: [docs/PANDUAN.id.md](docs/PANDUAN.id.md) (English: [docs/USER_GUIDE.md](docs/USER_GUIDE.md)).

## Build release

Lihat [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) dan `scripts/build_release.sh` (PyInstaller → AppImage + tar.gz). Hasil ada di `dist/` (di-ignore git; upload ke GitHub Releases).

## Cara pakai singkat

1. Tarik file/folder gambar ke jendela (atau **Tambah File/Folder**).
2. Pilih **preset**, target format (global / per baris), **Texture role**, max dimensi, lokasi + pola nama.
3. Cek kolom **Status** (peringatan kombinasi berbahaya, NPOT/bukan kelipatan 4) dan **Est. VRAM**.
4. Klik **▶ Kompres Semua** → hasil default di `~/Pictures/optimaize/`.
5. Pilih baris hasil → **🔍 Preview** (atau F3) buat lihat before/after + SSIM.
6. Ganti nama: isi **Pola nama hasil** sebelum kompres, atau setelahnya **✏️ Rename** / klik kanan / **F2**.
7. Di Godot: atur panel **Import → Compress Mode** sesuai jenis texture (lihat tab Panduan).

## Lokasi file & state

- **Output default:** `~/Pictures/optimaize/`
- **State aplikasi:** `~/.config/texshrink/settings.json` (dibuat saat aplikasi ditutup; hapus buat reset)
- **CLI default output:** `~/Pictures/optimaize/` (`--output-mode optimized|folder` untuk lokasi lain)

## Struktur project

```
main.py            # QApplication + MainWindow, 3 tab: Kompres | PDF | Panduan + PreviewDialog
cli.py             # CLI batch/CI (--preset, --dry-run, --json, --name-pattern, ...)
i18n.py            # terjemahan Indonesia ⇄ English (ganti bahasa runtime)
settings.py        # folder output default (~/Pictures/optimaize) + state JSON
engine.py          # pipeline tanpa Qt: kompres/konversi, PDF, KTX2, estimasi VRAM
compare.py         # SSIM + loader gambar preview (termasuk KTX2 via ktx extract)
formats.py         # registry format, badge/mark Godot, role & aturan validasi
workers.py         # QThread workers (batch compress paralel, PDF, gambar→PDF)
assets/icon.svg    # ikon aplikasi
docs/              # screenshot + panduan (ID/EN) + catatan development
tests/test_engine.py  # unit test (unittest)
requirements.txt   # dependensi Python
LICENSE            # MIT
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```

42 test mencakup kompresi PNG palette/lossless, alpha & normal/data-map rules, konversi WebP/JPG, WebP lossless `-exact`, EXIF orientation → WebP, resize, overwrite+backup, overwrite+konversi, suffix/folder output, dry-run, estimasi VRAM, SSIM, preview KTX2, PDF→JPG + max KB + range halaman, gambar→PDF, mapping qlevel ETC1S, KTX2 ETC1S/UASTC via `ktx create` (linear vs sRGB), CLI (`--dry-run`, `--json`, run nyata, `--name-pattern`), folder output default, pola rename & deteksi bentrok, dan round-trip settings.

## Catatan & keterbatasan

- **KTX2 sRGB di Godot 4.7** masih di-decompress loader KTX2 jadi RGBA8; pakai **Compress Mode Basis Universal** untuk albedo.
- **Windows / macOS** belum teruji; belum ada installer.
- Preview memuat gambar penuh ke RAM (4K aman; 8K+ berat).

## Lisensi

MIT — lihat [LICENSE](LICENSE). Aplikasi tidak membundel CLI tool pihak ketiga (`ktx`, `magick`, dll. dipanggil dari sistem; KTX-Software: Apache-2.0).
