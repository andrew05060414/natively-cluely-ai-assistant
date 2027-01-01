"""Deterministic, model-agnostic metrics. No language-model judging.

Conventions
- CER = (S + I + D) / len(reference) on characters; may exceed 1.0 (never clipped).
  Empty reference: CER = 0 if prediction empty else len(pred) (reported as `cer_empty_ref`).
- Raw metrics compare strings as-is. Normalized metrics apply ONLY reversible, declared
  normalisation: CRLF->LF, strip trailing whitespace per line, drop leading/trailing blank
  lines, NFC unicode. Code punctuation/operators are never normalised.
- Prose normalisation (for statements/paragraphs) additionally collapses whitespace.
"""
from __future__ import annotations
import re, unicodedata
from rapidfuzz.distance import Levenshtein
from rapidfuzz import fuzz

# ---------------------------------------------------------------- text

def norm_code(s: str) -> str:
    s = unicodedata.normalize("NFC", (s or "").replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    "))
    lines = [l.rstrip() for l in s.split("\n")]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def norm_prose(s: str) -> str:
    s = unicodedata.normalize("NFC", s or "")
    s = re.sub(r"-\n(?=[a-z])", "", s)  # controlled dehyphenation of wrapped prose only
    return re.sub(r"\s+", " ", s).strip()


def cer(ref: str, hyp: str) -> float:
    ref, hyp = ref or "", hyp or ""
    if not ref:
        return float(len(hyp))
    return Levenshtein.distance(ref, hyp) / len(ref)


def wer(ref: str, hyp: str) -> float:
    r, h = (ref or "").split(), (hyp or "").split()
    if not r:
        return float(len(h))
    return Levenshtein.distance(r, h) / len(r)


def char_errors(ref: str, hyp: str) -> int:
    return Levenshtein.distance(ref or "", hyp or "")

# ---------------------------------------------------------------- code alignment

GUTTER_RE = re.compile(r"^\s{0,3}\d{1,4}(?:[ \t]|$|(?=[^\d\s]))")  # number + ONE separator; keep code indentation
FENCE_RE = re.compile(r"^```[\w+-]*\s*$")


def strip_fences(s: str) -> str:
    return "\n".join(l for l in (s or "").split("\n") if not FENCE_RE.match(l.strip()))


def strip_gutter(lines: list[str], expected_numbers: list[int] | None = None) -> list[str]:
    """Remove leading line numbers only when most lines carry them (declared normalisation)."""
    nums = [GUTTER_RE.match(l) for l in lines]
    with_num = sum(1 for m in nums if m)
    if not lines or with_num < 0.6 * len([l for l in lines if l.strip()]):
        return lines
    out = []
    for l, m in zip(lines, nums):
        if m:
            rest = l[m.end():]
            out.append(rest)
        else:
            out.append(l)
    # restore relative indentation: gutter width was removed, keep remaining leading spaces
    return out


def best_span(ref_lines: list[str], hyp_lines: list[str]) -> tuple[int, int]:
    """Find contiguous hyp line window [i,j) minimizing edit distance to ref (model-agnostic,
    used to locate a code block inside a full-screen transcription)."""
    n = len(ref_lines)
    if not hyp_lines or n == 0:
        return 0, 0
    ref = "\n".join(l.strip() for l in ref_lines)
    strip = [l.strip() for l in hyp_lines]
    # anchor candidates: lines similar to first / last ref lines
    first, last = ref_lines[0].strip(), ref_lines[-1].strip()
    starts = sorted(range(len(strip)), key=lambda i: -fuzz.ratio(first, strip[i]))[:6]
    best = (10 ** 9, 0, 0)
    for s in starts:
        for L in range(max(1, n - 6), n + 7):
            e = min(len(strip), s + L)
            d = Levenshtein.distance(ref, "\n".join(strip[s:e]))
            if d < best[0]:
                best = (d, s, e)
    # also try sliding exact-length windows (robust when first line misread)
    for s in range(0, max(1, len(strip) - n + 1)):
        e = s + n
        d = Levenshtein.distance(ref, "\n".join(strip[s:e]))
        if d < best[0]:
            best = (d, s, e)
    return best[1], best[2]

# ---------------------------------------------------------------- tokens

CRITICAL_OPS = {"==", "!=", "===", "!==", "<", "<=", ">", ">=", "&&", "||", "!", "++", "--", "+", "-", "*", "/", "%",
                "=", "+=", "-=", "*=", "/=", "%=", "&", "|", "^", "~", "<<", ">>", "->", "=>", "::", "?", ":", "**", "//", ":=", "<>", "^=", "|=", "&="}
DELIMS = set("()[]{};,.")


def tokenize(code: str, lang: str | None):
    """Lexer tokens with coarse types. Uses pygments; whitespace dropped."""
    from pygments import lex
    from pygments.lexers import get_lexer_by_name
    from pygments.token import Token
    from ..dataset.html import LEXER
    try:
        lexer = get_lexer_by_name(LEXER.get(lang or "text", "text"), stripnl=False, ensurenl=False)
    except Exception:
        lexer = get_lexer_by_name("text")
    toks = []
    line = 1
    for tt, val in lex(code, lexer):
        if not val.strip():
            line += val.count("\n")
            continue
        if tt in Token.Comment:
            typ = "comment"
        elif tt in Token.Literal.String:
            typ = "string"
        elif tt in Token.Literal.Number:
            typ = "number"
        elif tt in Token.Operator or (tt in Token.Keyword and val in ("and", "or", "not")):
            typ = "operator"
        elif tt in Token.Punctuation:
            typ = "delimiter" if val.strip() in DELIMS else ("operator" if val.strip() in CRITICAL_OPS else "delimiter")
        elif tt in Token.Keyword:
            typ = "keyword"
        elif tt in Token.Name:
            typ = "identifier"
        else:
            typ = "other"
        # split multi-char punctuation runs like ")){" into single delimiters
        v = val.strip()
        if typ == "delimiter" and len(v) > 1 and all(c in DELIMS for c in v):
            for c in v:
                toks.append((c, typ, line))
        elif typ == "other" and lang in (None, "text", "pseudocode"):
            for w in re.findall(r"\w+|==|!=|<=|>=|<-|->|&&|\|\||\S", v):
                toks.append((w, "number" if w.isdigit() else ("identifier" if re.match(r"\w", w) else ("delimiter" if w in DELIMS else "operator")), line))
        else:
            toks.append((v, typ, line))
        line += val.count("\n")
    return toks


CRITICAL_TYPES = ("operator", "number", "delimiter", "identifier", "string")


def token_metrics(ref_code: str, hyp_code: str, lang: str | None, context_lines: list[str] | None = None) -> dict:
    """Align lexer token sequences; per-type precision/recall/F1 and critical error records."""
    rt, ht = tokenize(ref_code, lang), tokenize(hyp_code, lang)
    rv, hv = [t[0] for t in rt], [t[0] for t in ht]
    ops = Levenshtein.opcodes(rv, hv)
    per = {t: {"ref": 0, "hyp": 0, "match": 0} for t in ("operator", "number", "delimiter", "identifier", "string", "keyword", "comment", "other")}
    for t in rt:
        per[t[1]]["ref"] += 1
    for t in ht:
        per[t[1]]["hyp"] += 1
    errors = []
    for op in ops:
        if op.tag == "equal":
            for k in range(op.src_end - op.src_start):
                per[rt[op.src_start + k][1]]["match"] += 1
        else:
            r_seg = rt[op.src_start:op.src_end]
            h_seg = ht[op.dest_start:op.dest_end]
            for k in range(max(len(r_seg), len(h_seg))):
                r = r_seg[k] if k < len(r_seg) else None
                h = h_seg[k] if k < len(h_seg) else None
                typ = (r or h)[1]
                if typ in CRITICAL_TYPES:
                    errors.append({"op": op.tag if (r and h) else ("delete" if r else "insert"), "ref": r[0] if r else None, "hyp": h[0] if h else None,
                                   "type": typ, "line": r[2] if r else (h[2] if h else None)})
    out = {"n_ref_tokens": len(rt), "n_hyp_tokens": len(ht), "token_edit_rate": (Levenshtein.distance(rv, hv) / len(rv)) if rv else float(len(hv))}
    crit_ref = sum(per[t]["ref"] for t in CRITICAL_TYPES)
    crit_hyp = sum(per[t]["hyp"] for t in CRITICAL_TYPES)
    crit_match = sum(per[t]["match"] for t in CRITICAL_TYPES)
    for t, d in per.items():
        p = d["match"] / d["hyp"] if d["hyp"] else (1.0 if d["ref"] == 0 else 0.0)
        r = d["match"] / d["ref"] if d["ref"] else (1.0 if d["hyp"] == 0 else 0.0)
        d.update(precision=p, recall=r, f1=(2 * p * r / (p + r)) if p + r else 0.0)
    out["per_type"] = per
    out["critical"] = {"ref": crit_ref, "hyp": crit_hyp, "match": crit_match,
                       "precision": crit_match / crit_hyp if crit_hyp else (1.0 if crit_ref == 0 else 0.0),
                       "recall": crit_match / crit_ref if crit_ref else (1.0 if crit_hyp == 0 else 0.0),
                       "error_rate": len(errors) / crit_ref if crit_ref else float(len(errors))}
    out["critical_errors"] = errors[:60]
    return out


def indent_of(l: str) -> int:
    return len(l) - len(l.lstrip(" "))


def code_block_metrics(ref_lines: list[dict], hyp_text: str, lang: str | None, *, search: bool) -> dict:
    """Score one GT code block.
    ref_lines: [{text, state}] state full|partial. Partial (clipped) lines are excluded from strict
    metrics (scored separately) — models are not required to invent clipped content.
    search=True: locate the block inside a longer transcription with best_span (model-agnostic).
    """
    hyp_text = strip_fences(hyp_text or "")
    hyp_lines_raw = hyp_text.replace("\r\n", "\n").split("\n")
    ref_all = [l["text"] for l in ref_lines]
    if search:
        i, j = best_span(ref_all, strip_gutter(hyp_lines_raw))
        hyp_lines = hyp_lines_raw[i:j]
    else:
        hyp_lines = hyp_lines_raw
    variants = {}
    for vname, hl in (("raw", hyp_lines), ("gutter_stripped", strip_gutter(hyp_lines))):
        hyp_block = "\n".join(hl)
        ref_block = "\n".join(ref_all)
        full_mask = [l["state"] == "full" for l in ref_lines]
        # line alignment
        rn = [l.strip() for l in ref_all]
        hn = [l.strip() for l in hl]
        ops = Levenshtein.opcodes(rn, hn)
        pairs = []
        for op in ops:
            if op.tag in ("equal", "replace"):
                for k in range(min(op.src_end - op.src_start, op.dest_end - op.dest_start)):
                    pairs.append((op.src_start + k, op.dest_start + k))
        matched = dict(pairs)
        strict_ref_idx = [k for k, f in enumerate(full_mask) if f]
        line_exact = sum(1 for k in strict_ref_idx if k in matched and hl[matched[k]].strip() == ref_all[k].strip())
        nonblank = [k for k in strict_ref_idx if ref_all[k].strip()]
        line_exact_nb = sum(1 for k in nonblank if k in matched and hl[matched[k]].strip() == ref_all[k].strip())
        # indentation fidelity: among content-exact matched lines, fraction whose (hyp - ref) indent
        # offset equals the modal offset (absolute offset is layout, relative nesting is code)
        deltas = [indent_of(hl[matched[k]]) - indent_of(ref_all[k]) for k in nonblank
                  if k in matched and hl[matched[k]].strip() == ref_all[k].strip()]
        ind_n = len(deltas)
        ind_ok = max((deltas.count(d) for d in set(deltas)), default=0)
        # strict text = full lines only; drop hyp lines aligned to partial ref lines
        partial_hyp = {matched[k] for k, f in enumerate(full_mask) if not f and k in matched}
        strict_ref = "\n".join(ref_all[k] for k in strict_ref_idx)
        strict_hyp = "\n".join(l for d, l in enumerate(hl) if d not in partial_hyp)
        n_ref, n_hyp = norm_code(strict_ref), norm_code(strict_hyp)
        # dedent both for normalized comparison (absolute offset is layout, not code)
        def dedent(s):
            ls = s.split("\n"); m = min((indent_of(l) for l in ls if l.strip()), default=0)
            return "\n".join(l[m:] if len(l) >= m else l.lstrip() for l in ls)
        n_ref_d, n_hyp_d = dedent(n_ref), dedent(n_hyp)
        tm = token_metrics(strict_ref, strict_hyp, lang)
        variants[vname] = {
            "cer_raw": cer(strict_ref, strict_hyp), "cer_norm": cer(n_ref_d, n_hyp_d),
            "wer_norm": wer(n_ref_d, n_hyp_d),
            "exact_match_raw": strict_ref == strict_hyp, "exact_match_norm": n_ref_d == n_hyp_d,
            "exact_match_nows": re.sub(r"\s+", "", strict_ref) == re.sub(r"\s+", "", strict_hyp),
            "line_exact_rate": line_exact / len(strict_ref_idx) if strict_ref_idx else None,
            "line_exact_rate_nonblank": line_exact_nb / len(nonblank) if nonblank else None,
            "indent_fidelity": ind_ok / ind_n if ind_n else None,
            "n_ref_lines": len(strict_ref_idx), "n_hyp_lines": len(hl),
            "tokens": tm,
            "ref_chars": len(n_ref_d),
            "char_errors_norm": char_errors(n_ref_d, n_hyp_d),
        }
        # clipped-line handling: did the model invent hidden content?
        clip = []
        for k, l in enumerate(ref_lines):
            if l["state"] == "partial":
                h = hl[matched[k]].strip() if k in matched else None
                vis = (l.get("visible_text") or "").strip()
                clip.append({"ln": l.get("ln"), "visible": vis, "full": l["text"].strip(), "hyp": h,
                             "invented_beyond_visible": bool(h and len(h) > len(vis) + 2 and h != vis)})
        variants[vname]["clipped_lines"] = clip
    best = min(variants, key=lambda v: variants[v]["cer_norm"])
    return {"variants": variants, "primary": variants["gutter_stripped"], "best_variant": best, "hyp_span_lines": len(hyp_lines)}

# ---------------------------------------------------------------- fields

def norm_field(s) -> str:
    if s is None:
        return ""
    s = str(s)
    s = unicodedata.normalize("NFKC", s).replace("−", "-")
    return re.sub(r"\s+", "", s).lower()


def field_match(ref, hyp) -> dict:
    """Exact match after whitespace/case/unicode-minus normalisation; null handling explicit."""
    r_null, h_null = ref in (None, "", []), hyp in (None, "", [], "null", "unknown")
    if r_null and h_null:
        return {"status": "true_null", "exact": True}
    if r_null and not h_null:
        return {"status": "invented", "exact": False}
    if h_null:
        return {"status": "missed", "exact": False}
    ok = norm_field(ref) == norm_field(hyp)
    return {"status": "match" if ok else "wrong", "exact": ok, "cer": cer(norm_field(ref), norm_field(hyp))}

# ---------------------------------------------------------------- regions

def iou(a, b) -> float:
    if not a or not b:
        return 0.0
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def region_prf(ref_boxes: list, hyp_boxes: list, thr: float) -> dict:
    ref_boxes = [b for b in ref_boxes if b]; hyp_boxes = [b for b in hyp_boxes if b]
    used, tp = set(), 0
    for r in ref_boxes:
        best, bj = 0, None
        for j, h in enumerate(hyp_boxes):
            if j in used:
                continue
            v = iou(r, h)
            if v > best:
                best, bj = v, j
        if bj is not None and best >= thr:
            used.add(bj); tp += 1
    p = tp / len(hyp_boxes) if hyp_boxes else (1.0 if not ref_boxes else 0.0)
    r = tp / len(ref_boxes) if ref_boxes else (1.0 if not hyp_boxes else 0.0)
    return {"precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0, "tp": tp, "n_ref": len(ref_boxes), "n_hyp": len(hyp_boxes)}

# ---------------------------------------------------------------- graphs & tables

def _lab(s):
    return re.sub(r"[^a-z0-9?<>=^]+", "", unicodedata.normalize("NFKC", str(s or "")).lower())


def graph_metrics(ref: dict, hyp: dict | None) -> dict:
    hyp = hyp or {}
    rn = {_lab(n["label"] if isinstance(n, dict) else n) for n in ref.get("nodes", [])}
    hn = set()
    for n in hyp.get("nodes", []) or []:
        hn.add(_lab(n.get("label") if isinstance(n, dict) else n))
    def edges(g):
        out = set()
        for e in g.get("edges", []) or []:
            if isinstance(e, dict):
                a, b = e.get("from") or e.get("source"), e.get("to") or e.get("target")
            elif isinstance(e, (list, tuple)) and len(e) >= 2:
                a, b = e[0], e[1]
            else:
                continue
            out.add((_lab(a), _lab(b)))
        return out
    re_, he = edges(ref), edges(hyp)
    def prf(r, h):
        tp = len(r & h); p = tp / len(h) if h else (1.0 if not r else 0.0); rc = tp / len(r) if r else (1.0 if not h else 0.0)
        return {"precision": p, "recall": rc, "f1": 2 * p * rc / (p + rc) if p + rc else 0.0, "tp": tp, "n_ref": len(r), "n_hyp": len(h)}
    und = lambda s: {tuple(sorted(e)) for e in s}
    reversed_edges = [list(e) for e in he if (e[1], e[0]) in re_ and e not in re_]
    return {"nodes": prf(rn, hn), "edges_directed": prf(re_, he), "edges_undirected": prf(und(re_), und(he)),
            "reversed_edges": reversed_edges, "n_reversed": len(reversed_edges),
            "ged_approx": len(rn ^ hn) + len(re_ ^ he)}


def table_metrics(ref_cells: list[list[str]], hyp_cells) -> dict:
    ref = [[norm_field(c) for c in row] for row in ref_cells]
    hyp = []
    if isinstance(hyp_cells, list):
        for row in hyp_cells:
            if isinstance(row, list):
                hyp.append([norm_field(c) for c in row])
            elif isinstance(row, dict):
                hyp.append([norm_field(v) for v in row.values()])
    from collections import Counter
    rc = Counter(c for row in ref for c in row if c); hc = Counter(c for row in hyp for c in row if c)
    tp = sum((rc & hc).values())
    p = tp / sum(hc.values()) if hc else 0.0; r = tp / sum(rc.values()) if rc else 0.0
    nums_ref = Counter(c for row in ref for c in row if re.search(r"\d", c))
    nums_hyp = Counter(c for row in hyp for c in row if re.search(r"\d", c))
    ntp = sum((nums_ref & nums_hyp).values())
    shape = (len(ref) == len(hyp)) and all(len(a) == len(b) for a, b in zip(ref, hyp))
    return {"cell_precision": p, "cell_recall": r, "cell_f1": 2 * p * r / (p + r) if p + r else 0.0,
            "numeric_recall": ntp / sum(nums_ref.values()) if nums_ref else None, "shape_match": shape}

# ---------------------------------------------------------------- answers

def answer_match(ref: str, hyp: str, kind: str, keyfacts=None) -> bool:
    if hyp is None:
        return False
    h = str(hyp).strip()
    r = str(ref).strip()
    if kind == "yesno":
        m = re.match(r"\W*(yes|no)\b", h.lower())
        return bool(m) and m.group(1) == r.lower()
    if kind == "number":
        nums = re.findall(r"-?\d+(?:\.\d+)?", h.replace(",", ""))
        return bool(nums) and float(nums[0]) == float(r.replace(",", ""))
    if kind == "set":
        rs = {_lab(x) for x in re.split(r",|;|\band\b", r) if x.strip()}
        hs = {_lab(x) for x in re.split(r",|;|\n|\band\b", h) if x.strip()}
        return rs == hs or (rs <= hs and len(hs) == len(rs))
    if kind == "keyfacts":
        facts = keyfacts or re.findall(r"[\w./:\[\]'-]+", r)
        hn = norm_field(h)
        return all(norm_field(f) in hn for f in facts)
    if kind == "diag":
        mnum = re.search(r"line (\d+)", r)
        msg = r.split(":", 1)[1].strip() if ":" in r else r
        return bool(mnum) and mnum.group(1) in re.findall(r"\d+", h) and norm_field(msg)[:30] in norm_field(h)
    if kind == "choice":
        return norm_field(r) in norm_field(h) or norm_field(h) == norm_field(r)
    if kind in ("code_line", "exact", "math"):
        hh = h.strip().strip("`").strip()
        if hh.startswith('"') and hh.endswith('"') and not r.startswith('"'):
            hh = hh[1:-1]
        return norm_field(r) == norm_field(hh) or (kind != "code_line" and norm_field(r) == norm_field(hh.rstrip(".")))
    if kind == "prose":
        return norm_prose(r).lower().rstrip(".") == norm_prose(h).lower().strip('"').rstrip(".")
    return norm_field(r) == norm_field(h)
