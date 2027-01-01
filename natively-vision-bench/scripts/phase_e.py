"""Phase D, stage 2 (VLM finalists chosen on dev from screening). Usage:
  phase_e.py WAIT_PID --best V --vlm V,V2 --quant Vq1,Vq2 --ocr-ctx ppocrv6_small_onnx__ocr
Steps are done-marked in runs/main/_phase_d/ and skipped on re-run."""
import argparse, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from natively_bench.runner import run_config
from natively_bench.paths import RUNS, venv_python, child_env
from phase_d import step, mod, log
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("wait_pid", type=int, nargs="?")
ap.add_argument("--best", required=True)
ap.add_argument("--vlm", default="")
ap.add_argument("--quant", default="")
ap.add_argument("--ocr-ctx", default="ppocrv6_small_onnx__ocr")
ap.add_argument("--downstream", default="applevision_accurate__ocr,ppocrv6_small_onnx__ocr,indra_ocr_cpu__ocr")
a = ap.parse_args()
while a.wait_pid:
    try:
        os.kill(a.wait_pid, 0); time.sleep(30)
    except OSError:
        break
V = a.best
# keep the whole stage awake: wake once from dark-wake (-u), then hold system + idle sleep off while we run
subprocess.run(["caffeinate", "-u", "-t", "2"])
CAFF = subprocess.Popen(["caffeinate", "-s", "-i", "-w", str(os.getpid())])
# re-run: stage-1 sustained runs were invalid (system idle-slept between steps, 2026-11-23 04:41)
step("sustained_av", lambda: mod("natively_bench.pipelines.sustained", "applevision_accurate", "12"))
step("sustained_ppsmall", lambda: mod("natively_bench.pipelines.sustained", "ppocrv6_small_onnx", "12"))
# retried here: failed in stage 1 (missing request id), fixed after stage 1 had moved on
step("persistent", lambda: mod("natively_bench.pipelines.persistent", "applevision_accurate", "ppocrv6_tiny_onnx"))
ctx_tag = "ocrctx_" + a.ocr_ctx.split("__")[0].replace("_onnx", "")
# 1. hybrid + ablations on screening (dev decisions), then holdout for the finalists
step(f"hybrid_{V}_{ctx_tag}", lambda: run_config(V, "screening", "main", task="transcribe", tag=ctx_tag, context_from=a.ocr_ctx, warmups=2))
for ms in (1024, 1536):
    step(f"resize{ms}_{V}", lambda ms=ms: run_config(V, "screening", "main", task="transcribe", tag=f"max{ms}", params_override={"max_side": ms}, warmups=2))
for q in [x for x in a.quant.split(",") if x]:
    step(f"quant_{q}", lambda q=q: run_config(q, "screening", "main", task="transcribe", warmups=2))
for v in [V] + [x for x in a.vlm.split(",") if x and x != V]:
    step(f"holdout_{v}", lambda v=v: run_config(v, "holdout", "main", task="transcribe", warmups=2))
step(f"hybrid_holdout_{V}_{ctx_tag}", lambda: run_config(V, "holdout", "main", task="transcribe", tag=ctx_tag, context_from=a.ocr_ctx, warmups=2))
step(f"variants_{V}", lambda: run_config(V, "variants", "main", task="transcribe", tag="variants", warmups=2))
step("score_all_2", lambda: mod("natively_bench", "score"))
step(f"router_{V}", lambda: mod("natively_bench.pipelines.router", "applevision_accurate", "ppocrv6_small_onnx", V))
step(f"sustained_{V}", lambda: mod("natively_bench.pipelines.sustained", V, "12", "transcribe"))
# downstream QA on the screening set
srcs = [x for x in a.downstream.split(",") if x] + [f"{V}__transcribe", f"{V}__{ctx_tag}__transcribe"]
step("downstream_contexts", lambda: mod("natively_bench.pipelines.downstream", "contexts", "screening", *srcs))
def reasoner():
    env = child_env()
    r = subprocess.run([venv_python("mlx"), "scripts/reasoner_mlx.py"], env=env, capture_output=True, text=True)
    (RUNS / "main" / "logs" / "reasoner.log").write_text(r.stdout + r.stderr)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
step("downstream_reasoner", reasoner)
step("downstream_score", lambda: mod("natively_bench.pipelines.downstream", "score"))
step("jev_gate_av", lambda: mod("natively_bench.pipelines.jev_gate", "applevision_accurate"))  # stage-1 download failed (xet)
log("stage 2 done")
