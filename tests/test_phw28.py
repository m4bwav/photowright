"""Proof bars for phw 0.31.0: `pixelart` finds pixel art (upscaled by whole or fractional factors, or 1x,
still or animated) and leaves photos, smooth upscales and screentone alone; --move-to --apply moves the
hits with a manifest and --undo puts them back.

Calibrated on a 600-file sample of a real wallpaper folder: true hits scored 0.82-1.0, the best false
positive (manga screentone) 0.66, hence the 0.75 default.
"""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import phw  # noqa: E402,F401
from phw import core, pixelart  # noqa: E402

RNG = np.random.default_rng(7)


def sprite(w=96, h=64, n=12):
    pal = RNG.integers(0, 256, (n, 3), dtype=np.uint8)
    idx = np.zeros((h, w), int)
    for _ in range(40):                                   # blobs of flat colour, like a scene
        x, y = RNG.integers(0, w), RNG.integers(0, h)
        idx[max(0, y - 6):y + 6, max(0, x - 9):x + 9] = RNG.integers(0, n)
    return pal[idx]


def nearest(a, s):
    h, w = a.shape[:2]
    ys = np.minimum((np.arange(int(h * s)) / s).astype(int), h - 1)
    xs = np.minimum((np.arange(int(w * s)) / s).astype(int), w - 1)
    return a[np.ix_(ys, xs)]


def photo(w=900, h=600):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.stack([x / w, y / h, (x + y) / (w + h)], -1) * 200
    base += 30 * np.sin(x / 37)[..., None] * np.cos(y / 23)[..., None]
    return np.clip(base + RNG.normal(0, 6, base.shape), 0, 255).astype(np.uint8)


def screentone(w=900, h=600, per=3.7):
    """Printed-manga halftone: round dots on a 45-degree grid with soft (scanned) edges."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (x + y) / 1.4142, (x - y) / 1.4142
    t = np.cos(2 * np.pi * u / per) * np.cos(2 * np.pi * v / per)
    a = np.clip(145 + 110 * t, 0, 255).astype(np.uint8)
    a[200:400, 300:600] = 255
    return np.repeat(a[..., None], 3, 2)


def score(a):
    return pixelart.score_array(a, (a.shape[1], a.shape[0]))["score"]


class PixelArt(unittest.TestCase):
    def test_integer_upscales_hit(self):
        for k in (2, 3, 4, 8):
            self.assertGreaterEqual(score(nearest(sprite(), k)), 0.75, k)

    def test_fractional_upscale_hits(self):
        self.assertGreaterEqual(score(nearest(sprite(160, 120), 2.5)), 0.75)

    def test_native_small_hits(self):
        self.assertGreaterEqual(score(sprite(320, 200)), 0.75)

    def test_photo_misses(self):
        self.assertLess(score(photo()), 0.5)

    def test_smooth_upscale_misses(self):
        a = np.asarray(Image.fromarray(sprite()).resize((384, 256), Image.BICUBIC))
        a = np.clip(a.astype(int) + RNG.normal(0, 4, a.shape), 0, 255).astype(np.uint8)
        self.assertLess(score(a), 0.75)

    def test_screentone_misses(self):
        self.assertLess(score(screentone()), 0.75)

    def test_animated_gif_and_move_undo(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "sub").mkdir()
            frames = [Image.fromarray(nearest(sprite(), 3)) for _ in range(3)]
            frames[0].save(td / "sub" / "anim.gif", save_all=True, append_images=frames[1:], duration=80)
            Image.fromarray(photo()).save(td / "photo.jpg", quality=90)
            dest = td / "pixel art"
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                core.cli(["pixelart", str(td), "--move-to", str(dest), "--apply", "--json"])
            res = json.loads(out.getvalue())
            self.assertEqual(res["summary"]["hits"], 1)
            self.assertEqual(res["hits"][0]["frames"], 3)
            self.assertTrue((dest / "sub" / "anim.gif").exists())
            self.assertTrue((td / "photo.jpg").exists())
            with redirect_stdout(io.StringIO()):
                core.cli(["pixelart", "--undo", str(dest / "pixelart-moves.json"), str(td)])
            self.assertTrue((td / "sub" / "anim.gif").exists())


if __name__ == "__main__":
    unittest.main()
