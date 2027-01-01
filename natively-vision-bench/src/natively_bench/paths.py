import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = Path(os.environ.get("NVB_DATA_ROOT", ROOT / ".data")).resolve()
DATASET = ROOT / "dataset"
IMAGES = DATASET / "images"
GT_DIR = DATASET / "ground_truth"
USER_IMAGES = DATASET / "user_images"
RUNS = ROOT / "runs"
REPORTS = ROOT / "reports"
CONFIGS = ROOT / "configs"
SCHEMAS = ROOT / "schemas"
VENVS = DATA_ROOT / "venvs"
HF_HOME = DATA_ROOT / "hf_cache"
MODELS = DATA_ROOT / "models"
NATIVE = ROOT / "native"


def venv_python(name: str) -> str:
    return str(VENVS / name / "bin" / "python")


def child_env(extra: dict | None = None) -> dict:
    env = dict(os.environ)
    env.setdefault("HF_HOME", str(HF_HOME))
    env.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    env.setdefault("HF_HUB_DISABLE_XET", "1")  # xet transfer failed mid-download on this network (2026-11-23)
    env.setdefault("TOKENIZERS_PARALLELISM", "false")
    # third-party SDK telemetry off (cactus-compute sends anonymous usage counts by default)
    env["CACTUS_TELEMETRY"] = "0"
    env["DO_NOT_TRACK"] = "1"
    env.setdefault("XDG_CACHE_HOME", str(DATA_ROOT / "xdg_cache"))
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if extra:
        env.update(extra)
    return env
