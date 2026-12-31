"""Test engine TexShrink (stdlib unittest, tanpa Qt)."""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, PngImagePlugin

APP_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_DIR))

import engine  # noqa: E402
import formats  # noqa: E402


def make_gradient_png(path: Path, w: int = 256, h: int = 256,
                      alpha: bool = False, transparent_corner: bool = False,
                      metadata: bool = False) -> Path:
    y, x = np.mgrid[0:h, 0:w]
    r = (x * 255 // max(1, w - 1)).astype("uint8")
    g = (y * 255 // max(1, h - 1)).astype("uint8")
    b = ((x + y) * 255 // max(1, w + h - 2)).astype("uint8")
    if alpha:
        a = np.full((h, w), 255, dtype="uint8")
        if transparent_corner:
            a[: h // 4, : w // 4] = 0
            a[h // 4: h // 2, : w // 4] = 128
        arr = np.dstack([r, g, b, a])
        im = Image.fromarray(arr, "RGBA")
    else:
        im = Image.fromarray(np.dstack([r, g, b]), "RGB")
    if metadata:
        info = PngImagePlugin.PngInfo()
        info.add_text("Comment", "x" * 4000)
        info.add_text("Software", "TexShrink-Test")
        im.save(path, pnginfo=info)
    else:
        im.save(path)
    return path


def make_noisy_png(path: Path, w: int = 256, h: int = 256,
                   alpha: bool = True) -> Path:
    """Noise RGB (banyak warna unik) supaya pngquant dijamin lebih kecil dari PNG asli."""
    rng = np.random.default_rng(42)
    rgb = rng.integers(0, 256, size=(h, w, 3), dtype="uint8")
    if alpha:
        a = np.full((h, w), 255, dtype="uint8")
        a[: h // 4, : w // 4] = 0
        a[h // 4: h // 2, : w // 4] = 128
        Image.fromarray(np.dstack([rgb, a]), "RGBA").save(path)
    else:
        Image.fromarray(rgb, "RGB").save(path)
    return path


class BaseCase(unittest.TestCase):
    def setUp(self) -> None:
        self.td = Path(tempfile.mkdtemp(prefix="texshrink-test-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.td, ignore_errors=True)


class TestFormats(unittest.TestCase):
    def test_detect_role(self):
        for name in ("rock_normal.png", "wall_n.png", "metal_nrm.png",
                     "brick_bump.png", "tree_NormalMap.png", "floor-n.png"):
            self.assertEqual(formats.detect_role(name), "normal", name)
        for name in ("rock_albedo.png", "ui_button.png", "n.png", "normal.png"):
            # "normal.png" → token 'normal' → normal (dianggap normal map) kecuali n.png
            pass
        self.assertEqual(formats.detect_role("rock_albedo.png"), "albedo")
        self.assertEqual(formats.detect_role("ui_button.png"), "albedo")
        self.assertEqual(formats.detect_role("n.png"), "albedo")

    def test_resolve_target(self):
        self.assertEqual(formats.resolve_target(".png", "albedo", "auto", False), "png_palette")
        self.assertEqual(formats.resolve_target(".png", "albedo", "auto", True), "png_lossless")
        self.assertEqual(formats.resolve_target(".png", "normal", "auto", False), "png_lossless")
        self.assertEqual(formats.resolve_target(".jpg", "albedo", "auto", False), "jpg")
        self.assertEqual(formats.resolve_target(".webp", "albedo", "auto", False), "webp")
        self.assertEqual(formats.resolve_target(".tga", "albedo", "auto", False), "png_lossless")
        self.assertEqual(formats.resolve_target(".png", "albedo", "webp", False), "webp")
        self.assertEqual(formats.resolve_target(".png", "data", "auto", False), "png_lossless")
        self.assertEqual(formats.resolve_target(".jpg", "data", "auto", False), "png_lossless")

    def test_detect_role_data(self):
        for name in ("rock_orm.png", "wall_ao.png", "metal_roughness.png",
                     "floor_height.png", "prop_mask.png", "tex_metallic.png",
                     "door_displacement.png", "wood_smoothness.png"):
            self.assertEqual(formats.detect_role(name), "data", name)
        self.assertEqual(formats.detect_role("metal_plate_albedo.png"), "albedo")
        self.assertEqual(formats.detect_role("rock_normal.png"), "normal")

    def test_dimension_warning(self):
        self.assertIsNotNone(formats.dimension_warning(130, 128, "ktx2_uastc"))
        self.assertIsNone(formats.dimension_warning(256, 256, "png_lossless"))
        self.assertIsNone(formats.dimension_warning(512, 128, "png_palette"))
        self.assertIsNotNone(formats.dimension_warning(300, 200, "png_palette"))  # %4 ok (300%4=0,200%4=0) -> NPOT

    def test_validate_target(self):
        self.assertIsNotNone(formats.validate_target("normal", False, "jpg", True))
        self.assertIsNotNone(formats.validate_target("normal", False, "png_palette", True))
        self.assertIsNotNone(formats.validate_target("normal", False, "ktx2_etc1s", True))
        self.assertIsNone(formats.validate_target("normal", False, "png_lossless", True))
        self.assertIsNone(formats.validate_target("normal", False, "ktx2_uastc", True))
        self.assertIsNotNone(formats.validate_target("albedo", True, "jpg", True))
        self.assertIsNone(formats.validate_target("albedo", False, "jpg", True))
        self.assertIsNotNone(formats.validate_target("albedo", False, "ktx2_uastc", False))
        self.assertIsNotNone(formats.validate_target("data", False, "jpg", True))
        self.assertIsNotNone(formats.validate_target("data", False, "png_palette", True))
        self.assertIsNotNone(formats.validate_target("data", False, "ktx2_etc1s", True))
        self.assertIsNotNone(formats.validate_target("data", False, "webp", True, False))
        self.assertIsNone(formats.validate_target("data", False, "webp", True, True))
        self.assertIsNone(formats.validate_target("data", False, "png_lossless", True))
        self.assertIsNone(formats.validate_target("data", False, "ktx2_uastc", True))
        self.assertIsNotNone(formats.validate_target("normal", False, "webp", True, False))
        self.assertIsNone(formats.validate_target("normal", False, "webp", True, True))


class TestCompress(BaseCase):
    def test_image_info_alpha(self):
        p = make_gradient_png(self.td / "alpha.png", alpha=True, transparent_corner=True)
        info = engine.image_info(p)
        self.assertTrue(info.has_alpha)
        self.assertEqual((info.width, info.height), (256, 256))
        p2 = make_gradient_png(self.td / "opaque_rgba.png", alpha=True, transparent_corner=False)
        self.assertFalse(engine.image_info(p2).has_alpha)
        p3 = make_gradient_png(self.td / "rgb.png", alpha=False)
        self.assertFalse(engine.image_info(p3).has_alpha)

    def test_collect_images_skip_dirs(self):
        (self.td / ".godot").mkdir()
        (self.td / "optimized").mkdir()
        (self.td / "sub" / "deep").mkdir(parents=True)
        make_gradient_png(self.td / "a.png")
        make_gradient_png(self.td / ".godot" / "ignored.png")
        make_gradient_png(self.td / "optimized" / "ignored.png")
        make_gradient_png(self.td / "sub" / "deep" / "b.png")
        (self.td / "notes.txt").write_text("x")
        files = engine.collect_images([str(self.td)])
        names = sorted(Path(f).name for f in files)
        self.assertEqual(names, ["a.png", "b.png"])

    def test_png_lossless_strip_and_smaller(self):
        src = make_gradient_png(self.td / "meta.png", metadata=True)
        before = src.stat().st_size
        res = engine.process_image(src, engine.CompressOptions(target="png_lossless"))
        self.assertEqual(res.status, "ok", res.message)
        self.assertLess(res.after, before)
        out = Path(res.out)
        self.assertEqual(out.parent.name, "optimized")
        self.assertTrue(out.exists())
        with Image.open(out) as im:
            self.assertEqual(im.size, (256, 256))
        self.assertEqual(src.stat().st_size, before)  # sumber tidak berubah

    def test_png_palette_alpha_preserved(self):
        src = make_noisy_png(self.td / "sprite.png", alpha=True)
        before = src.stat().st_size
        res = engine.process_image(src, engine.CompressOptions(target="png_palette", quality=85))
        self.assertEqual(res.status, "ok", res.message)
        self.assertLess(res.after, before)
        with Image.open(res.out) as im:
            self.assertEqual(im.size, (256, 256))
            rgba = im.convert("RGBA")
            self.assertEqual(rgba.getchannel("A").getextrema()[0], 0)
            self.assertEqual(rgba.getchannel("A").getextrema()[1], 255)

    def test_skip_when_not_smaller(self):
        src = make_gradient_png(self.td / "tiny.png", w=32, h=32)
        opts = engine.CompressOptions(target="png_lossless")
        res1 = engine.process_image(src, opts)
        self.assertEqual(res1.status, "ok", res1.message)
        res2 = engine.process_image(res1.out, opts)
        self.assertEqual(res2.status, "skipped", res2.message)

    def test_normal_map_rules(self):
        src = make_gradient_png(self.td / "rock_normal.png")
        for bad in ("jpg", "png_palette", "ktx2_etc1s"):
            res = engine.process_image(src, engine.CompressOptions(target=bad))
            self.assertEqual(res.status, "skipped", bad)
            self.assertIn("Normal map", res.message)
        res = engine.process_image(src, engine.CompressOptions(target="auto"))
        self.assertEqual(res.status, "ok", res.message)
        self.assertEqual(res.target, "png_lossless")
        self.assertTrue(res.out.endswith(".png"))

    def test_alpha_to_jpg_blocked(self):
        src = make_gradient_png(self.td / "sprite_alpha.png", alpha=True, transparent_corner=True)
        res = engine.process_image(src, engine.CompressOptions(target="jpg"))
        self.assertEqual(res.status, "skipped")
        self.assertIn("alpha", res.message)
        # opaque RGBA boleh dikonversi ke JPG
        src2 = make_gradient_png(self.td / "opaque.png", alpha=True, transparent_corner=False)
        res2 = engine.process_image(src2, engine.CompressOptions(target="jpg", quality=80))
        self.assertEqual(res2.status, "ok", res2.message)
        self.assertTrue(res2.out.endswith(".jpg"))
        with Image.open(res2.out) as im:
            self.assertEqual(im.format, "JPEG")

    def test_convert_to_webp(self):
        src = make_gradient_png(self.td / "albedo.png", alpha=True, transparent_corner=True)
        before = src.stat().st_size
        res = engine.process_image(src, engine.CompressOptions(target="webp", quality=80))
        self.assertEqual(res.status, "ok", res.message)
        out = Path(res.out)
        self.assertEqual(out.suffix, ".webp")
        self.assertTrue(out.read_bytes()[:4] == b"RIFF")
        self.assertLess(res.after, before)
        with Image.open(out) as im:
            self.assertEqual(im.format, "WEBP")
            self.assertEqual(im.size, (256, 256))

    def test_jpg_lossless_preset(self):
        src = self.td / "photo.jpg"
        with Image.open(make_noisy_png(self.td / "tmp.png", alpha=False)) as im:
            im.convert("RGB").save(src, quality=95)
        res = engine.process_image(
            src, engine.CompressOptions(target="jpg", lossless=True, quality=100))
        # jpegoptim lossless mungkin tidak selalu lebih kecil → status ok/skipped dua-duanya valid
        self.assertIn(res.status, ("ok", "skipped"), res.message)

    def test_resize_maxdim(self):
        src = make_gradient_png(self.td / "big.png", w=512, h=256)
        res = engine.process_image(
            src, engine.CompressOptions(target="png_lossless", max_dim=128))
        self.assertEqual(res.status, "ok", res.message)
        with Image.open(res.out) as im:
            self.assertEqual(im.size, (128, 64))

    def test_overwrite_with_backup(self):
        src = make_noisy_png(self.td / "tex.png", alpha=False)
        orig_bytes = src.read_bytes()
        res = engine.process_image(
            src, engine.CompressOptions(target="png_palette", quality=80,
                                        output_mode="overwrite", backup=True))
        self.assertEqual(res.status, "ok", res.message)
        self.assertEqual(res.out, str(src))
        self.assertLess(src.stat().st_size, len(orig_bytes))
        bak = src.with_name(src.name + ".orig")
        self.assertTrue(bak.exists())
        self.assertEqual(bak.read_bytes(), orig_bytes)

    def test_suffix_and_custom_folder(self):
        src = make_gradient_png(self.td / "a.png", metadata=True)
        outdir = self.td / "out"
        res = engine.process_image(
            src, engine.CompressOptions(target="png_lossless", output_mode="folder",
                                        output_dir=str(outdir), suffix="_opt"))
        self.assertEqual(res.status, "ok", res.message)
        self.assertEqual(Path(res.out).name, "a_opt.png")
        self.assertEqual(Path(res.out).parent, outdir)


    def test_data_role_rules(self):
        src = make_noisy_png(self.td / "rock_orm.png", alpha=False)
        res = engine.process_image(src, engine.CompressOptions(target="auto"))
        self.assertEqual(res.status, "ok", res.message)
        self.assertEqual(res.target, "png_lossless")
        for bad in ("jpg", "png_palette"):
            r = engine.process_image(src, engine.CompressOptions(target=bad))
            self.assertEqual(r.status, "skipped", bad)
            self.assertIn("Data map", r.message)
        r = engine.process_image(src, engine.CompressOptions(target="webp", quality=80))
        self.assertEqual(r.status, "skipped")
        r = engine.process_image(src, engine.CompressOptions(target="webp", lossless=True))
        self.assertEqual(r.status, "ok", r.message)

    def test_webp_lossless_exact_keeps_hidden_rgb(self):
        rng = np.random.default_rng(11)
        rgba = np.zeros((64, 64, 4), dtype="uint8")
        rgba[..., :3] = rng.integers(0, 256, size=(64, 64, 3), dtype="uint8")
        rgba[..., 3] = 0  # transparan penuh, RGB berisi data (channel packing)
        rgba[10:20, 10:20, 3] = 255
        src = self.td / "packed.png"
        Image.fromarray(rgba, "RGBA").save(src)
        res = engine.process_image(src, engine.CompressOptions(target="webp", lossless=True))
        self.assertEqual(res.status, "ok", res.message)
        with Image.open(res.out) as im:
            out = np.array(im.convert("RGBA"))
        mask = rgba[..., 3] == 0
        self.assertTrue(np.array_equal(out[..., :3][mask], rgba[..., :3][mask]))

    def test_exif_orientation_applied_to_webp(self):
        src = self.td / "foto.jpg"
        im = Image.new("RGB", (64, 32), (200, 60, 30))
        exif = Image.Exif()
        exif[0x0112] = 6  # rotate 90° CW
        im.save(src, quality=90, exif=exif)
        res = engine.process_image(src, engine.CompressOptions(target="webp", quality=80))
        self.assertEqual(res.status, "ok", res.message)
        with Image.open(res.out) as out:
            self.assertEqual(out.size, (32, 64))

    def test_dry_run_no_files(self):
        src = make_noisy_png(self.td / "a.png", alpha=False)
        res = engine.process_image(src, engine.CompressOptions(target="png_palette", dry_run=True))
        self.assertEqual(res.status, "ok", res.message)
        self.assertIsNone(res.out)
        self.assertGreater(res.after, 0)
        self.assertFalse((self.td / "optimized").exists())

    def test_overwrite_conversion_keeps_original(self):
        src = make_noisy_png(self.td / "a.png", alpha=False)
        orig = src.read_bytes()
        res = engine.process_image(src, engine.CompressOptions(target="webp", quality=80,
                                                               output_mode="overwrite", backup=True))
        self.assertEqual(res.status, "ok", res.message)
        self.assertTrue(src.exists())
        self.assertEqual(src.read_bytes(), orig)
        self.assertEqual(Path(res.out).name, "a.webp")

    def test_default_output_mode_uses_default_folder(self):
        import settings
        patched = self.td / "pictures_optimaize"
        old = settings.DEFAULT_OUTPUT_DIR
        settings.DEFAULT_OUTPUT_DIR = patched
        try:
            src = make_noisy_png(self.td / "a.png", alpha=False)
            res = engine.process_image(src, engine.CompressOptions(
                target="png_palette", output_mode="default"))
            self.assertEqual(res.status, "ok", res.message)
            self.assertEqual(Path(res.out).parent, patched)
            self.assertTrue(Path(res.out).exists())
        finally:
            settings.DEFAULT_OUTPUT_DIR = old

    def test_settings_roundtrip(self):
        import settings
        old_dir, old_file = settings.CONFIG_DIR, settings.CONFIG_FILE
        settings.CONFIG_DIR = self.td / "cfg"
        settings.CONFIG_FILE = settings.CONFIG_DIR / "settings.json"
        try:
            self.assertEqual(settings.load_settings(), {})
            data = {"preset": "lossless", "quality": 100, "output_mode": "default",
                    "outdir": "/tmp/x", "nested": {"a": [1, 2]}}
            settings.save_settings(data)
            self.assertEqual(settings.load_settings(), data)
            settings.CONFIG_FILE.write_text("{rusak", encoding="utf-8")
            self.assertEqual(settings.load_settings(), {})
        finally:
            settings.CONFIG_DIR, settings.CONFIG_FILE = old_dir, old_file

    def test_estimate_vram(self):
        info = engine.ImageInfo(512, 512, False)
        total, label = engine.estimate_vram(info, "albedo")
        self.assertEqual(label, "BC1 4bpp")
        self.assertEqual(total, int(512 * 512 * 4 / 8 * 4 / 3))
        total2, label2 = engine.estimate_vram(info, "normal")
        self.assertEqual(label2, "RGTC/BC5 8bpp")
        self.assertEqual(total2, int(512 * 512 * 8 / 8 * 4 / 3))
        _, label3 = engine.estimate_vram(engine.ImageInfo(512, 512, True), "albedo")
        self.assertEqual(label3, "BC3 8bpp")
        _, label4 = engine.estimate_vram(info, "ui")
        self.assertIn("RGBA8", label4)


class TestCompare(BaseCase):
    def test_ssim_identical_and_lossy(self):
        import compare
        p = make_noisy_png(self.td / "a.png", w=128, h=128, alpha=False)
        with Image.open(p) as im:
            im.load()
            a = im.copy()
        self.assertAlmostEqual(compare.compute_ssim(a, a), 1.0, places=4)
        q = self.td / "a_low.jpg"
        a.save(q, quality=15)
        score = compare.compute_ssim(a, q)
        self.assertIsNotNone(score)
        self.assertLess(score, 0.98)
        self.assertGreater(score, 0.0)

    @unittest.skipUnless(engine.have("ktx"), "ktx CLI tidak terpasang")
    def test_load_image_ktx2(self):
        import compare
        src = make_gradient_png(self.td / "t.png", w=64, h=64)
        res = engine.process_image(src, engine.CompressOptions(target="ktx2_etc1s"))
        self.assertEqual(res.status, "ok", res.message)
        img = compare.load_image(res.out)
        self.assertIsNotNone(img)
        self.assertEqual(img.size, (64, 64))


class TestCli(BaseCase):
    def _run(self, *args):
        import subprocess
        return subprocess.run([sys.executable, str(APP_DIR / "cli.py"), *args],
                              capture_output=True, text=True, timeout=180)

    def test_cli_dry_run_real_and_json(self):
        import json
        d = self.td / "imgs"
        d.mkdir()
        make_noisy_png(d / "a.png", alpha=False)
        make_gradient_png(d / "rock_normal.png")
        r = self._run(str(d), "--preset", "balanced", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Total:", r.stdout)
        self.assertFalse((d / "optimized").exists())

        r2 = self._run(str(d), "--preset", "balanced", "--output-mode", "optimized")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertTrue((d / "optimized" / "a.png").exists())
        self.assertTrue((d / "optimized" / "rock_normal.png").exists())

        r3 = self._run(str(d), "--json", "--dry-run")
        self.assertEqual(r3.returncode, 0, r3.stderr)
        data = json.loads(r3.stdout)
        self.assertEqual(data["summary"]["files"], 2)

        renamed = self.td / "renamed"
        r4 = self._run(str(d), "--preset", "lossless", "--output-mode", "folder",
                       "--output-dir", str(renamed), "--name-pattern", "{name}_renamed")
        self.assertEqual(r4.returncode, 0, r4.stderr)
        self.assertTrue((renamed / "a_renamed.png").exists())
        self.assertTrue((renamed / "rock_normal_renamed.png").exists())


class TestRename(BaseCase):
    def test_render_filename_tokens(self):
        info = engine.ImageInfo(256, 128, False)
        src = Path("/tmp/tex/hero.png")
        self.assertEqual(engine.render_filename("{name}{ext}", src, "webp", "albedo", info), "hero.webp")
        self.assertEqual(engine.render_filename("{name}_{w}x{h}", src, "png_palette", "albedo", info),
                         "hero_256x128.png")
        self.assertEqual(
            engine.render_filename("{parent}-{name}-{role}{ext}", src, "ktx2_uastc", "normal", info),
            "tex-hero-normal.ktx2")
        self.assertEqual(engine.render_filename("{name}", src, "png_lossless", suffix="_opt"),
                         "hero_opt.png")
        self.assertEqual(engine.render_filename("{name}{ext}", src, "png_lossless", suffix="_opt"),
                         "hero_opt.png")
        self.assertEqual(engine.render_filename("a/b:c", src, "jpg"), "a_b_c.jpg")

    def test_process_with_name_pattern(self):
        d = self.td / "tex"
        d.mkdir()
        src = make_noisy_png(d / "hero.png", alpha=False)
        res = engine.process_image(src, engine.CompressOptions(
            target="webp", quality=80, name_pattern="{parent}_{name}_{w}{ext}"))
        self.assertEqual(res.status, "ok", res.message)
        self.assertEqual(Path(res.out).name, "tex_hero_256.webp")
        self.assertEqual(Path(res.out).parent.name, "optimized")

    def test_output_path_for_detects_collision(self):
        info = engine.ImageInfo(256, 256, False)
        opts = engine.CompressOptions(target="webp", name_pattern="same{ext}")
        p1 = engine.output_path_for("/a/x.png", "webp", opts, "albedo", info)
        p2 = engine.output_path_for("/a/y.png", "webp", opts, "albedo", info)
        self.assertEqual(p1, p2)


class TestI18n(unittest.TestCase):
    def tearDown(self):
        import i18n
        i18n.set_language("id")

    def test_tr_id_en_and_templates(self):
        import i18n
        i18n.set_language("id")
        self.assertEqual(i18n.tr("Siap"), "Siap")
        self.assertEqual(i18n.tr("Siap → {short}", short="WebP"), "Siap → WebP")
        i18n.set_language("en")
        self.assertEqual(i18n.tr("Siap"), "Ready")
        self.assertEqual(i18n.tr("Siap → {short}", short="WebP"), "Ready → WebP")
        self.assertEqual(i18n.tr("tidak ada di kamus"), "tidak ada di kamus")

    def test_formats_i18n_getters_and_guide(self):
        import i18n
        i18n.set_language("en")
        self.assertEqual(formats.t_badge("png_lossless"), "✅ Safe")
        self.assertIn("keep source format", formats.t_label("auto"))
        self.assertIn("Format marks", formats.guide_html())
        self.assertEqual(formats.role_label("normal"), "Normal Map")
        i18n.set_language("id")
        self.assertEqual(formats.t_badge("png_lossless"), "✅ Aman")
        self.assertIn("Mark format", formats.guide_html())


class TestPdf(BaseCase):
    def _make_pdf(self, name="doc.pdf", pages=2):
        imgs = []
        for i in range(pages):
            img = self.td / f"src{i}.jpg"
            arr = np.full((300, 400, 3), 30 * (i + 1), dtype="uint8")
            arr[:, :200, 0] = 200
            Image.fromarray(arr, "RGB").save(img, quality=90)
            imgs.append(img)
        pdf = self.td / name
        engine.images_to_pdf(imgs, pdf, quality=85)
        return pdf

    def test_images_to_pdf_and_page_count(self):
        pdf = self._make_pdf(pages=2)
        self.assertTrue(pdf.exists())
        self.assertEqual(engine.pdf_page_count(pdf), 2)

    def test_pdf_to_jpg_all_and_maxkb(self):
        pdf = self._make_pdf(name="novel.pdf", pages=2)
        res = engine.pdf_to_jpg(pdf, engine.PdfRenderOptions(dpi=100, quality=85, max_kb=40))
        self.assertTrue(res.ok, res.message)
        self.assertEqual(len(res.files), 2)
        names = sorted(Path(f).name for f in res.files)
        self.assertEqual(names, ["page-01.jpg", "page-02.jpg"])
        self.assertEqual(Path(res.files[0]).parent.name, "novel")
        self.assertEqual(Path(res.files[0]).parent.parent.name, "optimized")
        for f in res.files:
            self.assertLessEqual(Path(f).stat().st_size, 40 * 1024, f)

    def test_pdf_to_jpg_page_spec(self):
        pdf = self._make_pdf(name="partial.pdf", pages=3)
        res = engine.pdf_to_jpg(pdf, engine.PdfRenderOptions(dpi=72, quality=80, pages="2"))
        self.assertTrue(res.ok, res.message)
        self.assertEqual([Path(f).name for f in res.files], ["page-02.jpg"])

    def test_pdf_to_jpg_custom_out_dir(self):
        pdf = self._make_pdf(name="custom.pdf", pages=1)
        out_dir = self.td / "dest" / "custom_out"
        res = engine.pdf_to_jpg(pdf, engine.PdfRenderOptions(dpi=72, out_dir=str(out_dir)))
        self.assertTrue(res.ok, res.message)
        self.assertEqual(Path(res.files[0]).parent, out_dir)
        self.assertTrue(Path(res.files[0]).exists())

    def test_parse_page_spec_errors(self):
        self.assertEqual(engine.parse_page_spec("1-2,4", 5), [1, 2, 4])
        with self.assertRaises(engine.EngineError):
            engine.parse_page_spec("1-9", 5)
        with self.assertRaises(engine.EngineError):
            engine.parse_page_spec("abc", 5)


@unittest.skipUnless(engine.have("toktx"), "toktx tidak terpasang")
class TestKtx2(BaseCase):
    def test_linear_transfer_for_data_role(self):
        src = make_gradient_png(self.td / "rock_orm.png", w=128, h=128)
        res = engine.process_image(src, engine.CompressOptions(target="ktx2_uastc"))
        self.assertEqual(res.status, "ok", res.message)
        info = engine._run(["ktx", "info", res.out]).stdout
        self.assertIn("KHR_DF_TRANSFER_LINEAR", info)
        src2 = make_gradient_png(self.td / "rock_albedo.png", w=128, h=128)
        res2 = engine.process_image(src2, engine.CompressOptions(target="ktx2_uastc"))
        info2 = engine._run(["ktx", "info", res2.out]).stdout
        self.assertIn("KHR_DF_TRANSFER_SRGB", info2)

    def test_uses_ktx_create_when_available(self):
        if not engine.have("ktx"):
            self.skipTest("ktx CLI tidak ada")
        src = make_gradient_png(self.td / "col.png", w=128, h=128)
        res = engine.process_image(src, engine.CompressOptions(target="ktx2_etc1s"))
        self.assertEqual(res.status, "ok", res.message)
        info = engine._run(["ktx", "info", res.out]).stdout
        self.assertIn("ktx create", info)

    def test_etc1s_qlevel_mapping(self):
        self.assertEqual(engine._etc1s_qlevel(85), 128)
        self.assertEqual(engine._etc1s_qlevel(100), 255)
        self.assertLess(engine._etc1s_qlevel(65), 128)
        self.assertEqual(engine._uastc_quality(85), 2)
        self.assertEqual(engine._uastc_quality(100), 4)

    def test_etc1s_and_uastc(self):
        src = make_gradient_png(self.td / "albedo.png", w=128, h=128)
        magic = b"\xabKTX 20\xbb\r\n\x1a\n"
        res = engine.process_image(src, engine.CompressOptions(target="ktx2_etc1s", quality=85))
        self.assertEqual(res.status, "ok", res.message)
        out = Path(res.out)
        self.assertEqual(out.suffix, ".ktx2")
        self.assertEqual(out.read_bytes()[:12], magic)
        p = engine._run(["ktx", "info", str(out)])
        info = p.stdout
        self.assertIn("ETC1S", info)
        self.assertIn("levelCount: 8", info)  # 128 → mip 128..1

        res2 = engine.process_image(
            src, engine.CompressOptions(target="ktx2_uastc", quality=85, role="normal"))
        self.assertEqual(res2.status, "ok", res2.message)
        info2 = engine._run(["ktx", "info", res2.out]).stdout
        self.assertIn("UASTC", info2)
        self.assertIn("ZSTD", info2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
