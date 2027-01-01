"""Summary statistics: percentiles with explicit sample counts, cluster bootstrap CIs, paired diffs."""
from __future__ import annotations
import math, random


def pct(vals, q):
    v = sorted(x for x in vals if x is not None and not (isinstance(x, float) and math.isnan(x)))
    if not v:
        return None
    k = (len(v) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    return v[f] if f == c else v[f] + (v[c] - v[f]) * (k - f)


def latency_summary(vals: list[float]) -> dict:
    v = [x for x in vals if x is not None]
    if not v:
        return {"n": 0}
    return {"n": len(v), "p50": pct(v, .5), "p90": pct(v, .9), "p95": pct(v, .95), "p99": pct(v, .99), "mean": sum(v) / len(v), "max": max(v), "min": min(v),
            "p99_reliable": len(v) >= 100, "p95_reliable": len(v) >= 20}


def mean(v):
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None


def bootstrap_ci(values_by_cluster: dict, stat=mean, n_boot=1000, seed=0, alpha=0.05):
    """values_by_cluster: {cluster_id: [values]} (cluster = base fixture group)."""
    keys = [k for k, v in values_by_cluster.items() if v]
    if not keys:
        return (None, None, None)
    rng = random.Random(seed)
    flat = lambda ks: [x for k in ks for x in values_by_cluster[k] if x is not None]
    point = stat(flat(keys))
    sims = []
    for _ in range(n_boot):
        ks = [keys[rng.randrange(len(keys))] for _ in keys]
        s = stat(flat(ks))
        if s is not None:
            sims.append(s)
    sims.sort()
    if not sims:
        return (point, None, None)
    return (point, sims[int(alpha / 2 * len(sims))], sims[min(len(sims) - 1, int((1 - alpha / 2) * len(sims)))])


def paired_diff_ci(a: dict, b: dict, n_boot=1000, seed=0):
    """a, b: {cluster: value} for the same clusters. Returns mean(a-b) with bootstrap CI."""
    keys = [k for k in a if k in b and a[k] is not None and b[k] is not None]
    if not keys:
        return {"n": 0}
    d = {k: [a[k] - b[k]] for k in keys}
    p, lo, hi = bootstrap_ci(d, n_boot=n_boot, seed=seed)
    return {"n": len(keys), "mean_diff": p, "ci_lo": lo, "ci_hi": hi}


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None, None)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (p, max(0.0, c - h), min(1.0, c + h))
