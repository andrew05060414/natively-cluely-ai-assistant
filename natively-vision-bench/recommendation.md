# Production recommendation (2026-11-23)

Measured on one Apple M4 MacBook Air (fanless, 16 GB, macOS 27, on AC power). Every number below comes from a file under `runs/main/`.
Numbers are from the frozen 400-image holdout unless marked "dev". Choices were made on the 100-image dev split, before the holdout was looked at.

**Dataset caveat.** The images are synthetic replicas of interview and coding screens, not real customer screenshots (see `docs/limitations.md`). Treat absolute error rates as indicative. The rankings held between dev and holdout.

## Recommendation

| Role | Pick | Why | Holdout code CER [95% CI] | One-symbol line right | P50 / P95 | Peak RSS | Licence |
|---|---|---|---|---|---|---|---|
| **Default OCR for screenshots (macOS)** | **PP-OCR v6 small (ONNX, CPU)** | Best accuracy among sub-second engines, and best code accuracy of any engine with no invented lines or loops | 0.093 [0.071–0.118] | 40/58 | 0.81 s / 1.41 s | 2.7 GB | Apache-2.0 |
| Low-latency first pass (optional) | Apple Vision, accurate | 9× faster than PP-OCR small, but 76% more code errors and misses most one-symbol edits | 0.164 [0.137–0.190] | 18/58 | 93 ms / 136 ms | 2.9 GB | OS framework |
| Cheaper fallback (old or low-memory Macs) | PP-OCR v6 tiny | 3.4× faster than small with similar mean CER, but much worse on the one critical symbol | 0.107 [0.087–0.128] | 14/58 | 238 ms / 359 ms | 1.8 GB | Apache-2.0 |
| Best local accuracy (opt-in "deep read", not default) | LightOnOCR-3 0.8B (MLX bf16) | Lowest code CER of any complete holdout run, but 12–18 s per screenshot | 0.072 [0.045–0.103] | 44/58 | 11.8 s / 29.9 s | 3.3 GB (MLX 3.3 GB) | Apache-2.0 |

### Why PP-OCR v6 small and not the others

- **LightOnOCR-3 is more accurate, but too slow for a live overlay.**
  - The difference is not clear-cut: its 95% CI overlaps PP-OCR small's.
  - Under 12 minutes of continuous load its median was **18 s**. It did not slow further (1.01×) and macOS raised no thermal warning.
  - Its line recall is lower (0.70 vs 0.88 fuzzy-90), because it drops UI chrome lines.
  - Use it only when the user explicitly asks for a slow, careful read.
- **PP-OCR v6 medium** is not clearly better (0.100 CER, 43/58 critical) and is 4.3× slower (3.5 s P50).
- **Indra OCR (CPU)** is fast (140 ms, 0.113 CER), but its weights are under a modified OpenRAIL-M licence. That licence is free only below US$20M funding plus revenue, and bars use that competes with Datalab's API. It is a performance reference unless legal clears it.
- **Apple Vision accurate** is the fastest usable engine, but gets only 18 of the 58 one-symbol edits right (31%). Its language-correction setting makes it worse (0.178).
- **Mirage (Cactus)** is not an OCR engine for this use, even with the undocumented `dense_text` option. Code CER is 0.307, it got 0 of 58 critical lines, and its screen-type classifier scored 6.7% against a 21.7% majority baseline.
- **Every other VLM screened** was worse than PP-OCR small on dev code CER, or looped, or was too slow. Those include GLM-OCR, Ovis, Xiaomi, Qwen3.5 0.8B/2B/4B, PaddleOCR-VL, Granite-Docling, MinerU and LFM. See the screening leaderboard.

### Things that did not help (do not build them)

