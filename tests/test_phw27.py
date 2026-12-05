# harvestwright: ap-pyvips https://github.com/libvips/pyvips tier - 2026-12-04
# Written fresh from the harvest notes (technique-harvest/ai-docs/sources/repo/ap-pyvips.md); no code copied.
"""Proof bars for phw 0.30.0: `resize` decodes a JPEG with Pillow's draft (shrink-on-load) when the output
is at most half the source on both axes.

Fixture: a generated 6000x4000 JPEG (smooth gradients plus mid-frequency texture), resized to 600 px wide.
- Same picture: PSNR of the draft output against the --no-draft output is above 40 dB, exact size kept.
- Less memory: traced peak of load() with the draft hint is at least 5x lower than without.
- --no-draft really decodes at full size (no draft note); PNG inputs are untouched by the hint.
- An output larger than half the source does not draft.
"""
import io
import json
import sys
import tempfile
import tracemalloc
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import phw  # noqa: E402,F401  (registers every op)
from phw import core  # noqa: E402


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        core.cli(["--json"] + argv)
    return json.loads(out.getvalue())


def px(path):
    return np.asarray(Image.open(path).convert("RGB"), np.float64) / 255


def psnr(a, b):
    mse = float(np.mean((a - b) ** 2))
    return 99.0 if mse == 0 else 10 * np.log10(1.0 / mse)


def scene(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = 0.5 + 0.4 * np.sin(x / 97.0) * np.cos(y / 131.0)
    g = 0.5 + 0.3 * np.sin((x + y) / 211.0)
    b = 0.5 + 0.2 * np.cos(x / 53.0 + y / 71.0)
    return (np.clip(np.stack([r, g, b], -1), 0, 1) * 255).astype(np.uint8)


class DraftTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.jpg = d / "big.jpg"
        Image.fromarray(scene(6000, 4000)).save(cls.jpg, quality=90)
        cls.png = d / "small.png"
        Image.fromarray(scene(1200, 800)).save(cls.png)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_psnr_and_size(self):
        d = Path(self.tmp.name)
        a = run(["resize", str(self.jpg), "--width", "600", "-o", str(d / "draft.png")])
        b = run(["resize", str(self.jpg), "--width", "600", "--no-draft", "-o", str(d / "full.png")])
        self.assertTrue(any("draft decode" in n for n in a["notes"]), a["notes"])
        self.assertFalse(any("draft decode" in n for n in b["notes"]))
        A, B = px(a["output"]), px(b["output"])
        self.assertEqual(A.shape, (400, 600, 3))
        self.assertEqual(A.shape, B.shape)
        self.assertGreater(psnr(A, B), 40.0)

    def test_memory_drop(self):
        def peak(draft):
            tracemalloc.start()
            core.load(self.jpg, None, draft)
            p = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            return p
        full, small = peak(None), peak((600, 400))
        self.assertGreater(full, 5 * small, (full, small))

    def test_png_unchanged(self):
        a = core.load(self.png, None, (100, 66))
        b = core.load(self.png)
        self.assertEqual(a.px.shape, b.px.shape)
        self.assertTrue(np.array_equal(a.px, b.px))
        self.assertIsNone(core.draft_size(self.png, width=100))

    def test_no_draft_above_half(self):
        img = core.load(self.jpg, None, (3500, 2333))
        self.assertEqual(img.px.shape[:2], (4000, 6000))


if __name__ == "__main__":
    unittest.main()
