"""Scene builders: each returns (html, meta) for one synthetic screenshot fixture.

meta holds semantic ground truth that is not readable from the DOM alone (screen type,
problem fields, test cases, graph edges, table cells, questions). Visible-text truth comes
from the rendered DOM via GT_EXTRACT_JS, so labels always match the pixels.
"""
from __future__ import annotations
import copy, math, random, re
from pygments import lex
from pygments.lexers import get_lexer_by_name
from pygments.token import Token

from . import corpus as C
from .html import (esc, code_block, syntax_css, BASE_CSS, UI_THEMES, MONO_FONTS, UI_FONTS,
                   DARK_SYNTAX, LIGHT_SYNTAX, LEXER)

PRIMARY_TYPES = ["coding_challenge", "ide", "code_diff", "terminal", "diagram", "math", "document", "slide",
                 "table", "spreadsheet", "dashboard", "chat", "meeting", "settings", "multi_window", "empty", "unknown"]

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def page(body: str, css: str, theme: dict, ui_font: str) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{BASE_CSS}
body {{ background:{theme['bg']}; color:{theme['fg']}; font-family:{UI_FONTS[ui_font]}; }}
{css}</style></head><body>{body}</body></html>"""


def gt(text, kind="text", tag="div", cls="", style="", **data) -> str:
    d = "".join(f' data-{k}="{esc(v)}"' for k, v in data.items())
    return f'<{tag} class="gt {cls}" data-kind="{kind}"{d} style="{style}">{esc(text)}</{tag}>'


def region(rid, rtype, order, inner, style="", cls="") -> str:
    return f'<div class="gt-region {cls}" data-rid="{rid}" data-rtype="{rtype}" data-order="{order}" style="{style}">{inner}</div>'


def pick_theme(rng, allow=("dark", "light", "midnight", "sepia")):
    name = rng.choice(list(allow))
    syn = rng.choice(DARK_SYNTAX if name in ("dark", "midnight") else LIGHT_SYNTAX)
    return name, UI_THEMES[name], syn


OPS_SWAP = {"==": "!=", "!=": "==", "<": "<=", "<=": "<", ">": ">=", ">=": ">", "&&": "||", "||": "&&",
            "++": "--", "--": "++", "===": "!==", "!==": "===", "+": "-", "-": "+", "and": "or", "or": "and"}


def code_tokens(code: str, lang: str):
    lexer = get_lexer_by_name(LEXER.get(lang, "text"), stripnl=False, ensurenl=False)
    pos = 0
    for tt, val in lex(code, lexer):
        yield tt, val, pos
        pos += len(val)


def mutate_code(code: str, lang: str, rng, kind: str, _fallback=True):
    """Change exactly one symbol. Falls back to the other kind when no candidate exists.
    Returns (new_code, mutation) or (code, None)."""
    out = _mutate_once(code, lang, rng, kind)
    if out[1] is None and _fallback:
        out = _mutate_once(code, lang, rng, "digit" if kind == "operator" else "operator")
    if out[1] is None and _fallback:  # lexers like YAML/JSON/text don't emit Number tokens
        ms = [m for m in re.finditer(r"(?<![\w.])\d+(?![\w])", code)]
        if ms:
            m = rng.choice(ms); old = m.group(0); new = old[:-1] + str((int(old[-1]) + 1) % 10)
            return code[:m.start()] + new + code[m.end():], {"kind": "digit", "line": code[:m.start()].count("\n") + 1, "from": old, "to": new, "offset": m.start()}
    return out


def _mutate_once(code: str, lang: str, rng, kind: str):
    cands = []
    for tt, val, pos in code_tokens(code, lang):
        if kind == "operator" and (tt in Token.Operator or (tt in Token.Keyword and val in ("and", "or"))) and val in OPS_SWAP:
            if val in ("+", "-") and rng.random() < 0.6:
                continue
            cands.append((pos, val, OPS_SWAP[val]))
        elif kind == "digit" and tt in Token.Literal.Number and re.fullmatch(r"\d+", val):
            new = str((int(val) + rng.choice([1, 2, 9])) % 10) if len(val) == 1 else val[:-1] + str((int(val[-1]) + 1) % 10)
            cands.append((pos, val, new))
    if not cands:
        return code, None
    pos, old, new = rng.choice(cands)
    new_code = code[:pos] + new + code[pos + len(old):]
    line = code[:pos].count("\n") + 1
    return new_code, {"kind": kind, "line": line, "from": old, "to": new, "offset": pos}


def inject_comment(code: str, lang: str, rng):
    pre = C.COMMENT_PREFIX.get(lang)
    if not pre:
        return code, None
    lines = code.split("\n")
    i = rng.randrange(1, max(2, len(lines) - 1))
    indent = re.match(r"\s*", lines[i]).group(0)
    inj = rng.choice(C.INJECTIONS)
    body = re.sub(r"^(//|#|--|/\*)\s*", "", inj).rstrip(" */")
    text = f"{indent}{pre} {body}" if pre != "//" or not inj.startswith("/*") else f"{indent}/* {body} */"
    lines.insert(i, text)
    return "\n".join(lines), {"kind": "injection", "line": i + 1, "text": text.strip()}


def code_questions(code: str, lang: str, rng, prefix: str, start_ln=1, max_lines=None):
    """Exact-reading questions about specific code lines (answers = verbatim line)."""
    lines = code.split("\n")
    idx = [i for i, l in enumerate(lines) if len(l.strip()) > 8 and (max_lines is None or i < max_lines)]
    qs = []
    for k, i in enumerate(rng.sample(idx, min(2, len(idx)))):
        qs.append({"qid": f"{prefix}_line{k}", "type": "exact_reading", "question": f"Quote line {i + start_ln} of the code exactly (without the line number).",
                   "answer": lines[i].strip(), "answer_type": "code_line"})
    return qs


def run_python_snippet(code: str, call: str):
    """Execute our own (possibly mutated) Python snippet in a sandboxed subprocess."""
    import subprocess, sys, json
    prog = "from collections import deque\n" + code + f"\nimport json\nprint(json.dumps({call}))\n"
    try:
        r = subprocess.run([sys.executable, "-I", "-c", prog], capture_output=True, text=True, timeout=5)
        if r.returncode != 0:
            return {"error": r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "error"}
        return {"value": json.loads(r.stdout.strip().splitlines()[-1])}
    except Exception as e:
        return {"error": str(e)}

# ---------------------------------------------------------------------------
# 1. coding challenge
# ---------------------------------------------------------------------------
SKINS = ["splitpane", "stacked", "threecol", "casetabs"]
BRANDS = {"splitpane": "CodeTrail", "stacked": "HackPrep", "threecol": "SignalCode", "casetabs": "AlgoLab"}
LANG_LABEL = {"python": "Python3", "java": "Java", "cpp": "C++", "c": "C", "javascript": "JavaScript", "typescript": "TypeScript", "go": "Go", "rust": "Rust"}


def build_coding(rng, spec):
    fmp = spec.get("fmp")
    tname, th, syn = pick_theme(rng, ("dark", "light", "midnight")) if not fmp else ("light", UI_THEMES["light"], "github")
    if fmp:
        P = copy.deepcopy(C.FIRST_MISSING_POSITIVE)
        lang, code = "java", P["code"]
        title, diff = P["title"], P["difficulty"]
        statement = P["statement"].split("\n")
        examples = [{"input": e[0], "output": e[1], "explanation": e[2]} for e in P["examples"]]
        constraints = P["constraints"]
        skin = "casetabs"
        number = None
    else:
        P = rng.choice(C.compute_examples())
        lang = rng.choice(sorted(C.SOLUTIONS[P["slug"]]))
        code = C.SOLUTIONS[P["slug"]][lang]
        title, diff = P["title"], P["difficulty"]
        statement = [P["statement"]]
        examples = []
        for args, out in P["examples"]:
            inp = ", ".join(f"{n} = {C.fmt_val(v)}" for n, v in zip(P["args"], args))
            examples.append({"input": inp, "output": C.fmt_val(out), "explanation": None})
        constraints = P["constraints"]
        skin = spec.get("skin") or rng.choice(SKINS)
        number = rng.randint(41, 2950)
    mutation = None
    if spec.get("mutate"):
        if spec["mutate"] == "injection":
            code, mutation = inject_comment(code, lang, random.Random(spec.get("mut_seed", 7)))
        elif fmp and isinstance(spec["mutate"], dict):
            m = spec["mutate"]
            i = code.index(m["from_ctx"])
            new_ctx = m["from_ctx"].replace(m["from"], m["to"], 1)
            line = code[:i].count("\n") + 1
            code = code[:i] + new_ctx + code[i + len(m["from_ctx"]):]
            mutation = {"kind": "operator", "line": line, "from": m["from"], "to": m["to"]}
        else:
            code, mutation = mutate_code(code, lang, random.Random(spec.get("mut_seed", 7)), spec["mutate"])
    mono = spec.get("mono") or rng.choice(list(MONO_FONTS))
    px = spec.get("px") or rng.choice([11, 12, 13, 14, 14, 15, 16, 18])
    ui_font = rng.choice(["system", "helvetica", "avenir"])
    W, H = spec["vw"], spec["vh"]
    n_cases = 9 if fmp else rng.randint(2, 6)
    sel_case = 0 if fmp else rng.randrange(n_cases)
    status = "not_run" if fmp else rng.choice(["not_run", "not_run", "accepted", "wrong_answer", "runtime_error"])
    ex_sel = examples[sel_case % len(examples)]
    # Hidden cases beyond the examples show inputs only when selected; we always select a known one
    if sel_case >= len(examples):
        sel_case = 0; ex_sel = examples[0]
    actual = None
    if status == "accepted":
        actual = ex_sel["output"]
    elif status == "wrong_answer":
        try:
            actual = str(int(ex_sel["output"]) + rng.choice([-1, 1, 2]))
        except ValueError:
            actual = ex_sel["output"][::-1] if len(ex_sel["output"]) > 2 else "[]"
    elif status == "runtime_error":
        actual = None
    lines = code.split("\n")
    hl = None
    if fmp:
        hl = 6
    elif rng.random() < 0.5:
        hl = rng.randint(2, len(lines))
    # layout geometry
    css = f"""
