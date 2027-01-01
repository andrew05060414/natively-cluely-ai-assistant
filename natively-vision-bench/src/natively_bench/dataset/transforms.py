"""Controlled degradations on a fixed subset (60 base images x 4 variants). Clean originals kept.
Variants inherit the base fixture's split. Coordinates: only 'down50' changes geometry (x0.5);
ground-truth boxes are scaled accordingly. Readability is estimated from the effective
code font height (px * dpr * scale); <7 px is flagged likely_unreadable (not asserted)."""
from __future__ import annotations
import io, json, random, hashlib
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance
from ..paths import DATASET, IMAGES, GT_DIR

VARIANTS = {
    "jpeg35": {"op": "jpeg", "quality": 35},
    "blur12": {"op": "gaussian_blur", "radius": 1.2},
    "down50": {"op": "downscale", "factor": 0.5, "resample": "bicubic"},
    "faint": {"op": "contrast", "factor": 0.45},
}


def apply(im: Image.Image, spec: dict) -> Image.Image:
    im = im.convert("RGB")
    if spec["op"] == "jpeg":
        b = io.BytesIO(); im.save(b, "JPEG", quality=spec["quality"]); return Image.open(io.BytesIO(b.getvalue())).convert("RGB")
    if spec["op"] == "gaussian_blur":
        return im.filter(ImageFilter.GaussianBlur(spec["radius"]))
    if spec["op"] == "downscale":
        return im.resize((round(im.width * spec["factor"]), round(im.height * spec["factor"])), Image.BICUBIC)
    if spec["op"] == "contrast":
        return ImageEnhance.Contrast(im).enhance(spec["factor"])
    raise ValueError(spec)


def scale_boxes(o, f):
    if isinstance(o, dict):
        return {k: (([v[0] * f, v[1] * f, v[2] * f, v[3] * f] if v else v) if k == "bbox" else scale_boxes(v, f)) for k, v in o.items()}
    if isinstance(o, list):
        return [scale_boxes(x, f) for x in o]
    return o


def build(n_base=60, seed=7):
    man = [json.loads(l) for l in (DATASET / "manifest.jsonl").read_text().splitlines()]
    rng = random.Random(seed)
    code_heavy = [m for m in man if m["scenario"] in ("coding_challenge", "ide", "terminal")]
    other = [m for m in man if m["scenario"] not in ("coding_challenge", "ide", "terminal")]
    base = rng.sample(code_heavy, 40) + rng.sample(other, n_base - 40)
    rows = []
    for m in base:
        im = Image.open(IMAGES / f"{m['id']}.png")
        g = json.loads((GT_DIR / f"{m['id']}.json").read_text())
        for vname, spec in VARIANTS.items():
            vid = f"{m['id']}__{vname}"
            out = apply(im, spec)
            ext = "jpg" if spec["op"] == "jpeg" else "png"
            b = io.BytesIO(); out.save(b, "JPEG" if ext == "jpg" else "PNG", **({"quality": spec["quality"]} if ext == "jpg" else {}))
            data = b.getvalue(); (IMAGES / f"{vid}.{ext}").write_bytes(data)
            f = spec.get("factor", 1.0) if spec["op"] == "downscale" else 1.0
            vg = scale_boxes(g, f) if f != 1.0 else json.loads(json.dumps(g))
            px = (g["render"].get("code_px") or 14) * g["image"]["dpr"] * f
            vg.update(id=vid, base_id=m["id"], variant=vname, transform=spec,
                      image={**g["image"], "file": f"{vid}.{ext}", "width": out.width, "height": out.height, "sha256": hashlib.sha256(data).hexdigest()},
                      readability={"effective_code_px": px, "likely_unreadable": px < 7 or (spec["op"] == "gaussian_blur" and px < 11)},
                      coordinate_scale=f)
            (GT_DIR / f"{vid}.json").write_text(json.dumps(vg, ensure_ascii=False))
            rows.append({**m, "id": vid, "base_id": m["id"], "variant": vname, "image": f"images/{vid}.{ext}", "sha256": vg["image"]["sha256"],
                         "width": out.width, "height": out.height, "sets": ["variants"], "transform": spec, "likely_unreadable": vg["readability"]["likely_unreadable"]})
    (DATASET / "variants_manifest.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    print(f"variants: {len(rows)} images from {len(base)} base fixtures")


if __name__ == "__main__":
    build()
