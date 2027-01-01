# PROGRESS (resume log)

Started 2026-11-22. Machine: Apple M4 (4P+6E CPU, 8-core GPU), 16 GB unified, macOS 27.0, battery power at start.
Heavy data on external SSD: `.data -> /Volumes/ExternalSSD/natively-vision-bench-data` (internal disk had 24 GB free).

## Phase A — setup
- [x] hardware.json (sanitized)
- [x] core venv (py3.12, playwright 1.55 + chromium-headless-shell, onnxruntime 1.32, pygments, rapidfuzz)
- [x] mlx venv (mlx 0.32.4, mlx-vlm 0.8.0)
- [x] registry configs/models.yaml (34 families, pinned HF SHAs)  -- scripts/build_registry.py
- [x] dataset v1.0: 500 base (100 dev / 400 holdout), smoke 24, screening 120, 240 variants, 53 one-symbol pairs; labels frozen (dataset/FROZEN.json)
- [x] user fixture: original NOT found in project -> synthetic replica cc_fmp_base (+3 operator variants)
- [x] Apple Vision Swift worker, Tesseract, PP-OCR ONNX pipeline, runner, scorer, layoutv1

## Model status (per config) — see configs/model_status.yaml for the authoritative table
- [x] llama.cpp / HF-MPS / Mirage(cactus) / Gemini(gated) adapters; loop guard (stop_reason=repetition_loop)
- [x] sequences: 5 x 33-43 frames (194) in dataset/sequences (symbol edits, typing, scroll, overlay, append, idle)
- [x] scorer tests (13 pass); image-swap sanity PASSED; gutter regex fix (kept indentation)
- [x] report.py / aggregate.py / router.py / persistent.py / parallel.py / sustained.py / downstream.py / economics.py

## Phase C — screening queue (started 16:47, scripts/drive_queue.py --screen, one model at a time)
- done: all Apple Vision (3), PP-OCR v6 tiny/small/medium + v5 mobile, Tesseract psm3/6/11, Mirage (+tiles)
- running: MLX VLMs in order glmocr8 → paddleocrvl4 → qwen0.8b4 → lighton → xiaomi → deepseek4 → mineru → ovis → qwen2b4 → granite → tele → qwen4b4 → lfm1.6 → lfm450m → smolvlm → fastvlm0.5 → hunyuan; then HF (florence b/l, dolphin, moondream2), llama.cpp (minicpm q8, lfm gguf q8)

## Phase D — pending (after queue; machine must be idle for latency)
- holdout400: OCR finalists + top VLMs; OCR-grounded VLM hybrid (runner context_from); router on holdout
- ablations: resize 1024/1536/2048 for best VLM, quant siblings, degraded variants (240)
- persistent (applevision_accurate, ppocrv6_tiny), parallel A||B, sustained 12 min finalists, downstream QA (Qwen3.5-4B text reasoner)
- MiniCPM-OCR Jev gate: classifier head (no LM head) -> llama-server GGUF + official score service, we supply render image; calibrate on dev
- quant siblings: glmocr 4bit/bf16, paddle 5bit, qwen0.8b 8bit/bf16, qwen2b 8bit/bf16, deepseek 8bit, fastvlm 1.5b, minicpm q4

## 2026-11-23 — queue stopped by user; Mirage re-examined
- User asked to skip the remaining models. Queue stopped after LFM2-VL-450M transcription. Not run: SmolVLM2-256M,
  FastVLM-0.5B, HunyuanOCR, Florence-2 base/large, Dolphin, Moondream2, MiniCPM-OCR GGUF, LFM2.5-VL GGUF, plus the
  DeepSeek-OCR-2 / TeleOCR retries. All are marked "skipped (user)" in model_status.
- Mirage: found engine option `dense_text` (plus text_conf/max_text_lines and form fields). Screening 120 results:
  default code CER 0.730 → dense 0.313 (c01 0.309), P50 241 ms CPU. Still about 2× Apple Vision's code CER (0.154 at 86 ms),
  and 0/22 one-symbol lines right (AV 8/22, PP-OCR small 15/22). Form-mode screen-type classification is 6.7% (majority
  class 21.7%); has-code AUROC 0.54. Mirage is not a useful OCR, gate or router on this dataset.
- 04:41–06:53: Mac idle-slept between steps, which invalidated the sustained + persistent runs. They are re-run in stage 2 under caffeinate -s,
  and sustained runs now flag sleep gaps (see docs/limitations.md). Jev GGUF download failed (xet I/O error); retrying with
  HF_HUB_DISABLE_XET=1 on the SSD cache. The Jev gate step moved to the end of stage 2.
- Stage 2 (phase_e) launched with best VLM = lightonocr3_08b_mlx_bf16 (dev code CER 0.093, 19/20 one-symbol lines).
- Stage 2 results (all valid, no sleep gaps): sustained AV 91 ms/1.06×, PP-OCR small 866 ms/1.27×, LightOnOCR-3 18.0 s/1.01×.
  Persistent: exact-hash reuse 63% fewer OCR calls, 0 stale (after trailing-whitespace GT fix); dHash ≤2 unsafe.
  Holdout 400: LightOnOCR-3 code CER 0.072 (11.8 s P50), PP-OCR small 0.093 (0.81 s), medium 0.100, tiny 0.107, Indra 0.113,
  AV accurate 0.164. OCR-draft hybrid made LightOnOCR worse (0.120); resize 1024/1536 worse on dev.
  Router AV→PP-OCR small: escalates 94% on holdout, 58% false accept among the 24 accepted; not deployable.
- Economics: re-run with the measured 94% gate escalation rate (the 30% row is now labelled an assumption).
- recommendation.md written; downstream QA (Qwen3.5-4B reasoner, 2,527 items) running at 13:00.
- 13:43 stage 2 done. Jev gate first failed because Playwright Chromium was missing. Fixed: installed Chrome via channel=chrome,
  --disable-gpu (llama-server saturates Metal and Chrome screenshots stalled), renderer starts after model load,
  relaunch on stall (90 restarts), curl fallback for vendor examples (python.org build has no CA certs), and llama-server is
  always closed. Result: vendor sanity matches; AUROC 0.80 dev / 0.77 holdout; at ≤5% dev false accepts it accepts 1/338 holdout (wrong).
- Downstream QA: the gt_text ceiling had no editor line numbers and scored below OCR (55.7%). gt_context() now numbers code lines as
  displayed; the 361 gt answers were re-run, so the ceiling is 71.2%. LightOnOCR 67.9%, +draft 70.1%, PP-OCR small 60.1%, Indra 56.8%, AV 52.6%.
  "Quote line N": 69/82 PP-OCR misses have the gold text in context, but the gutter numbers are not joined to the lines. That is the first follow-up.
- Reports: local paths redacted (redact()), recommendation rendered by mdlite (escape-first), no horizontal scroll at 390 px.
  model_status finalised (holdout_400 ×10, skipped ×21, gate ×1, blocked Gemini, Windows OCR not runnable here).
- DONE: dashboard reports/dashboard.html, report.md, csv/, recommendation.md. Tests: 23 pass.
