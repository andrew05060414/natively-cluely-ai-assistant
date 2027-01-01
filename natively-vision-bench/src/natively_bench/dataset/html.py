"""HTML building blocks: themes, syntax-highlighted code with ground-truth markup.

Ground-truth markup contract (read back by GT_EXTRACT_JS after rendering):
  .gt-region[data-rid][data-rtype][data-order]   a panel/region; bbox = visible union
  .gt[data-kind]                                  a text line/cell; text = textContent
  .gt-code[data-ln]                               one code line (white-space: pre)
  .gt-gutter                                      line-number gutter text (kept separate)
Every visible glyph on the page must live inside a .gt element; the extractor reports
unmarked visible text so templates can be fixed (validation fails otherwise).
"""
from __future__ import annotations
import html as _html
from pygments import lex
from pygments.lexers import get_lexer_by_name
from pygments.token import Token

esc = lambda s: _html.escape(str(s), quote=True)

LEXER = {"python": "python", "java": "java", "cpp": "cpp", "c": "c", "javascript": "javascript",
         "typescript": "typescript", "go": "go", "rust": "rust", "sql": "sql", "bash": "bash",
         "json": "json", "yaml": "yaml", "swift": "swift", "pseudocode": "text", "text": "text"}

# UI themes (chrome) ---------------------------------------------------------
UI_THEMES = {
    "dark": {"bg": "#1e1e1e", "panel": "#252526", "panel2": "#2d2d30", "border": "#3c3c3c", "fg": "#d4d4d4", "muted": "#9a9a9a", "accent": "#3794ff", "sel": "#264f78", "line": "#2a2d2e", "ok": "#3fb950", "bad": "#f85149", "warn": "#d29922"},
    "light": {"bg": "#ffffff", "panel": "#f6f8fa", "panel2": "#eaeef2", "border": "#d0d7de", "fg": "#1f2328", "muted": "#59636e", "accent": "#0969da", "sel": "#b6d7ff", "line": "#f3f6fa", "ok": "#1a7f37", "bad": "#cf222e", "warn": "#9a6700"},
    "midnight": {"bg": "#0d1117", "panel": "#161b22", "panel2": "#21262d", "border": "#30363d", "fg": "#e6edf3", "muted": "#8b949e", "accent": "#58a6ff", "sel": "#1f3a5f", "line": "#161b22", "ok": "#3fb950", "bad": "#ff7b72", "warn": "#e3b341"},
    "sepia": {"bg": "#fbf6ec", "panel": "#f3ead8", "panel2": "#eadfc8", "border": "#d8c9a8", "fg": "#3b3226", "muted": "#7a6a52", "accent": "#a0522d", "sel": "#e8d3a8", "line": "#f5edda", "ok": "#2e7d32", "bad": "#b71c1c", "warn": "#8d6e00"},
}

# Syntax palettes ----------------------------------------------------------
SYNTAX = {
    "darkplus": {"kw": "#569cd6", "str": "#ce9178", "num": "#b5cea8", "com": "#6a9955", "fn": "#dcdcaa", "op": "#d4d4d4", "type": "#4ec9b0", "fg": "#d4d4d4"},
    "monokai": {"kw": "#f92672", "str": "#e6db74", "num": "#ae81ff", "com": "#75715e", "fn": "#a6e22e", "op": "#f8f8f2", "type": "#66d9ef", "fg": "#f8f8f2"},
    "dracula": {"kw": "#ff79c6", "str": "#f1fa8c", "num": "#bd93f9", "com": "#6272a4", "fn": "#50fa7b", "op": "#f8f8f2", "type": "#8be9fd", "fg": "#f8f8f2"},
    "github": {"kw": "#cf222e", "str": "#0a3069", "num": "#0550ae", "com": "#6e7781", "fn": "#8250df", "op": "#1f2328", "type": "#953800", "fg": "#1f2328"},
    "solarized": {"kw": "#859900", "str": "#2aa198", "num": "#d33682", "com": "#93a1a1", "fn": "#268bd2", "op": "#586e75", "type": "#b58900", "fg": "#586e75"},
    "xcode": {"kw": "#9b2393", "str": "#c41a16", "num": "#1c00cf", "com": "#5d6c79", "fn": "#326d74", "op": "#000000", "type": "#0b4f79", "fg": "#000000"},
    "mono": {"kw": "inherit", "str": "inherit", "num": "inherit", "com": "inherit", "fn": "inherit", "op": "inherit", "type": "inherit", "fg": "inherit"},
}
DARK_SYNTAX = ["darkplus", "monokai", "dracula"]
LIGHT_SYNTAX = ["github", "solarized", "xcode"]

