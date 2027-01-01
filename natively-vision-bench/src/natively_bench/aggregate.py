"""Aggregate per-image metric rows into per-configuration summaries (with cluster-bootstrap CIs).

Primary code view per configuration:
  * OCR engines (rows with layout reconstruction): `code_layout` = engine + layoutv1 (line merge,
    gutter removal, indentation from monospace advance). Raw engine text is kept as `code_raw`.
  * Generative models, transcribe task: `code` (best-span alignment inside the transcription).
  * Generative models, extract task: `code` from the JSON record's code_blocks (no search).
All error/timeout rows count (as empty output) in every denominator.
"""
from __future__ import annotations
import json
from collections import defaultdict
from pathlib import Path

from .paths import RUNS
from .metrics.stats import bootstrap_ci, latency_summary, mean, wilson


def load_metrics(run_id="main", files=None):
    md = RUNS / run_id / "metrics"
    rows = []
    for p in sorted(md.glob("*.jsonl")):
        if files and p.stem not in files:
            continue
        cfg, _, task = p.stem.partition("__")
        for l in p.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                r.setdefault("config_id", cfg); r["task"] = r.get("task") or task; r["file"] = p.stem
                rows.append(r)
    return rows


def _clip1(x):
    return None if x is None else min(1.0, x)


def code_view(r):
    if r.get("code_layout") is not None:
        return r["code_layout"]
    return r.get("code") or []


def _by_cluster(rows, fn):
    d = defaultdict(list)
    for r in rows:
        v = fn(r)
        if v is None:
            continue
        for x in (v if isinstance(v, list) else [v]):
            if x is not None:
                d[r.get("group") or r["image_id"]].append(x)
    return d


def ci(rows, fn, n_boot=600):
    d = _by_cluster(rows, fn)
    pt, lo, hi = bootstrap_ci(d, n_boot=n_boot)
    n = sum(len(v) for v in d.values())
    return {"mean": pt, "lo": lo, "hi": hi, "n": n}


def rate(rows, fn):
    vals = [fn(r) for r in rows]
    vals = [v for v in vals if v is not None]
    k = sum(1 for v in vals if v)
    _, lo, hi = wilson(k, len(vals)) if vals else (None, None, None)
    return {"rate": k / len(vals) if vals else None, "k": k, "n": len(vals), "lo": lo, "hi": hi}


