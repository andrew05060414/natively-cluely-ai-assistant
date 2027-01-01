"""Generate configs/models.yaml: every requested model family, pinned revisions from the HF API,
licences, runtime candidates and runnable configs. Re-run to refresh pins (writes resolved SHAs).
Status of each config is tracked separately in configs/model_status.yaml (updated by the runner/report).
"""
import json, sys, urllib.request
from pathlib import Path
import yaml
try:
    import truststore; truststore.inject_into_ssl()
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]


def hf(repo):
    try:
        with urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}?blobs=true", timeout=30) as r:
            d = json.load(r)
        files = {s["rfilename"]: s.get("size") or 0 for s in d.get("siblings", [])}
        lic = [t.split(":", 1)[1] for t in d.get("tags", []) if t.startswith("license:")]
        return {"sha": d.get("sha"), "bytes": sum(files.values()), "files": files, "license": lic[0] if lic else None,
                "params": (d.get("safetensors") or {}).get("total"), "last_modified": d.get("lastModified")}
    except Exception as e:
        return {"error": str(e)}


def weights_bytes(info, patterns=(".safetensors", ".gguf", ".onnx", ".bin", ".cact", ".npz")):
    return sum(v for k, v in info.get("files", {}).items() if k.endswith(patterns))


MLX = "mlx"
FAM = []


def fam(**k):
    FAM.append(k)


TRANSCRIBE_TOK = {"transcribe": {"max_tokens": 4096}, "extract": {"max_tokens": 4096}}

# ---------------- A. tiny / local OCR & perception
fam(id="mirage", group="A", name="Cactus Mirage", model_id="Cactus-Compute/mirage", url="https://huggingface.co/Cactus-Compute/mirage",
    source_code="https://github.com/cactus-compute/cactus", cls="tiny_perception", tasks=["describe", "detect", "ocr?", "classify", "vqa?"],
    license_note="Weights Apache-2.0 (HF tag); SDK cactus-compute Apache-2.0 (PyPI)", commercial_ok=True,
    runtimes=["cactus-compute Python SDK (official)"],
    configs=[{"id": "mirage_sdk", "runtime": "cactus-sdk", "venv": "cactus", "adapter": "mirage_adapter", "quant": "native .cact",
              "params": {}, "default_task": "native", "timeout_s": 120},
             {"id": "mirage_sdk_tiles", "runtime": "cactus-sdk", "venv": "cactus", "adapter": "mirage_adapter", "quant": "native .cact",
              "params": {"tile_px": 1000}, "default_task": "native", "timeout_s": 240, "ablation": "tiling (model downsamples to ~1000 px)"},
             {"id": "mirage_dense", "runtime": "cactus-sdk", "venv": "cactus", "adapter": "mirage_adapter", "quant": "native .cact",
              "params": {'sections': ['text'], 'dense_text': True}, "default_task": "native", "timeout_s": 240, "ablation": "dense_text engine mode (screen/document text); text section only"},
             {"id": "mirage_dense_c01", "runtime": "cactus-sdk", "venv": "cactus", "adapter": "mirage_adapter", "quant": "native .cact",
              "params": {'sections': ['text'], 'dense_text': True, 'text_conf': 0.1, 'max_text_lines': 500}, "default_task": "native", "timeout_s": 240, "ablation": "dense_text + text_conf 0.1 + max_text_lines 500"},
             {"id": "mirage_dense_tiles", "runtime": "cactus-sdk", "venv": "cactus", "adapter": "mirage_adapter", "quant": "native .cact",
              "params": {'sections': ['text'], 'dense_text': True, 'tile_px': 1000}, "default_task": "native", "timeout_s": 240, "ablation": "dense_text on 1000 px tiles"},
             {"id": "mirage_dense_c01_tiles", "runtime": "cactus-sdk", "venv": "cactus", "adapter": "mirage_adapter", "quant": "native .cact",
              "params": {'sections': ['text'], 'dense_text': True, 'text_conf': 0.1, 'max_text_lines': 500, 'tile_px': 1000}, "default_task": "native", "timeout_s": 240, "ablation": "dense_text + text_conf 0.1 on 1000 px tiles"}])