MONO_FONTS = {
    "menlo": "Menlo, monospace",
    "sfmono": "'SF Mono', SFMono-Regular, Menlo, monospace",
    "monaco": "Monaco, monospace",
    "courier": "'Courier New', Courier, monospace",
    "ptmono": "'PT Mono', Menlo, monospace",
    "andale": "'Andale Mono', Menlo, monospace",
}
UI_FONTS = {
    "system": "-apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif",
    "helvetica": "'Helvetica Neue', Helvetica, Arial, sans-serif",
    "avenir": "'Avenir Next', Avenir, Helvetica, sans-serif",
    "georgia": "Georgia, 'Times New Roman', serif",
}


def _cls(tt) -> str:
    if tt in Token.Comment or tt in Token.Comment.Single:
        return "com"
    if tt in Token.Keyword:
        return "type" if tt in Token.Keyword.Type else "kw"
    if tt in Token.Literal.String:
        return "str"
    if tt in Token.Literal.Number:
        return "num"
    if tt in Token.Name.Function or tt in Token.Name.Class:
        return "fn"
    if tt in Token.Name.Builtin or tt in Token.Name.Class:
        return "type"
    if tt in Token.Operator or tt in Token.Punctuation:
        return "op"
    return ""


def highlight_lines(code: str, lang: str) -> list[str]:
    """Return one HTML fragment per source line (spans with syntax classes)."""
    lexer = get_lexer_by_name(LEXER.get(lang, "text"), stripnl=False, ensurenl=False, tabsize=4)
    lines, cur = [], []
    for tt, val in lex(code, lexer):
        parts = val.split("\n")
        for i, p in enumerate(parts):
            if i > 0:
                lines.append("".join(cur)); cur = []
            if p:
                c = _cls(tt)
                cur.append(f'<span class="sx-{c}">{esc(p)}</span>' if c else esc(p))
    lines.append("".join(cur))
    src_lines = code.split("\n")
    # pygments may drop a trailing empty line; pad to source length
    while len(lines) < len(src_lines):
        lines.append("")
    return lines[: len(src_lines)]


def syntax_css(palette: str, scope: str = ".code") -> str:
    p = SYNTAX[palette]
    return "\n".join(f"{scope} .sx-{k} {{ color: {v}; }}" for k, v in p.items() if k != "fg") + f"\n{scope} {{ color: {p['fg']}; }}"


def code_block(code: str, lang: str, *, rid: str, order: int, font: str, px: int, palette: str,
               start_ln: int = 1, gutter: bool = True, highlight_ln: int | None = None,
               height_px: int | None = None, width_css: str = "100%", tab: str = "    ",
               diag: dict | None = None, extra_style: str = "", rtype: str = "code_editor",
               line_height: float = 1.5, sel_color: str = "rgba(120,160,255,.18)", gutter_color: str = "#858585",
               diff_marks: dict | None = None) -> str:
    """Render a code editor block. diag: {line_no: message} draws squiggles + inline messages.
    diff_marks: {line_no: '+'|'-'} colours diff lines (the +/- sign is part of the code text)."""
    code = code.replace("\t", tab)
    frags = highlight_lines(code, lang)
    rows = []
    for i, frag in enumerate(frags):
        ln = start_ln + i
        bg = ""
        if highlight_ln == ln:
            bg = f"background:{sel_color};"
        if diff_marks and ln in diff_marks:
            bg = "background:rgba(46,160,67,.22);" if diff_marks[ln] == "+" else "background:rgba(248,81,73,.22);"
        g = f'<span class="gt gt-gutter" data-kind="gutter" style="color:{gutter_color}">{ln}</span>' if gutter else ""
        squig = ""
        if diag and ln in diag:
            squig = f'<span class="gt diag-msg" data-kind="diagnostic">{esc(diag[ln])}</span>'
        rows.append(
            f'<div class="crow" style="{bg}">{g}<div class="gt gt-code{" squiggle" if diag and ln in diag else ""}" data-kind="code" data-ln="{ln}">{frag if frag else ""}</div>{squig}</div>'
        )
    h = f"height:{height_px}px;" if height_px else ""
    return (
        f'<div class="gt-region code" data-rid="{rid}" data-rtype="{rtype}" data-order="{order}" data-lang="{lang}" '
        f'style="font-family:{MONO_FONTS[font]};font-size:{px}px;line-height:{line_height};{h}width:{width_css};overflow:hidden;position:relative;{extra_style}">'
        + "".join(rows) + "</div>"
    )


BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 100%; height: 100%; overflow: hidden; }
body { -webkit-font-smoothing: antialiased; }
.code .crow { display: flex; white-space: pre; align-items: baseline; min-height: 1.5em; }
.code .gt-gutter { display: inline-block; min-width: 3.2em; padding-right: 1.2em; text-align: right; flex: none; user-select: none; }
.code .gt-code { white-space: pre; flex: none; }
.code .squiggle { text-decoration: underline wavy #f14c4c; text-decoration-skip-ink: none; text-underline-offset: 3px; }
.code .diag-msg { margin-left: 2.5em; font-style: italic; opacity: .85; color: #f14c4c; white-space: pre; flex: none; }
.cursor::after { content: ''; display: inline-block; width: 2px; height: 1.1em; background: currentColor; vertical-align: text-bottom; }
"""

# Extract ground truth from the rendered DOM. Returns per-element text, char-level
# visibility (clip + occlusion), region boxes, and unmarked visible text for validation.
GT_EXTRACT_JS = r"""
() => {
  const dpr = window.devicePixelRatio || 1;
  const vw = window.innerWidth, vh = window.innerHeight;
  function clipRect(el) {
    let r = {l: 0, t: 0, r: vw, b: vh};
    let p = el.parentElement;
    while (p && p !== document.documentElement) {
      const cs = getComputedStyle(p);
      if (cs.overflow !== 'visible' || cs.overflowX !== 'visible' || cs.overflowY !== 'visible') {
        const b = p.getBoundingClientRect();
        r = {l: Math.max(r.l, b.left), t: Math.max(r.t, b.top), r: Math.min(r.r, b.right), b: Math.min(r.b, b.bottom)};
      }
      p = p.parentElement;
    }
    return r;
  }
  function charVis(el) {
    // returns array of {ch, state} state: 2 visible, 1 clipped(partial), 0 hidden
    const out = [];
    const clip = clipRect(el);
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    let node;
    while ((node = walker.nextNode())) {
      const s = node.textContent;
      for (let i = 0; i < s.length; i++) {
        const ch = s[i];
        range.setStart(node, i); range.setEnd(node, i + 1);
        const rects = range.getClientRects();
        if (!rects.length) { out.push({ch, st: -1}); continue; }
        const b = rects[0];
        if (b.width <= 0.01 || /\s/.test(ch)) { out.push({ch, st: -1, x: b.left, y: b.top}); continue; }
        const il = Math.max(b.left, clip.l), it = Math.max(b.top, clip.t), ir = Math.min(b.right, clip.r), ib = Math.min(b.bottom, clip.b);
        const area = Math.max(0, ir - il) * Math.max(0, ib - it);
        const full = b.width * b.height;
        let st = 0;
        if (area > 0) {
          const cx = (il + ir) / 2, cy = (it + ib) / 2;
          const hit = document.elementFromPoint(cx, cy);
          const ok = hit && (hit === el || el.contains(hit) || hit.contains(el) && hit.closest('.gt') === el);
          if (!ok) st = 0; else st = (area / full > 0.72) ? 2 : 1;
          // partial occlusion: check glyph top & bottom for overlapping windows
          if (st === 2) {
            const h1 = document.elementFromPoint(cx, b.top + b.height * 0.15), h2 = document.elementFromPoint(cx, b.top + b.height * 0.85);
            const ok1 = h1 && (h1 === el || el.contains(h1)), ok2 = h2 && (h2 === el || el.contains(h2));
            if (!ok1 || !ok2) st = 1;
          }
        }
        out.push({ch, st, x: b.left, y: b.top, r: b.right, btm: b.bottom});
      }
    }
    // whitespace inherits visibility from neighbours (visible if both sides visible)
    for (let i = 0; i < out.length; i++) {
      if (out[i].st !== -1) continue;
      let a = -1, z = -1;
      for (let j = i - 1; j >= 0; j--) if (out[j].st !== -1) { a = out[j].st; break; }
      for (let j = i + 1; j < out.length; j++) if (out[j].st !== -1) { z = out[j].st; break; }
      out[i].st = (a === -1 && z === -1) ? 0 : Math.min(a === -1 ? z : a, z === -1 ? a : z);
      out[i].ws = true;
    }
    return out;
  }
  function visBox(cv) {
    let l = 1e9, t = 1e9, r = -1e9, b = -1e9, any = false;
    for (const c of cv) if (c.st >= 1 && !c.ws && c.x !== undefined) { any = true; l = Math.min(l, c.x); t = Math.min(t, c.y); r = Math.max(r, c.r); b = Math.max(b, c.btm); }
    if (!any) return null;
    return [l * dpr, t * dpr, r * dpr, b * dpr].map(v => Math.round(v * 10) / 10);
  }
  const elems = [];
  document.querySelectorAll('.gt').forEach((el, idx) => {
    if (el.parentElement && el.parentElement.closest('.gt')) return; // nested gt: parent owns text
    const cv = charVis(el);
    const text = cv.map(c => c.ch).join('');
    const nonws = cv.filter(c => !c.ws && c.st !== -1);
    const nvis = nonws.filter(c => c.st === 2).length, npart = nonws.filter(c => c.st === 1).length;
    let state = 'hidden';
    if (nonws.length === 0) state = (text.trim() === '' ? 'empty' : 'hidden');
    else if (nvis === nonws.length) state = 'full';
    else if (nvis + npart > 0) state = 'partial';
    // visible prefix/subsequence text (for horizontally clipped lines)
    const visText = cv.filter(c => c.st === 2).map(c => c.ch).join('');
    const region = el.closest('.gt-region');
    elems.push({
      idx, kind: el.dataset.kind || 'text', ln: el.dataset.ln ? parseInt(el.dataset.ln) : null,
      cell: el.dataset.cell || null, node: el.dataset.node || null, field: el.dataset.field || null,
      rid: region ? region.dataset.rid : null, text, vis_text: visText, state, bbox: visBox(cv),
      n_chars: nonws.length, n_vis: nvis, n_part: npart,
    });
  });
  const regions = [];
  document.querySelectorAll('.gt-region').forEach(el => {
    const b = el.getBoundingClientRect(), c = clipRect(el);
    const l = Math.max(b.left, c.l, 0), t = Math.max(b.top, c.t, 0), r = Math.min(b.right, c.r, vw), bt = Math.min(b.bottom, c.b, vh);
    const visible = r > l && bt > t;
    regions.push({rid: el.dataset.rid, rtype: el.dataset.rtype, order: parseInt(el.dataset.order || '0'), lang: el.dataset.lang || null,
      bbox: visible ? [l * dpr, t * dpr, r * dpr, bt * dpr].map(v => Math.round(v)) : null,
      overflow_hidden: (el.scrollHeight > el.clientHeight + 2) || (el.scrollWidth > el.clientWidth + 2)});
  });
  // validation: visible text outside any .gt
  const unmarked = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    const t = n.textContent.trim();
    if (!t) continue;
    const pe = n.parentElement;
    if (pe.closest('.gt') || pe.closest('style') || pe.closest('script') || pe.closest('.nogt')) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    const b = r.getBoundingClientRect();
    if (b.width > 0 && b.bottom > 0 && b.top < vh && b.right > 0 && b.left < vw) unmarked.push(t.slice(0, 60));
  }
  return {dpr, vw, vh, elems, regions, unmarked};
}
"""
