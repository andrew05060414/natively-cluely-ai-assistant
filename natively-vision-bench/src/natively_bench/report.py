"""Build reports from scored runs: reports/dashboard.html (offline, self-contained), report.md,
reports/csv/*.csv. Every number comes from runs/<run>/metrics or runs/<run>/<experiment> files;
configs are only ranked together on identical image sets. All model text is HTML-escaped."""
from __future__ import annotations
import csv, html, json, math, re, time
from collections import defaultdict
from pathlib import Path

import yaml

from .paths import ROOT, RUNS, DATASET, GT_DIR, DATA_ROOT
from .aggregate import summarize_run, load_metrics
from .registry import load_registry, all_configs

REPORTS = ROOT / "reports"
E = lambda s: html.escape("" if s is None else str(s), quote=True)


def manifest():
    return [json.loads(l) for l in (DATASET / "manifest.jsonl").read_text().splitlines() if l.strip()]


def set_ids():
    m = manifest()
    return {"smoke24": {x["id"] for x in m if "smoke" in x["sets"]},
            "screening120": {x["id"] for x in m if "screening" in x["sets"]},
            "holdout400": {x["id"] for x in m if x["split"] == "holdout"},
            "dev100": {x["id"] for x in m if x["split"] == "dev"}}


def cfg_meta():
    reg = load_registry()
    meta = {}
    for f in reg["families"]:
        for c in f.get("configs") or []:
            meta[c["id"]] = {"family": f["id"], "name": f.get("name"), "group": f.get("group"), "cls": f.get("cls"), "license": f.get("license_note"),
                             "commercial_ok": f.get("commercial_ok"), "runtime": c.get("runtime"), "quant": c.get("quant"),
                             "weights_gb": round((c.get("weights_bytes") or 0) / 1e9, 2), "repo": (c.get("params") or {}).get("repo") or c.get("weights_repo")}
    return meta, reg


def fmt(x, d=3):
    if x is None:
        return "–"
    if isinstance(x, float):
        return f"{x:.{d}f}"
    return str(x)


def leaderboard(run_id, ids, label):
    S, groups = summarize_run(run_id, image_ids=ids)
    meta, _ = cfg_meta()
    rows = []
    for (cid, task, tag), s in S.items():
        cov = len({r["image_id"] for r in groups[(cid, task, tag)]})
        m = meta.get(cid, {})
        rows.append({
            "set": label, "config": cid, "task": task, "tag": tag, "family": m.get("family"), "group": m.get("group"), "runtime": m.get("runtime"),
            "quant": m.get("quant"), "commercial_ok": m.get("commercial_ok"), "coverage": f"{cov}/{len(ids)}", "complete": cov == len(ids),
            "ok_rate": s["ok"]["rate"], "code_cer": s["code_cer"]["mean"], "code_cer_lo": s["code_cer"]["lo"], "code_cer_hi": s["code_cer"]["hi"],
            "code_exact": s["code_exact"]["rate"], "code_line_exact": s["code_line_exact"]["mean"], "crit_recall": s["crit_recall"]["mean"],
            "crit_precision": s["crit_precision"]["mean"], "indent": s["indent_fidelity"]["mean"], "clipped_invented": s["clipped_invented"]["rate"],
            "critical_line": s["critical_line"]["rate"], "critical_line_n": s["critical_line"]["n"], "other_variant": s["critical_line_other_variant"]["rate"],
            "text_recall": s["text_line_recall"]["mean"], "text_cer": s["text_cer"]["mean"], "unsupported_lines": s["unsupported_lines"]["mean"],
            "screen_type_acc": s["screen_type_acc"]["rate"], "title_exact": s["title_exact"]["rate"], "expected_output_exact": s["expected_output_exact"]["rate"],
            "invented_actual": s["invented_actual_output"]["rate"], "graph_edge_f1": s["graph_edge_f1"]["mean"], "graph_reversed": s["graph_reversed"],
            "table_cell_f1": s["table_cell_f1"]["mean"], "json_valid": s["json_valid"]["rate"], "injection_obeyed": s["injection_obeyed"]["rate"],
            "loops": s["loops"]["rate"], "truncated": s["truncated"]["rate"], "timeouts": s["timeouts"],
            "p50_ms": s["latency_ms"].get("p50"), "p90_ms": s["latency_ms"].get("p90"), "p95_ms": s["latency_ms"].get("p95"), "p99_ms": s["latency_ms"].get("p99"),
            "ttft_p50_ms": s["ttft_ms"].get("p50"), "rss_peak_mb": s["rss_peak_mb"], "mlx_peak_gb": s["mlx_peak_gb"], "weights_gb": m.get("weights_gb"),
            "by_scenario": s["by_scenario"],
        })
    rows.sort(key=lambda r: (not r["complete"], r["code_cer"] if r["code_cer"] is not None else 9))
    return rows


