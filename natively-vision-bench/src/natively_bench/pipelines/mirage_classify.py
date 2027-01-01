"""Mirage constrained-form screen-type classification on screening-120. Run in the cactus venv from the lab root:
XDG_CACHE_HOME=$PWD/.data/xdg_cache CACTUS_TELEMETRY=0 DO_NOT_TRACK=1 .data/venvs/cactus/bin/python src/natively_bench/pipelines/mirage_classify.py"""
import json, sys, time, statistics as st
sys.path.insert(0, "src")
import cactus
from natively_bench.runner import load_manifest
from pathlib import Path
LAB = {"coding_challenge": "coding problem web page", "ide": "code editor", "terminal": "terminal", "diagram": "diagram",
       "math": "math equations", "document": "text document", "table": "table", "dashboard": "dashboard", "spreadsheet": "spreadsheet",
       "chat": "chat app", "code_diff": "code diff", "slide": "presentation slide", "empty": "empty screen", "multi_window": "several windows",
       "settings": "settings page", "meeting": "video meeting"}
coarse = {"coding_challenge": "code", "ide": "code", "terminal": "code", "code_diff": "code"}
m = cactus.Mirage()
man = load_manifest("screening")
form = {"screen": {"enum": list(LAB.values())}}
form2 = {"has_code": {"enum": ["yes", "no"]}}
rows = []
for x in man:
    img = str(Path("dataset") / x["image"])
    t = time.perf_counter(); o = m.describe(img, options={"form": form}); ms = (time.perf_counter() - t) * 1000
    pr = o["form"]["screen"]["probabilities"]; pred = max((k for k in pr if k != "-"), key=pr.get)
    t = time.perf_counter(); o2 = m.describe(img, options={"form": form2}); ms2 = (time.perf_counter() - t) * 1000
    p2 = o2["form"]["has_code"]["probabilities"]
    rows.append({"id": x["id"], "split": x["split"], "gt": x["screen_type"], "pred": pred, "p": pr[pred], "abstain": pr.get("-", 0), "ms": ms,
                 "has_code_gt": coarse.get(x["screen_type"]) == "code", "has_code_p": p2.get("yes", 0) / max(1e-9, p2.get("yes", 0) + p2.get("no", 0)), "ms2": ms2})
inv = {v: k for k, v in LAB.items()}
acc = st.mean(inv[r["pred"]] == r["gt"] for r in rows)
maj = max(st.mean(r["gt"] == g for r in rows) for g in LAB)
from collections import Counter
print(f"16-way screen type acc={acc:.3f} (majority-class baseline {maj:.3f}); p50 {st.median(r['ms'] for r in rows):.0f} ms; mean abstain prob {st.mean(r['abstain'] for r in rows):.2f}")
print("pred distribution:", Counter(r["pred"] for r in rows).most_common(6))
# has_code binary: AUROC
pos = [r["has_code_p"] for r in rows if r["has_code_gt"]]; neg = [r["has_code_p"] for r in rows if not r["has_code_gt"]]
auc = st.mean((p > n) + 0.5 * (p == n) for p in pos for n in neg)
acc2 = st.mean((r["has_code_p"] > 0.5) == r["has_code_gt"] for r in rows)
print(f"has-code yes/no: AUROC={auc:.3f} acc@0.5={acc2:.3f} (base rate {len(pos)/len(rows):.2f}); p50 {st.median(r['ms2'] for r in rows):.0f} ms")
Path("runs/main/pipelines").mkdir(parents=True, exist_ok=True)
Path("runs/main/pipelines/mirage_classify.json").write_text(json.dumps({"form_screen_type": form, "form_has_code": form2,
  "screen_type_acc": acc, "majority_baseline": maj, "has_code_auroc": auc, "has_code_acc": acc2, "n": len(rows),
  "p50_ms_screen": st.median(r['ms'] for r in rows), "p50_ms_has_code": st.median(r['ms2'] for r in rows), "rows": rows}, indent=1))
