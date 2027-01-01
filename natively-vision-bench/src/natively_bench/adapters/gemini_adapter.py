"""Gemini Developer API adapter (cloud reference). NOT run unless GEMINI_API_KEY is set AND the
image is on the allowlist (synthetic fixtures only: dataset/images/*). Enforces the spend cap
NVB_CLOUD_BUDGET_USD using configs/pricing.yaml and usage_metadata after every call.
Client end-to-end time and TTFT (first streamed chunk) are measured on the client; network vs
server time is not separable from the client and is not reported as inference time."""
from __future__ import annotations
import json, os, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / "runs" / "cloud_spend.jsonl"


def _spent():
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(l).get("usd", 0) for l in LEDGER.read_text().splitlines() if l.strip())


class Adapter:
    def __init__(self, cfg):
        self.cfg = cfg

    def load(self):
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY not set: cloud baseline is UNRUN by design (see README 'Cloud baseline')")
        import yaml
        from google import genai
        self.price = yaml.safe_load((ROOT / "configs" / "pricing.yaml").read_text())["gemini38flash"]
        if not self.price.get("verified"):
            raise RuntimeError("configs/pricing.yaml gemini38flash prices not verified; refusing to spend without a cost model")
        self.budget = float(os.environ.get("NVB_CLOUD_BUDGET_USD", 5))
        self.client = genai.Client(api_key=key)
        return {"backend": f"google-genai {genai.__version__} -> {self.cfg['model']}", "budget_usd": self.budget, "spent_usd": _spent()}

    def run(self, req):
        from google.genai import types
        img = Path(req["image"]).resolve()
        allow = (ROOT / "dataset").resolve()
        if allow not in img.parents:
            raise RuntimeError("image not on the synthetic allowlist; refusing to upload")
        if _spent() >= self.budget:
            raise RuntimeError(f"cloud budget exhausted ({_spent():.2f} >= {self.budget})")
        cfg = types.GenerateContentConfig(temperature=0.0, max_output_tokens=self.cfg.get("max_tokens", 8192),
                                          response_mime_type="application/json" if req.get("task") == "extract" else None)
        t0 = time.perf_counter(); first = None; text = ""; usage = None
        for ch in self.client.models.generate_content_stream(model=self.cfg["model"], config=cfg, contents=[
                types.Part.from_bytes(data=img.read_bytes(), mime_type="image/png"), req.get("prompt") or ""]):
            if ch.text:
                first = first or time.perf_counter(); text += ch.text
            usage = ch.usage_metadata or usage
        t2 = time.perf_counter()
        pin = getattr(usage, "prompt_token_count", 0) or 0
        pout = (getattr(usage, "candidates_token_count", 0) or 0) + (getattr(usage, "thoughts_token_count", 0) or 0)
        usd = pin / 1e6 * self.price["input_per_mtok"] + pout / 1e6 * self.price["output_per_mtok"]
        LEDGER.parent.mkdir(exist_ok=True)
        with open(LEDGER, "a") as f:
            f.write(json.dumps({"t": time.time(), "image": img.name, "in": pin, "out": pout, "usd": usd}) + "\n")
        return {"raw_text": text, "timings_ms": {"client_ttft": ((first or t2) - t0) * 1000, "client_e2e": (t2 - t0) * 1000},
                "tokens": {"prompt": pin, "generated": pout}, "usd": usd, "stop_reason": "stop"}

    def close(self):
        pass
