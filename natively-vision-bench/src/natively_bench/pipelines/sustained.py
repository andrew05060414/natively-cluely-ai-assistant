"""Sustained load on the fanless M4 Air: one model, batch 1, back-to-back requests for N minutes
cycling a fixed stratified image list. Records per-request latency, pmset thermal/performance
warnings, power source, swap and memory pressure every ~30 s. Reports first-minute vs last-minute
latency (throttling signal). No GPU/ANE/energy values are claimed (not observable unprivileged)."""
from __future__ import annotations
import json, os, subprocess, sys, time
from ..paths import RUNS, DATASET
from ..registry import load_registry, config_by_id, prompt_text
from ..runner import Worker, load_manifest
from .. import telemetry
from ..metrics.stats import latency_summary


def run(config_id, minutes=12.0, task=None, run_id="main"):
    cfg = config_by_id(load_registry(), config_id)
    task = task or cfg.get("default_task")
    rows = [r for r in load_manifest("screening")][:: 6]  # 20 stratified images
    od = RUNS / run_id / "sustained"; od.mkdir(parents=True, exist_ok=True)
    w = Worker(cfg, RUNS / run_id / "logs" / f"sustained_{config_id}.log")
    # -s: prevent system sleep on AC (idle-sleep assertions alone do not stop maintenance/dark-wake cycles)
    caff = subprocess.Popen(["caffeinate", "-i", "-s", "-w", str(os.getpid())])
    ready = w.start()
    prompt = prompt_text(cfg, task)
    t0 = time.time(); k = 0; lat = []; tel = []; last_tel = 0
    tel.append({**telemetry.snapshot(), "t": 0})
    while time.time() - t0 < minutes * 60:
        r = rows[k % len(rows)]; k += 1
        req = {"id": f"s{k}", "image": str((DATASET / r["image"]).resolve()), "task": task, "prompt": prompt, "params": cfg.get("task_params", {}).get(task, {})}
        resp, ms, peak = w.request(req, cfg.get("timeout_s", 240))
        lat.append({"t": time.time() - t0, "ms": ms, "ok": bool(resp and resp.get("ok")), "image_id": r["id"], "rss": peak})
        if time.time() - last_tel > 30:
            tel.append({**telemetry.snapshot(), "t": time.time() - t0}); last_tel = time.time()
    tel.append({**telemetry.snapshot(), "t": time.time() - t0})
    w.stop(); caff.kill()
    # wall-clock gaps between consecutive requests much longer than the requests themselves = the Mac slept
    gaps = [lat[i]["t"] - lat[i - 1]["t"] - lat[i]["ms"] / 1000 for i in range(1, len(lat))]
    max_gap = max(gaps) if gaps else 0.0
    # compare the same images in the first and last full passes over the list
    n = len(rows); passes = len(lat) // n
    first = [x["ms"] for x in lat[:n]]; lastp = [x["ms"] for x in lat[(passes - 1) * n: passes * n]] if passes >= 2 else []
    res = {"config": config_id, "task": task, "minutes": minutes, "requests": len(lat), "ok": sum(x["ok"] for x in lat), "passes": passes,
           "latency_all": latency_summary([x["ms"] for x in lat]), "first_pass": latency_summary(first), "last_pass": latency_summary(lastp),
           "slowdown_last_vs_first_p50": (latency_summary(lastp)["p50"] / latency_summary(first)["p50"]) if lastp else None,
           "thermal_warning_seen": any(x.get("thermal_warning") for x in tel),
           "performance_warning_seen": any(x.get("performance_warning") for x in tel),
           "max_idle_gap_s": max_gap, "valid": max_gap < 30,
           "invalid_reason": None if max_gap < 30 else f"{max_gap:.0f} s gap between requests (system sleep)",
           "telemetry": tel, "load": {k2: ready.get(k2) for k2 in ("load_ms", "spawn_to_ready_ms", "rss_after_load")}}
    (od / f"{config_id}.json").write_text(json.dumps({**res, "requests_detail": lat}, default=str))
    summ = od / "summary.json"
    S = json.loads(summ.read_text()) if summ.exists() else {}
    S[config_id] = {k2: v for k2, v in res.items() if k2 != "telemetry"}
    summ.write_text(json.dumps(S, indent=1, default=str))
    print(json.dumps(S[config_id], indent=1, default=str)[:2000])
    return res


if __name__ == "__main__":
    run(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 12.0, sys.argv[3] if len(sys.argv) > 3 else None)
