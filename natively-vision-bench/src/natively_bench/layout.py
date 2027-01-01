"""Deterministic layout reconstruction + rule-based structuring for non-generative OCR output.

Named `layoutv1` in results. It is a separate component: OCR engines are never credited for
semantics produced here. No autocorrection of characters/operators/identifiers is performed.
"""
from __future__ import annotations
import json, re, statistics

LAYOUT_NAME = "layoutv1"

# ------------------------------------------------------------------ XY-cut

def _gaps(intervals, lo, hi, min_gap):
    iv = sorted(intervals)
    gaps, cur = [], lo
    for a, b in iv:
        if a - cur >= min_gap:
            gaps.append((cur, a))
        cur = max(cur, b)
    if hi - cur >= min_gap:
        gaps.append((cur, hi))
    return [g for g in gaps if g[0] > lo and g[1] < hi]


def xy_cut(lines, box, depth=0, W=1, H=1):
    """Recursively split lines into blocks along the widest whitespace gap (vertical first)."""
    if len(lines) <= 1 or depth > 8:
        return [lines]
    x0, y0, x1, y1 = box
    vg = _gaps([(l["bbox"][0], l["bbox"][2]) for l in lines], x0, x1, max(18, 0.012 * W))
    hg = _gaps([(l["bbox"][1], l["bbox"][3]) for l in lines], y0, y1, max(30, 0.03 * H))
    best = None
    if vg:
        g = max(vg, key=lambda g: g[1] - g[0])
        best = ("v", (g[0] + g[1]) / 2, g[1] - g[0])
    if hg:
        g = max(hg, key=lambda g: g[1] - g[0])
        if best is None or (g[1] - g[0]) > 1.6 * best[2]:
            best = ("h", (g[0] + g[1]) / 2, g[1] - g[0])
    if best is None:
        return [lines]
    axis, cut, _ = best
    if axis == "v":
        A = [l for l in lines if (l["bbox"][0] + l["bbox"][2]) / 2 < cut]; B = [l for l in lines if (l["bbox"][0] + l["bbox"][2]) / 2 >= cut]
        if not A or not B:
            return [lines]
        return xy_cut(A, (x0, y0, cut, y1), depth + 1, W, H) + xy_cut(B, (cut, y0, x1, y1), depth + 1, W, H)
    A = [l for l in lines if (l["bbox"][1] + l["bbox"][3]) / 2 < cut]; B = [l for l in lines if (l["bbox"][1] + l["bbox"][3]) / 2 >= cut]
    if not A or not B:
        return [lines]
    return xy_cut(A, (x0, y0, x1, cut), depth + 1, W, H) + xy_cut(B, (x0, cut, x1, y1), depth + 1, W, H)


def merge_rows(lines):
    """Merge OCR fragments that share a baseline (same visual row) left-to-right."""
    rows = []
    for l in sorted(lines, key=lambda l: (l["bbox"][1] + l["bbox"][3]) / 2):
        cy = (l["bbox"][1] + l["bbox"][3]) / 2; h = l["bbox"][3] - l["bbox"][1]
        for r in rows:
            rcy = (r["bbox"][1] + r["bbox"][3]) / 2; rh = r["bbox"][3] - r["bbox"][1]
            if abs(cy - rcy) < 0.45 * min(h, rh):
                r["parts"].append(l)
                r["bbox"] = [min(r["bbox"][0], l["bbox"][0]), min(r["bbox"][1], l["bbox"][1]), max(r["bbox"][2], l["bbox"][2]), max(r["bbox"][3], l["bbox"][3])]
                break
        else:
            rows.append({"parts": [l], "bbox": list(l["bbox"])})
    out = []
    for r in rows:
        ps = sorted(r["parts"], key=lambda p: p["bbox"][0])
        cw = _char_w(ps)
        text = ps[0]["text"]
        for a, b in zip(ps, ps[1:]):
            gap = b["bbox"][0] - a["bbox"][2]
            text += " " * max(1, round(gap / cw)) + b["text"]
        out.append({"text": text, "bbox": r["bbox"], "confidence": min((p.get("confidence") or 1.0) for p in ps), "parts": ps})
    return sorted(out, key=lambda l: l["bbox"][1])


def _char_w(parts):
    """Monospace advance via least squares width = cw*len + pad (robust to box padding)."""
    pts = [(len(p["text"]), p["bbox"][2] - p["bbox"][0]) for p in parts if len(p["text"].strip()) >= 4]
    if len(pts) >= 3 and len({n for n, _ in pts}) >= 2:
        n = len(pts); sx = sum(a for a, _ in pts); sy = sum(b for _, b in pts)
        sxx = sum(a * a for a, _ in pts); sxy = sum(a * b for a, b in pts)
        den = n * sxx - sx * sx
        if den > 0:
            cw = (n * sxy - sx * sy) / den
            med = statistics.median(b / a for a, b in pts)
            if 0.5 * med < cw < 1.3 * med:
                return cw
    ws = [(p["bbox"][2] - p["bbox"][0]) / len(p["text"]) for p in parts if len(p["text"].strip()) >= 3]
    return statistics.median(ws) if ws else 8.0


