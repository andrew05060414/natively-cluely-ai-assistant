# Natively Vision Benchmark (lab)

Measures local screenshot perception (OCR engines, OCR-specialised VLMs, small general VLMs and
hybrids) on **this Apple M4 MacBook Air (16 GB, macOS 27.0)** for Natively's
`screenshot → local perception → structured data → text-only reasoner` architecture.
Nothing here edits the production app. Results: `reports/dashboard.html` (offline),
`reports/report.md`, `reports/csv/`, `recommendation.md`.

## Results (2026-11-23)

Full write-up: `recommendation.md` (also rendered at the top of the dashboard).

- **Default OCR: PP-OCR v6 small (ONNX, CPU, Apache-2.0).** Holdout-400 code CER 0.093 [0.071–0.118], P50 0.81 s, 2.7 GB RSS.
- **Most accurate local: LightOnOCR-3 0.8B** (CER 0.072). Its P50 is 11.8 s, and 18 s under sustained load. Opt-in only.
- **Apple Vision accurate:** 93 ms, but CER 0.164 and only 18/58 one-symbol lines right.
- **Not useful:** routing and verifier gates (AV → PP-OCR gate, MiniCPM-OCR-Jev), Mirage, an OCR draft fed to the VLM, and downscaling.
- **Safe caching:** byte-identical screenshot reuse (63% fewer OCR calls, 0 stale).
- **Biggest remaining gap:** joining gutter line numbers to code lines before the reasoner. OCR has the text, but "quote line N" scores only 29–43%.
- **Not measured:** Windows and cloud.

## Layout

```
configs/models.yaml        registry: every requested model, pinned HF revisions, licences (scripts/build_registry.py)
configs/model_status.yaml  per-config status written by the queue (smoke_ok / screened / failed + evidence)
configs/prompts.yaml       shared extraction + transcription prompts, vendor OCR prompts
configs/pricing.yaml       sourced prices + editable usage assumptions (economics are estimates)
schemas/extraction.schema.json
dataset/                   manifest.jsonl, ground_truth/*.json (+ source .html), FROZEN.json (label hashes)
  images -> SSD, sequences -> SSD (synthetic renders; regenerate with `make dataset sequences`)
src/natively_bench/
  dataset/                 corpus, HTML scene builders, Playwright renderer, transforms, sequences
  adapters/                apple vision (Swift), tesseract, PP-OCR ONNX, MLX-VLM, llama.cpp, HF/MPS, Mirage (cactus), Gemini (gated)
  runner.py                resumable JSONL runner: worker subprocess, timeouts, RSS sampling, caffeinate
  score.py metrics/        deterministic scoring (code CER, critical tokens, one-symbol lines, fields, graphs, tables, JSON)
  layout.py                layoutv1: OCR lines -> rows, gutter removal, indentation, regions, rule classifier
  aggregate.py report.py   cluster-bootstrap CIs, leaderboards on identical image sets, dashboard
  pipelines/               router (dev-calibrated gate), persistent-screen caching, parallel, sustained, downstream QA, economics, sanity
native/apple_vision/       Swift VNRecognizeTextRequest worker
scripts/drive_queue.py     download → smoke3 → smoke24 → screening120 per model, one at a time, disk budget eviction
tests/                     evaluator unit tests
```

Heavy data (venvs, HF cache, weights, images, runs) lives under `.data/` (symlink to an external SSD
on this machine; override with `NVB_DATA_ROOT`). Disk budget for weights: `NVB_DISK_BUDGET_GB` (35).

## Reproduce

```
uv venv -p 3.12 .data/venvs/core && VIRTUAL_ENV=.data/venvs/core uv pip install -r requirements-core.txt
ln -s .data/venvs/core .venv
make doctor dataset sequences test          # hardware.json, 500 fixtures + variants, frames, unit tests
make smoke                                  # 3 images, Apple Vision + PP-OCR
make screen CONFIGS="glmocr_mlx_8bit qwen35_2b_mlx_4bit"
make report
```

Minimal clean end-to-end check (used to verify reproduction): `make test smoke report`.

Stage scripts used for this run, all resumable (finished steps are marked in `runs/main/_phase_d/`):
`scripts/phase_d.py` (holdout, variants, persistent, parallel, router, economics) and
`scripts/phase_e.py --best <vlm>` (VLM hybrid and resize ablations, holdout, sustained, downstream QA, Jev gate).
Downstream QA alone: `python -m natively_bench.pipelines.downstream contexts screening <source>...`, then
`.data/venvs/mlx/bin/python scripts/reasoner_mlx.py`, then `python -m natively_bench.pipelines.downstream score`.
Run long jobs under `caffeinate -s -i`. `-i` alone let the Mac sleep between steps (see `docs/limitations.md`).

## Cloud baseline (Gemini 3.8 Flash)

UNRUN: `GEMINI_API_KEY` was not set. The adapter refuses to run without a key, refuses images outside
`dataset/` (synthetic only), and stops at `NVB_CLOUD_BUDGET_USD` (default 5) using
`configs/pricing.yaml`. To run on the screening set:

```
uv venv -p 3.12 .data/venvs/cloud && VIRTUAL_ENV=.data/venvs/cloud uv pip install google-genai==3.6.1 pyyaml psutil pillow
export GEMINI_API_KEY=...   # never commit
PYTHONPATH=src .venv/bin/python -m natively_bench run gemini38flash_api --set screening --task extract --warmups 0
PYTHONPATH=src .venv/bin/python -m natively_bench report
```

## Safety notes

- Raw model outputs are untrusted: the dashboard HTML-escapes everything; nothing from outputs is executed.
- Remote code / SDK review: `docs/remote_code_review.md` (moondream2 pinned; cactus telemetry disabled).
- Research-only/noncommercial models (e.g. FastVLM, apple-amlr licence) can appear as references but cannot win.
- Limitations and validation categories: `docs/limitations.md`.
