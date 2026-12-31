# TexShrink — Panduan Pengguna (Bahasa Indonesia)

[English](USER_GUIDE.md)

Panduan ini menjelaskan semua bagian TexShrink. Install & download release ada di [README.id.md](../README.id.md).

![Jendela utama](screenshot-kompres.png)

## 1. Mulai cepat

1. Jalankan TexShrink (AppImage, folder portabel, atau `python3 main.py`).
2. Tarik file/folder gambar ke jendela — atau pakai **Tambah File** / **Tambah Folder**. Folder di-scan rekursif; `.godot`, `.git`, `node_modules`, `optimized` dilewati.
3. Biarkan preset di **Seimbang** (q85) untuk percobaan pertama. Opsional: atur **Target format**, **Texture role**, **Max dimensi**, lokasi output dan pola nama.
4. Cek kolom **Status** untuk peringatan, lalu klik **▶ Kompres Semua**.
5. Hasil default masuk **`~/Pictures/optimaize/`**. Klik **📂 Buka Folder Output**, pilih baris lalu tekan **🔍 Preview** (atau F3) untuk membandingkan before/after + SSIM.
6. Di Godot, atur panel **Import** texture (lihat §7).

Semua setting diingat (preset, kualitas, role, lokasi output, pola nama, setting PDF, bahasa, ukuran jendela) di `~/.config/texshrink/settings.json`. Hapus file itu untuk reset ke default.

## 2. Ganti bahasa

Gunakan selector **Language** di kanan atas: **🇬🇧 English** / **🇮🇩 Indonesia**. Seluruh UI (termasuk tab Panduan & dialog) langsung berganti bahasa dan pilihannya disimpan. Antrean tabel dikosongkan saat ganti bahasa karena tab dibangun ulang dalam bahasa baru — setting kamu tetap.

## 3. Tab Kompres

### 3.1 Panel kiri — Kualitas / Format

| Kontrol | Fungsi |
|---|---|
| **Preset** | `Seimbang` (q85, PNG → palette pngquant, JPG/WebP di-encode ulang), `Lossless` (kualitas 100%: PNG oxipng, JPG jpegoptim lossless, WebP lossless `-exact`), `Kecil maksimal` (q65), `Custom`. |
| **Kualitas** | 10–100. PNG palette: rentang pngquant `Q-20..Q`; JPG/WebP: kualitas encode `Q`; KTX2 ETC1S: `Q` → qlevel 1–255 (q85 → 128, q100 → 255); KTX2 UASTC: `Q` → 0–4 (q85 → 2). |
| **Target format** | Berlaku ke semua baris (masih bisa diubah per baris). `Auto` mengikuti sumber: PNG → palette (atau lossless saat preset Lossless), JPG → JPG, WebP → WebP, format lain → PNG Lossless; role Normal/Data dipaksa PNG Lossless. |
| **Texture role** | `Auto` mendeteksi dari nama file (lihat §3.3). Bisa dipaksa Albedo, Normal Map, Data/Mask, atau UI/Sprite. |
| **Max dimensi** | Perkecil sisi terpanjang ke 4096/2048/1024/512 px (aspect terjaga, tidak pernah memperbesar). |
| **Strip metadata** | Buang metadata EXIF/teks. Saat aktif, orientasi EXIF diterapkan dulu dan profil ICC non-sRGB dikonversi ke sRGB, jadi gambar tidak miring/bergeser warna. |

Kotak di bawah **Target format** menampilkan badge, deskripsi, dan catatan Godot dari format terpilih.

### 3.2 Panel Output

| Kontrol | Fungsi |
|---|---|
| **Lokasi** | `Folder default — ~/Pictures/optimaize` (default), `Folder optimized/ di sebelah file`, `Folder pilihan…`, `Timpa file asli` (dengan backup `.orig`). |
| **Folder** | Menampilkan path aktif; bisa diedit saat mode Folder pilihan (diingat). |
| **Backup .orig** | Hanya mode Timpa: file asli disalin ke `file.ext.orig` sebelum diganti. |
| **Suffix nama** | Disisipkan sebelum ekstensi tiap hasil, mis. `_opt`. |
| **Pola nama hasil** | Rename hasil saat kompres. Token: `{name}` nama asli, `{ext}` ekstensi hasil (dengan titik), `{parent}` nama folder sumber, `{role}`, `{w}`, `{h}`, `{date}` (YYYYMMDD). Default `{name}{ext}`. Kalau hasil pola tanpa ekstensi, ekstensi target otomatis ditambah. Karakter tidak valid (`< > : " / \ | ? *`) diganti `_`. |

