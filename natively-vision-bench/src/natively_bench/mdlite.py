"""Minimal, escape-first Markdown -> HTML for the dashboard (offline, no dependencies).

Supports headings, pipe tables, nested bullet lists (2-space indent), paragraphs, **bold**, _italic_ and `code`.
Everything is HTML-escaped BEFORE inline formatting is applied, so model output or file text can never inject markup.
"""
from __future__ import annotations
import html
import re


def _inline(s: str) -> str:
    s = html.escape(s, quote=False)
    parts = re.split(r"(`[^`]+`)", s)
    out = []
    for p in parts:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append(f"<code>{p[1:-1]}</code>")
        else:
            p = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", p)
            p = re.sub(r"(?<![\w*])_(?!_)(.+?)_(?![\w*])", r"<i>\1</i>", p)
            out.append(p)
    return "".join(out)


def _row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render(md: str, heading_offset: int = 1) -> str:
    lines = md.splitlines()
    out, i, para = [], 0, []

    def flush():
        if para:
            out.append("<p>" + " ".join(_inline(x) for x in para) + "</p>")
            para.clear()

    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            flush(); i += 1; continue
        m = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if m:
            flush()
            lvl = min(6, len(m.group(1)) + heading_offset)
            out.append(f"<h{lvl}>{_inline(m.group(2))}</h{lvl}>"); i += 1; continue
        if ln.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            flush()
            head = _row(ln); i += 2; body = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                body.append(_row(lines[i])); i += 1
            out.append("<div class=tw><table><thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table></div>")
            continue
        if re.match(r"^\s*[-*]\s+", ln):
            flush()
            depth = -1
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                ind = (len(lines[i]) - len(lines[i].lstrip())) // 2
                text = re.sub(r"^\s*[-*]\s+", "", lines[i])
                if ind > depth:
                    out.append("<ul>" * (ind - depth)); depth = ind
                elif ind < depth:
                    out.append("</li>" + "</ul></li>" * (depth - ind)); depth = ind
                else:
                    out.append("</li>")
                out.append("<li>" + _inline(text))
                i += 1
            out.append("</li>" + "</ul></li>" * depth + "</ul>")
            continue
        para.append(ln.strip()); i += 1
    flush()
    return "".join(out)
