"""Hardware/runtime discovery -> sanitized hardware.json (no serials, UUIDs or user paths)."""
from __future__ import annotations
import json, os, platform, re, shutil, subprocess, sys, time
from pathlib import Path
from .paths import ROOT, DATA_ROOT
from . import telemetry

REDACT_KEYS = re.compile(r"serial|uuid|udid|provisioning|hardware uuid|user name|computer name|boot volume|secure", re.I)


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout
    except Exception as e:
        return f"<error {e}>"


def _profiler():
    out = _run(["system_profiler", "SPHardwareDataType", "SPSoftwareDataType", "SPDisplaysDataType", "-json"])
    try:
        data = json.loads(out)
    except Exception:
        return {}
    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items() if not REDACT_KEYS.search(k) and not REDACT_KEYS.search(str(v)[:0])}
        if isinstance(o, list):
            return [clean(x) for x in o]
        if isinstance(o, str) and ("/Users/" in o):
            return "<redacted-path>"
        return o
    data = clean(data)
    # remove known identifying fields explicitly
    for sec in data.get("SPHardwareDataType", []):
        for k in list(sec):
            if k in ("serial_number", "platform_UUID", "provisioning_UDID", "_name"):
                sec.pop(k, None)
    for sec in data.get("SPSoftwareDataType", []):
        for k in list(sec):
            if k in ("local_host_name", "user_name", "boot_volume", "kernel_version", "_name") or "uptime" in k:
                sec.pop(k, None)
    return data


def _version(cmd):
    out = _run(cmd)
    return out.strip().splitlines()[0][:200] if out.strip() else None


def collect() -> dict:
    sysctl = lambda k: _run(["sysctl", "-n", k]).strip()
    disk = {}
    for label, p in (("internal_root", "/"), ("data_root", str(DATA_ROOT))):
        try:
            u = shutil.disk_usage(p)
            disk[label] = {"total_gb": round(u.total / 1e9, 1), "free_gb": round(u.free / 1e9, 1)}
        except Exception:
            pass
    tools = {}
    for t, cmd in {
        "uv": ["uv", "--version"], "tesseract": ["tesseract", "--version"],
        "swift": ["swift", "--version"], "llama-server": ["llama-server", "--version"],
        "node": ["node", "--version"], "brew": ["brew", "--version"],
    }.items():
        if shutil.which(cmd[0]):
            out = subprocess.run(cmd, capture_output=True, text=True).stdout + subprocess.run(cmd, capture_output=True, text=True).stderr
            tools[t] = next((l for l in out.splitlines() if l.strip()), None)
    pythons = {}
    for p in ("python3", "python3.11", "python3.12", "python3.13"):
        w = shutil.which(p)
        if w:
            pythons[p] = _version([w, "--version"])
    metal = _run(["system_profiler", "SPDisplaysDataType"])
    mm = re.search(r"Metal Support:\s*(.+)", metal)
    gpu_cores = re.search(r"Total Number of Cores:\s*(\d+)", metal)
    hw = {
        "collected_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "machine": platform.machine(),
        "macos": {"product_version": _run(["sw_vers", "-productVersion"]).strip(), "build": _run(["sw_vers", "-buildVersion"]).strip()},
        "cpu_brand": sysctl("machdep.cpu.brand_string"),
        "cpu_cores_total": int(sysctl("hw.ncpu") or 0),
        "cpu_performance_cores": int(sysctl("hw.perflevel0.physicalcpu") or 0),
        "cpu_efficiency_cores": int(sysctl("hw.perflevel1.physicalcpu") or 0),
        "gpu_cores": int(gpu_cores.group(1)) if gpu_cores else None,
        "metal_support": mm.group(1).strip() if mm else None,
        "unified_memory_bytes": int(sysctl("hw.memsize") or 0),
        "unified_memory_gb": round(int(sysctl("hw.memsize") or 0) / 2**30, 1),
        "neural_engine": "present on Apple M4 (16-core per Apple spec); usage NOT measurable without elevated tools, never claimed",
        "disk": disk,
        "power_thermal": telemetry.power_state(),
        "memory_state": telemetry.memory_pressure(),
        "tools": tools,
        "pythons": pythons,
        "profiler": _profiler(),
        "notes": [
            "Sanitized: serial numbers, UUIDs, host/user names and user paths removed.",
            "Fanless MacBook Air: thermal throttling possible in sustained runs; pmset thermal notes logged per run.",
        ],
    }
    try:
        import importlib
        for mod in ("mlx", "onnxruntime", "torch"):
            pass
    except Exception:
        pass
    return hw


def main(out: str | None = None):
    hw = collect()
    out = Path(out or ROOT / "hardware.json")
    out.write_text(json.dumps(hw, indent=2))
    s = json.dumps(hw)
    assert "/Users/" not in s, "user path leaked into hardware.json"
    print(f"wrote {out}: {hw['cpu_brand']} {hw['unified_memory_gb']} GB, macOS {hw['macos']['product_version']}, "
          f"{hw['cpu_performance_cores']}P+{hw['cpu_efficiency_cores']}E CPU, GPU cores {hw['gpu_cores']}, power {hw['power_thermal']['power_source']}")
    return hw


if __name__ == "__main__":
    main(*sys.argv[1:])
