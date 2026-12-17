"""Proof bars for phw 0.32.0: `photo` says yes on camera EXIF, scores the rest with rung 3 (CLIP zero-shot,
stubbed here so the suite stays offline), never moves a file it could not score, and moves + undoes with a
manifest. Calibration (600 wallpapers, 2026-12-17) is in the CHANGELOG entry."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import phw  # noqa: E402,F401
from phw import core, photo  # noqa: E402

RNG = np.random.default_rng(29)


def natural(w=640, h=480):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.stack([x / w, y / h, (x + y) / (w + h)], -1) * 180 + 30 * np.sin(x / 41)[..., None]
    return np.clip(base + RNG.normal(0, 5, base.shape), 0, 255).astype(np.uint8)


def flat_art(w=640, h=480):
    a = np.full((h, w, 3), (30, 120, 200), np.uint8)
    a[100:300, 150:400] = (250, 200, 40)
    return a


def save_exif(a, path):
    im = Image.fromarray(a)
    ex = Image.Exif()
    ex[0x010F] = "Canon"
    ex[0x0110] = "EOS R6"
    ex.get_ifd(0x8769)[0x829A] = 0.004
    im.save(path, quality=90, exif=ex)


def run(args):
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(io.StringIO()):
        core.cli(args + ["--json"])
    return json.loads(out.getvalue())


def fake_clip(paths, progress=None):
    return {p: (0.9 if "nat" in Path(p).name else 0.02) for p in paths}


class Photo(unittest.TestCase):
    def test_exif_camera_is_a_yes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "shot.jpg"
            save_exif(flat_art(), p)
            with mock.patch.object(photo, "clip_scores", lambda *a, **k: {}):
                r = run(["photo", str(p)])
            self.assertEqual(r["hits"][0]["kind"], "exif")
            self.assertIn("Canon", r["hits"][0]["camera"])

    def test_without_rung3_nothing_moves(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            Image.fromarray(natural()).save(td / "nat.jpg")
            with mock.patch.object(photo, "clip_scores", lambda *a, **k: {}):
                r = run(["photo", str(td), "--move-to", str(td / "photos"), "--apply"])
            self.assertEqual(r["summary"]["moved"], 0)
            self.assertEqual(r["summary"]["needs_rung3"], 1)
            self.assertTrue((td / "nat.jpg").exists())

    def test_own_signals_noise(self):
        self.assertGreater(photo.own_signals(natural())["noise"], photo.own_signals(flat_art())["noise"])
        self.assertGreater(photo.own_signals(flat_art())["dead_flat"], 0.9)

    def test_move_and_undo(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "sub").mkdir()
            (td / "pixel art").mkdir()
            Image.fromarray(natural()).save(td / "sub" / "nat.jpg")
            Image.fromarray(natural()).save(td / "pixel art" / "nat2.png")
            Image.fromarray(flat_art()).save(td / "art.png")
            dest = td / "photos"
            with mock.patch.object(photo, "clip_scores", fake_clip):
                r = run(["photo", str(td), "--move-to", str(dest), "--apply", "--exclude", str(td / "pixel art")])
            self.assertEqual(r["summary"]["moved"], 1)
            self.assertTrue((dest / "sub" / "nat.jpg").exists())
            self.assertTrue((td / "art.png").exists())
            self.assertTrue((td / "pixel art" / "nat2.png").exists())
            with redirect_stdout(io.StringIO()):
                core.cli(["photo", "--undo", str(dest / "photo-moves.json"), str(td)])
            self.assertTrue((td / "sub" / "nat.jpg").exists())


if __name__ == "__main__":
    unittest.main()
