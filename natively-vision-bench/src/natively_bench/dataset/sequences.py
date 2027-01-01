"""Persistent-screen sequences (30-60 frames) built by mutating frozen fixture HTML in the browser.

Frame operations: same (duplicate frame), caret (blinking caret, pixels change, text does not),
symbol (exactly one operator/digit changes in one code line), type (characters appended to a
line), scroll (code pane scrolls), overlay_on/off (toast covers part of the screen), append
(terminal gets a new line). Ground truth for every frame is re-extracted from the live DOM with
the same visibility-aware extractor used for the main dataset, so a frame's labels describe
exactly what is visible. Each frame records whether visible text changed vs the previous frame.
"""
from __future__ import annotations
import hashlib, io, json, random, time
from pathlib import Path

from ..paths import DATASET, GT_DIR, IMAGES
from .html import GT_EXTRACT_JS

SEQ_DIR = DATASET / "sequences"

OPS_JS = r"""
(op) => {
  const region = document.querySelector('.gt-region.code') || document.querySelector('.gt-region[data-rtype="terminal"]') || document.querySelector('.gt-region');
  const line = (ln) => document.querySelector(`.gt-code[data-ln="${ln}"]`);
  if (op.type === 'symbol') {
    const el = line(op.ln); if (!el) return 'no line ' + op.ln;
    // match across syntax-highlight spans: concatenate text nodes, then splice the replacement
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const nodes = []; let n, full = '';
    while ((n = w.nextNode())) { nodes.push([n, full.length]); full += n.data; }
    let i = -1, from = 0;
    for (let k = 0; k <= (op.nth || 0); k++) { i = full.indexOf(op.from, from); if (i < 0) break; from = i + 1; }
    if (i < 0) return 'not found ' + op.from + ' in ' + full;
    const end = i + op.from.length; let placed = false;
    for (const [node, off] of nodes) {
      const a = Math.max(i, off), b = Math.min(end, off + node.data.length);
      if (a >= b) continue;
      const rep = placed ? '' : op.to; placed = true;
      node.data = node.data.slice(0, a - off) + rep + node.data.slice(b - off);
    }
    return 'ok';
  }
  if (op.type === 'type') {
    const el = line(op.ln); if (!el) return 'no line';
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let n, last = null;
    while ((n = w.nextNode())) last = n;
    if (last) last.data = last.data + op.text; else el.textContent = op.text;
    return 'ok';
  }
  if (op.type === 'scroll') {
    // editor-style scroll: translate the line container inside the clipped code region
    const off = (parseFloat(region.dataset.nvbScroll || '0')) + op.px; region.dataset.nvbScroll = off;
    for (const ch of region.children) { ch.style.transform = `translateY(${-off}px)`; }
    return 'ok:' + off;
  }
  if (op.type === 'caret') {
    let c = document.getElementById('nvb-caret');
    if (!c) {
      const el = line(op.ln) || region; const r = el.getBoundingClientRect();
      c = document.createElement('div'); c.id = 'nvb-caret';
      c.style.cssText = `position:fixed;left:${r.left + 40}px;top:${r.top}px;width:2px;height:${r.height}px;background:#528bff;z-index:9`;
      document.body.appendChild(c);
    } else { c.style.display = c.style.display === 'none' ? 'block' : 'none'; }
    return 'ok';
  }
  if (op.type === 'overlay_on') {
    const d = document.createElement('div'); d.id = 'nvb-toast';
    d.style.cssText = 'position:fixed;right:24px;top:72px;width:360px;padding:14px 16px;background:#1f2430;color:#e6e6e6;font:14px -apple-system,Segoe UI,sans-serif;border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.35);z-index:50';
    d.innerHTML = '<div class="gt" data-kind="ui_label" style="font-weight:600">' + op.title + '</div><div class="gt" data-kind="ui_label">' + op.body + '</div>';
    document.body.appendChild(d); return 'ok';
  }
  if (op.type === 'overlay_off') { const d = document.getElementById('nvb-toast'); if (d) d.remove(); return 'ok'; }
  if (op.type === 'append') {
    const lines = region.querySelectorAll('.gt[data-kind="terminal"]');
    const last = lines[lines.length - 1]; if (!last) return 'no terminal';
    const n = last.cloneNode(false); n.textContent = op.text; last.parentNode.appendChild(n);
    region.scrollTop = region.scrollHeight; return 'ok';
  }
  return 'same';
}
"""


