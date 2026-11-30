# Provenance: written fresh for photowright 0.28.0 from harvest notes louis-e-orthofacade
# (technique-harvest/ai-docs/sources/local/louis-e-orthofacade.md) on https://github.com/louis-e/orthofacade
# (Apache-2.0). Idea only (output-driven sampling of a known 3D wall rectangle from 360-degree panoramas,
# median over views, green-ratio vegetation mask); no code was copied.
"""facade: metric, fronto-parallel texture of a planar wall from one or more equirectangular panoramas.

The loop runs over the output: every texel of a wall rectangle known in 3D (two ground points, a base and a
height, in metres) becomes a ray to the camera, the ray a longitude and latitude, and that a pixel of the
panorama. Perspective undoes itself, so there is no homography and the scale is exactly --ppm pixels per
metre. With several panoramas each texel is the median of the views that see it (cars and people that moved
drop out); texels no view sees stay transparent instead of being invented.

Frames: world is east, north, up in metres. A camera is x,y,z plus yaw (compass heading of the panorama's
centre column, degrees clockwise from north), pitch (degrees the camera is tilted up) and roll (degrees,
clockwise as seen from behind the camera). The panorama is 2:1, row 0 at the zenith.
"""
import warnings
from pathlib import Path

import numpy as np

from . import core
from .core import OPS, Img, load, floats
from .transform import remap


def rot(yaw, pitch, roll):
    """Camera-to-world rotation. Camera axes: x right, y forward, z up."""
    y, p, r = np.radians([yaw, pitch, roll])
    rz = np.array([[np.cos(y), np.sin(y), 0], [-np.sin(y), np.cos(y), 0], [0, 0, 1]])  # heading clockwise
    rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])  # tilt up
    ry = np.array([[np.cos(r), 0, np.sin(r)], [0, 1, 0], [-np.sin(r), 0, np.cos(r)]])  # roll clockwise
    return rz @ rx @ ry


def wall_points(p1, p2, base, height, ppm):
    """World xyz of every texel centre; columns run p1 -> p2, row 0 at the top."""
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    length = float(np.hypot(*(p2 - p1)))
    if length <= 0 or height <= 0:
        raise ValueError("facade: the wall needs a length and a height above 0")
    w, h = max(1, int(round(length * ppm))), max(1, int(round(height * ppm)))
    s = (np.arange(w) + 0.5) / w
    t = (np.arange(h) + 0.5) / h
    S, T = np.meshgrid(s, t)
    xy = p1[None, None] + S[..., None] * (p2 - p1)[None, None]
    z = base + height * (1 - T)
    return np.concatenate([xy, z[..., None]], axis=2), (w, h)


def pano_coords(P, cam, pano_wh):
    """Pixel x, y in the panorama for world points P (HxWx3) seen from cam (x,y,z,yaw,pitch,roll)."""
    W, H = pano_wh
    d = (P - np.asarray(cam[:3], float)) @ rot(*cam[3:6])   # world -> camera (R is orthonormal)
    lon = np.arctan2(d[..., 0], d[..., 1])
    lat = np.arctan2(d[..., 2], np.hypot(d[..., 0], d[..., 1]))
    X = (lon / (2 * np.pi) + 0.5) * W - 0.5
    Y = (0.5 - lat / np.pi) * H - 0.5
    return X, np.clip(Y, 0, H - 1)


