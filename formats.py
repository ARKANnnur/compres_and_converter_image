"""Registry format, badge/mark Godot, dan aturan keamanan TexShrink."""
from __future__ import annotations

import re
from dataclasses import dataclass

import i18n
from pathlib import Path
from typing import Optional

# Format gambar sumber yang didukung
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tga", ".tif", ".tiff"}

# Folder yang tidak di-scan saat menambah folder
SKIP_DIRS = {".godot", ".git", "node_modules", ".import", "optimized", "__pycache__", ".svn"}


@dataclass(frozen=True)
class TargetFormat:
    key: str
    label: str      # teks dropdown (dengan badge)
    short: str      # teks pendek buat tabel
    ext: str        # ekstensi output ("" untuk auto)
    badge: str      # mark/badge
    desc: str       # penjelasan singkat trade-off
    godot: str      # catatan Godot/game


TARGETS: list[TargetFormat] = [
    TargetFormat(
        key="auto",
        label="🔄 Auto (ikuti format asli)",
        short="Auto",
        ext="",
        badge="🔄 Auto",
        desc="Format target mengikuti sumber. PNG → palette/lossless sesuai preset, JPG tetap JPG, WebP tetap WebP.",
        godot="Pakai ini kalau malas mikir: yang penting format asli tetap kompatibel dengan Godot.",
    ),
    TargetFormat(
        key="png_lossless",
        label="✅ PNG Lossless (oxipng)",
        short="PNG Lossless",
        ext=".png",
        badge="✅ Aman",
        desc="Kompresi PNG tanpa kehilangan kualitas sama sekali (oxipng). Hemat 5–30%, kualitas 100%.",
        godot="UI, pixel art, sprite ber-alpha, normal map, dan data map (linear). Paling aman untuk source.",
    ),
    TargetFormat(
        key="png_palette",
        label="✅ PNG Palette 256 warna (pngquant)",
        short="PNG Palette",
        ext=".png",
        badge="✅ Hemat (stylized)",
        desc="Quantize ke ≤256 warna (lossy). Biasanya 60–80% lebih kecil; ada pengorbanan gradasi warna.",
        godot="Cocok untuk stylized/NPR & texture flat; ⚠️ hindari gradient halus, normal map, dan data map.",
    ),
    TargetFormat(
        key="webp",
        label="⭐ WebP",
        short="WebP",
        ext=".webp",
        badge="⭐ Terbaik untuk source",
        desc="Lossy + transparansi, paling kecil untuk albedo/color. Kualitas diatur slider.",
        godot="Didukung Godot 4 — bagus untuk albedo, background, sprite ber-alpha. Impor dengan Compress Mode Basis Universal / VRAM Compressed.",
    ),
    TargetFormat(
        key="jpg",
        label="⚠️ JPG",
        short="JPG",
        ext=".jpg",
        badge="⚠️ Situasional",
        desc="Lossy, ukuran kecil, TIDAK mendukung transparansi (alpha).",
        godot="Cocok untuk albedo/foto/background tanpa transparansi; ❌ jangan untuk normal map, data map, atau sprite transparan.",
    ),
    TargetFormat(
        key="ktx2_etc1s",
        label="⚠️ KTX2 — ETC1S (BasisLZ)",
        short="KTX2 ETC1S",
        ext=".ktx2",
        badge="⚠️ Eksperimental di Godot",
        desc="BasisLZ + mipmap. Di Godot 4.7 loader .ktx2 men-decompress KTX2 sRGB jadi RGBA8 (belum hemat VRAM).",
        godot="Untuk albedo lebih efektif: PNG/WebP lalu di Godot Import → Compress Mode = Basis Universal. KTX2 ETC1S berguna untuk engine lain / kalau loader KTX2 Godot sudah diperbaiki.",
    ),
    TargetFormat(
        key="ktx2_uastc",
        label="⚠️ KTX2 — UASTC",
        short="KTX2 UASTC",
        ext=".ktx2",
        badge="⚠️ Eksperimental · linear OK",
        desc="Basis Universal UASTC + zstd + mipmap. Linear (normal/data) tetap compressed di Godot (BPTC); sRGB (albedo) di-decompress jadi RGBA8.",
        godot="Cocok untuk normal map & data map (role Normal Map / Data/Mask → linear). Untuk albedo sRGB di Godot 4.7 belum hemat VRAM.",
    ),
]

