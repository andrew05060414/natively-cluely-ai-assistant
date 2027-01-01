"""Persistent screen context experiment on dataset/sequences.

Strategies (same OCR engine underneath):
  none        OCR every frame
  exact_hash  reuse cached text when the PNG pixels are byte-identical (sha256 of decoded RGB)
  dhash_le2   reuse when the 64-bit difference hash is within Hamming distance 2 (typical
              "perceptual dedupe"; expected to wrongly reuse one-symbol edits -- that is the test)
  diff_bands  exact pixel diff vs the last processed frame; unchanged -> reuse; changed rows are
              grouped into horizontal bands (padded to whole text lines) and only those bands are
              re-OCR'd and spliced into the cached line list; >45% of rows changed -> full OCR.

Per frame we record wall time (hash/diff + OCR), fraction of pixels reprocessed, whether the
output is stale (frame text changed since the cached result but no OCR ran), and line-level
agreement with (a) the frame's ground truth and (b) the no-cache output of the same engine on the
same frame (isolates caching error from OCR error). One-symbol edit frames are reported separately.
"""
from __future__ import annotations
import hashlib, json, os, sys, tempfile, time
from pathlib import Path

import numpy as np
from PIL import Image

from ..paths import DATASET, RUNS
from ..adapters.ocr_engines import Adapter as OCR

SEQ = DATASET / "sequences"


def dhash(im: Image.Image, n=8) -> int:
    g = np.asarray(im.convert("L").resize((n + 1, n), Image.BILINEAR), dtype=np.int16)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def ham(a, b):
    return bin(a ^ b).count("1")


def _ocr(engine, im: Image.Image, box=None):
    """Run engine on full image or crop (x0,y0,x1,y1); returns lines in full-image coords + ms."""
    crop = im.crop(box) if box else im
    fd, tmp = tempfile.mkstemp(suffix=".png"); os.close(fd)
    crop.save(tmp)
    t = time.perf_counter()
    r = engine.run({"id": "persist", "image": tmp})
    ms = (time.perf_counter() - t) * 1000
    os.unlink(tmp)
    lines = r["lines"]
    if box:
        for l in lines:
            b = l["bbox"]; l["bbox"] = [b[0] + box[0], b[1] + box[1], b[2] + box[0], b[3] + box[1]]
    return lines, ms


def _norm(s):
    return " ".join((s or "").split())


def line_agreement(ref_lines, hyp_lines):
    R = [_norm(x) for x in ref_lines if _norm(x)]
    H = {_norm(x) for x in hyp_lines if _norm(x)}
    return sum(1 for x in R if x in H) / len(R) if R else 1.0


