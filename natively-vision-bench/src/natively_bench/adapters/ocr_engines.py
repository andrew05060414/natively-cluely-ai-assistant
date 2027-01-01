"""Non-generative OCR adapters: Apple Vision (Swift), Tesseract 5 (CLI), PP-OCR (ONNX Runtime).

All return native line data: [{text, bbox:[x0,y0,x1,y1] original px top-left, confidence, words?}].
No structure/semantics are produced here; the separately named layout parser does that.
"""
from __future__ import annotations
import json, os, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


class AppleVision:
    def __init__(self, cfg):
        self.cfg = cfg
        self.bin = str(ROOT / "native/apple_vision/apple_vision_ocr")

    def load(self):
        self.p = subprocess.Popen([self.bin], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        assert json.loads(self.p.stdout.readline()).get("ready")
        # framework load happens lazily on first request; do a tiny warm request so 'load' includes it
        return {"backend": "Apple Vision VNRecognizeTextRequest rev3 (CPU/GPU/ANE scheduling by OS; not observable)",
                "level": self.cfg.get("level", "accurate"), "language_correction": self.cfg.get("correction", False)}

    def run(self, req):
        self.p.stdin.write(json.dumps({"id": req["id"], "image": req["image"], "level": self.cfg.get("level", "accurate"),
                                       "correction": self.cfg.get("correction", False), "words": True}) + "\n")
        self.p.stdin.flush()
        r = json.loads(self.p.stdout.readline())
        if "error" in r:
            raise RuntimeError(r["error"])
        lines = [{"text": l["text"], "bbox": l["bbox"], "confidence": l["confidence"], "words": l.get("words")} for l in r["lines"]]
        return {"lines": lines, "raw_text": "\n".join(l["text"] for l in lines), "timings_ms": {"inference": r["timings_ms"]["recognize"], "image_io": r["timings_ms"]["image_io"]},
                "native": {"n_lines": len(lines), "config": r.get("config")}}

    def close(self):
        self.p.stdin.close(); self.p.wait(timeout=5)


class Tesseract:
    def __init__(self, cfg):
        self.cfg = cfg

    def load(self):
        v = subprocess.run(["tesseract", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
        return {"backend": v + " (CPU, LSTM, eng.traineddata from Homebrew)", "psm": self.cfg.get("psm", 3)}

    def run(self, req):
        t0 = time.perf_counter()
        r = subprocess.run(["tesseract", req["image"], "stdout", "--psm", str(self.cfg.get("psm", 3)), "-l", "eng",
                            "-c", "preserve_interword_spaces=1", "tsv"], capture_output=True, text=True, timeout=300)
        t1 = time.perf_counter()
        rows = [l.split("\t") for l in r.stdout.splitlines()[1:]]
        lines = {}
        for row in rows:
            if len(row) < 12 or row[0] != "5":
                continue
            key = (int(row[2]), int(row[3]), int(row[4]))
            x, y, w, h, conf, text = int(row[6]), int(row[7]), int(row[8]), int(row[9]), float(row[10]), row[11]
            L = lines.setdefault(key, {"words": [], "conf": []})
            L["words"].append({"text": text, "bbox": [x, y, x + w, y + h]})
            L["conf"].append(conf)
        out = []
        for key in sorted(lines):
            L = lines[key]
            ws = L["words"]
            # rebuild spacing from geometry: preserve gaps (Tesseract collapses multiple spaces)
            text = ws[0]["text"]
            cw = max(1.0, sum((w["bbox"][2] - w["bbox"][0]) / max(1, len(w["text"])) for w in ws) / len(ws))
            for a, b in zip(ws, ws[1:]):
                gap = b["bbox"][0] - a["bbox"][2]
                text += " " * max(1, round(gap / cw)) + b["text"]
            bb = [min(w["bbox"][0] for w in ws), min(w["bbox"][1] for w in ws), max(w["bbox"][2] for w in ws), max(w["bbox"][3] for w in ws)]
            out.append({"text": text, "bbox": bb, "confidence": sum(L["conf"]) / len(L["conf"]) / 100.0, "words": ws})
        return {"lines": out, "raw_text": "\n".join(l["text"] for l in out), "timings_ms": {"inference": (t1 - t0) * 1000},
                "native": {"n_lines": len(out), "psm": self.cfg.get("psm", 3)}}

    def close(self):
        pass


class PPOCR:
    """PP-OCR det (DB) + rec (CTC) on ONNX Runtime CPU. Full pipeline incl. postprocessing.
    Parameters (thresholds, dictionary, rec shape) are read from the official inference.yml."""

    def __init__(self, cfg):
        self.cfg = cfg

    def load(self):
        import onnxruntime as ort, yaml, numpy as np
        from huggingface_hub import snapshot_download
        det_dir = snapshot_download(self.cfg["det_repo"], revision=self.cfg.get("det_rev"), allow_patterns=["inference.onnx", "inference.yml"])
        rec_dir = snapshot_download(self.cfg["rec_repo"], revision=self.cfg.get("rec_rev"), allow_patterns=["inference.onnx", "inference.yml"])
        so = ort.SessionOptions(); so.intra_op_num_threads = self.cfg.get("threads", 4)
        prov = self.cfg.get("providers", ["CPUExecutionProvider"])
        self.det = ort.InferenceSession(f"{det_dir}/inference.onnx", so, providers=prov)
        self.rec = ort.InferenceSession(f"{rec_dir}/inference.onnx", so, providers=prov)
        dy = yaml.safe_load(open(f"{det_dir}/inference.yml")); ry = yaml.safe_load(open(f"{rec_dir}/inference.yml"))
        pp = dy.get("PostProcess", {})
        self.thresh, self.box_thresh, self.unclip = pp.get("thresh", .3), pp.get("box_thresh", .6), pp.get("unclip_ratio", 1.5)
        chars = ry.get("PostProcess", {}).get("character_dict") or []
        self.chars = ["blank"] + list(chars) + [" "]
        shape = [3, 48, 320]
        for op in ry.get("PreProcess", {}).get("transform_ops", []):
            if "RecResizeImg" in op:
                shape = op["RecResizeImg"]["image_shape"]
        self.rec_h = shape[1]
        self.limit_side = self.cfg.get("limit_side", 1920)
        self.np = np
        return {"backend": f"onnxruntime {ort.__version__} {self.det.get_providers()}", "det": self.cfg["det_repo"], "rec": self.cfg["rec_repo"],
                "det_post": pp, "dict_size": len(self.chars), "rec_height": self.rec_h, "limit_side": self.limit_side,
                "providers_actual": self.det.get_providers()}

    def _det(self, img):
        import cv2, pyclipper
        np = self.np
        h, w = img.shape[:2]
        s = min(1.0, self.limit_side / max(h, w))
        nh, nw = max(32, int(round(h * s / 32) * 32)), max(32, int(round(w * s / 32) * 32))
        x = cv2.resize(img, (nw, nh)).astype("float32") / 255.0
        x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
        x = x.transpose(2, 0, 1)[None].astype("float32")
        pred = self.det.run(None, {self.det.get_inputs()[0].name: x})[0][0, 0]
        mask = (pred > self.thresh).astype("uint8")
        cnts, _ = cv2.findContours(mask * 255, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        boxes = []
        for c in cnts[:3000]:
            if cv2.contourArea(c) < 6:
                continue
            rect = cv2.minAreaRect(c)
            pts = cv2.boxPoints(rect)
            # box score
            xs, ys = np.clip(pts[:, 0], 0, nw - 1), np.clip(pts[:, 1], 0, nh - 1)
            x0, x1, y0, y1 = int(xs.min()), int(np.ceil(xs.max())), int(ys.min()), int(np.ceil(ys.max()))
            m = np.zeros((y1 - y0 + 1, x1 - x0 + 1), "uint8")
            cv2.fillPoly(m, [(pts - [x0, y0]).astype("int32")], 1)
            score = cv2.mean(pred[y0:y1 + 1, x0:x1 + 1], m)[0]
            if score < self.box_thresh:
                continue
            poly = pts
            area, peri = cv2.contourArea(poly.astype("float32")), cv2.arcLength(poly.astype("float32"), True)
            if peri <= 0:
                continue
            d = area * self.unclip / peri
            off = pyclipper.PyclipperOffset(); off.AddPath(poly.astype("int64").tolist(), pyclipper.JT_ROUND, pyclipper.ET_CLOSEDPOLYGON)
            ex = off.Execute(d)
            if not ex:
                continue
            ex = np.array(ex[0], "float32")
            r2 = cv2.minAreaRect(ex)
            if min(r2[1]) < 3:
                continue
            b = cv2.boxPoints(r2)
            b[:, 0] = np.clip(b[:, 0] * w / nw, 0, w); b[:, 1] = np.clip(b[:, 1] * h / nh, 0, h)
            boxes.append((b, score))
        return boxes

    def _crop(self, img, b):
        import cv2
        np = self.np
        # order points: tl, tr, br, bl
        s = b.sum(1); d = np.diff(b, axis=1).ravel()
        tl, br, tr, bl = b[np.argmin(s)], b[np.argmax(s)], b[np.argmin(d)], b[np.argmax(d)]
        W = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))); H = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
        if W < 2 or H < 2:
            return None
        M = cv2.getPerspectiveTransform(np.array([tl, tr, br, bl], "float32"), np.array([[0, 0], [W, 0], [W, H], [0, H]], "float32"))
        return cv2.warpPerspective(img, M, (W, H), borderMode=cv2.BORDER_REPLICATE)

    def _rec(self, crops):
        import cv2
        np = self.np
        out = []
        order = sorted(range(len(crops)), key=lambda i: crops[i].shape[1] / crops[i].shape[0])
        res = [None] * len(crops)
        bs = 8
        for k in range(0, len(order), bs):
            idx = order[k:k + bs]
            maxr = max(crops[i].shape[1] / crops[i].shape[0] for i in idx)
            Wt = min(3200, max(32, int(self.rec_h * maxr)))
            batch = np.zeros((len(idx), 3, self.rec_h, Wt), "float32")
            for j, i in enumerate(idx):
                c = crops[i]
                rw = min(Wt, max(1, int(self.rec_h * c.shape[1] / c.shape[0])))
                x = cv2.resize(c, (rw, self.rec_h)).astype("float32") / 255.0
                x = (x - 0.5) / 0.5
                batch[j, :, :, :rw] = x.transpose(2, 0, 1)
            pr = self.rec.run(None, {self.rec.get_inputs()[0].name: batch})[0]
            for j, i in enumerate(idx):
                p = pr[j]; ids = p.argmax(1); conf = p.max(1)
                txt, cs, last = [], [], -1
                for t, (c, v) in enumerate(zip(ids, conf)):
                    if c != last and c != 0 and c < len(self.chars):
                        txt.append(self.chars[c]); cs.append(float(v))
                    last = c
                res[i] = ("".join(txt), float(np.mean(cs)) if cs else 0.0)
        return res

    def run(self, req):
        import cv2
        t0 = time.perf_counter()
        img = cv2.imread(req["image"], cv2.IMREAD_COLOR)
        if img.ndim == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        t1 = time.perf_counter()
        boxes = self._det(img)
        t2 = time.perf_counter()
        crops, keep = [], []
        for b, sc in boxes:
            c = self._crop(img, b)
            if c is not None:
                crops.append(c); keep.append((b, sc))
        recs = self._rec(crops) if crops else []
        t3 = time.perf_counter()
        lines = []
        for (b, sc), (txt, conf) in zip(keep, recs):
            if not txt.strip():
                continue
            bb = [float(b[:, 0].min()), float(b[:, 1].min()), float(b[:, 0].max()), float(b[:, 1].max())]
            lines.append({"text": txt, "bbox": bb, "confidence": conf, "det_score": float(sc)})
        lines.sort(key=lambda l: (round(l["bbox"][1] / 8), l["bbox"][0]))
        return {"lines": lines, "raw_text": "\n".join(l["text"] for l in lines),
                "timings_ms": {"image_io": (t1 - t0) * 1000, "det": (t2 - t1) * 1000, "rec": (t3 - t2) * 1000, "inference": (t3 - t1) * 1000},
                "native": {"n_boxes": len(boxes), "n_lines": len(lines)}}

    def close(self):
        pass


def Adapter(cfg):
    return {"apple_vision": AppleVision, "tesseract": Tesseract, "ppocr": PPOCR}[cfg["engine"]](cfg)
