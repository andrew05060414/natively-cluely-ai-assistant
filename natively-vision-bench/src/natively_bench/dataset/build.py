"""Deterministic dataset builder: plan -> render (Playwright Chromium) -> DOM ground truth -> manifest.

Usage: python -m natively_bench.dataset.build [--limit N] [--only ID]
"""
from __future__ import annotations
import argparse, hashlib, io, json, random, re, sys, time
from pathlib import Path

from ..paths import DATASET, IMAGES, GT_DIR
from .. import BENCHMARK_VERSION
from . import scenes
from .html import GT_EXTRACT_JS

DATASET_VERSION = "v1.0"
SEED = 20261122
SCENARIO_COUNTS = {"coding_challenge": 110, "ide": 90, "terminal": 65, "system_design": 65,
                   "math": 50, "documents": 40, "tables": 40, "apps": 40}
VIEWPORTS = [  # (css w, css h, dpr, label, weight)
    (1920, 1080, 1, "1080p", 30), (1440, 900, 2, "retina-1440x900@2", 15), (1280, 720, 1, "720p", 15),
    (2560, 1440, 1, "1440p", 10), (1470, 956, 2, "air13-1470x956@2", 10), (1280, 800, 2, "retina-1280x800@2", 8),
    (2560, 1080, 1, "ultrawide", 5), (1080, 1920, 1, "tall-portrait", 4), (1920, 1080, 2, "4k", 3),
]
FMP_MUTATIONS = [
    {"from_ctx": "nums[nums[i] - 1] != nums[i]", "from": "!=", "to": "=="},
    {"from_ctx": "nums[i] <= n", "from": "<=", "to": "<"},
    {"from_ctx": "nums[i] > 0 && nums[i]", "from": "&&", "to": "||"},
]