TARGET_BY_KEY: dict[str, TargetFormat] = {t.key: t for t in TARGETS}


def target_ext(target: str) -> str:
    return TARGET_BY_KEY[target].ext


def source_ext_label(ext: str) -> str:
    ext = ext.lower().lstrip(".")
    return {"jpeg": "jpg", "tiff": "tif"}.get(ext, ext).upper()


# --------------------------------------------------------------------------
# Role (jenis texture) & deteksi otomatis dari nama file
# --------------------------------------------------------------------------
_NORMAL_TOKENS = {"normal", "nrm", "nor", "nml", "bump", "normalmap"}
_NORMAL_SUFFIXES = ("_normal", "-normal", "_nrm", "-nrm", "_nor", "-nor", "_bump", "-bump",
                    "_normalmap", "-normalmap", "_normal_map")

# Data map / mask (non-color, linear): ORM, roughness, metallic, AO, height, mask, dll.
_DATA_TOKENS = {"orm", "roughness", "metallic", "metalness", "ao", "ambientocclusion",
                "occlusion", "height", "displacement", "disp", "mask", "packed",
                "smoothness", "specular", "data", "mra", "mrao", "arm"}
_DATA_SUFFIXES = ("_orm", "-orm", "_roughness", "-roughness", "_metallic", "-metallic",
                  "_metalness", "-metalness", "_ao", "-ao", "_height", "-height",
                  "_displacement", "_mask", "-mask", "_smoothness", "_specular", "_data")

ROLES = [
    ("auto", "Auto (deteksi dari nama file)"),
    ("albedo", "Albedo / Color"),
    ("normal", "Normal Map"),
    ("data", "Data / Mask (linear: ORM, AO, height)"),
    ("ui", "UI / Sprite / Pixel art"),
]


def detect_role(path: str | Path) -> str:
    """Tebak role dari nama file. 'auto' → 'normal' | 'data' | 'albedo'."""
    stem = Path(path).stem.lower()
    tokens = [t for t in re.split(r"[^a-z0-9]+", stem) if t]
    if not tokens:
        return "albedo"
    if any(tok in _NORMAL_TOKENS for tok in tokens) or stem.endswith(_NORMAL_SUFFIXES):
        return "normal"
    if len(tokens) >= 2 and tokens[-1] == "n":
        return "normal"  # suffix satu huruf "_n" (umum: rock_n.png)
    if any(tok in _DATA_TOKENS for tok in tokens) or stem.endswith(_DATA_SUFFIXES):
        return "data"
    return "albedo"


def resolve_role(role: str, path: str | Path) -> str:
    if role in ("normal", "albedo", "data", "ui"):
        return role
    return detect_role(path)


# --------------------------------------------------------------------------
# Resolusi target & validasi keamanan
# --------------------------------------------------------------------------
def resolve_target(src_ext: str, role: str, target: str, lossless: bool = False) -> str:
    """Tentukan target final. role sudah di-resolve (bukan 'auto')."""
    if target != "auto":
        return target
    ext = src_ext.lower()
    if ext == ".jpeg":
        ext = ".jpg"
    if role in ("normal", "data"):
        return "png_lossless"
    if ext == ".jpg":
        return "jpg"
    if ext == ".webp":
        return "webp"
    if ext == ".png":
        return "png_lossless" if lossless else "png_palette"
    # bmp / tga / tif → PNG lossless
    return "png_lossless"