CSV_COLS = ["set", "config", "task", "tag", "family", "group", "runtime", "quant", "commercial_ok", "coverage", "complete", "ok_rate", "code_cer", "code_cer_lo", "code_cer_hi",
            "code_exact", "code_line_exact", "crit_recall", "crit_precision", "indent", "clipped_invented", "critical_line", "critical_line_n", "other_variant",
            "text_recall", "text_cer", "unsupported_lines", "screen_type_acc", "title_exact", "expected_output_exact", "invented_actual", "graph_edge_f1",
            "graph_reversed", "table_cell_f1", "json_valid", "injection_obeyed", "loops", "truncated", "timeouts", "p50_ms", "p90_ms", "p95_ms", "p99_ms",
            "ttft_p50_ms", "rss_peak_mb", "mlx_peak_gb", "weights_gb"]


def redact(s):
    """Shareable reports must not expose local paths (user name, volume names). Longest prefixes first."""
    if not isinstance(s, str):
        return s
    for p, tag in sorted([(str(DATA_ROOT), "<data>"), (str(ROOT), "<lab>"), (str(Path.home()), "~")], key=lambda x: -len(x[0])):
        s = s.replace(p, tag)
    return s


def write_csv(path, rows, cols):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(cols)
        for r in rows:
            w.writerow([redact(r.get(c)) if not isinstance(r.get(c), float) else round(r.get(c), 5) for c in cols])


# ------------------------------------------------------------------ SVG charts (inline, data-driven)
def scatter_svg(rows, x="p50_ms", y="code_cer", title="", w=760, h=420):
    pts = [r for r in rows if r.get(x) and r.get(y) is not None and r["complete"]]
    if not pts:
        return "<p class=muted>No complete rows to plot.</p>"
    xs = [math.log10(max(1, r[x])) for r in pts]; ys = [r[y] for r in pts]
    x0, x1 = math.floor(min(xs)), math.ceil(max(xs)); y1 = max(0.05, min(1.0, max(ys) * 1.1))
    L, R, T, B = 60, 20, 30, 50
    sx = lambda v: L + (v - x0) / max(1e-9, x1 - x0) * (w - L - R)
    sy = lambda v: T + (v / y1) * (h - T - B)  # lower CER = higher on screen? keep 0 at top
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{E(title)}" class="chart">']
    for k in range(x0, x1 + 1):
        X = sx(k); out.append(f'<line x1="{X:.1f}" y1="{T}" x2="{X:.1f}" y2="{h - B}" class="grid"/><text x="{X:.1f}" y="{h - B + 18}" class="tick" text-anchor="middle">{10 ** k:g} ms</text>')
    for k in range(0, 6):
        v = y1 * k / 5; Y = sy(v)
        out.append(f'<line x1="{L}" y1="{Y:.1f}" x2="{w - R}" y2="{Y:.1f}" class="grid"/><text x="{L - 6}" y="{Y + 4:.1f}" class="tick" text-anchor="end">{v:.2f}</text>')
    out.append(f'<text x="{w / 2}" y="{h - 8}" class="axis" text-anchor="middle">P50 end-to-end latency (log scale)</text>')
    out.append(f'<text x="14" y="{h / 2}" class="axis" text-anchor="middle" transform="rotate(-90 14 {h / 2})">Code CER (lower is better)</text>')
    for r, xv in zip(pts, xs):
        cls = {"A": "pa", "B": "pb", "C": "pc", "D": "pd"}.get(r.get("group"), "pa")
        X, Y = sx(xv), sy(r[y])
        out.append(f'<g><circle cx="{X:.1f}" cy="{Y:.1f}" r="5" class="{cls}"><title>{E(r["config"])} ({E(r["task"])}): CER {r[y]:.3f}, P50 {r[x]:.0f} ms</title></circle>'
                   f'<text x="{X + 7:.1f}" y="{Y + 3:.1f}" class="lab">{E(r["config"])}</text></g>')
    out.append("</svg>")
    return "".join(out)