def green_mask(rgb):
    """Vegetation: green clearly above red and blue and not near black."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (g > 1.15 * np.maximum(r, b)) & (g > 0.12)


def sample_view(img, P, cam, normal, used):
    H, W = img.px.shape[:2]
    pad = 2
    # two copies side by side so a wall across the seam samples one continuous strip (and the prefilter's
    # shrink estimate does not see a jump of a whole panorama width)
    wrapped = img.copy(px=np.concatenate([img.px[:, -pad:], img.px, img.px, img.px[:, :pad]], axis=1))
    X, Y = pano_coords(P, cam, (W, H))
    X = np.unwrap(X * (2 * np.pi / W), axis=1) * (W / (2 * np.pi))
    X = np.unwrap(X * (2 * np.pi / W), axis=0) * (W / (2 * np.pi))
    X = X - np.floor((X.min() + 0.5) / W) * W + pad
    out = remap(wrapped, X.astype(np.float32), Y.astype(np.float32), used, "facade", None, prefilter=True)
    facing = float(np.dot(np.asarray(cam[:2], float) - P[0, 0, :2], normal)) > 0
    return out.color(), facing


def op_facade(img, p, used):
    p1, p2 = p["wall"]
    P, (w, h) = wall_points(p1, p2, p["base"], p["height"], p["ppm"])
    t = np.subtract(p2, p1)
    normal = np.array([t[1], -t[0]]) / np.hypot(*t)    # right of p1 -> p2: the side the camera stands on
    paths = [None] + p.get("others", [])
    cams = p["cams"]
    if len(cams) != len(paths):
        raise ValueError(f"facade: {len(paths)} panoramas but {len(cams)} --cam values (one per panorama)")
    stack, notes = [], []
    for i, (path, cam) in enumerate(zip(paths, cams)):
        pano = img if path is None else load(path, used)
        ph, pw = pano.px.shape[:2]
        if abs(pw - 2 * ph) > 2:
            notes.append(f"view {i}: {pw}x{ph} is not 2:1; treated as a full equirectangular panorama anyway")
        c, facing = sample_view(pano, P, cam, normal, used)
        if not facing:
            notes.append(f"view {i}: camera is behind the wall (stand to the right of the first wall point "
                         "looking at the second); view skipped")
            continue
        c = c[..., :3] if c.shape[2] >= 3 else np.repeat(c, 3, axis=2)
        if p.get("mask_green"):
            m = green_mask(c)
            notes.append(f"view {i}: {100 * m.mean():.1f}% masked as vegetation")
            c = np.where(m[..., None], np.nan, c)
        stack.append(c)
    if not stack:
        raise ValueError("facade: no panorama sees the front of the wall")
    S = np.stack(stack)
    seen = ~np.isnan(S[..., 0])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        col = np.nanmedian(S, axis=0)
    any_seen = seen.any(axis=0)
    col = np.where(any_seen[..., None], col, 0.0)
    used.add("facade", 1, f"own output-driven equirectangular sampling, {len(stack)}-view median")
    notes.append(f"{w}x{h} px at {p['ppm']:g} px/m; {100 * (1 - any_seen.mean()):.1f}% of the wall seen by no view "
                 "(transparent)")
    px = np.concatenate([col, any_seen[..., None].astype(np.float32)], axis=2).astype(np.float32)
    return Img(px, True, img.icc, None, None, img.bits, None, img.notes + notes)


def cmd_facade(a):
    a.input, others = a.inputs[0], a.inputs[1:]
    pts = [floats(q, 2) for q in a.wall.split()]
    if len(pts) != 2:
        raise SystemExit("facade: --wall needs two ground points 'x1,y1 x2,y2' in metres")
    cams = [floats(c, 6) for c in a.cam]
    p = {"wall": pts, "base": a.base, "height": a.height, "ppm": a.ppm, "cams": cams,
         "mask_green": a.mask_green, "others": [str(Path(f).resolve()) for f in others]}
    return core.edit_command(a, "facade", [{"op": "facade", "params": p}], ".png")


OPS["facade"] = op_facade


def add_commands(sub, edit):
    p = sub.add_parser("facade", help="metric fronto-parallel wall texture from equirectangular panoramas (rung 1)")
    p.add_argument("inputs", nargs="+", help="one or more 2:1 equirectangular panoramas of the same wall")
    p.add_argument("--wall", required=True, help="'x1,y1 x2,y2' wall foot in metres (east,north); cameras stand to "
                   "the right of the line from the first point to the second")
    p.add_argument("--base", type=float, default=0.0, help="z of the wall foot, metres")
    p.add_argument("--height", type=float, required=True, help="wall height, metres")
    p.add_argument("--ppm", type=float, default=20.0, help="output pixels per metre")
    p.add_argument("--cam", action="append", required=True,
                   help="x,y,z,yaw,pitch,roll per panorama, in input order (yaw = heading of the centre column)")
    p.add_argument("--mask-green", action="store_true", help="drop vegetation texels before the median")
    p.add_argument("-o", "--output", help="output PNG (never overwritten: name-NNN)")
    p.add_argument("--recipe", help="append the step to this recipe.json and log the run")
    p.add_argument("--bits", type=int, choices=(8, 16))
    p.set_defaults(fn=cmd_facade)


core.EXTRA_COMMANDS.append(add_commands)
core.DOCTOR_GROUPS.append(lambda: {"facade": (1, "own NumPy equirectangular sampling")})
