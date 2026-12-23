"""pixelart: detect pixel art in still and animated images (rung 1: Pillow + NumPy).

Two kinds of pixel art show up in wallpaper and download folders:
- upscaled: each art pixel is a k x k block of one colour (nearest-neighbour scaling, k = 2..16). Edges fall
  only on a regular grid, so horizontal and vertical edge energy piles up on every k-th column and row.
  Survives mild JPEG because the block edges stay on the grid even when ringing smears the flats.
- native: shown at 1x. Few colours, flat areas, hard edges: neighbouring pixels are either equal or clearly
  different, with little of the in-between ramp that anti-aliasing, gradients or photo noise make.

Each file gets a score in 0..1 from those signals; animated GIF and WebP are scored on up to 4 frames spread
through the animation and keep the best. `pixelart` is a dry run by default; --move-to DIR --apply moves the
hits into DIR (keeping subfolders), writes pixelart-moves.json there, and --undo puts them back.
"""
import json
import shutil
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageSequence

from . import core

VIDEO_EXTS = {".mp4", ".webm", ".mov", ".mkv", ".m4v", ".avi"}
EXTS = {".png", ".jpg", ".jpeg", ".jfif", ".webp", ".gif", ".bmp", ".tif", ".tiff"} | VIDEO_EXTS
# Videos are read as 4 frames through ffmpeg. A 2026-12 sort skipped all 22 videos in a folder; 6 were pixel art.
# Codec blur lowers their scores, so the summary lists every video under the threshold for a look by eye.
CROP = 768          # analyse at most this many px per side (centre crop, full resolution: no resampling)
MAX_K = 16
FRAC_MIN = 0.15     # share of edge-profile power in one period's peak that counts as a grid
NATIVE_MAX = 512     # long edge above this: only the upscaled (grid) test can say yes. 1x art above it was
                     # nearly all ink drawings, comics and flags in a 32k-wallpaper run (2026-12-17)


def _frames(im, n=4):
    count = getattr(im, "n_frames", 1)
    if count <= 1:
        yield im.convert("RGB")
        return
    idx = sorted({int(i * count / n) for i in range(n)})
    for i, fr in enumerate(ImageSequence.Iterator(im)):
        if i in idx:
            yield fr.convert("RGB")
        if i >= idx[-1]:
            break


