"""llama.cpp (Metal) adapter: spawns a private llama-server with --mmproj and talks to its
OpenAI-compatible endpoint over 127.0.0.1. Streaming gives TTFT; server 'timings' give prompt
(prefill incl. image encode) and decode ms. RSS of the server is sampled by the runner via the
worker process tree.
"""
from __future__ import annotations
import base64, json, os, socket, subprocess, sys, time, urllib.request


def _free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def _resolve(repo, revision, spec, files, mmproj=False):
    if not spec.startswith("resolve:"):
        return spec
    tok = spec.split(":", 1)[1]
    if mmproj:
        c = [f for f in files if os.path.basename(f).startswith("mmproj")]
        pref = [f for f in c if "F16" in f.upper() and "BF16" not in f.upper()] or c
        return sorted(pref)[0]
    c = [f for f in files if f.endswith(".gguf") and tok.upper() in f.upper() and not os.path.basename(f).startswith("mmproj")]
    if not c:
        raise RuntimeError(f"no GGUF matching {tok} in {repo}")
    return sorted(c, key=len)[0]


class Adapter:
    def __init__(self, cfg):
        self.cfg = cfg
        self.proc = None

    def load(self):
        from huggingface_hub import HfApi, hf_hub_download
        repo, rev = self.cfg["repo"], self.cfg.get("revision")
        files = [s.rfilename for s in HfApi().model_info(repo, revision=rev).siblings]
        mf = _resolve(repo, rev, self.cfg["model_file"], files)
        pf = _resolve(repo, rev, self.cfg["mmproj"], files, mmproj=True)
        t0 = time.perf_counter()
        mpath = hf_hub_download(repo, mf, revision=rev)
        ppath = hf_hub_download(repo, pf, revision=rev)
        dl = time.perf_counter() - t0
        self.port = _free_port()
        cmd = ["llama-server", "-m", mpath, "--mmproj", ppath, "--host", "127.0.0.1", "--port", str(self.port),
               "--ctx-size", str(self.cfg.get("ctx", 16384)), "--parallel", "1", "-ngl", "99", "--jinja",
               "--no-webui", "--temp", "0"]
        if self.cfg.get("reasoning_off", True):
            cmd += ["--reasoning", "off"]
        t1 = time.perf_counter()
        self.proc = subprocess.Popen(cmd, stdout=sys.stderr, stderr=sys.stderr, stdin=subprocess.DEVNULL)
        while True:
            if self.proc.poll() is not None:
                raise RuntimeError(f"llama-server exited rc={self.proc.returncode}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=2) as r:
                    if json.loads(r.read()).get("status") == "ok":
                        break
            except Exception:
                pass
            if time.perf_counter() - t1 > 600:
                raise RuntimeError("llama-server not healthy after 600 s")
            time.sleep(0.25)
        ver = subprocess.run(["llama-server", "--version"], capture_output=True, text=True).stderr.strip().splitlines()[0]
        return {"backend": f"llama.cpp {ver} (Metal, -ngl 99)", "model_file": mf, "mmproj_file": pf, "server_start_s": time.perf_counter() - t1,
                "file_fetch_s": dl, "server_pid": self.proc.pid}

    def run(self, req):
        params = {**self.cfg, **(req.get("params") or {})}
        b64 = base64.b64encode(open(req["image"], "rb").read()).decode()
        body = {"messages": [{"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    {"type": "text", "text": req.get("prompt") or ""}]}],
                "temperature": 0.0, "max_tokens": params.get("max_tokens", 4096), "stream": True,
                "stream_options": {"include_usage": True}, "timings_per_token": False}
        t0 = time.perf_counter()
        rq = urllib.request.Request(f"http://127.0.0.1:{self.port}/v1/chat/completions", data=json.dumps(body).encode(),
                                    headers={"Content-Type": "application/json"})
        from .loopguard import is_looping
        text, first, finish, usage, timings, nchunks = "", None, None, None, None, 0
        with urllib.request.urlopen(rq, timeout=params.get("timeout_s", 600)) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                ev = json.loads(data)
                for ch in ev.get("choices") or []:
                    d = (ch.get("delta") or {}).get("content")
                    if d:
                        if first is None:
                            first = time.perf_counter()
                        text += d
                        nchunks += 1
                        if params.get("loop_guard", True) and nchunks % 32 == 0 and is_looping(text):
                            finish = "repetition_loop"
                            break
                if finish == "repetition_loop":
                    break
                    if ch.get("finish_reason"):
                        finish = ch["finish_reason"]
                usage = ev.get("usage") or usage
                timings = ev.get("timings") or timings
        t2 = time.perf_counter()
        tm = {"ttft": ((first or t2) - t0) * 1000, "decode": (t2 - (first or t2)) * 1000, "inference": (t2 - t0) * 1000}
        if timings:
            tm["server_prompt_ms"] = timings.get("prompt_ms"); tm["server_decode_ms"] = timings.get("predicted_ms")
        return {"raw_text": text, "timings_ms": tm,
                "tokens": {"prompt": (usage or {}).get("prompt_tokens"), "generated": (usage or {}).get("completion_tokens"),
                           "generation_tps": (timings or {}).get("predicted_per_second"), "prompt_tps": (timings or {}).get("prompt_per_second")},
                "stop_reason": finish, "truncated": finish == "length"}

    def close(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except Exception:
                self.proc.kill()
