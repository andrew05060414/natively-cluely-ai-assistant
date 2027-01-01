"""CLI: python -m natively_bench <command> ...  (see README)."""
from __future__ import annotations
import argparse, json, sys, time


def main(argv=None):
    ap = argparse.ArgumentParser(prog="natively_bench")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    d = sub.add_parser("dataset"); d.add_argument("--limit", type=int)
    for name in ("smoke", "run"):
        r = sub.add_parser(name)
        r.add_argument("configs", nargs="+")
        r.add_argument("--set", default="smoke" if name == "smoke" else "screening")
        r.add_argument("--run-id", default="main")
        r.add_argument("--task")
        r.add_argument("--reps", type=int, default=1)
        r.add_argument("--warmups", type=int, default=3)
        r.add_argument("--timeout", type=float)
        r.add_argument("--ids", nargs="*")
        r.add_argument("--tag", default="")
        r.add_argument("--max-images", type=int)
    s = sub.add_parser("score"); s.add_argument("--run-id", default="main")
    rp = sub.add_parser("report"); rp.add_argument("--run-id", default="main")
    sub.add_parser("resume").add_argument("--run-id", default="main")
    c = sub.add_parser("compare"); c.add_argument("a"); c.add_argument("b"); c.add_argument("--run-id", default="main")
    a = ap.parse_args(argv)
    if a.cmd == "doctor":
        from .doctor import main as m; m()
    elif a.cmd == "dataset":
        from .dataset.build import main as m; m(["--limit", str(a.limit)] if a.limit else [])
        from .dataset.transforms import build; build()
    elif a.cmd in ("smoke", "run"):
        from .runner import run_config
        for cid in a.configs:
            run_config(cid, a.set, a.run_id, task=a.task, reps=a.reps, warmups=a.warmups, timeout=a.timeout, ids=a.ids, tag=a.tag, max_images=a.max_images)
    elif a.cmd == "score":
        from .score import score_run; score_run(a.run_id)
    elif a.cmd == "report":
        from .report import build_report; build_report(a.run_id)
    elif a.cmd == "resume":
        from .runner import resume; resume(a.run_id)
    elif a.cmd == "compare":
        from .score import compare; compare(a.run_id, a.a, a.b)


if __name__ == "__main__":
    main()
