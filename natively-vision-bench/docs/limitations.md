Validation categories (CLAUDE.md wording)
- Tested physically on macOS: every number in this report (Apple M4, 16 GB, macOS 27.0, this MacBook Air).
- Reviewed but not executed on Windows: Windows.Media.Ocr is listed in the registry but cannot run on macOS; no Windows numbers exist.
- Requires physical Windows verification: any recommendation for the Windows build (PP-OCR ONNX path is portable in principle; not measured on Windows).
- iOS / Android: not measured. Model sizes and latencies from this Mac do not transfer to phones.

Data
- All 500 fixtures, 240 degraded variants and 5 sequences are SYNTHETIC renders (Chromium headless) with DOM-derived labels.
  Real screenshots differ (subpixel AA, compression, scaling, real fonts, dark-mode themes of real apps).
- The user's screenshot `image(20261122-101530).png` was not present in the project; a synthetic replica (cc_fmp_*) was
  measured instead. The real image has NOT been tested.
- Question sets are template-generated from labels; answer matching is deterministic and conservative (exact code lines).

Measurement
- Smoke-stage latencies may include contention from concurrent work during development; leaderboard latency is from
  the screening/holdout runs, which ran one model at a time. Sustained runs are the throttling evidence.
- Peak RSS = process-tree resident memory sampled every 100 ms (psutil). On unified memory, Metal allocations are
  partly counted in RSS; MLX peak (allocator) is reported separately and must not be added to RSS.
- Neural Engine / GPU utilisation / energy: not observable without elevated privileges; never claimed.
- Apple Vision schedules work itself (CPU/GPU/ANE); its device placement is not observable.
- Gemini 3.8 Flash cloud baseline: UNRUN (no GEMINI_API_KEY). Cloud costs are estimates from configs/pricing.yaml.
- Generative outputs that loop are stopped by a repetition guard (stop_reason=repetition_loop) and counted as failures/truncations.
- Full-screenshot input only. Several OCR VLMs (PaddleOCR-VL 1.6, MinerU, Dolphin) are designed to run on
  layout-detector crops inside their vendor pipelines; here every model gets the whole screenshot at the
  runtime's default resolution (e.g. PaddleOCR-VL received ~1.2k image tokens for a 2047x1115 page and skipped the
  code panel). Their scores measure "drop-in full-screen use on this Mac", not the best their vendor pipeline can do.
- Text-line recall is format-insensitive: for every model the same normaliser strips HTML tags, Markdown heading /
  list / emphasis / backtick markers and splits table rows into cells before matching (raw exact recall is kept as
  line_recall_exact_raw). Code metrics never use this normaliser.

## Mirage configuration (added 2026-11-23)

The first Mirage runs (`mirage_sdk`, `mirage_sdk_tiles`) used the SDK's default `describe` options, which return only a few
high-confidence text lines per screenshot. The engine (libcactus 4.1.4) also accepts undocumented options found in the
library's strings: `dense_text`, `text_conf`, `max_text_lines`, `max_tokens`, `keyword_bias`; sections `text`, `scene`,
`objects`, `regions`, `relations`, `events`, `reasoning`; and constrained `form` fields (`enum`, count, box, text).
`mirage_dense*` configs use `dense_text: true`. That is the fairest Mirage OCR result here; the default-mode rows are kept as an ablation.
These options are not a documented API and may change between engine versions.

## System sleep incident (2026-11-23 04:41–06:53 IST)

Between pipeline steps no process held a sleep assertion. The Mac idle-slept at about 04:41 and then cycled
Maintenance Sleep and DarkWake. The per-run `caffeinate -i` did not hold it awake once it was dark-waking. Affected and re-run:
the 12-min sustained runs (both showed a single ~900 s gap; the invalid files are kept under
`runs/main/_invalid_sustained_slept_20261123/`) and the persistent-screen run. Not affected (finished before 04:41, or not timing-based):
all screening, the OCR holdout, the degraded variants, serial vs parallel, router fitting, scoring and sanity. The `pmset -g log`
Sleep entries for 22–23 Nov start at 04:43. From then on, stage 2 runs under `caffeinate -s -i` (PreventSystemSleep on AC), and
sustained runs record the largest idle gap between requests, marking themselves invalid if it is ≥ 30 s.

## Downstream QA ceiling fix (2026-11-23)
The first downstream run built the `gt_text` "ceiling" context from `full_text_lines`, which carry no editor gutter numbers.
OCR outputs do carry them, because the gutter is visible on screen. "Quote line N of the code" questions were therefore
unanswerable from ground truth, and `gt_text` scored 55.7%, below LightOnOCR-3 at 67.9% and PP-OCR small at 60.1%. On exact-reading questions it scored 22%, against 40% for LightOnOCR-3.
`gt_context()` now numbers code-editor lines as displayed (only line numbers listed in `visible_line_numbers`), and the
361 `gt_text` questions were re-answered with the same reasoner and settings. The superseded items, answers and summary are kept in
`runs/main/downstream/_superseded_gt_unnumbered_20261123/`. Other sources' contexts were unchanged, byte for byte.
Residual caveat: if a non-code line has exactly the same text as a code line, the first occurrence in reading order gets the number.

## Jev gate renderer
MiniCPM-OCR-Jev scores a crop against a render of the candidate text. Our renderer is Playwright driving the installed Google
Chrome (`channel="chrome"`, headless), not the vendor's reference renderer. Playwright's own Chromium was not downloaded into the
global cache. The vendor's three bundled cases are scored first against the vendor's own reference renders (`vendor_sanity`).
Our renders differ in font and spacing, so absolute scores are not on the vendor's scale. The gate threshold is calibrated on dev only.
