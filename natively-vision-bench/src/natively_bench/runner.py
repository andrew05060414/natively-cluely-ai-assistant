"""Benchmark runner: one model config at a time, resumable JSONL result store.

Result key = dataset_version + image sha256 + model id/revision + runtime + quant + prompt hash
             + config hash + task + repetition. Rows are appended atomically (one line, flushed).
Timeouts kill the worker (recorded as failure, never dropped) and the worker is restarted.
"""
from __future__ import annotations
import hashlib, json, os, queue, subprocess, sys, threading, time
from pathlib import Path

from .paths import ROOT, RUNS, DATASET, child_env, venv_python
from . import telemetry
from .registry import load_registry, config_by_id, prompt_text


def sha(s: str, n=12) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:n]


def load_manifest(set_name: str | None = None, split: str | None = None, ids: list[str] | None = None):
    rows = [json.loads(l) for l in (DATASET / "manifest.jsonl").read_text().splitlines() if l.strip()]
    if set_name and set_name != "all":
        if set_name in ("smoke3",):
            pick = ["cc_fmp_base"]
            # dense text + diagram representatives from smoke set
            sm = [r for r in rows if "smoke" in r["sets"]]
            pick += [next(r["id"] for r in sm if r["scenario"] == "documents"), next(r["id"] for r in sm if r["scenario"] == "system_design")]
            rows = [r for r in rows if r["id"] in pick]
        elif set_name == "holdout":
            rows = [r for r in rows if r["split"] == "holdout"]
        elif set_name == "variants":
            rows = [json.loads(l) for l in (DATASET / "variants_manifest.jsonl").read_text().splitlines() if l.strip()]
        elif set_name == "user":
            p = DATASET / "user_manifest.jsonl"
            rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []
        else:
            rows = [r for r in rows if set_name in r["sets"]]
    if split:
        rows = [r for r in rows if r["split"] == split]
    if ids:
        rows = [r for r in rows if r["id"] in ids]
    return rows


class Worker:
    def __init__(self, cfg: dict, log_path: Path):
        self.cfg, self.log_path = cfg, log_path
        self.proc = None

    def start(self, timeout=900):
        py = venv_python(self.cfg["venv"])
        env = child_env(self.cfg.get("env"))
        self.log = open(self.log_path, "a")
        t0 = time.perf_counter()
        self.proc = subprocess.Popen([py, "-m", "natively_bench.worker", self.cfg["adapter"], json.dumps(self.cfg["params"])],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, text=True, bufsize=1, env=env, cwd=str(ROOT))
        self.sampler = telemetry.TreeRSSSampler(self.proc.pid, 0.1).start()
        self.q: queue.Queue = queue.Queue()
        threading.Thread(target=self._reader, daemon=True).start()
        try:
            ready = self.q.get(timeout=timeout)
        except queue.Empty:
            self.kill(); raise RuntimeError(f"worker load timeout after {timeout}s")
        ready["spawn_to_ready_ms"] = (time.perf_counter() - t0) * 1000
        ready["rss_after_load"] = self.sampler.peak
        if not ready.get("ready"):
            self.kill()
            raise RuntimeError(ready.get("error", "worker failed") + "\n" + ready.get("trace", ""))
        return ready

    def _reader(self):
        for line in self.proc.stdout:
            try:
                self.q.put(json.loads(line))
            except Exception:
                pass
        self.q.put(None)

    def request(self, req: dict, timeout: float):
        self.sampler.reset_peak()
        t0 = time.perf_counter()
        self.proc.stdin.write(json.dumps(req) + "\n"); self.proc.stdin.flush()
        try:
            r = self.q.get(timeout=timeout)
        except queue.Empty:
            return None, (time.perf_counter() - t0) * 1000, self.sampler.peak
        return r, (time.perf_counter() - t0) * 1000, self.sampler.peak

    def kill(self):
        if self.proc and self.proc.poll() is None:
            try:
                import psutil
                for c in psutil.Process(self.proc.pid).children(recursive=True):
                    c.kill()
            except Exception:
                pass
            self.proc.kill()
        try:
            self.sampler.stop()
        except Exception:
            pass

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.write(json.dumps({"cmd": "quit"}) + "\n"); self.proc.stdin.flush()
                self.proc.wait(timeout=30)
            except Exception:
                pass
        self.kill()


def result_key(row: dict) -> str:
    return "|".join(str(row.get(k)) for k in ("dataset_version", "image_sha", "config_id", "revision", "runtime", "quant", "prompt_hash", "config_hash", "task", "rep"))


def existing_keys(path: Path) -> set:
    if not path.exists():
        return set()
    keys = set()
    for l in path.read_text().splitlines():
        try:
            keys.add(json.loads(l)["key"])
        except Exception:
            pass
    return keys


