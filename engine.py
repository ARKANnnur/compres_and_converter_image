"""engine.py — pipeline kompresi/konversi gambar, PDF, KTX2. Tanpa dependensi Qt.

Semua encoder memakai CLI yang sudah terpasang di sistem:
  magick, pngquant, oxipng, jpegoptim, cwebp, toktx, pdftoppm, pdfinfo
"""
from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import tempfile
import threading
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Iterable, Optional, Sequence

from PIL import Image, ImageCms, ImageOps

import formats
import settings

# ---------------------------------------------------------------------------
# Tipe data
# ---------------------------------------------------------------------------


class EngineError(Exception):
    pass


@dataclass
class ImageInfo:
    width: int
    height: int
    has_alpha: bool
    fmt: str = ""


@dataclass
class CompressOptions:
    quality: int = 85
    target: str = "auto"
    role: str = "auto"          # auto | albedo | normal | data | ui
    max_dim: int = 0            # 0 = tidak di-resize
    strip: bool = True
    lossless: bool = False      # preset Lossless
    output_mode: str = "optimized"  # default | optimized | folder | overwrite
    output_dir: Optional[str] = None
    backup: bool = True
    suffix: str = ""
    name_pattern: str = "{name}{ext}"  # rename hasil; token: {name} {ext} {parent} {role} {w} {h} {date}
    dry_run: bool = False       # hitung ukuran hasil tanpa menulis file


@dataclass
class JobResult:
    src: str
    out: Optional[str] = None
    status: str = "ok"          # ok | skipped | error | cancelled
    before: int = 0
    after: int = 0
    target: str = ""
    message: str = ""


@dataclass
class PdfRenderOptions:
    dpi: int = 150
    quality: int = 85
    max_kb: int = 0             # 0 = tanpa batas
    pages: str = ""             # "" = semua; contoh "1-3,5"
    out_dir: Optional[str] = None  # None = optimized/<namapdf>/ di sebelah PDF


@dataclass
class PdfRenderResult:
    pdf: str
    out_dir: str = ""
    files: list[str] = field(default_factory=list)
    total_bytes: int = 0
    ok: bool = False
    message: str = ""


# ---------------------------------------------------------------------------
# Helper tool
# ---------------------------------------------------------------------------

REQUIRED_TOOLS = ("magick", "pngquant", "oxipng", "jpegoptim", "cwebp",
                  "toktx", "pdftoppm", "pdfinfo")
OPTIONAL_TOOLS = ("ktx",)


def have(tool: str) -> bool:
    return shutil.which(tool) is not None


def tools_status() -> dict[str, bool]:
    return {t: have(t) for t in (*REQUIRED_TOOLS, *OPTIONAL_TOOLS)}


def _run(cmd: Sequence[object], timeout: int = 900) -> subprocess.CompletedProcess:
    cmd = [str(c) for c in cmd]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as e:
        raise EngineError(f"tool tidak ditemukan: {cmd[0]}") from e
    except subprocess.TimeoutExpired as e:
        raise EngineError(f"timeout menjalankan {Path(cmd[0]).name}") from e
    if p.returncode != 0:
        lines = [ln.strip() for ln in (p.stderr or p.stdout or "").splitlines() if ln.strip()]
        tail = lines[-1] if lines else ""
        raise EngineError(f"{Path(cmd[0]).name} gagal (kode {p.returncode}): {tail}")
    return p


# ---------------------------------------------------------------------------
# Metadata & pengumpulan file
# ---------------------------------------------------------------------------


def image_info(path: str | Path) -> ImageInfo:
    try:
        with Image.open(path) as im:
            im.load()
            width, height = im.size
            bands = im.getbands()
            has_alpha = "A" in bands or "a" in bands or (
                im.mode == "P" and "transparency" in im.info
            )
            if has_alpha and ("A" in bands or "a" in bands):
                lo, _hi = im.getchannel("A").getextrema()
                has_alpha = lo < 255
            return ImageInfo(width, height, bool(has_alpha), (im.format or "").lower())
    except Exception as e:  # PIL melempar banyak tipe error
        raise EngineError(f"gagal baca gambar: {e}") from e


