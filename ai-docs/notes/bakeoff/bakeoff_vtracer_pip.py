"""Bake off two pip versions of VTracer on the bake-off images, scored with `phw vcheck`.

python bakeoff_vtracer_pip.py <out dir> <python with 0.6.x> <python with 1.x> [photo files]
With photo files it runs only those, as photos: 1.x default, 1.x poster preset and the own tracer.
Each python needs vtracer, pillow, numpy, scipy, opencv and scikit-image. Prints one row per run and writes rows.json.
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHW = HERE.parents[2] / "scripts" / "phw.py"
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
PY = {"0.6": sys.argv[2], "1.x": sys.argv[3]}
KIND = {"logo": "logo", "icon": "icon", "lineart": "line", "photo": "photo"}
PRESET = "import sys,vtracer;c=getattr(vtracer.Config,sys.argv[3])();[setattr(c,*kv.split('=')) for kv in sys.argv[4:]];c.convert_file(sys.argv[1],sys.argv[2])"


def js(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"error": (r.stderr or r.stdout)[-300:], "rc": r.returncode}


def one(job):
    img, kind, ver, what = job
    src = Path(img) if "." in img else HERE / f"src_{img}.png"
    img = src.stem.replace("src_", "")
    svg = OUT / f"{img}_{ver}_{what}.svg"
    t = time.time()
    if what in ("vtracer", "own"):
        r = js([PY[ver], str(PHW), "--json", "trace", str(src), "-o", str(svg), "--kind", kind, "--backend", what, "--no-check"])
        svg, note = Path(r.get("output") or svg), "; ".join(r.get("notes") or []) or r.get("error")
    else:
        r = subprocess.run([PY[ver], "-c", PRESET, str(src), str(svg), what], capture_output=True, text=True)
        note = (r.stderr or "")[-200:] or None
    dt = time.time() - t
    c = js([PY[ver], str(PHW), "--json", "vcheck", str(svg), "--source", str(src), "--kind", kind]) if svg.exists() else {}
    n = c.get("counts") or {}
    return {"image": img, "version": ver, "run": what, "s": round(dt, 2), "overlap": c.get("overlap"), "pass": c.get("pass"),
            "nodes": n.get("nodes"), "paths": n.get("paths"), "colours": n.get("colours") or n.get("colors"), "fails": c.get("fails"), "note": note}


jobs = [(i, k, v, "vtracer") for i, k in KIND.items() for v in PY] + [(i, k, "1.x", "own") for i, k in KIND.items()]
jobs += [(i, k, "1.x", p) for i, k in KIND.items() for p in ("poster", "photo", "bw")]
if sys.argv[4:]:
    jobs = [(p, "photo", "1.x", w) for p in sys.argv[4:] for w in ("vtracer", "poster", "own")]
with ThreadPoolExecutor(6) as ex:
    rows = list(ex.map(one, jobs))
(OUT / "rows.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
for r in rows:
    print(f"{r['image']:8} {r['version']:4} {r['run']:8} {r['s']:6} s  overlap {r['overlap']}  pass {r['pass']}  nodes {r['nodes']}  paths {r['paths']}  colours {r['colours']}  {r['fails'] or ''} {r['note'] or ''}"[:260])