def run(engine_cfg: dict, label: str, run_id="main"):
    eng = OCR(engine_cfg); eng.load()
    manifest = json.loads((SEQ / "manifest.json").read_text())
    out_rows = []
    for seq in manifest:
        frames = seq["frames"]
        imgs = [Image.open(SEQ / seq["id"] / f"{f['k']:03d}.png").convert("RGB") for f in frames]
        gts = [json.loads((SEQ / seq["id"] / f"{f['k']:03d}.json").read_text()) for f in frames]
        # reference: no-cache output per frame
        ref_out = []
        for k, im in enumerate(imgs):
            lines, ms = _ocr(eng, im)
            ref_out.append((lines, ms))
        for strat in ("none", "exact_hash", "dhash_le2", "diff_bands"):
            cache_lines, cache_arr, cache_hash, cache_dh, cache_gt_sig = None, None, None, None, None
            for k, im in enumerate(imgs):
                t0 = time.perf_counter()
                arr = np.asarray(im)
                gt_sig = _gt_sig(gts[k])
                reproc = 1.0
                ocr_ms = 0.0
                if strat == "none" or cache_lines is None:
                    lines, ocr_ms = ref_out[k] if strat == "none" else _ocr(eng, im)
                    action = "full"
                elif strat == "exact_hash":
                    h = hashlib.sha256(arr.tobytes()).hexdigest()
                    if h == cache_hash:
                        lines, action, reproc = cache_lines, "reuse", 0.0
                    else:
                        lines, ocr_ms = _ocr(eng, im); action = "full"
                elif strat == "dhash_le2":
                    d = dhash(im)
                    if ham(d, cache_dh) <= 2:
                        lines, action, reproc = cache_lines, "reuse", 0.0
                    else:
                        lines, ocr_ms = _ocr(eng, im); action = "full"
                else:  # diff_bands
                    diff = np.any(arr != cache_arr, axis=2)
                    rows = np.where(diff.any(axis=1))[0]
                    if rows.size == 0:
                        lines, action, reproc = cache_lines, "reuse", 0.0
                    elif rows.size > 0.45 * arr.shape[0]:
                        lines, ocr_ms = _ocr(eng, im); action = "full"
                    else:
                        # group changed rows into bands, pad by ~1.5 text lines (32 px at 1x)
                        pad = 32 * max(1, round(arr.shape[1] / 1600))
                        bands, s0, prev = [], rows[0], rows[0]
                        for r in rows[1:]:
                            if r - prev > pad:
                                bands.append((s0, prev)); s0 = r
                            prev = r
                        bands.append((s0, prev))
                        bands = [(max(0, a - pad), min(arr.shape[0], b + pad)) for a, b in bands]
                        kept = [l for l in cache_lines if not any(l["bbox"][3] > a and l["bbox"][1] < b for a, b in bands)]
                        new = []
                        for a, b in bands:
                            ls, ms = _ocr(eng, im, (0, int(a), arr.shape[1], int(b)))
                            ocr_ms += ms
                            # keep only lines whose centre lies inside the band core (avoid duplicates at band edges)
                            new += [l for l in ls if a <= (l["bbox"][1] + l["bbox"][3]) / 2 <= b]
                        lines = sorted(kept + new, key=lambda l: (round(l["bbox"][1] / 10), l["bbox"][0]))
                        action = "partial"
                        reproc = sum(b - a for a, b in bands) / arr.shape[0]
                wall = (time.perf_counter() - t0) * 1000 if strat != "none" else ref_out[k][1]
                stale = action == "reuse" and cache_gt_sig is not None and gt_sig != cache_gt_sig
                texts = [l["text"] for l in lines]
                fr = frames[k]
                row = {"engine": label, "seq": seq["id"], "k": k, "strategy": strat, "op": fr["op"]["type"], "text_changed": fr["text_changed"],
                       "critical": fr["critical"], "action": action, "reprocessed_frac": reproc, "wall_ms": wall, "ocr_ms": ocr_ms, "stale": stale,
                       "gt_line_recall": line_agreement(gts[k]["text_lines"], texts),
                       "agree_with_nocache": line_agreement([l["text"] for l in ref_out[k][0]], texts)}
                if fr["critical"]:
                    ln = fr["op"]["ln"]
                    gl = next((c["text"] for c in gts[k]["code_lines"] if c["ln"] == ln), None)
                    nc = {_norm(l["text"]) for l in ref_out[k][0]}
                    row["critical_line_gt"] = gl
                    row["critical_line_in_output"] = _norm(gl) in {_norm(t) for t in texts} if gl else None
                    row["critical_line_in_nocache"] = _norm(gl) in nc if gl else None
                    # did the strategy reflect the edit at all (output changed vs previous frame output)?
                    row["output_changed_vs_prev"] = texts != [l["text"] for l in prev_lines] if k else None
                out_rows.append(row)
                prev_lines = lines
                if action != "reuse":
                    cache_lines, cache_arr = lines, arr
                    cache_hash = hashlib.sha256(arr.tobytes()).hexdigest()
                    cache_dh = dhash(im)
                    cache_gt_sig = gt_sig
    eng.close() if hasattr(eng, "close") else None
    od = RUNS / run_id / "persistent"; od.mkdir(parents=True, exist_ok=True)
    (od / f"{label}.jsonl").write_text("\n".join(json.dumps(r) for r in out_rows) + "\n")
    return out_rows