fam(id="apple_vision", group="A", name="Apple Vision OCR", model_id="apple/vision-VNRecognizeTextRequest", url="https://developer.apple.com/documentation/vision",
    cls="native_ocr", tasks=["ocr"], license_note="OS framework on macOS 27; usable in shipping Mac/iOS apps", commercial_ok=True, local=True,
    runtimes=["Swift VNRecognizeTextRequest rev3"],
    configs=[{"id": "applevision_accurate", "runtime": "apple-vision", "venv": "core", "adapter": "ocr_worker", "quant": None, "params": {"engine": "apple_vision", "level": "accurate", "correction": False}, "default_task": "ocr", "timeout_s": 60},
             {"id": "applevision_fast", "runtime": "apple-vision", "venv": "core", "adapter": "ocr_worker", "quant": None, "params": {"engine": "apple_vision", "level": "fast", "correction": False}, "default_task": "ocr", "timeout_s": 60},
             {"id": "applevision_accurate_corr", "runtime": "apple-vision", "venv": "core", "adapter": "ocr_worker", "quant": None, "params": {"engine": "apple_vision", "level": "accurate", "correction": True}, "default_task": "ocr", "timeout_s": 60, "ablation": True}])
for tier, det, rec in [("tiny", "PaddlePaddle/PP-OCRv6_tiny_det_onnx", "PaddlePaddle/PP-OCRv6_tiny_rec_onnx"),
                       ("small", "PaddlePaddle/PP-OCRv6_small_det_onnx", "PaddlePaddle/PP-OCRv6_small_rec_onnx"),
                       ("medium", "PaddlePaddle/PP-OCRv6_medium_det_onnx", "PaddlePaddle/PP-OCRv6_medium_rec_onnx")]:
    fam(id=f"ppocrv6_{tier}", group="A", name=f"PP-OCRv6 {tier.title()}", model_id=f"{det}+{rec}", url="https://github.com/PaddlePaddle/PaddleOCR",
        cls="tiny_ocr", tasks=["ocr"], license_note="Apache-2.0", commercial_ok=True, repos=[det, rec],
        runtimes=["ONNX Runtime CPU (own DB+CTC pipeline, params from official inference.yml)"],
        configs=[{"id": f"ppocrv6_{tier}_onnx", "runtime": "onnxruntime-cpu", "venv": "core", "adapter": "ocr_worker", "quant": "fp32 onnx",
                  "params": {"engine": "ppocr", "det_repo": det, "rec_repo": rec, "limit_side": 1920, "threads": 4}, "default_task": "ocr", "timeout_s": 120}])
fam(id="ppocrv5_mobile", group="A", name="PP-OCRv5 Mobile", model_id="PaddlePaddle/PP-OCRv5_mobile_det_onnx+PaddlePaddle/PP-OCRv5_mobile_rec_onnx", url="https://github.com/PaddlePaddle/PaddleOCR",
    cls="tiny_ocr", tasks=["ocr"], license_note="Apache-2.0", commercial_ok=True, repos=["PaddlePaddle/PP-OCRv5_mobile_det_onnx", "PaddlePaddle/PP-OCRv5_mobile_rec_onnx"],
    runtimes=["ONNX Runtime CPU"],
    configs=[{"id": "ppocrv5_mobile_onnx", "runtime": "onnxruntime-cpu", "venv": "core", "adapter": "ocr_worker", "quant": "fp32 onnx",
              "params": {"engine": "ppocr", "det_repo": "PaddlePaddle/PP-OCRv5_mobile_det_onnx", "rec_repo": "PaddlePaddle/PP-OCRv5_mobile_rec_onnx", "limit_side": 1920, "threads": 4}, "default_task": "ocr", "timeout_s": 120}])
fam(id="indra_ocr", group="A", name="Indra OCR", model_id="datalab-to/indra-ocr", url="https://huggingface.co/datalab-to/indra-ocr", source_code="https://github.com/datalab-to/indra",
    cls="tiny_ocr", tasks=["ocr", "layout"], license_note="Code Apache-2.0; weights modified OpenRAIL-M: free for research/personal/startups <$20M funding+revenue, may not be used competitively with Datalab API",
    commercial_ok="conditional", runtimes=["indra-ocr pip (ONNX Runtime CPU)"],
    configs=[{"id": "indra_ocr_cpu", "runtime": "onnxruntime-cpu", "venv": "indra", "adapter": "indra_adapter", "quant": "onnx", "params": {"revision": "bd02167fdf2005a19962cc15188f8496a2c87d3b", "threads": 4}, "default_task": "ocr", "timeout_s": 120}])
