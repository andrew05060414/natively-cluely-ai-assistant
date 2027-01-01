"""Hugging Face transformers on Apple GPU (MPS). kinds: florence2 (native class), dolphin
(VisionEncoderDecoder, page-level 'Read text in the image.'), moondream (pinned remote code),
qwen25vl_remote (TeleOCR, pinned reviewed remote code, vendor full-page text prompt).
Timing uses torch.mps.synchronize(); memory = torch.mps.driver_allocated_memory()."""
from __future__ import annotations
import re, time


class Adapter:
    def __init__(self, cfg):
        self.cfg = cfg

    def _sync(self):
        if self.dev == "mps":
            self.torch.mps.synchronize()

    def load(self):
        import torch, transformers
        self.torch = torch
        self.dev = "mps" if torch.backends.mps.is_available() else "cpu"
        kind, repo, rev = self.cfg["kind"], self.cfg["repo"], self.cfg.get("revision")
        t0 = time.perf_counter()
        if kind == "florence2":
            from transformers import AutoProcessor, Florence2ForConditionalGeneration
            self.dtype = torch.float16
            self.model = Florence2ForConditionalGeneration.from_pretrained(repo, revision=rev, dtype=self.dtype).to(self.dev).eval()
            self.proc = AutoProcessor.from_pretrained(repo, revision=rev)
        elif kind == "dolphin":
            from transformers import AutoProcessor, VisionEncoderDecoderModel
            self.dtype = torch.float16
            self.model = VisionEncoderDecoderModel.from_pretrained(repo, revision=rev, dtype=self.dtype).to(self.dev).eval()
            self.proc = AutoProcessor.from_pretrained(repo, revision=rev)
            self.tok = self.proc.tokenizer
        elif kind == "qwen25vl_remote":
            # TeleOCR: Qwen2.5-VL vision + Qwen3-style LM in the repo's modeling_naviocr.py (reviewed, pinned revision)
            from transformers import AutoModelForImageTextToText, AutoProcessor
            self.dtype = torch.bfloat16
            self.model = AutoModelForImageTextToText.from_pretrained(repo, revision=rev, trust_remote_code=True, dtype=self.dtype).to(self.dev).eval()
            self.proc = AutoProcessor.from_pretrained(repo, revision=rev)
        elif kind == "moondream":
            from transformers import AutoModelForCausalLM
            self.dtype = torch.bfloat16
            self.model = AutoModelForCausalLM.from_pretrained(repo, revision=rev, trust_remote_code=True, dtype=self.dtype,
                                                              device_map={"": self.dev})
        else:
            raise ValueError(kind)
        self._sync()
        return {"backend": f"transformers {transformers.__version__} / torch {torch.__version__} ({self.dev}, {str(self.dtype).split('.')[-1]})",
                "load_s": time.perf_counter() - t0, "mps_alloc_gb": torch.mps.driver_allocated_memory() / 1e9 if self.dev == "mps" else None}

    def run(self, req):
        from PIL import Image
        torch = self.torch
        params = {**self.cfg, **(req.get("params") or {})}
        kind = self.cfg["kind"]
        t0 = time.perf_counter()
        im = Image.open(req["image"]).convert("RGB")
        W, H = im.size
        out = {}
        with torch.inference_mode():
            if kind == "florence2":
                task = params.get("florence_task", "<OCR_WITH_REGION>")
                inputs = self.proc(text=task, images=im, return_tensors="pt").to(self.dev, self.dtype)
                self._sync(); t1 = time.perf_counter()
                ids = self.model.generate(**inputs, max_new_tokens=params.get("max_tokens", 1024), num_beams=params.get("num_beams", 3), do_sample=False)
                self._sync(); t2 = time.perf_counter()
                raw = self.proc.batch_decode(ids, skip_special_tokens=False)[0]
                parsed = self.proc.post_process_generation(raw, task=task, image_size=(W, H))[task]
                if task == "<OCR_WITH_REGION>":
                    lines = []
                    for q, lab in zip(parsed.get("quad_boxes", []), parsed.get("labels", [])):
                        xs, ys = q[0::2], q[1::2]
                        lines.append({"text": lab.replace("</s>", "").replace("<s>", ""), "bbox": [min(xs), min(ys), max(xs), max(ys)], "confidence": None})
                    lines.sort(key=lambda l: (round(l["bbox"][1] / 10), l["bbox"][0]))
                    out["lines"] = lines
                    out["raw_text"] = "\n".join(l["text"] for l in lines)
                else:
                    out["raw_text"] = parsed if isinstance(parsed, str) else str(parsed)
                gen = int(ids.shape[-1])
            elif kind == "dolphin":
                prompt = f"<s>{req.get('prompt') or 'Read text in the image.'} <Answer/>"
                pv = self.proc(im, return_tensors="pt").pixel_values.to(self.dev, self.dtype)
                p = self.tok(prompt, add_special_tokens=False, return_tensors="pt")
                self._sync(); t1 = time.perf_counter()
                o = self.model.generate(pixel_values=pv, decoder_input_ids=p.input_ids.to(self.dev), decoder_attention_mask=p.attention_mask.to(self.dev),
                                        min_length=1, max_length=params.get("max_tokens", 4096), pad_token_id=self.tok.pad_token_id,
                                        eos_token_id=self.tok.eos_token_id, use_cache=True, bad_words_ids=[[self.tok.unk_token_id]],
                                        do_sample=False, num_beams=1, repetition_penalty=1.1)
                self._sync(); t2 = time.perf_counter()
                txt = self.tok.batch_decode(o, skip_special_tokens=False)[0]
                txt = txt.split("<Answer/>", 1)[-1]
                txt = re.sub(r"</?s>|<pad>", "", txt).strip()
                out["raw_text"] = txt
                gen = int(o.shape[-1] - p.input_ids.shape[-1])
            elif kind == "qwen25vl_remote":
                from transformers import StoppingCriteria, StoppingCriteriaList
                from .loopguard import is_looping
                prompt = req.get("prompt") or "\nPlease output the text content from the image."
                msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
                text = self.proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
                inputs = self.proc(text=[text], images=[im], return_tensors="pt").to(self.dev)
                n_in = inputs["input_ids"].shape[-1]
                tok = self.proc.tokenizer
                looped = {"v": False}

                class Guard(StoppingCriteria):
                    def __call__(s_, ids, scores, **kw):
                        n = ids.shape[-1] - n_in
                        if n and n % 64 == 0 and is_looping(tok.decode(ids[0, n_in:], skip_special_tokens=True)):
                            looped["v"] = True; return True
                        return False
                self._sync(); t1 = time.perf_counter()
                o = self.model.generate(**inputs, max_new_tokens=params.get("max_tokens", 4096), do_sample=False, no_repeat_ngram_size=100,
                                        stopping_criteria=StoppingCriteriaList([Guard()]))
                self._sync(); t2 = time.perf_counter()
                out["raw_text"] = tok.decode(o[0, n_in:], skip_special_tokens=True).strip()
                gen = int(o.shape[-1] - n_in)
                out["tokens_prompt"] = int(n_in)
                if looped["v"]:
                    out["stop_reason_override"] = "repetition_loop"
            else:  # moondream
                self._sync(); t1 = time.perf_counter()
                r = self.model.query(im, req.get("prompt") or "Transcribe the text in this image.", settings={"max_tokens": params.get("max_tokens", 2048), "temperature": 0})
                self._sync(); t2 = time.perf_counter()
                out["raw_text"] = r["answer"]
                gen = None
        mem = torch.mps.driver_allocated_memory() / 1e9 if self.dev == "mps" else None
        mx = params.get("max_tokens", 4096)
        out.update(timings_ms={"preprocess": (t1 - t0) * 1000, "inference": (t2 - t1) * 1000},
                   tokens={"generated": gen}, mps_alloc_gb=mem,
                   stop_reason=out.pop("stop_reason_override", None) or ("length" if (gen and gen >= mx - 2) else "stop"), truncated=bool(gen and gen >= mx - 2))
        return out

    def close(self):
        pass