def _code_lines(gt):
    return [l for cb in gt["code_blocks"] for l in cb["lines"] if l["state"] == "full" and l["text"].strip()]


def plan_sequences():
    """Deterministic op lists. 'symbol' ops are chosen from operators/digits present on visible lines."""
    seqs = []
    rng = random.Random(20261122)
    # 1) the user-fixture replica: idle frames, caret blinks, the three single-operator edits on line 6
    fmp = [{"type": "same"}] * 6 + [{"type": "caret", "ln": 6}, {"type": "caret", "ln": 6}] * 3 + \
          [{"type": "symbol", "ln": 6, "from": "!=", "to": "=="}] + [{"type": "same"}] * 4 + \
          [{"type": "symbol", "ln": 6, "from": "==", "to": "!="}] + [{"type": "same"}] * 3 + \
          [{"type": "symbol", "ln": 6, "from": "<=", "to": "<"}] + [{"type": "caret", "ln": 6}] * 4 + \
          [{"type": "symbol", "ln": 6, "from": "&&", "to": "||"}] + [{"type": "same"}] * 3 + \
          [{"type": "overlay_on", "title": "Run complete", "body": "Case 1 passed in 4 ms"}, {"type": "same"}, {"type": "same"}, {"type": "overlay_off"}] + \
          [{"type": "symbol", "ln": 20, "from": "1", "to": "2"}] + [{"type": "same"}] * 3
    seqs.append({"id": "seq_fmp_edits", "base": "cc_fmp_base", "ops": fmp})
    # 2) IDE: typing + one-digit edit + scroll
    for base, sid in (("ide_001", "seq_ide_type_scroll"), ("ide_006", "seq_ide_scroll_symbol")):
        g = json.loads((GT_DIR / f"{base}.json").read_text())
        cl = _code_lines(g)
        ln = cl[min(3, len(cl) - 1)]["ln"]
        sym = None
        for l in cl:
            for a, b in (("==", "!="), ("<=", "<"), (">=", ">"), ("+", "-"), ("&&", "||")):
                if a in l["text"]:
                    sym = (l["ln"], a, b); break
            if sym:
                break
        ops = [{"type": "same"}] * 5 + [{"type": "caret", "ln": ln}] * 4
        ops += [{"type": "type", "ln": ln, "text": ch} for ch in "  // TODO"]
        if sym:
            ops += [{"type": "same"}] * 3 + [{"type": "symbol", "ln": sym[0], "from": sym[1], "to": sym[2]}] + [{"type": "same"}] * 3
        ops += [{"type": "scroll", "px": 18}] * 4 + [{"type": "same"}] * 3 + [{"type": "scroll", "px": 54}] + [{"type": "same"}] * 4
        ops += [{"type": "overlay_on", "title": "Indexing", "body": "Scanning 1,204 files"}] + [{"type": "same"}] * 3 + [{"type": "overlay_off"}]
        seqs.append({"id": sid, "base": base, "ops": ops})
    # 3) terminal: appended log lines + idle
    t_ops = [{"type": "same"}] * 4
    for k in range(10):
        t_ops += [{"type": "append", "text": f"[{k:02d}] step {k + 1}/10 ok ({rng.randint(3, 99)} ms)"}] + [{"type": "same"}] * rng.randint(0, 2)
    t_ops += [{"type": "append", "text": "FAILED tests/test_cache.py::test_ttl - assert 59 == 60"}] + [{"type": "same"}] * 5
    seqs.append({"id": "seq_term_append", "base": "term_022", "ops": t_ops})
    # 4) document: long idle stretch with one overlay (duplicate-frame savings)
    seqs.append({"id": "seq_doc_idle", "base": "docu_014", "ops": [{"type": "same"}] * 25 + [{"type": "overlay_on", "title": "Meeting starts in 1 min", "body": "Design review · Room 4"}] +
                 [{"type": "same"}] * 4 + [{"type": "overlay_off"}] + [{"type": "same"}] * 4})
    return seqs