fam(id="tesseract5", group="A", name="Tesseract 5", model_id="tesseract-ocr/tesseract@5.5.4", url="https://github.com/tesseract-ocr/tesseract", cls="baseline_ocr", tasks=["ocr"],
    license_note="Apache-2.0", commercial_ok=True, runtimes=["Homebrew tesseract 5.5.4 CLI (arm64)"],
    configs=[{"id": f"tesseract_psm{p}", "runtime": "tesseract-cli", "venv": "core", "adapter": "ocr_worker", "quant": None, "params": {"engine": "tesseract", "psm": p}, "default_task": "ocr", "timeout_s": 120} for p in (3, 6, 11)])
fam(id="windows_ocr", group="A", name="Windows native OCR (Windows.Media.Ocr)", model_id="microsoft/Windows.Media.Ocr", url="https://learn.microsoft.com/uwp/api/windows.media.ocr",
    cls="native_ocr", tasks=["ocr"], license_note="OS API on Windows 10/11", commercial_ok=True, runtimes=[], not_runnable_here="Windows-only WinRT API; not runnable or emulated on macOS. Requires physical Windows validation.", configs=[])

# ---------------- B. OCR-specialised VLMs
def vlm(fid, name, mid, cls, lic_note, commercial, configs, group="B", **kw):
    fam(id=fid, group=group, name=name, model_id=mid, url=f"https://huggingface.co/{mid}", cls=cls, license_note=lic_note, commercial_ok=commercial, configs=configs, **kw)


def mlxcfg(cid, repo, quant, task="transcribe", vendor=None, timeout=180, **extra):
    c = {"id": cid, "runtime": "mlx-vlm", "venv": MLX, "adapter": "mlx_adapter", "quant": quant, "weights_repo": repo,
         "params": {"repo": repo, "max_tokens": 4096, "temperature": 0.0, **extra}, "default_task": task, "timeout_s": timeout,
         "task_params": TRANSCRIBE_TOK}
    if vendor:
        c["vendor_prompt"] = vendor
    return c


def ggufcfg(cid, repo, model_file, mmproj, quant, timeout=180, vendor=None):
    c = {"id": cid, "runtime": "llama.cpp-metal", "venv": "core", "adapter": "llamacpp_adapter", "quant": quant, "weights_repo": repo,
         "params": {"repo": repo, "model_file": model_file, "mmproj": mmproj, "max_tokens": 4096, "temperature": 0.0, "ctx": 16384}, "default_task": "transcribe", "timeout_s": timeout}
    if vendor:
        c["vendor_prompt"] = vendor
    return c


vlm("xiaomi_ocr_0", "Xiaomi-OCR-0 (0.8B)", "xiaomi-research/Xiaomi-OCR-0", "ocr_vlm", "Apache-2.0", True,
    [mlxcfg("xiaomi_ocr0_mlx_bf16", "xiaomi-research/Xiaomi-OCR-0", "bf16 (HF weights loaded by mlx-vlm)")], base_model="Qwen/Qwen3.5-0.8B-Base")
vlm("glm_ocr", "GLM-OCR (0.9B)", "zai-org/GLM-OCR", "ocr_vlm", "MIT", True,
    [mlxcfg("glmocr_mlx_8bit", "mlx-community/GLM-OCR-8bit", "8bit", vendor="glm_ocr"), mlxcfg("glmocr_mlx_4bit", "mlx-community/GLM-OCR-4bit", "4bit", vendor="glm_ocr"),
     mlxcfg("glmocr_mlx_bf16", "mlx-community/GLM-OCR-bf16", "bf16", vendor="glm_ocr")])