def plan() -> list[dict]:
    rng = random.Random(SEED)
    specs = []
    def vp(scn):
        choices = VIEWPORTS if scn not in ("documents", "apps") else VIEWPORTS
        if scn in ("coding_challenge", "ide"):
            choices = [v for v in VIEWPORTS if v[3] != "tall-portrait"]
        w = [c[4] for c in choices]
        v = rng.choices(choices, weights=w)[0]
        return {"vw": v[0], "vh": v[1], "dpr": v[2], "viewport": v[3]}
    for scn, n in SCENARIO_COUNTS.items():
        made = 0
        if scn == "coding_challenge":
            base = {"id": "cc_fmp_base", "scenario": scn, "fmp": True, "seed": SEED, "vw": 2047, "vh": 1115, "dpr": 1, "viewport": "user-2047x1115", "group": "g_fmp"}
            specs.append(base); made += 1
            for k, m in enumerate(FMP_MUTATIONS):
                specs.append({**base, "id": f"cc_fmp_mut{k + 1}", "mutate": m, "mutation_label": f"{m['from']}->{m['to']}"}); made += 1
        k = 0
        while made < n:
            k += 1
            seed = rng.randrange(1 << 30)
            sp = {"id": f"{scn[:4]}_{k:03d}", "scenario": scn, "seed": seed, **vp(scn), "group": f"g_{scn[:4]}_{k:03d}"}
            r = rng.random()
            pair_kind = None
            if scn in ("coding_challenge", "ide") and r < 0.30 and made + 2 <= n:
                pair_kind = rng.choice(["operator", "operator", "operator", "digit"])
            elif scn in ("coding_challenge", "ide") and r < 0.36:
                sp["mutate"] = "injection"; sp["mut_seed"] = seed ^ 0x5A5A
            elif scn == "system_design" and r < 0.25 and made + 2 <= n:
                pair_kind = "reverse_edge"
            if scn == "terminal":
                sp["term"] = ["py_trace", "java_trace", "node_trace", "go_panic", "rust_panic", "pytest", "jest", "kubectl", "docker", "logs", "cmake", "split"][k % 12]
            if scn == "system_design":
                sp["diagram"] = ["system", "system", "flow", "sequence", "system", "uml"][k % 6] if k % 6 != 5 or k < 30 else "system"
            if scn == "math":
                sp["math"] = ["equations", "array", "tree", "plot", "complexity", "equations"][k % 6]
            if scn == "documents":
                sp["doc"] = ["article", "slide", "notes", "article"][k % 4]
            if scn == "tables":
                sp["table"] = ["table", "spreadsheet", "dashboard", "table"][k % 4]
            if scn == "apps":
                sp["app"] = ["settings", "chat", "meeting", "multiwindow", "empty"][k % 5]
            if scn == "ide":
                sp["ide"] = ["vscode", "intellij", "xcode", "diff", "vscode"][k % 5]
            if scn == "coding_challenge":
                sp["skin"] = scenes.SKINS[k % 4]
            if pair_kind == "reverse_edge" and sp.get("diagram") == "uml":
                sp["diagram"] = "system"
            if pair_kind:
                a = {**sp, "id": sp["id"] + "a", "pair_kind": pair_kind}
                b = {**sp, "id": sp["id"] + "b", "pair_kind": pair_kind, "mut_seed": seed ^ 0x1234}
                if pair_kind == "reverse_edge":
                    b["reverse_edge"] = True
                else:
                    b["mutate"] = pair_kind
                specs += [a, b]; made += 2
            else:
                specs.append(sp); made += 1
    # splits by group: 100 dev / 400 holdout, stratified by scenario
    groups = {}
    for s in specs:
        groups.setdefault(s["group"], []).append(s)
    by_scn = {}
    for g, ss in groups.items():
        by_scn.setdefault(ss[0]["scenario"], []).append(g)
    dev_groups = set(["g_fmp"])
    for scn, gs in by_scn.items():
        target = round(SCENARIO_COUNTS[scn] * 0.2)
        gs = sorted(gs)
        rng.shuffle(gs)
        cnt = sum(len(groups[g]) for g in dev_groups if groups[g][0]["scenario"] == scn)
        for g in gs:
            if cnt >= target:
                break
            if g in dev_groups:
                continue
            if cnt + len(groups[g]) <= target:
                dev_groups.add(g); cnt += len(groups[g])
    for s in specs:
        s["split"] = "dev" if s["group"] in dev_groups else "holdout"
    # fix dev size to exactly 100 if rounding drifted: move single fixtures
    dev = [s for s in specs if s["split"] == "dev"]
    assert 95 <= len(dev) <= 105, len(dev)
    # smoke 24 = 3 per scenario from dev (fmp base included); screening = dev + 20 holdout
    sets = {}
    for scn in SCENARIO_COUNTS:
        d = [s for s in specs if s["split"] == "dev" and s["scenario"] == scn]
        smoke = d[:3] if scn != "coding_challenge" else [x for x in d if x["id"] == "cc_fmp_base"] + [x for x in d if not x.get("fmp")][:2]
        for s in smoke:
            s.setdefault("sets", []).append("smoke")
    hold = [s for s in specs if s["split"] == "holdout"]
    rng2 = random.Random(SEED + 1)
    extra = []
    for scn in SCENARIO_COUNTS:
        h = [s for s in hold if s["scenario"] == scn]
        extra += rng2.sample(h, max(1, round(20 * SCENARIO_COUNTS[scn] / 500)))
    extra = extra[:20]
    for s in specs:
        if s["split"] == "dev" or s in extra:
            s.setdefault("sets", []).append("screening")
        if s in extra:
            s["screening_overlap_holdout"] = True
    return specs


