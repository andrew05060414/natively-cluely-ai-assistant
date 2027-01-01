# Remote-code and SDK review log

| Component | Pinned revision | Reviewed | Findings | Decision |
|---|---|---|---|---|
| vikhyatk/moondream2 (`hf_moondream.py`, `moondream.py`, `lora.py`, `weights.py`, 17 .py files, 3,190 lines) | 5d6c926f44e26b07957b0dd315bbedcb4c17a5fe | 2026-11-22, static grep + read of network/IO paths | Only network access: `lora.py` downloads a LoRA "variant" from api.moondream.ai when a `variant` setting is passed (not used here). `torch.load(..., weights_only=True)`. No subprocess/eval/exec. | Run with `trust_remote_code=True` at the pinned revision; never pass `variant`. |
| cactus-compute 4.2.6 (PyPI) | engine 4.1.4 / f4ab2741, Mirage weights 76c1e9e5 | 2026-11-22 | Downloads native `libcactus.dylib` and `mirage.cact` from HF with SHA-256 verification against pinned manifest. `_telemetry.py` POSTs anonymous usage counts to a Supabase endpoint unless `CACTUS_TELEMETRY=0` / `DO_NOT_TRACK`. `_register_download` force-fetches config.json (download counter). | Telemetry disabled in every worker env (`paths.child_env`). Engine/weights cached under `.data/xdg_cache`. |
| microsoft/Florence-2-* remote code | — | not executed | Written for transformers 4.41; transformers 5.24 ships native `Florence2ForConditionalGeneration`. | Use `florence-community/Florence-2-*` (official conversion, no remote code). |
| mlx-vlm 0.8.0, llama.cpp 1.0.0 (Homebrew), onnxruntime 1.32.0, tesseract 5.5.4 | — | package installs only | No install scripts run beyond wheels/bottles. | OK |

## indra-ocr 1.1.2 (PyPI, datalab-to/indra) — reviewed 2026-11-22
- Pure-Python wheel + onnxruntime/opencv-headless/pypdfium2. Grep of every module (viewer.py excluded; never started)
  for urllib/requests/http/subprocess/os.system/socket/eval/exec/telemetry: the only network path is
  `models.model_dir()` → `huggingface_hub.snapshot_download` when no folder is given.
- We pass `path=` a snapshot pinned at revision bd02167fdf2005a19962cc15188f8496a2c87d3b, so the package never
  fetches an unpinned copy. Math models (extra download) are not enabled.
- Weights licence: modified OpenRAIL-M (free < $20M funding+revenue, not competitive with Datalab API) → conditional.

## TeleOCR modeling_naviocr.py (XingChen-AGI/TeleOCR @ a32e21d4f766317a6f42f341be57d374362bf843) — reviewed 2026-11-22
- 1,754 lines; imports only torch / transformers internals. No network, subprocess, file writes, eval/exec.
- `@use_kernel_forward_from_hub("RMSNorm")`: a no-op here because the `kernels` package is not installed in the hf venv
  (transformers falls back to an identity decorator), so no hub kernel code is fetched.
- Loaded with trust_remote_code at the pinned revision only (teleocr_hf_mps). The MLX path cannot load it (Qwen3-style LM
  inside a qwen2_5_vl config).