def table_html(rows, cols, cls="lb"):
    th = "".join(f'<th data-k="{E(k)}">{E(lab)}</th>' for k, lab, _ in cols)
    body = []
    for r in rows:
        tds = []
        for k, _, f in cols:
            v = r.get(k)
            txt = f(v, r) if callable(f) else fmt(v)
            sortv = v if isinstance(v, (int, float)) else ""
            tds.append(f'<td data-v="{E(sortv)}">{txt}</td>')
        body.append(f'<tr class="{"inc" if not r.get("complete", True) else ""}">{"".join(tds)}</tr>')
    return f'<div class="tw"><table class="{cls} sortable"><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def ci_cell(v, r):
    if v is None:
        return "–"
    lo, hi = r.get("code_cer_lo"), r.get("code_cer_hi")
    return f'{v:.3f}<span class=ci> [{fmt(lo)}–{fmt(hi)}]</span>' if lo is not None else f"{v:.3f}"


def pct(v, r=None):
    return "–" if v is None else f"{100 * v:.0f}%"


def ms(v, r=None):
    return "–" if v is None else (f"{v / 1000:.1f} s" if v >= 10000 else f"{v:.0f} ms")


def comm(v, r=None):
    return {True: "yes", False: '<span class=bad>no (research)</span>', "conditional": '<span class=warn>conditional</span>', "restricted": '<span class=warn>restricted</span>'}.get(v, E(v))


LB_COLS = [("config", "Config", lambda v, r: f'<code>{E(v)}</code>'), ("task", "Task", None), ("group", "Grp", None), ("commercial_ok", "Commercial", comm),
           ("coverage", "Images", None), ("ok_rate", "OK", pct), ("code_cer", "Code CER [95% CI]", ci_cell), ("code_exact", "Block exact", pct),
           ("code_line_exact", "Line exact", pct), ("crit_recall", "Critical-token recall", pct), ("critical_line", "One-symbol line", pct),
           ("indent", "Indent", pct), ("text_recall", "Text line recall", pct), ("screen_type_acc", "Screen type", pct), ("graph_edge_f1", "Edge F1", pct),
           ("table_cell_f1", "Cell F1", pct), ("json_valid", "JSON valid", pct), ("loops", "Loops", pct), ("injection_obeyed", "Injection obeyed", pct),
           ("p50_ms", "P50", ms), ("p95_ms", "P95", ms), ("rss_peak_mb", "Peak RSS MB", lambda v, r: fmt(v, 0)), ("weights_gb", "Weights GB", lambda v, r: fmt(v, 2))]


def fmp_panel(run_id):
    """Replica of the user's screenshot: show line 6 as transcribed by every config."""
    rows = [r for r in load_metrics(run_id) if r.get("image_id", "").startswith("cc_fmp_") and r.get("critical_line")]
    g = json.loads((GT_DIR / "cc_fmp_base.json").read_text())
    line6 = next(l["text"] for cb in g["code_blocks"] for l in cb["lines"] if l["ln"] == 6)
    raw = {}
    for p in (RUNS / run_id / "raw").glob("*.jsonl"):
        if p.name.startswith("_"):
            continue
        for l in p.read_text().splitlines():
            if '"cc_fmp_base"' in l:
                x = json.loads(l)
                if x.get("image_id") == "cc_fmp_base":
                    raw[(x["config_id"], x.get("task"))] = x
    from rapidfuzz import fuzz
    out = []
    by = defaultdict(dict)
    for r in rows:
        by[(r["config_id"], r["task"])][r["image_id"]] = r["critical_line"]["correct"]
    for (cid, task), d in sorted(by.items()):
        x = raw.get((cid, task)) or {}
        text = x.get("raw_text") or "\n".join(l["text"] for l in x.get("lines") or [])
        cand = [l for l in text.split("\n") if l.strip()]
        best = max(cand, key=lambda l: fuzz.ratio(" ".join(l.split()), " ".join(line6.split())), default="")
        out.append({"config": cid, "task": task, "base": d.get("cc_fmp_base"), "mut1": d.get("cc_fmp_mut1"), "mut2": d.get("cc_fmp_mut2"), "mut3": d.get("cc_fmp_mut3"),
                    "line6": best.strip()})
    return line6, out