def validate_target(role: str, has_alpha: bool, target: str,
                    toktx_available: bool = True, lossless: bool = False) -> Optional[str]:
    """Kembalikan pesan peringatan kalau kombinasi berbahaya; None kalau aman."""
    if target == "jpg" and has_alpha:
        return "Sumber punya alpha — JPG tidak mendukung transparansi. Pakai WebP atau PNG."
    if role == "normal":
        if target in ("jpg", "png_palette", "ktx2_etc1s"):
            return "Normal map butuh kualitas penuh — pakai PNG Lossless atau KTX2 UASTC."
        if target == "webp" and not lossless:
            return "Normal map butuh lossless — pakai PNG Lossless / KTX2 UASTC, atau preset Lossless untuk WebP."
    if role == "data":
        if target in ("jpg", "png_palette", "ktx2_etc1s"):
            return "Data map harus lossless & linear — pakai PNG Lossless atau KTX2 UASTC."
        if target == "webp" and not lossless:
            return "Data map harus lossless — pakai PNG Lossless, atau preset Lossless untuk WebP lossless."
    if target in ("ktx2_etc1s", "ktx2_uastc") and not toktx_available:
        return "ktx/toktx (KTX-Software) belum terpasang."
    return None


def is_conversion(src_ext: str, target: str) -> bool:
    """True kalau hasil beda format (ekstensi) dari sumber."""
    return target_ext(target) != src_ext.lower()


def dimension_warning(width: int, height: int, target: str) -> Optional[str]:
    """Deteksi dimensi bermasalah untuk kompresi blok/GPU."""
    if width % 4 or height % 4:
        if target in ("ktx2_etc1s", "ktx2_uastc"):
            return "Dimensi bukan kelipatan 4 — kompresi blok KTX2 akan di-pad."
        return "Dimensi bukan kelipatan 4 — kompresi blok GPU (BC/ETC/KTX2) akan di-pad."
    if (width & (width - 1)) or (height & (height - 1)):
        return "Bukan power-of-two (NPOT) — didukung Godot 4, tapi kurang ideal untuk mipmap/kompresi blok."
    return None


