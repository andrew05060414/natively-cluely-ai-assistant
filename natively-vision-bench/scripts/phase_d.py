"""Phase D, stage 1 (no VLM decisions needed): runs after the screening queue exits so latency is
not contended. Each step writes a done-marker in runs/main/_phase_d/ and is skipped on re-run."""
import json, os, subprocess, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from natively_bench.paths import RUNS, child_env
from natively_bench.runner import run_config

M = RUNS / "main" / "_phase_d"; M.mkdir(parents=True, exist_ok=True)
LOG = RUNS / "main" / "_queue.log"
PY = sys.executable


def log(s):
    with open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S ") + "[phase_d] " + s + "\n")


def step(name, fn):
    if (M / name).exists():
        return
    log(f"{name}: start")
    t = time.time()
    try:
        fn()
        (M / name).write_text(str(time.time() - t))
        log(f"{name}: done in {time.time() - t:.0f} s")
    except Exception as e:
        log(f"{name}: ERROR {type(e).__name__}: {e}")
        (M / f"{name}.err").write_text(traceback.format_exc())


def mod(m, *args):
    env = child_env()  # HF_HOME/XDG caches on the data volume, telemetry off
    r = subprocess.run([PY, "-m", m, *args], env=env, capture_output=True, text=True)
    (RUNS / "main" / "logs" / f"phase_d_{m.split('.')[-1]}_{'_'.join(args)[:60]}.log").write_text(r.stdout + "\n" + r.stderr)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])


OCR_FINAL = ["applevision_accurate", "applevision_accurate_corr", "applevision_fast", "ppocrv6_tiny_onnx", "ppocrv6_small_onnx",
             "ppocrv6_medium_onnx", "tesseract_psm11", "mirage_dense_c01", "indra_ocr_cpu"]

if __name__ == "__main__":
    wait_pid = int(sys.argv[1]) if len(sys.argv) > 1 else None
    while wait_pid:
        try:
            os.kill(wait_pid, 0); time.sleep(30)
        except OSError:
            break
    step("smoke_indra", lambda: run_config("indra_ocr_cpu", "smoke", "main", warmups=3))
    step("screen_indra", lambda: run_config("indra_ocr_cpu", "screening", "main", warmups=2))
    for c in OCR_FINAL:
        step(f"holdout_{c}", lambda c=c: run_config(c, "holdout", "main", warmups=3))
    for c in ["applevision_accurate", "ppocrv6_tiny_onnx", "ppocrv6_small_onnx", "indra_ocr_cpu"]:
        step(f"variants_{c}", lambda c=c: run_config(c, "variants", "main", warmups=2, tag="variants"))
    step("persistent", lambda: mod("natively_bench.pipelines.persistent", "applevision_accurate", "ppocrv6_tiny_onnx"))
    step("parallel_av_tiny", lambda: mod("natively_bench.pipelines.parallel", "applevision_accurate", "ppocrv6_tiny_onnx"))
    step("parallel_av_small", lambda: mod("natively_bench.pipelines.parallel", "applevision_accurate", "ppocrv6_small_onnx"))
    step("parallel_av_mirage", lambda: mod("natively_bench.pipelines.parallel", "applevision_accurate", "mirage_dense_c01"))
    step("score_all", lambda: mod("natively_bench", "score"))
    step("router_ocr", lambda: mod("natively_bench.pipelines.router", "applevision_accurate", "ppocrv6_small_onnx"))
    step("jev_gate_av", lambda: mod("natively_bench.pipelines.jev_gate", "applevision_accurate"))
    step("sustained_av", lambda: mod("natively_bench.pipelines.sustained", "applevision_accurate", "12"))
    step("sustained_ppsmall", lambda: mod("natively_bench.pipelines.sustained", "ppocrv6_small_onnx", "12"))
    step("sanity", lambda: mod("natively_bench.pipelines.sanity"))
    log("stage 1 done")
