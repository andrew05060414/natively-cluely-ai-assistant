"""Cost model. ESTIMATES ONLY: prices from configs/pricing.yaml (sourced, dated), usage from the
editable assumptions block; context sizes and escalation rates are taken from measured runs when
available (and labelled as such). Local inference has no per-call cash cost; its cost is device
time/battery, reported as measured latency, not converted to dollars."""
from __future__ import annotations
import json, sys
import yaml
from ..paths import ROOT, RUNS


def run(local_source: str, escalate_rate: float | None = None, illustrative_rate: float | None = None):
    """escalate_rate: measured share of screenshots the dev-calibrated gate escalates (holdout, from router/summary.json);
    illustrative_rate: an assumed rate shown for comparison, labelled as an assumption."""
    P = yaml.safe_load((ROOT / "configs" / "pricing.yaml").read_text())
    g, rsn, U = P["gemini38flash"], P["reasoner_text"], P["usage_assumptions"]
    # measured: mean extracted context length (chars -> tokens at 4 chars/token, labelled approx)
    raw = RUNS / "main" / "raw" / f"{local_source}.jsonl"
    rows = [json.loads(l) for l in raw.read_text().splitlines() if l.strip()]
    from ..layout import structure
    from ..score import gt
    lens = []
    for r in rows:
        if not r.get("ok"):
            continue
        if r.get("lines") is not None:
            im = gt(r["image_id"])["image"]
            lens.append(len(structure(r["lines"], im["width"], im["height"])["text_reconstructed"]))
        else:
            lens.append(len(r.get("raw_text") or ""))
    ctx_tok = (sum(lens) / len(lens)) / 4 if lens else 1500
    img_tok = g["image_tokens_by_media_resolution"]["high"]
    def per_shot(price):
        rsn = price  # text reasoner = same Flash model, same tier/date as the vision call
        return {
            "cloud_direct_image_answer": (img_tok + U["reasoner_prompt_overhead_tokens"]) / 1e6 * price["input_per_mtok"] + U["answer_output_tokens"] / 1e6 * price["output_per_mtok"],
            "cloud_extract_then_text_answer": (img_tok + 700) / 1e6 * price["input_per_mtok"] + U["extraction_output_tokens_cloud"] / 1e6 * price["output_per_mtok"]
                                              + (U["extraction_output_tokens_cloud"] + U["reasoner_prompt_overhead_tokens"]) / 1e6 * rsn["input_per_mtok"] + U["answer_output_tokens"] / 1e6 * rsn["output_per_mtok"],
            "local_perception_then_cloud_text_answer": (ctx_tok + U["reasoner_prompt_overhead_tokens"]) / 1e6 * rsn["input_per_mtok"] + U["answer_output_tokens"] / 1e6 * rsn["output_per_mtok"],
        }
    out = {}
    for label, price in (("intro_rate_until_2026-12-31", g), ("standard_rate_from_2027", g["standard_from_2027"])):
        ps = per_shot(price)
        if escalate_rate is not None:
            ps[f"local_with_gate_escalating_{escalate_rate:.0%}_to_cloud_image (measured gate rate)"] = ps["local_perception_then_cloud_text_answer"] + escalate_rate * ps["cloud_direct_image_answer"]
        if illustrative_rate is not None:
            ps[f"local_with_gate_escalating_{illustrative_rate:.0%}_to_cloud_image (assumed rate, not measured)"] = ps["local_perception_then_cloud_text_answer"] + illustrative_rate * ps["cloud_direct_image_answer"]
        out[label] = {k: {"usd_per_screenshot": v, **{f"usd_per_month_{n // 1000}k_dau": v * U["screenshots_per_dau_per_day"] * 30 * n for n in (1000, 10000, 100000)}}
                      for k, v in ps.items()}
    res = {"assumptions": U, "measured": {"local_source": local_source, "mean_context_tokens_approx": ctx_tok, "n": len(lens), "escalate_rate": escalate_rate,
                        "escalate_rate_source": "router/summary.json pipelines_holdout gate escalated share" if escalate_rate is not None else None},
           "illustrative_escalate_rate": illustrative_rate,
           "image_tokens_high": img_tok, "prices": {"gemini38flash": {k: g[k] for k in ("input_per_mtok", "output_per_mtok", "standard_from_2027", "sources", "checked")}}, "tables": out,
           "note": "Estimates, not bills. Local inference cash cost = 0 here; device time is in the latency tables."}
    od = RUNS / "main" / "economics"; od.mkdir(parents=True, exist_ok=True)
    (od / "summary.json").write_text(json.dumps(res, indent=1, default=str))
    return res


if __name__ == "__main__":
    r = run(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else None, float(sys.argv[3]) if len(sys.argv) > 3 else None)
    for lab, t in r["tables"].items():
        print(lab)
        for k, v in t.items():
            print(f"  {k:60s} ${v['usd_per_screenshot']:.5f}/shot  1k ${v['usd_per_month_1k_dau']:,.0f}/mo  10k ${v['usd_per_month_10k_dau']:,.0f}/mo  100k ${v['usd_per_month_100k_dau']:,.0f}/mo")
