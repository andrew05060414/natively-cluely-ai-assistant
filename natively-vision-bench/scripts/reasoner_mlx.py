"""Answer downstream QA items with a local text-only reasoner (MLX). Run with the mlx venv:
  .data/venvs/mlx/bin/python scripts/reasoner_mlx.py [repo] [revision]
Resumable (skips ids already in answers.jsonl). Deterministic (temperature 0, thinking off)."""
import json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs" / "main" / "downstream"
REPO = sys.argv[1] if len(sys.argv) > 1 else "mlx-community/Qwen3.5-4B-4bit"
REV = sys.argv[2] if len(sys.argv) > 2 else None
SYSTEM = ("You answer questions about a computer screen using ONLY the screen extraction provided. Copy code, numbers and labels exactly as "
          "they appear in the extraction. If the extraction does not contain the answer, reply exactly: unknown. Reply with the answer only, no explanation.")

import mlx.core as mx
from mlx_vlm import load, generate
from mlx_vlm.prompt_utils import apply_chat_template

model, proc = load(REPO, revision=REV)
cfg = model.config
done = set()
ap = OUT / "answers.jsonl"
if ap.exists():
    done = {json.loads(l)["id"] for l in ap.read_text().splitlines() if l.strip()}
items = [json.loads(l) for l in (OUT / "items.jsonl").read_text().splitlines() if l.strip()]
todo = [x for x in items if x["id"] not in done]
(OUT / "reasoner_meta.json").write_text(json.dumps({"repo": REPO, "revision": REV, "runtime": "mlx-vlm text-only", "temperature": 0, "enable_thinking": False, "system": SYSTEM}))
print(f"{len(todo)} to answer ({len(done)} done)", flush=True)
t0 = time.time()
with open(ap, "a") as f:
    for k, x in enumerate(todo):
        ctx = x["context"] if x["context"].strip() else "(no extraction available)"
        msg = f"{SYSTEM}\n\nSCREEN EXTRACTION:\n<<<\n{ctx}\n>>>\n\nQUESTION: {x['question']}"
        prompt = apply_chat_template(proc, cfg, msg, num_images=0, enable_thinking=False)
        t = time.perf_counter()
        r = generate(model, proc, prompt, max_tokens=160, temperature=0.0, verbose=False)
        ms = (time.perf_counter() - t) * 1000
        text = r.text if hasattr(r, "text") else str(r)
        f.write(json.dumps({"id": x["id"], "source": x["source"], "image_id": x["image_id"], "qid": x["qid"], "answer": text.strip(), "ms": ms}, ensure_ascii=False) + "\n")
        f.flush()
        if (k + 1) % 100 == 0:
            print(f"{k + 1}/{len(todo)} {time.time() - t0:.0f}s", flush=True)
print("done", flush=True)