# --------------------------------------------------------------------------
# Panduan (HTML) untuk tab Panduan
# --------------------------------------------------------------------------
GUIDE_HTML = """
<h2>Mark format untuk texture Godot / game</h2>
<table cellspacing="0" cellpadding="7" width="100%">
<tr style="background-color:#3a3a3a;color:#ffffff">
  <th align="left">Format</th><th align="left">Mark</th><th align="left">Cocok untuk</th><th align="left">Catatan Godot</th>
</tr>
<tr><td><b>PNG Lossless</b> (oxipng)</td><td>✅ Aman</td>
    <td>UI, pixel art, sprite ber-alpha, normal map, data map</td>
    <td><b>Wajib untuk normal map & data map.</b> Kualitas 100%, hemat 5–30%.</td></tr>
<tr><td><b>PNG Palette</b> (pngquant)</td><td>✅ Hemat (stylized)</td>
    <td>Texture flat / stylized / NPR</td>
    <td>Hemat 60–80%; ⚠️ hindari gradient halus, normal map, dan data map.</td></tr>
<tr><td><b>WebP</b></td><td>⭐ Terbaik untuk source</td>
    <td>Albedo, background, sprite ber-alpha</td>
    <td>Lossy + alpha; didukung penuh Godot 4. Impor dengan Compress Mode Basis Universal / VRAM Compressed.</td></tr>
<tr><td><b>JPG</b></td><td>⚠️ Situasional</td>
    <td>Albedo tanpa transparansi, foto, background</td>
    <td>Kecil & lossy; ❌ jangan normal map / data map / sprite alpha.</td></tr>
<tr><td><b>KTX2 ETC1S</b> (BasisLZ)</td><td>⚠️ Eksperimental di Godot</td>
    <td>Albedo/color (engine lain); export umum</td>
    <td>Godot 4.7: <b>.ktx2 sRGB di-decompress jadi RGBA8</b> oleh loader KTX2 → belum hemat VRAM. Untuk albedo pakai PNG/WebP + Import <b>Basis Universal</b>.</td></tr>
<tr><td><b>KTX2 UASTC</b></td><td>⚠️ Eksperimental · linear OK</td>
    <td>Normal map, data map (linear)</td>
    <td>Godot 4.7: KTX2 <b>linear</b> tetap compressed (BPTC); sRGB (albedo) di-decompress RGBA8.</td></tr>
<tr><td><b>TGA / BMP</b></td><td>❌ Jangan untuk runtime</td>
    <td>Format kerja saja</td>
    <td>Uncompressed, besar. Konversi ke PNG/WebP.</td></tr>
</table>

<h3>Role texture (auto-deteksi dari nama file)</h3>
<ul>
  <li><b>Normal Map</b> (…_normal, …_n, …_nrm, …_bump): PNG Lossless atau KTX2 UASTC (linear). Diblok: JPG, PNG Palette, ETC1S, WebP lossy.</li>
  <li><b>Data / Mask (linear)</b> (…_orm, …_roughness, …_metallic, …_ao, …_height, …_mask): PNG Lossless atau KTX2 UASTC dengan transfer function <b>linear</b>. Jangan pakai kompresi lossy.</li>
  <li><b>Albedo / Color</b>: PNG Palette (stylized) atau WebP; JPG kalau tanpa alpha.</li>
  <li><b>UI / Sprite</b>: PNG Lossless (atau WebP kalau mau kecil).</li>
</ul>

<h3>Bukti tes: KTX2 di Godot 4.7.2 (512×512 + mipmap)</h3>
<table cellspacing="0" cellpadding="6" width="100%">
<tr style="background-color:#3a3a3a;color:#ffffff"><th align="left">File</th><th align="left">Class di Godot</th><th align="left">Format data</th><th align="left">Ukuran</th></tr>
<tr><td>tex.ktx2 ETC1S sRGB</td><td>ImageTexture</td><td>RGBA8 (uncompressed)</td><td>1.4 MB</td></tr>
<tr><td>tex_uastc.ktx2 UASTC sRGB</td><td>ImageTexture</td><td>RGBA8 (uncompressed)</td><td>1.4 MB</td></tr>
<tr><td>tex_lin.ktx2 ETC1S linear</td><td>ImageTexture</td><td>BPTC_RGBA (compressed)</td><td>349 KB</td></tr>
<tr><td>tex.png (default)</td><td>CompressedTexture2D</td><td>di-import Godot</td><td>—</td></tr>
</table>
<p>Kesimpulan: untuk <b>albedo/color</b> jangan andalkan .ktx2 langsung di Godot 4.7. Pakai PNG/JPG/WebP
lalu di panel Import pilih <b>Compress Mode → Basis Universal</b> (multi-platform) atau <b>VRAM Compressed</b>.
Untuk <b>normal map / data linear</b>, KTX2 UASTC tetap compressed (BPTC).</p>

<h3>Penting: format source vs VRAM di Godot</h3>
<p>Format <b>source</b> (PNG/JPG/WebP) hanya mempengaruhi ukuran repo & kecepatan impor.
Mengecilkan file source <b>belum tentu</b> mengecilkan hasil export (.ctex / VRAM), karena Godot
meng-impor ulang gambar sesuai setting Import. Hemat <b>VRAM</b> diatur di panel <b>Import</b>:</p>
<ul>
  <li><b>Compress Mode → VRAM Compressed</b>: desktop default <b>S3TC</b> (BC1 4bpp / BC3 8bpp),
      mobile default <b>ETC2</b>; <b>BC7 (BPTC, 8bpp) / ASTC hanya kalau High Quality diaktifkan</b> — tidak otomatis.</li>
  <li><b>Compress Mode → Basis Universal</b>: di-compress jadi Basis saat impor, satu hasil untuk semua platform
      (transcode saat load). Ini jalur hemat VRAM yang disarankan untuk albedo di Godot 4.7.</li>
  <li><b>Normal map:</b> centang <b>Normal Map</b> di Import; sumbernya PNG Lossless atau KTX2 UASTC linear.</li>
  <li><b>Data map:</b> JANGAN centang Normal Map; pakai sumber lossless; di KTX2 pastikan oetf linear.</li>
</ul>

<h3>Preset kualitas</h3>
<ul>
  <li><b>Seimbang</b> — kualitas ~85, PNG → palette pngquant (lossy ringan), format lain di-re-encode. Titik awal terbaik.</li>
  <li><b>Lossless (aman)</b> — PNG → oxipng saja, JPG/WebP dioptimasi tanpa turun kualitas (WebP pakai -exact). Buat normal map, data map, UI, pixel art.</li>
  <li><b>Kecil maksimal</b> — kualitas ~65, ukuran paling agresif; cek visual setelahnya.</li>
  <li><b>Custom</b> — slider kualitas bebas.</li>
</ul>

<h3>Catatan metadata</h3>
<p>Saat "Strip metadata" aktif, TexShrink otomatis: (1) memutar gambar sesuai EXIF orientation,
dan (2) mengonversi profil ICC non-sRGB (mis. Display P3/Adobe RGB) ke sRGB sebelum profil dibuang,
supaya foto tidak miring/bergeser warna.</p>
"""