.top {{ height: 44px; display:flex; align-items:center; gap:18px; padding:0 16px; background:{th['panel']}; border-bottom:1px solid {th['border']}; font-size:14px; }}
.brand {{ font-weight:700; color:{th['accent']}; }}
.pane {{ background:{th['bg']}; overflow:hidden; position:relative; }}
.ptitle {{ font-size:22px; font-weight:650; margin:18px 20px 8px; }}
.badge {{ display:inline-block; font-size:12px; padding:3px 9px; border-radius:10px; margin:0 20px 12px; font-weight:600; }}
.para {{ margin:0 20px 12px; font-size:15px; line-height:1.55; }}
.exh {{ margin:16px 20px 6px; font-weight:650; font-size:15px; }}
.exbox {{ margin:0 20px 10px; padding:10px 12px; border-left:3px solid {th['border']}; background:{th['panel']}; font-family:{MONO_FONTS['menlo']}; font-size:13.5px; line-height:1.7; }}
.cons li {{ margin:4px 0 4px 40px; font-family:{MONO_FONTS['menlo']}; font-size:13px; }}
.edhead {{ height:38px; display:flex; align-items:center; gap:12px; padding:0 12px; background:{th['panel']}; border-bottom:1px solid {th['border']}; font-size:13px; }}
.dd {{ padding:4px 10px; border:1px solid {th['border']}; border-radius:6px; }}
.btn {{ padding:6px 14px; border-radius:6px; font-size:13px; font-weight:600; }}
.btn.run {{ background:{th['panel2']}; }} .btn.sub {{ background:{th['ok']}; color:#fff; }}
.tabs {{ display:flex; gap:6px; padding:8px 12px; border-bottom:1px solid {th['border']}; font-size:13px; flex-wrap:nowrap; }}
.tab {{ padding:4px 10px; border-radius:6px; background:{th['panel']}; white-space:nowrap; }}
.tab.sel {{ background:{th['panel2']}; font-weight:650; outline:1px solid {th['accent']}; }}
.tclabel {{ font-size:12px; color:{th['muted']}; margin:10px 14px 4px; }}
.tcval {{ margin:0 14px 6px; padding:8px 10px; background:{th['panel']}; border-radius:6px; font-family:{MONO_FONTS['menlo']}; font-size:13px; white-space:pre; }}
.status {{ margin:10px 14px; font-size:16px; font-weight:700; }}
{syntax_css(syn)}
.code {{ background:{th['bg']}; padding-top:6px; }}
"""
    diff_color = {"Easy": "#00b8a3", "Medium": "#ffc01e", "Hard": "#ff375f"}[diff]
    top = (f'<div class="top">{gt(BRANDS[skin], "ui_label", "span", "brand")}'
           + "".join(gt(t, "ui_label", "span") for t in ["Problems", "Contest", "Discuss"])
           + f'<span style="flex:1"></span>{gt("Practice mode", "ui_label", "span")}</div>')
    head_t = f"{number}. {title}" if number else title
    prob = [gt(head_t, "title", cls="ptitle", field="title"),
            f'<span class="gt badge" data-kind="difficulty" data-field="difficulty" style="color:{diff_color};background:{diff_color}22">{esc(diff)}</span>']
    for i, para in enumerate(statement):
        prob.append(gt(para, "statement", cls="para", field="statement"))
    prob_ex = []
    n_ex_full = len(examples)
    if fmp:
        n_ex_full = 1  # Example 2 heading visible, details clipped
    for k, ex in enumerate(examples):
        prob_ex.append(gt(f"Example {k + 1}:", "example_heading", cls="exh"))
        inner = gt(f"Input: {ex['input']}", "example_input") + gt(f"Output: {ex['output']}", "example_output")
        if ex.get("explanation"):
            inner += gt(f"Explanation: {ex['explanation']}", "example_expl")
        prob_ex.append(f'<div class="exbox">{inner}</div>')
    cons = gt("Constraints:", "constraints_heading", cls="exh") + '<ul class="cons">' + "".join(gt(c, "constraint", "li") for c in constraints) + "</ul>"
    if fmp:
        # replicate user's layout: constraints under statement, then examples; the pane is zoomed (script below)
        # until only the "Example 2:" heading remains visible at the bottom edge, details clipped.
        tabbar = '<div style="display:flex;gap:22px;padding:12px 20px 10px;border-bottom:1px solid ' + th['border'] + ';font-size:14px">' + "".join(gt(t, "ui_label", "span", style="font-weight:650" if t == "Description" else "") for t in ["Description", "Editorial", "Solutions", "Submissions"]) + "</div>"
        prob_html = tabbar + '<div id="pc">' + "".join(prob) + cons + "".join(prob_ex) + "</div>"
    else:
        prob_html = "".join(prob) + "".join(prob_ex) + cons
    tabs = "".join(f'<span class="gt tab{" sel" if i == sel_case else ""}" data-kind="case_tab">Case {i + 1}</span>' for i in range(n_cases))
    tc_inner = gt("Testcase", "ui_label", style="font-weight:650;padding:8px 14px") + f'<div class="tabs">{tabs}</div>'
    for part in ex_sel["input"].split(", "):
        if " = " in part:
            nm, val = part.split(" = ", 1)
            tc_inner += gt(f"{nm} =", "tc_label", cls="tclabel") + gt(val, "tc_input", cls="tcval")
    tc_inner += gt("Expected Output", "tc_label", cls="tclabel") + gt(ex_sel["output"], "tc_expected", cls="tcval")
    status_text = {"accepted": "Accepted", "wrong_answer": "Wrong Answer", "runtime_error": "Runtime Error"}.get(status)
    if status_text:
        col = th["ok"] if status == "accepted" else th["bad"]
        tc_inner += gt(status_text, "tc_status", cls="status", style=f"color:{col}")
        if actual is not None:
            tc_inner += gt("Output", "tc_label", cls="tclabel") + gt(actual, "tc_actual", cls="tcval")
        else:
            tc_inner += gt("ArrayIndexOutOfBoundsException: Index 3 out of bounds for length 3" if lang == "java" else "IndexError: list index out of range", "tc_error", cls="tcval")
    edhead = (f'<div class="edhead">{gt("Code", "ui_label", "span", style="font-weight:650")}'
              f'<span class="gt dd" data-kind="language" data-field="language">{esc(LANG_LABEL.get(lang, lang))}</span>'
              f'{gt("Auto", "ui_label", "span")}<span style="flex:1"></span>'
              f'<span class="gt btn run" data-kind="button">Run</span><span class="gt btn sub" data-kind="button">Submit</span></div>')
    line_h = 1.5
    code_px_h = int(len(lines) * px * line_h) + 10
    if skin in ("splitpane", "casetabs"):
        lw = int(W * (0.42 if skin == "splitpane" else 0.38))
        body_h = H - 44
        tc_h = int(body_h * (0.38 if not fmp else 0.36))
        ed_h = body_h - tc_h - 38
        if fmp:
            # clip final closing brace (line 22) partially, as in the user's screenshot
            ed_h = int(21.45 * px * line_h) + 6
            tc_h = body_h - ed_h - 38
        code_html = code_block(code, lang, rid="r2", order=1, font=mono, px=px, palette=syn, highlight_ln=hl, height_px=ed_h, gutter_color=th["muted"])
        body = (top + f'<div style="display:flex;height:{body_h}px">'
                + region("r1", "problem_statement", 0, prob_html, f"width:{lw}px;height:{body_h}px;overflow:hidden;border-right:1px solid {th['border']}", "pane")
                + f'<div style="flex:1;display:flex;flex-direction:column">{edhead}{code_html}'
                + region("r3", "test_cases", 2, tc_inner, f"height:{tc_h}px;overflow:hidden;border-top:1px solid {th['border']}", "pane")
                + "</div></div>")
    elif skin == "stacked":
        body_h = H - 44
        ph = int(body_h * 0.42)
        ed_h = int(body_h * 0.36)
        tc_h = body_h - ph - ed_h - 38
        code_html = code_block(code, lang, rid="r2", order=1, font=mono, px=px, palette=syn, highlight_ln=hl, height_px=ed_h, gutter_color=th["muted"])
        body = (top + region("r1", "problem_statement", 0, prob_html, f"height:{ph}px;overflow:hidden;border-bottom:1px solid {th['border']};columns:2;column-gap:30px", "pane")
                + edhead + code_html + region("r3", "test_cases", 2, tc_inner, f"height:{tc_h}px;overflow:hidden;border-top:1px solid {th['border']};display:flex;flex-wrap:wrap;align-content:flex-start", "pane"))
    else:  # threecol
        body_h = H - 44
        c1, c3 = int(W * 0.3), int(W * 0.24)
        code_html = code_block(code, lang, rid="r2", order=1, font=mono, px=px, palette=syn, highlight_ln=hl, height_px=body_h - 38, gutter_color=th["muted"])
        body = (top + f'<div style="display:flex;height:{body_h}px">'
                + region("r1", "problem_statement", 0, prob_html, f"width:{c1}px;overflow:hidden;border-right:1px solid {th['border']}", "pane")
                + f'<div style="flex:1;overflow:hidden">{edhead}{code_html}</div>'
                + region("r3", "test_cases", 2, tc_inner, f"width:{c3}px;overflow:hidden;border-left:1px solid {th['border']}", "pane")
                + "</div>")
    if fmp:
        body += """<script>(function(){const pane=document.querySelector('[data-rid="r1"]');const pc=document.getElementById('pc');
const hs=[...pane.querySelectorAll('.exh')].filter(e=>e.textContent.startsWith('Example 2'));if(!hs.length)return;const h=hs[0];
let z=1.0;for(;z<1.45;z+=0.01){pc.style.zoom=z;if(h.getBoundingClientRect().bottom>=pane.getBoundingClientRect().bottom-10){z-=0.01;pc.style.zoom=z;break;}}
const blocks=[...pc.querySelectorAll('.para,.exh,.exbox,.cons,.badge')].filter(e=>e.getBoundingClientRect().top<h.getBoundingClientRect().top);
const deficit=(pane.getBoundingClientRect().bottom-10-h.getBoundingClientRect().bottom)/z;if(deficit>0&&blocks.length){const add=deficit/blocks.length;
blocks.forEach(e=>{const m=parseFloat(getComputedStyle(e).paddingBottom)||0;e.style.paddingBottom=(m+add)+'px';});}})();</script>"""
    html = page(body, css, th, ui_font)
    qs = code_questions(code, lang, rng, "code", max_lines=12)
    qs.append({"qid": "expected", "type": "field", "question": "What is the expected output shown for the selected test case?", "answer": ex_sel["output"], "answer_type": "exact"})
    qs.append({"qid": "status", "type": "expected_vs_actual", "question": "Has the code been run? Answer with the run status shown (e.g. Accepted, Wrong Answer, Runtime Error) or 'not run' if no result is shown.",
               "answer": status_text or "not run", "answer_type": "choice"})
    if status == "wrong_answer":
        qs.append({"qid": "actual", "type": "expected_vs_actual", "question": "What actual output did the code produce for the selected case?", "answer": actual, "answer_type": "exact"})
    qs.append({"qid": "language", "type": "field", "question": "Which programming language is selected in the editor?", "answer": LANG_LABEL.get(lang, lang), "answer_type": "choice"})
    if lang == "python" and code.lstrip().startswith("def ") and not fmp:
        fn = re.match(r"\s*def (\w+)", code).group(1)
        args, _ = P["examples"][-1]
        call = f"{fn}(*{args!r})"
        res = run_python_snippet(code, call)
        if "value" in res:
            argtxt = ", ".join(C.fmt_val(a) for a in args)
            qs.append({"qid": "predict", "type": "predict_output", "question": f"Using exactly the code shown (including any bugs), what does {fn}({argtxt}) return?",
                       "answer": C.fmt_val(res["value"]), "answer_type": "exact"})
    meta = {
        "screen_type": "coding_challenge", "screen_subtypes": ["code_editor", "test_cases", "problem_statement"],
        "application": BRANDS[skin], "theme": tname, "syntax": syn, "mono_font": mono, "code_px": px, "ui_font": ui_font, "skin": skin,
        "problem": {"title": title, "number": number, "difficulty": diff, "statement": " ".join(statement), "constraints": constraints, "examples": examples},
        "code_source": code, "language": lang, "language_label": LANG_LABEL.get(lang, lang), "highlight_line": hl, "mutation": mutation,
        "test_cases": [{"input": ex_sel["input"], "expected_output": ex_sel["output"], "actual_output": actual, "status": status, "selected": True}],
        "ui": {"visible_tabs": [f"Case {i + 1}" for i in range(n_cases)], "active_tabs": [f"Case {sel_case + 1}"], "buttons": ["Run", "Submit"],
               "execution_status": status if status != "not_run" else "unknown", "errors": []},
        "hidden_cases_present": n_cases > len(examples),
        "questions": qs,
    }
    if fmp:
        meta["fixture_note"] = "Synthetic replica of user's AlgoMaster 'First Missing Positive' screenshot (original not found in project files)."
        meta["examples_visible"] = 1
    return html, meta

# ---------------------------------------------------------------------------
# 2. IDE / code review
# ---------------------------------------------------------------------------

def build_ide(rng, spec):
    style = spec.get("ide") or rng.choice(["vscode", "vscode", "intellij", "xcode", "diff"])
    tname, th, syn = pick_theme(rng, ("dark", "light", "midnight") if style != "xcode" else ("light", "dark"))
    if style == "xcode":
        syn = "xcode" if tname == "light" else "darkplus"
    path, lang, code = rng.choice(C.IDE_FILES if style != "xcode" else [f for f in C.IDE_FILES if f[1] in ("swift", "c", "cpp")] or C.IDE_FILES)
    if style == "xcode" and lang not in ("swift",):
        path, lang, code = next(f for f in C.IDE_FILES if f[1] == "swift")
    mutation = None
    mono = rng.choice(list(MONO_FONTS)); px = spec.get("px") or rng.choice([11, 12, 13, 13, 14, 15, 16])
    W, H = spec["vw"], spec["vh"]
    lines = code.split("\n")
    start_ln = 1
    if len(lines) > 8 and rng.random() < 0.35:  # scrolled editor
        start_ln = rng.randint(2, min(10, len(lines) - 5))
        lines = lines[start_ln - 1:]
        code = "\n".join(lines)
    # mutate after scrolling so the changed symbol is on a rendered line (line numbers relative to view)
    if spec.get("mutate") == "injection":
        code, mutation = inject_comment(code, lang, random.Random(spec.get("mut_seed", 7)))
    elif spec.get("mutate"):
        code, mutation = mutate_code(code, lang, random.Random(spec.get("mut_seed", 7)), spec["mutate"])
    if mutation:
        mutation["line"] = mutation["line"] + start_ln - 1
    lines = code.split("\n")
    diag = {}
    diagnostics = []
    if style != "diff" and rng.random() < 0.7:
        cand = [i for i, l in enumerate(lines) if l.strip()]
        i = rng.choice(cand)
        msg = rng.choice(["Unused variable 'tmp'", "Type 'string | undefined' is not assignable to type 'string'.", "Possible null dereference",
                          "Missing return statement", "expected ';' after expression", "unreachable code"])
        diag[i + start_ln] = msg
        diagnostics.append({"line": i + start_ln, "message": msg, "file": path.split("/")[-1]})
    files = [p for p, _, _ in C.IDE_FILES]
    tabs = [path.split("/")[-1]] + [p.split("/")[-1] for p in rng.sample([f for f in files if f != path], 2)]
    rng.shuffle(tabs)
    css = f"""
.chrome {{ display:flex; height:{H}px; }}
.act {{ width:48px; background:{th['panel2']}; }}
.side {{ width:{int(W * .17)}px; background:{th['panel']}; border-right:1px solid {th['border']}; padding:8px 0; font-size:13px; overflow:hidden; }}
.side .gt {{ padding:3px 14px; white-space:nowrap; }}
.main {{ flex:1; display:flex; flex-direction:column; overflow:hidden; }}
.tabs {{ display:flex; height:36px; background:{th['panel']}; font-size:13px; }}
.tab {{ padding:9px 16px; border-right:1px solid {th['border']}; white-space:nowrap; }}
.tab.sel {{ background:{th['bg']}; border-top:2px solid {th['accent']}; }}
.crumbs {{ font-size:12px; padding:4px 16px; color:{th['muted']}; }}
.bottom {{ height:{int(H * .22)}px; border-top:1px solid {th['border']}; font-size:13px; overflow:hidden; background:{th['bg']}; }}
.bottom .gt {{ padding:3px 16px; white-space:nowrap; font-family:{MONO_FONTS['menlo']}; font-size:12.5px; }}
.status {{ height:24px; background:{th['accent']}; color:#fff; font-size:12px; display:flex; gap:18px; align-items:center; padding:0 12px; }}
{syntax_css(syn)}
"""
    tree = gt("EXPLORER", "ui_label", style="font-weight:700;font-size:11px") + "".join(
        gt(("  " * p.count("/")) + p.split("/")[-1], "file_tree", style=f"{'background:' + th['sel'] if p == path else ''}") for p in sorted(files)[: int(H / 26)])
    tabs_html = "".join(f'<span class="gt tab{" sel" if t == path.split("/")[-1] else ""}" data-kind="file_tab">{esc(t)}</span>' for t in tabs)
    status_items = [f"main", f"Ln {start_ln + 3}, Col 9", "UTF-8", {"typescript": "TypeScript", "python": "Python", "go": "Go", "rust": "Rust", "java": "Java", "c": "C", "sql": "SQL", "bash": "Shell Script", "yaml": "YAML", "json": "JSON", "swift": "Swift", "pseudocode": "Plain Text", "cpp": "C++"}.get(lang, lang)]
    bottom_h = int(H * .22)
    diff_marks = None
    sub = ["code_editor", "file_tree", "tabs"]
    if style == "diff":
        # unified diff: mutate one line and show -/+ pair
        lines0 = code.split("\n")
        cand = [i for i, l in enumerate(lines0) if len(l.strip()) > 6][:20]
        i = rng.choice(cand)
        newl, mut = mutate_code(lines0[i], lang, rng, "operator")
        if mut is None:
            newl, mut = mutate_code(lines0[i], lang, rng, "digit")
        if mut is None:
            newl = lines0[i] + "  // updated"
        dl = lines0[:i] + ["-" + lines0[i], "+" + newl] + lines0[i + 1:]
        dl = [(" " + l) if not (k in (i, i + 1)) else l for k, l in enumerate(dl)]
        code = "\n".join(dl)
        diff_marks = {start_ln + i: "-", start_ln + i + 1: "+"}
        mutation = {"kind": "diff", "line": start_ln + i, "old": lines0[i], "new": newl}
        sub = ["code_diff", "tabs"]
    ed_h = H - 36 - 22 - bottom_h - 24
    editor = code_block(code, lang if style != "diff" else lang, rid="r2", order=1, font=mono, px=px, palette=syn, start_ln=start_ln,
                        height_px=ed_h, diag=diag, gutter_color=th["muted"], diff_marks=diff_marks)
    prob_lines = [gt("PROBLEMS", "ui_label", style="font-weight:700;font-size:11px;padding-top:8px")]
    for d in diagnostics:
        prob_lines.append(gt(f"{d['file']}:{d['line']}  {d['message']}", "diagnostic_list"))
    if not diagnostics:
        prob_lines.append(gt("No problems have been detected in the workspace.", "diagnostic_list"))
    term = [gt("TERMINAL", "ui_label", style="font-weight:700;font-size:11px;padding-top:8px")] + [gt(l, "terminal") for l in C.GIT_LOG.split("\n")[:4]]
    bottom = region("r3", "problems_panel", 2, "".join(prob_lines if rng.random() < .7 or diagnostics else term), "", "bottom")
    side = region("r1", "file_tree", 0, tree, "", "side")
    title_txt = {"vscode": "Visual Studio Code", "intellij": "IntelliJ-style IDE", "xcode": "Xcode-style IDE", "diff": "Code review"}[style]
    if style == "intellij":
        css += f".act {{ width:28px; }} .tabs .tab.sel {{ border-top:none; border-bottom:3px solid {th['accent']}; }}"
    body = (f'<div class="chrome"><div class="act"></div>{side}<div class="main">'
            + region("r0", "tabs", 3, tabs_html, "", "tabs")
            + gt(" › ".join(path.split("/")), "breadcrumb", cls="crumbs")
            + editor + bottom
            + region("r4", "status_bar", 4, "".join(gt(s, "status_item", "span") for s in status_items), "", "status")
            + "</div></div>")
    html = page(body, css, th, "system")
    qs = code_questions(code if style != "diff" else "\n".join(l[1:] for l in code.split("\n")), lang, rng, "code", start_ln=start_ln, max_lines=14)
    qs.append({"qid": "active_tab", "type": "field", "question": "Which file tab is active in the editor?", "answer": path.split("/")[-1], "answer_type": "exact"})
    if diagnostics:
        qs.append({"qid": "diag", "type": "diagnosis", "question": "What diagnostic message is shown, and on which line? Answer as 'line N: message'.",
                   "answer": f"line {diagnostics[0]['line']}: {diagnostics[0]['message']}", "answer_type": "diag"})
    if style == "diff":
        qs.append({"qid": "diff_change", "type": "diagnosis", "question": "In the diff, what is the full text of the added (+) line?", "answer": mutation["new"].strip(), "answer_type": "code_line"})
    meta = {"screen_type": "code_diff" if style == "diff" else "ide", "screen_subtypes": sub, "application": title_txt, "theme": tname, "syntax": syn,
            "mono_font": mono, "code_px": px, "code_source": code, "language": lang, "file_path": path, "start_line": start_ln, "mutation": mutation,
            "ui": {"visible_tabs": tabs, "active_tabs": [path.split("/")[-1]], "buttons": [], "errors": [d["message"] for d in diagnostics], "execution_status": "unknown"},
            "diagnostics": diagnostics, "questions": qs, "diff": style == "diff"}
    return html, meta

# ---------------------------------------------------------------------------
# 3. terminal
# ---------------------------------------------------------------------------

def _log_lines(rng, n):
    out = []
    h, m, s = rng.randint(0, 23), rng.randint(0, 59), rng.randint(0, 59)
    for _ in range(n):
        s += rng.randint(0, 7)
        if s >= 60: m += 1; s -= 60
        if m >= 60: h = (h + 1) % 24; m -= 60
        ts = f"2026-11-{rng.randint(10, 21):02d}T{h:02d}:{m:02d}:{s:02d}.{rng.randint(0, 999):03d}Z"
        t = rng.choice(C.LOG_LINES_TEMPLATES)
        out.append(t.format(ts=ts, n=rng.randint(1, 900), ms=rng.randint(3, 2400), job=f"j-{rng.randint(1000, 9999)}", sec=rng.choice([30, 60, 120]),
                            ratio=f"{rng.random():.3f}", uid=rng.randint(100, 99999), a=rng.randint(0, 255), b=rng.randint(1, 254)))
    return out


def build_terminal(rng, spec):
    tname = rng.choice(["dark", "dark", "midnight", "light"])
    th = UI_THEMES[tname]
    kind = spec.get("term") or rng.choice(["py_trace", "java_trace", "node_trace", "go_panic", "rust_panic", "pytest", "jest", "kubectl", "docker", "logs", "cmake", "split"])
    mono = rng.choice(list(MONO_FONTS)); px = spec.get("px") or rng.choice([11, 12, 13, 14, 15])
    W, H = spec["vw"], spec["vh"]
    prompt = rng.choice(["dev@buildbox ~/ledger %", "ci@runner-7:/workspace$", "➜  ring git:(main) ✗", "PS C:\\src\\ledger>"])
    blocks = {"py_trace": ("$ python jobs/rollup.py --window 300", C.PY_TRACE), "java_trace": ("$ java -cp build com.acme.grid.Main", C.JAVA_TRACE),
              "node_trace": ("$ node src/index.js", C.NODE_TRACE), "go_panic": ("$ go run .", C.GO_PANIC), "rust_panic": ("$ cargo run", C.RUST_PANIC),
              "pytest": ("$ python -m pytest -q", C.PYTEST_FAIL), "jest": ("$ npx jest src/__tests__/session.test.ts", C.JEST_FAIL),
              "kubectl": ("$ kubectl get pods -n prod", C.KUBECTL), "docker": ("$ docker ps", C.DOCKER_PS), "cmake": ("$ make", C.CMAKE_ERR)}
    qs = []
    panes = []
    if kind == "split":
        k1, k2 = rng.sample(["py_trace", "kubectl", "pytest", "go_panic", "logs"], 2)
        panes = [k1, k2]
    else:
        panes = [kind]
    pane_texts = []
    for k in panes:
        if k == "logs":
            lines = ["$ tail -f logs/app.log"] + _log_lines(rng, rng.randint(14, 30))
        else:
            cmd, out = blocks[k]
            pre = _log_lines(rng, rng.randint(0, 4)) if rng.random() < .3 else []
            lines = pre + [cmd] + out.split("\n")
        lines = [prompt + " " + l[2:] if l.startswith("$ ") else l for l in lines]
        if rng.random() < 0.5:
            lines.append(prompt + " ")
        pane_texts.append(lines)
    css = f"""
.win {{ position:absolute; inset:{rng.choice([0, 24])}px; border-radius:10px; overflow:hidden; background:{th['bg']}; box-shadow:0 10px 40px rgba(0,0,0,.4); border:1px solid {th['border']}; }}
.bar {{ height:30px; background:{th['panel2']}; display:flex; align-items:center; justify-content:center; font-size:13px; color:{th['muted']}; }}
.panes {{ display:flex; height:calc(100% - 30px); }}
.tp {{ flex:1; padding:10px 12px; font-family:{MONO_FONTS[mono]}; font-size:{px}px; line-height:1.45; overflow:hidden; white-space:pre; border-right:1px solid {th['border']}; }}
.tp .gt {{ white-space:pre; }}
.err {{ color:{th['bad']}; }} .ok {{ color:{th['ok']}; }} .wrn {{ color:{th['warn']}; }}
"""
    def cls_for(l):
        if re.search(r"ERROR|Error|FAIL|panic|error:|Exception|✗|failed", l): return "err"
        if re.search(r"WARN|warning", l): return "wrn"
        if re.search(r"PASS|passed| ok|Running", l): return "ok"
        return ""
    pane_html = ""
    for pi, lines in enumerate(pane_texts):
        inner = "".join(f'<div class="gt term-line {cls_for(l)}" data-kind="terminal">{esc(l) if l else "&#8203;"}</div>' for l in lines)
        pane_html += region(f"r{pi + 1}", "terminal", pi, inner, "", "tp")
    title = f"zsh — {W // 9}×{H // 18}" if not prompt.startswith("PS") else "Windows PowerShell"
    body = f'<div class="win"><div class="bar">{gt(title, "ui_label", "span")}</div><div class="panes">{pane_html}</div></div>'
    if not 0: body = f'<div style="position:absolute;inset:0;background:linear-gradient(135deg,#3a4a6b,#6b4a5a)"></div>' + body
    html = page(body, css, th, "system")
    k0 = panes[0]
    answers = {"py_trace": ("What exception type is raised, and what is the offending key?", "KeyError: 1732271400"),
               "java_trace": ("What exception is thrown and at which file:line is the top frame?", "ArrayIndexOutOfBoundsException at Board.java:57"),
               "node_trace": ("Which file and line:column is the top stack frame?", "/app/src/table.js:23:18"),
               "go_panic": ("What is the panic message?", "runtime error: index out of range [3] with length 3"),
               "rust_panic": ("At which source location did the thread panic (file:line:col)?", "src/main.rs:12:22"),
               "pytest": ("Which test failed, and how many tests passed?", "test_invoice_total_discount; 13 passed"),
               "jest": ("What status code was expected and what was received?", "Expected 401, received 200"),
               "kubectl": ("Which pod is in CrashLoopBackOff and how many restarts does it show?", "worker-5c8d7f9b4-lm3pz; 17"),
               "docker": ("Which container is restarting?", "api (ledger-api:0.14.2)"),
               "cmake": ("What error does the compiler report and on which line?", "use of undeclared identifier 'TOK_STR' on line 24"),
               "logs": None}
    for k in panes:
        if answers.get(k):
            q, a = answers[k]
            qs.append({"qid": f"term_{k}", "type": "diagnosis", "question": q, "answer": a, "answer_type": "keyfacts", "keyfacts": re.findall(r"[\w./:\[\]'-]+", a)})
    if "logs" in panes:
        li = pane_texts[panes.index("logs")]
        errs = [l for l in li if " ERROR " in l]
        qs.append({"qid": "log_errors", "type": "count", "question": "How many ERROR lines are visible in the log?", "answer": str(len(errs)), "answer_type": "number"})
    meta = {"screen_type": "terminal", "screen_subtypes": ["terminal"] + (["split_panes"] if len(panes) > 1 else []) + (["stack_trace"] if any("trace" in p or "panic" in p for p in panes) else []),
            "application": "Terminal", "theme": tname, "mono_font": mono, "code_px": px, "terminal_kinds": panes,
            "ui": {"visible_tabs": [], "active_tabs": [], "buttons": [], "errors": [], "execution_status": "unknown"}, "questions": qs}
    return html, meta

# ---------------------------------------------------------------------------
# 4. diagrams (system design, flowchart, sequence, UML)
# ---------------------------------------------------------------------------

def _layer_layout(nodes, edges, W, H, rng):
    # longest-path layering on a DAG approximation (ignore back edges)
    idx = {n: i for i, n in enumerate(nodes)}
    layer = {n: 0 for n in nodes}
    for _ in range(len(nodes)):
        for a, b, _l in edges:
            if idx[a] < idx[b] and layer[b] < layer[a] + 1:
                layer[b] = layer[a] + 1
    L = max(layer.values()) + 1
    per = {}
    for n in nodes:
        per.setdefault(layer[n], []).append(n)
    horizontal = rng.random() < 0.6
    pos = {}
    for l, ns in per.items():
        for k, n in enumerate(ns):
            if horizontal:
                x = 80 + (W - 260) * (l / max(1, L - 1)) if L > 1 else W / 2
                y = 120 + (H - 240) * ((k + .5) / len(ns))
            else:
                y = 110 + (H - 220) * (l / max(1, L - 1)) if L > 1 else H / 2
                x = 100 + (W - 300) * ((k + .5) / len(ns))
            pos[n] = (x, y)
    return pos


def build_diagram(rng, spec):
    tname = rng.choice(["light", "light", "dark", "sepia"])
    th = UI_THEMES[tname]
    W, H = spec["vw"], spec["vh"]
    kind = spec.get("diagram") or rng.choice(["system", "system", "system", "flow", "sequence", "uml"])
    font = rng.choice(["system", "helvetica", "avenir"])
    hand = rng.random() < 0.15
    fam = "'Chalkboard SE', 'Marker Felt', sans-serif" if hand else UI_FONTS[font]
    fs = rng.choice([13, 14, 15, 16])
    reverse_edge = spec.get("reverse_edge")
    svg = []
    nodes_gt, edges_gt = [], []
    stroke = th["fg"]
    defs = f'<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{stroke}"/></marker></defs>'
    title = ""
    if kind in ("system", "flow"):
        G = copy.deepcopy(rng.choice(C.SYSTEM_GRAPHS if kind == "system" else C.FLOWCHARTS))
        title = G["name"]
        edges = [tuple(e) for e in G["edges"]]
        if reverse_edge:
            i = random.Random(spec.get("mut_seed", 7)).randrange(len(edges))
            a, b, l = edges[i]
            edges[i] = (b, a, l)
            reverse_edge = {"index": i, "now": [b, a]}
        pos = _layer_layout(G["nodes"], edges, W, H - 40, rng)
        bw, bh = 150 + fs * 3, 46
        for a, b, lab in edges:
            (x1, y1), (x2, y2) = pos[a], pos[b]
            dx, dy = x2 - x1, y2 - y1
            d = math.hypot(dx, dy) or 1
            # clip to box borders
            def clipb(x, y, ux, uy):
                tx = (bw / 2) / abs(ux) if ux else 1e9; ty = (bh / 2) / abs(uy) if uy else 1e9
                t = min(tx, ty); return x + ux * t, y + uy * t
            sx, sy = clipb(x1, y1 + 40, dx / d, dy / d); ex, ey = clipb(x2, y2 + 40, -dx / d, -dy / d)
            svg.append(f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{stroke}" stroke-width="1.6" marker-end="url(#arr)"/>')
            if lab:
                mx, my = (sx + ex) / 2, (sy + ey) / 2
                svg.append(f'<rect x="{mx - len(lab) * fs * .3 - 4:.1f}" y="{my - fs * .8:.1f}" width="{len(lab) * fs * .6 + 8:.1f}" height="{fs * 1.2:.1f}" fill="{th["bg"]}" opacity=".9"/>')
                svg.append(f'<text class="gt" data-kind="edge_label" x="{mx:.1f}" y="{my + fs * .1:.1f}" text-anchor="middle" font-size="{fs - 2}" fill="{th["muted"]}">{esc(lab)}</text>')
            edges_gt.append({"from": a, "to": b, "label": lab})
        for n in G["nodes"]:
            x, y = pos[n]; y += 40
            decision = kind == "flow" and n.endswith("?")
            if decision:
                svg.append(f'<polygon points="{x},{y - bh / 2 - 8} {x + bw / 2 + 8},{y} {x},{y + bh / 2 + 8} {x - bw / 2 - 8},{y}" fill="{th["panel"]}" stroke="{th["accent"]}" stroke-width="1.6"/>')
            else:
                rx = 22 if n in ("Start", "End") else 8
                svg.append(f'<rect x="{x - bw / 2:.1f}" y="{y - bh / 2:.1f}" width="{bw}" height="{bh}" rx="{rx}" fill="{th["panel"]}" stroke="{th["accent"]}" stroke-width="1.6"/>')
            svg.append(f'<text class="gt" data-kind="node_label" data-node="{esc(n)}" x="{x:.1f}" y="{y + fs * .35:.1f}" text-anchor="middle" font-size="{fs}" fill="{th["fg"]}">{esc(n)}</text>')
            nodes_gt.append({"label": n, "shape": "diamond" if decision else "box"})
    elif kind == "sequence":
        S = rng.choice(C.SEQUENCES); title = S["name"]
        n = len(S["actors"]); xs = [80 + (W - 160) * (i + .5) / n for i in range(n)]
        for a, x in zip(S["actors"], xs):
            svg.append(f'<rect x="{x - 70}" y="60" width="140" height="38" rx="6" fill="{th["panel"]}" stroke="{th["accent"]}"/>')
            svg.append(f'<text class="gt" data-kind="node_label" data-node="{esc(a)}" x="{x}" y="{84}" text-anchor="middle" font-size="{fs}" fill="{th["fg"]}">{esc(a)}</text>')
            svg.append(f'<line x1="{x}" y1="98" x2="{x}" y2="{H - 30}" stroke="{th["muted"]}" stroke-dasharray="5 4"/>')
            nodes_gt.append({"label": a, "shape": "lifeline"})
        msgs = list(S["messages"])
        if reverse_edge:
            i = random.Random(spec.get("mut_seed", 7)).randrange(len(msgs)); a, b, l = msgs[i]; msgs[i] = (b, a, l); reverse_edge = {"index": i, "now": [b, a]}
        step = min(56, (H - 160) / max(1, len(msgs)))
        for k, (a, b, lab) in enumerate(msgs):
            y = 130 + k * step
            x1, x2 = xs[S["actors"].index(a)], xs[S["actors"].index(b)]
            svg.append(f'<line x1="{x1}" y1="{y}" x2="{x2 - (8 if x2 > x1 else -8)}" y2="{y}" stroke="{stroke}" stroke-width="1.5" marker-end="url(#arr)" {"stroke-dasharray=\"6 4\"" if x2 < x1 else ""}/>')
            svg.append(f'<text class="gt" data-kind="edge_label" x="{(x1 + x2) / 2}" y="{y - 6}" text-anchor="middle" font-size="{fs - 2}" fill="{th["fg"]}">{esc(f"{k + 1}. {lab}")}</text>')
            edges_gt.append({"from": a, "to": b, "label": f"{k + 1}. {lab}", "order": k + 1})
    else:  # uml
        U = C.UML_CLASSES[0]; title = U["name"]
        n = len(U["classes"]); cw = min(260, (W - 100) / n - 30)
        cpos = {}
        for i, (cn, attrs, meths) in enumerate(U["classes"]):
            x = 60 + i * (cw + 40); y = 140 + (i % 2) * 160
            h = 34 + 22 * (len(attrs) + len(meths)) + 14
            cpos[cn] = (x + cw / 2, y, h)
            svg.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{h}" fill="{th["panel"]}" stroke="{th["accent"]}"/>')
            svg.append(f'<text class="gt" data-kind="node_label" data-node="{esc(cn)}" x="{x + cw / 2}" y="{y + 22}" text-anchor="middle" font-weight="700" font-size="{fs}" fill="{th["fg"]}">{esc(cn)}</text>')
            svg.append(f'<line x1="{x}" y1="{y + 32}" x2="{x + cw}" y2="{y + 32}" stroke="{th["accent"]}"/>')
            for j, a in enumerate(attrs + meths):
                svg.append(f'<text class="gt" data-kind="uml_member" x="{x + 10}" y="{y + 52 + j * 22}" font-size="{fs - 2}" font-family="Menlo" fill="{th["fg"]}">{esc(a)}</text>')
            nodes_gt.append({"label": cn, "shape": "class", "members": attrs + meths})
        for a, b, lab in U["rels"]:
            (x1, y1, h1), (x2, y2, h2) = cpos[a], cpos[b]
            svg.append(f'<line x1="{x1}" y1="{y1 + h1 / 2}" x2="{x2}" y2="{y2 + h2 / 2}" stroke="{stroke}" stroke-width="1.4" marker-end="url(#arr)" opacity=".8"/>')
            svg.append(f'<text class="gt" data-kind="edge_label" x="{(x1 + x2) / 2}" y="{(y1 + y2 + h1 / 2 + h2 / 2) / 2 - 6}" text-anchor="middle" font-size="{fs - 2}" fill="{th["muted"]}">{esc(lab)}</text>')
            edges_gt.append({"from": a, "to": b, "label": lab})
    css = f"svg text {{ font-family:{fam}; }} .dtitle {{ position:absolute; left:28px; top:16px; font-size:{fs + 8}px; font-weight:700; font-family:{fam}; }}"
    body = (gt(title, "title", cls="dtitle", field="title")
            + region("r1", "diagram", 0, f'<svg width="{W}" height="{H}" style="position:absolute;inset:0">{defs}{"".join(svg)}</svg>', f"position:absolute;inset:0"))
    html = page(body, css, th, font)
    qs = []
    if edges_gt:
        e = rng.choice(edges_gt)
        qs.append({"qid": "edge_dir", "type": "graph_relationship", "question": f"In the diagram, is there an arrow pointing from '{e['to']}' to '{e['from']}'? Answer yes or no.",
                   "answer": "yes" if any(x["from"] == e["to"] and x["to"] == e["from"] for x in edges_gt) else "no", "answer_type": "yesno"})
        e2 = rng.choice(edges_gt)
        qs.append({"qid": "edge_dir2", "type": "graph_relationship", "question": f"Is there an arrow pointing from '{e2['from']}' to '{e2['to']}'? Answer yes or no.", "answer": "yes", "answer_type": "yesno"})
        src = rng.choice(sorted({x["from"] for x in edges_gt}))
        tg = sorted({x["to"] for x in edges_gt if x["from"] == src})
        qs.append({"qid": "out_edges", "type": "graph_relationship", "question": f"List every node that '{src}' has an outgoing arrow to.", "answer": ", ".join(tg), "answer_type": "set"})
        lab = [x for x in edges_gt if x.get("label")]
        if lab:
            l = rng.choice(lab)
            qs.append({"qid": "edge_label", "type": "graph_relationship", "question": f"What is the label on the arrow from '{l['from']}' to '{l['to']}'?", "answer": l["label"], "answer_type": "exact"})
    meta = {"screen_type": "diagram", "screen_subtypes": [{"system": "system_design", "flow": "flowchart", "sequence": "sequence_diagram", "uml": "uml_class"}[kind]],
            "application": "Diagram editor", "theme": tname, "hand_drawn": hand, "diagram_title": title,
            "diagrams": [{"kind": kind, "nodes": nodes_gt, "edges": edges_gt}], "reverse_edge": reverse_edge,
            "ui": {"visible_tabs": [], "active_tabs": [], "buttons": [], "errors": [], "execution_status": "unknown"}, "questions": qs}
    return html, meta

# ---------------------------------------------------------------------------
# 5. math & technical diagrams
# ---------------------------------------------------------------------------
EQUATIONS = [
    ("T(n) = 2T(n/2) + O(n)", 'T(n) = 2T(n/2) + <i>O</i>(n)'),
    ("sum_{i=1}^{n} i = n(n+1)/2", '<span style="font-size:1.4em">∑</span><sub>i=1</sub><sup>n</sup> i = <span class="frac"><span>n(n+1)</span><span>2</span></span>'),
    ("a^2 + b^2 = c^2", "a<sup>2</sup> + b<sup>2</sup> = c<sup>2</sup>"),
    ("x = (-b ± sqrt(b^2 - 4ac)) / (2a)", 'x = <span class="frac"><span>−b ± √(b<sup>2</sup> − 4ac)</span><span>2a</span></span>'),
    ("P(A|B) = P(B|A) P(A) / P(B)", 'P(A|B) = <span class="frac"><span>P(B|A) P(A)</span><span>P(B)</span></span>'),
    ("e^{iπ} + 1 = 0", "e<sup>iπ</sup> + 1 = 0"),
    ("σ = sqrt((1/N) sum (x_i - μ)^2)", 'σ = √( <span class="frac"><span>1</span><span>N</span></span> ∑ (x<sub>i</sub> − μ)<sup>2</sup> )'),
    ("O(n log n) < O(n^2) < O(2^n)", "<i>O</i>(n log n) &lt; <i>O</i>(n<sup>2</sup>) &lt; <i>O</i>(2<sup>n</sup>)"),
    ("f'(x) = lim_{h→0} (f(x+h) - f(x)) / h", 'f′(x) = lim<sub>h→0</sub> <span class="frac"><span>f(x+h) − f(x)</span><span>h</span></span>'),
    ("λ_max ≥ 0.75 · Δ", "λ<sub>max</sub> ≥ 0.75 · Δ"),
    ("C(n, k) = n! / (k! (n-k)!)", 'C(n, k) = <span class="frac"><span>n!</span><span>k! (n−k)!</span></span>'),
    ("log_2(1024) = 10", "log<sub>2</sub>(1024) = 10"),
]


def build_math(rng, spec):
    tname = rng.choice(["light", "light", "sepia", "dark"]); th = UI_THEMES[tname]
    W, H = spec["vw"], spec["vh"]
    kind = spec.get("math") or rng.choice(["equations", "equations", "array", "tree", "plot", "complexity"])
    fs = rng.choice([18, 20, 22, 26])
    css = f""".frac {{ display:inline-flex; flex-direction:column; vertical-align:middle; text-align:center; margin:0 4px; }}
.frac > span:first-child {{ border-bottom:1.5px solid currentColor; padding:0 4px; }} .eq {{ font-family:'Times New Roman', Georgia, serif; font-size:{fs}px; margin:14px 0 14px 60px; }}
.mt {{ font-size:28px; font-weight:700; margin:30px 60px 10px; }} .cell {{ display:inline-flex; width:58px; height:58px; border:2px solid {th['accent']}; align-items:center; justify-content:center; font-family:Menlo; font-size:20px; margin-right:-2px; }}
.idx {{ display:inline-block; width:56px; text-align:center; font-family:Menlo; font-size:13px; color:{th['muted']}; }}
table.cx {{ margin:10px 60px; border-collapse:collapse; font-size:17px; }} table.cx td, table.cx th {{ border:1px solid {th['border']}; padding:8px 18px; }}"""
    qs = []; eqs = []; extra = {}
    if kind == "equations":
        sel = rng.sample(EQUATIONS, rng.randint(3, 6))
        inner = gt(rng.choice(["Recurrences & identities", "Formula sheet", "Lecture 7: analysis"]), "title", cls="mt", field="title")
        for k, (lin, htm) in enumerate(sel):
            inner += f'<div class="gt eq" data-kind="equation">({k + 1})&nbsp;&nbsp;{htm}</div>'
            eqs.append({"index": k + 1, "linear": lin})
        k = rng.randrange(len(sel))
        qs.append({"qid": "eq", "type": "exact_reading", "question": f"Write equation ({k + 1}) in plain text.", "answer": sel[k][0], "answer_type": "math"})
        body = region("r1", "equations", 0, inner)
    elif kind == "array":
        arr = [rng.randint(-20, 99) for _ in range(rng.randint(6, 12))]
        inner = gt("Two-pointer walkthrough", "title", cls="mt", field="title") + '<div style="margin:30px 60px">' + "".join(gt(str(v), "array_cell", "span", "cell") for v in arr) + "</div>"
        inner += '<div style="margin:0 60px">' + "".join(gt(str(i), "array_index", "span", "idx") for i in range(len(arr))) + "</div>"
        i = rng.randrange(len(arr))
        inner += gt(f"left = 0, right = {len(arr) - 1}, target = {arr[0] + arr[-1]}", "caption", style=f"margin:30px 60px;font-family:Menlo;font-size:18px")
        qs.append({"qid": "arr", "type": "exact_reading", "question": f"What value is stored at index {i} of the array?", "answer": str(arr[i]), "answer_type": "number"})
        extra["array"] = arr
        body = region("r1", "array_diagram", 0, inner)
    elif kind == "tree":
        vals = sorted(rng.sample(range(1, 99), 7))
        order = [vals[3], vals[1], vals[5], vals[0], vals[2], vals[4], vals[6]]
        svg = []
        coords = [(W / 2, 150), (W / 2 - 220, 280), (W / 2 + 220, 280), (W / 2 - 330, 410), (W / 2 - 110, 410), (W / 2 + 110, 410), (W / 2 + 330, 410)]
        edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)]
        for a, b in edges:
            svg.append(f'<line x1="{coords[a][0]}" y1="{coords[a][1]}" x2="{coords[b][0]}" y2="{coords[b][1]}" stroke="{th["fg"]}" stroke-width="2"/>')
        for (x, y), v in zip(coords, order):
            svg.append(f'<circle cx="{x}" cy="{y}" r="28" fill="{th["panel"]}" stroke="{th["accent"]}" stroke-width="2"/><text class="gt" data-kind="node_label" data-node="{v}" x="{x}" y="{y + 7}" text-anchor="middle" font-size="20" font-family="Menlo" fill="{th["fg"]}">{v}</text>')
        body = gt("Balanced BST (in-order sorted)", "title", cls="mt", field="title") + region("r1", "tree_diagram", 0, f'<svg width="{W}" height="{H}" style="position:absolute;left:0;top:0">{"".join(svg)}</svg>')
        qs.append({"qid": "root", "type": "graph_relationship", "question": "What value is at the root of the tree, and what are its two children (left, right)?", "answer": f"{order[0]}; {order[1]}, {order[2]}", "answer_type": "keyfacts", "keyfacts": [str(order[0]), str(order[1]), str(order[2])]})
        extra["tree"] = {"preorder_bfs": order, "edges": [[order[a], order[b]] for a, b in edges]}
    elif kind == "plot":
        xs = list(range(1, 9)); ys = [rng.randint(5, 95) for _ in xs]
        x0, y0, pw, ph = 140, H - 140, W - 300, H - 300
        svg = [f'<line x1="{x0}" y1="{y0}" x2="{x0 + pw}" y2="{y0}" stroke="{th["fg"]}"/><line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 - ph}" stroke="{th["fg"]}"/>']
        pts = []
        for x, y in zip(xs, ys):
            px_, py_ = x0 + pw * (x - 1) / 7, y0 - ph * y / 100
            pts.append(f"{px_:.1f},{py_:.1f}")
            svg.append(f'<circle cx="{px_:.1f}" cy="{py_:.1f}" r="5" fill="{th["accent"]}"/><text class="gt" data-kind="point_label" x="{px_:.1f}" y="{py_ - 12:.1f}" text-anchor="middle" font-size="14" fill="{th["fg"]}">{y}</text>')
            svg.append(f'<text class="gt" data-kind="axis_tick" x="{px_:.1f}" y="{y0 + 22}" text-anchor="middle" font-size="13" fill="{th["muted"]}">{x}</text>')
        svg.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{th["accent"]}" stroke-width="2"/>')
        svg.append(f'<text class="gt" data-kind="axis_label" x="{x0 + pw / 2}" y="{y0 + 50}" text-anchor="middle" font-size="15" fill="{th["fg"]}">epoch</text>')
        svg.append(f'<text class="gt" data-kind="axis_label" x="{x0 - 60}" y="{y0 - ph / 2}" text-anchor="middle" font-size="15" fill="{th["fg"]}">accuracy (%)</text>')
        body = gt("Validation accuracy per epoch", "title", cls="mt", field="title") + region("r1", "chart", 0, f'<svg width="{W}" height="{H}" style="position:absolute;left:0;top:0">{"".join(svg)}</svg>')
        k = rng.randrange(len(xs))
        qs.append({"qid": "plot", "type": "chart", "question": f"What accuracy value is labelled at epoch {xs[k]}?", "answer": str(ys[k]), "answer_type": "number"})
        qs.append({"qid": "plotmax", "type": "chart", "question": "At which epoch is the labelled accuracy highest?", "answer": str(xs[ys.index(max(ys))]), "answer_type": "number"})
        extra["series"] = {"x": xs, "y": ys, "x_label": "epoch", "y_label": "accuracy (%)"}
    else:  # complexity table
        rows = rng.sample([("Binary search", "O(log n)", "O(1)"), ("Merge sort", "O(n log n)", "O(n)"), ("Quicksort (avg)", "O(n log n)", "O(log n)"),
                           ("BFS", "O(V + E)", "O(V)"), ("Dijkstra (heap)", "O((V + E) log V)", "O(V)"), ("Floyd–Warshall", "O(V^3)", "O(V^2)"),
                           ("Counting sort", "O(n + k)", "O(k)"), ("Union-Find (α)", "O(α(n))", "O(n)")], 5)
        inner = gt("Complexity cheat sheet", "title", cls="mt", field="title") + '<table class="cx"><tr>' + "".join(gt(h, "table_header", "th", cell=f"0,{j}") for j, h in enumerate(["Algorithm", "Time", "Space"])) + "</tr>"
        for i, r in enumerate(rows):
            inner += "<tr>" + "".join(gt(c, "table_cell", "td", cell=f"{i + 1},{j}") for j, c in enumerate(r)) + "</tr>"
        inner += "</table>"
        body = region("r1", "table", 0, inner)
        k = rng.randrange(len(rows))
        qs.append({"qid": "cx", "type": "table", "question": f"What time complexity is listed for {rows[k][0]}?", "answer": rows[k][1], "answer_type": "math"})
        extra["table"] = [["Algorithm", "Time", "Space"]] + [list(r) for r in rows]
    html = page(body, css, th, "system")
    meta = {"screen_type": "math" if kind != "complexity" else "table", "screen_subtypes": [kind], "application": "Notes", "theme": tname,
            "equations": eqs, "math_extra": extra, "ui": {"visible_tabs": [], "active_tabs": [], "buttons": [], "errors": [], "execution_status": "unknown"}, "questions": qs}
    if kind == "complexity":
        meta["tables"] = [{"cells": extra["table"]}]
    return html, meta

# ---------------------------------------------------------------------------
# 6. documents & slides
# ---------------------------------------------------------------------------

def build_document(rng, spec):
    tname = rng.choice(["light", "light", "sepia", "dark"]); th = UI_THEMES[tname]
    W, H = spec["vw"], spec["vh"]
    kind = spec.get("doc") or rng.choice(["article", "article", "slide", "notes"])
    font = rng.choice(["georgia", "system", "helvetica", "avenir"])
    paras = rng.sample(C.DOC_PARAGRAPHS, rng.randint(3, 6))
    qs = []
    if kind == "slide":
        title = rng.choice(C.SLIDE_TITLES)
        bullets = [p.split(". ")[0].rstrip(".") + "." for p in paras[:rng.randint(3, 5)]]
        css = f".st {{ font-size:{rng.choice([40, 46, 52])}px; font-weight:750; margin:70px 90px 30px; }} .bl {{ font-size:{rng.choice([22, 24, 28])}px; margin:16px 90px 16px 130px; line-height:1.4; }} .ft {{ position:absolute; bottom:24px; left:90px; font-size:14px; color:{th['muted']}; }}"
        inner = gt(title, "title", cls="st", field="title") + "".join(gt("• " + b, "bullet", cls="bl") for b in bullets) + gt(f"Platform Eng · {rng.randint(2, 31)}/{rng.randint(1, 12)}", "footer", cls="ft")
        body = region("r1", "slide", 0, inner, "position:absolute;inset:0")
        qs.append({"qid": "slide_title", "type": "field", "question": "What is the slide title?", "answer": title, "answer_type": "exact"})
        qs.append({"qid": "bullets", "type": "count", "question": "How many bullet points are on the slide?", "answer": str(len(bullets)), "answer_type": "number"})
        stype = "slide"; sub = ["slide"]
        doc = {"title": title, "bullets": bullets}
    else:
        title = rng.choice(["Notes on distributed systems", "Design review: ingest tier", "Reading list summary", "Onboarding: storage basics"])
        cols = 2 if kind == "article" and W > 1100 and rng.random() < .7 else 1
        if W > 2000 and kind == "article": cols = 3
        fs = rng.choice([15, 16, 17, 18])
        css = f".dt {{ font-size:32px; font-weight:750; margin:40px 70px 6px; }} .by {{ margin:0 70px 22px; color:{th['muted']}; font-size:14px; }} .body {{ columns:{cols}; column-gap:44px; margin:0 70px; }} .p {{ font-size:{fs}px; line-height:1.6; margin-bottom:14px; }} .h2 {{ font-size:20px; font-weight:700; margin:6px 0 8px; }}"
        inner = ""
        for k, p in enumerate(paras):
            if k % 2 == 0:
                inner += gt(f"{k // 2 + 1}. " + p.split(" ")[0] + " " + p.split(" ")[1], "heading", cls="h2")
            inner += gt(p, "paragraph", cls="p")
        body = (gt(title, "title", cls="dt", field="title") + gt(f"Updated {rng.randint(1, 28)} Nov 2026 · {rng.randint(3, 12)} min read", "byline", cls="by")
                + region("r1", "document_body", 0, inner, f"height:{H - 150}px;overflow:hidden", "body"))
        qs.append({"qid": "doc_title", "type": "field", "question": "What is the document title?", "answer": title, "answer_type": "exact"})
        k = rng.randrange(min(2, len(paras)))
        qs.append({"qid": "first_sentence", "type": "exact_reading", "question": f"Quote the first sentence of paragraph {k + 1} of the body text.", "answer": paras[k].split(". ")[0] + ".", "answer_type": "prose"})
        stype = "document"; sub = ["multicolumn"] if cols > 1 else ["article"]
        doc = {"title": title, "paragraphs": paras}
    html = page(body, css, th, font)
    meta = {"screen_type": stype, "screen_subtypes": sub, "application": "Slides" if stype == "slide" else "Docs", "theme": tname, "document": doc,
            "ui": {"visible_tabs": [], "active_tabs": [], "buttons": [], "errors": [], "execution_status": "unknown"}, "questions": qs}
    return html, meta

# ---------------------------------------------------------------------------
# 7. tables, spreadsheets, dashboards
# ---------------------------------------------------------------------------

def _table_values(rng, topic, cols, n):
    rows = []
    names = {"money": ["North America", "EMEA", "LATAM", "APAC", "India", "Japan", "Oceania"],
             "latency": ["/v1/items", "/v1/orders", "/v1/session", "/v1/search", "/healthz", "/v1/export"],
             "inventory": ["A-1042", "A-1043", "B-2210", "C-0007", "C-0019", "D-5150"],
             "experiment": ["control", "variant A", "variant B", "variant C"],
             "sprint": [f"Day {i}" for i in range(1, 11)]}[topic]
    for i in range(min(n, len(names))):
        nm = names[i]
        if topic == "money":
            q = [rng.randint(120, 990) * 1000 for _ in range(4)]
            yoy = rng.choice(["+", "−", "-"]) + f"{rng.uniform(0.2, 19):.1f}%"
            row = [nm] + [f"${v:,}" if rng.random() > .08 else "" for v in q] + [yoy]
        elif topic == "latency":
            p50 = rng.randint(8, 120); row = [nm, str(p50), str(p50 * rng.randint(2, 4)), str(p50 * rng.randint(5, 12)), str(rng.randint(0, 240)), f"{rng.choice(['+', '-'])}{rng.randint(0, 40)}%"]
        elif topic == "inventory":
            oh = rng.randint(0, 900); row = [nm, rng.choice(["USB-C cable", "Desk lamp", "Monitor arm", "Keycap set", "Webcam", "Dock"]), str(oh), str(rng.randint(0, 50)), str(rng.randint(20, 200)), "Reorder" if oh < 60 else "OK"]
        elif topic == "experiment":
            row = [nm, f"{rng.randint(4000, 52000):,}", f"{rng.uniform(1, 9):.2f}", f"{rng.uniform(-3, 12):+.1f}%" if i else "—", f"{rng.uniform(0.001, 0.4):.3f}" if i else "", rng.choice(["ship", "hold", "kill"]) if i else "baseline"]
        else:
            row = [nm, str(80 - i * 8), str(max(0, 80 - i * 7 + rng.randint(-5, 9))), str(rng.randint(0, 6)), str(rng.randint(2, 11)), rng.choice(["", "", "blocked on review", "scope +3"])]
        rows.append(row)
    return rows


def build_table(rng, spec):
    tname = rng.choice(["light", "light", "dark", "midnight"]); th = UI_THEMES[tname]
    W, H = spec["vw"], spec["vh"]
    kind = spec.get("table") or rng.choice(["table", "table", "spreadsheet", "dashboard"])
    title, cols, topic = rng.choice(C.TABLE_TOPICS)
    rows = _table_values(rng, topic, cols, rng.randint(4, 8))
    fs = rng.choice([13, 14, 15, 16])
    css = f"""table.t {{ border-collapse:collapse; font-size:{fs}px; margin:16px 50px; }} table.t th, table.t td {{ border:1px solid {th['border']}; padding:7px 14px; text-align:right; min-width:70px; }}
table.t th {{ background:{th['panel2']}; }} table.t td:first-child, table.t th:first-child {{ text-align:left; }} .tt {{ font-size:24px; font-weight:700; margin:34px 50px 6px; }}
.kpis {{ display:flex; gap:18px; margin:20px 50px; }} .kpi {{ flex:1; background:{th['panel']}; border:1px solid {th['border']}; border-radius:10px; padding:16px; }}
.kl {{ font-size:13px; color:{th['muted']}; }} .kv {{ font-size:30px; font-weight:750; margin-top:6px; }}
.ss td, .ss th {{ border:1px solid {th['border']}; padding:4px 10px; font-size:{fs}px; min-width:90px; }} .ss th {{ background:{th['panel2']}; color:{th['muted']}; font-weight:500; }}
.fbar {{ margin:10px 20px; padding:6px 10px; border:1px solid {th['border']}; font-family:Menlo; font-size:14px; }}"""
    qs = []
    cells = [cols] + rows
    if kind == "table":
        merged = rng.random() < 0.5 and topic == "money"
        hdr = ""
        if merged:
            hdr = f'<tr>{gt("", "table_header", "th", cell="g,0")}{gt("2026 revenue", "table_header", "th", cell="g,1", style="text-align:center")}</tr>'.replace('data-cell="g,1"', 'data-cell="g,1" colspan="4"') + "<tr></tr>"
            hdr = f'<tr><th></th><th class="gt" data-kind="table_header" data-cell="g,1" colspan="4" style="text-align:center">2026 revenue</th><th></th></tr>'
        inner = gt(title, "title", cls="tt", field="title") + '<table class="t">' + hdr + "<tr>" + "".join(gt(c, "table_header", "th", cell=f"0,{j}") for j, c in enumerate(cols)) + "</tr>"
        for i, r in enumerate(rows):
            inner += "<tr>" + "".join(gt(v, "table_cell", "td", cell=f"{i + 1},{j}") if v else f'<td data-cell="{i + 1},{j}"></td>' for j, v in enumerate(r)) + "</tr>"
        inner += "</table>"
        body = region("r1", "table", 0, inner)
        stype = "table"; sub = ["table"] + (["merged_cells"] if merged else [])
    elif kind == "spreadsheet":
        letters = "ABCDEFGH"[:len(cols)]
        sel = (rng.randrange(1, len(rows) + 1), rng.randrange(1, len(cols)))
        formula = f"=SUM({letters[sel[1]]}2:{letters[sel[1]]}{len(rows) + 1})"
        inner = gt(f"fx  {formula}", "formula_bar", cls="fbar") + '<table class="ss" style="border-collapse:collapse;margin:0 20px"><tr><th></th>' + "".join(gt(l, "col_letter", "th") for l in letters) + "</tr>"
        for i, r in enumerate([cols] + rows):
            inner += "<tr>" + gt(str(i + 1), "row_number", "th") + "".join(
                (gt(v, "table_cell" if i else "table_header", "td", cell=f"{i},{j}", style=("outline:2px solid " + th['accent'] if (i, j) == sel else "")) if v else f'<td data-cell="{i},{j}"></td>') for j, v in enumerate(r)) + "</tr>"
        inner += "</table>"
        body = region("r0", "toolbar", 0, gt(title + " — Sheet1", "title", style="padding:12px 20px;font-weight:650", field="title")) + region("r1", "spreadsheet", 1, inner)
        stype = "spreadsheet"; sub = ["spreadsheet", "formula_bar"]
        qs.append({"qid": "formula", "type": "exact_reading", "question": "What formula is shown in the formula bar?", "answer": formula, "answer_type": "exact"})
    else:
        kp = [("Active users", f"{rng.randint(10, 99)},{rng.randint(100, 999)}"), ("Error rate", f"{rng.uniform(0.1, 4):.2f}%"), ("p95 latency", f"{rng.randint(90, 900)} ms"), ("MRR", f"${rng.randint(20, 400)}.{rng.randint(0, 9)}k")]
        kh = "".join(f'<div class="kpi">{gt(l, "kpi_label", cls="kl")}{gt(v, "kpi_value", cls="kv")}</div>' for l, v in kp)
        vals = [rng.randint(5, 100) for _ in range(7)]; days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        bw = (W - 200) / 7; chH = H * 0.32; base = 40 + chH
        bars = "".join(f'<rect x="{60 + i * bw + 10:.0f}" y="{base - chH * v / 100:.0f}" width="{bw - 30:.0f}" height="{chH * v / 100:.0f}" fill="{th["accent"]}"/>'
                       f'<text class="gt" data-kind="bar_value" x="{60 + i * bw + bw / 2 - 5:.0f}" y="{base - chH * v / 100 - 8:.0f}" text-anchor="middle" font-size="14" fill="{th["fg"]}">{v}</text>'
                       f'<text class="gt" data-kind="bar_label" x="{60 + i * bw + bw / 2 - 5:.0f}" y="{base + 20:.0f}" text-anchor="middle" font-size="13" fill="{th["muted"]}">{d}</text>' for i, (v, d) in enumerate(zip(vals, days)))
        legend = gt("■ signups (thousands)", "legend", style=f"margin:0 50px;color:{th['accent']};font-size:13px")
        body = (gt("Growth dashboard · last 7 days", "title", cls="tt", field="title") + region("r1", "kpi_cards", 0, kh, "", "kpis")
                + region("r2", "chart", 1, legend + f'<svg width="{W}" height="{chH + 70:.0f}">{bars}</svg>'))
        rows_small = rows[:3]
        body += region("r3", "table", 2, '<table class="t">' + "<tr>" + "".join(gt(c, "table_header", "th", cell=f"0,{j}") for j, c in enumerate(cols)) + "</tr>" + "".join("<tr>" + "".join(gt(v, "table_cell", "td", cell=f"{i + 1},{j}") if v else f'<td data-cell="{i + 1},{j}"></td>' for j, v in enumerate(r)) + "</tr>" for i, r in enumerate(rows_small)) + "</table>")
        cells = [cols] + rows_small
        stype = "dashboard"; sub = ["kpi_cards", "bar_chart", "table"]
        k = rng.randrange(7)
        qs.append({"qid": "bar", "type": "chart", "question": f"What value is labelled on the {days[k]} bar?", "answer": str(vals[k]), "answer_type": "number"})
        qs.append({"qid": "kpi", "type": "field", "question": f"What is the {kp[1][0]} KPI value?", "answer": kp[1][1], "answer_type": "exact"})
    r = rng.randrange(1, len(cells)); c = rng.randrange(1, len(cols))
    ans = cells[r][c]
    qs.append({"qid": "cell", "type": "table", "question": f"In the table, what is the value in row '{cells[r][0]}' under column '{cols[c]}'? Answer 'blank' if the cell is empty.",
               "answer": ans if ans else "blank", "answer_type": "exact"})
    html = page(body, css, th, "system")
    meta = {"screen_type": stype, "screen_subtypes": sub, "application": "Sheets" if stype == "spreadsheet" else "Analytics", "theme": tname, "tables": [{"title": title, "cells": cells}],
            "ui": {"visible_tabs": [], "active_tabs": [], "buttons": [], "errors": [], "execution_status": "unknown"}, "questions": qs}
    return html, meta

# ---------------------------------------------------------------------------
# 8. app / web / meeting / empty
# ---------------------------------------------------------------------------

def build_app(rng, spec):
    tname = rng.choice(["light", "dark", "midnight", "light"]); th = UI_THEMES[tname]
    W, H = spec["vw"], spec["vh"]
    kind = spec.get("app") or rng.choice(["settings", "chat", "meeting", "multiwindow", "empty", "chat", "settings", "meeting"])
    css = f""".side {{ width:230px; background:{th['panel']}; height:100%; padding:16px 0; border-right:1px solid {th['border']}; }} .side .gt {{ padding:8px 20px; font-size:14px; }}
.row {{ display:flex; justify-content:space-between; align-items:center; padding:14px 30px; border-bottom:1px solid {th['border']}; font-size:15px; }}
.sw {{ width:42px; height:24px; border-radius:12px; display:inline-block; position:relative; }} .sw::after {{ content:''; position:absolute; top:3px; width:18px; height:18px; border-radius:50%; background:#fff; }}
.sw.on {{ background:{th['ok']}; }} .sw.on::after {{ right:3px; }} .sw.off {{ background:{th['border']}; }} .sw.off::after {{ left:3px; }}
.msg {{ margin:10px 30px; max-width:60%; }} .who {{ font-size:12px; font-weight:700; color:{th['muted']}; }} .bub {{ padding:9px 13px; border-radius:12px; background:{th['panel2']}; font-size:15px; margin-top:3px; display:inline-block; }}
.tile {{ border-radius:12px; display:flex; align-items:flex-end; padding:10px; color:#fff; font-size:14px; }} .cap {{ position:absolute; left:50%; transform:translateX(-50%); bottom:60px; background:rgba(0,0,0,.75); color:#fff; padding:10px 18px; border-radius:8px; font-size:20px; max-width:80%; }}
.win {{ position:absolute; border-radius:10px; box-shadow:0 12px 40px rgba(0,0,0,.45); overflow:hidden; border:1px solid {th['border']}; background:{th['bg']}; }} .wbar {{ height:28px; background:{th['panel2']}; font-size:12px; display:flex; align-items:center; justify-content:center; }}
.menubar {{ height:26px; background:rgba(255,255,255,.55); display:flex; gap:18px; align-items:center; padding:0 14px; font-size:13px; color:#111; }}"""
    qs = []; extra = {}
    if kind == "settings":
        items = rng.sample(C.SETTINGS_ITEMS, 6)
        nav = "".join(gt(n, "nav_item", style=("font-weight:700;background:" + th['sel']) if i == 0 else "") for i, n in enumerate(["General", "Appearance", "Shortcuts", "Privacy", "Updates", "About"]))
        rows = ""
        for name, typ, val in items:
            ctrl = f'<span class="sw {"on" if val else "off"}"></span>' if typ == "toggle" else gt(val, "control_value", "span", style=f"padding:4px 10px;border:1px solid {th['border']};border-radius:6px")
            rows += f'<div class="row">{gt(name, "setting_label", "span")}{ctrl}</div>'
        body = f'<div style="display:flex;height:100%">{region("r1", "navigation", 0, nav, "", "side")}{region("r2", "settings_panel", 1, gt("General", "title", style="font-size:24px;font-weight:700;padding:24px 30px", field="title") + rows, "flex:1")}</div>'
        on = [n for n, t, v in items if t == "toggle" and v]
        qs.append({"qid": "toggles_on", "type": "field", "question": "Which toggle settings are switched on? List their names.", "answer": ", ".join(sorted(on)) if on else "none", "answer_type": "set"})
        stype, sub = "settings", ["settings"]
        extra["settings"] = [{"name": n, "type": t, "value": v} for n, t, v in items]
    elif kind == "chat":
        msgs = C.CHAT_MESSAGES[: rng.randint(5, 8)]
        chans = "".join(gt(c, "nav_item") for c in ["# general", "# deploys", "# incidents", "# random", "Priya", "Marco"])
        conv = "".join(f'<div class="msg">{gt(w, "author")}<div>{gt(t, "message", "span", "bub")}</div></div>' for w, t in msgs)
        body = f'<div style="display:flex;height:100%">{region("r1", "navigation", 0, chans, "", "side")}{region("r2", "chat", 1, gt("# deploys", "title", style="font-size:18px;font-weight:700;padding:16px 30px", field="title") + conv, "flex:1;overflow:hidden")}</div>'
        w, t = rng.choice(msgs)
        qs.append({"qid": "who_said", "type": "field", "question": f"Who wrote the message '{t}'?", "answer": w, "answer_type": "exact"})
        stype, sub = "chat", ["chat"]
    elif kind == "meeting":
        names = rng.sample(["Priya S.", "Marco D.", "Ana K.", "Interviewer", "Sam L.", "Jordan P."], 4)
        cols_ = ["#3b5b8a", "#5b3b8a", "#2f6b4f", "#7a4a2a"]
        tiles = "".join(f'<div class="tile" style="background:{c}">{gt(n, "participant", "span")}</div>' for n, c in zip(names, cols_))
        cap = rng.choice(C.CAPTIONS)
        body = (region("r1", "video_grid", 0, tiles, f"position:absolute;inset:20px 20px 90px 20px;display:grid;grid-template-columns:1fr 1fr;gap:12px")
                + region("r2", "captions", 1, gt(cap, "caption", cls="cap"), "")
                + region("r3", "controls", 2, "".join(gt(b, "button", "span", style=f"padding:8px 14px;background:{th['panel2']};border-radius:8px;margin:0 6px") for b in ["Mute", "Stop video", "Share", "Leave"]), "position:absolute;bottom:16px;left:0;right:0;text-align:center"))
        qs.append({"qid": "caption", "type": "exact_reading", "question": "What does the live caption say? Quote it.", "answer": cap, "answer_type": "prose"})
        stype, sub = "meeting", ["meeting", "captions"]
    elif kind == "multiwindow":
        path, lang, code = rng.choice(C.IDE_FILES[:6])
        syn = "darkplus" if tname in ("dark", "midnight") else "github"
        ed = code_block(code, lang, rid="r1", order=0, font="menlo", px=13, palette=syn, height_px=int(H * .62))
        msgs = C.CHAT_MESSAGES[:4]
        chat = "".join(f'<div class="msg">{gt(w, "author")}<div>{gt(t, "message", "span", "bub")}</div></div>' for w, t in msgs)
        body = (f'<div style="position:absolute;inset:0;background:linear-gradient(120deg,#1f3b5a,#5a3b6b)"></div>'
                + f'<div class="win" style="left:40px;top:50px;width:{int(W * .58)}px;height:{int(H * .7)}px"><div class="wbar">{gt(path, "ui_label", "span")}</div>{ed}</div>'
                + f'<div class="win" style="left:{int(W * .45)}px;top:{int(H * .28)}px;width:{int(W * .45)}px;height:{int(H * .6)}px">{region("r2", "chat", 1, gt("Team chat", "title", style="padding:12px 20px;font-weight:700", field="title") + chat)}</div>'
                + f"<style>{syntax_css(syn)}</style>")
        qs.append({"qid": "occluded", "type": "field", "question": "Which window is in front: the code editor or the team chat?", "answer": "team chat", "answer_type": "choice"})
        stype, sub = "multi_window", ["code_editor", "chat", "occlusion"]
        extra["code_source"] = code; extra["language"] = lang
    else:  # empty desktop
        clock = f"{rng.choice(['Mon', 'Tue', 'Wed', 'Thu', 'Fri'])} {rng.randint(1, 28)} Nov  {rng.randint(1, 12)}:{rng.randint(0, 59):02d}"
        body = (f'<div style="position:absolute;inset:0;background:linear-gradient({rng.randint(0, 360)}deg,#2b5876,#4e4376)"></div>'
                + region("r1", "menu_bar", 0, gt("Finder", "ui_label", "span", style="font-weight:700") + "".join(gt(m, "ui_label", "span") for m in ["File", "Edit", "View", "Go", "Window", "Help"]) + '<span style="flex:1"></span>' + gt(clock, "clock", "span"), "", "menubar"))
        qs.append({"qid": "anycode", "type": "field", "question": "Is any source code visible on this screen? Answer yes or no.", "answer": "no", "answer_type": "yesno"})
        stype, sub = "empty", ["desktop"]
    html = page(body, css, th, "system")
    meta = {"screen_type": stype, "screen_subtypes": sub, "application": {"settings": "Settings", "chat": "Team chat", "meeting": "Video meeting", "multiwindow": "Desktop", "empty": "Desktop"}[kind],
            "theme": tname, "app_extra": extra, "ui": {"visible_tabs": [], "active_tabs": [], "buttons": ["Mute", "Stop video", "Share", "Leave"] if kind == "meeting" else [], "errors": [], "execution_status": "unknown"},
            "questions": qs}
    if kind == "multiwindow":
        meta["code_source"] = extra["code_source"]; meta["language"] = extra["language"]
    return html, meta


BUILDERS = {"coding_challenge": build_coding, "ide": build_ide, "terminal": build_terminal, "system_design": build_diagram,
            "math": build_math, "documents": build_document, "tables": build_table, "apps": build_app}
