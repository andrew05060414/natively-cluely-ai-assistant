"""Image-swap sanity test: score each output against the ground truth of a DIFFERENT image from the
same scenario (fixed derangement). A sound evaluator must show a large drop; if it does not, the
metric is rewarding generic text rather than reading the image."""
from __future__ import annotations
import json, random
from collections import defaultdict
from ..paths import RUNS
from ..score import score_row, gt


def run(run_id="main", max_files=None):
    out = {}
    files = sorted(p for p in (RUNS / run_id / "raw").glob("*.jsonl") if not p.name.startswith("_"))
    for p in files[: max_files or None]:
        rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        rows = [r for r in rows if r.get("ok")]
        by_sc = defaultdict(list)
        for r in rows:
            by_sc[gt(r["image_id"])["scenario"]].append(r)
        rng = random.Random(7)
        true_c, swap_c, true_t, swap_t = [], [], [], []
        for sc, rs in by_sc.items():
            if len(rs) < 2:
                continue
            ids = [r["image_id"] for r in rs]
            perm = ids[1:] + ids[:1]  # derangement
            for r, other in zip(rs, perm):
                a = score_row(r)
                b = score_row({**r, "image_id": other})
                for s, (C, T) in ((a, (true_c, true_t)), (b, (swap_c, swap_t))):
                    code = s.get("code_layout") if s.get("code_layout") is not None else s.get("code")
                    for c in code or []:
                        C.append(min(1, c["primary"]["cer_norm"]))
                    tr = (s.get("text_layout") or s.get("text_raw") or {}).get("line_recall_fuzzy90")
                    if tr is not None:
                        T.append(tr)
        m = lambda v: sum(v) / len(v) if v else None
        out[p.stem] = {"n_rows": len(rows), "code_cer_true": m(true_c), "code_cer_swapped": m(swap_c), "text_recall_true": m(true_t), "text_recall_swapped": m(swap_t)}
    od = RUNS / run_id / "image_swap"; od.mkdir(parents=True, exist_ok=True)
    ok = all((v["text_recall_swapped"] or 0) < 0.5 * (v["text_recall_true"] or 1) for v in out.values() if v["text_recall_true"])
    res = {"passed": ok, "rule": "swapped text recall < 50% of true text recall for every config", "configs": out}
    (od / "summary.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    r = run()
    print("passed:", r["passed"])
    for k, v in r["configs"].items():
        print(f"{k:40s} codeCER true {v['code_cer_true'] or 0:.3f} swapped {v['code_cer_swapped'] or 0:.3f} | text recall true {v['text_recall_true'] or 0:.3f} swapped {v['text_recall_swapped'] or 0:.3f}")
