"""Sequential model queue: download -> smoke3 sanity -> smoke24 (transcribe + extract) -> score -> status.

One model process at a time (16 GB machine). Downloads of the NEXT model are prefetched in a
background thread (network-bound, not memory-heavy). HF cache is kept under the disk budget by
evicting the lowest-scoring already-evaluated weights. Resumable: finished runs are skipped by the
runner's result keys; status is persisted in configs/model_status.yaml.

usage: python scripts/drive_queue.py <config_id> [<config_id> ...] [--set smoke] [--tasks transcribe,extract]
"""
from __future__ import annotations
import argparse, json, os, shutil, statistics, subprocess, sys, threading, time, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("HF_HOME", str(ROOT / ".data" / "hf_cache"))
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
import yaml  # noqa: E402
from natively_bench.registry import load_registry, config_by_id  # noqa: E402
from natively_bench.runner import run_config  # noqa: E402
from natively_bench.score import score_file  # noqa: E402
from natively_bench.paths import RUNS  # noqa: E402

STATUS = ROOT / "configs" / "model_status.yaml"
BUDGET_GB = float(os.environ.get("NVB_DISK_BUDGET_GB", 35))
HUB = (Path(os.environ["HF_HOME"]) / "hub").resolve()
LOG = ROOT / "runs" / "main" / "_queue.log"


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def load_status():
    return yaml.safe_load(STATUS.read_text()) or {}


def set_status(cid, **kw):
    st = load_status()
    st.setdefault(cid, {}).update(kw)
    STATUS.write_text(yaml.safe_dump(st, sort_keys=False))


def repo_dir(repo):
    return HUB / ("models--" + repo.replace("/", "--"))


def cache_gb():
    return sum(f.stat().st_size for f in HUB.rglob("*") if f.is_file() and not f.is_symlink()) / 1e9 if HUB.exists() else 0


def download(cfg):
    repo = (cfg.get("params") or {}).get("repo") or cfg.get("weights_repo")
    if cfg.get("runtime") in ("transformers-mps",) and repo:
        from huggingface_hub import snapshot_download
        t0 = time.time()
        p = snapshot_download(repo, revision=(cfg.get("params") or {}).get("revision"))
        return {"path": "<hf_cache>/" + Path(p).resolve().relative_to(HUB).as_posix(), "download_s": round(time.time() - t0, 1)}
    if not repo or cfg.get("runtime") not in ("mlx-vlm",):
        return None
    from huggingface_hub import snapshot_download
    t0 = time.time()
    p = snapshot_download(repo, revision=(cfg.get("params") or {}).get("revision") or cfg.get("weights_revision"),
                          allow_patterns=["*.json", "*.safetensors", "*.py", "*.txt", "*.model", "*.tiktoken", "*.jinja", "*.md"])
    return {"path": "<hf_cache>/" + Path(p).resolve().relative_to(HUB).as_posix(), "download_s": round(time.time() - t0, 1)}


def smoke_score(run_file: Path):
    out = score_file(run_file, RUNS / "main" / "metrics")
    cer = [min(1.0, c["primary"]["cer_norm"]) for r in out for c in (r.get("code_layout") if r.get("code_layout") is not None else r.get("code")) or []]
    txt = [r["text_raw"]["line_recall_fuzzy90"] for r in out if r.get("text_raw") and r["text_raw"]["line_recall_fuzzy90"] is not None]
    lat = [r["wall_ms"] for r in out if r.get("ok")]
    return {"n": len(out), "ok": sum(1 for r in out if r.get("ok")), "code_cer_mean": round(statistics.mean(cer), 4) if cer else None,
            "line_recall_fuzzy90": round(statistics.mean(txt), 4) if txt else None, "p50_ms": round(statistics.median(lat)) if lat else None}