CODE_CHARS = re.compile(r"[;{}()\[\]=<>]|\b(def|class|return|for|while|if|else|func|fn|let|const|var|int|public|import|SELECT|FROM)\b")
NUM_ONLY = re.compile(r"^\s*\d{1,4}\s*$")
CODE_STRONG = re.compile(r"[;{}]|\b(def|class|return|for|while|if|else|elif|func|fn|let|const|var|public|private|import|package|SELECT|FROM|WHERE)\b")
LEAD_NUM = re.compile(r"^(\d{1,4})\s+(?=\S)")


def is_codeish(rows):
    if not rows:
        return False
    hits = sum(1 for r in rows if CODE_CHARS.search(r["text"]))
    return hits >= max(2, 0.45 * len(rows))


def strip_gutter_rows(rows):
    """Remove line-number gutter. Geometric rule: integers whose box starts left of the code's
    left edge (median x of non-numeric rows minus 1.5 chars) are gutter, whether returned as
    separate boxes or merged into the row text. Returns rows, visible_line_numbers."""
    code_rows = [r for r in rows if CODE_STRONG.search(r["text"]) and not NUM_ONLY.match(r["text"]) and not LEAD_NUM.match(r["text"])] or \
                [r for r in rows if CODE_CHARS.search(r["text"]) and not NUM_ONLY.match(r["text"]) and not LEAD_NUM.match(r["text"])]
    code_x = [r["bbox"][0] for r in code_rows]
    if code_x:
        cx = min(code_x)
        cw = _char_w([p for r in code_rows for p in (r.get("parts") or [r]) if not NUM_ONLY.match(p["text"])])
        out, nums = [], []
        for r in rows:
            ps = sorted(r.get("parts") or [r], key=lambda p: p["bbox"][0])
            if NUM_ONLY.match(ps[0]["text"]) and ps[0]["bbox"][2] < cx + 0.5 * cw:
                nums.append(int(ps[0]["text"]))
                rest = ps[1:]
                if not rest:
                    continue
                m = re.match(r"^\s*\d+\s*", r["text"])
                r = {**r, "text": r["text"][m.end():] if m else r["text"], "parts": rest,
                     "bbox": [rest[0]["bbox"][0], r["bbox"][1], r["bbox"][2], r["bbox"][3]]}
            else:
                m = LEAD_NUM.match(r["text"])
                if m and r["bbox"][0] < cx - 1.5 * cw and len(ps) == 1:
                    nums.append(int(m.group(1)))
                    w = r["bbox"][2] - r["bbox"][0]
                    newx = r["bbox"][0] + w * (len(r["text"]) - len(r["text"][m.end():].lstrip())) / max(1, len(r["text"]))
                    r = {**r, "text": r["text"][m.end():].lstrip(), "bbox": [newx, r["bbox"][1], r["bbox"][2], r["bbox"][3]], "parts": None}
            out.append(r)
        if nums:
            return out, sorted(set(nums))
    nums = []
    # separate number-only rows that sit left of the block
    only = [r for r in rows if NUM_ONLY.match(r["text"])]
    if len(only) >= 3:
        rows = [r for r in rows if r not in only]
        nums = sorted(int(r["text"]) for r in only)
    out = []
    lead = [LEAD_NUM.match(r["text"]) for r in rows]
    seq = [int(m.group(1)) for m in lead if m]
    ascending = len(seq) >= max(3, 0.5 * len(rows)) and all(b > a for a, b in zip(seq, seq[1:]))
    for r, m in zip(rows, lead):
        if ascending and m:
            nums.append(int(m.group(1)))
            # remove number and the gap, keep relative indentation via geometry later
            r = {**r, "text": r["text"][m.end():], "gutter_stripped": True}
            if r.get("parts"):
                ps = r["parts"]
                if NUM_ONLY.match(ps[0]["text"]) and len(ps) > 1:
                    r["bbox"] = [ps[1]["bbox"][0], r["bbox"][1], r["bbox"][2], r["bbox"][3]]
        out.append(r)
    return out, sorted(set(nums))


