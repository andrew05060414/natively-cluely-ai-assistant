"""Cactus Mirage (cactus-compute SDK, native libcactus engine). describe(sections=["text","regions","scene"]).

Engine options (found in libcactus 4.1.4 strings, probed 2026-11-23; not in the public docs):
dense_text (bool), text_conf, max_text_lines, max_tokens, keyword_bias, conf, iou, nms, max_objects;
sections: text, scene, objects, regions, relations, events, reasoning. The default text mode returns only
a handful of high-confidence lines on a screenshot; dense_text=true is the document/screen mode.

Observed (probe 2026-11-22): text boxes are on a 0..1000 normalised grid in both axes and the
image is downscaled internally, so small code text is degraded. 'tiles' > 1 runs the model on an
overlapping grid of crops (each <= tile_px on its long side) and maps boxes back; duplicate lines
in overlaps are dropped by IoU. Engine/weights are SHA-256-pinned by the SDK; telemetry disabled
via CACTUS_TELEMETRY=0 / DO_NOT_TRACK=1 in the worker env.
"""
from __future__ import annotations
import math, time


def _iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0


class Adapter:
    def __init__(self, cfg):
        self.cfg = cfg
        self._p = cfg

    def load(self):
        import cactus
        from cactus.agent import fetch
        t0 = time.perf_counter()
        self.m = cactus.Mirage()
        return {"backend": f"cactus-compute {getattr(cactus, '__version__', '?')} engine {fetch.ENGINE_VERSION} ({fetch.ENGINE_REVISION[:8]}), CPU engine (libcactus)",
                "weights_revision": fetch.MODEL_REVISIONS[fetch.MIRAGE], "weights_sha256": fetch.MODEL_SHA256[fetch.MIRAGE][:16],
                "load_s": time.perf_counter() - t0, "tile_px": self.cfg.get("tile_px"), "telemetry": "disabled",
                "engine_options": {k: self.cfg.get(k) for k in self.ENGINE_OPTS if self.cfg.get(k) is not None}}

    ENGINE_OPTS = ("dense_text", "text_conf", "max_text_lines", "max_tokens", "keyword_bias", "conf")

    def _describe(self, im, sections):
        opts = {"sections": sections, **{k: self._p[k] for k in self.ENGINE_OPTS if self._p.get(k) is not None}}
        out = self.m.describe(im, options=opts)
        W, H = im.size
        lines = []
        for t in out.get("text") or []:
            b = t.get("bbox") or [0, 0, 0, 0]
            lines.append({"text": t.get("string", ""), "bbox": [b[0] * W / 1000, b[1] * H / 1000, b[2] * W / 1000, b[3] * H / 1000],
                          "confidence": t.get("score")})
        return out, lines

    def run(self, req):
        from PIL import Image
        params = {**self.cfg, **(req.get("params") or {})}
        self._p = params
        sections = params.get("sections") or ["text", "regions", "scene"]
        t0 = time.perf_counter()
        im = Image.open(req["image"]).convert("RGB")
        t1 = time.perf_counter()
        tile = params.get("tile_px")
        native = {}
        if not tile:
            native, lines = self._describe(im, sections)
            ntiles = 1
        else:
            W, H = im.size
            nx, ny = max(1, math.ceil(W / tile)), max(1, math.ceil(H / tile))
            tw, th = W / nx, H / ny
            ov = 0.08
            lines = []
            for j in range(ny):
                for i in range(nx):
                    x0 = max(0, int(i * tw - ov * tw)); y0 = max(0, int(j * th - ov * th))
                    x1 = min(W, int((i + 1) * tw + ov * tw)); y1 = min(H, int((j + 1) * th + ov * th))
                    o, ls = self._describe(im.crop((x0, y0, x1, y1)), ["text"] if (i or j) else sections)
                    if not (i or j):
                        native = {k: v for k, v in o.items() if k != "text"}
                    for l in ls:
                        b = l["bbox"]; l["bbox"] = [b[0] + x0, b[1] + y0, b[2] + x0, b[3] + y0]
                        if any(_iou(l["bbox"], k["bbox"]) > 0.5 for k in lines):
                            continue
                        lines.append(l)
            ntiles = nx * ny
        t2 = time.perf_counter()
        lines.sort(key=lambda l: (round(l["bbox"][1] / 12), l["bbox"][0]))
        return {"lines": lines, "raw_text": "\n".join(l["text"] for l in lines),
                "native": {k: v for k, v in native.items() if k in ("scene", "regions")},
                "timings_ms": {"image_io": (t1 - t0) * 1000, "inference": (t2 - t1) * 1000}, "tiles": ntiles}

    def close(self):
        pass