def evict_for(need_gb, protect):
    st = load_status()
    while cache_gb() + need_gb > BUDGET_GB:
        cands = []
        for cid, s in st.items():
            if cid in protect or not s.get("weights_repo") or s.get("evicted") or s.get("keep"):
                continue
            if not repo_dir(s["weights_repo"]).exists():
                continue
            sc = (s.get("smoke_transcribe") or {}).get("code_cer_mean")
            cands.append((sc if sc is not None else 9, cid))
        if not cands:
            log(f"cannot evict further; cache {cache_gb():.1f} GB + {need_gb:.1f} GB > {BUDGET_GB}")
            return
        cands.sort(reverse=True)  # worst CER first
        _, cid = cands[0]
        shutil.rmtree(repo_dir(st[cid]["weights_repo"]), ignore_errors=True)
        set_status(cid, evicted=time.strftime("%Y-%m-%dT%H:%M"))
        st = load_status()
        log(f"evicted {cid} weights (cache now {cache_gb():.1f} GB)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("configs", nargs="+")
    ap.add_argument("--set", default="smoke")
    ap.add_argument("--tasks", default="transcribe,extract")
    ap.add_argument("--screen", action="store_true", help="also run the screening-120 set while weights are on disk")
    a = ap.parse_args()
    reg = load_registry()
    cfgs = [config_by_id(reg, c) for c in a.configs]
    pre = {}

    def prefetch(cfg):
        try:
            pre[cfg["id"]] = ("ok", download(cfg))
        except Exception as e:
            pre[cfg["id"]] = ("err", f"{type(e).__name__}: {e}")

    th = None
    for i, cfg in enumerate(cfgs):
        cid = cfg["id"]
        repo = (cfg.get("params") or {}).get("repo") or cfg.get("weights_repo")
        set_status(cid, weights_repo=repo if cfg.get("runtime") in ("mlx-vlm", "transformers-mps") else None)
        evict_for((cfg.get("weights_bytes") or 0) / 1e9, protect={cid})
        if th is None:
            prefetch(cfg)
        else:
            th.join()
        kind, info = pre.get(cid, ("ok", None))
        # start prefetching the next model while this one runs
        if i + 1 < len(cfgs):
            nxt = cfgs[i + 1]
            evict_for((cfg.get("weights_bytes") or 0) / 1e9 + (nxt.get("weights_bytes") or 0) / 1e9, protect={cid, nxt["id"]})
            th = threading.Thread(target=prefetch, args=(nxt,), daemon=True); th.start()
        else:
            th = None
        if kind == "err":
            log(f"{cid}: download failed: {info}")
            set_status(cid, status="download_failed", error=str(info)[:500])
            continue
        if info:
            set_status(cid, download=info)
            log(f"{cid}: weights ready ({info['download_s']} s)")
        tasks = a.tasks.split(",") if cfg.get("default_task") in ("transcribe", "extract", None) else [cfg["default_task"]]
        if cfg.get("default_task") == "gate":
            tasks = ["gate"]
        try:
            run_config(cid, "smoke3", "main", task=tasks[0], warmups=1)
            f3 = RUNS / "main" / "raw" / f"{cid}__{tasks[0]}.jsonl"
            rows = [json.loads(l) for l in f3.read_text().splitlines() if l.strip()] if f3.exists() else []
            if not rows:
                log(f"{cid}: smoke3 produced no rows (worker failed to load; see runs/main/logs/{cid}.log)")
                set_status(cid, status="load_failed", error="worker failed to load; see log")
                continue
            if rows and not any(r.get("ok") for r in rows):
                err = rows[-1].get("error")
                log(f"{cid}: smoke3 all failed: {str(err)[:300]}")
                set_status(cid, status="smoke_failed", error=str(err)[:800])
                continue
            ocr_only = cfg.get("cls") in ("ocr_vlm", "doc_parser", "detection_captioner")
            for task in tasks:
                if task == "extract" and ocr_only:
                    # OCR-specialised models: JSON track documented on smoke3 only (time budget); transcription is their primary track
                    run_config(cid, "smoke3", "main", task=task, warmups=1)
                    set_status(cid, extract_scope="smoke3 only (OCR-specialised model)")
                    continue
                run_config(cid, a.set, "main", task=task, warmups=2)
            res = {}
            for task in tasks:
                f = RUNS / "main" / "raw" / f"{cid}__{task}.jsonl"
                if f.exists():
                    res[f"smoke_{task}"] = smoke_score(f)
            set_status(cid, status="smoke_ok", **res)
            log(f"{cid}: smoke {json.dumps(res)}")
            if a.screen:
                # fair screening on the fixed stratified 120: primary track always; JSON extraction
                # track only when the model produced valid JSON on >= half of the smoke images
                stasks = [tasks[0]]
                if "extract" in tasks and not ocr_only:
                    md = RUNS / "main" / "metrics" / f"{cid}__extract.jsonl"
                    rows = [json.loads(l) for l in md.read_text().splitlines() if l.strip()] if md.exists() else []
                    jv = [bool((r.get("json") or {}).get("valid")) for r in rows]
                    if jv and sum(jv) / len(jv) >= 0.5:
                        stasks.append("extract")
                    else:
                        set_status(cid, screening_extract_skipped=f"smoke JSON valid {sum(jv)}/{len(jv)} < 50%")
                for task in stasks:
                    run_config(cid, "screening", "main", task=task, warmups=2)
                    f = RUNS / "main" / "raw" / f"{cid}__{task}.jsonl"
                    res[f"screening_{task}"] = smoke_score(f)
                set_status(cid, status="screened", **res)
                log(f"{cid}: screened {json.dumps({k: v for k, v in res.items() if k.startswith('screening')})}")
        except Exception as e:
            log(f"{cid}: ERROR {type(e).__name__}: {e}")
            set_status(cid, status="error", error=f"{type(e).__name__}: {e}"[:800], tb=traceback.format_exc()[-1500:])
    log("queue done")


if __name__ == "__main__":
    main()
