"""Proof bars for `upscale --match-source` and `upscale --method file`.
harvestwright: 1yq3zyn-steppe2-ayvae https://www.reddit.com/r/StableDiffusion/comments/1yq3zyn/ tier - 2026-12-23

- A stand-in for a model (wrong contrast, a colour cast, invented fine texture) comes back at least 3 dB closer to the
  held-back original, and still holds more fine detail than Lanczos.
- The shrunk-back distance is reported with and without the flag; the flag never runs by itself.
- Alpha is the Lanczos alpha, a grey source stays grey, a recipe keeps the file by relative path and sha256.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import phw  # noqa: E402
from phw import comfy, transform as T  # noqa: E402


def run(*args):
    return phw.main(list(map(str, args)))[1]


def rgb(path):
    return np.asarray(Image.open(path).convert("RGB"), np.float32) / 255.0


def psnr(a, b):
    return float(10 * np.log10(1.0 / max(float(((a - b) ** 2).mean()), 1e-12)))


def scene(n=192):
    y, x = np.mgrid[:n, :n].astype(np.float32) / n
    c = np.stack([0.35 + 0.3 * x, 0.4 + 0.2 * y, 0.5 - 0.2 * x * y], 2)
    c += 0.12 * np.sin(38 * x + 9 * y)[..., None] + 0.05 * np.sin(150 * y)[..., None]
    c[40:90, 50:120] *= 0.6
    return np.clip(c, 0, 1)


def fake_model(small, w, h, seed=3):
    """What a generative upscaler gets wrong: contrast, a cast, texture that was never there."""
    big = T._resample(small, w, h, Image.LANCZOS)
    big = 0.5 + (big - 0.5) * 1.15 + np.array([0.03, 0.0, -0.03], np.float32)
    n = np.random.default_rng(seed).normal(0, 0.03, (h, w, 1)).astype(np.float32)
    return np.clip(big + n - T._resample(T._resample(n, w // 4, h // 4, Image.BOX), w, h, Image.BICUBIC), 0, 1)


class MatchSource(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.d = Path(self.t.name)
        self.truth = scene()
        self.small = T._resample(self.truth, 96, 96, Image.LANCZOS)
        self.src = self.save(self.small, "s.png")
        self.big = self.save(fake_model(self.small, 192, 192), "big.png")

    def save(self, a, name, mode=None):
        im = Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8))
        (im.convert(mode) if mode else im).save(self.d / name)
        return self.d / name

    def up(self, *extra, src=None, big=None, out="o.png"):
        return run("upscale", src or self.src, "--method", "file", "--enlarged", big or self.big, "-o", self.d / out, *extra)

    def test_closer_to_the_truth_and_still_detailed(self):
        plain, matched = self.up(out="a.png"), self.up("--match-source", out="b.png")
        a, b = psnr(rgb(plain["output"]), self.truth), psnr(rgb(matched["output"]), self.truth)
        self.assertGreater(b, a + 3)
        fine = lambda c: float((c[1:, 1:] - c[:-1, :-1]).std())
        self.assertGreater(fine(rgb(matched["output"])), 1.05 * fine(T._resample(self.small, 192, 192, Image.LANCZOS)))

    def test_distance_reported_and_flag_is_opt_in(self):
        prm = self.up(out="a.png")["steps"][0]["params"]
        self.assertTrue(prm["invented_detail"])
        self.assertNotIn("back_psnr_matched", prm)
        self.assertTrue((np.asarray(Image.open(self.d / "a.png").convert("RGB")) == np.asarray(Image.open(self.big))).all())
        r = self.up("--match-source", out="b.png")
        prm = r["steps"][0]["params"]
        self.assertGreater(prm["back_psnr_matched"], prm["back_psnr"] + 6)
        self.assertTrue(any("does not repair lettering" in n for n in r["notes"]), r["notes"])

    def test_model_route_takes_the_flag(self):
        def fake(px, w, h, seed, size="3b"):
            return fake_model(px, w, h), {"model": "m", "seed": seed, "server": "mock", "seconds": 0, "queued_ahead": 0}
        with mock.patch.object(comfy, "seedvr2_upscale", side_effect=fake):
            r = run("upscale", self.src, "--method", "seedvr2", "--match-source", "-o", self.d / "m.png")
        self.assertEqual(r["rung"], 3)
        self.assertGreater(r["steps"][0]["params"]["back_psnr_matched"], 35)

    def test_alpha_and_grey(self):
        al = np.ones((96, 96, 1), np.float32)
        al[:30] = 0.25
        s = self.save(np.concatenate([self.small, al], 2), "rgba.png")
        with Image.open(self.up("--match-source", src=s, out="r.png")["output"]) as out, \
                Image.open(run("upscale", s, "-o", self.d / "l.png")["output"]) as want:
            self.assertEqual(out.mode, "RGBA")
            self.assertTrue((np.asarray(out)[..., 3] == np.asarray(want)[..., 3]).all())
        g = self.save(self.small, "g.png", "L")
        with Image.open(self.up("--match-source", src=g, out="go.png")["output"]) as im:
            self.assertEqual(im.mode, "L")

    def test_fallback_says_the_flag_did_nothing(self):
        with mock.patch.object(comfy, "seedvr2_upscale", side_effect=comfy.Unavailable("down")):
            r = run("upscale", self.src, "--method", "seedvr2", "--match-source", "-o", self.d / "f.png")
        self.assertEqual(r["rung"], 1)
        self.assertTrue(any("--match-source skipped" in n for n in r["notes"]), r["notes"])
        self.assertFalse(r["steps"][0]["params"]["invented_detail"])

    def test_recipe_keeps_the_file_by_hash(self):
        self.up("--match-source", "--recipe", self.d / "r.json")
        st = json.loads((self.d / "r.json").read_text(encoding="utf-8"))["steps"][-1]["params"]
        self.assertEqual(st["others"], ["big.png"])
        self.assertEqual(len(st["others_sha256"][0]), 64)

    def test_refusals(self):
        small, wide = self.save(self.small[:50, :50], "tiny.png"), self.save(self.truth[:120], "wide.png")
        for args, word in (((self.src, "--match-source"), "for a model's enlargement"),
                           ((self.src, "--method", "file"), "go together"),
                           ((self.src, "--enlarged", self.big), "go together"),
                           ((self.src, "--method", "file", "--enlarged", self.d / "none.png"), "cannot read"),
                           ((self.src, "--method", "file", "--enlarged", self.big, "--width", 200), "file's own"),
                           ((self.src, "--method", "file", "--enlarged", small), "smaller than the source"),
                           ((self.src, "--method", "file", "--enlarged", wide), "another shape")):
            with self.assertRaises(SystemExit) as cm:
                run("upscale", *args, "-o", self.d / "x.png")
            self.assertIn(word, str(cm.exception))


if __name__ == "__main__":
    unittest.main()
