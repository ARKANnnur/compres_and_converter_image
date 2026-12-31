"""compare.py — SSIM dan loader gambar (termasuk KTX2) untuk preview before/after.

SSIM dihitung tanpa numpy (pure Python + Pillow) supaya bundle aplikasi kecil.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Union

from PIL import Image

ImageLike = Union[str, Path, Image.Image]


def load_image_with_error(path: str | Path) -> tuple[Optional[Image.Image], str]:
    """Muat gambar jadi PIL.Image + pesan error yang jelas kalau gagal.

    Return (image, "") kalau sukses, atau (None, alasan) kalau gagal.
    Untuk .ktx2 pakai `ktx extract --level 0` (butuh KTX-Software CLI).
    """
    p = Path(path)
    if not p.exists():
        return None, f"File tidak ditemukan: {p}"
    try:
        if p.suffix.lower() == ".ktx2":
            ktx = shutil.which("ktx")
            if not ktx:
                return None, "ktx CLI tidak terpasang (butuh KTX-Software untuk preview .ktx2)."
            with tempfile.TemporaryDirectory(prefix="texshrink-preview-") as td:
                out = Path(td) / "level0.png"
                r = subprocess.run([ktx, "extract", "--level", "0", str(p), str(out)],
                                   capture_output=True, text=True, timeout=120)
                if r.returncode != 0 or not out.exists():
                    lines = [ln.strip() for ln in ((r.stderr or r.stdout or "").splitlines()) if ln.strip()]
                    detail = lines[-1] if lines else f"kode {r.returncode}"
                    return None, f"ktx extract gagal: {detail}"
                with Image.open(out) as im:
                    im.load()
                    return im.copy(), ""
        with Image.open(p) as im:
            im.load()
            return im.copy(), ""
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"


def load_image(path: str | Path) -> Optional[Image.Image]:
    """Muat gambar jadi PIL.Image (copy) atau None kalau gagal."""
    img, _err = load_image_with_error(path)
    return img


def _to_pil(img: ImageLike) -> Image.Image:
    if isinstance(img, Image.Image):
        return img
    with Image.open(img) as im:
        im.load()
        return im.copy()


def _gaussian_kernel(size: int = 11, sigma: float = 1.5) -> list[float]:
    half = size // 2
    k = [math.exp(-(i * i) / (2.0 * sigma * sigma)) for i in range(-half, half + 1)]
    total = sum(k)
    return [v / total for v in k]


def _sep_blur(rows: list[list[float]], k: list[float]) -> list[list[float]]:
    """Blur separable dengan edge clamp (kernel Gaussian 1D)."""
    h = len(rows)
    w = len(rows[0])
    pad = len(k) // 2
    tmp = [[0.0] * w for _ in range(h)]
    for y in range(h):
        row = rows[y]
        out = tmp[y]
        for x in range(w):
            acc = 0.0
            for j, kj in enumerate(k):
                xx = x + j - pad
                if xx < 0:
                    xx = 0
                elif xx >= w:
                    xx = w - 1
                acc += kj * row[xx]
            out[x] = acc
    res = [[0.0] * w for _ in range(h)]
    for y in range(h):
        out = res[y]
        for j, kj in enumerate(k):
            yy = y + j - pad
            if yy < 0:
                yy = 0
            elif yy >= h:
                yy = h - 1
            src = tmp[yy]
            for x in range(w):
                out[x] += kj * src[x]
    return res


def _gray_rows(img: Image.Image) -> list[list[float]]:
    w, h = img.size
    data = img.convert("L").tobytes()
    return [[float(data[y * w + x]) for x in range(w)] for y in range(h)]


def compute_ssim(a: ImageLike, b: ImageLike, max_side: int = 192) -> Optional[float]:
    """SSIM global (luminance, Gaussian 11×11 σ=1.5), pure Python.

    1.0 = identik. Gambar > max_side px diperkecil dulu (BOX) untuk kecepatan.
    Kalau dimensi beda (mis. setelah resize), `b` di-resize ke ukuran `a` dulu.
    Return None kalau gambar tidak bisa dibaca.
    """
    try:
        ia = _to_pil(a).convert("RGB")
        ib = _to_pil(b).convert("RGB")
        if ia.size != ib.size:
            ib = ib.resize(ia.size, Image.Resampling.BILINEAR)
        w, h = ia.size
        if max(w, h) > max_side:
            scale = max_side / max(w, h)
            nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
            ia = ia.resize((nw, nh), Image.Resampling.BOX)
            ib = ib.resize((nw, nh), Image.Resampling.BOX)
        ga = _gray_rows(ia)
        gb = _gray_rows(ib)
        hh = len(ga)
        ww = len(ga[0])
        if hh < 3 or ww < 3:
            # gambar super kecil: pakai MSE
            sq = 0.0
            for y in range(hh):
                for x in range(ww):
                    d = ga[y][x] - gb[y][x]
                    sq += d * d
            mse = sq / (hh * ww)
            return 1.0 if mse == 0 else float(max(0.0, 1.0 - mse / (255.0 ** 2)))
        k = _gaussian_kernel()
        c1 = (0.01 * 255) ** 2
        c2 = (0.03 * 255) ** 2
        aa = [[v * v for v in row] for row in ga]
        bb = [[v * v for v in row] for row in gb]
        ab = [[ga[y][x] * gb[y][x] for x in range(ww)] for y in range(hh)]
        mu_a = _sep_blur(ga, k)
        mu_b = _sep_blur(gb, k)
        ea = _sep_blur(aa, k)
        eb = _sep_blur(bb, k)
        eab = _sep_blur(ab, k)
        total = 0.0
        for y in range(hh):
            ma_row = mu_a[y]
            mb_row = mu_b[y]
            ea_row = ea[y]
            eb_row = eb[y]
            eab_row = eab[y]
            for x in range(ww):
                ma = ma_row[x]
                mb = mb_row[x]
                sa = ea_row[x] - ma * ma
                sb = eb_row[x] - mb * mb
                sab = eab_row[x] - ma * mb
                total += ((2 * ma * mb + c1) * (2 * sab + c2)) / (
                    (ma * ma + mb * mb + c1) * (sa + sb + c2))
        return float(total / (hh * ww))
    except Exception:
        return None
