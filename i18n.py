"""i18n.py — terjemahan ringan Indonesia ⇄ English untuk TexShrink.

Kunci dictionary adalah teks sumber (Indonesia) persis seperti yang ada di kode.
`tr("teks", **fmt)` mengembalikan teks English saat bahasa aktif "en".
"""
from __future__ import annotations

LANGUAGES = [("id", "🇮🇩 Indonesia"), ("en", "🇬🇧 English")]
LANG = "id"


def set_language(lang: str) -> None:
    global LANG
    LANG = "en" if lang == "en" else "id"


def get_language() -> str:
    return LANG


def tr(text: str, **fmt) -> str:
    out = EN.get(text, text) if LANG == "en" else text
    if fmt:
        try:
            out = out.format(**fmt)
        except Exception:
            pass
    return out


EN: dict[str, str] = {
    # ---------------- window / tabs / header ----------------
    "TexShrink — Texture Optimizer untuk Godot": "TexShrink — Texture Optimizer for Godot",
    "Bahasa / Language:": "Language:",
    "🖼️ Kompres Gambar": "🖼️ Compress Images",
    "📄 PDF": "📄 PDF",
    "📖 Panduan / Mark": "📖 Guide / Marks",
    # ---------------- compress tab: buttons / hints ----------------
    "➕ Tambah File": "➕ Add Files",
    "📁 Tambah Folder": "📁 Add Folder",
    "🗑 Hapus Terpilih": "🗑 Remove",
    "Bersihkan": "Clear",
    "🔍 Preview": "🔍 Preview",
    "✏️ Rename Hasil": "✏️ Rename",
    "atau tarik & lepas file/folder ke sini": "or drag & drop files/folders here",
    "📂 Buka Folder Output": "📂 Open Output Folder",
    "Batalkan": "Cancel",
    "▶ Kompres Semua": "▶ Compress All",
    # ---------------- compress tab: settings ----------------
    "Kualitas / Format": "Quality / Format",
    "Preset:": "Preset:",
    "Seimbang (rekomendasi · q85)": "Balanced (recommended · q85)",
    "Lossless — kualitas 100% (aman)": "Lossless — 100% quality (safe)",
    "Kecil maksimal (q65)": "Maximum shrink (q65)",
    "Custom": "Custom",
    "Kualitas:": "Quality:",
    "Target format:": "Target format:",
    "Texture role:": "Texture role:",
    "Max dimensi:": "Max dimensions:",
    "Tidak diubah": "Unchanged",
    "Maks 4096 px": "Max 4096 px",
    "Maks 2048 px": "Max 2048 px",
    "Maks 1024 px": "Max 1024 px",
    "Maks 512 px": "Max 512 px",
    "Strip metadata (EXIF/dll)": "Strip metadata (EXIF/etc.)",
    "Buang metadata yang tidak perlu supaya file lebih kecil & privat.":
        "Strip unneeded metadata to make files smaller and more private.",
    "Pilih folder output… ": "Choose output folder… ",
    "Output": "Output",
    "Lokasi:": "Location:",
    "Folder default — {path}": "Default folder — {path}",
    "Folder optimized/ di sebelah file": "optimized/ folder next to file",
    "Folder pilihan…": "Custom folder…",
    "Timpa file asli (hati-hati)": "Overwrite originals (caution)",
    "Folder:": "Folder:",
    "Pilih folder output…": "Choose output folder…",
    "Backup .orig sebelum menimpa": "Back up .orig before overwriting",
    "Suffix nama:": "Name suffix:",
    "kosong (contoh: _opt)": "empty (e.g. _opt)",
    "Pola nama hasil:": "Result name pattern:",
    "Token: {name} {ext} {parent} {role} {w} {h} {date}":
        "Tokens: {name} {ext} {parent} {role} {w} {h} {date}",
    "Lokasi penyimpanan hasil. Mode 'Folder default' memakai {path}.":
        "Where results are saved. 'Default folder' mode uses {path}.",
    "Preset mengatur slider kualitas:\n• Seimbang — q85, PNG→palette pngquant\n• Lossless — kualitas 100% (oxipng / jpegoptim lossless / webp lossless)\n• Kecil maksimal — q65":
        "Preset controls the quality slider:\n• Balanced — q85, PNG→pngquant palette\n• Lossless — 100% quality (oxipng / jpegoptim lossless / webp lossless)\n• Maximum shrink — q65",
    "Trade-off ukuran vs kualitas:\n• PNG palette: pngquant pakai rentang Q-20 .. Q\n• JPG / WebP: kualitas encode = Q\n• KTX2 ETC1S: Q → qlevel 1–255 (Q85 ≈ qlevel 128 rekomendasi Godot; Q100 = 255)\n• KTX2 UASTC: Q → quality 0–4 (Q85 = 2)":
        "Size vs quality trade-off:\n• PNG palette: pngquant uses range Q-20 .. Q\n• JPG / WebP: encode quality = Q\n• KTX2 ETC1S: Q → qlevel 1–255 (Q85 ≈ qlevel 128, Godot's recommendation; Q100 = 255)\n• KTX2 UASTC: Q → quality 0–4 (Q85 = 2)",
    "Jenis texture. Auto mendeteksi normal map dari nama file (…_normal, …_n, …_nrm, …_bump). Normal map dipaksa lossless / KTX2 UASTC.":
        "Texture type. Auto detects normal maps from the filename (…_normal, …_n, …_nrm, …_bump). Normal maps are forced to lossless / KTX2 UASTC.",
    "Pola rename file hasil (langsung saat kompres):\n{name}   nama file asli (tanpa ekstensi)\n{ext}    ekstensi hasil, mis. .png / .webp / .ktx2\n{parent} nama folder sumber\n{role}   role texture (albedo/normal/data/ui)\n{w} {h}  lebar & tinggi\n{date}   tanggal hari ini (YYYYMMDD)\n\nContoh: {name}_{w}x{h}{ext} → hero_512x512.webp\nContoh: {parent}_{name}{ext} → textures_hero.webp":
        "Rename pattern for results (applied while compressing):\n{name}   original filename (without extension)\n{ext}    output extension, e.g. .png / .webp / .ktx2\n{parent} source folder name\n{role}   texture role (albedo/normal/data/ui)\n{w} {h}  width & height\n{date}   today's date (YYYYMMDD)\n\nExample: {name}_{w}x{h}{ext} → hero_512x512.webp\nExample: {parent}_{name}{ext} → textures_hero.webp",
    # table headers
    "File": "File",
    "Dimensi": "Dimensions",
    "Ukuran": "Size",
    "Est. VRAM": "Est. VRAM",
    "Target": "Target",
    "Hasil": "Result",
    "Status": "Status",
    "File": "File",
    # banner
    "ℹ️ Format source (PNG/JPG/WebP) mempengaruhi ukuran repo & kecepatan impor. Hemat <b>VRAM</b> diatur di Godot: <b>Import → Compress Mode</b> (<b>Basis Universal</b> disarankan untuk albedo; VRAM Compressed default S3TC/ETC2, BC7 baru kalau High Quality) + centang <b>Normal Map</b> bila perlu. ⚠️ Di Godot 4.7, <b>.ktx2 sRGB di-decompress loader KTX2</b> jadi RGBA8 — pakai KTX2 hanya untuk data linear / uji coba.":
        "ℹ️ Source format (PNG/JPG/WebP) affects repo size & import speed. <b>VRAM</b> savings are configured in Godot: <b>Import → Compress Mode</b> (<b>Basis Universal</b> is recommended for albedo; VRAM Compressed defaults to S3TC/ETC2, BC7 only with High Quality) + tick <b>Normal Map</b> when needed. ⚠️ In Godot 4.7, the <b>KTX2 loader decompresses sRGB .ktx2</b> to RGBA8 — use KTX2 only for linear data / testing.",
    # tooltips
    "Bandingkan gambar sebelum vs sesudah + skor SSIM.\nBisa juga: double-click baris, klik kanan → Preview, atau tekan F3.\nDi dialog: zoom Fit/50%/75%/100%/150%/200%/400% atau Ctrl + scroll.":
        "Compare before vs after images + SSIM score.\nAlso: double-click a row, right-click → Preview, or press F3.\nIn the dialog: zoom Fit/50%/75%/100%/150%/200%/400% or Ctrl + scroll.",
    "Rename file hasil yang sudah jadi (atau klik kanan baris / F2).":
        "Rename a finished output file (or right-click a row / F2).",
    # ---------------- formats: target labels / badges / desc / godot ----------------
    "🔄 Auto (ikuti format asli)": "🔄 Auto (keep source format)",
    "✅ PNG Lossless (oxipng)": "✅ PNG Lossless (oxipng)",
    "✅ PNG Palette 256 warna (pngquant)": "✅ PNG Palette 256 colors (pngquant)",
    "⭐ WebP": "⭐ WebP",
    "⚠️ JPG": "⚠️ JPG",
    "⚠️ KTX2 — ETC1S (BasisLZ)": "⚠️ KTX2 — ETC1S (BasisLZ)",
    "⚠️ KTX2 — UASTC": "⚠️ KTX2 — UASTC",
    "🔄 Auto": "🔄 Auto",
    "✅ Aman": "✅ Safe",
    "✅ Hemat (stylized)": "✅ Saves space (stylized)",
    "⭐ Terbaik untuk source": "⭐ Best for source",
    "⚠️ Situasional": "⚠️ Situational",
    "⚠️ Eksperimental di Godot": "⚠️ Experimental in Godot",
    "⚠️ Eksperimental · linear OK": "⚠️ Experimental · linear OK",
    "Format target mengikuti sumber. PNG → palette/lossless sesuai preset, JPG tetap JPG, WebP tetap WebP.":
        "Target format follows the source. PNG → palette/lossless based on preset, JPG stays JPG, WebP stays WebP.",
    "Pakai ini kalau malas mikir: yang penting format asli tetap kompatibel dengan Godot.":
        "Use this if you don't want to think: keeps the original format, which Godot already supports.",
    "Kompresi PNG tanpa kehilangan kualitas sama sekali (oxipng). Hemat 5–30%, kualitas 100%.":
        "PNG compression with zero quality loss (oxipng). Saves 5–30%, 100% quality.",
    "UI, pixel art, sprite ber-alpha, normal map, dan data map (linear). Paling aman untuk source.":
        "UI, pixel art, alpha sprites, normal maps, and data maps (linear). Safest choice for sources.",
    "Quantize ke ≤256 warna (lossy). Biasanya 60–80% lebih kecil; ada pengorbanan gradasi warna.":
        "Quantize to ≤256 colors (lossy). Usually 60–80% smaller; color gradients may suffer.",
    "Cocok untuk stylized/NPR & texture flat; ⚠️ hindari gradient halus, normal map, dan data map.":
        "Great for stylized/NPR & flat textures; ⚠️ avoid for smooth gradients, normal maps, and data maps.",
    "Lossy + transparansi, paling kecil untuk albedo/color. Kualitas diatur slider.":
        "Lossy + transparency, usually smallest for albedo/color. Quality is controlled by the slider.",
    "Didukung Godot 4 — bagus untuk albedo, background, sprite ber-alpha. Impor dengan Compress Mode Basis Universal / VRAM Compressed.":
        "Supported by Godot 4 — great for albedo, backgrounds, alpha sprites. Import with Compress Mode Basis Universal / VRAM Compressed.",
    "Lossy, ukuran kecil, TIDAK mendukung transparansi (alpha).":
        "Lossy, small files, does NOT support transparency (alpha).",
    "Cocok untuk albedo/foto/background tanpa transparansi; ❌ jangan untuk normal map, data map, atau sprite transparan.":
        "Good for opaque albedo/photos/backgrounds; ❌ never for normal maps, data maps, or transparent sprites.",
    "BasisLZ + mipmap. Di Godot 4.7 loader .ktx2 men-decompress KTX2 sRGB jadi RGBA8 (belum hemat VRAM).":
        "BasisLZ + mipmaps. In Godot 4.7 the .ktx2 loader decompresses sRGB KTX2 to RGBA8 (no VRAM savings yet).",
    "Untuk albedo lebih efektif: PNG/WebP lalu di Godot Import → Compress Mode = Basis Universal. KTX2 ETC1S berguna untuk engine lain / kalau loader KTX2 Godot sudah diperbaiki.":
        "For albedo, PNG/WebP + Godot Import → Compress Mode = Basis Universal is more effective. KTX2 ETC1S is useful for other engines / once Godot's KTX2 loader is fixed.",
    "Basis Universal UASTC + zstd + mipmap. Linear (normal/data) tetap compressed di Godot (BPTC); sRGB (albedo) di-decompress jadi RGBA8.":
        "Basis Universal UASTC + zstd + mipmaps. Linear (normal/data) stays compressed in Godot (BPTC); sRGB (albedo) is decompressed to RGBA8.",
    "Cocok untuk normal map & data map (role Normal Map / Data/Mask → linear). Untuk albedo sRGB di Godot 4.7 belum hemat VRAM.":
        "Good for normal maps & data maps (Normal Map / Data/Mask roles → linear). For sRGB albedo in Godot 4.7 it does not save VRAM yet.",
    # roles
    "Auto (deteksi dari nama file)": "Auto (detect from filename)",
    "Albedo / Color": "Albedo / Color",
    "Normal Map": "Normal Map",
    "Data / Mask (linear: ORM, AO, height)": "Data / Mask (linear: ORM, AO, height)",
    "UI / Sprite / Pixel art": "UI / Sprite / Pixel art",
    # validation messages
    "Sumber punya alpha — JPG tidak mendukung transparansi. Pakai WebP atau PNG.":
        "Source has alpha — JPG does not support transparency. Use WebP or PNG.",
    "Normal map butuh kualitas penuh — pakai PNG Lossless atau KTX2 UASTC.":
        "Normal maps need full quality — use PNG Lossless or KTX2 UASTC.",
    "Normal map butuh lossless — pakai PNG Lossless / KTX2 UASTC, atau preset Lossless untuk WebP.":
        "Normal maps need lossless — use PNG Lossless / KTX2 UASTC, or the Lossless preset for WebP.",
    "Data map harus lossless & linear — pakai PNG Lossless atau KTX2 UASTC.":
        "Data maps must be lossless & linear — use PNG Lossless or KTX2 UASTC.",
    "Data map harus lossless — pakai PNG Lossless, atau preset Lossless untuk WebP lossless.":
        "Data maps must be lossless — use PNG Lossless, or the Lossless preset for lossless WebP.",
    "ktx/toktx (KTX-Software) belum terpasang.": "ktx/toktx (KTX-Software) is not installed.",
    "Dimensi bukan kelipatan 4 — kompresi blok KTX2 akan di-pad.":
        "Dimensions are not a multiple of 4 — KTX2 block compression will be padded.",
    "Dimensi bukan kelipatan 4 — kompresi blok GPU (BC/ETC/KTX2) akan di-pad.":
        "Dimensions are not a multiple of 4 — GPU block compression (BC/ETC/KTX2) will be padded.",
    "Bukan power-of-two (NPOT) — didukung Godot 4, tapi kurang ideal untuk mipmap/kompresi blok.":
        "Not power-of-two (NPOT) — supported by Godot 4, but less ideal for mipmaps/block compression.",
    # dynamic row statuses
    "Siap": "Ready",
    "Menunggu": "Waiting",
    "Siap → {short}": "Ready → {short}",
    "❌ tidak bisa dibaca": "❌ unreadable",
    "⚠️ Ganti ekstensi di mode timpa: file asli tetap, hasil di sebelahnya":
        "⚠️ Extension changes in overwrite mode: original stays, result goes next to it",
    "Belum ada file.": "No files yet.",
    "{n} file siap dikompres.": "{n} files ready to compress.",
    "Memproses {done} / {total} file…": "Processing {done} / {total} files…",
    "Memproses 0 / {n} file…": "Processing 0 / {n} files…",
    "Membatalkan…": "Cancelling…",
    "✅ Hemat {pct}%": "✅ Saved {pct}%",
    "⏭ Dilewati — {msg}": "⏭ Skipped — {msg}",
    "⏹ Dibatalkan": "⏹ Cancelled",
    "❌ {msg}": "❌ {msg}",
    "Selesai: {ok} berhasil · {before} → {after} (−{pct}%)":
        "Done: {ok} succeeded · {before} → {after} (−{pct}%)",
    "Selesai: tidak ada file yang berhasil dikompres.":
        "Done: no files were compressed successfully.",
    "{n} dilewati": "{n} skipped",
    "{n} gagal": "{n} failed",
    "{n} dibatalkan": "{n} cancelled",
    "  ·  pilih baris → 🔍 Preview / F3 buat lihat SSIM":
        "  ·  select a row → 🔍 Preview / F3 to see SSIM",
    "{before} → {after} ({pct}% lebih kecil)\nOutput: {out}":
        "{before} → {after} ({pct}% smaller)\nOutput: {out}",
    "Estimasi VRAM di Godot: {vram}\nAsumsi: Compress Mode VRAM Compressed (default) + mipmap: {label}.\nNilai aktual tergantung setting Import Godot (High Quality → BC7 8bpp, Basis Universal, dll). UI/pixel art = RGBA8 uncompressed.":
        "Estimated VRAM in Godot: {vram}\nAssumes Compress Mode VRAM Compressed (default) + mipmaps: {label}.\nActual value depends on Godot's Import settings (High Quality → BC7 8bpp, Basis Universal, etc.). UI/pixel art = RGBA8 uncompressed.",
    # dialogs — compress tab
    "Tidak ada gambar baru yang ditemukan di folder itu.":
        "No new images were found in that folder.",
    "Belum ada file. Tambah file/folder dulu atau tarik & lepas ke jendela ini.":
        "No files yet. Add files/folder first or drag & drop them onto this window.",
    "Pilih folder output dulu.": "Choose an output folder first.",
    "Folder default tidak bisa dibuat:\n{e}": "Could not create default folder:\n{e}",
    "ktx/toktx (KTX-Software) belum terpasang — opsi KTX2 tidak bisa dipakai.\nInstall KTX-Software dulu atau pilih format lain.":
        "ktx/toktx (KTX-Software) is not installed — KTX2 options are unavailable.\nInstall KTX-Software first or choose another format.",
    "Mode 'Timpa file asli' + konversi format pada {n} file:\n\nFile asli TIDAK dihapus. Hasil konversi ditulis sebagai file baru di sebelahnya (ekstensi berbeda), jadi referensi res:// di scene/material tetap aman.\n\nLanjut?":
        "'Overwrite originals' + format conversion on {n} files:\n\nOriginal files are NOT deleted. Converted results are written as new files next to them (different extension), so res:// references in scenes/materials stay safe.\n\nContinue?",
    "Beberapa file akan menulis ke nama output yang SAMA (pola rename/suffix):\n\n{lines}\n\nFile yang diproses belakangan akan menimpa yang duluan. Lanjut?":
        "Several files will write to the SAME output name (rename pattern/suffix):\n\n{lines}\n\nFiles processed later will overwrite earlier ones. Continue?",
    "… dan {n} lainnya": "… and {n} more",
    "Pilih satu baris dulu.": "Select a row first.",
    "Pilih satu baris hasil dulu.": "Select a result row first.",
    "Rename tersedia untuk hasil yang sudah berhasil dikompres.":
        "Rename is available for results that were compressed successfully.",
    "Rename Hasil": "Rename Result",
    "Nama file baru (di {parent}):": "New filename (in {parent}):",
    "Nama file tidak valid.": "Invalid filename.",
    "File '{name}' sudah ada di folder output. Timpa?":
        "File '{name}' already exists in the output folder. Overwrite?",
    "Gagal rename:\n{e}": "Rename failed:\n{e}",
    "Preview tersedia setelah file selesai dikompres.":
        "Preview is available after a file has finished compressing.",
    "File hasil tidak ditemukan:\n\n{path}\n\nKemungkinan sudah dipindah, di-rename, atau dihapus di luar aplikasi.\nKompres ulang file ini untuk menghasilkan file baru.":
        "Result file not found:\n\n{path}\n\nIt may have been moved, renamed, or deleted outside the app.\nCompress this file again to generate a new output.",
    "🔍 Preview Sebelum/Sesudah": "🔍 Before/After Preview",
    "✏️ Rename hasil…  (F2)": "✏️ Rename result…  (F2)",
    "🗑 Hapus dari daftar": "🗑 Remove from list",
    # file dialogs
    "Pilih gambar": "Select images",
    "Pilih folder gambar": "Select image folder",
    "Pilih folder output": "Select output folder",
    "Gambar (*.png *.jpg *.jpeg *.webp *.bmp *.tga *.tif *.tiff);;Semua file (*)":
        "Images (*.png *.jpg *.jpeg *.webp *.bmp *.tga *.tif *.tiff);;All files (*)",
    # preview dialog
    "Preview Sebelum / Sesudah": "Before / After Preview",
    "Zoom:": "Zoom:",
    "Fit": "Fit",
    "Ctrl + scroll untuk zoom": "Ctrl + scroll to zoom",
    "Sebelum — {size}": "Before — {size}",
    "Sesudah — {size}": "After — {size}",
    "Tutup": "Close",
    "SSIM: {score} ({note}) · {dims}": "SSIM: {score} ({note}) · {dims}",
    "identik/nyaris identik": "identical/nearly identical",
    "bagus": "good",
    "terlihat beda — cek visual": "visible difference — check visually",
    "kualitas turun signifikan": "significant quality loss",
    "Dimensi: {dims}": "Dimensions: {dims}",
    "⚠️ Gambar tidak bisa ditampilkan.\n\n{err}": "⚠️ Could not display this image.\n\n{err}",
    "⚠️ Sebelum: {b_err} · Sesudah: {a_err}": "⚠️ Before: {b_err} · After: {a_err}",
    "⚠️ File hasil (sesudah) tidak bisa dibaca — SSIM tidak tersedia. {err}":
        "⚠️ Result file (after) could not be read — SSIM unavailable. {err}",
    "⚠️ File sumber (sebelum) tidak bisa dibaca — SSIM tidak tersedia. {err}":
        "⚠️ Source file (before) could not be read — SSIM unavailable. {err}",
    # status bar
    "⚠️ Tool belum terpasang: {missing}": "⚠️ Missing tools: {missing}",
    "✅ Tool siap: {tools}": "✅ Tools ready: {tools}",
    "  |  KTX2 export: ✅ ktx/toktx aktif": "  |  KTX2 export: ✅ ktx/toktx active",
    "  |  KTX2 export: ❌ ktx/toktx belum terpasang": "  |  KTX2 export: ❌ ktx/toktx not installed",
    # ---------------- PDF tab ----------------
    "📄 PDF → JPG": "📄 PDF → JPG",
    "🖼️ Gambar → PDF": "🖼️ Images → PDF",
    "➕ Tambah PDF": "➕ Add PDFs",
    "atau tarik & lepas file PDF ke sini": "or drag & drop PDF files here",
    "Pengaturan PDF → JPG": "PDF → JPG Settings",
    "Pengaturan PDF → JPG  ·  output: {path}/<nama-pdf>/":
        "PDF → JPG Settings  ·  output: {path}/<pdf-name>/",
    "DPI:": "DPI:",
    "Kualitas JPG:": "JPG quality:",
    "Max KB / halaman:": "Max KB / page:",
    "Tanpa batas": "Unlimited",
    "Halaman:": "Pages:",
    "semua (contoh: 1-3,5)": "all (e.g. 1-3,5)",
    "Resolusi render. 100–150 untuk referensi, 200–300 kalau teks harus tajam.":
        "Render resolution. 100–150 for reference, 200–300 if text must be crisp.",
    "0 = tanpa batas. Kalau diisi, tiap halaman di-resize/di-kompres sampai ≤ target.":
        "0 = unlimited. When set, each page is resized/compressed until ≤ target.",
    "Belum ada PDF.": "No PDFs yet.",
    "▶ Konversi ke JPG": "▶ Convert to JPG",
    "{n} PDF siap dikonversi.": "{n} PDFs ready to convert.",
    "Memproses…": "Processing…",
    "{pages} halaman": "{pages} pages",
    "? halaman": "? pages",
    "{name} — {pinfo} ({size})": "{name} — {pinfo} ({size})",
    "{base}  →  ✅ {n} hal, {size}": "{base}  →  ✅ {n} pages, {size}",
    "Selesai: {n} PDF, {pages} halaman, total {size}": "Done: {n} PDFs, {pages} pages, total {size}",
    "Selesai: tidak ada PDF yang berhasil dikonversi.":
        "Done: no PDFs were converted successfully.",
    "Pilih PDF": "Select PDFs",
    "PDF (*.pdf);;Semua file (*)": "PDF (*.pdf);;All files (*)",
    "Belum ada PDF. Tambah PDF dulu.": "No PDFs yet. Add PDFs first.",
    # images -> pdf
    "➕ Tambah Gambar": "➕ Add Images",
    "↑ Naik": "↑ Up",
    "↓ Turun": "↓ Down",
    "urutan = urutan halaman PDF (tarik gambar ke sini juga bisa)":
        "order = PDF page order (you can drop images here too)",
    "Pengaturan Gambar → PDF": "Images → PDF Settings",
    "Kualitas:": "Quality:",
    "Output: satu file PDF (dipilih saat klik tombol)":
        "Output: one PDF file (chosen when clicking the button)",
    "📄 Buat PDF…": "📄 Create PDF…",
    "Belum ada gambar.": "No images yet.",
    "{n} gambar · urutan = halaman PDF.": "{n} images · order = PDF page order.",
    "{name} — {dims} ({size})": "{name} — {dims} ({size})",
    "Belum ada gambar. Tambah gambar dulu.": "No images yet. Add images first.",
    "Simpan PDF": "Save PDF",
    "PDF (*.pdf)": "PDF (*.pdf)",
    "Membuat PDF…": "Creating PDF…",
    "✅ Tersimpan: {path} ({size})": "✅ Saved: {path} ({size})",
    "❌ Gagal: {msg}": "❌ Failed: {msg}",
    "Gagal membuat PDF:\n{msg}": "Could not create PDF:\n{msg}",
    # tooltips PDF
    "Pilih folder output… ": "Choose output folder… ",
}