def rebuild_indent(rows):
    """Indentation from x offsets and measured monospace char width (no snapping/fixing)."""
    if not rows:
        return ""
    crow = [r for r in rows if CODE_STRONG.search(r["text"])] or [r for r in rows if CODE_CHARS.search(r["text"])] or rows
    parts = [p for r in crow for p in (r.get("parts") or [r]) if not NUM_ONLY.match(p["text"])]
    cw = _char_w(parts)
    x0 = min(r["bbox"][0] for r in crow if r["text"].strip())
    # blank lines: infer from vertical gaps larger than 1.6x the median line pitch
    pitches = [b["bbox"][1] - a["bbox"][1] for a, b in zip(rows, rows[1:]) if b["bbox"][1] > a["bbox"][1]]
    pitch = statistics.median(pitches) if pitches else None
    out = []
    for i, r in enumerate(rows):
        if i and pitch:
            gap = r["bbox"][1] - rows[i - 1]["bbox"][1]
            extra = int(round(gap / pitch)) - 1
            out += [""] * max(0, min(extra, 3))
        ind = max(0, int(round((r["bbox"][0] - x0) / cw)))
        out.append(" " * ind + r["text"].lstrip())
    return "\n".join(out)

# ------------------------------------------------------------------ rule-based structuring

LANGS = {"python3": "python", "python": "python", "java": "java", "c++": "cpp", "cpp": "cpp", "c": "c", "javascript": "javascript", "typescript": "typescript",
         "go": "go", "golang": "go", "rust": "rust", "sql": "sql", "shell script": "bash", "bash": "bash", "yaml": "yaml", "json": "json", "swift": "swift", "plain text": "pseudocode"}


def classify(text: str, n_code_rows: int, n_rows: int) -> str:
    t = text.lower()
    if n_rows <= 6 and n_code_rows == 0 and len(t) < 120:
        return "empty"
    if re.search(r"\bexpected output\b|\btestcase\b|\bcase \d\b|\bconstraints:", t) and re.search(r"\bsubmit\b|\brun\b", t):
        return "coding_challenge"
    if re.search(r"traceback|exception in thread|panic:|\$ |% |error:|failed|crashloopbackoff|container id|restarts", t) and n_code_rows < 0.5 * n_rows:
        return "terminal"
    if re.search(r"\bexplorer\b|\bproblems\b|ln \d+, col \d+|utf-8", t):
        return "code_diff" if re.search(r"^[+-]\s", text, re.M) and "code review" in t else "ide"
    if re.search(r"fx\s+=|=sum\(", t):
        return "spreadsheet"
    if re.search(r"dashboard|active users|error rate|mrr|p95 latency", t):
        return "dashboard"
    if re.search(r"mute|stop video|leave|share", t) and re.search(r"interviewer|speaker|candidate|:", t):
        return "meeting"
    if re.search(r"launch at login|appearance|shortcuts|privacy", t):
        return "settings"
    if re.search(r"# general|# deploys|# incidents", t):
        return "chat"
    if re.search(r"[∑√σλΔ]|o\(n|log_|lim|\^2", t) and n_code_rows < 3:
        return "math"
    if n_code_rows >= 5:
        return "ide"
    if len(text) > 900:
        return "document"
    return "unknown"