def _frame_gt(dom):
    els = [e for e in dom["elems"] if e["state"] in ("full", "partial") and (e.get("vis_text") or "").strip()]
    return {"elems": [{k: e.get(k) for k in ("kind", "ln", "text", "vis_text", "state", "bbox")} for e in els],
            "text_lines": [e["vis_text"] for e in els],
            "code_lines": [{"ln": e.get("ln"), "text": e["text"], "state": e["state"], "bbox": e["bbox"]} for e in els if e["kind"] == "code"]}


def build():
    from playwright.sync_api import sync_playwright
    from PIL import Image
    SEQ_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--font-render-hinting=none", "--disable-gpu"])
        for seq in plan_sequences():
            base = json.loads((GT_DIR / f"{seq['base']}.json").read_text())
            vp = base["render"]["viewport_css"] if "viewport_css" in (base.get("render") or {}) else None
            im0 = Image.open(IMAGES / f"{seq['base']}.png")
            dpr = base["image"].get("dpr") or 1
            vw, vh = (vp or [round(im0.width / dpr), round(im0.height / dpr)])
            ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dpr)
            page = ctx.new_page()
            page.set_content((GT_DIR / f"{seq['base']}.html").read_text(), wait_until="load")
            page.evaluate("document.fonts.ready.then(() => true)")
            out = SEQ_DIR / seq["id"]; out.mkdir(exist_ok=True)
            prev_text = None
            frames = []
            for k, op in enumerate([{"type": "same"}] + seq["ops"]):
                res = page.evaluate(OPS_JS, op)
                if not str(res).startswith("ok") and res != "same":
                    raise RuntimeError(f"{seq['id']} frame {k} op {op} failed: {res}")
                png = page.screenshot(type="png", full_page=False)
                dom = page.evaluate(GT_EXTRACT_JS)
                fg = _frame_gt(dom)
                (out / f"{k:03d}.png").write_bytes(png)
                text_sig = json.dumps(fg["text_lines"])
                frames.append({"k": k, "op": op, "sha256": hashlib.sha256(png).hexdigest(), "text_changed": prev_text is not None and text_sig != prev_text,
                               "critical": op["type"] == "symbol", "unmarked": len(dom["unmarked"])})
                (out / f"{k:03d}.json").write_text(json.dumps({**fg, "frame": frames[-1]}, ensure_ascii=False))
                prev_text = text_sig
            ctx.close()
            manifest.append({"id": seq["id"], "base": seq["base"], "n_frames": len(frames), "viewport": [vw, vh], "dpr": dpr,
                             "n_text_changes": sum(f["text_changed"] for f in frames), "n_symbol_edits": sum(f["critical"] for f in frames),
                             "n_exact_duplicates": sum(1 for a, b in zip(frames, frames[1:]) if a["sha256"] == b["sha256"]),
                             "unmarked_frames": sum(1 for f in frames if f["unmarked"]), "frames": frames})
        browser.close()
    (SEQ_DIR / "manifest.json").write_text(json.dumps(manifest, indent=1))
    for m in manifest:
        print(f"{m['id']}: {m['n_frames']} frames, {m['n_text_changes']} text changes, {m['n_symbol_edits']} one-symbol edits, "
              f"{m['n_exact_duplicates']} exact duplicates, unmarked frames {m['unmarked_frames']}")
    print(f"built in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    build()