vlm("minicpm_ocr", "MiniCPM-OCR 1.0 (1.3B)", "openbmb/MiniCPM-OCR-1.0", "ocr_vlm", "Apache-2.0", True,
    [ggufcfg("minicpmocr_gguf_q8", "openbmb/MiniCPM-OCR-1.0-gguf", "resolve:Q8_0", "resolve:mmproj", "Q8_0", vendor="minicpm_ocr"),
     ggufcfg("minicpmocr_gguf_q4", "openbmb/MiniCPM-OCR-1.0-gguf", "resolve:Q4_K_M", "resolve:mmproj", "Q4_K_M", vendor="minicpm_ocr")], gguf_repo="openbmb/MiniCPM-OCR-1.0-gguf")
vlm("minicpm_ocr_jev", "MiniCPM-OCR Jev (quality gate)", "openbmb/MiniCPM-OCR-Jev", "ocr_quality_gate", "Apache-2.0", True,
    [mlxcfg("minicpm_jev_mlx_bf16", "openbmb/MiniCPM-OCR-Jev", "bf16 (HF weights)", task="gate")], note="Optional quality gate, not a transcription competitor")
vlm("paddleocr_vl_16", "PaddleOCR-VL 1.6 (0.9B)", "PaddlePaddle/PaddleOCR-VL-1.6", "ocr_vlm", "Apache-2.0", True,
    [mlxcfg("paddleocrvl16_mlx_4bit", "mlx-community/PaddleOCR-VL-1.6-4bit", "4bit", vendor="paddleocr_vl"), mlxcfg("paddleocrvl16_mlx_5bit", "mlx-community/PaddleOCR-VL-1.6-5bit", "5bit", vendor="paddleocr_vl")])
vlm("lightonocr_3", "LightOnOCR-3 0.8B", "lightonai/LightOnOCR-3-0.8B", "ocr_vlm", "Apache-2.0", True,
    [mlxcfg("lightonocr3_08b_mlx_bf16", "lightonai/LightOnOCR-3-0.8B", "bf16 (HF weights)", vendor="lightonocr")], resolved_from="https://huggingface.co/lightonai (LightOnOCR-3-0.8B; 1B and 4B variants exist, not substituted)")
vlm("hunyuan_ocr", "HunyuanOCR (1B)", "tencent/HunyuanOCR", "ocr_vlm", "Tencent Hunyuan Community License: excludes EU/UK/South Korea; acceptable-use policy; not OSI", "restricted",
    [mlxcfg("hunyuanocr_mlx_bf16", "tencent/HunyuanOCR", "bf16 (HF weights)")])
vlm("deepseek_ocr_2", "DeepSeek-OCR-2 (3.4B)", "deepseek-ai/DeepSeek-OCR-2", "ocr_vlm", "Apache-2.0", True,
    [mlxcfg("deepseekocr2_mlx_4bit", "mlx-community/DeepSeek-OCR-2-4bit", "4bit", vendor="deepseek_ocr", timeout=240, trust_remote_code=False), mlxcfg("deepseekocr2_mlx_8bit", "mlx-community/DeepSeek-OCR-2-8bit", "8bit", vendor="deepseek_ocr", timeout=240, trust_remote_code=False)])
vlm("granite_docling", "Granite Docling 258M", "ibm-granite/granite-docling-258M", "doc_parser", "Apache-2.0", True,
    [mlxcfg("granitedocling_mlx", "ibm-granite/granite-docling-258M-mlx", "bf16 (official MLX)", vendor="granite_docling")])
vlm("dolphin", "ByteDance Dolphin (0.4B)", "ByteDance/Dolphin", "doc_parser", "MIT", True,
    [{"id": "dolphin_hf_mps", "runtime": "transformers-mps", "venv": "hf", "adapter": "hf_adapter", "quant": "fp16", "params": {"kind": "dolphin", "repo": "ByteDance/Dolphin", "max_tokens": 4096}, "default_task": "transcribe", "timeout_s": 180, "vendor_prompt": "dolphin"}])
vlm("teleocr", "TeleOCR (1.2B, secondary)", "XingChen-AGI/TeleOCR", "ocr_vlm", "Apache-2.0", True, [mlxcfg("teleocr_mlx_bf16", "XingChen-AGI/TeleOCR", "bf16 (HF weights)"),
     {"id": "teleocr_hf_mps", "runtime": "transformers-mps", "venv": "hf", "adapter": "hf_adapter", "quant": "bf16", "weights_repo": "XingChen-AGI/TeleOCR",
      "params": {"kind": "qwen25vl_remote", "repo": "XingChen-AGI/TeleOCR", "max_tokens": 4096}, "default_task": "transcribe", "timeout_s": 300, "vendor_prompt": "teleocr"}], secondary=True)
