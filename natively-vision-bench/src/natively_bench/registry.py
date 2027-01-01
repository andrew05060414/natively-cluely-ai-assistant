"""Model registry (configs/models.yaml): families, exact revisions, licences, run configs, status."""
from __future__ import annotations
import yaml
from .paths import CONFIGS

def load_registry() -> dict:
    return yaml.safe_load((CONFIGS / "models.yaml").read_text())

def load_prompts() -> dict:
    return yaml.safe_load((CONFIGS / "prompts.yaml").read_text())

def config_by_id(reg: dict, cid: str) -> dict:
    for fam in reg["families"]:
        for c in fam.get("configs", []) or []:
            if c["id"] == cid:
                return {**{k: fam.get(k) for k in ("model_id", "revision", "license", "commercial_ok", "class", "cls", "group", "license_note")}, **c, "family": fam["id"]}
    raise KeyError(cid)

def all_configs(reg: dict):
    for fam in reg["families"]:
        for c in fam.get("configs", []) or []:
            yield config_by_id(reg, c["id"])

def prompt_text(cfg: dict, task: str) -> str | None:
    P = load_prompts()
    if cfg.get("prompt_override", {}).get(task) is not None:
        return cfg["prompt_override"][task]
    if task == "extract":
        return P["shared_extraction"]
    if task == "transcribe":
        v = cfg.get("vendor_prompt")
        return P["vendor"].get(v) if v and P["vendor"].get(v) is not None else P["transcription"]
    return None
