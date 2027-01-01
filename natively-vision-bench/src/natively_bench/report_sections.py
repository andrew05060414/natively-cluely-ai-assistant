"""Readable dashboard sections for the experiment summaries (pipelines, router, Jev gate, persistent,
ablations/variants, sustained, downstream, economics, sanity). Every value comes from a file under
runs/<run>/; everything rendered is HTML-escaped. Missing experiment -> an explicit 'Not run' line."""
from __future__ import annotations
import html, json
from collections import defaultdict

from .paths import RUNS

E = lambda s: html.escape("" if s is None else str(s), quote=True)


def _f(x, d=3):
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else E(x))


def _p(x):
    return "–" if x is None else f"{100 * x:.0f}%"


def _ms(x):
    return "–" if x is None else (f"{x / 1000:.1f} s" if x >= 10000 else f"{x:.0f} ms")


def _tbl(head, rows):
    th = "".join(f"<th>{E(h)}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class=tw><table class="lb sortable"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def _load(run_id, rel):
    p = RUNS / run_id / rel
    return json.loads(p.read_text()) if p.exists() else None


def _notrun(what):
    return f"<p class=muted>Not run: {E(what)}.</p>"


# ---------------------------------------------------------------- pipelines / router / gate
def curve_svg(curve, w=520, h=300, title="Holdout risk–coverage"):
    pts = [c for c in curve if c.get("coverage") is not None]
    if not pts:
        return ""
    L, R, T, B = 52, 16, 24, 44
    sx = lambda v: L + v * (w - L - R)
    ymax = max(0.05, max(c["false_accept_rate"] for c in pts) * 1.1)
    sy = lambda v: h - B - v / ymax * (h - T - B)
    o = [f'<svg viewBox="0 0 {w} {h}" class=chart style="max-width:{w}px" role=img aria-label="{E(title)}">']
    for k in range(6):
        v = ymax * k / 5
        o.append(f'<line x1={L} x2={w - R} y1={sy(v):.1f} y2={sy(v):.1f} class=grid /><text x={L - 6} y={sy(v) + 4:.1f} class=tick text-anchor=end>{100 * v:.0f}%</text>')
    for k in range(6):
        v = k / 5
        o.append(f'<text x={sx(v):.1f} y={h - B + 16} class=tick text-anchor=middle>{100 * v:.0f}%</text>')
    o.append(f'<text x={w / 2} y={h - 6} class=axis text-anchor=middle>coverage (share auto-accepted)</text>')
    o.append(f'<text x=14 y={h / 2} class=axis text-anchor=middle transform="rotate(-90 14 {h / 2})">false-accept rate</text>')
    pp = sorted(pts, key=lambda c: c["coverage"])
    o.append('<polyline fill=none stroke="var(--acc)" stroke-width=2 points="' + " ".join(f"{sx(c['coverage']):.1f},{sy(c['false_accept_rate']):.1f}" for c in pp) + '"/>')
    for c in pp:
        o.append(f'<circle cx={sx(c["coverage"]):.1f} cy={sy(c["false_accept_rate"]):.1f} r=3 fill="var(--acc)"><title>t={c.get("t")}: coverage {100 * c["coverage"]:.0f}%, false-accept {100 * c["false_accept_rate"]:.1f}% (n={c.get("n")})</title></circle>')
    o.append(f'<text x={L} y=16 class=axis>{E(title)}</text></svg>')
    return "".join(o)


def pipelines_section(run_id):
    H = []
    R = _load(run_id, "router/summary.json")
    if R and "error" not in R:
        H.append(f"<h3>Routing gate: local OCR A=<code>{E(R['A'])}</code>, escalation B=<code>{E(R['B'])}</code>{', V=<code>' + E(R['V']) + '</code>' if R.get('V') else ''}</h3>")
        H.append(f"<p class=muted>Label: {E(R.get('label'))}. Logistic risk model fit on <b>dev only</b> over run-time features ({E(', '.join(R['features']))}). Threshold chosen on dev for false-accept ≤ 5%.</p>")
        d, ho = R.get("dev_at_t") or {}, R.get("holdout_at_t") or {}
        H.append(_tbl(["split", "n", "base unacceptable", "threshold", "coverage (auto-accepted)", "false-accept rate", "false accepts"],
                      [["dev", d.get("n"), _p(d.get("base_unacceptable")), _f(R["threshold_dev"]), _p(d.get("coverage")), _p(d.get("false_accept_rate")), d.get("false_accepts")],
                       ["holdout", ho.get("n"), _p(ho.get("base_unacceptable")), _f(R["threshold_dev"]), _p(ho.get("coverage")), _p(ho.get("false_accept_rate")), ho.get("false_accepts")]]))
        if R.get("holdout_curve"):
            H.append(curve_svg(R["holdout_curve"]))
        for sp in ("dev", "holdout"):
            P = R.get(f"pipelines_{sp}")
            if not P:
                continue
            H.append(f"<h3>Composed pipelines on {sp} (identical images; serial latency = sum of measured per-image latencies on the executed path)</h3>")
            H.append(_tbl(["pipeline", "n", "unacceptable", "mean error", "escalated", "P50", "P90", "P95"],
                          [[f"<code>{E(k)}</code>", v["n"], _p(v["unacceptable_rate"]), _f(v["mean_quality_err"]), _p(v.get("escalated")),
                            _ms(v["latency"].get("p50")), _ms(v["latency"].get("p90")), _ms(v["latency"].get("p95"))] for k, v in P.items()]))
        if R.get("holdout_vlm_missing"):
            H.append(f"<p class=muted>Escalation VLM missing on {R['holdout_vlm_missing']} holdout images; VLM pipelines omitted there.</p>")
    else:
        H.append(_notrun("routing gate (needs dev + holdout OCR runs)") if not R else f"<p class=bad>{E(R['error'])}</p>")
    # Jev gate
    jfiles = sorted((RUNS / run_id / "router").glob("jev_gate_*.json")) if (RUNS / run_id / "router").exists() else []
    for p in jfiles:
        J = json.loads(p.read_text())
        H.append(f"<h3>MiniCPM-OCR Jev as the gate (over <code>{E(J['A'])}</code> regions)</h3>")
        H.append(f"<p class=muted>{E(J['engine'].get('file'))} @ {E(str(J['engine'].get('sha'))[:12])} via llama-server /v1/systemone; renders made by this lab (not the vendor renderer), so scores are only meaningful after dev calibration.</p>")
        vs = J.get("vendor_sanity") or {}
        H.append(_tbl(["vendor example", "our score", "vendor observed", "ms"], [[E(k), _f(v["ours"]), _f(v["vendor_observed"]), _ms(v["ms"])] for k, v in vs.items()]))
        a = J.get("auroc") or {}
        d, ho = J.get("dev_at_t") or {}, J.get("holdout_at_t") or {}
        H.append(_tbl(["split", "n", "AUROC (risk → unacceptable)", "base unacceptable", "coverage at dev threshold", "false-accept"],
                      [[sp, (a.get(sp) or {}).get("n"), _f((a.get(sp) or {}).get("auroc_risk")), _p((a.get(sp) or {}).get("base_unacceptable")),
                        _p(x.get("coverage")), _p(x.get("false_accept_rate"))] for sp, x in (("dev", d), ("holdout", ho))]))
        lat = J.get("latency_per_image") or {}
        H.append(f"<p class=muted>Accepted at the dev threshold ({_f(J.get('threshold_dev'))}, chosen for ≤5% dev false accepts): dev {d.get('accepted')}/{d.get('n')}, holdout {ho.get('accepted')}/{ho.get('n')}. "
                 f"Images with no multi-line text region are not scored. Gate cost per screenshot (render + score, up to 6 regions): P50 {_ms(lat.get('p50'))}, P95 {_ms(lat.get('p95'))}. "
                 f"Renderer: {E(J.get('renderer') or 'playwright')}; {J.get('renderer_restarts', 0)} stalled renders were retried after a browser relaunch (~9 s each, included in these latencies), "
                 f"{len(J.get('render_failures') or [])} renders failed.</p>")
    # Mirage as a screen-type router (constrained-form mode)
    M = _load(run_id, "pipelines/mirage_classify.json")
    if M:
        H.append("<h3>Mirage as a screen-type classifier (constrained-form mode, screening 120)</h3>")
        H.append(f"<p class=muted>Form fields: 16-way <code>enum</code> of screen types, and a separate yes/no “has code”. "
                 f"Classification by highest choice probability (the engine also returns an abstain mass “-”).</p>")
        H.append(_tbl(["question", "n", "result", "baseline", "P50"],
                      [["screen type (16-way)", M["n"], f"accuracy {_p(M['screen_type_acc'])}", f"majority class {_p(M['majority_baseline'])}", _ms(M["p50_ms_screen"])],
                       ["has code? (yes/no)", M["n"], f"AUROC {_f(M['has_code_auroc'])}, accuracy {_p(M['has_code_acc'])}", "chance AUROC 0.500", _ms(M["p50_ms_has_code"])]]))
    # parallel
    P = _load(run_id, "pipelines/summary.json") or {}
    par = {k: v for k, v in P.items() if k.startswith("parallel[")}
    if par:
        H.append("<h3>Serial vs bounded-parallel (2 workers), measured on the same images</h3>")
        H.append(_tbl(["engines", "n", "A alone P50", "B alone P50", "serial A→B P50", "parallel A‖B P50", "serial P95", "parallel P95"],
                      [[f"<code>{E(k)}</code>", v["n"], _ms(v["a_alone"]["p50"]), _ms(v["b_alone"]["p50"]), _ms(v["serial"]["p50"]), _ms(v["parallel2"]["p50"]),
                        _ms(v["serial"]["p95"]), _ms(v["parallel2"]["p95"])] for k, v in par.items()]))
    else:
        H.append(_notrun("serial vs parallel measurement"))
    return "".join(H)


# ---------------------------------------------------------------- persistent
def persistent_section(run_id):
    S = _load(run_id, "persistent/summary.json")
    if not S:
        return _notrun("persistent-screen experiment")
    rows = []
    for k, v in S.items():
        eng, strat = k.split("|")
        rows.append([f"<code>{E(eng)}</code>", E(strat), v["frames"], v["ocr_calls_full"], v["partial"], v["reused"], _p(v["mean_reprocessed_frac"]),
                     f'<span class="{"bad" if v["stale_frames"] else ""}">{v["stale_frames"]}</span>', f'{v["missed_symbol_edits"]}/{v["symbol_edits"]}',
                     f'{v["critical_line_correct"]}/{v["symbol_edits"]} (no-cache {v["critical_line_correct_nocache"]})', _p(v["mean_agree_with_nocache"]),
                     _ms(v["latency_all"].get("p50")), _ms(v["latency_changed_frames"].get("p50")), _ms(v["total_ms"])])
    return ("<p class=muted>5 synthetic sequences, 194 frames (typing, scrolling, caret blink, overlay, terminal append, idle, one-symbol edits). "
            "Stale = the frame's visible text changed but the cached output was served (trailing whitespace is ignored: typing a trailing space leaves pixels byte-identical). Agreement = line agreement with running the same engine on every frame.</p>"
            + _tbl(["engine", "strategy", "frames", "full OCR", "partial", "reused", "pixels re-OCR'd", "stale frames", "missed symbol edits", "critical line right",
                    "agree w/ no-cache", "P50 / frame", "P50 changed frames", "total time"], rows))


# ---------------------------------------------------------------- ablations + robustness
def ablation_section(run_id, screening_rows):
    H = []
    base = {(r["config"], r["task"]): r for r in screening_rows if not r["tag"]}
    rows = []
    for r in screening_rows:
        if r["tag"] and r["tag"] != "variants":
            b = base.get((r["config"], r["task"]))
            d = (r["code_cer"] - b["code_cer"]) if b and r["code_cer"] is not None and b["code_cer"] is not None else None
            rows.append([f"<code>{E(r['config'])}</code>", E(r["tag"]), r["coverage"], _f(r["code_cer"]), _f(b["code_cer"]) if b else "–",
                         f'<span class="{"good" if d is not None and d < 0 else "bad" if d else ""}">{_f(d)}</span>', _p(r["critical_line"]), _p(b["critical_line"]) if b else "–",
                         _ms(r["p50_ms"]), _ms(b["p50_ms"]) if b else "–"])
    if rows:
        H.append("<h3>Same model, changed input or context (screening 120)</h3><p class=muted><code>max1024</code>/<code>max1536</code> = longest side resized before the model; <code>ocrctx_*</code> = the VLM is given the OCR draft as text and told the image is the only source of truth.</p>")
        H.append(_tbl(["config", "variant", "images", "code CER", "base code CER", "Δ", "one-symbol line", "base one-symbol", "P50", "base P50"], rows))
    # quant siblings: same family, different config, both complete on screening
    fam = defaultdict(list)
    for r in screening_rows:
        if not r["tag"] and r["complete"] and r["task"] in ("transcribe", "ocr", "native"):
            fam[r["family"]].append(r)
    q = [(f, rs) for f, rs in fam.items() if len(rs) > 1]
    if q:
        H.append("<h3>Quantisation / runtime siblings (screening 120, transcription track)</h3>")
        H.append(_tbl(["family", "config", "quant", "runtime", "code CER", "one-symbol line", "P50", "peak RSS MB", "weights GB"],
                      [[E(f), f"<code>{E(r['config'])}</code>", E(r["quant"]), E(r["runtime"]), _f(r["code_cer"]), _p(r["critical_line"]), _ms(r["p50_ms"]), _f(r["rss_peak_mb"], 0), _f(r["weights_gb"], 2)]
                       for f, rs in q for r in sorted(rs, key=lambda x: x["code_cer"] or 9)]))
    # robustness on degraded variants
    from .aggregate import load_metrics, summarize
    mets = [m for m in load_metrics(run_id) if m.get("tag") == "variants"]
    if mets:
        by = defaultdict(list)
        for m in mets:
            by[(m["config_id"], m["task"], m["image_id"].split("__", 1)[1].rstrip("0123456789"))].append(m)
        allm = defaultdict(list)
        for m in load_metrics(run_id):
            if not m.get("tag"):
                allm[(m["config_id"], m["task"])].append(m)
        rows = []
        for (c, t, tr), ms_ in sorted(by.items()):
            base_ids = {m["image_id"].split("__")[0] for m in ms_}
            b = summarize([m for m in allm[(c, t)] if m["image_id"] in base_ids])
            s = summarize(ms_)
            rows.append([f"<code>{E(c)}</code>", E(tr), s["n"], _f(s["code_cer"]["mean"]), _f(b["code_cer"]["mean"]), _p(s["text_line_recall"]["mean"]), _p(b["text_line_recall"]["mean"]),
                         _ms(s["latency_ms"].get("p50"))])
        H.append("<h3>Robustness: degraded variants vs the same base fixtures</h3><p class=muted>240 variants (JPEG, downscale, blur, crop, dark theme, display scale, overlays…) of holdout fixtures; the base column is the same config on the matching originals.</p>")
        H.append(_tbl(["config", "degradation", "n", "code CER", "base code CER", "text recall", "base text recall", "P50"], rows))
    return "".join(H) or _notrun("ablations")


# ---------------------------------------------------------------- sustained / downstream / economics / sanity
def sustained_section(run_id):
    S = _load(run_id, "sustained/summary.json")
    if not S:
        return _notrun("sustained load")
    rows = [[f"<code>{E(k)}</code>", _f(v["minutes"], 0), v["requests"], v["ok"], v["passes"], _ms(v["first_pass"].get("p50")), _ms(v["last_pass"].get("p50")),
             _f(v.get("slowdown_last_vs_first_p50"), 2) + "×" if v.get("slowdown_last_vs_first_p50") else "–", _ms(v["latency_all"].get("p95")),
             '<span class=bad>yes</span>' if v.get("thermal_warning_seen") else "no", '<span class=bad>yes</span>' if v.get("performance_warning_seen") else "no",
             (_f(v.get("max_idle_gap_s"), 2) + " s") if v.get("max_idle_gap_s") is not None else "–",
             ('<span class=good>valid</span>' if v.get("valid") else f'<span class=bad>invalid</span> {E(v.get("invalid_reason") or "")}') if "valid" in v else "–"] for k, v in S.items()]
    return ("<p class=muted>Back-to-back batch-1 requests cycling 20 fixed images; caffeinate on; <code>pmset -g therm</code> polled every 30 s. "
            "Slowdown compares the same images in the first and last full pass. A run is invalid if any gap between requests exceeds 30 s (system sleep). GPU/ANE power is not observable without elevated privileges.</p>"
            + _tbl(["config", "minutes", "requests", "ok", "passes", "first pass P50", "last pass P50", "slowdown", "P95 overall", "thermal warning", "performance warning", "longest idle gap", "run validity"], rows))


def downstream_section(run_id):
    S = _load(run_id, "downstream/summary.json")
    if not S:
        return _notrun("downstream QA")
    m = S.get("reasoner") or {}
    types = sorted({t for v in S["results"].values() for t in v["by_question_type"]})
    rows = [[f"<code>{E(k)}</code>", v["n"], f'{_p(v["accuracy"])} <span class=ci>[{_p(v["ci95"][0])}–{_p(v["ci95"][1])}]</span>']
            + [_p((v["by_question_type"].get(t) or {}).get("acc")) for t in types] + [_ms(v["reasoner_latency"].get("p50"))] for k, v in S["results"].items()]
    return (f"<p class=muted>Reasoner: <code>{E(m.get('repo'))}</code> @ {E(str(m.get('revision'))[:12])}, text only, temperature 0, thinking off. Answers scored deterministically against frozen labels "
            "(no LLM judge). <code>gt_text</code> = ground-truth text (ceiling); <code>none</code> = no context (guessing floor).</p>"
            + _tbl(["context source", "questions", "accuracy [95% CI]"] + types + ["reasoner P50"], rows))


def economics_section(run_id):
    S = _load(run_id, "economics/summary.json")
    if not S:
        return _notrun("economics")
    U = S["assumptions"]; M = S["measured"]; pr = S["prices"]["gemini38flash"]
    H = [f"<p class=muted><b>Estimates, not bills.</b> Gemini 3.8 Flash ${_f(pr['input_per_mtok'], 2)}/${_f(pr['output_per_mtok'], 2)} per M tokens until 2026-12-31, "
         f"${_f(pr['standard_from_2027']['input_per_mtok'], 2)}/${_f(pr['standard_from_2027']['output_per_mtok'], 2)} from 2027 (sources in configs/pricing.yaml, checked {E(pr.get('checked'))}). "
         f"Assumptions: {U['screenshots_per_dau_per_day']} screenshots per daily user, 30 days, {S['image_tokens_high']} image tokens (high media resolution), "
         f"local context ≈ {M['mean_context_tokens_approx']:.0f} tokens (measured mean of <code>{E(M['local_source'])}</code>, chars/4). Local inference cash cost shown as $0; its cost is device time (see latency). "
         + (f"Gate escalation {_p(M['escalate_rate'])} is the share the dev-calibrated gate escalated on the holdout (router section); " if M.get("escalate_rate") is not None else "")
         + (f"the {_p(S['illustrative_escalate_rate'])} row is an assumption for comparison, not a measurement." if S.get("illustrative_escalate_rate") is not None else "") + "</p>"]
    for lab, t in S["tables"].items():
        H.append(f"<h3>{E(lab)}</h3>" + _tbl(["pipeline", "$ / screenshot", "1k DAU / month", "10k DAU / month", "100k DAU / month"],
                                              [[E(k), f"${v['usd_per_screenshot']:.5f}", f"${v['usd_per_month_1k_dau']:,.0f}", f"${v['usd_per_month_10k_dau']:,.0f}", f"${v['usd_per_month_100k_dau']:,.0f}"] for k, v in t.items()]))
    return "".join(H)


def sanity_section(run_id):
    S = _load(run_id, "image_swap/summary.json")
    if not S:
        return _notrun("image-swap sanity check")
    rows = [[f"<code>{E(k)}</code>", v["n_rows"], _f(v["code_cer_true"]), _f(v["code_cer_swapped"]), _p(v["text_recall_true"]), _p(v["text_recall_swapped"])] for k, v in S["configs"].items()]
    return (f"<p>Scorer sanity (outputs scored against the <i>wrong</i> image's labels): <b class={'good' if S['passed'] else 'bad'}>{'PASSED' if S['passed'] else 'FAILED'}</b> — {E(S['rule'])}.</p>"
            + _tbl(["config", "rows", "code CER (true labels)", "code CER (swapped)", "text recall (true)", "text recall (swapped)"], rows))
