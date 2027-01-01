"""Model worker: runs inside a model-specific venv, one model loaded per process.

Protocol (JSON lines):
  stdin  <- {"id":..., "image": "/abs.png", "task": "transcribe"|"extract"|..., "params": {...}}
  stdout -> first {"ready": true, "load_ms": ..., "info": {...}} then one response per request.
The real stdout fd is reserved for the protocol; anything libraries print goes to stderr.
"""
from __future__ import annotations
import importlib, json, os, sys, time, traceback


def main():
    proto = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)  # library prints -> stderr
    sys.stdout = sys.stderr
    adapter_mod, cfg = sys.argv[1], json.loads(sys.argv[2])
    t0 = time.perf_counter()
    try:
        mod = importlib.import_module(f"natively_bench.adapters.{adapter_mod}")
        A = mod.Adapter(cfg)
        info = A.load()
        load_ms = (time.perf_counter() - t0) * 1000
        proto.write(json.dumps({"ready": True, "load_ms": load_ms, "info": info or {}}) + "\n")
    except Exception as e:
        proto.write(json.dumps({"ready": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-4000:]}) + "\n")
        return 2
    for line in sys.stdin:
        if not line.strip():
            continue
        req = json.loads(line)
        if req.get("cmd") == "quit":
            break
        t1 = time.perf_counter()
        try:
            out = A.run(req)
            out.setdefault("timings_ms", {})
            out["timings_ms"].setdefault("worker_total", (time.perf_counter() - t1) * 1000)
            out["id"] = req["id"]
            out["ok"] = True
        except Exception as e:
            out = {"id": req["id"], "ok": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-3000:],
                   "timings_ms": {"worker_total": (time.perf_counter() - t1) * 1000}}
        proto.write(json.dumps(out, default=str) + "\n")
    try:
        A.close()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
