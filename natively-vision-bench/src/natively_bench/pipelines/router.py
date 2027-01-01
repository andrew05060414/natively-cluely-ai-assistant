"""Confidence/routing gate + hybrid pipelines, evaluated from stored raw outputs.

Local tier = OCR engine A (+ layoutv1). Risk features come only from what the local tier can see
at run time (never from labels): engine confidences, A-vs-B line disagreement on code-like rows,
Unicode look-alikes inside code rows (‹ › “ ” ’ – • ×), median text height (px), code-row share,
gutter/indent anomalies, image size. A logistic-regression risk model is fit on split=dev ONLY and
thresholds are chosen on dev; holdout reports risk-coverage, false-accept and escalation rates.

Label 'unacceptable' (what the gate tries to predict): any code block with normalised CER > 0.02,
or a wrong one-symbol critical line, or (no code) fuzzy line recall < 0.85.

Pipelines compared on identical images:
  ocr_only[A]           accept everything from A
  consensus[A,B]        per-line: where A and B disagree on a code row, take B's line (B=PP-OCR) when
                        B confidence >= A's, else A; reported both ways (serial latency = A + B)
  gate[A -> V]          accept A when risk < t else use escalation model V (local VLM) output
  gate[A -> V -> cloud] same with a second threshold (cloud rows only if a cloud run exists)
  vlm_only[V]
Latency of a composed pipeline = measured per-image latencies summed along the executed path
(serial). Bounded-parallel A||B is measured separately in pipelines/parallel.py.
"""
from __future__ import annotations
import json, math, re
from collections import defaultdict

from ..paths import RUNS
from ..aggregate import load_metrics
from ..layout import structure, CODE_STRONG, NUM_ONLY

LOOKALIKE = re.compile(r"[‹›“”‘’–—•×÷≤≥≠⟨⟩]")


def _raw(run_id, cid, task):
    p = RUNS / run_id / "raw" / f"{cid}__{task}.jsonl"
    d = {}
    if p.exists():
        for l in p.read_text().splitlines():
            if l.strip():
                r = json.loads(l); d[r["image_id"]] = r
    return d


def _norm(s):
    return " ".join((s or "").split())


