"""Proof bars for batch 22 (phw 0.25.0): decompose, an image split into RGBA layers.

- graph: the Qwen-Image-Layered graph follows the core blueprint (layered latent with N layers,
  ReferenceLatent on both prompts, frame 0 cut away, layered VAE, AuraFlow shift 1, 20 steps cfg 2.5).
- working size: about 640x640 pixels, sides multiples of 16.
- rung 1: the k-means colour split gives N hard-alpha layers that flatten back to the source exactly
  and writes a PSD that reads back with N layers.
- fallback: PHW_RUNG_MAX=1 never contacts the server; a busy queue is refused, not queued.
- --keep-source: the source's own pixels in the background layer, the model's only where a subject or its shadow was.
- mocked rung 3: layers come back at the source size, in order, with the invented-detail flag.
"""
import os
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import phw  # noqa: E402
from phw import comfy, layered  # noqa: E402

warnings.simplefilter("ignore", ResourceWarning)


def run(*args):
    _, r = phw.main(list(map(str, args)))
    return r


def scene(w=120, h=90):
    im = Image.new("RGB", (w, h), (40, 120, 200))
    d = ImageDraw.Draw(im)
    d.ellipse((10, 20, 60, 70), fill=(220, 40, 30))
    d.rectangle((70, 10, 110, 50), fill=(250, 220, 40))
    return im


