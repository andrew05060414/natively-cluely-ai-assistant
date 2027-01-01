"""MiniCPM-OCR Jev as an optional local quality gate (classification head, no text generation).

Engine: Homebrew llama-server + openbmb/MiniCPM-OCR-Jev-gguf (Q8_0 + mmproj-model-f16), endpoint
/v1/systemone (body shape copied from the reviewed SDK backend, sdk/jev_score/backends/llamacpp_backend.py:
state=candidate text, files=[original crop, render of candidate], questions.consistency choice {0,1}).
Render: we supply the render image (SDK "score service" path). Our renderer is Playwright Chromium
with Menlo (code) / Helvetica (text) on white, so absolute scores are NOT comparable with the published
scale (the vendor says so for non-reference renderers); we only use them after calibrating on dev.
Sanity: the three bundled vendor cases are scored with the vendor's own reference renders first.

Per screenshot: regions from layoutv1 over OCR engine A's lines (run-time information only); every
region with >= 2 rows is cropped and scored; image score = min region score (code regions only when
the image has any). Risk = 1 - score. Threshold chosen on dev (false-accept <= 5%), reported on holdout.
"""
from __future__ import annotations
import base64, html, io, json, os, socket, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path
from PIL import Image

from ..paths import RUNS, DATA_ROOT, DATASET, child_env
from ..layout import structure
from ..score import gt
from ..aggregate import load_metrics
from .router import unacceptable, _raw

REPO, REV = "openbmb/MiniCPM-OCR-Jev-gguf", None
EX = "https://raw.githubusercontent.com/OpenBMB/MiniCPM-OCR/main/scripts/minicpm-ocr-jev/examples"


def _free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def fetch_weights(quant="Q8_0"):
    from huggingface_hub import hf_hub_download, HfApi
    files = [f.rfilename for f in HfApi().model_info(REPO, files_metadata=False).siblings]
    lm = next(f for f in files if f.endswith(".gguf") and quant in f and "mmproj" not in f)
    mm = next(f for f in files if "mmproj" in f)
    info = HfApi().model_info(REPO)
    return hf_hub_download(REPO, lm, revision=info.sha), hf_hub_download(REPO, mm, revision=info.sha), info.sha, lm


class Engine:
    def __init__(self, quant="Q8_0"):
        self.lm, self.mm, self.sha, self.lm_name = fetch_weights(quant)
        self.port = _free_port()
        log = open(RUNS / "main" / "logs" / "jev_llama_server.log", "w")
        self.p = subprocess.Popen(["llama-server", "-m", self.lm, "--mmproj", self.mm, "-ngl", "99", "-c", "16384", "--host", "127.0.0.1",
                                   "--port", str(self.port), "--no-webui", "-np", "1"], stdout=log, stderr=subprocess.STDOUT, env=child_env())
        t0 = time.time()
        while time.time() - t0 < 300:
            try:
                if json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=2).read()).get("status") == "ok":
                    break
            except Exception:
                time.sleep(1)
        self.load_s = time.time() - t0

    def score(self, text, orig_png: bytes, render_png: bytes):
        du = lambda b: "data:image/png;base64," + base64.b64encode(b).decode()
        body = {"state": text, "files": [du(orig_png), du(render_png)], "questions": {"consistency": {"type": "choice", "criteria": {"0": None, "1": None}}}}
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/v1/systemone", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        t = time.perf_counter()
        r = json.loads(urllib.request.urlopen(req, timeout=120).read())
        return float(r["answers"]["consistency"]["probabilities"]["1"]), (time.perf_counter() - t) * 1000

    def close(self):
        self.p.terminate(); self.p.wait(10)