def run_config(config_id: str, set_name: str, run_id: str, *, task: str | None = None, reps: int = 1, warmups: int = 3,
               timeout: float | None = None, ids: list[str] | None = None, image_override: dict | None = None,
               tag: str = "", max_images: int | None = None, params_override: dict | None = None,
               context_from: str | None = None):
    reg = load_registry()
    cfg = config_by_id(reg, config_id)
    if params_override:
        assert tag, "params_override requires a tag so ablation rows never mix with base rows"
        cfg = {**cfg, "params": {**cfg["params"], **params_override}}
    task = task or cfg.get("default_task", "transcribe")
    timeout = timeout or cfg.get("timeout_s", 120)
    rows = load_manifest(set_name, ids=ids)
    if max_images:
        rows = rows[:max_images]
    ctx_map = None
    if context_from:
        assert tag, "context_from requires a tag"
        from .layout import structure
        ctx_map = {}
        for l in (RUNS / run_id / "raw" / f"{context_from}.jsonl").read_text().splitlines():
            if l.strip():
                x = json.loads(l)
                if x.get("ok") and x.get("lines") is not None:
                    gtp = json.loads((DATASET / "ground_truth" / f"{x['image_id']}.json").read_text())["image"]
                    ctx_map[x["image_id"]] = structure(x["lines"], gtp["width"], gtp["height"])["text_reconstructed"]
                elif x.get("ok"):
                    ctx_map[x["image_id"]] = x.get("raw_text") or ""
    run_dir = RUNS / run_id
    (run_dir / "raw").mkdir(parents=True, exist_ok=True); (run_dir / "logs").mkdir(parents=True, exist_ok=True)
    out_path = run_dir / "raw" / f"{config_id}{('__' + tag) if tag else ''}__{task}.jsonl"
    done = existing_keys(out_path)
    prompt = prompt_text(cfg, task)
    phash = sha(prompt or "")
    chash = sha(json.dumps(cfg["params"], sort_keys=True))
    base = {"dataset_version": "v1.0", "config_id": config_id, "model_id": cfg["model_id"], "revision": cfg.get("revision"), "runtime": cfg["runtime"],
            "quant": cfg.get("quant"), "prompt_hash": phash, "config_hash": chash, "task": task, "set": set_name, "tag": tag}
    todo = []
    for r in rows:
        for rep in range(reps):
            row = {**base, "image_id": r["id"], "image_sha": r["sha256"], "rep": rep}
            row["key"] = result_key(row)
            if row["key"] not in done:
                todo.append((r, row))
    if not todo:
        print(f"[{config_id}/{task}] nothing to do ({len(done)} done)", flush=True)
        return out_path
    print(f"[{config_id}/{task}] {len(todo)} requests on set={set_name} (done {len(done)}) timeout={timeout}s", flush=True)
    w = Worker(cfg, run_dir / "logs" / f"{config_id}.log")
    caff = subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])
    tel0 = telemetry.snapshot()
    try:
        ready = w.start()
    except Exception as e:
        rec = {**base, "event": "load_failed", "error": str(e)[:4000], "telemetry": tel0, "t": time.time()}
        with open(run_dir / "raw" / "_load_failures.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"[{config_id}] LOAD FAILED: {str(e)[:500]}", flush=True)
        caff.kill()
        return None
    load_ev = {**base, "event": "load", "load_ms": ready["load_ms"], "spawn_to_ready_ms": ready["spawn_to_ready_ms"],
               "rss_after_load": ready["rss_after_load"], "info": ready.get("info"), "telemetry": tel0, "t": time.time()}
    with open(run_dir / "raw" / "_loads.jsonl", "a") as f:
        f.write(json.dumps(load_ev, default=str) + "\n")
    print(f"[{config_id}] loaded in {ready['load_ms']:.0f} ms, rss {ready['rss_after_load'] / 1e6:.0f} MB; info={json.dumps(ready.get('info'), default=str)[:300]}", flush=True)
    # warmups on the first image (not scored)
    first = todo[0][0]
    for k in range(warmups):
        img = str(DATASET / first["image"]) if not image_override else image_override.get(first["id"], str(DATASET / first["image"]))
        r, ms, _ = w.request({"id": f"warmup{k}", "image": img, "task": task, "prompt": prompt, "params": cfg.get("task_params", {}).get(task, {})}, timeout)
        if r is None:
            print(f"[{config_id}] warmup timeout", flush=True)
            w.kill(); ready = w.start()
            break
    n_ok = n_fail = 0
    t_start = time.time()
    with open(out_path, "a") as f:
        for i, (r, row) in enumerate(todo):
            img = str((DATASET / r["image"]).resolve()) if not image_override else image_override.get(r["id"], str((DATASET / r["image"]).resolve()))
            req = {"id": r["id"], "image": img, "task": task, "prompt": prompt, "params": cfg.get("task_params", {}).get(task, {})}
            if ctx_map is not None:
                req["context"] = ctx_map.get(r["id"], "")
                rec_ctx = {"context_from": context_from, "context_chars": len(req["context"])}
            else:
                rec_ctx = {}
            tel = telemetry.power_state() if i % 10 == 0 else None
            resp, wall_ms, peak = w.request(req, timeout)
            rec = {**row, **rec_ctx, "t": time.time(), "wall_ms": wall_ms, "rss_peak": peak, "power": tel}
            if resp is None:
                rec.update(ok=False, error=f"timeout after {timeout}s", status="timeout")
                n_fail += 1
                w.kill()
                try:
                    ready = w.start()
                    rec["restart_load_ms"] = ready["load_ms"]
                except Exception as e:
                    rec["restart_error"] = str(e)[:500]
                    f.write(json.dumps(rec, default=str) + "\n"); f.flush()
                    print(f"[{config_id}] worker could not restart: {e}", flush=True)
                    break
            else:
                rec.update(resp)
                rec["status"] = "ok" if resp.get("ok") else "error"
                n_ok += resp.get("ok", False); n_fail += (not resp.get("ok", False))
            f.write(json.dumps(rec, default=str) + "\n"); f.flush()
            if (i + 1) % 10 == 0 or i == len(todo) - 1:
                el = time.time() - t_start
                print(f"[{config_id}/{task}] {i + 1}/{len(todo)} ok={n_ok} fail={n_fail} elapsed={el:.0f}s last={wall_ms:.0f}ms rss={peak / 1e6:.0f}MB", flush=True)
    w.stop()
    caff.kill()
    with open(run_dir / "raw" / "_loads.jsonl", "a") as f:
        f.write(json.dumps({**base, "event": "done", "n_ok": n_ok, "n_fail": n_fail, "telemetry": telemetry.snapshot(), "t": time.time()}, default=str) + "\n")
    return out_path
