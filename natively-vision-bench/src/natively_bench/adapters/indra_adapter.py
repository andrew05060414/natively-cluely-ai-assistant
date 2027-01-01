"""Indra OCR (datalab-to/indra-ocr, ONNX Runtime CPU). Weights pinned by HF revision and passed as
a local model folder, so the package never downloads an unpinned copy. Output = page.lines
(Line(box, text, conf)) in reading order, mapped to the shared OCR line format."""
from __future__ import annotations
import time


class Adapter:
    def __init__(self, cfg):
        self.cfg = cfg

    def load(self):
        import indra_ocr, onnxruntime as ort
        from huggingface_hub import snapshot_download
        rev = self.cfg.get("revision", "bd02167fdf2005a19962cc15188f8496a2c87d3b")
        path = snapshot_download("datalab-to/indra-ocr", revision=rev)
        self.conv = indra_ocr.load(path=path, threads=int(self.cfg.get("threads", 4)), mode="ocr")
        return {"backend": f"indra-ocr {getattr(indra_ocr, '__version__', '?')} / onnxruntime {ort.__version__} CPU", "revision": rev, "threads": self.cfg.get("threads", 4)}

    def run(self, req):
        import cv2
        t0 = time.perf_counter()
        g = cv2.cvtColor(cv2.imread(req["image"]), cv2.COLOR_BGR2GRAY)
        t1 = time.perf_counter()
        page = self.conv.ocr(g)
        t2 = time.perf_counter()
        lines = []
        for l in page.lines:
            x0, y0, x1, y1 = [float(v) for v in l.box]
            lines.append({"text": l.text, "bbox": [x0, y0, x1, y1], "confidence": float(l.conf) if l.conf is not None else None})
        return {"lines": lines, "raw_text": "\n".join(x["text"] for x in lines),
                "timings_ms": {"image_io": (t1 - t0) * 1000, "inference": (t2 - t1) * 1000, "indra": getattr(page, "timings", None)},
                "native": {"n_lines": len(lines), "blocks": [{"label": b.get("label"), "bbox": b.get("bbox")} for b in (page.blocks or [])][:80],
                           "source": getattr(page, "source", None), "rotation": getattr(page, "rotation", None)}}
