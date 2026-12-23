"""A queued job outlives a slow answer: phw against a stand-in ComfyUI on this computer that is slow, silent, drops
connections, restarts or goes away. No model, and no real waiting but for the "slow" case (CUT seconds a request)."""
import contextlib
import io
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import phw  # noqa: E402
from phw import comfy, core  # noqa: E402

CUT, LATE, urlopen = 0.25, 599, urllib.request.urlopen
NAMES = [v for v in vars(comfy).values() if isinstance(v, str)] + list(comfy.SEEDVR2.values())
INPUTS = "bg_removal_name model_name model unet_name lora_name clip_name vae_name ckpt_name model_path".split()


class Stand(ThreadingHTTPServer):
    """The part of ComfyUI phw uses. faults["GET /history/"] = ["late", "drop", 502, ...]: one per request, then well.
    slow: does the work, answers after phw hung up. late: the same without the wait (quick() makes it a timeout).
    drop: does the work, closes without an answer. lose: closes, work not done. A job counts the looks at it: the
    server shows it after `shows` of them, starts it `starts` later and is done at `ends`."""
    daemon_threads = True
    handle_error = lambda *a: None      # phw hung up on a slow answer: expected here  # noqa: E731

    def __init__(self, faults=None, starts=0, ends=2, legacy=False, shows=0, size=(48, 40)):
        super().__init__(("127.0.0.1", 0), Handler)
        self.faults, self.starts, self.ends, self.legacy, self.shows = faults or {}, starts, ends, legacy, shows
        self.jobs, self.others, self.calls, self.stop = [], [], [], threading.Event()
        Image.new("RGBA", size, (200, 90, 40, 200)).save(buf := io.BytesIO(), "PNG")
        self.png = buf.getvalue()
        threading.Thread(target=self.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()

    def state(self, j):
        n = j["looks"] - self.shows
        return "hidden" if n < 0 else "pending" if n < self.starts else "running" if n < self.ends else "done"

    def answer(self, verb, path, body):
        if path == "/prompt":
            d = json.loads(body)
            pid = "server-made" if self.legacy else d.get("prompt_id", "server-made")
            self.jobs.append({"id": pid, "looks": 0, "item": [1, pid, d["prompt"], {"client_id": d["client_id"]}, []]})
            return {"prompt_id": pid, "number": 1, "node_errors": {}}
        if verb + path == "POST/queue":
            self.jobs = [j for j in self.jobs if j["id"] not in json.loads(body)["delete"] or self.state(j) != "pending"]
            return b""      # the real one answers 200 with an empty body
        for j in self.jobs:
            j["looks"] += path in ("/queue", "/history/" + j["id"])
        if path == "/queue":
            q = {s: [j["item"] for j in self.jobs if self.state(j) == s] for s in ("running", "pending")}
            return {"queue_running": q["running"], "queue_pending": q["pending"] + self.others}
        if path.startswith("/history"):
            return {j["id"]: {"prompt": j["item"], "status": {"status_str": "success", "completed": True},
                              "outputs": {"out": {"images": [{"filename": "a.png", "type": "temp"}] * 2}}}
                    for j in self.jobs if self.state(j) == "done" and path in ("/history/" + j["id"], "/history?max_items=20")}
        if path.startswith("/object_info/"):
            return {path[13:]: {"input": {"required": {i: [NAMES] for i in INPUTS}}}}
        return {"name": "up.png"} if path.startswith("/upload") else self.png if path.startswith("/view") else {}


class Handler(BaseHTTPRequestHandler):
    log_message = lambda *a: None       # noqa: E731

    def do_GET(self):
        s, call = self.server, f"{self.command} {self.path}"
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        s.calls.append(call)
        fault = next((f.pop(0) for k, f in s.faults.items() if call.startswith(k) and f), None)
        r = None if fault == "lose" else s.answer(self.command, self.path, body)
        if fault == "slow":
            s.stop.wait(4 * CUT)
        if fault in ("drop", "lose"):
            return
        self.send_response(LATE if fault == "late" else fault if isinstance(fault, int) else 200)
        self.end_headers()
        self.wfile.write(r if isinstance(r, bytes) else json.dumps(r).encode())

    do_POST = do_GET


class SlowServer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d, self.src = Path(tmp.name), Path(tmp.name) / "p.png"
        Image.fromarray(np.random.default_rng(3).integers(0, 255, (40, 48, 3), np.uint8)).save(self.src)
        self.dead = self.cut = False
        for p in (mock.patch.dict(os.environ, {"PHW_RUNG_MAX": "9", "PHW_COMFY_WAIT": "20"}),
                  mock.patch.object(comfy.urllib.request, "urlopen", self.quick),
                  mock.patch.object(comfy.time, "sleep", lambda s: threading.Event().wait(0.01)),
                  mock.patch.object(comfy, "GRACE", 0.5, create=True)):
            p.start()
            self.addCleanup(p.stop)

    def quick(self, req, timeout=None):
        if self.dead:
            raise urllib.error.URLError(ConnectionRefusedError("refused"))
        try:
            return urlopen(req, timeout=CUT if self.cut else timeout)
        except urllib.error.HTTPError as e:
            if e.code != LATE:
                raise
            raise TimeoutError("timed out")

    def stand(self, *a, **k):
        s = Stand(*a, **k)
        self.addCleanup(lambda: (s.stop.set(), s.shutdown(), s.server_close()))
        os.environ["PHW_COMFY_URL"] = f"http://127.0.0.1:{s.server_port}"
        return s

    def run_phw(self, *args, **env):
        with contextlib.redirect_stderr(io.StringIO()), mock.patch.dict(os.environ, env):
            return phw.main([str(x) for x in args])[1]

    def decompose(self, **env):
        return self.run_phw("decompose", self.src, "--layers", 2, "-o", self.d / "s.ora", **env)

    def good(self, r, s):
        self.assertEqual((r["rung"], len(s.jobs)), (3, 1), r.get("notes"))      # the model's result, queued only once
        self.assertNotIn("fell_back", r)

    def bad(self, r, s, *words):
        self.assertEqual((r["rung"], len(r.get("fell_back", []))), (1, 1), r["notes"])
        for w in words:
            self.assertIn(w, r["fell_back"][0])
        self.assertFalse([c for c in s.calls if "interrupt" in c])

    def test_one_bad_answer_does_not_lose_the_job(self):
        for name, faults in (("slow", {"POST /prompt": ["slow"], "GET /history": ["slow"] * 4}),
                             ("late submit", {"POST /prompt": ["late"]}), ("dropped submit", {"POST /prompt": ["drop"]}),
                             ("a proxy gave up on the submit", {"POST /prompt": [504]}),
                             ("late history", {"GET /history": ["late"] * 4}),
                             ("dropped history", {"GET /history": ["drop", 502, "drop"]}),
                             ("dropped picture", {"GET /view": ["drop"]})):
            for legacy in (False, True):    # an older ComfyUI ignores the id phw sends and makes its own
                with self.subTest(name, legacy=legacy):
                    self.cut = name == "slow"
                    s = self.stand({k: list(v) for k, v in faults.items()}, legacy=legacy, ends=len(name) % 3)
                    self.good(self.decompose(), s)

    def test_a_stalled_server_queues_the_job_late(self):
        s = self.stand({"POST /prompt": ["late"]}, shows=5, ends=3)
        self.good(self.decompose(), s)

    def test_every_model_command(self):
        rect = ("--rect", "10,10,12,12")
        for k, cmd in ((1, ("cutout", "--model", "birefnet")), (1, ("fill", "--model", "lama", *rect)),
                       (1, ("remove", "--model", "lama", *rect)), (1, ("select", "--text", "box")),
                       (1, ("fill", "--model", "qwen-edit", "--prompt", "grass", *rect)), (1, ("relight", "--prompt", "sun")),
                       (2, ("upscale", "--method", "seedvr2", "--scale", 2)), (2, ("upscale", "--method", "realesrgan", "--scale", 2))):
            with self.subTest(cmd=cmd):
                s = self.stand({"POST /prompt": ["late"], "GET /history": ["late"] * 4}, size=(48 * k, 40 * k))
                self.good(self.run_phw(cmd[0], self.src, *cmd[1:], "-o", self.d / "o.png"), s)

    def test_time_is_up(self):
        s = self.stand({"GET /history": ["late"] * 9999}, ends=9999)
        self.bad(self.decompose(PHW_COMFY_WAIT="0.3"), s, s.jobs[0]["id"], "/history/", "could not look or remove it")
        s = self.stand(ends=9999)
        self.bad(self.decompose(PHW_COMFY_WAIT="0.3"), s, s.jobs[0]["id"], "still running and was not removed", "/history/")
        with self.assertRaises(SystemExit) as cm:       # no other method reads text: it stops, and names the job too
            self.run_phw("select", self.src, "--text", "box", "-o", self.d / "m.png", PHW_COMFY_WAIT="0.2")
        self.assertIn(s.jobs[1]["id"], str(cm.exception))
        s = self.stand({"GET /view": ["drop"] * 9})     # done, but its picture does not come
        self.bad(self.decompose(), s, s.jobs[0]["id"], "is done", "/view?")

    def test_time_is_up_before_the_job_started(self):
        s = self.stand(starts=9999)
        s.others = [[0, "someone-else", {}, {"client_id": "x"}, []]]
        self.bad(self.decompose(PHW_COMFY_WAIT="0.3", PHW_COMFY_MAX_AHEAD="1"), s, "removed from the queue", "0.3 s")
        self.assertEqual((s.jobs, len(s.others)), ([], 1))      # its own job only
        s.others, s.starts = [], 0
        self.good(self.decompose(), s)                          # and the next call is not refused as busy

    def test_a_lost_job_ends_the_wait(self):
        s = self.stand({"POST /prompt": ["lose"]})
        self.bad(self.decompose(), s, "did not reach ComfyUI")
        self.assertEqual(s.calls.count("POST /prompt"), 1)
        for name, word in (("restart", "no longer knows"), ("dead", "went away")):
            s = self.stand(ends=9999)

            def hit(verb, path, body, real=s.answer):
                r = real(verb, path, body)
                if s.jobs and s.jobs[0]["looks"] > 3:
                    s.jobs, self.dead = [], name == "dead"
                return r
            s.answer = hit
            self.bad(self.decompose(), s, word)

    def test_the_fallback_is_on_stderr_and_in_batch(self):
        self.dead, rec, src = True, self.d / "r.json", self.d / "in"
        with contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(io.StringIO()) as out:
            core.cli(["--json", "cutout", str(self.src), "--model", "birefnet", "-o", str(self.d / "c.png"), "--recipe", str(rec)])
        self.assertIn("unreachable", json.loads(out.getvalue())["fell_back"][0])
        self.assertIn("warning: fell back: ComfyUI server unreachable", err.getvalue())
        src.mkdir()
        self.src.rename(src / "p.png")
        r = self.run_phw("batch", rec, src, "--apply", "--out", self.d / "out")
        self.assertIn("p.png: ComfyUI server unreachable", r["fell_back"][0])


if __name__ == "__main__":
    unittest.main()