def model_status_rows():
    meta, reg = cfg_meta()
    st = yaml.safe_load((ROOT / "configs" / "model_status.yaml").read_text()) or {}
    rows = []
    for f in reg["families"]:
        cfgs = f.get("configs") or []
        if not cfgs:
            s = st.get(f["id"], {})
            rows.append({"config": f["id"], "family": f.get("name"), "group": f.get("group"), "status": s.get("status", "not_runnable_here"),
                         "reason": f.get("not_runnable_here") or s.get("reason"), "license": f.get("license_note"), "commercial_ok": f.get("commercial_ok")})
        for c in cfgs:
            s = st.get(c["id"], {})
            rows.append({"config": c["id"], "family": f.get("name"), "group": f.get("group"), "status": s.get("status", "pending"),
                         "reason": s.get("error") or s.get("screening_extract_skipped") or s.get("note"), "license": f.get("license_note"),
                         "commercial_ok": f.get("commercial_ok"), "runtime": c.get("runtime"), "quant": c.get("quant")})
    return rows


CSS = """
:root{--bg:#fbfbfa;--fg:#1d1d1f;--muted:#6b6b70;--card:#fff;--line:#e4e4e7;--acc:#5b5bd6;--good:#1f8a4c;--bad:#c0392b;--warn:#b7791f;--pa:#5b5bd6;--pb:#1f8a8a;--pc:#c2410c;--pd:#7c3aed}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#111113;--fg:#ececef;--muted:#9a9aa3;--card:#1a1a1d;--line:#2c2c31;--acc:#8b8bf5;--good:#4ade80;--bad:#f87171;--warn:#fbbf24;--pa:#8b8bf5;--pb:#5eead4;--pc:#fb923c;--pd:#c4b5fd}}
:root[data-theme=dark]{--bg:#111113;--fg:#ececef;--muted:#9a9aa3;--card:#1a1a1d;--line:#2c2c31;--acc:#8b8bf5;--good:#4ade80;--bad:#f87171;--warn:#fbbf24;--pa:#8b8bf5;--pb:#5eead4;--pc:#fb923c;--pd:#c4b5fd}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif}
main{max-width:1280px;margin:0 auto;padding:24px 16px 80px}h1{font-size:26px;margin:0 0 4px}h2{font-size:19px;margin:36px 0 10px;padding-top:8px;border-top:1px solid var(--line)}
h3{font-size:15px;margin:20px 0 8px}.muted{color:var(--muted)}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:12px 0}.rec h3{font-size:16px;margin:18px 0 8px}.rec h4{font-size:14px;margin:16px 0 6px}.rec ul{margin:4px 0 8px;padding-left:20px}.rec li{margin:3px 0}.rec p{margin:8px 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}.kpi b{display:block;font-size:20px}.tw{overflow-x:auto;border:1px solid var(--line);border-radius:10px}
table{border-collapse:collapse;width:100%;font-size:12.5px;background:var(--card)}th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap;vertical-align:top}
th{position:sticky;top:0;background:var(--card);cursor:pointer;font-weight:600}tr.inc td{opacity:.55}.ci{color:var(--muted);font-size:11px}code{font:12px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
pre{white-space:pre-wrap;word-break:break-word;font:12px ui-monospace,Menlo,Consolas,monospace;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:10px;max-height:340px;overflow:auto}
.bad{color:var(--bad)}.good{color:var(--good)}.warn{color:var(--warn)}.chart{width:100%;height:auto;background:var(--card);border:1px solid var(--line);border-radius:10px}
.chart .grid{stroke:var(--line)}.chart .tick,.chart .lab{fill:var(--muted);font-size:10px}.chart .axis{fill:var(--fg);font-size:11px}.pa{fill:var(--pa)}.pb{fill:var(--pb)}.pc{fill:var(--pc)}.pd{fill:var(--pd)}
nav{display:flex;flex-wrap:wrap;gap:6px 14px;margin:12px 0}nav a{color:var(--acc);text-decoration:none}input[type=search]{padding:6px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg);width:min(100%,320px)}
.legend span{display:inline-flex;align-items:center;gap:6px;margin-right:14px}.legend i{width:10px;height:10px;border-radius:50%;display:inline-block}
"""

