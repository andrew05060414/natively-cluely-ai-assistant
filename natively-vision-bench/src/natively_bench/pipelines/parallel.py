"""Measured serial vs bounded-parallel (2 workers) execution of two local OCR engines on the same
images. Parallel wall time per image = time until BOTH results are back, measured, not max() of
separately measured latencies (contention is real on 4P+6E cores)."""
from __future__ import annotations
import concurrent.futures as cf, json, sys, time
from ..paths import RUNS, DATASET
from ..registry import load_registry, config_by_id
from ..runner import Worker, load_manifest
from ..metrics.stats import latency_summary


def run(a="applevision_accurate", b="ppocrv6_tiny_onnx", set_name="screening", n=60):
    reg = load_registry()
    ca, cb = config_by_id(reg, a), config_by_id(reg, b)
    rows = load_manifest(set_name)[:n]
    wa = Worker(ca, RUNS / "main" / "logs" / f"parallel_{a}.log"); wa.start()
    wb = Worker(cb, RUNS / "main" / "logs" / f"parallel_{b}.log"); wb.start()
    req = lambda c, r, k: {"id": f"p{k}", "image": str((DATASET / r["image"]).resolve()), "task": c["default_task"], "prompt": None, "params": {}}
    for k in range(3):  # warmups
        wa.request(req(ca, rows[0], k), 120); wb.request(req(cb, rows[0], k), 120)
    ser, par, sa, sb = [], [], [], []
    with cf.ThreadPoolExecutor(2) as ex:
        for k, r in enumerate(rows):
            t = time.perf_counter(); _, ma, _ = wa.request(req(ca, r, k), 120); _, mb, _ = wb.request(req(cb, r, k), 120)
            ser.append((time.perf_counter() - t) * 1000); sa.append(ma); sb.append(mb)
            t = time.perf_counter()
            fa = ex.submit(wa.request, req(ca, r, k), 120); fb = ex.submit(wb.request, req(cb, r, k), 120)
            fa.result(); fb.result()
            par.append((time.perf_counter() - t) * 1000)
    wa.stop(); wb.stop()
    res = {"a": a, "b": b, "n": len(rows), "serial": latency_summary(ser), "parallel2": latency_summary(par), "a_alone": latency_summary(sa), "b_alone": latency_summary(sb),
           "note": "serial and parallel measured alternately on the same image (order fixed: serial then parallel)"}
    od = RUNS / "main" / "pipelines"; od.mkdir(parents=True, exist_ok=True)
    p = od / "summary.json"
    S = json.loads(p.read_text()) if p.exists() else {}
    S[f"parallel[{a}||{b}]"] = res
    p.write_text(json.dumps(S, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(*sys.argv[1:3])
