"""System telemetry using unprivileged sources only (pmset, vm_stat, sysctl, psutil).

Nothing here needs sudo. GPU/ANE utilisation and energy are NOT available without
elevated permissions (powermetrics), so they are reported as unsupported.
"""
from __future__ import annotations
import re, subprocess, threading, time
from typing import Optional

try:
    import psutil
except Exception:  # pragma: no cover
    psutil = None


def _run(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""


def power_state() -> dict:
    out = _run(["pmset", "-g", "batt"])
    src = "unknown"
    m = re.search(r"Now drawing from '([^']+)'", out)
    if m:
        src = m.group(1)
    pct = re.search(r"(\d+)%;\s*([a-zA-Z ]+);", out)
    therm = _run(["pmset", "-g", "therm"])
    lowpower = _run(["pmset", "-g"])
    lp = re.search(r"lowpowermode\s+(\d)", lowpower)
    return {
        "power_source": src,
        "battery_pct": int(pct.group(1)) if pct else None,
        "battery_state": pct.group(2).strip() if pct else None,
        "thermal_note": " ".join(l.strip() for l in therm.splitlines() if l.strip())[:300],
        "thermal_warning": ("No thermal warning level has been recorded" not in therm) if therm else None,
        "performance_warning": ("No performance warning level has been recorded" not in therm) if therm else None,
        "low_power_mode": (lp.group(1) == "1") if lp else None,
    }


def swap_usage() -> dict:
    out = _run(["sysctl", "-n", "vm.swapusage"])
    vals = dict(re.findall(r"(total|used|free) = ([\d.]+)M", out))
    return {k: float(v) for k, v in vals.items()}


def memory_pressure() -> dict:
    out = _run(["memory_pressure", "-Q"])
    m = re.search(r"free percentage: (\d+)%", out)
    vm = _run(["vm_stat"])
    po = re.search(r"Pageouts:\s+(\d+)", vm)
    return {
        "free_pct": int(m.group(1)) if m else None,
        "pageouts": int(po.group(1)) if po else None,
        "swap_mb": swap_usage(),
    }


def snapshot() -> dict:
    d = {"t": time.time(), **power_state(), "memory": memory_pressure()}
    if psutil:
        d["cpu_percent_1s"] = psutil.cpu_percent(interval=None)
        d["load_avg"] = list(psutil.getloadavg())
    return d


class TreeRSSSampler:
    """Samples resident memory of a process tree in a background thread.

    Unified memory note: on Apple silicon, Metal buffers allocated by MLX/llama.cpp
    may or may not be counted in RSS depending on residency; we report RSS
    (and phys_footprint via `footprint` is not used because it needs entitlements
    for other processes). We never add a separate GPU number to RSS.
    """

    def __init__(self, pid: int, interval: float = 0.1):
        self.pid, self.interval = pid, interval
        self.peak = 0
        self.samples = 0
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True)

    def _tree_rss(self) -> int:
        if not psutil:
            return 0
        try:
            p = psutil.Process(self.pid)
            procs = [p] + p.children(recursive=True)
        except Exception:
            return 0
        tot = 0
        for q in procs:
            try:
                tot += q.memory_info().rss
            except Exception:
                pass
        return tot

    def _loop(self):
        while not self._stop.is_set():
            r = self._tree_rss()
            if r > self.peak:
                self.peak = r
            self.samples += 1
            self._stop.wait(self.interval)

    def start(self):
        self._t.start()
        return self

    def reset_peak(self):
        self.peak = self._tree_rss()

    def stop(self):
        self._stop.set()
        self._t.join(timeout=2)
        return self.peak