def features(a_row, b_row, W, H):
    la = a_row.get("lines") or []
    lb = (b_row or {}).get("lines") or []
    sa = structure(la, W, H)
    code_rows = [l for l in la if CODE_STRONG.search(l["text"])]
    ca = [l.get("confidence") for l in la if l.get("confidence") is not None]
    cb = [l.get("confidence") for l in lb if l.get("confidence") is not None]
    setb = {_norm(l["text"]) for l in lb}
    dis = sum(1 for l in code_rows if _norm(l["text"]) not in setb) / len(code_rows) if code_rows and lb else 0.0
    hts = sorted(l["bbox"][3] - l["bbox"][1] for l in la) or [20]
    rec = sa["record"]
    return {
        "n_lines": len(la), "code_share": len(code_rows) / max(1, len(la)), "has_code": float(bool(rec.get("code_blocks"))),
        "disagree_code": dis, "lookalike_rows": sum(1 for l in code_rows if LOOKALIKE.search(l["text"])),
        "conf_min_a": min(ca) if ca else 1.0, "conf_mean_a": sum(ca) / len(ca) if ca else 1.0,
        "conf_min_b": min(cb) if cb else 1.0, "low_conf_b": sum(1 for c in cb if c < 0.9) / max(1, len(cb)),
        "text_h_med": hts[len(hts) // 2] / max(1.0, H / 1000), "megapixels": W * H / 1e6,
        "gutter": float(any(cb_.get("visible_line_numbers") for cb_ in rec.get("code_blocks") or [])),
        "empty": float(len(la) == 0),
    }


def unacceptable(m):
    if m.get("critical_line") and not m["critical_line"]["correct"]:
        return 1
    code = m.get("code_layout") if m.get("code_layout") is not None else m.get("code")
    if code:
        return int(any(min(1, c["primary"]["cer_norm"]) > 0.02 for c in code))
    tr = (m.get("text_layout") or m.get("text_raw") or {}).get("line_recall_fuzzy90")
    return int(tr is None or tr < 0.85)


def quality(m):
    """per-image continuous quality used for pipeline comparison (lower = better)."""
    code = m.get("code_layout") if m.get("code_layout") is not None else m.get("code")
    if code:
        return sum(min(1, c["primary"]["cer_norm"]) for c in code) / len(code)
    tr = (m.get("text_layout") or m.get("text_raw") or {}).get("line_recall_fuzzy90")
    return 1 - (tr or 0)


def fit_logreg(X, y, l2=1.0, iters=3000, lr=0.1):
    import numpy as np
    X = np.asarray(X, float); y = np.asarray(y, float)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    w = np.zeros(Z.shape[1]); b = 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        g = Z.T @ (p - y) / len(y) + l2 * w / len(y)
        w -= lr * g; b -= lr * (p - y).mean()
    return {"w": w.tolist(), "b": b, "mu": mu.tolist(), "sd": sd.tolist()}


def predict(model, X):
    import numpy as np
    Z = (np.asarray(X, float) - np.asarray(model["mu"])) / np.asarray(model["sd"])
    return (1 / (1 + np.exp(-(Z @ np.asarray(model["w"]) + model["b"])))).tolist()


def evaluate(run_id="main", A="applevision_accurate", B="ppocrv6_small_onnx", V=None, V_task="transcribe", tag=""):
    mets = defaultdict(dict)
    for m in load_metrics(run_id):
        mets[(m["config_id"], m["task"])][m["image_id"]] = m
    ma, mb = mets[(A, "ocr")], mets[(B, "ocr")]
    ra, rb = _raw(run_id, A, "ocr"), _raw(run_id, B, "ocr")
    mv = mets.get((V, V_task), {}) if V else {}
    ids = [i for i in ma if i in mb and i in ra and i in rb]
    from ..score import gt
    F, Y, split = {}, {}, {}
    for i in ids:
        g = gt(i)
        F[i] = features(ra[i], rb[i], g["image"]["width"], g["image"]["height"])
        Y[i] = unacceptable(ma[i]); split[i] = g["split"]
    keys = sorted(next(iter(F.values())).keys())
    dev = [i for i in ids if split[i] == "dev"]
    hold = [i for i in ids if split[i] == "holdout"]
    if len(dev) < 30:
        return {"error": f"need dev rows for {A} and {B}; have {len(dev)}"}
    model = fit_logreg([[F[i][k] for k in keys] for i in dev], [Y[i] for i in dev])
    risk = dict(zip(ids, predict(model, [[F[i][k] for k in keys] for i in ids])))
    # choose threshold on dev: largest coverage with dev false-accept rate <= 5%
    def stats(sub, t):
        acc = [i for i in sub if risk[i] < t]
        fa = sum(Y[i] for i in acc)
        return {"coverage": len(acc) / len(sub) if sub else None, "false_accept_rate": fa / len(acc) if acc else 0.0,
                "false_accepts": fa, "accepted": len(acc), "n": len(sub), "base_unacceptable": sum(Y[i] for i in sub) / len(sub) if sub else None}
    grid = sorted({0.0, 1.01} | {round(risk[i], 4) + 1e-6 for i in dev})
    best_t = max((t for t in grid if stats(dev, t)["false_accept_rate"] <= 0.05), key=lambda t: stats(dev, t)["coverage"], default=0.0)
    curve = [{"t": t, **stats(hold, t)} for t in [x / 20 for x in range(0, 21)]]
    res = {"A": A, "B": B, "V": V, "features": keys, "model": model, "threshold_dev": best_t, "dev_at_t": stats(dev, best_t),
           "holdout_at_t": stats(hold, best_t) if hold else None, "holdout_curve": curve if hold else None,
           "label": "unacceptable = code CER>0.02 or wrong critical line or (no code) line recall<0.85"}
    # pipelines on each split where all inputs exist
    for name, sub in (("dev", dev), ("holdout", hold)):
        if not sub:
            continue
        def lat(m):
            return m.get("wall_ms") or 0
        P = {}
        P[f"ocr_only[{A}]"] = [(quality(ma[i]), Y[i], lat(ma[i])) for i in sub]
        P[f"ocr_only[{B}]"] = [(quality(mb[i]), unacceptable(mb[i]), lat(mb[i])) for i in sub]
        P[f"oracle_best_of[{A},{B}] (upper bound, not deployable)"] = [min((quality(ma[i]), Y[i], lat(ma[i]) + lat(mb[i])), (quality(mb[i]), unacceptable(mb[i]), lat(ma[i]) + lat(mb[i]))) for i in sub]
        P[f"gate[{A}->{B}] t={best_t:.3f}"] = [(quality(ma[i]), Y[i], lat(ma[i])) if risk[i] < best_t else (quality(mb[i]), unacceptable(mb[i]), lat(ma[i]) + lat(mb[i])) for i in sub]
        if V and all(i in mv for i in sub):
            P[f"vlm_only[{V}]"] = [(quality(mv[i]), unacceptable(mv[i]), lat(mv[i])) for i in sub]
            P[f"gate[{A}->{V}] t={best_t:.3f}"] = [(quality(ma[i]), Y[i], lat(ma[i])) if risk[i] < best_t else (quality(mv[i]), unacceptable(mv[i]), lat(ma[i]) + lat(mv[i])) for i in sub]
        elif V:
            res[f"{name}_vlm_missing"] = sum(1 for i in sub if i not in mv)
        from ..metrics.stats import latency_summary
        res[f"pipelines_{name}"] = {k: {"n": len(v), "mean_quality_err": sum(x[0] for x in v) / len(v), "unacceptable_rate": sum(x[1] for x in v) / len(v),
                                         "escalated": sum(1 for i in sub if risk[i] >= best_t) / len(sub) if k.startswith("gate") else None,
                                         "latency": {q: latency_summary([x[2] for x in v]).get(q) for q in ("p50", "p90", "p95", "mean")}}
                                     for k, v in P.items()}
    return res


if __name__ == "__main__":
    import sys
    out = evaluate("main", *sys.argv[1:4])
    od = RUNS / "main" / "router"; od.mkdir(parents=True, exist_ok=True)
    (od / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: v for k, v in out.items() if k not in ("model", "holdout_curve")}, indent=1, default=str)[:4000])