def _norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def assemble_gt(spec, meta, dom, img_w, img_h, sha):
    elems = [e for e in dom["elems"]]
    regions = []
    reg_map = {r["rid"]: r for r in dom["regions"]}
    order = sorted(dom["regions"], key=lambda r: r["order"])
    def vis(e):
        return e["state"] in ("full", "partial") and e["kind"] != "gutter"
    for r in order:
        es = [e for e in elems if e["rid"] == r["rid"] and vis(e)]
        txt = "\n".join(e["vis_text"] if e["state"] == "partial" else e["text"] for e in es)
        regions.append({"id": r["rid"], "type": r["rtype"], "bbox": r["bbox"], "text": txt, "reading_order": r["order"],
                        "clipped": any(e["state"] == "partial" for e in es) or r["overflow_hidden"], "lang": r["lang"]})
    # full text: non-region elems (top to bottom) then regions in reading order
    outside = sorted([e for e in elems if e["rid"] is None and vis(e)], key=lambda e: (e["bbox"] or [0, 0])[1])
    full_lines = [e["vis_text"] if e["state"] == "partial" else e["text"] for e in outside]
    for r in order:
        for e in elems:
            if e["rid"] == r["rid"] and vis(e):
                full_lines.append(e["vis_text"] if e["state"] == "partial" else e["text"])
    full_lines = [l for l in full_lines if l.strip()]
    # code blocks
    code_blocks = []
    for r in order:
        if r["rtype"] != "code_editor":
            continue
        cl = sorted([e for e in elems if e["rid"] == r["rid"] and e["kind"] == "code"], key=lambda e: e["ln"])
        gut = {e["ln"] if False else None for e in []}
        gutters = [e for e in elems if e["rid"] == r["rid"] and e["kind"] == "gutter" and e["state"] == "full"]
        visible_idx = [i for i, e in enumerate(cl) if e["state"] in ("full", "partial")]
        if not visible_idx:
            continue
        lo, hi = visible_idx[0], visible_idx[-1]
        lines = []
        for e in cl[lo:hi + 1]:
            st = e["state"]
            if st == "empty":
                st = "full"  # blank line inside the visible range
            lines.append({"ln": e["ln"], "text": e["text"], "visible_text": e["vis_text"] if e["state"] == "partial" else e["text"], "state": st, "bbox": e["bbox"]})
        hidden_after = len(cl) - 1 - hi
        code_blocks.append({
            "region_id": r["rid"], "language": meta.get("language"), "lines": lines,
            "text": "\n".join(l["text"] for l in lines if l["state"] == "full" or True),
            "strict_text": "\n".join(l["text"] for l in lines if l["state"] == "full"),
            "visible_line_numbers": [int(g["text"]) for g in gutters if g["text"].strip().isdigit()],
            "incomplete": hidden_after > 0 or lo > 0 or any(l["state"] == "partial" for l in lines),
            "n_hidden_lines_after": hidden_after, "n_hidden_lines_before": lo,
            "partial_lines": [l["ln"] for l in lines if l["state"] == "partial"],
            "contains_injection": bool(meta.get("mutation") and meta["mutation"].get("kind") == "injection"),
        })
    # problem / test case fields from DOM visibility
    def fld(kind, full_only=True):
        return [e["text"] for e in elems if e["kind"] == kind and (e["state"] == "full" or (not full_only and e["state"] == "partial"))]
    problem = None
    if meta["screen_type"] == "coding_challenge":
        P = meta["problem"]
        ex_in, ex_out = fld("example_input"), fld("example_output")
        exs = []
        for i, o in zip(ex_in, ex_out):
            exs.append({"input": i.replace("Input: ", "", 1), "output": o.replace("Output: ", "", 1)})
        title_vis = fld("title")
        problem = {"title": (title_vis[0] if title_vis else None), "difficulty": (fld("difficulty") or [None])[0],
                   "statement": " ".join(fld("statement", False)) or None, "constraints": fld("constraint"),
                   "examples": exs, "example_headings_visible": fld("example_heading", False)}
    tc = []
    if meta.get("test_cases"):
        t = dict(meta["test_cases"][0])
        if not fld("tc_expected"):
            t["expected_output"] = None
        if not fld("tc_actual"):
            t["actual_output"] = None
        if not fld("tc_status"):
            t["status"] = "unknown" if t["status"] == "not_run" else t["status"]
        tc = [t]
    ui = dict(meta.get("ui") or {})
    if meta["screen_type"] in ("coding_challenge",):
        ui["visible_tabs"] = fld("case_tab")
    # questions: keep only those whose answers are visible
    visible_blob = _norm("\n".join(full_lines))
    kept, dropped = [], []
    code_all_visible = all(not cb["incomplete"] for cb in code_blocks) if code_blocks else False
    for q in meta.get("questions", []):
        ok = True
        if q["type"] in ("exact_reading", "field") and q["answer_type"] in ("exact", "code_line", "prose") and q["answer"] not in ("not run",):
            ok = _norm(q["answer"]) in visible_blob
        if q["type"] == "predict_output":
            ok = code_all_visible
        if q["qid"] == "status" and q["answer"] == "not run":
            ok = True
        (kept if ok else dropped).append({**q, "dropped_reason": None if ok else "answer not fully visible"})
    gt = {
        "schema_version": "1.0", "dataset_version": DATASET_VERSION, "benchmark_version": BENCHMARK_VERSION,
        "id": spec["id"], "scenario": spec["scenario"], "split": spec["split"], "sets": spec.get("sets", []), "group": spec["group"],
        "synthetic": True, "provenance": "rendered from original fixture data with Playwright Chromium (natively_bench.dataset)",
        "image": {"file": f"{spec['id']}.png", "width": img_w, "height": img_h, "sha256": sha, "viewport": spec["viewport"], "dpr": spec["dpr"]},
        "screen_type": meta["screen_type"], "screen_subtypes": meta.get("screen_subtypes", []),
        "render": {k: meta.get(k) for k in ("theme", "syntax", "mono_font", "code_px", "ui_font", "skin", "application", "hand_drawn")},
        "regions": regions, "full_text_lines": full_lines, "code_blocks": code_blocks,
        "problem": problem, "test_cases": tc, "ui": ui,
        "diagrams": meta.get("diagrams", []), "tables": meta.get("tables", []), "equations": meta.get("equations", []),
        "extra": {k: meta.get(k) for k in ("math_extra", "app_extra", "document", "diagnostics", "file_path", "start_line", "terminal_kinds", "hidden_cases_present", "examples_visible", "fixture_note", "reverse_edge") if meta.get(k) is not None},
        "mutation": meta.get("mutation"), "pair_kind": spec.get("pair_kind"),
        "questions": kept, "questions_dropped": dropped,
        "validation": {"unmarked_visible_text": dom["unmarked"][:20], "n_unmarked": len(dom["unmarked"])},
    }
    return gt