Kalau dua file dalam satu batch menghasilkan nama output sama, muncul konfirmasi berisi daftar bentroknya sebelum ada file ditulis.

Mode **Timpa file asli** + ganti format (mis. PNG → WebP) tidak pernah menghapus file asli: hasil konversi ditulis di sebelahnya setelah konfirmasi, jadi referensi `res://` tetap aman.

### 3.3 Texture role (auto-deteksi nama file)

- **Normal Map**: token `normal`, `nrm`, `nor`, `nml`, `bump`, `normalmap`, suffix `_n`, atau akhiran `_normal`, `_nrm`, `_bump`.
- **Data / Mask (linear)**: `orm`, `roughness`, `metallic`, `metalness`, `ao`, `ambientocclusion`, `occlusion`, `height`, `displacement`, `disp`, `mask`, `packed`, `smoothness`, `specular`, `data`, `mra`, `mrao`, `arm`, plus suffix `_orm`, `_roughness`, `_ao`, `_height`, `_mask`, …
- **Albedo / Color**: sisanya.
- **UI / Sprite**: hanya kalau dipilih manual.

Aturan aman (dicek di kolom Status dan saat jalan):

| Role | Diizinkan | Diblok |
|---|---|---|
| Normal Map | PNG Lossless, KTX2 UASTC, WebP (hanya preset Lossless) | JPG, PNG Palette, KTX2 ETC1S, WebP lossy |
| Data / Mask | PNG Lossless, KTX2 UASTC, WebP (hanya preset Lossless) | JPG, PNG Palette, KTX2 ETC1S, WebP lossy |
| Semua role | — | JPG kalau sumber punya kanal alpha sungguhan |
| Semua role, KTX2 | butuh `ktx`/`toktx` | — |

### 3.4 Kolom tabel

| Kolom | Arti |
|---|---|
| **File** | Nama file sumber; tooltip menampilkan path lengkap & role terdeteksi. |
| **Dimensi** | Lebar × tinggi sumber. |
| **Ukuran** | Ukuran file sumber. |
| **Est. VRAM** | Estimasi memori GPU kalau diimpor sebagai VRAM Compressed + mipmap penuh (×4/3): BC1 4 bpp (albedo opaque), BC3 8 bpp (albedo alpha), RGTC/BC5 8 bpp (normal/data), RGBA8 32 bpp (UI). Tooltip menjelaskan asumsinya. |
| **Target** | Dropdown format target per baris (awalnya mengikuti Target format global). |
| **Hasil** | Ukuran file output. |
| **Status** | Siap / Dilewati / error, peringatan kombinasi berbahaya, dimensi bukan kelipatan 4, NPOT. |

### 3.5 Setelah kompres

- **Tooltip Hasil**: ukuran asli → hasil, persentase hemat, path output; setelah Preview dibuka ditambah skor SSIM.
- **🔍 Preview** (atau double-click baris, klik kanan → Preview, F3): lihat §4.
- **✏️ Rename** (atau klik kanan → Rename hasil…, F2): rename file hasil di disk. Kalau tanpa ekstensi, ekstensi lama dipertahankan; kalau file tujuan sudah ada, minta konfirmasi. Path baris ikut di-update (preview/rename tetap jalan).
- **Baris ringkasan**: total sebelum → sesudah, persentase hemat, jumlah dilewati/gagal/dibatalkan, plus hint Preview.

## 4. Preview Before/After + SSIM

Syarat: baris punya hasil sukses dan file output masih ada di disk.

- **Zoom**: Fit, 50%, 75%, 100%, 150%, 200%, 400%. **Ctrl + scroll** untuk zoom di panel mana pun.
- Scroll satu panel → panel lain ikut (tersinkron).
- **SSIM** (global, luminance, Gaussian 11×11, σ=1.5; gambar > 192 px diperkecil dulu; implementasi pure Python/Pillow tanpa numpy):
  - ≥ 0.995 → *identik/nyaris identik*
  - ≥ 0.97 → *bagus*
  - ≥ 0.90 → *terlihat beda — cek visual*
  - < 0.90 → *kualitas turun signifikan*
- Dimensi sebelum → sesudah. Kalau beda (resize), gambar sesudah diskalakan ke ukuran sebelum untuk SSIM.
- Hasil KTX2 dibaca lewat `ktx extract --level 0`.
- Kalau file hilang/tidak terbaca, tiap panel menampilkan alasannya (tidak blank); kalau file hasil hilang, TexShrink memperingatkan sebelum membuka dialog.

## 5. Tab PDF