vlm("ovisocr2", "OvisOCR2 (0.8B, secondary)", "ATH-MaaS/OvisOCR2", "ocr_vlm", "Apache-2.0", True, [mlxcfg("ovisocr2_mlx_bf16", "ATH-MaaS/OvisOCR2", "bf16 (HF weights)")], secondary=True)
vlm("mineru25_pro", "MinerU2.5-Pro (1.2B, secondary)", "opendatalab/MinerU2.5-Pro-2605-1.2B", "doc_parser", "Apache-2.0", True, [mlxcfg("mineru25pro_mlx_bf16", "opendatalab/MinerU2.5-Pro-2605-1.2B", "bf16 (HF weights)")], secondary=True)

# ---------------- C. general small VLMs
for size, reps in [("0.8B", [("4bit", "mlx-community/Qwen3.5-0.8B-4bit"), ("8bit", "mlx-community/Qwen3.5-0.8B-8bit"), ("bf16", "mlx-community/Qwen3.5-0.8B-bf16")]),
                   ("2B", [("4bit", "mlx-community/Qwen3.5-2B-4bit"), ("8bit", "mlx-community/Qwen3.5-2B-MLX-8bit"), ("bf16", "mlx-community/Qwen3.5-2B-bf16")]),
                   ("4B", [("4bit", "mlx-community/Qwen3.5-4B-4bit")])]:
    sid = size.lower().replace(".", "")
    vlm(f"qwen35_{sid}", f"Qwen3.5-{size}", f"Qwen/Qwen3.5-{size}", "general_vlm", "Apache-2.0", True,
        [mlxcfg(f"qwen35_{sid}_mlx_{q}", r, q, timeout=240, enable_thinking=False) for q, r in reps], group="C")
vlm("lfm2_vl_450m", "LFM2-VL-450M", "LiquidAI/LFM2-VL-450M", "general_vlm", "LFM Open License v1.0 (free commercial use under $10M annual revenue)", "conditional",
    [mlxcfg("lfm2vl450m_mlx_4bit", "mlx-community/LFM2-VL-450M-4bit", "4bit")], group="C")
vlm("lfm25_vl_16b", "LFM2.5-VL-1.6B", "LiquidAI/LFM2.5-VL-1.6B", "general_vlm", "LFM Open License v1.0 (free commercial use under $10M annual revenue)", "conditional",
    [mlxcfg("lfm25vl16b_mlx_4bit", "mlx-community/LFM2.5-VL-1.6B-4bit", "4bit"),
     ggufcfg("lfm25vl16b_gguf_q8", "LiquidAI/LFM2.5-VL-1.6B-GGUF", "resolve:Q8_0", "resolve:mmproj", "Q8_0")], group="C",
    official_variants=["LiquidAI/LFM2.5-VL-1.6B-GGUF", "LiquidAI/LFM2.5-VL-1.6B-ONNX", "LiquidAI/LFM2.5-VL-1.6B-Extract (separate ID, not substituted)"])
vlm("smolvlm2_256m", "SmolVLM2-256M-Video-Instruct", "HuggingFaceTB/SmolVLM2-256M-Video-Instruct", "general_vlm", "Apache-2.0", True,
    [mlxcfg("smolvlm2_256m_mlx", "mlx-community/SmolVLM2-256M-Video-Instruct-mlx", "bf16 (mlx-community)", vendor="smolvlm")], group="C", resolved_from="HuggingFaceTB instruction checkpoint for SmolVLM2 256M")
for v in ("base", "large"):
    vlm(f"florence2_{v}", f"Florence-2-{v}", f"microsoft/Florence-2-{v}", "detection_captioner", "MIT", True,
        [{"id": f"florence2_{v}_hf", "runtime": "transformers-mps", "venv": "hf", "adapter": "hf_adapter", "quant": "fp16", "params": {"kind": "florence2", "repo": f"microsoft/Florence-2-{v}", "max_tokens": 1024},
          "default_task": "transcribe", "timeout_s": 120, "vendor_prompt": "florence2"}], group="C", note="Task-prompted model (<OCR>, <OCR_WITH_REGION>, <CAPTION>); evaluated on supported tasks only")