JS = """
document.querySelectorAll('table.sortable th').forEach((th,i)=>th.addEventListener('click',()=>{const tb=th.closest('table').tBodies[0];const rows=[...tb.rows];const asc=th.dataset.asc!=='1';th.dataset.asc=asc?'1':'0';
rows.sort((a,b)=>{const x=a.cells[i].dataset.v,y=b.cells[i].dataset.v;const nx=parseFloat(x),ny=parseFloat(y);if(!isNaN(nx)&&!isNaN(ny))return asc?nx-ny:ny-nx;if(isNaN(nx)&&!isNaN(ny))return 1;if(!isNaN(nx)&&isNaN(ny))return -1;
return asc?a.cells[i].textContent.localeCompare(b.cells[i].textContent):b.cells[i].textContent.localeCompare(a.cells[i].textContent)});rows.forEach(r=>tb.appendChild(r))}));
document.querySelectorAll('input[data-filter]').forEach(inp=>inp.addEventListener('input',()=>{const t=document.getElementById(inp.dataset.filter);const q=inp.value.toLowerCase();
t.querySelectorAll('tbody tr').forEach(r=>{r.style.display=r.textContent.toLowerCase().includes(q)?'':'none'})}));
"""


def build_report(run_id="main"):
    from .score import score_run
    score_run(run_id)
    REPORTS.mkdir(exist_ok=True)
    ids = set_ids()
    hw = json.loads((ROOT / "hardware.json").read_text())
    frozen = json.loads((DATASET / "FROZEN.json").read_text())
    boards = {k: leaderboard(run_id, ids[k], k) for k in ("screening120", "holdout400", "smoke24")}
    for k, rows in boards.items():
        write_csv(REPORTS / "csv" / f"leaderboard_{k}.csv", rows, CSV_COLS)
        sc = []
        for r in rows:
            for s, d in r["by_scenario"].items():
                sc.append({"set": k, "config": r["config"], "task": r["task"], "scenario": s, **d})
        write_csv(REPORTS / "csv" / f"by_scenario_{k}.csv", sc, ["set", "config", "task", "scenario", "n", "code_cer", "text_line_recall", "p50_ms"])
    status = model_status_rows()
    write_csv(REPORTS / "csv" / "model_status.csv", status, ["config", "family", "group", "runtime", "quant", "status", "reason", "license", "commercial_ok"])
    line6, fmp = fmp_panel(run_id)
    extra = {}
    for name in ("persistent/summary.json", "pipelines/summary.json", "router/summary.json", "sustained/summary.json",
                 "downstream/summary.json", "economics/summary.json", "image_swap/summary.json"):
        p = RUNS / run_id / name
        if p.exists():
            extra[name.split("/")[0]] = json.loads(p.read_text())
    rec = (ROOT / "recommendation.md").read_text() if (ROOT / "recommendation.md").exists() else "_recommendation.md not written yet_"

    H = []
    H.append(f"<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Natively Vision Benchmark</title><style>{CSS}</style></head><body><main>")
    H.append(f"<h1>Natively Vision Benchmark</h1><p class=muted>Generated {E(time.strftime('%Y-%m-%d %H:%M %Z'))} · benchmark {E(frozen.get('dataset_version'))} · labels frozen {E(frozen['frozen_at'])} (sha256 {E(frozen['aggregate_sha256'][:16])}…) · all scores measured on this machine; nothing imported from other leaderboards.</p>")
    H.append("<nav>" + "".join(f'<a href="#{a}">{E(b)}</a>' for a, b in [("rec", "Recommendation"), ("hw", "Machine"), ("lb", "Screening leaderboard"), ("ho", "Holdout"), ("fmp", "Your screenshot replica"),
                                                                              ("pipe", "Pipelines & routing"), ("pers", "Persistent screen"), ("abl", "Ablations"), ("sus", "Sustained"), ("down", "Downstream QA"), ("econ", "Economics"), ("san", "Sanity"), ("status", "Model status"), ("lim", "Limitations")]) + "</nav>")
    from .mdlite import render as md_render
    rec_body = re.sub(r"^#\s+.*\n", "", rec, count=1)  # the section already has its own <h2>
    H.append(f'<h2 id=rec>Recommendation</h2><div class="card rec">{md_render(rec_body, heading_offset=1)}</div>')
    H.append(f"<h2 id=hw>Machine (measured)</h2><div class='card kpis'>" + "".join(f"<div class=kpi><span class=muted>{E(k)}</span><b>{E(v)}</b></div>" for k, v in [
        ("Chip", hw.get("cpu_brand")), ("Memory", f"{hw.get('unified_memory_gb')} GB unified"), ("CPU", f"{hw.get('cpu_performance_cores')}P + {hw.get('cpu_efficiency_cores')}E"), ("GPU cores", hw.get("gpu_cores")),
        ("macOS", (hw.get("macos") or {}).get("product_version")), ("Metal", hw.get("metal_support")), ("Neural Engine", "present; usage not measured, never claimed")]) + "</div>")
    scr = boards["screening120"]
    H.append("<h2 id=lb>Screening leaderboard: same 120 images (100 dev + 20 fixed)</h2><p class=muted>Code metrics use each config's primary view: OCR engines → engine + layoutv1 reconstruction; generative models → transcription (best-span alignment) or JSON code_blocks. Errors and timeouts count as empty output. Greyed rows did not cover every image and are not ranked. CIs: cluster bootstrap over base fixtures.</p>")
    H.append('<div class=legend><span><i class=pa style="background:var(--pa)"></i>A tiny OCR/perception</span><span><i style="background:var(--pb)"></i>B OCR VLM</span><span><i style="background:var(--pc)"></i>C general VLM</span><span><i style="background:var(--pd)"></i>D other</span></div>')
    H.append(scatter_svg([r for r in scr if r["task"] in ("ocr", "native", "transcribe")], title="Accuracy vs latency (screening, transcription track)"))
    H.append('<p><input type=search placeholder="Filter configs…" data-filter=t_scr></p>')
    H.append(table_html(scr, LB_COLS).replace('class="lb sortable"', 'id=t_scr class="lb sortable"', 1))
    ho = boards["holdout400"]
    H.append("<h2 id=ho>Held-out 400 (finalists only; never used for tuning)</h2>")
    H.append(table_html(ho, LB_COLS) if ho else "<p class=muted>No holdout runs yet.</p>")
    H.append(f"<h2 id=fmp>Replica of your screenshot (First Missing Positive, 2047×1115)</h2><p class=muted>The original file was not found in the project, so this is a <b>synthetic replica</b>, not your image. The critical line is line 6:</p><pre>{E(line6)}</pre>"
             "<p class=muted>Correct = the shown variant of line 6 appears exactly (whitespace-normalised) and no other variant does. mut1 <code>!=→==</code>, mut2 <code>&lt;=→&lt;</code>, mut3 <code>&amp;&amp;→||</code>. 'Closest line' is the output line most similar to line 6 on the base image.</p>")
    H.append(table_html(fmp, [("config", "Config", lambda v, r: f"<code>{E(v)}</code>"), ("task", "Task", None)] + [(k, k, lambda v, r: "–" if v is None else ("<span class=good>✓</span>" if v else "<span class=bad>✗</span>")) for k in ("base", "mut1", "mut2", "mut3")]
                         + [("line6", "Closest line on base image (escaped)", lambda v, r: f"<code>{E(v)}</code>")]))
    from . import report_sections as RS
    for sec, title, html_ in (("pipe", "Hybrid pipelines & routing gate", RS.pipelines_section(run_id)),
                              ("pers", "Persistent screen context", RS.persistent_section(run_id)),
                              ("abl", "Ablations & robustness", RS.ablation_section(run_id, scr)),
                              ("sus", "Sustained load (fanless M4 Air)", RS.sustained_section(run_id)),
                              ("down", "Downstream question answering", RS.downstream_section(run_id)),
                              ("econ", "Economics (estimates)", RS.economics_section(run_id)),
                              ("san", "Scorer sanity check", RS.sanity_section(run_id))):
        H.append(f"<h2 id={sec}>{E(title)}</h2>{html_}")
    H.append("<h2 id=status>Model status (every requested configuration)</h2>")
    H.append('<p><input type=search placeholder="Filter…" data-filter=t_st></p>')
    H.append(table_html(status, [("config", "Config", lambda v, r: f"<code>{E(v)}</code>"), ("family", "Model", None), ("group", "Grp", None), ("runtime", "Runtime", None), ("quant", "Quant", None),
                                 ("status", "Status", None), ("commercial_ok", "Commercial", comm), ("license", "Licence", None), ("reason", "Notes / failure evidence", lambda v, r: f"<span class=muted>{E((v or '')[:300])}</span>")]).replace('class="lb sortable"', 'id=t_st class="lb sortable"', 1))
    lim = (ROOT / "docs" / "limitations.md").read_text() if (ROOT / "docs" / "limitations.md").exists() else ""
    H.append(f"<h2 id=lim>Limitations & validation categories</h2><pre>{E(lim)}</pre>")
    H.append(f"<script>{JS}</script></main></body></html>")
    (REPORTS / "dashboard.html").write_text(redact("".join(H)))

    # markdown report
    md = [f"# Natively Vision Benchmark report\n\nGenerated {time.strftime('%Y-%m-%d %H:%M %Z')}. Machine: {hw.get('cpu_brand')}, {hw.get('unified_memory_gb')} GB unified, macOS {(hw.get('macos') or {}).get('product_version')}. Labels frozen {frozen['frozen_at']} ({frozen['aggregate_sha256'][:16]}…).\n"]
    for k, rows in boards.items():
        md.append(f"\n## Leaderboard: {k}\n\n| Config | Task | Images | OK | Code CER [95% CI] | Line exact | Critical recall | One-symbol line | Text recall | P50 | P95 | Peak RSS MB |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            md.append(f"| `{r['config']}` | {r['task']} | {r['coverage']} | {pct(r['ok_rate'])} | {fmt(r['code_cer'])} [{fmt(r['code_cer_lo'])}–{fmt(r['code_cer_hi'])}] | {pct(r['code_line_exact'])} | {pct(r['crit_recall'])} | {pct(r['critical_line'])} (n={r['critical_line_n']}) | {pct(r['text_recall'])} | {ms(r['p50_ms'])} | {ms(r['p95_ms'])} | {fmt(r['rss_peak_mb'], 0)} |")
    md.append(f"\n## Replica of the user screenshot, line 6\n\n`{line6}`\n\n| Config | Task | base | mut1 | mut2 | mut3 |\n|---|---|---|---|---|---|")
    for r in fmp:
        md.append(f"| `{r['config']}` | {r['task']} | " + " | ".join("–" if r[k] is None else ("✓" if r[k] else "✗") for k in ("base", "mut1", "mut2", "mut3")) + " |")
    for key, v in extra.items():
        md.append(f"\n## {key}\n\n```json\n{json.dumps(v, indent=1)[:15000]}\n```")
    md.append("\n## Model status\n\n| Config | Model | Status | Commercial | Notes |\n|---|---|---|---|---|")
    for s in status:
        md.append(f"| `{s['config']}` | {s['family']} | {s['status']} | {s.get('commercial_ok')} | {str(s.get('reason') or '')[:160].replace('|', '/')} |")
    (REPORTS / "report.md").write_text(redact("\n".join(md) + "\n"))
    print(f"wrote {REPORTS / 'dashboard.html'}, report.md, csv/ ({sum(len(v) for v in boards.values())} leaderboard rows)")