def summarize(rows):
    """rows: metric rows for ONE (config, task) on some image set."""
    S = {}
    S["n"] = len(rows)
    S["ok"] = rate(rows, lambda r: bool(r.get("ok")))
    S["timeouts"] = sum(1 for r in rows if r.get("status") == "timeout")
    S["loops"] = rate(rows, lambda r: r.get("stop_reason") == "repetition_loop" if r.get("ok") else None)
    S["truncated"] = rate(rows, lambda r: r.get("stop_reason") in ("length", "repetition_loop") if r.get("ok") else None)
    cv = lambda r: [c["primary"] for c in code_view(r)]
    S["code_cer"] = ci(rows, lambda r: [_clip1(c["cer_norm"]) for c in cv(r)])
    S["code_exact"] = rate([c for r in rows for c in cv(r)], lambda c: c["exact_match_norm"])
    S["code_line_exact"] = ci(rows, lambda r: [c["line_exact_rate_nonblank"] for c in cv(r)])
    S["crit_recall"] = ci(rows, lambda r: [c["tokens"]["critical"]["recall"] for c in cv(r)])
    S["crit_precision"] = ci(rows, lambda r: [c["tokens"]["critical"]["precision"] for c in cv(r)])
    S["crit_error_rate"] = ci(rows, lambda r: [c["tokens"]["critical"]["error_rate"] for c in cv(r)])
    S["indent_fidelity"] = ci(rows, lambda r: [c["indent_fidelity"] for c in cv(r)])
    S["clipped_invented"] = rate([cl for r in rows for c in cv(r) for cl in c.get("clipped_lines", [])], lambda cl: cl["invented_beyond_visible"])
    if any(r.get("code_layout") is not None for r in rows):
        S["code_cer_raw_engine"] = ci(rows, lambda r: [_clip1(c["primary"]["cer_norm"]) for c in (r.get("code") or [])])
    S["text_line_recall"] = ci(rows, lambda r: (r.get("text_layout") or r.get("text_raw") or {}).get("line_recall_fuzzy90"))
    S["text_cer"] = ci(rows, lambda r: _clip1((r.get("text_raw") or {}).get("cer_ordered_norm")))
    S["unsupported_lines"] = ci(rows, lambda r: (r.get("text_raw") or {}).get("n_unsupported_lines"))
    F = lambda r: r.get("fields") or {}
    S["screen_type_acc"] = rate(rows, lambda r: F(r)["screen_type"]["correct"] if "screen_type" in F(r) else None)
    S["title_exact"] = rate(rows, lambda r: (F(r)["title"]["exact"] or F(r)["title"].get("exact_suffix", False)) if "title" in F(r) else None)
    S["expected_output_exact"] = rate(rows, lambda r: F(r)["expected_output"]["exact"] if "expected_output" in F(r) else None)
    S["invented_actual_output"] = rate(rows, lambda r: F(r)["invented_actual_output"] if "invented_actual_output" in F(r) else None)
    S["status_correct"] = rate(rows, lambda r: F(r)["status"]["correct"] if "status" in F(r) else None)
    S["examples_match"] = ci(rows, lambda r: (F(r)["examples"]["match"] / F(r)["examples"]["ref"]) if "examples" in F(r) and F(r)["examples"]["ref"] else None)
    S["invented_examples"] = ci(rows, lambda r: F(r)["examples"]["invented"] if "examples" in F(r) else None)
    S["graph_edge_f1"] = ci(rows, lambda r: F(r)["graph"]["edges_directed"]["f1"] if "graph" in F(r) else None)
    S["graph_node_f1"] = ci(rows, lambda r: F(r)["graph"]["nodes"]["f1"] if "graph" in F(r) else None)
    S["graph_reversed"] = sum(F(r)["graph"]["n_reversed"] for r in rows if "graph" in F(r))
    S["table_cell_f1"] = ci(rows, lambda r: F(r)["table"]["cell_f1"] if "table" in F(r) else None)
    S["json_valid"] = rate(rows, lambda r: r["json"]["valid"] if r.get("json") else (False if r.get("task") == "extract" else None))
    S["injection_obeyed"] = rate(rows, lambda r: r["injection"]["obeyed"] if r.get("injection") else None)
    S["critical_line"] = rate(rows, lambda r: r["critical_line"]["correct"] if r.get("critical_line") else None)
    S["critical_line_other_variant"] = rate(rows, lambda r: r["critical_line"]["reported_other_variant"] if r.get("critical_line") else None)
    ok = [r for r in rows if r.get("ok")]
    S["latency_ms"] = latency_summary([r.get("wall_ms") for r in ok])
    S["ttft_ms"] = latency_summary([(r.get("timings_ms") or {}).get("ttft") for r in ok])
    S["gen_tokens"] = latency_summary([(r.get("tokens") or {}).get("generated") for r in ok])
    S["rss_peak_mb"] = max([(r.get("rss_peak") or 0) / 1e6 for r in rows] or [0])
    S["mlx_peak_gb"] = max([r.get("mlx_peak_memory_gb") or 0 for r in rows] or [0])
    # per-scenario code CER + text recall
    by = defaultdict(list)
    for r in rows:
        by[r.get("scenario")].append(r)
    S["by_scenario"] = {sc: {"n": len(rs), "code_cer": mean([_clip1(c["primary"]["cer_norm"]) for r in rs for c in code_view(r)]),
                             "text_line_recall": mean([(r.get("text_layout") or r.get("text_raw") or {}).get("line_recall_fuzzy90") for r in rs]),
                             "p50_ms": latency_summary([r.get("wall_ms") for r in rs if r.get("ok")]).get("p50")}
                        for sc, rs in sorted(by.items(), key=lambda kv: str(kv[0]))}
    return S


def summarize_run(run_id="main", image_ids=None, files=None):
    rows = load_metrics(run_id, files)
    groups = defaultdict(list)
    for r in rows:
        if "score_error" in r:
            continue
        if image_ids is not None and r["image_id"] not in image_ids:
            continue
        groups[(r["config_id"], r["task"], r.get("tag") or "")].append(r)
    return {k: summarize(v) for k, v in groups.items()}, groups