class KeepSource(unittest.TestCase):
    """--keep-source: only what a subject (or its removed shadow) covered comes from the model. The model is played by
    a background that is lighter all over and has other texture, over a known true background."""

    def setUp(self):
        r = np.random.default_rng(1)
        self.true = (0.4 + 0.2 * r.random((120, 160, 3))).astype(np.float32)
        self.fg = np.zeros((120, 160, 4), np.float32)
        self.fg[40:70, 60:90] = [0.9, 0.1, 0.1, 1]
        self.src = self.true.copy()
        self.src[70:80, 60:110] *= 0.5                      # a cast shadow, in no layer
        self.src[40:70, 60:90] = self.fg[40:70, 60:90, :3]
        rgb = np.clip(0.4 + 0.2 * r.random((120, 160, 3)) + 0.05, 0, 1)
        self.bg = np.dstack([rgb, np.ones((120, 160))]).astype(np.float32)

    def keep(self, bg=None, fg=None, grow=4):
        return layered.keep_source(self.src, [self.bg if bg is None else bg, self.fg if fg is None else fg], grow)

    def test_source_kept_shadow_followed_shift_removed(self):
        out, info = self.keep()
        got = out[0][..., :3]
        far = np.ones((120, 160), bool)
        far[25:100, 45:130] = False
        self.assertTrue(np.array_equal(got[far], self.src[far]))
        self.assertGreater(layered.psnr(got, self.true), layered.psnr(self.bg[..., :3], self.true) + 5)
        self.assertGreater(info["followed"], 0)
        self.assertGreater(float(got[72:78, 64:106].mean()), 0.45)          # the shadow (0.25) is gone
        self.assertLess(abs(float(got[45:65, 65:85].mean()) - 0.5), 0.02)   # not the model's 0.55
        self.assertTrue(np.array_equal(out[1], self.fg))

    def test_recolour_is_not_a_shadow(self):
        bg = self.bg.copy()
        bg[60:, :, 0] -= 0.25                               # the model turns the lower half greener
        bg[60:, :, 1] += 0.15
        out, info = self.keep(bg)
        self.assertTrue(np.array_equal(out[0][100:, :, :3], self.src[100:]))
        self.assertGreater(info["seam"], 12)

    def test_large_lightening_refused(self):
        src = self.src.copy()
        src[60:] *= 0.6
        out, info = layered.keep_source(src, [self.bg, self.fg], 4)
        self.assertTrue(info["follow_refused"])
        self.assertTrue(np.array_equal(out[0][100:, :, :3], src[100:]))

    def test_stray_alpha_cleared_only_away_from_the_subject(self):
        fg = self.fg.copy()
        fg[5, 5] = [1, 1, 1, 5 / 255]
        fg[39, 60] = [0.9, 0.1, 0.1, 5 / 255]
        out, info = self.keep(fg=fg)
        self.assertEqual(info["stray_alpha_cleared"], 1)
        self.assertEqual(float(out[1][5, 5, 3]), 0.0)
        self.assertGreater(float(out[1][39, 60, 3]), 0.0)

    def test_nothing_to_keep(self):
        for layers in ([self.bg], [self.fg], [self.bg, self.bg], [self.bg, self.fg * 0]):
            out, info = layered.keep_source(self.src, layers, 4)
            self.assertIn("skipped", info)
            self.assertIs(out, layers)

    def notes(self, src, bg, fg, *grow):
        d = Path(tempfile.mkdtemp(prefix="phw22n-"))
        Image.fromarray(layered.u8(src)).save(d / "s.png")
        info = {"model": "m", "seed": 0, "steps": 1, "work_size": [160, 120], "server": "x", "seconds": 0, "queued_ahead": 0}
        with mock.patch.object(comfy, "qwen_layered", side_effect=lambda *a: ([bg.copy(), fg.copy()], dict(info))):
            r = run("decompose", d / "s.png", "--layers", 2, "--keep-source", *grow, "-o", d / "o.psd")
        return " | ".join(r["notes"])

    def test_shift_not_read_from_a_small_rest(self):
        """A subject over most of the frame, beside a bright strip the model repainted as wall."""
        for x in (152, 136, 100):
            fg = np.zeros((120, 160, 4), np.float32)
            fg[:, :x] = [0.9, 0.1, 0.1, 1]
            true = self.true.copy()
            true[:, x:] += 0.35
            src = np.where(fg[..., 3:] > 0, fg[..., :3], true)
            bg = np.dstack([self.true, np.ones((120, 160), np.float32)])
            out, info = layered.keep_source(src, [bg, fg], 4)
            self.assertEqual(info["colour_shift"], [0.0, 0.0, 0.0])
            self.assertTrue(info["shift_refused"])
            self.assertGreaterEqual(layered.psnr(out[0][..., :3], true), layered.psnr(bg[..., :3], true))
            self.assertIn("not in a way that is safe", self.notes(src, bg, fg))

    def test_shift_must_fit_the_surroundings(self):
        bg = np.dstack([self.true - 0.1, np.ones((120, 160))]).astype(np.float32)
        bg[8:102, 28:122, :3] += 0.1                        # right round the subject, darker elsewhere
        out, info = self.keep(bg, grow=2)
        self.assertEqual((info["colour_shift"], info["shift_refused"]), ([0.0, 0.0, 0.0], True))
        self.assertTrue(np.allclose(out[0][45:65, 65:85, :3], self.true[45:65, 65:85], atol=1e-6))

    def test_what_stays_beside_the_subject_is_named(self):
        plain = self.true.copy()
        plain[40:70, 60:90] = self.fg[40:70, 60:90, :3]
        bg = np.dstack([self.true, np.ones((120, 160), np.float32)])
        word = "near a subject that the source keeps"
        self.assertNotIn(word, self.notes(plain, bg, self.fg))
        self.assertNotIn("does not meet", self.notes(plain, bg, self.fg))
        far = plain.copy()
        far[82:94, 60:110] *= 0.5                           # a shadow that starts 12 px off
        self.assertIn(word, self.notes(far, bg, self.fg))
        blue = plain.copy()
        blue[70:82, 60:110] *= [0.6, 0.75, 1.0]
        self.assertIn(word, self.notes(blue, bg, self.fg))
        white = plain.copy()
        white[40:70, 90:115] = 0.98                         # the model erased an object that touches the subject
        self.assertIn(word, self.notes(white, bg, self.fg))
        blob = bg.copy()
        blob[30:80, 50:100, :3] = [0.1, 0.7, 0.2]           # the model's own patch reaches 10 px past it
        self.assertIn("does not meet", self.notes(plain, blob, self.fg))

    def test_a_large_subject_hides_no_damage(self):
        yy, xx = np.mgrid[:300, :400]
        true = np.float32(0.4 + 0.2 * np.random.default_rng(2).random((300, 400, 3)))
        fg = np.zeros((300, 400, 4), np.float32)
        fg[np.hypot(yy - 150, xx - 180) < 120] = [0.9, 0.1, 0.1, 1]
        bg = np.dstack([true, np.ones((300, 400), np.float32)])
        for size, named in ((0, False), (20, True), (40, True)):   # a white object half behind it, erased by the model
            now = true.copy()
            now[150 - size // 2:150 + size // 2, 300 - size // 2:300 + size // 2] = 0.97
            src = np.where(fg[..., 3:] > 0, fg[..., :3], now)
            self.assertEqual("near a subject that the source keeps" in self.notes(src, bg, fg), named, size)

    def film(self):
        """A made-up split of a ball on a plain ground, of the kind the model makes: too light a background, a haze with
        the shadow in it, a grey film over everything, the ball. They flatten to about the source."""
        yy, xx = np.mgrid[:120, :160]
        rng = np.random.default_rng(4)
        true = np.full((120, 160, 3), 0.7, np.float32)
        shadow = np.float32(0.35 * (((yy - 80) / 8.0) ** 2 + ((xx - 84) / 26.0) ** 2 < 1))
        ball = np.hypot(yy - 60, xx - 75) < 20
        src = true * (1 - shadow[..., None])
        src[ball] = [0.8, 0.2, 0.1]
        full = lambda v, a: np.dstack([np.full((120, 160, 3), v, np.float32), np.float32(a)])
        bg = full(0.92, np.ones((120, 160)))
        haze = full(0.05, 0.07 + 0.93 * shadow + rng.uniform(-0.02, 0.02, (120, 160)))
        grey = full(0.45, 0.4 + rng.uniform(-0.03, 0.03, (120, 160)))
        fg = np.zeros((120, 160, 4), np.float32)
        fg[ball] = [0.8, 0.2, 0.1, 1]
        return src, true, [bg, haze, grey, fg], ball, shadow > 0

    def test_film_over_the_frame_is_background(self):
        src, true, layers, ball, shadow = self.film()
        flat = lambda ls: layered.composite_doc(layered.Doc(160, 120, [layered.Layer(str(i), l) for i, l in enumerate(ls)]))
        folded, n = layered.fold_films(layers, 0)
        self.assertEqual(n, 2)
        self.assertLess(float(np.abs(flat(folded) - flat(layers)).max()), 1.5 / 255)   # only moved, nothing lost
        out, info = layered.keep_source(src, layers, 4)
        self.assertEqual(info["films_folded"], 2)
        self.assertGreater(info["source_kept"], 0.75)
        far = np.hypot(*(np.mgrid[:120, :160] - np.array([70, 80])[:, None, None])) > 50
        np.testing.assert_array_equal(out[0][far][:, :3], src[far])
        self.assertGreater(float(out[1][shadow & ~ball][:, 3].min()), 0.2)             # the shadow keeps its layer
        self.assertLess(float(np.abs(out[0][..., :3] - true)[ball | shadow].mean()), 0.03)
        np.testing.assert_allclose(out[3][ball], layers[3][ball], atol=1e-6)

    def test_faint_uneven_haze_does_not_darken_the_kept_source(self):
        src, true, layers, ball, _ = self.film()
        haze = np.dstack([np.full((120, 160, 3), 0.15, np.float32), np.tile(np.linspace(5, 22, 160) / 255, (120, 1))])
        a = haze[..., 3:]
        bg = np.dstack([(true - haze[..., :3] * a) / (1 - a), np.ones((120, 160))])   # with the haze it is the true ground
        src = np.where(ball[..., None], src, true)
        out, info = layered.keep_source(src, [np.float32(bg), layers[3], np.float32(haze)], 4)
        self.assertEqual(info["films_folded"], 1)
        self.assertGreater(info["source_kept"], 0.8)
        flat = layered.composite_doc(layered.Doc(160, 120, [layered.Layer(str(i), l) for i, l in enumerate(out)]))
        self.assertLess(float(np.abs(flat[..., :3] - src)[~ball].max()), 2 / 255)

    def test_no_film_changes_nothing(self):
        wide = np.zeros((120, 160, 4), np.float32)
        wide[:, 10:] = [0.9, 0.2, 0.1, 1]                  # a subject over 94 % of the frame
        trace = self.fg.copy()
        trace[..., 3] = np.maximum(trace[..., 3], 2 / 255)   # the model's usual noise
        for fg in (self.fg, wide, trace):
            out, n = layered.fold_films([self.bg, fg], 0)
            self.assertEqual(n, 0)
            self.assertIs(out[1], fg)

    def test_only_a_film_above_the_background_leaves_the_layers_whole(self):
        fog = np.dstack([np.full((120, 160, 3), 0.9, np.float32), np.full((120, 160), 0.4, np.float32)])
        wide = np.zeros((120, 160, 4), np.float32)
        wide[:, 3:158] = [0.7, 0.3, 0.2, 0.8]                # one even translucent subject over 97 % of the frame
        for only in (fog, wide):
            layers = [self.bg, only]
            out, info = layered.keep_source(self.src, layers, 4)
            self.assertIs(out, layers)
            self.assertIn("film", info["skipped"])
            self.assertIn("--keep-source did nothing", self.notes(self.src, self.bg, only))

    def test_frame_filling_subject_with_a_soft_edge_is_no_film(self):
        yy, xx = np.mgrid[:240, :320]
        rim = np.minimum.reduce([yy, xx, 239 - yy, 319 - xx])
        bg = np.dstack([np.full((240, 320, 3), 0.5, np.float32), np.ones((240, 320), np.float32)])
        for margin, soft in ((2, 3), (1, 1), (3, 6), (1, 8), (4, 10)):
            fg = np.zeros((240, 320, 4), np.float32)
            fg[..., 3] = np.clip((rim - margin) / soft + 0.5, 0, 1)
            fg[fg[..., 3] > 0, :3] = [0.7, 0.3, 0.2]
            layers = [bg, fg]
            out, n = layered.fold_films(layers, 0)
            self.assertEqual(n, 0, (margin, soft))
            self.assertIs(out, layers)
        yy, xx = np.mgrid[:64, :64] - 31.5   # a card with round corners: its 5th percentile of alpha is 0.895, near opaque
        edge = 17.5 - np.hypot(np.maximum(abs(xx) - 16.5, 0), np.maximum(abs(yy) - 16.5, 0))
        card = np.dstack([np.full((64, 64, 3), 0.7), np.clip(edge / 5 + 0.5, 0, 1)]).astype(np.float32)
        self.assertEqual(layered.fold_films([np.ones((64, 64, 4), np.float32), card], 0)[1], 0)

    def test_film_and_soft_subject_in_one_layer_keep_the_picture(self):
        yy, xx = np.mgrid[:120, :160]
        d = np.hypot(yy - 60, xx - 75)
        flat = lambda ls: layered.composite_doc(layered.Doc(160, 120, [layered.Layer(str(i), l) for i, l in enumerate(ls)]))
        grey = np.full((120, 160, 3), 0.4)
        slope = np.dstack([0.2 + 0.6 * xx / 160, np.full((120, 160), 0.3), 0.7 - 0.5 * xx / 160])
        for film, fa, colour, sa in ((grey, 0.35, (0.95, 0.97, 1.0), 0.5 * np.clip((30 - d) / 4 + 0.5, 0, 1)),   # glass
                                     (slope, 0.3, (0.1, 0.5, 0.75), np.clip((20 - d) / 24 + 0.5, 0, 1)),        # very soft
                                     (grey, 0.35, (0.0, 0.0, 0.0), np.clip((20 - d) / 3 + 0.5, 0, 1))):         # black
            a = sa + fa * (1 - sa)
            both = np.dstack([(np.array(colour) * sa[..., None] + film * (fa * (1 - sa))[..., None]) / a[..., None], a])
            layers = [self.bg, np.float32(np.round(both * 255) / 255)]
            out, n = layered.fold_films(layers, 0)
            self.assertEqual(n, 1)
            self.assertLess(float(np.abs(flat(out) - flat(layers)).max()), 1.1 / 255)
            self.assertGreater(float(out[1][60, 75, 3]), 0.45)   # the subject stays in its layer

    def test_dense_film_taken_for_the_background_layer(self):
        """A film over alpha 0.5 covers the frame like a background: what shows through it belongs to it."""
        full = lambda v, a: np.dstack([np.full((120, 160, 3), v, np.float32), np.full((120, 160), a, np.float32)])
        flat = lambda ls: layered.composite_doc(layered.Doc(160, 120, [layered.Layer(str(i), l) for i, l in enumerate(ls)]))
        ball = self.fg.copy()
        for films in ([full(0.4, 0.7)], [full(0.4, 0.7), full(0.5, 0.3)], [full(0.2, 0.93), full(0.5, 0.05)]):
            under = [full(0.9, 1)] + films
            src = flat(under + [ball])[..., :3]
            out, info = layered.keep_source(src, under + [ball], 4)
            self.assertEqual((info["films_folded"], info["background_layer"]), (len(films), 2))
            self.assertLess(float(np.abs(flat(out)[..., :3] - src).max()), 1.5 / 255)
            self.assertLess(float(np.abs(out[1][..., :3] - flat(under)[..., :3]).max()), 1.5 / 255)

    def test_film_is_named(self):
        src, _, layers, _, _ = self.film()
        info = {"model": "m", "seed": 0, "steps": 1, "work_size": [160, 120], "server": "x", "seconds": 0, "queued_ahead": 0}
        p = {"method": "qwen-layered", "layers": 4, "seed": 0, "keep_source": 0}
        notes = []
        with mock.patch.object(comfy, "qwen_layered", side_effect=lambda *a: (layers, info)):
            layered.decompose(src, p, phw.core.Used(), notes)
        self.assertTrue(any("2 of the model's layers held a translucent film" in n for n in notes), notes)
        self.assertFalse(any("kept only" in n for n in notes), notes)

    def test_grow_that_keeps_nothing_is_named(self):
        self.assertIn("kept only 0.0% of the source", self.notes(self.src, self.bg, self.fg, 300))
        self.assertNotIn("kept only", self.notes(self.src, self.bg, self.fg))

    def test_command(self):
        d = Path(tempfile.mkdtemp(prefix="phw22k-"))
        Image.fromarray(layered.u8(self.src)).save(d / "s.png")
        info = {"model": "m", "seed": 0, "steps": 1, "work_size": [160, 120], "server": "x", "seconds": 0, "queued_ahead": 0}
        with mock.patch.object(comfy, "qwen_layered", side_effect=lambda *a: ([self.bg.copy(), self.fg.copy()], dict(info))):
            plain = run("decompose", d / "s.png", "--layers", 2, "-o", d / "a.psd")
            kept = run("decompose", d / "s.png", "--layers", 2, "--keep-source", "-o", d / "b.psd")
        self.assertNotIn("kept", plain["params"])
        self.assertEqual(kept["params"]["kept"]["grow"], 4)
        self.assertEqual(kept["params"]["kept"]["recomposite_psnr_model"], plain["recomposite_psnr"])
        self.assertGreater(kept["recomposite_psnr"], plain["recomposite_psnr"])
        self.assertTrue(any("shadow" in n for n in kept["notes"]), kept["notes"])
        with self.assertRaises(SystemExit):
            run("decompose", d / "s.png", "--keep-source", -1, "-o", d / "c.psd")
        with mock.patch.dict(os.environ, {"PHW_RUNG_MAX": "1"}):
            r = run("decompose", d / "s.png", "--method", "colour", "--keep-source", 3, "-o", d / "d.psd")
        self.assertTrue(any("nothing to do" in n for n in r["notes"]))


class TestDecompose(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="phw22-"))
        self.src = self.d / "scene.png"
        scene().save(self.src)

    def test_graph_follows_blueprint(self):
        g = comfy.graph_qwen_layered("a.png", 3, 5, "a red ball")
        self.assertEqual(g["lat"]["class_type"], "EmptyQwenImageLayeredLatentImage")
        self.assertEqual(g["lat"]["inputs"]["layers"], 3)
        self.assertEqual(g["lat"]["inputs"]["width"], ["size", 0])
        self.assertEqual(g["unet"]["inputs"]["unet_name"], comfy.QWEN_LAYERED)
        self.assertEqual(g["vae"]["inputs"]["vae_name"], comfy.QWEN_LAYERED_VAE)
        for k in ("pos", "neg"):
            self.assertEqual(g[k]["class_type"], "ReferenceLatent")
            self.assertEqual(g[k]["inputs"]["latent"], ["enc", 0])
        self.assertEqual(g["pos0"]["inputs"]["text"], "a red ball")
        self.assertEqual((g["cut"]["inputs"]["dim"], g["cut"]["inputs"]["index"]), ("t", 1))
        self.assertEqual(g["batch"]["class_type"], "LatentCutToBatch")
        self.assertEqual(g["dec"]["inputs"]["samples"], ["batch", 0])
        self.assertEqual(g["ms"]["inputs"]["shift"], 1.0)
        ks = g["ks"]["inputs"]
        self.assertEqual((ks["steps"], ks["cfg"], ks["seed"], ks["sampler_name"]), (20, 2.5, 5, "euler"))
        for n in g.values():   # every link points at a node in the graph
            for v in n["inputs"].values():
                if isinstance(v, list):
                    self.assertIn(v[0], g)

    def test_layered_size(self):
        self.assertEqual(comfy.layered_size(640, 640), (640, 640))
        w, h = comfy.layered_size(1920, 1080)
        self.assertEqual((w % 16, h % 16), (0, 0))
        self.assertLess(abs(w * h - 640 * 640) / (640 * 640), 0.05)

    def test_kmeans_exact_and_psd(self):
        with mock.patch.dict(os.environ, {"PHW_RUNG_MAX": "1"}):
            r = run("decompose", self.src, "--method", "colour", "--layers", 3, "-o", self.d / "s.psd")
        self.assertEqual((r["rung"], r["layers"]), (1, 3))
        self.assertEqual(r["recomposite_psnr"], float("inf"))
        self.assertAlmostEqual(sum(r["alpha_coverage"]), 1.0, places=3)
        doc = layered.read_layered(r["output"], phw.core.Used())
        self.assertEqual(len(doc.layers), 3)

    def test_png_folder(self):
        with mock.patch.dict(os.environ, {"PHW_RUNG_MAX": "1"}):
            r = run("decompose", self.src, "--method", "colour", "--layers", 2, "-o", self.d / "layers")
        self.assertTrue(Path(r["recipe"]).exists())
        self.assertEqual(len(list((self.d / "layers").glob("*.png"))), 2)

    def test_rung_hidden_falls_back_without_server(self):
        def boom(*a, **k):
            raise AssertionError("contacted the server with rung 3 hidden")
        with mock.patch.dict(os.environ, {"PHW_RUNG_MAX": "1"}), mock.patch("urllib.request.urlopen", side_effect=boom):
            r = run("decompose", self.src, "--layers", 3, "-o", self.d / "s.ora")
        self.assertEqual(r["rung"], 1)
        self.assertTrue(any("hides rung 3" in n for n in r["notes"]), r["notes"])
        self.assertFalse(r["params"]["invented_detail"])

    def test_busy_queue_refused(self):
        def fake(path, data=None, headers=None, timeout=30):
            if path == "/queue":
                return b'{"queue_running": [[0, "x"]], "queue_pending": []}'
            raise AssertionError(f"queued or called {path} on a busy server")
        with mock.patch.object(comfy, "check"), mock.patch.object(comfy, "upload", return_value="x.png"), \
                mock.patch.object(comfy, "_req", side_effect=fake):
            r = run("decompose", self.src, "--layers", 2, "-o", self.d / "s.psd")
        self.assertEqual(r["rung"], 1)
        self.assertTrue(any("ComfyUI is busy (1 jobs ahead" in n for n in r["notes"]), r["notes"])

    def test_mocked_qwen_layers(self):
        bg = np.concatenate([np.full((640, 640, 3), 0.5, np.float32), np.ones((640, 640, 1), np.float32)], 2)
        fg = np.zeros((640, 640, 4), np.float32)
        fg[100:300, 100:300] = [1, 0, 0, 1]
        seen = {}

        def fake_run(graph, wait=None, max_ahead=None):
            seen["graph"], seen["max_ahead"] = graph, max_ahead
            return {"out": {}}, 0, 1.0
        with mock.patch.object(comfy, "check"), mock.patch.object(comfy, "upload", side_effect=lambda d, n: n), \
                mock.patch.object(comfy, "run_graph", side_effect=fake_run), \
                mock.patch.object(comfy, "fetch_all", return_value=[bg, fg]):
            r = run("decompose", self.src, "--model", "qwen-layered", "--layers", 2, "--seed", 4, "-o", self.d / "q.psd")
        self.assertEqual(r["rung"], 3)
        self.assertEqual(seen["max_ahead"], 0)
        self.assertEqual(seen["graph"]["lat"]["inputs"]["layers"], 2)
        self.assertTrue(r["params"]["invented_detail"])
        self.assertEqual(r["layers"], 2)
        self.assertEqual(r["alpha_coverage"][0], 1.0)
        doc = layered.read_layered(r["output"], phw.core.Used())
        self.assertEqual((doc.width, doc.height), (120, 90))


if __name__ == "__main__":
    unittest.main()


class SplitWarnings(unittest.TestCase):
    """A real-image run (2026-11-18, 864x480 game still) gave layers covering [1, 1, 1, 0]:
    an opaque layer above others hides them, and an empty layer is dead weight. Both are named."""

    def test_hidden_and_empty_named(self):
        w = layered.split_warnings([1.0, 1.0, 0.999, 0.0])
        self.assertTrue(any("hides" in s and "1, 2" in s for s in w), w)
        self.assertTrue(any("empty" in s and "4" in s for s in w), w)

    def test_clean_split_silent(self):
        self.assertEqual(layered.split_warnings([1.0, 0.4, 0.1]), [])