def structure(lines: list[dict], W: int, H: int) -> dict:
    """OCR lines -> extraction record (schema 1.0) + reconstructed text variants."""
    if not lines:
        return {"record": {"schema_version": "1.0", "screen_type": "unknown", "code_blocks": [], "regions": []}, "text_reconstructed": "", "blocks": []}
    blocks = xy_cut(lines, (0, 0, W, H), W=W, H=H)
    blocks = sorted(blocks, key=lambda b: (min(l["bbox"][0] for l in b) // (W / 4), min(l["bbox"][1] for l in b)))
    # split code blocks into [header text][code][footer text]; then merge vertically adjacent code blocks
    pieces = []
    for bl in blocks:
        rows = merge_rows(bl)
        if is_codeish(rows):
            idx = [i for i, r in enumerate(rows) if CODE_CHARS.search(r["text"]) or NUM_ONLY.match(r["text"])]
            a, b = idx[0], idx[-1]
            if a > 0: pieces.append(("text", rows[:a]))
            pieces.append(("code", rows[a:b + 1]))
            if b + 1 < len(rows): pieces.append(("text", rows[b + 1:]))
        else:
            pieces.append(("text", rows))
    merged = []
    for kind, rows in pieces:
        if merged and kind == "code" and merged[-1][0] == "code":
            prev = merged[-1][1]
            px0 = min(r["bbox"][0] for r in prev); x0 = min(r["bbox"][0] for r in rows)
            lh = statistics.median([r["bbox"][3] - r["bbox"][1] for r in prev + rows])
            gap = min(r["bbox"][1] for r in rows) - max(r["bbox"][3] for r in prev)
            if abs(px0 - x0) < 0.06 * W and 0 <= gap < 8 * lh:
                merged[-1] = ("code", prev + rows); continue
        merged.append((kind, rows))
    recs, regions, code_blocks, texts = [], [], [], []
    for bi, (kind, rows) in enumerate(merged):
        bbox = [min(r["bbox"][0] for r in rows), min(r["bbox"][1] for r in rows), max(r["bbox"][2] for r in rows), max(r["bbox"][3] for r in rows)]
        code = kind == "code"
        if code:
            rows2, nums = strip_gutter_rows(rows)
            txt = rebuild_indent(rows2)
            code_blocks.append({"region_id": f"b{bi}", "language": None, "text": txt, "visible_line_numbers": nums, "incomplete": None})
        else:
            txt = "\n".join(r["text"] for r in rows)
        conf = [r["confidence"] for r in rows if r.get("confidence") is not None]
        regions.append({"id": f"b{bi}", "type": "code_editor" if code else "text", "bbox": [round(v, 1) for v in bbox], "text": txt, "reading_order": bi,
                        "confidence": min(conf) if conf else None, "clipped": None})
        texts.append(txt)
    full = "\n".join(texts)
    n_code = sum(len(cb["text"].split("\n")) for cb in code_blocks)
    st = classify(full, n_code, len(lines))
    rec = {"schema_version": "1.0", "screen_type": st, "screen_subtypes": [], "regions": regions, "code_blocks": code_blocks,
           "problem": None, "test_cases": [], "ui": {"visible_tabs": [], "active_tabs": [], "buttons": [], "errors": [], "execution_status": "unknown"},
           "diagrams": [], "tables": [], "equations": [], "uncertainties": [], "limitations": ["layoutv1 heuristic structure; no semantics from OCR engine"],
           "provenance": {"structure": LAYOUT_NAME}}
    flat = [r["text"].strip() for r in merge_rows(lines)]
    joined = "\n".join(flat)
    # language label (editor header dropdown)
    for r in flat[:60]:
        if r.lower() in LANGS:
            for cb in code_blocks:
                cb["language"] = LANGS[r.lower()]
            break
    if st == "coding_challenge":
        p = {"title": None, "difficulty": None, "statement": None, "constraints": [], "examples": []}
        m = re.search(r"\b(Easy|Medium|Hard)\b", joined)
        if m:
            p["difficulty"] = m.group(1)
            # title = line just above difficulty badge
            idx = next((i for i, l in enumerate(flat) if l == m.group(1)), None)
            if idx and idx > 0:
                p["title"] = flat[idx - 1]
        ins = re.findall(r"^Input:\s*(.+)$", joined, re.M); outs = re.findall(r"^Output:\s*(.+)$", joined, re.M)
        p["examples"] = [{"input": a, "output": b} for a, b in zip(ins, outs)]
        p["constraints"] = [l for l in flat if re.search(r"<=|<\s|10\^|2\^", l) and len(l) < 60 and not CODE_CHARS.search(l.replace("<=", "").replace("<", ""))]
        rec["problem"] = p
        tc = {"input": None, "expected_output": None, "actual_output": None, "status": "unknown", "selected": True}
        for i, l in enumerate(flat):
            if l.lower().startswith("expected output") and i + 1 < len(flat):
                tc["expected_output"] = flat[i + 1]
            if l == "Output" and i + 1 < len(flat):
                tc["actual_output"] = flat[i + 1]
        sm = re.search(r"\b(Accepted|Wrong Answer|Runtime Error)\b", joined)
        if sm:
            tc["status"] = sm.group(1).lower().replace(" ", "_")
            rec["ui"]["execution_status"] = tc["status"]
        rec["test_cases"] = [tc]
        rec["ui"]["visible_tabs"] = re.findall(r"\bCase \d+\b", joined)
    return {"record": rec, "text_reconstructed": full, "blocks": regions}

# ------------------------------------------------------------------ VLM JSON parsing

def parse_json_output(text: str):
    """Tolerant extraction of the first JSON object. Returns (obj|None, info). No content repair."""
    if not text:
        return None, {"valid": False, "reason": "empty"}
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t); t = re.sub(r"\s*```\s*$", "", t)
    t = re.sub(r"<think>.*?</think>", "", t, flags=re.S).strip()
    start = t.find("{")
    if start < 0:
        return None, {"valid": False, "reason": "no_object"}
    depth, ins, esc = 0, False, False
    for i in range(start, len(t)):
        c = t[i]
        if ins:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': ins = False
            continue
        if c == '"': ins = True
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(t[start:i + 1]), {"valid": True, "trailing_chars": len(t) - i - 1}
                except Exception as e:
                    return None, {"valid": False, "reason": f"json_error: {e}"[:200]}
    return None, {"valid": False, "reason": "unterminated (likely truncated)"}
