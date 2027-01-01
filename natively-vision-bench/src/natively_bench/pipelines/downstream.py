"""Downstream utility: same text-only local reasoner answers the frozen per-image questions from
different extraction contexts. Steps (core venv): build_contexts -> (mlx venv) scripts/reasoner_mlx.py
-> score. Contexts: gt_text (oracle ceiling), none (guessing floor), and each extractor's output
(OCR engines: layoutv1 reconstructed text; generative: raw transcription or JSON record). Scoring is
deterministic (metrics.core.answer_match), never an LLM judge."""
from __future__ import annotations
import json, sys
from collections import defaultdict
from pathlib import Path

from ..paths import RUNS
from ..layout import structure

OUT = RUNS / "main" / "downstream"
MAX_CTX_CHARS = 12000


def _raw(cid, task):
    p = RUNS / "main" / "raw" / f"{cid}__{task}.jsonl"
    d = {}
    for l in p.read_text().splitlines():
        if l.strip():
            r = json.loads(l); d[r["image_id"]] = r
    return d


def context_for(row, g):
    if not row or not row.get("ok"):
        return ""
    if row.get("lines") is not None:
        return structure(row["lines"], g["image"]["width"], g["image"]["height"])["text_reconstructed"]
    return row.get("raw_text") or ""


def gt_context(g):
    """Oracle context: the screen's ground-truth text as displayed. Code-editor lines carry their visible gutter
    numbers, as on screen (and as OCR reads them); without them "quote line N" questions are unanswerable
    from GT, which made the earlier gt_text 'ceiling' score below real OCR (fixed 2026-11-23)."""
    out, pos = [], 0
    lines = list(g["full_text_lines"])
    numbered = {}
    for cb in g.get("code_blocks") or []:
        vis = set(cb.get("visible_line_numbers") or [])
        for l in cb["lines"]:
            t = l.get("visible_text", l["text"])
            if t.strip() and l["ln"] in vis:
                numbered.setdefault(t, []).append(f"{l['ln']}  {t}")
    for t in lines:
        q = numbered.get(t)
        out.append(q.pop(0) if q else t)
    return "\n".join(out)


def build_contexts(sources: list[str], image_ids: list[str]):
    from ..score import gt
    OUT.mkdir(parents=True, exist_ok=True)
    raws = {s: _raw(*s.rsplit("__", 1)) for s in sources}
    items = []
    for i in image_ids:
        g = gt(i)
        qs = [q for q in g["questions"] if not q.get("dropped_reason")]
        if not qs:
            continue
        ctxs = {"gt_text": gt_context(g), "none": ""}
        for s in sources:
            if i in raws[s]:
                ctxs[s] = context_for(raws[s][i], g)
        for src, c in ctxs.items():
            for q in qs:
                items.append({"id": f"{src}|{i}|{q['qid']}", "source": src, "image_id": i, "qid": q["qid"], "context": c[:MAX_CTX_CHARS],
                              "context_truncated": len(c) > MAX_CTX_CHARS, "question": q["question"]})
    (OUT / "items.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in items) + "\n")
    print(f"{len(items)} QA items over {len(image_ids)} images, sources {['gt_text', 'none'] + sources}")


def score():
    from ..score import gt
    from ..metrics.core import answer_match
    from ..metrics.stats import wilson, latency_summary
    ans = [json.loads(l) for l in (OUT / "answers.jsonl").read_text().splitlines() if l.strip()]
    by = defaultdict(list); bytype = defaultdict(lambda: defaultdict(list))
    for a in ans:
        g = gt(a["image_id"])
        q = next(q for q in g["questions"] if q["qid"] == a["qid"])
        ok = answer_match(q["answer"], a["answer"], q["answer_type"], q.get("keyfacts"))
        by[a["source"]].append((ok, a.get("ms"), a["image_id"]))
        bytype[a["source"]][q["type"]].append(ok)
    S = {}
    for s, v in by.items():
        k = sum(x[0] for x in v); _, lo, hi = wilson(k, len(v))
        S[s] = {"n": len(v), "accuracy": k / len(v), "ci95": [lo, hi], "reasoner_latency": latency_summary([x[1] for x in v]),
                "by_question_type": {t: {"n": len(x), "acc": sum(x) / len(x)} for t, x in bytype[s].items()}}
    meta = json.loads((OUT / "reasoner_meta.json").read_text()) if (OUT / "reasoner_meta.json").exists() else {}
    out = {"reasoner": meta, "results": dict(sorted(S.items(), key=lambda kv: -kv[1]["accuracy"]))}
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))
    for s, v in out["results"].items():
        print(f"{s:45s} acc {v['accuracy']:.3f} [{v['ci95'][0]:.3f},{v['ci95'][1]:.3f}] n={v['n']}")


if __name__ == "__main__":
    if sys.argv[1] == "contexts":
        import json as _j
        ids = [json.loads(l)["id"] for l in (Path(__file__).resolve().parents[3] / "dataset" / "manifest.jsonl").read_text().splitlines()
               if l.strip() and sys.argv[2] in json.loads(l)["sets"] + [json.loads(l)["split"]]]
        build_contexts(sys.argv[3:], ids)
    else:
        score()