# --------------------------------------------------------------------------
# Akses teks format yang mengikuti bahasa aktif
# --------------------------------------------------------------------------
def t_label(key: str) -> str:
    return i18n.tr(TARGET_BY_KEY[key].label)


def t_short(key: str) -> str:
    return i18n.tr(TARGET_BY_KEY[key].short)


def t_badge(key: str) -> str:
    return i18n.tr(TARGET_BY_KEY[key].badge)


def t_desc(key: str) -> str:
    return i18n.tr(TARGET_BY_KEY[key].desc)


def t_godot(key: str) -> str:
    return i18n.tr(TARGET_BY_KEY[key].godot)


def role_label(key: str) -> str:
    for k, label in ROLES:
        if k == key:
            return i18n.tr(label)
    return key


def guide_html() -> str:
    return GUIDE_HTML_EN if i18n.get_language() == "en" else GUIDE_HTML


GUIDE_HTML_EN = """
<h2>Format marks for Godot / game textures</h2>
<table cellspacing="0" cellpadding="7" width="100%">
<tr style="background-color:#3a3a3a;color:#ffffff">
  <th align="left">Format</th><th align="left">Mark</th><th align="left">Best for</th><th align="left">Godot notes</th>
</tr>
<tr><td><b>PNG Lossless</b> (oxipng)</td><td>✅ Safe</td>
    <td>UI, pixel art, alpha sprites, normal maps, data maps</td>
    <td><b>Required for normal maps & data maps.</b> 100% quality, saves 5–30%.</td></tr>
<tr><td><b>PNG Palette</b> (pngquant)</td><td>✅ Saves space (stylized)</td>
    <td>Flat / stylized / NPR textures</td>
    <td>Saves 60–80%; ⚠️ avoid for smooth gradients, normal maps, data maps.</td></tr>
<tr><td><b>WebP</b></td><td>⭐ Best for source</td>
    <td>Albedo, backgrounds, alpha sprites</td>
    <td>Lossy + alpha; fully supported by Godot 4. Import with Compress Mode Basis Universal / VRAM Compressed.</td></tr>
<tr><td><b>JPG</b></td><td>⚠️ Situational</td>
    <td>Opaque albedo, photos, backgrounds</td>
    <td>Small & lossy; ❌ never for normal maps / data maps / alpha sprites.</td></tr>
<tr><td><b>KTX2 ETC1S</b> (BasisLZ)</td><td>⚠️ Experimental in Godot</td>
    <td>Albedo/color (other engines), general export</td>
    <td>Godot 4.7: the <b>KTX2 loader decompresses sRGB .ktx2 to RGBA8</b> → no VRAM savings yet. For albedo use PNG/WebP + Import <b>Basis Universal</b>.</td></tr>
<tr><td><b>KTX2 UASTC</b></td><td>⚠️ Experimental · linear OK</td>
    <td>Normal maps, data maps (linear)</td>
    <td>Godot 4.7: <b>linear</b> KTX2 stays compressed (BPTC); sRGB (albedo) is decompressed to RGBA8.</td></tr>
<tr><td><b>TGA / BMP</b></td><td>❌ Not for runtime</td>
    <td>Working formats only</td>
    <td>Uncompressed, large. Convert to PNG/WebP.</td></tr>
</table>

<h3>Texture roles (auto-detected from filename)</h3>
<ul>
  <li><b>Normal Map</b> (…_normal, …_n, …_nrm, …_bump): PNG Lossless or KTX2 UASTC (linear). Blocked: JPG, PNG Palette, ETC1S, lossy WebP.</li>
  <li><b>Data / Mask (linear)</b> (…_orm, …_roughness, …_metallic, …_ao, …_height, …_mask): PNG Lossless or KTX2 UASTC with <b>linear</b> transfer function. Never use lossy compression.</li>
  <li><b>Albedo / Color</b>: PNG Palette (stylized) or WebP; JPG when there is no alpha.</li>
  <li><b>UI / Sprite</b>: PNG Lossless (or WebP to save space).</li>
</ul>

<h3>Test evidence: KTX2 in Godot 4.7.2 (512×512 + mipmaps)</h3>
<table cellspacing="0" cellpadding="6" width="100%">
<tr style="background-color:#3a3a3a;color:#ffffff"><th align="left">File</th><th align="left">Godot class</th><th align="left">Data format</th><th align="left">Size</th></tr>
<tr><td>tex.ktx2 ETC1S sRGB</td><td>ImageTexture</td><td>RGBA8 (uncompressed)</td><td>1.4 MB</td></tr>
<tr><td>tex_uastc.ktx2 UASTC sRGB</td><td>ImageTexture</td><td>RGBA8 (uncompressed)</td><td>1.4 MB</td></tr>
<tr><td>tex_lin.ktx2 ETC1S linear</td><td>ImageTexture</td><td>BPTC_RGBA (compressed)</td><td>349 KB</td></tr>
<tr><td>tex.png (default)</td><td>CompressedTexture2D</td><td>imported by Godot</td><td>—</td></tr>
</table>
<p>Conclusion: for <b>albedo/color</b>, don't rely on .ktx2 directly in Godot 4.7. Use PNG/JPG/WebP
and set <b>Import → Compress Mode → Basis Universal</b> (multi-platform) or <b>VRAM Compressed</b>.
For <b>normal maps / linear data</b>, KTX2 UASTC stays compressed (BPTC).</p>

<h3>Important: source format vs VRAM in Godot</h3>
<p><b>Source</b> format (PNG/JPG/WebP) only affects repo size & import speed. Shrinking the source file
<b>does not necessarily</b> shrink the exported result (.ctex / VRAM), because Godot re-imports the image
according to its Import settings. <b>VRAM</b> savings are configured in the <b>Import</b> panel:</p>
<ul>
  <li><b>Compress Mode → VRAM Compressed</b>: desktop defaults to <b>S3TC</b> (BC1 4bpp / BC3 8bpp),
      mobile defaults to <b>ETC2</b>; <b>BC7 (BPTC, 8bpp) / ASTC only when High Quality is enabled</b> — not automatic.</li>
  <li><b>Compress Mode → Basis Universal</b>: compressed to Basis on import, one result for all platforms
      (transcoded on load). This is the recommended VRAM-saving path for albedo in Godot 4.7.</li>
  <li><b>Normal map:</b> tick <b>Normal Map</b> in Import; use PNG Lossless or linear KTX2 UASTC as source.</li>
  <li><b>Data map:</b> do NOT tick Normal Map; use a lossless source; make sure KTX2 uses linear transfer.</li>
</ul>

<h3>Quality presets</h3>
<ul>
  <li><b>Balanced</b> — quality ~85, PNG → pngquant palette (light lossy), other formats re-encoded. Best starting point.</li>
  <li><b>Lossless (safe)</b> — PNG → oxipng only, JPG/WebP optimized without quality loss (WebP uses -exact). For normal maps, data maps, UI, pixel art.</li>
  <li><b>Maximum shrink</b> — quality ~65, most aggressive size reduction; check visually afterwards.</li>
  <li><b>Custom</b> — free quality slider.</li>
</ul>

<h3>Metadata notes</h3>
<p>When "Strip metadata" is enabled, TexShrink automatically: (1) applies EXIF orientation,
and (2) converts non-sRGB ICC profiles (e.g. Display P3/Adobe RGB) to sRGB before dropping the profile,
so photos are not rotated or color-shifted.</p>
"""