def _crop(a):
    h, w = a.shape[:2]
    y0, x0 = max(0, (h - CROP) // 2), max(0, (w - CROP) // 2)
    return a[y0:y0 + CROP, x0:x0 + CROP]


def grid_scale(a):
    """Best block size k and how strongly edges sit on a k-grid (0..1) for each axis, combined."""
    g = a.astype(np.float32).mean(axis=2)
    best = (1, 0.0)
    for axis in (1, 0):
        d = np.abs(np.diff(g, axis=axis))
        prof = d.sum(axis=0 if axis == 1 else 1)          # edge energy per column (axis 1) or row
        tot = prof.sum()
        if tot <= 0 or prof.size < 32:
            return 1, 0.0
        res = {}
        for k in range(2, MAX_K + 1):
            n = prof.size - prof.size % k
            if n < 8 * k:
                break
            ph = prof[:n].reshape(-1, k).sum(axis=0)       # energy at each phase of the grid
            on = ph.max() / ph.sum()                       # share on the best phase
            # rescale: 1/k (no grid) -> 0, 1 (all edges on grid) -> 1
            res[k] = (on - 1 / k) / (1 - 1 / k)
        if not res:
            return 1, 0.0
        res_axis = res
        if axis == 1:
            rx = res_axis
        else:
            ry = res_axis
    ks = [k for k in rx if k in ry]
    if not ks:
        return 1, 0.0
    comb = {k: min(rx[k], ry[k]) for k in ks}
    # divisors of the true block size catch every edge too (a 4-grid is also a 2-grid); multiples do not:
    # take the largest k within 90% of the best
    top = max(comb.values())
    k = max(k for k in ks if comb[k] >= 0.9 * top)
    return k, float(comb[k])


def fractional_scale(a):
    """Non-integer nearest-neighbour scale (2.5x, 3.33x): edges recur with a fractional period.
    Returns (period, strength) where strength is the share of the edge profile's AC power in the
    peak bin and its first harmonic, worst of the two axes."""
    g = a.astype(np.float32).mean(axis=2)
    res = []
    for axis in (1, 0):
        prof = np.abs(np.diff(g, axis=axis)).sum(axis=0 if axis == 1 else 1)
        prof = prof - prof.mean()
        n = prof.size
        if n < 64:
            return 1.0, 0.0
        P = np.abs(np.fft.rfft(prof * np.hanning(n))) ** 2
        f = np.fft.rfftfreq(n)
        band = (f > 1 / MAX_K) & (f < 1 / 1.4)
        if not band.any() or P[1:].sum() <= 0:
            return 1.0, 0.0
        i = int(np.argmax(np.where(band, P, 0)))
        peak = P[max(0, i - 1):i + 2].sum()
        res.append((1 / f[i], float(peak / P[1:].sum())))
    per = (res[0][0] + res[1][0]) / 2
    if abs(res[0][0] - res[1][0]) > 0.15 * per:            # axes disagree: not a pixel grid
        return per, 0.0
    return per, min(r[1] for r in res)


def block_purity(a, per):
    """Nearest-neighbour scaling by `per` makes at least 1 - 1/per of neighbour pairs identical (the pairs
    inside a block). Returns the share of near-equal pairs over that floor, worst axis, capped at 1.
    Upscaled pixel art is ~1 (JPEG noise lowers it a little); screentone and halftone fall well below."""
    g = a.astype(np.int16)
    need = 1 - 1 / per
    worst = 1.0
    for axis in (1, 0):
        d = np.abs(np.diff(g, axis=axis)).max(axis=2)
        worst = min(worst, float((d <= 6).mean()) / need)
    return min(1.0, worst)


def native_stats(a):
    """Colour count and edge hardness of an image read at its art resolution."""
    q = (a >> 3).astype(np.int32)
    codes = (q[..., 0] << 10) | (q[..., 1] << 5) | q[..., 2]
    vals, counts = np.unique(codes, return_counts=True)
    order = np.sort(counts)[::-1]
    cover = np.cumsum(order) / order.sum()
    colours95 = int(np.searchsorted(cover, 0.95) + 1)       # colours that cover 95% of pixels
    g = a.astype(np.int16)
    dx = np.abs(np.diff(g, axis=1)).max(axis=2)
    dy = np.abs(np.diff(g, axis=0)).max(axis=2)
    d = np.concatenate([dx.ravel(), dy.ravel()])
    equal = float((d <= 3).mean())
    soft = float(((d > 3) & (d < 24)).mean())               # small steps: gradients, AA, noise
    hard = float((d >= 24).mean())
    hardness = hard / (hard + soft + 1e-9)
    return colours95, equal, hardness


def score_array(a, full_size=None):
    a = _crop(np.asarray(a, np.uint8))
    h, w = a.shape[:2]
    if h < 16 or w < 16:
        return {"score": 0.0, "kind": "too-small"}
    k, grid = grid_scale(a)
    kind_int = True
    if k > 1 and grid >= 0.35:
        hh, ww = (h // k) * k, (w // k) * k
        y0, x0 = _grid_phase(a, k)
        small = a[y0:hh - k + y0:k, x0:ww - k + x0:k] if hh > k and ww > k else a[::k, ::k]
        colours, equal, hardness = native_stats(small)
        s = 0.55 * min(1.0, grid / 0.7) + 0.25 * _colour_term(colours) + 0.20 * hardness
        s *= _hard_gate(hardness)
        pur = block_purity(a, k if kind_int else per)
        s *= 1.0 if pur >= 0.6 else max(0.0, pur / 0.6)
        return {"score": round(s, 3), "kind": "upscaled", "scale": k, "grid": round(grid, 3),
                "colours95": colours, "flat": round(equal, 3), "hardness": round(hardness, 3), "purity": round(pur, 3)}
    kind_int = False
    per, fstr = fractional_scale(a)
    if fstr >= FRAC_MIN:
        ys = np.floor(np.arange(per / 2, h, per)).astype(int)
        xs = np.floor(np.arange(per / 2, w, per)).astype(int)
        small = a[np.ix_(ys, xs)]
        colours, equal, hardness = native_stats(small)
        s = 0.55 * min(1.0, fstr / (2 * FRAC_MIN)) + 0.25 * _colour_term(colours) + 0.20 * hardness
        s *= _hard_gate(hardness)
        pur = block_purity(a, k if kind_int else per)
        s *= 1.0 if pur >= 0.6 else max(0.0, pur / 0.6)
        return {"score": round(s, 3), "kind": "upscaled", "scale": round(per, 2), "grid": round(fstr, 3),
                "colours95": colours, "flat": round(equal, 3), "hardness": round(hardness, 3), "purity": round(pur, 3)}
    colours, equal, hardness = native_stats(a)
    if max(full_size or (w, h)) > NATIVE_MAX:          # 1x pixel art this large is rare; photos and flat
        return {"score": round(min(0.3, grid), 3), "kind": "none", "scale": 1, "grid": round(grid, 3),
                "colours95": colours}                  # vector art would swamp the hits
    s = 0.40 * _colour_term(colours) + 0.30 * hardness + 0.30 * min(1.0, equal / 0.6)
    if hardness < 0.6:                                 # soft steps everywhere: anti-aliased or painted
        s *= 0.6
    if hardness < 0.85 or colours > 64:               # 1x needs crisp edges and a small palette to count
        s *= 0.75
    return {"score": round(s * 0.95, 3), "kind": "native", "scale": 1, "grid": round(grid, 3),
            "colours95": colours, "flat": round(equal, 3), "hardness": round(hardness, 3)}


def _grid_phase(a, k):
    g = a.astype(np.float32).mean(axis=2)
    out = []
    for axis in (0, 1):
        d = np.abs(np.diff(g, axis=axis)).sum(axis=1 - axis)
        n = d.size - d.size % k
        ph = d[:n].reshape(-1, k).sum(axis=0)
        out.append((int(ph.argmax()) + 1) % k)              # block starts just after an edge
    return out[0], out[1]


def _hard_gate(h):
    """Blocks with soft insides are JPEG 8x8 tiles or a smooth upscale of a painting, not pixel art."""
    return 1.0 if h >= 0.35 else 0.5 + h / 0.7


def _colour_term(c):
    if c <= 32:
        return 1.0
    if c >= 512:
        return 0.0
    return float(1 - (np.log2(c) - 5) / 4)


def video_frames(path, n=4):
    """n RGB frames spread over a video, via ffmpeg/ffprobe on PATH."""
    import subprocess
    import tempfile
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        raise RuntimeError("video needs ffmpeg and ffprobe on PATH")
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip()
    dur = float(out) if out.replace(".", "", 1).isdigit() else 1.0
    frames = []
    with tempfile.TemporaryDirectory() as td:
        for i in range(n):
            o = Path(td, f"f{i}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur * (i + 0.5) / n:.3f}", "-i", str(path),
                            "-frames:v", "1", str(o)], capture_output=True, stdin=subprocess.DEVNULL)
            if o.exists():
                with Image.open(o) as im:
                    frames.append(im.convert("RGB"))
    if not frames:
        raise RuntimeError("ffmpeg read no frames")
    return frames


def score_file(path):
    if Path(path).suffix.lower() in VIDEO_EXTS:
        best = None
        frs = video_frames(path)
        for fr in frs:
            r = score_array(fr, fr.size)
            if best is None or r["score"] > best["score"]:
                best = r
        best.update(frames=len(frs), video=True)
        return best
    with Image.open(path) as im:
        frames = getattr(im, "n_frames", 1)
        best = None
        for fr in _frames(im):
            r = score_array(fr, im.size)
            if best is None or r["score"] > best["score"]:
                best = r
    best["frames"] = frames
    return best


def scan(folder, threshold=0.75, recursive=True, exclude=()):
    folder = Path(folder)
    it = folder.rglob("*") if recursive else folder.glob("*")
    ex = [Path(e).resolve() for e in exclude]
    rows = []
    for p in sorted(it):
        if not p.is_file() or p.suffix.lower() not in EXTS:
            continue
        rp = p.resolve()
        if any(e == rp or e in rp.parents for e in ex):
            continue
        try:
            r = score_file(p)
        except Exception as e:  # noqa: BLE001 - a bad file is reported, the rest finish
            r = {"score": 0.0, "kind": "error", "error": str(e)[:200]}
        r["path"] = str(p)
        r["score"] = float(r["score"])
        r["hit"] = bool(r["score"] >= threshold)
        rows.append(r)
    return rows


def cmd_pixelart(a):
    t0 = time.time()
    if a.undo:
        man = json.loads(Path(a.undo).read_text(encoding="utf-8"))
        n = 0
        for m in man["moves"]:
            src, dst = Path(m["to"]), Path(m["from"])
            if src.exists() and not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(src, dst)
                n += 1
        return {"command": "pixelart", "restored": n}
    targets = [Path(p) for p in a.paths]
    move_to = Path(a.move_to) if a.move_to else None
    rows = []
    for t in targets:
        if t.is_dir():
            rows += [dict(r, root=str(t)) for r in scan(t, a.threshold, not a.no_recursive,
                                                          [move_to] if move_to else [])]
        else:
            r = score_file(t)
            r.update(path=str(t), hit=bool(r["score"] >= a.threshold), root=str(t.parent))
            rows.append(r)
    hits = [r for r in rows if r["hit"]]
    moves = []
    if move_to:
        for r in hits:
            src = Path(r["path"])
            dst = move_to / src.relative_to(r["root"])
            if dst.exists():
                dst = Path(core.free_path(dst))
            moves.append({"from": str(src), "to": str(dst), "score": r["score"]})
        if a.apply:
            move_to.mkdir(parents=True, exist_ok=True)
            for m in moves:
                Path(m["to"]).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(m["from"], m["to"])
            man_path = move_to / "pixelart-moves.json"
            old = json.loads(man_path.read_text(encoding="utf-8"))["moves"] if man_path.exists() else []
            man_path.write_text(json.dumps({"threshold": a.threshold, "moves": old + moves}, indent=1),
                                encoding="utf-8")
    if a.report:
        Path(a.report).write_text(json.dumps(rows, indent=1), encoding="utf-8")
    summary = {"scanned": len(rows), "hits": len(hits), "errors": sum(r["kind"] == "error" for r in rows),
               "threshold": a.threshold, "moved" if a.apply else "would_move": len(moves),
               "seconds": round(time.time() - t0, 1)}
    videos = [r["path"] for r in rows if r.get("video") and not r["hit"]]
    if videos:
        summary["videos_to_look_at"] = len(videos)
    shown = hits if len(rows) > 1 else rows
    if a.json or a.json_sub:
        if a.json_sub:
            a.json = True
        return {"command": "pixelart", "summary": summary, "hits": shown, "videos": videos}
    return {"command": "pixelart", "summary": summary,
            "hits": {f"{i + 1:>4}": f"{r['score']:.2f} {r['kind']} x{r.get('scale', 1)} {r['path']}"
                     for i, r in enumerate(shown)},
            "videos (codec blur lowers scores: look by eye)": videos}


def add_commands(sub, edit=None):
    p = sub.add_parser("pixelart", help="detect pixel art (upscaled or 1x, still or animated); "
                                         "optionally move hits to a folder")
    p.add_argument("paths", nargs="+", help="files or folders (folders are walked recursively)")
    p.add_argument("--threshold", type=float, default=0.75, help="score counted as pixel art (0-1, default 0.75)")
    p.add_argument("--move-to", help="folder for the hits, subfolders kept; dry run unless --apply")
    p.add_argument("--apply", action="store_true", help="really move the files")
    p.add_argument("--undo", metavar="MANIFEST", help="move files listed in a pixelart-moves.json back")
    p.add_argument("--report", help="write every file's score and signals to this JSON file")
    p.add_argument("--no-recursive", action="store_true")
    p.add_argument("--json", dest="json_sub", action="store_true", help="print JSON")
    p.set_defaults(fn=cmd_pixelart)


core.EXTRA_COMMANDS.append(add_commands)
core.DOCTOR_GROUPS.append(lambda: {"pixelart": (1, "own (Pillow + NumPy)")})