class Renderer:
    def __init__(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.restarts = 0
        self._launch()

    def _launch(self):
        # A headless page left idle for ~60 s (while llama-server loads) stops producing screenshots, even with
        # the anti-throttling flags. The caller therefore starts the renderer after the model is up, and a
        # stalled render relaunches the browser once.
        args = ["--disable-gpu", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows"]
        # --disable-gpu: llama-server saturates Metal while scoring; Chrome's GPU compositor then starves and
        # screenshots stall. Software rendering is enough for a white page of text.
        try:
            self.b = self.pw.chromium.launch(args=args)
            self.browser = "playwright-chromium"
        except Exception:
            # no bundled Chromium downloaded: use the installed Google Chrome (headless, no network needed)
            self.b = self.pw.chromium.launch(channel="chrome", args=args)
            self.browser = "google-chrome (channel=chrome)"
        self.pg = self.b.new_page(device_scale_factor=1)

    def render(self, text, code: bool, width_px: int, font_px: int):
        try:
            return self._render(text, code, width_px, font_px)
        except Exception as e:
            if "Timeout" not in type(e).__name__:
                raise
            self.restarts += 1
            try:
                self.b.close()
            except Exception:
                pass
            self._launch()
            return self._render(text, code, width_px, font_px)

    def _render(self, text, code: bool, width_px: int, font_px: int):
        fam = "Menlo, monospace" if code else "Helvetica, Arial, sans-serif"
        self.pg.set_viewport_size({"width": max(64, int(width_px)), "height": 64})
        self.pg.set_content(f"<html><body style='margin:0;background:#fff'><pre id=t style='margin:6px;font:{font_px}px/{round(font_px*1.4)}px {fam};color:#000;white-space:pre-wrap'>{html.escape(text)}</pre></body></html>")
        # clipped page screenshot: element screenshots can hang on "waiting for element to be stable" under
        # installed Chrome in headless mode; the page is static, so a clip of its bounding box is equivalent
        box = self.pg.locator("#t").bounding_box()
        h = int(box["y"] + box["height"] + 8)
        self.pg.set_viewport_size({"width": max(64, int(width_px)), "height": max(64, h)})
        box = self.pg.locator("#t").bounding_box()
        return self.pg.screenshot(clip=box, animations="disabled", timeout=8000)

    def close(self):
        self.b.close(); self.pw.stop()


def vendor_sanity(eng):
    out = {}
    d = DATA_ROOT / "jev_examples"; d.mkdir(exist_ok=True)
    for name in ("01_text_putnam", "02_formula_putnam", "03_table_gb_standard"):
        for f in ("case.json", "block.png", "reference_render.png"):
            p = d / name / f; p.parent.mkdir(exist_ok=True)
            if not p.exists():
                try:
                    p.write_bytes(urllib.request.urlopen(f"{EX}/{name}/{f}", timeout=30).read())
                except urllib.error.URLError:
                    # python.org builds ship without CA certs; curl uses the system trust store
                    subprocess.run(["curl", "-fsSL", "--max-time", "60", "-o", str(p), f"{EX}/{name}/{f}"], check=True)
        c = json.loads((d / name / "case.json").read_text())
        role = c["reference_render_of"]
        text = next(x["text"] for x in c["candidates"] if x["role"] == role)
        s, ms = eng.score(text, (d / name / "block.png").read_bytes(), (d / name / "reference_render.png").read_bytes())
        out[name] = {"ours": s, "vendor_observed": c["observed_prob_yes"][role], "ms": ms}
    return out


def png(im):
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


render_failures: list = []


def score_images(eng, rnd, A, ids):
    ra = _raw("main", A, "ocr")
    rows = {}
    for i in ids:
        if i not in ra:
            continue
        g = gt(i); W, H = g["image"]["width"], g["image"]["height"]
        st = structure(ra[i].get("lines") or [], W, H)
        regs = [r for r in st["blocks"] if r["text"].count("\n") >= 1]
        code = [r for r in regs if r["type"] == "code_editor"]
        use = code or regs
        im = Image.open(DATASET / "images" / g["image"]["file"]).convert("RGB")
        sc, ms_tot = [], 0.0
        for r in use[:6]:
            x0, y0, x1, y1 = [int(v) for v in r["bbox"]]
            pad = 6
            crop = im.crop((max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)))
            nrows = r["text"].count("\n") + 1
            fpx = max(10, min(28, int((y1 - y0) / nrows / 1.4)))
            t0 = time.perf_counter()
            try:
                rend = rnd.render(r["text"], r["type"] == "code_editor", crop.width, fpx)
            except Exception as e:
                render_failures.append({"image_id": i, "error": f"{type(e).__name__}"})
                continue
            s, ms = eng.score(r["text"], png(crop), rend)
            ms_tot += ms + (time.perf_counter() - t0) * 1000 - ms
            sc.append(s)
        rows[i] = {"score": min(sc) if sc else None, "n_regions": len(sc), "ms": ms_tot}
    return rows


def evaluate(A="applevision_accurate", set_ids=None):
    mets = {m["image_id"]: m for m in load_metrics("main") if m["config_id"] == A and m["task"] == "ocr"}
    eng = Engine(); rnd = None
    try:
        vs = vendor_sanity(eng)
        rnd = Renderer()  # after the model is loaded (an idle headless page stalls)
        res = {"engine": {"repo": REPO, "sha": eng.sha, "file": eng.lm_name, "load_s": eng.load_s}, "vendor_sanity": vs, "A": A, "renderer": rnd.browser}
        ids = [i for i in (set_ids or mets) if i in mets]
        S = score_images(eng, rnd, A, ids)
        res["renderer_restarts"] = rnd.restarts
        res["render_failures"] = render_failures
    finally:
        if rnd:
            rnd.close()
        eng.close()
    from ..metrics.stats import latency_summary
    rows = [(i, S[i]["score"], unacceptable(mets[i]), gt(i)["split"]) for i in S if S[i]["score"] is not None]
    def auroc(pairs):
        pos = [s for s, y in pairs if y == 1]; neg = [s for s, y in pairs if y == 0]
        if not pos or not neg:
            return None
        # risk = 1 - score; AUROC of risk predicting unacceptable
        return sum((1 - p > 1 - n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))
    out = {}
    for sp in ("dev", "holdout"):
        pr = [(s, y) for _, s, y, k in rows if k == sp]
        out[sp] = {"n": len(pr), "auroc_risk": auroc(pr), "base_unacceptable": sum(y for _, y in pr) / len(pr) if pr else None}
    dev = [(s, y) for _, s, y, k in rows if k == "dev"]
    def at(pr, t):
        acc = [y for s, y in pr if s >= t]
        return {"coverage": len(acc) / len(pr) if pr else None, "false_accept_rate": sum(acc) / len(acc) if acc else 0.0, "accepted": len(acc), "n": len(pr)}
    cands = sorted({s for s, _ in dev} | {1.01})
    t = min((c for c in cands if at(dev, c)["false_accept_rate"] <= 0.05), default=1.01)
    hold = [(s, y) for _, s, y, k in rows if k == "holdout"]
    res.update({"auroc": out, "threshold_dev": t, "dev_at_t": at(dev, t), "holdout_at_t": at(hold, t) if hold else None,
                "latency_per_image": latency_summary([S[i]["ms"] for i in S]), "per_image": S})
    od = RUNS / "main" / "router"; od.mkdir(parents=True, exist_ok=True)
    (od / f"jev_gate_{A}.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k != "per_image"}, indent=1, default=str))
    return res


if __name__ == "__main__":
    A = sys.argv[1] if len(sys.argv) > 1 else "applevision_accurate"
    split = sys.argv[2] if len(sys.argv) > 2 else None
    ids = None
    if split:
        from ..runner import load_manifest
        ids = [r["id"] for r in load_manifest(split if split != "dev" else None, split="dev" if split == "dev" else None)]
    evaluate(A, ids)