vlm("moondream2", "Moondream2", "vikhyatk/moondream2", "general_vlm", "Apache-2.0", True,
    [{"id": "moondream2_hf", "runtime": "transformers-mps", "venv": "hf", "adapter": "hf_adapter", "quant": "bf16", "params": {"kind": "moondream", "repo": "vikhyatk/moondream2", "max_tokens": 2048}, "default_task": "transcribe", "timeout_s": 180}], group="C")
for sz in ("0.5B", "1.5B"):
    vlm(f"fastvlm_{sz.lower().replace('.', '')}", f"Apple FastVLM {sz}", f"apple/FastVLM-{sz}", "general_vlm", "Apple AMLR licence: research use only (no commercial/product use)", False,
        [mlxcfg(f"fastvlm_{sz.lower().replace('.', '')}_mlx", "mlx-community/FastVLM-0.5B-bf16" if sz == "0.5B" else "apple/FastVLM-1.5B", "bf16")], group="C", research_only=True)

# ---------------- D. cloud
fam(id="gemini_38_flash", group="D", name="Gemini 3.8 Flash (cloud reference)", model_id="gemini-3.8-flash", url="https://ai.google.dev/gemini-api/docs/models", cls="cloud_reference",
    license_note="Google Gemini API terms (paid API)", commercial_ok=True, runtimes=["google-genai SDK, Developer API"],
    configs=[{"id": "gemini38flash_api", "runtime": "gemini-developer-api", "venv": "cloud", "adapter": "gemini_adapter", "quant": None, "params": {"model": "gemini-3.8-flash", "thinking_level": "low", "media_resolution": "high"}, "default_task": "extract", "timeout_s": 120, "cloud": True}])


def main():
    out = {"generated_by": "scripts/build_registry.py", "families": []}
    for f in FAM:
        repos = f.get("repos") or ([f["model_id"]] if "/" in f["model_id"] and not f["model_id"].startswith(("apple/vision", "microsoft/Windows", "tesseract", "gemini")) else [])
        info = {}
        for r in repos:
            info[r] = hf(r)
        f["upstream"] = {r: {"revision": i.get("sha"), "license_tag": i.get("license"), "params": i.get("params"), "repo_bytes": i.get("bytes"),
                             "weight_bytes": weights_bytes(i), "last_modified": i.get("last_modified"), "error": i.get("error")} for r, i in info.items()}
        if repos:
            f["revision"] = info[repos[0]].get("sha")
            f["param_count"] = info[repos[0]].get("params")
        for c in f.get("configs", []):
            wr = c.get("weights_repo") or (c["params"].get("repo") if isinstance(c.get("params"), dict) else None)
            if wr and wr not in info:
                i = hf(wr)
                info[wr] = i
                c["weights_revision"] = i.get("sha"); c["weights_repo_bytes"] = i.get("bytes"); c["weights_bytes"] = weights_bytes(i)
                c["weights_license_tag"] = i.get("license")
            elif wr:
                c["weights_revision"] = info[wr].get("sha"); c["weights_bytes"] = weights_bytes(info[wr])
            if wr and c.get("params") is not None:
                c["params"]["revision"] = c.get("weights_revision")
            if c.get("params", {}).get("engine") == "ppocr":
                c["params"]["det_rev"] = info[c["params"]["det_repo"]].get("sha"); c["params"]["rec_rev"] = info[c["params"]["rec_repo"]].get("sha")
                c["weights_bytes"] = weights_bytes(info[c["params"]["det_repo"]], (".onnx",)) + weights_bytes(info[c["params"]["rec_repo"]], (".onnx",))
        out["families"].append(f)
    (ROOT / "configs/models.yaml").write_text(yaml.safe_dump(out, sort_keys=False, width=160, allow_unicode=True))
    n = sum(len(f.get("configs", [])) for f in FAM)
    print(f"wrote configs/models.yaml: {len(FAM)} families, {n} configs")


if __name__ == "__main__":
    main()