### PDF → JPG
- Tambah PDF dengan **➕ Tambah PDF** atau tarik & lepas ke tab PDF.
- **DPI** (72–600, default 150), **Kualitas JPG** (40–100, default 85), **Max KB / halaman** (0 = tanpa batas; kalau diisi, halaman di-resize/encode ulang sampai ≤ target), **Halaman** (kosong = semua; mis. `1-3,5`).
- Output: `~/Pictures/optimaize/<nama-pdf>/page-01.jpg`, `page-02.jpg`, … (zero-padded).

### Gambar → PDF
- Tambah gambar, atur urutan dengan **↑ Naik / ↓ Turun** (urutan list = urutan halaman).
- Slider **Kualitas**, lalu **📄 Buat PDF…** — dialog simpan mulai di `~/Pictures/optimaize/`. Area transparan diratakan ke putih.

## 6. Referensi CLI

```bash
python3 cli.py [paths...] [opsi]
```

| Opsi | Default | Keterangan |
|---|---|---|
| `--preset {balanced,lossless,max}` | `balanced` | Kualitas 85 / 100 / 65. |
| `--quality N` | nilai preset | 1–100; override preset. |
| `--target {auto,png_lossless,png_palette,webp,jpg,ktx2_etc1s,ktx2_uastc}` | `auto` | Target satu run. |
| `--role {auto,albedo,normal,data,ui}` | `auto` | Auto deteksi dari nama file. |
| `--max-dim N` | `0` | Perkecil sisi terpanjang. |
| `--output-mode {default,optimized,folder,overwrite}` | `default` | `default` = `~/Pictures/optimaize`. |
| `--output-dir PATH` | — | Wajib untuk `--output-mode folder`. |
| `--name-pattern PATTERN` | `{name}{ext}` | Token sama dengan GUI. |
| `--suffix STR` | kosong | Disisipkan sebelum ekstensi. |
| `--no-strip` | off | Pertahankan metadata. |
| `--no-backup` | off | Jangan tulis `.orig` di mode overwrite. |
| `--dry-run` | off | Hitung ukuran tanpa menulis file. |
| `--json` | off | Output JSON. |

Exit code: `0` sukses (skip diizinkan), `1` kalau ada error, `2` argumen salah / tidak ada file.

Contoh untuk CI:

```bash
python3 cli.py assets/textures --preset lossless --dry-run --json
```

## 7. Cheat sheet impor Godot

1. Pilih texture → panel **Import**.
2. **Albedo / color**: Compress Mode **Basis Universal** (satu source untuk desktop/mobile/web) atau **VRAM Compressed** (default desktop S3TC, mobile ETC2; aktifkan **High Quality** untuk BC7/ASTC). UI / pixel art → **Lossless**.
3. **Normal map**: sumber PNG Lossless atau KTX2 UASTC linear; centang **Normal Map** di Import.
4. **Data map** (ORM, roughness, metallic, AO, height): sumber PNG Lossless (atau KTX2 UASTC linear); jangan centang Normal Map; hindari kompresi lossy.
5. **Catatan KTX2 (Godot 4.7)**: loader KTX2 men-decompress `.ktx2` sRGB jadi RGBA8. Pakai KTX2 hanya untuk data linear (normal/data) atau engine lain sampai Godot memperbaikinya.
6. Mengecilkan file source tidak otomatis mengecilkan `.ctex`/VRAM — setting Import yang menentukan.

## 8. Troubleshooting

| Gejala | Solusi |
|---|---|
| Status bar bilang **Tool belum terpasang** | Install paket yang disebut (lihat README.id.md Prasyarat). Opsi KTX2 juga butuh `ktx`/`toktx`. |
| Opsi KTX2 tidak aktif | Install KTX-Software. `ktx create` diutamakan; `toktx` jadi fallback. |
| Preview bilang **File hasil tidak ditemukan** | Output sudah dipindah/di-rename/dihapus di luar TexShrink. Kompres ulang atau kembalikan filenya. |
| File **Dilewati — hasil tidak lebih kecil** | Kompresi format sama tidak lebih kecil dari sumber (sudah optimal). Asli tidak disentuh; coba format lain (mis. WebP). |
| Peringatan **Dimensi bukan kelipatan 4** | Kompresi blok (BC/ETC/KTX2) akan di-pad; atur Max dimensi ke 4096/2048/1024/512 atau resize sumbernya. |
| Ganti bahasa ditolak | Masih ada batch jalan; tunggu selesai/batalkan dulu. |
| Reset semua setting | Hapus `~/.config/texshrink/settings.json`. |

## 9. Lokasi file

- Output default: `~/Pictures/optimaize/`
- State/setting: `~/.config/texshrink/settings.json`
- Opsional KTX-Software: `~/.local/opt/ktx-<versi>/`, symlink di `~/.local/bin/`