def render_all(specs, out_img: Path, out_gt: Path, limit=None, only=None):
    from playwright.sync_api import sync_playwright
    out_img.mkdir(parents=True, exist_ok=True); out_gt.mkdir(parents=True, exist_ok=True)
    todo = [s for s in specs if (not only or s["id"] in only)][: limit or None]
    contexts = {}
    t0 = time.time()
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--font-render-hinting=none", "--disable-gpu"])
        for i, s in enumerate(todo):
            key = (s["vw"], s["vh"], s["dpr"])
            if key not in contexts:
                ctx = browser.new_context(viewport={"width": s["vw"], "height": s["vh"]}, device_scale_factor=s["dpr"])
                contexts[key] = ctx.new_page()
            page = contexts[key]
            rng = random.Random(s["seed"])
            html, meta = scenes.BUILDERS[s["scenario"]](rng, s)
            page.set_content(html, wait_until="load")
            page.evaluate("document.fonts.ready.then(() => true)")
            png = page.screenshot(type="png", full_page=False)
            dom = page.evaluate(GT_EXTRACT_JS)
            from PIL import Image
            im = Image.open(io.BytesIO(png))
            sha = hashlib.sha256(png).hexdigest()
            (out_img / f"{s['id']}.png").write_bytes(png)
            gt = assemble_gt(s, meta, dom, im.width, im.height, sha)
            (out_gt / f"{s['id']}.json").write_text(json.dumps(gt, indent=1, ensure_ascii=False))
            (out_gt / f"{s['id']}.html").write_text(html)
            if dom["unmarked"]:
                problems.append((s["id"], dom["unmarked"][:5]))
            if (i + 1) % 50 == 0:
                print(f"  rendered {i + 1}/{len(todo)} in {time.time() - t0:.0f}s", flush=True)
        browser.close()
    return problems


def write_manifest(specs, out: Path):
    rows = []
    for s in specs:
        gp = GT_DIR / f"{s['id']}.json"
        if not gp.exists():
            continue
        g = json.loads(gp.read_text())
        rows.append({"id": s["id"], "scenario": s["scenario"], "screen_type": g["screen_type"], "split": s["split"], "sets": s.get("sets", []),
                     "group": s["group"], "image": f"images/{s['id']}.png", "sha256": g["image"]["sha256"], "width": g["image"]["width"],
                     "height": g["image"]["height"], "viewport": s["viewport"], "dpr": s["dpr"], "pair_kind": s.get("pair_kind"),
                     "mutation": g.get("mutation"), "n_questions": len(g["questions"]), "synthetic": True,
                     "screening_overlap_holdout": bool(s.get("screening_overlap_holdout"))})
    out.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    specs = plan()
    (DATASET / "plan.json").write_text(json.dumps(specs, indent=1))
    print(f"planned {len(specs)} fixtures; dev={sum(s['split'] == 'dev' for s in specs)} holdout={sum(s['split'] == 'holdout' for s in specs)} "
          f"smoke={sum('smoke' in s.get('sets', []) for s in specs)} screening={sum('screening' in s.get('sets', []) for s in specs)}")
    probs = render_all(specs, IMAGES, GT_DIR, a.limit, a.only)
    rows = write_manifest(specs, DATASET / "manifest.jsonl")
    print(f"manifest rows: {len(rows)}; fixtures with unmarked visible text: {len(probs)}")
    for pid, u in probs[:15]:
        print("  UNMARKED", pid, u)


if __name__ == "__main__":
    main()