def _gt_sig(g):
    """Visible-text signature. Trailing whitespace is invisible (typing a trailing space leaves the pixels
    byte-identical), so it must not count as a text change."""
    return json.dumps([l.rstrip() for l in g["text_lines"]])


def recompute_stale(rows):
    """Re-derive `stale` from saved rows + ground truth (no OCR re-run)."""
    from collections import defaultdict
    cache = {}
    sigs = {}
    for r in sorted(rows, key=lambda r: (r["engine"], r["seq"], r["strategy"], r["k"])):
        key = (r["seq"], r["k"])
        if key not in sigs:
            sigs[key] = _gt_sig(json.loads((SEQ / r["seq"] / f"{r['k']:03d}.json").read_text()))
        ck = (r["engine"], r["seq"], r["strategy"])
        r["stale"] = r["action"] == "reuse" and ck in cache and sigs[key] != cache[ck]
        if r["action"] != "reuse":
            cache[ck] = sigs[key]
    return rows


def summarize(rows):
    from collections import defaultdict
    from ..metrics.stats import latency_summary
    by = defaultdict(list)
    for r in rows:
        by[(r["engine"], r["strategy"])].append(r)
    out = {}
    for k, rs in by.items():
        ch = [r for r in rs if r["text_changed"]]
        cr = [r for r in rs if r["critical"]]
        out["|".join(k)] = {
            "frames": len(rs), "ocr_calls_full": sum(r["action"] == "full" for r in rs), "partial": sum(r["action"] == "partial" for r in rs),
            "reused": sum(r["action"] == "reuse" for r in rs), "mean_reprocessed_frac": sum(r["reprocessed_frac"] for r in rs) / len(rs),
            "stale_frames": sum(r["stale"] for r in rs), "stale_rate_on_changed": sum(r["stale"] for r in ch) / len(ch) if ch else None,
            "missed_symbol_edits": sum(1 for r in cr if r["action"] == "reuse"), "symbol_edits": len(cr),
            "critical_line_correct": sum(1 for r in cr if r.get("critical_line_in_output")), "critical_line_correct_nocache": sum(1 for r in cr if r.get("critical_line_in_nocache")),
            "mean_gt_line_recall": sum(r["gt_line_recall"] for r in rs) / len(rs),
            "mean_agree_with_nocache": sum(r["agree_with_nocache"] for r in rs) / len(rs),
            "latency_all": latency_summary([r["wall_ms"] for r in rs]),
            "latency_changed_frames": latency_summary([r["wall_ms"] for r in ch]),
            "total_ms": sum(r["wall_ms"] for r in rs),
        }
    return out


if __name__ == "__main__" and sys.argv[1:2] == ["--rescore"]:
    od = RUNS / "main" / "persistent"
    allrows = []
    for f in sorted(od.glob("*.jsonl")):
        allrows += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    allrows = recompute_stale(allrows)
    for eng in {r["engine"] for r in allrows}:
        (od / f"{eng}.jsonl").write_text("\n".join(json.dumps(r) for r in allrows if r["engine"] == eng) + "\n")
    S = summarize(allrows)
    (od / "summary.json").write_text(json.dumps(S, indent=1))
    for k, v in S.items():
        print(k, v["stale_frames"], v["missed_symbol_edits"], v["reused"])
elif __name__ == "__main__":
    import yaml
    from ..registry import load_registry, config_by_id
    reg = load_registry()
    allrows = []
    for cid in sys.argv[1:]:
        cfg = config_by_id(reg, cid)
        allrows += run(cfg["params"], cid)
    S = summarize(allrows)
    (RUNS / "main" / "persistent" / "summary.json").write_text(json.dumps(S, indent=1))
    for k, v in S.items():
        print(k, {x: v[x] for x in ("frames", "ocr_calls_full", "partial", "reused", "stale_frames", "missed_symbol_edits", "symbol_edits", "critical_line_correct", "critical_line_correct_nocache", "total_ms")},
              "agree", round(v["mean_agree_with_nocache"], 3))