def collect_images(paths: Iterable[str], recursive: bool = True) -> list[str]:
    """Kumpulkan file gambar dari file/folder. Skip .godot, .git, optimized, dll."""
    out: list[str] = []
    for raw in paths:
        p = Path(raw).expanduser()
        if p.is_dir():
            if recursive:
                for root, dirs, files in os.walk(p):
                    dirs[:] = sorted(d for d in dirs if d not in formats.SKIP_DIRS)
                    for f in sorted(files):
                        fp = Path(root) / f
                        if fp.suffix.lower() in formats.IMAGE_EXTS:
                            out.append(str(fp))
            else:
                for fp in sorted(p.iterdir()):
                    if fp.is_file() and fp.suffix.lower() in formats.IMAGE_EXTS:
                        out.append(str(fp))
        elif p.is_file() and p.suffix.lower() in formats.IMAGE_EXTS:
            out.append(str(p))
    seen: set[str] = set()
    uniq: list[str] = []
    for s in out:
        key = os.path.realpath(s)
        if key not in seen:
            seen.add(key)
            uniq.append(s)
    return uniq


def collect_pdfs(paths: Iterable[str]) -> list[str]:
    out: list[str] = []
    for raw in paths:
        p = Path(raw).expanduser()
        if p.is_dir():
            for fp in sorted(p.glob("*.pdf")):
                out.append(str(fp))
        elif p.is_file() and p.suffix.lower() == ".pdf":
            out.append(str(p))
    return out


