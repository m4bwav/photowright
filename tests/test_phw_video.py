"""harvestwright: pixelart-neon-rain local private folder - 2026-12-18 (video frames; written fresh)
`pixelart` reads videos (a 2026-12 sort skipped all 22 mp4s in a folder; 6 were pixel art)."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from phw import pixelart  # noqa: E402


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg not on PATH")
class VideoRead(unittest.TestCase):
    def test_video_scanned(self):
        td = Path(tempfile.mkdtemp())
        try:
            rng = np.random.default_rng(1)
            pal = rng.integers(0, 255, (10, 3), dtype=np.uint8)
            (td / "f").mkdir()
            for i in range(24):
                Image.fromarray(pal[rng.integers(0, 10, (40, 64))]).resize((512, 320), Image.NEAREST).save(td / "f" / f"{i:03d}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "6", "-i", str(td / "f" / "%03d.png"),
                            "-pix_fmt", "yuv420p", str(td / "a.mp4")], check=True)
            shutil.rmtree(td / "f")
            rows = pixelart.scan(td)
            self.assertEqual(len(rows), 1)
            self.assertTrue(rows[0]["video"])
            self.assertEqual(rows[0]["frames"], 4)
        finally:
            shutil.rmtree(td, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
