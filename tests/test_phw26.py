# Provenance: written fresh for photowright 0.28.0 from harvest notes louis-e-orthofacade
# (technique-harvest/ai-docs/sources/local/louis-e-orthofacade.md) on https://github.com/louis-e/orthofacade
# (Apache-2.0). Idea only (output-driven sampling of a known 3D wall rectangle from 360-degree panoramas,
# median over views, green-ratio vegetation mask); no code was copied.
"""Proof bars for phw 0.28.0: `facade` turns equirectangular panoramas into a metric wall texture.

Fixture: a synthetic street. A textured wall (1 m checker plus a smooth colour ramp) is ray-cast into 2:1
panoramas from known camera poses (with pitch and roll, as uploaded rigs are not level); the truth is the
texture sampled at the output texel centres.
- One view: mean absolute error to the truth is at most a third of the old route's (`perspective` with the
  four wall corners projected into the panorama: a homography cannot undo the panorama's curved lines).
- Scale: the output is exactly length x ppm by height x ppm pixels.
- Three views, each with a pole in a different place: the median's share of grossly wrong texels is at most
  half of the occluded single view's.
- --mask-green drops a green tree present in every view; texels no view sees come out transparent.
- A wall across the panorama's left/right seam comes out as clean as one in the middle.
- A camera behind the wall is skipped with a note.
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
from phw import core  # noqa: E402

PW, PH = 2048, 1024


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        core.cli(["--json"] + argv)
    return json.loads(out.getvalue())


def axis_rot(axis, deg):
    a = np.radians(deg)
    k = np.asarray(axis, float)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def cam_to_world(yaw, pitch, roll):
    # heading clockwise from north is a negative turn about up; then tilt about the camera's right axis,
    # then roll about its forward axis
    return axis_rot([0, 0, 1], -yaw) @ axis_rot([1, 0, 0], pitch) @ axis_rot([0, 1, 0], roll)


def texture(s, t, kind):
    """Colour at s metres along the wall and t metres down from its top."""
    if kind == "checker":
        chk = ((np.floor(s) + np.floor(t)) % 2)
        return np.stack([0.2 + 0.6 * chk, 0.3 + 0.4 * (s / 12), 0.25 + 0.5 * (1 - chk) * (t / 8)], -1)
    brick = (np.floor(t / 0.5) % 2) * 0.5
    mortar = ((t % 0.5) < 0.06) | (((s + brick) % 1.0) < 0.06)
    base = np.stack([0.65 + 0.1 * np.sin(s), 0.35 + 0.05 * np.cos(t), 0.25 + 0 * s], -1)
    return np.where(mortar[..., None], 0.85, base)


def render(wall, base, height, cam, kind, occluders=()):
    """Ray-cast a panorama: the wall rectangle, cylinders (x, y, radius, top, colour) in front, grey elsewhere."""
    (x1, y1), (x2, y2) = wall
    lon = ((np.arange(PW) + 0.5) / PW - 0.5) * 2 * np.pi
    lat = (0.5 - (np.arange(PH) + 0.5) / PH) * np.pi
    LON, LAT = np.meshgrid(lon, lat)
    d = np.stack([np.cos(LAT) * np.sin(LON), np.cos(LAT) * np.cos(LON), np.sin(LAT)], -1) @ cam_to_world(*cam[3:]).T
    c = np.asarray(cam[:3], float)
    img = np.full((PH, PW, 3), 0.5)
    depth = np.full((PH, PW), np.inf)
    t = np.array([x2 - x1, y2 - y1])
    L = np.hypot(*t)
    u = t / L
    n = np.array([u[1], -u[0]])
    den = d[..., 0] * n[0] + d[..., 1] * n[1]
    with np.errstate(all="ignore"):
        r = ((x1 - c[0]) * n[0] + (y1 - c[1]) * n[1]) / den
    hit = c[None, None] + r[..., None] * d
    s = (hit[..., 0] - x1) * u[0] + (hit[..., 1] - y1) * u[1]
    z = hit[..., 2]
    ok = (r > 0) & (s >= 0) & (s <= L) & (z >= base) & (z <= base + height)
    img[ok] = texture(s[ok], (base + height - z)[ok], kind)
    depth[ok] = r[ok]
    for ox, oy, rad, top, colour in occluders:
        a = d[..., 0] ** 2 + d[..., 1] ** 2
        b = 2 * (d[..., 0] * (c[0] - ox) + d[..., 1] * (c[1] - oy))
        cc = (c[0] - ox) ** 2 + (c[1] - oy) ** 2 - rad ** 2
        disc = b * b - 4 * a * cc
        with np.errstate(all="ignore"):
            rr = (-b - np.sqrt(disc)) / (2 * a)
        zz = c[2] + rr * d[..., 2]
        m = (disc > 0) & (rr > 0) & (rr < depth) & (zz >= base) & (zz <= top)
        img[m] = colour
    return img


def truth(L, height, ppm, kind):
    w, h = int(round(L * ppm)), int(round(height * ppm))
    s = (np.arange(w) + 0.5) / w * L
    t = (np.arange(h) + 0.5) / h * height
    S, T = np.meshgrid(s, t)
    return texture(S, T, kind)


def save(arr, path):
    Image.fromarray(np.round(np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(path)
    return str(path)


def load_rgba(path):
    a = np.asarray(Image.open(path).convert("RGBA"), np.float64) / 255
    return a[..., :3], a[..., 3]


def project(pt, cam):
    """Panorama pixel of a world point (independent of phw: inverse of render's ray model)."""
    v = (np.asarray(pt, float) - np.asarray(cam[:3], float)) @ cam_to_world(*cam[3:])
    lon, lat = np.arctan2(v[0], v[1]), np.arctan2(v[2], np.hypot(v[0], v[1]))
    return (lon / (2 * np.pi) + 0.5) * PW, (0.5 - lat / np.pi) * PH


WALL = [(-6.0, 10.0), (6.0, 10.0)]   # 12 m wall 10 m north, facing south; cameras stand south of it
CAM = [0.0, 0.0, 2.5, 5.0, 4.0, -6.0]
PPM = 16


def wall_arg(wall):
    return " ".join(f"{x},{y}" for x, y in wall)


def cam_arg(cam):
    return ",".join(f"{v:g}" for v in cam)


class FacadeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def facade(self, panos, cams, wall=WALL, base=0.0, height=8.0, extra=()):
        argv = ["facade", *panos, "--wall", wall_arg(wall), "--base", str(base), "--height", str(height),
                "--ppm", str(PPM), *extra, "-o", str(self.d / "f.png")]
        for c in cams:
            argv += ["--cam", cam_arg(c)]
        return run(argv)

    def test_single_view_beats_corner_homography(self):
        src = save(render(WALL, 0.0, 8.0, CAM, "checker"), self.d / "p.png")
        r = self.facade([src], [CAM])
        rgb, alpha = load_rgba(r["output"])
        tr = truth(12, 8, PPM, "checker")
        self.assertEqual(rgb.shape[:2], tr.shape[:2])
        self.assertGreater(alpha.mean(), 0.99)
        ours = np.abs(rgb - tr).mean()
        corners = [project((*WALL[0], 8), CAM), project((*WALL[1], 8), CAM),
                   project((*WALL[1], 0), CAM), project((*WALL[0], 0), CAM)]
        q = " ".join(f"{x:.2f},{y:.2f}" for x, y in corners)
        w, h = tr.shape[1], tr.shape[0]
        b = run(["perspective", src, "--src", q, "--dst", f"0,0 {w},0 {w},{h} 0,{h}", "--size", f"{w},{h}",
                 "-o", str(self.d / "b.png")])
        base_err = np.abs(load_rgba(b["output"])[0] - tr).mean()
        print(f"\n[facade] single view MAE {ours:.4f} vs corner homography {base_err:.4f}")
        self.assertLess(ours, base_err / 3)

    def test_median_removes_moving_occluder(self):
        cams = [CAM, [-3.0, 1.0, 2.5, 20.0, 2.0, 5.0], [3.5, 0.5, 2.4, -15.0, -1.0, 3.0]]
        poles = [(-1.0, 6.0, 0.6, 2.2, (0.9, 0.1, 0.1)), (2.5, 5.0, 0.6, 2.2, (0.1, 0.1, 0.9)),
                 (-4.0, 7.0, 0.6, 2.2, (0.9, 0.9, 0.1))]
        panos = [save(render(WALL, 0.0, 8.0, c, "checker", [pl]), self.d / f"p{i}.png")
                 for i, (c, pl) in enumerate(zip(cams, poles))]
        clean = save(render(WALL, 0.0, 8.0, CAM, "checker"), self.d / "clean.png")
        ref = load_rgba(self.facade([clean], [CAM])["output"])[0]

        def bad(path):   # share of texels off the unoccluded view by more than 0.2: the pole
            return (np.abs(load_rgba(path)[0] - ref).max(axis=2) > 0.2).mean()
        one = bad(self.facade(panos[:1], cams[:1])["output"])
        three = bad(self.facade(panos, cams)["output"])
        print(f"\n[facade] texels off by >0.2: occluded single view {one:.4f}, three-view median {three:.4f}")
        self.assertLess(three, one / 2)

    def test_mask_green_leaves_hole_not_tree(self):
        tree = (0.0, 6.0, 1.2, 6.0, (0.15, 0.55, 0.12))
        src = save(render(WALL, 0.0, 8.0, CAM, "checker", [tree]), self.d / "t.png")
        rgb, alpha = load_rgba(self.facade([src], [CAM], extra=["--mask-green"])["output"])
        hole = alpha < 0.5
        self.assertGreater(hole.mean(), 0.05)
        g = rgb[~hole]
        self.assertLess(((g[:, 1] > 1.15 * np.maximum(g[:, 0], g[:, 2])) & (g[:, 1] > 0.12)).mean(), 0.01)

    def test_wall_across_panorama_seam(self):
        cam = [0.0, 0.0, 2.5, 180.0, 0.0, 0.0]   # the wall's middle sits on the panorama's left/right edge
        src = save(render(WALL, 0.0, 8.0, cam, "checker"), self.d / "s.png")
        r = self.facade([src], [cam])
        err = np.abs(load_rgba(r["output"])[0] - truth(12, 8, PPM, "checker")).mean()
        shrink = max(float(t.split("max shrink ")[1].split("x")[0]) for t in map(str, r["used"]) if "max shrink" in t)
        self.assertLess(err, 0.03)
        self.assertLess(shrink, 10)

    def test_camera_behind_wall_is_skipped(self):
        src = save(render(WALL, 0.0, 8.0, CAM, "checker"), self.d / "p.png")
        back = [0.0, 20.0, 2.5, 180.0, 0.0, 0.0]
        r = self.facade([src, src], [CAM, back])
        self.assertTrue(any("behind the wall" in n for n in r["notes"]))


if __name__ == "__main__":
    unittest.main()