def human_bytes(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    if n < 1024 ** 2:
        return f"{n / 1024:.1f} KB"
    return f"{n / 1024 ** 2:.2f} MB"


# ---------------------------------------------------------------------------
# Encoder per format (semua: src -> out, out adalah file temp)
# ---------------------------------------------------------------------------


def _png_has_alpha(path: str | Path) -> bool:
    try:
        with Image.open(path) as im:
            return "A" in im.getbands() or im.mode == "P" and "transparency" in im.info
    except Exception:
        return True


def encode_png_lossless(src: Path, out: Path, strip: bool = True) -> None:
    """oxipng (atau fallback magick). Sumber non-PNG dikonversi dulu ke PNG."""
    if src.suffix.lower() != ".png":
        kind = "PNG32" if _png_has_alpha(src) else "PNG24"
        cmd = ["magick", str(src), "-auto-orient"]
        if strip:
            cmd.append("-strip")
        cmd += ["-define", "png:compression-level=9", f"{kind}:{out}"]
        _run(cmd)
    else:
        shutil.copyfile(src, out)
        if have("oxipng"):
            cmd = ["oxipng", "-q", "-o4"]
            if strip:
                cmd += ["--strip", "safe"]
            cmd += ["--", str(out)]
            try:
                _run(cmd)
                return
            except EngineError:
                pass  # fallback magick di bawah
        kind = "PNG32" if _png_has_alpha(out) else "PNG24"
        cmd = ["magick", str(out), "-define", "png:compression-level=9",
               "-define", "png:compression-filter=5",
               "-define", "png:compression-strategy=1", f"{kind}:{out}"]
        if strip:
            cmd.insert(2, "-strip")
        _run(cmd)
    # kalau tadi konversi magick, masih bisa dioptimasi oxipng
    if src.suffix.lower() != ".png" and have("oxipng"):
        cmd = ["oxipng", "-q", "-o4"]
        if strip:
            cmd += ["--strip", "safe"]
        cmd += ["--", str(out)]
        try:
            _run(cmd)
        except EngineError:
            pass


def encode_png_palette(src: Path, out: Path, quality: int, strip: bool = True) -> None:
    """pngquant 256 warna (lossy) + oxipng. Fallback magick palette."""
    q = max(1, min(100, int(quality)))
    minq = max(1, q - 20) if q > 40 else max(1, q)
    ok = False
    if have("pngquant"):
        cmd = ["pngquant", f"--quality={minq}-{q}", "--speed", "1"]
        if strip:
            cmd.append("--strip")
        cmd += ["--force", "--output", str(out), "--", str(src)]
        try:
            _run(cmd)
            ok = out.exists() and out.stat().st_size > 0
        except EngineError:
            ok = False
        if not ok:
            # kualitas minimum tidak tercapai → longgarkan batas bawah sekali
            cmd = ["pngquant", f"--quality={max(1, minq - 20)}-{q}", "--speed", "1"]
            if strip:
                cmd.append("--strip")
            cmd += ["--force", "--output", str(out), "--", str(src)]
            try:
                _run(cmd)
                ok = out.exists() and out.stat().st_size > 0
            except EngineError:
                ok = False
    if not ok:
        cmd = ["magick", str(src), "-auto-orient", "-dither", "FloydSteinberg", "-colors", "256"]
        if strip:
            cmd.append("-strip")
        cmd.append(f"PNG8:{out}")
        _run(cmd)
    if have("oxipng") and out.exists():
        cmd = ["oxipng", "-q", "-o2"]
        if strip:
            cmd += ["--strip", "safe"]
        cmd += ["--", str(out)]
        try:
            _run(cmd)
        except EngineError:
            pass


def encode_jpg(src: Path, out: Path, quality: int, strip: bool = True,
               lossless: bool = False) -> None:
    q = max(1, min(100, int(quality)))
    if lossless and src.suffix.lower() in (".jpg", ".jpeg") and have("jpegoptim"):
        shutil.copyfile(src, out)
        cmd = ["jpegoptim", "-q"]
        if strip:
            cmd.append("--strip-all")
        cmd += ["--", str(out)]
        try:
            _run(cmd)
            return
        except EngineError:
            pass
    cmd = ["magick", str(src), "-auto-orient"]
    if strip:
        cmd.append("-strip")
    cmd += ["-sampling-factor", "4:2:0", "-interlace", "JPEG",
            "-quality", str(q), f"jpg:{out}"]
    _run(cmd)


def encode_webp(src: Path, out: Path, quality: int, strip: bool = True,
                lossless: bool = False) -> None:
    q = max(1, min(100, int(quality)))
    native = (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff")
    if have("cwebp") and src.suffix.lower() in native:
        cmd = ["cwebp", "-quiet"]
        if lossless:
            # -exact: jangan ubah nilai RGB di piksel transparan penuh (penting utk channel packing)
            cmd += ["-lossless", "-exact", "-z", "9"]
        else:
            cmd += ["-q", str(q), "-m", "6"]
        if strip:
            cmd += ["-metadata", "none"]
        cmd += [str(src), "-o", str(out)]
        _run(cmd)
        return
    cmd = ["magick", str(src), "-auto-orient"]
    if strip:
        cmd.append("-strip")
    if lossless:
        cmd += ["-define", "webp:lossless=true", "-define", "webp:exact=true",
                "-define", "webp:method=6"]
    else:
        cmd += ["-quality", str(q), "-define", "webp:method=6"]
    cmd.append(f"webp:{out}")
    _run(cmd)


def ktx_available() -> bool:
    return have("ktx") or have("toktx")


def encode_ktx2(src: Path, out: Path, mode: str, quality: int, role: str) -> None:
    """mode: 'etc1s' | 'uastc'. Utamakan `ktx create` (pengganti toktx), fallback toktx."""
    linear = role in ("normal", "data")
    if have("ktx"):
        # ktx create: input dulu, output terakhir.
        # --assign-tf WAJIB: tanpa itu ktx create menganggap PNG 8-bit sRGB lalu
        # mengonversi piksel normal/data ke linear (rusak, max diff ~73).
        tf = "linear" if linear else "srgb"
        vkfmt = "R8G8B8A8_UNORM" if linear else "R8G8B8A8_SRGB"
        cmd = ["ktx", "create", "--format", vkfmt, "--assign-tf", tf, "--generate-mipmap"]
        if mode == "etc1s":
            cmd += ["--encode", "basis-lz", "--qlevel", str(_etc1s_qlevel(quality))]
        else:
            cmd += ["--encode", "uastc", "--uastc-quality", str(_uastc_quality(quality)),
                    "--zstd", "18"]
        cmd += [str(src), str(out)]
        _run(cmd, timeout=1200)
        return

    if not have("toktx"):
        raise EngineError("ktx/toktx (KTX-Software) belum terpasang")

    # toktx (legacy): output dulu, baru input
    cmd = ["toktx", "--t2", "--encode", "etc1s" if mode == "etc1s" else "uastc"]
    if mode == "etc1s":
        cmd += ["--qlevel", str(_etc1s_qlevel(quality))]
    else:
        cmd += ["--uastc_quality", str(_uastc_quality(quality)), "--zcmp", "18"]
    cmd += ["--genmipmap", "--assign_oetf", "linear" if linear else "srgb",
            str(out), str(src)]
    _run(cmd, timeout=1200)


def _etc1s_qlevel(quality: int) -> int:
    """Map slider 0-100 ke qlevel 1-255; q85 -> 128 (rekomendasi Godot), q100 -> 255."""
    q = max(1, min(100, int(quality)))
    if q <= 85:
        return max(1, min(255, round(q * 128 / 85)))
    return max(1, min(255, round(128 + (q - 85) * 127 / 15)))


def _uastc_quality(quality: int) -> int:
    if quality <= 55:
        return 0
    if quality <= 70:
        return 1
    if quality <= 85:
        return 2
    if quality <= 95:
        return 3
    return 4


# ---------------------------------------------------------------------------
# Normalisasi metadata: EXIF orientation & ICC → sRGB sebelum strip
# ---------------------------------------------------------------------------


def _normalize_source(src: Path, td: Path, strip: bool) -> Path:
    """Auto-orient EXIF dan konversi ICC non-sRGB ke sRGB sebelum metadata dibuang.

    Return path asli kalau tidak ada yang perlu diubah (nol biaya untuk file normal).
    """
    if not strip:
        return src
    try:
        with Image.open(src) as im0:
            im0.load()
            try:
                orientation = int(im0.getexif().get(0x0112, 1) or 1)
            except Exception:
                orientation = 1
            icc = im0.info.get("icc_profile")
            needs_icc = False
            if icc:
                try:
                    prof = ImageCms.ImageCmsProfile(io.BytesIO(icc))
                    desc = (ImageCms.getProfileDescription(prof) or "").lower()
                    needs_icc = "srgb" not in desc
                except Exception:
                    needs_icc = True
            if orientation == 1 and not needs_icc:
                return src
            im = ImageOps.exif_transpose(im0) if orientation != 1 else im0.copy()
            if needs_icc and icc:
                try:
                    srgb = ImageCms.createProfile("sRGB")
                    prof = ImageCms.ImageCmsProfile(io.BytesIO(icc))
                    has_a = "A" in im.getbands() or (
                        im.mode == "P" and "transparency" in im.info)
                    if has_a:
                        rgba = im.convert("RGBA")
                        rgb = ImageCms.profileToProfile(
                            rgba.convert("RGB"), prof, srgb, outputMode="RGB")
                        rgb.putalpha(rgba.getchannel("A"))
                        im = rgb
                    else:
                        im = ImageCms.profileToProfile(
                            im.convert("RGB"), prof, srgb, outputMode="RGB")
                except Exception:
                    pass  # gagal konversi: biarkan, ICC akan ikut ter-strip
            out = td / "normalized.png"
            im.save(out)
            return out
    except Exception:
        return src


# ---------------------------------------------------------------------------
# Estimasi VRAM (untuk kolom Est. VRAM di UI)
# ---------------------------------------------------------------------------


def estimate_vram(info: ImageInfo, role: str) -> tuple[int, str]:
    """Estimasi VRAM di GPU (byte) + label format blok.

    Asumsi: Godot Compress Mode = VRAM Compressed default + full mipmap chain (×4/3).
    - normal/data → RGTC/BC5 8 bpp
    - ui          → RGBA8 uncompressed 32 bpp
    - albedo alpha → BC3 8 bpp, tanpa alpha → BC1 4 bpp
    """
    if role in ("normal", "data"):
        bpp, label = 8, "RGTC/BC5 8bpp"
    elif role == "ui":
        bpp, label = 32, "RGBA8 uncompressed"
    elif info.has_alpha:
        bpp, label = 8, "BC3 8bpp"
    else:
        bpp, label = 4, "BC1 4bpp"
    total = int(info.width * info.height * bpp / 8 * 4 / 3)
    return total, label


# ---------------------------------------------------------------------------
# Path output & proses utama
# ---------------------------------------------------------------------------


def render_filename(pattern: str, src: str | Path, target: str,
                    role: str = "", info: Optional[ImageInfo] = None,
                    suffix: str = "") -> str:
    """Render nama file output dari pola rename.

    Token: {name} stem asli · {ext} ekstensi target (dengan titik) · {parent} nama folder sumber
           {role} role texture · {w}/{h} dimensi · {date} YYYYMMDD.
    Kalau pola tidak diakhiri ekstensi target, ekstensi otomatis ditambahkan.
    Suffix (dari setting Suffix nama) disisipkan sebelum ekstensi.
    """
    src = Path(src)
    ext = formats.target_ext(target)
    pat = (pattern or "{name}{ext}").strip() or "{name}{ext}"
    tokens = {
        "name": src.stem,
        "ext": ext,
        "parent": src.parent.name,
        "role": role or "auto",
        "w": str(info.width) if info is not None else "",
        "h": str(info.height) if info is not None else "",
        "date": date.today().strftime("%Y%m%d"),
    }
    name = pat
    for key, val in tokens.items():
        name = name.replace("{" + key + "}", val)
    name = re.sub(r'[<>:"/\\|?*]', "_", name).strip()
    if not name or name in (".", ".."):
        name = src.stem + ext
    if not name.lower().endswith(ext.lower()):
        name += ext
    suf = re.sub(r"[/\\]", "", suffix or "")
    if suf:
        base, dot_ext = os.path.splitext(name)
        name = base + suf + dot_ext
    return name


def _dest_path(src: Path, target: str, opts: CompressOptions,
               role: str = "", info: Optional[ImageInfo] = None) -> Path:
    ext = formats.target_ext(target)
    name = render_filename(opts.name_pattern, src, target, role, info, opts.suffix)
    if opts.output_mode == "overwrite":
        if ext == src.suffix.lower():
            return src
        return src.with_name(name)  # konversi format: file baru di sebelahnya
    if opts.output_mode == "default":
        return Path(settings.DEFAULT_OUTPUT_DIR) / name
    if opts.output_mode == "folder" and opts.output_dir:
        return Path(opts.output_dir).expanduser() / name
    base = src.parent if src.parent.name == "optimized" else src.parent / "optimized"
    return base / name


def output_path_for(src: str | Path, target: str, opts: CompressOptions,
                    role: str = "", info: Optional[ImageInfo] = None) -> Path:
    """Path output yang akan dipakai (tanpa menulis file) — buat cek duplikat di UI."""
    return _dest_path(Path(src), target, opts, role, info)


def process_image(src: str | Path, opts: CompressOptions,
                  cancel_event: Optional[threading.Event] = None) -> JobResult:
    src = Path(src)
    res = JobResult(src=str(src))
    try:
        res.before = src.stat().st_size
    except OSError as e:
        res.status, res.message = "error", f"file tidak bisa dibaca: {e}"
        return res

    if cancel_event is not None and cancel_event.is_set():
        res.status, res.message = "cancelled", "Dibatalkan"
        return res

    try:
        info = image_info(src)
    except EngineError as e:
        res.status, res.message = "error", str(e)
        return res

    role = formats.resolve_role(opts.role, src)
    target = formats.resolve_target(src.suffix.lower(), role, opts.target, opts.lossless)
    res.target = target

    blocked = formats.validate_target(role, info.has_alpha, target,
                                      toktx_available=ktx_available(), lossless=opts.lossless)
    if blocked:
        res.status, res.message = "skipped", blocked
        return res

    try:
        with tempfile.TemporaryDirectory(prefix="texshrink-") as td_s:
            td = Path(td_s)
            # auto-orient EXIF + konversi ICC non-sRGB ke sRGB sebelum metadata di-strip
            work = _normalize_source(src, td, opts.strip)
            if opts.max_dim and max(info.width, info.height) > opts.max_dim:
                resized = td / "resized.png"
                _run(["magick", str(work), "-auto-orient", "-resize",
                      f"{opts.max_dim}x{opts.max_dim}>", f"PNG32:{resized}"])
                work = resized

            out_ext = formats.target_ext(target)
            raw = td / f"out{out_ext}"

            # KTX2: toktx cuma terima PNG/JPG (dan beberapa format lain); amankan dulu
            ktx_src = work
            if target in ("ktx2_etc1s", "ktx2_uastc") and work.suffix.lower() not in (".png", ".jpg", ".jpeg"):
                ktx_src = td / "ktx_in.png"
                _run(["magick", str(work), "-auto-orient", f"PNG32:{ktx_src}"])

            if target == "png_lossless":
                encode_png_lossless(work, raw, strip=opts.strip)
            elif target == "png_palette":
                encode_png_palette(work, raw, opts.quality, strip=opts.strip)
            elif target == "jpg":
                encode_jpg(work, raw, opts.quality, strip=opts.strip, lossless=opts.lossless)
            elif target == "webp":
                encode_webp(work, raw, opts.quality, strip=opts.strip, lossless=opts.lossless)
            elif target == "ktx2_etc1s":
                encode_ktx2(ktx_src, raw, "etc1s", opts.quality, role)
            elif target == "ktx2_uastc":
                encode_ktx2(ktx_src, raw, "uastc", opts.quality, role)
            else:
                raise EngineError(f"target tidak dikenal: {target}")

            if cancel_event is not None and cancel_event.is_set():
                res.status, res.message = "cancelled", "Dibatalkan"
                return res

            after = raw.stat().st_size
            res.after = after

            same_ext = out_ext == src.suffix.lower()
            if same_ext and after >= res.before:
                res.status = "skipped"
                res.message = "hasil tidak lebih kecil dari asli"
                return res

            if opts.dry_run:
                res.status = "ok"
                res.out = None
                res.message = "dry-run"
                return res

            dest = _dest_path(src, target, opts, role, info)
            dest.parent.mkdir(parents=True, exist_ok=True)
            res.out = str(dest)

            if dest.resolve() == src.resolve() and opts.backup and opts.output_mode == "overwrite":
                bak = src.with_name(src.name + ".orig")
                if not bak.exists():
                    shutil.copy2(src, bak)

            tmp_dest = dest.with_name(dest.name + ".texshrink.tmp")
            shutil.copyfile(raw, tmp_dest)
            os.replace(tmp_dest, dest)

            res.status = "ok"
            return res
    except EngineError as e:
        res.status, res.message = "error", str(e)
    except OSError as e:
        res.status, res.message = "error", f"IO error: {e}"
    return res


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------


def pdf_page_count(pdf: str | Path) -> int:
    if not have("pdfinfo"):
        raise EngineError("pdfinfo tidak terpasang")
    p = _run(["pdfinfo", str(pdf)])
    m = re.search(r"^Pages:\s+(\d+)", p.stdout, re.M)
    if not m:
        raise EngineError("tidak bisa membaca jumlah halaman PDF")
    return int(m.group(1))


def parse_page_spec(spec: str, total: int) -> list[int]:
    spec = (spec or "").strip()
    if not spec:
        return list(range(1, total + 1))
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            if "-" in part:
                a_s, b_s = part.split("-", 1)
                a, b = int(a_s), int(b_s)
            else:
                a = b = int(part)
        except ValueError as e:
            raise EngineError(f"format halaman tidak valid: '{part}'") from e
        if a < 1 or b > total or a > b:
            raise EngineError(f"halaman {part} di luar rentang 1–{total}")
        pages.extend(range(a, b + 1))
    seen: set[int] = set()
    out: list[int] = []
    for p in pages:
        if p not in seen:
            seen.add(p)
            out.append(p)
    if not out:
        raise EngineError("tidak ada halaman yang dipilih")
    return out


def _page_num(path: Path) -> int:
    m = re.search(r"-(\d+)\.jpg$", path.name)
    return int(m.group(1)) if m else 0


def shrink_jpeg_to_kb(path: str | Path, max_kb: int, quality: int = 85) -> None:
    """Kecilkan JPG in-place sampai <= max_kb (KKB biner)."""
    path = Path(path)
    limit = int(max_kb) * 1024
    if max_kb <= 0 or path.stat().st_size <= limit:
        return
    with Image.open(path) as im:
        w0, _h0 = im.size
    tmp = path.with_name(path.stem + ".kb.jpg")
    try:
        # 1) andalkan jpeg:extent (ImageMagick nurunin quality otomatis)
        try:
            _run(["magick", str(path), "-strip", "-quality", str(quality),
                  "-define", f"jpeg:extent={max(50, int(max_kb) - 5)}kb", str(tmp)])
            if tmp.exists() and 0 < tmp.stat().st_size <= limit:
                os.replace(tmp, path)
                return
        except EngineError:
            pass
        # 2) resize bertahap sampai masuk target
        w = w0
        while w > 400:
            w = max(400, int(w * 0.85))
            try:
                _run(["magick", str(path), "-resize", f"{w}x{w}>", "-strip",
                      "-quality", str(max(55, quality - 10)),
                      "-define", f"jpeg:extent={max(50, int(max_kb) - 5)}kb", str(tmp)])
                if tmp.exists() and 0 < tmp.stat().st_size <= limit:
                    os.replace(tmp, path)
                    return
            except EngineError:
                continue
        # 3) upaya terakhir: kualitas rendah
        _run(["magick", str(path), "-resize", f"{w}x{w}>", "-strip",
              "-quality", "40", str(tmp)])
        if tmp.exists() and tmp.stat().st_size > 0:
            os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def pdf_to_jpg(pdf: str | Path, opts: PdfRenderOptions) -> PdfRenderResult:
    pdf = Path(pdf)
    res = PdfRenderResult(pdf=str(pdf))
    try:
        total = pdf_page_count(pdf)
        pages = parse_page_spec(opts.pages, total)
        with tempfile.TemporaryDirectory(prefix="texshrink-pdf-") as td_s:
            td = Path(td_s)
            produced: dict[int, Path] = {}
            if not (opts.pages or "").strip():
                _run(["pdftoppm", "-jpeg", "-jpegopt", f"quality={opts.quality}",
                      "-r", str(opts.dpi), str(pdf), str(td / "page")], timeout=1800)
                files = sorted(td.glob("page-*.jpg"), key=_page_num)
                for i, f in enumerate(files, start=1):
                    produced[i] = f
            else:
                for p in pages:
                    pref = td / f"p{p}"
                    _run(["pdftoppm", "-f", str(p), "-l", str(p), "-jpeg",
                          "-jpegopt", f"quality={opts.quality}", "-r", str(opts.dpi),
                          str(pdf), str(pref)], timeout=1800)
                    made = sorted(td.glob(f"p{p}-*.jpg"))
                    if not made:
                        raise EngineError(f"halaman {p} gagal di-render")
                    produced[p] = made[0]

            if opts.max_kb > 0:
                for f in produced.values():
                    shrink_jpeg_to_kb(f, opts.max_kb, quality=opts.quality)

            if opts.out_dir:
                out_dir = Path(opts.out_dir).expanduser()
            else:
                base = pdf.parent if pdf.parent.name == "optimized" else pdf.parent / "optimized"
                out_dir = base / pdf.stem
            out_dir.mkdir(parents=True, exist_ok=True)
            width = max(2, len(str(total)))
            out_files: list[Path] = []
            for p in pages:
                f = produced.get(p)
                if not f:
                    continue
                dest = out_dir / f"page-{p:0{width}d}.jpg"
                shutil.copyfile(f, dest)
                out_files.append(dest)

            res.out_dir = str(out_dir)
            res.files = [str(x) for x in out_files]
            res.total_bytes = sum(x.stat().st_size for x in out_files)
            res.ok = bool(out_files)
            if not res.ok:
                res.message = "tidak ada halaman yang ter-render"
    except EngineError as e:
        res.message = str(e)
        res.ok = False
    except Exception as e:  # biar worker tidak mati diam-diam
        res.message = f"{type(e).__name__}: {e}"
        res.ok = False
    return res


def images_to_pdf(images: Sequence[str | Path], out_pdf: str | Path,
                  quality: int = 85) -> int:
    """Gabungkan gambar jadi satu PDF (via PIL). Return ukuran file (byte)."""
    if not images:
        raise EngineError("tidak ada gambar")
    q = max(1, min(100, int(quality)))
    pages: list[Image.Image] = []
    try:
        for p in images:
            try:
                with Image.open(p) as im:
                    im = ImageOps.exif_transpose(im)
                    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                        rgba = im.convert("RGBA")
                        bg = Image.new("RGB", rgba.size, (255, 255, 255))
                        bg.paste(rgba, mask=rgba.getchannel("A"))
                        page = bg
                    else:
                        page = im.convert("RGB")
                    pages.append(page.copy())
            except Exception as e:
                raise EngineError(f"gagal baca {Path(p).name}: {e}") from e
        out = Path(out_pdf)
        out.parent.mkdir(parents=True, exist_ok=True)
        pages[0].save(str(out), "PDF", save_all=True, append_images=pages[1:],
                      quality=q, resolution=150.0)
        return out.stat().st_size
    finally:
        for pg in pages:
            try:
                pg.close()
            except Exception:
                pass
