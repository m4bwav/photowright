"""photo: tell real photographs from illustration, painting, 3D render, anime, pixel art, vector and text graphics.

Signals, in ladder order:
- rung 1 (own): camera EXIF (Make or Model plus an exposure tag) is a strong yes. Noise residual, flat-patch
  share and colour count were measured on 600 wallpapers (2026-12-17) and did not separate photos from art
  (EXIF survived in 1 of 600; the noise and colour spreads overlapped), so they are reported, not scored.
- rung 3 (local open weights): CLIP ViT-L/14 zero-shot, photo prompts against art prompts (photo_clip.py),
  run in the Python named by PHW_TORCH_PYTHON (needs torch + transformers). Without it, files with no camera
  EXIF get kind "needs-rung3" and score 0, so nothing moves on a guess.

Dry run by default; --move-to DIR --apply moves the hits (subfolders kept) and appends to DIR/photo-moves.json;
--undo puts them back.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

from . import core

EXTS = {".png", ".jpg", ".jpeg", ".jfif", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
THRESHOLD = 0.38
_CAM = (0x010F, 0x0110)                          # Make, Model
_EXPO = (0x829A, 0x829D, 0x8827, 0x920A)         # ExposureTime, FNumber, ISO, FocalLength
HELPER = Path(__file__).with_name("photo_clip.py")


def exif_camera(im):
    try:
        ex = im.getexif()
        if not ex or not any(k in ex for k in _CAM):
            return None
        sub = ex.get_ifd(0x8769)
        if not any(k in sub for k in _EXPO):
            return None
        return " ".join(str(ex.get(k, "")).strip("\x00 ") for k in _CAM).strip() or "camera"
    except Exception:  # noqa: BLE001
        return None


def own_signals(a):
    """Noise level and art cues on a 512 px centre crop (reported only; see module doc)."""
    h, w = a.shape[:2]
    y0, x0 = max(0, (h - 512) // 2), max(0, (w - 512) // 2)
    g = a[y0:y0 + 512, x0:x0 + 512].astype(np.float32).mean(axis=2)
    p = np.pad(g, 1, mode="edge")
    r = g - sum(p[i:i + g.shape[0], j:j + g.shape[1]] for i in range(3) for j in range(3)) / 9
    H, W = (g.shape[0] // 16) * 16, (g.shape[1] // 16) * 16
    if H == 0 or W == 0:
        return {"noise": 0.0, "dead_flat": 1.0}
    rs = r[:H, :W].reshape(H // 16, 16, W // 16, 16).std(axis=(1, 3))
    gm = g[:H, :W].reshape(H // 16, 16, W // 16, 16).mean(axis=(1, 3))
    ok = (gm > 6) & (gm < 249)                   # clipped patches have no noise in photos either
    if not ok.any():
        return {"noise": 0.0, "dead_flat": 1.0}
    return {"noise": round(float(np.median(rs[ok])), 2), "dead_flat": round(float((rs[ok] < 0.35).mean()), 3)}


def torch_python():
    py = os.environ.get("PHW_TORCH_PYTHON")
    if py:
        return py if Path(py).exists() else None
    try:
        import transformers  # noqa: F401
        import torch  # noqa: F401
        return sys.executable
    except Exception:  # noqa: BLE001
        return None


def clip_scores(paths, progress=None):
    """{path: score or None} from the rung 3 helper; {} when the rung is off or unavailable."""
    if core.rung_max() < 3 or not paths:
        return {}
    py = torch_python()
    if not py:
        return {}
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("\n".join(str(p) for p in paths))
        lst = f.name
    out = {}
    try:
        env = dict(os.environ, PYTHONIOENCODING="utf-8", TRANSFORMERS_VERBOSITY="error")
        err = tempfile.TemporaryFile()
        proc = subprocess.Popen([py, str(HELPER), lst], stdout=subprocess.PIPE, stderr=err,
                                text=True, encoding="utf-8", env=env)
        for line in proc.stdout:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            out[d["path"]] = d.get("clip")
            if progress and len(out) % 1000 == 0:
                progress(len(out))
        if proc.wait() != 0:                         # say why instead of silently scoring nothing
            err.seek(0)
            tail = err.read().decode("utf-8", "replace").strip().splitlines()[-1:]
            print(f"photo: rung 3 helper failed: {tail}", file=sys.stderr)
        err.close()
    finally:
        os.unlink(lst)
    return out


def score_files(paths, threshold=THRESHOLD, progress=None):
    rows, need = [], []
    for p in paths:
        r = {"path": str(p)}
        try:
            with Image.open(p) as im:
                cam = exif_camera(im)
                im.seek(0)
                im.draft("RGB", (1024, 1024))
                r.update(own_signals(np.asarray(im.convert("RGB"))))
            if cam:
                r.update(score=0.95, kind="exif", camera=cam)
            else:
                r.update(score=0.0, kind="needs-rung3")
                need.append(str(p))
        except Exception as e:  # noqa: BLE001
            r.update(score=0.0, kind="error", error=str(e)[:200])
        rows.append(r)
    cs = clip_scores(need, progress)
    for r in rows:
        if r["kind"] == "needs-rung3" and cs.get(r["path"]) is not None:
            r.update(score=cs[r["path"]], kind="clip")
    for r in rows:
        r["hit"] = bool(r["score"] >= threshold)
    return rows


def walk(folder, recursive=True, exclude=()):
    folder = Path(folder)
    ex = [Path(e).resolve() for e in exclude]
    for p in sorted(folder.rglob("*") if recursive else folder.glob("*")):
        if not p.is_file() or p.suffix.lower() not in EXTS:
            continue
        rp = p.resolve()
        if any(e == rp or e in rp.parents for e in ex):
            continue
        yield p


def cmd_photo(a):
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
        return {"command": "photo", "restored": n}
    move_to = Path(a.move_to) if a.move_to else None
    exclude = [move_to] if move_to else []
    exclude += [Path(e) for e in (a.exclude or [])]
    files = []                                       # (path, root)
    for t in map(Path, a.paths):
        if t.is_dir():
            files += [(p, t) for p in walk(t, not a.no_recursive, exclude)]
        else:
            files.append((t, t.parent))
    roots = {str(p): r for p, r in files}
    prog = (lambda n: print(f"photo: {n}/{len(files)} scored", file=sys.stderr, flush=True)) if len(files) > 2000 else None
    rows = score_files([p for p, _ in files], a.threshold, prog)
    hits = [r for r in rows if r["hit"]]
    moves = []
    if move_to:
        for r in hits:
            src = Path(r["path"])
            dst = move_to / src.relative_to(roots[r["path"]])
            if dst.exists():
                dst = Path(core.free_path(dst))
            moves.append({"from": str(src), "to": str(dst), "score": r["score"], "kind": r["kind"]})
        if a.apply:
            move_to.mkdir(parents=True, exist_ok=True)
            for m in moves:
                Path(m["to"]).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(m["from"], m["to"])
            man_path = move_to / "photo-moves.json"
            old = json.loads(man_path.read_text(encoding="utf-8"))["moves"] if man_path.exists() else []
            man_path.write_text(json.dumps({"threshold": a.threshold, "moves": old + moves}, indent=1),
                                encoding="utf-8")
    if a.report:
        Path(a.report).write_text(json.dumps(rows, indent=1), encoding="utf-8")
    unscored = sum(r["kind"] == "needs-rung3" for r in rows)
    summary = {"scanned": len(rows), "hits": len(hits), "errors": sum(r["kind"] == "error" for r in rows),
               "needs_rung3": unscored, "threshold": a.threshold,
               "moved" if a.apply else "would_move": len(moves), "seconds": round(time.time() - t0, 1)}
    if unscored:
        summary["note"] = ("no camera EXIF and no rung 3: set PHW_TORCH_PYTHON to a Python with torch + "
                           "transformers (CLIP ViT-L/14, MIT) to score these")
    shown = hits if len(rows) > 1 else rows
    if a.json_sub:
        a.json = True
        return {"command": "photo", "summary": summary, "hits": shown}
    return {"command": "photo", "summary": summary,
            "hits": {f"{i + 1:>4}": f"{r['score']:.2f} {r['kind']} {r['path']}" for i, r in enumerate(shown)}}


def add_commands(sub, edit=None):
    p = sub.add_parser("photo", help="find real photographs (vs art, renders, graphics); optionally move them")
    p.add_argument("paths", nargs="+", help="files or folders (folders are walked recursively)")
    p.add_argument("--threshold", type=float, default=THRESHOLD,
                   help=f"score counted as a photo (0-1, default {THRESHOLD})")
    p.add_argument("--move-to", help="folder for the hits, subfolders kept; dry run unless --apply")
    p.add_argument("--apply", action="store_true", help="really move the files")
    p.add_argument("--exclude", action="append", help="folder to skip (repeatable)")
    p.add_argument("--undo", metavar="MANIFEST", help="move files listed in a photo-moves.json back")
    p.add_argument("--report", help="write every file's score and signals to this JSON file")
    p.add_argument("--no-recursive", action="store_true")
    p.add_argument("--json", dest="json_sub", action="store_true", help="print JSON")
    p.set_defaults(fn=cmd_photo)


core.EXTRA_COMMANDS.append(add_commands)
core.DOCTOR_GROUPS.append(lambda: {"photo": (3 if torch_python() else 1,
                                             "CLIP ViT-L/14 via PHW_TORCH_PYTHON" if torch_python()
                                             else "own (EXIF only); rung 3 off")})
