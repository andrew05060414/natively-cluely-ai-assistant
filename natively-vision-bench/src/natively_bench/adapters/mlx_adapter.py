"""MLX-VLM adapter (Apple GPU via Metal). Vendor chat template via mlx_vlm.apply_chat_template.

Timing: TTFT = request start -> first streamed token (includes image preprocessing, vision
encoder and prefill; MLX evaluates lazily so these are not separable without instrumentation).
Decode = first token -> last token. Peak memory = mx.get_peak_memory() (MLX allocator, Metal).
"""
from __future__ import annotations
import os, tempfile, time


class Adapter:
    def __init__(self, cfg):
        self.cfg = cfg

    def load(self):
        import mlx.core as mx
        from mlx_vlm import load
        import mlx_vlm
        t0 = time.perf_counter()
        if "trust_remote_code" in self.cfg:
            # explicit either way; False also stops mlx-vlm's processor patch from defaulting to remote code
            # (DeepSeek-OCR-2's repo ships torch modeling files we must not execute)
            self.model, self.processor = load(self.cfg["repo"], revision=self.cfg.get("revision"), trust_remote_code=bool(self.cfg["trust_remote_code"]))
        else:
            self.model, self.processor = load(self.cfg["repo"], revision=self.cfg.get("revision"))
        self.config = getattr(self.model, "config", None)
        mx.eval(self.model.parameters())
        self.mx = mx
        info = {"backend": f"mlx {mx.__version__} / mlx-vlm {mlx_vlm.__version__}", "device": str(mx.default_device()),
                "metal_available": bool(mx.metal.is_available()) if hasattr(mx, "metal") else None,
                "model_type": getattr(self.config, "model_type", None), "load_s": time.perf_counter() - t0,
                "active_memory_gb": mx.get_active_memory() / 1e9}
        return info

    def _prep_image(self, path, params):
        side = params.get("max_side") or self.cfg.get("max_side")
        if not side:
            return path, None
        from PIL import Image
        im = Image.open(path)
        s = side / max(im.size)
        if s >= 1:
            return path, None
        im = im.convert("RGB").resize((round(im.width * s), round(im.height * s)), Image.BICUBIC)
        fd, tmp = tempfile.mkstemp(suffix=".png"); os.close(fd)
        im.save(tmp)
        return tmp, s

    def run(self, req):
        from mlx_vlm import stream_generate
        from mlx_vlm.prompt_utils import apply_chat_template
        mx = self.mx
        params = {**self.cfg, **(req.get("params") or {})}
        t0 = time.perf_counter()
        img, scale = self._prep_image(req["image"], params)
        prompt = req.get("prompt") or ""
        if req.get("context") is not None:
            prompt = (prompt + "\n\nA fast local OCR engine produced the draft below. It is often wrong about operators, symbols, digits, "
                      "indentation and line order, and it may miss text. Treat the IMAGE as the only source of truth: use the draft only as a hint, "
                      "correct every error you can see, and output the complete corrected transcription (not a diff).\n<<<OCR DRAFT\n"
                      + req["context"][:12000] + "\nOCR DRAFT>>>")
        kw = {}
        if params.get("enable_thinking") is not None:
            kw["enable_thinking"] = params["enable_thinking"]
        formatted = apply_chat_template(self.processor, self.config, prompt, num_images=1, **kw)
        t1 = time.perf_counter()
        mx.reset_peak_memory()
        from .loopguard import is_looping
        guard = params.get("loop_guard", True)
        text, first, last, looped = "", None, None, False
        for chunk in stream_generate(self.model, self.processor, formatted, image=[img], max_tokens=params.get("max_tokens", 4096),
                                     temperature=params.get("temperature", 0.0)):
            if first is None and (chunk.text or chunk.generation_tokens):
                first = time.perf_counter()
            text += chunk.text or ""
            last = chunk
            if guard and chunk.generation_tokens % 32 == 0 and is_looping(text):
                looped = True
                break
        t2 = time.perf_counter()
        if scale is not None:
            os.unlink(img)
        gen = last.generation_tokens if last else 0
        finish = "repetition_loop" if looped else ((last.finish_reason if last else None) or ("length" if gen >= params.get("max_tokens", 4096) else "stop"))
        return {
            "raw_text": text,
            "timings_ms": {"preprocess_template": (t1 - t0) * 1000, "ttft": ((first or t2) - t0) * 1000, "decode": (t2 - (first or t2)) * 1000, "inference": (t2 - t1) * 1000},
            "tokens": {"prompt": last.prompt_tokens if last else None, "generated": gen, "prompt_tps": last.prompt_tps if last else None,
                       "generation_tps": last.generation_tps if last else None},
            "mlx_peak_memory_gb": mx.get_peak_memory() / 1e9,
            "stop_reason": finish, "truncated": finish == "length",
            "input_scale": scale,
        }

    def close(self):
        pass