- **Routing Apple Vision → a stronger engine.** A logistic gate was calibrated on dev for at most 5% false accepts. Its features are Apple Vision and PP-OCR small confidences, their disagreement on code-like lines, Unicode look-alikes, text height and layout. On the holdout it escalated **94%** of screenshots and accepted only 24, of which 14 were wrong (58% false accept). These run-time signals do not predict which screenshots have code errors. Every screenshot should go through PP-OCR small directly.
- **MiniCPM-OCR-Jev as a verifier gate over Apple Vision** (Q8_0 GGUF via llama-server; it scores each OCR'd region against a render of its text). The vendor sanity cases match the vendor's scores, and the ranking signal is real: AUROC 0.80 on dev and 0.77 on holdout. But at ≤5% dev false accepts it accepted 2 of 83 dev images and 1 of 338 holdout images, and that one was wrong. It also costs a median of ~3.4 s per screenshot (inflated by headless-Chrome restarts in this lab). It is not deployable as a gate.
- **Running Apple Vision and PP-OCR small in parallel.** P50 was 1,159 ms, against 1,080 ms for PP-OCR small alone. The two compete for the same CPU and memory bandwidth.
- **Giving LightOnOCR-3 PP-OCR small's text as a draft.** Holdout CER got worse, 0.072 → 0.120.
- **Downscaling screenshots before LightOnOCR-3.** At 1024 or 1536 px it is about 2× faster, but dev CER rose from 0.093 to 0.125 or 0.139, and it missed more critical lines.
- **Re-running OCR only on changed horizontal strips.** It never served stale text, but agreement with full re-OCR was only 79–86%, and it lost critical lines that full-frame OCR got right.
- **Reusing results for near-identical frames (perceptual hash, distance ≤ 2).** Unsafe: it missed all 7 one-symbol edits.

### Things that did help

- **Reuse OCR results only when the screenshot is byte-for-byte identical.** On the persistent-screen sequences this cut OCR calls by 63% (71 runs instead of 194). It produced 0 stale frames and agreed with re-OCR on every frame.
- **Keep the OCR text and send it to the answer model as text, not as an image** (see the downstream QA section).

## Sustained load (12 min, back-to-back, fanless Air)

| Engine | Requests | P50 | Last vs first pass | Thermal / performance warning |
|---|---|---|---|---|
| Apple Vision accurate | 7,488 | 91 ms | 1.06× | none |
| PP-OCR v6 small | 911 | 866 ms | **1.27×** | none |
| LightOnOCR-3 0.8B | 41 | 18.0 s | 1.01× | none |

PP-OCR small slowed by 27% under continuous load even though macOS reported no warning. A real app takes one screenshot every few seconds, not back to back, so the ~0.8 s figure is the realistic one. Still, expect ~1.1 s on a hot fanless machine.

## Downstream QA

Setup:
- **Reasoner:** a text-only Qwen3.5-4B (MLX 4-bit, temperature 0, thinking off) answered 361 questions about the 120 screening screenshots, once per context source.
- **Scoring:** deterministic exact or key-fact matching. No LLM judge was used.

| Context given to the reasoner | Accuracy [95% CI] | Quote line N exactly (115) | Field (94) | Graph relationship (66) | Diagnosis (30) |
|---|---|---|---|---|---|
| Ground-truth screen text (ceiling) | **71.2%** [66.3–75.6] | 70% | 95% | 21% | 87% |
| LightOnOCR-3 given PP-OCR small's text as a draft | 70.1% [65.2–74.6] | 43% | 91% | 67% | 77% |
| LightOnOCR-3 | 67.9% [62.9–72.5] | 40% | 87% | 70% | 70% |
| **PP-OCR v6 small** | 60.1% [55.0–65.0] | 29% | 93% | 48% | 77% |
| Indra OCR | 56.8% [51.6–61.8] | 32% | 91% | 27% | 77% |
| Apple Vision accurate | 52.6% [47.5–57.7] | 36% | 77% | 29% | 67% |
| No context (guessing floor) | 0.6% | 0% | 2% | 0% | 0% |

- **PP-OCR small vs Apple Vision:** answers from PP-OCR small's text beat Apple Vision's by 7.5 points (the 95% CIs barely overlap).
  - The gain is in UI fields (93% vs 77%) and charts/tables. Apple Vision drops or merges small UI labels.
- **LightOnOCR-3 vs PP-OCR small:** LightOnOCR-3 adds another ~8 points.
  - Most of that is on graph and diagram questions: 70% vs 48%. Its markup output keeps the edges, which plain OCR lines lose.
  - On these questions it even beats ground-truth text, which is plain lines with no diagram structure.
  - So a plain-text pipeline needs a layout or diagram extractor to answer graph questions well.
- **Quoting a code line by number is the weakest skill for every OCR context**, between 29% and 43%, against 70% with ground truth.
  - It is not a reading problem. Of PP-OCR small's 82 misses, 69 have the exact gold line in the context.
  - Only 5 have the line number attached as a prefix: OCR reads the editor gutter as a separate column of numbers.
  - The reasoner then counts lines itself and picks the wrong one (for example, line 8 → the `while` line).
  - **Cheapest big win:** after OCR, join gutter numbers to code lines by y-position, and send `8  int temp = …` to the model. This is engine-independent geometry and needs no new model.
  - It is not yet measured, so it is the first follow-up.
- **Reasoner cost:** about 1.9–2.1 s median per answer with any context. Context length (≈700–1,000 chars) makes little difference.

Caveat: the ground-truth ceiling was first built without editor line numbers and scored below real OCR. It was fixed and re-run (see `docs/limitations.md`).

## Cloud

`GEMINI_API_KEY` was not set, so no cloud run was made. Commands are in the README.
The cost table in the dashboard is an estimate from published prices, not a bill. At the 94% escalation rate the gate actually measured, "local plus escalate to cloud" costs more than going to the cloud directly. Without a working gate, the cheaper hybrid is local OCR, then a cloud text-only answer.

## Windows

Natively ships on Windows too. Nothing in this benchmark was run on Windows.

- **Apple Vision** is macOS only.
- **PP-OCR v6 (ONNX Runtime CPU)** is the natural cross-platform choice, because the same model files run on onnxruntime for Windows. Its latency and memory on Windows hardware are unmeasured.
- **Windows.Media.Ocr** (the OS engine) has a family entry but no runnable config here.
- **Requires physical Windows verification** before shipping: install size, latency on a typical laptop, and ONNX Runtime packaging in Electron.

## Not evaluated

These were skipped at the user's request on 2026-11-23: SmolVLM2-256M, FastVLM-0.5B (research-only licence; it could not have won anyway), HunyuanOCR (restricted licence), Florence-2 base/large, Dolphin, Moondream2, MiniCPM-OCR GGUF, LFM2.5-VL GGUF, DeepSeek-OCR-2, and TeleOCR (HF).
LFM2-VL-450M was screened partially. See `configs/model_status.yaml` and the dashboard's model-status table for every model's final state.
