# /// script
# requires-python = "==3.13.*"
# dependencies = ["pandas==2.3.3", "scipy==1.16.3", "numpy==2.3.5"]
# ///
"""Recompute the report's numbers from the CSV files with pandas and scipy, and compare with stats.json.

Run from benchmark_report/ after ./run.sh:  uv run --no-project checks/compare.py
"""
import json, platform, sys
import numpy as np, pandas as pd, scipy
from scipy import stats

TOL = 1e-9
out = sys.argv[1] if len(sys.argv) > 1 else "out/clean"
ours = json.load(open(f"{out}/stats.json"))
r = pd.read_csv(f"{out}/results.csv")
t = pd.read_csv(f"{out}/tasks.csv")
worst, bad, n = {}, [], 0

def check(kind, name, mine, ref):
    global n
    n += 1
    err = abs(mine - ref)
    worst[kind] = max(worst.get(kind, 0.0), err)
    if not err <= TOL:
        bad.append((kind, name, mine, ref))

def gap(kind, name, g, f):
    d = (f.ailang - f.python).round(9)
    check(f"{kind} tasks", name, g["tasks"], len(f))
    check(f"{kind} differing", name, g["differing"], int((d != 0).sum()))
    check(f"{kind} AILANG rate", name, g["ailang"], f.ailang.mean())
    check(f"{kind} Python rate", name, g["python"], f.python.mean())
    check(f"{kind} difference", name, g["diff"], (f.ailang - f.python).mean())
    p = stats.wilcoxon(d, zero_method="wilcox", correction=True, method="approx").pvalue
    check(f"{kind} Wilcoxon p", name, g["p"], p)
    # A different random generator: compare interval ends loosely and only report them.
    b = stats.bootstrap((d.to_numpy(),), np.mean, n_resamples=20000, method="percentile", rng=np.random.default_rng(1)).confidence_interval
    ci.append(max(abs(b.low - g["lo"]), abs(b.high - g["hi"])))
    return p

ci = []
w = r.pivot(index=["benchmark_id", "model"], columns="language", values="pass_rate").dropna().reset_index()
check("pairs", "", ours["pairs"], len(w))
gap("overall", "", ours["overall"], w.groupby("benchmark_id")[["ailang", "python"]].mean())
big = {m: f for m, f in w.groupby("model") if len(f) >= 20}
assert sorted(big) == [m["model"] for m in ours["models"]], "different setups"
ps = [gap("setup", m["model"], m, big[m["model"]]) for m in ours["models"]]
for m, q in zip(ours["models"], stats.false_discovery_control(ps, method="bh")):
    check("setup adjusted p", m["model"], m["q"], q)
k = r.merge(w[["benchmark_id", "model"]]).groupby(["model", "language"]).runs.sum()
for m in ours["models"]:
    for lang in ("ailang", "python"):
        check("setup runs", m["model"], m[f"runs_{lang}"], k[m["model"], lang])
b = t.dropna(subset=["ailang", "python"])
for s in ours["tokens"]:
    x = b[s["language"]]
    for key, ref in dict(count=len(x), min=x.min(), q25=x.quantile(.25), median=x.median(), q75=x.quantile(.75), max=x.max(), mean=x.mean(), sd=x.std()).items():
        check("tokens", f'{s["language"]} {key}', s[key], ref)
check("tokens Spearman", "", ours["token_spearman"], stats.spearmanr(b.ailang, b.python).statistic)

print(f"Python {platform.python_version()}, pandas {pd.__version__}, scipy {scipy.__version__}, numpy {np.__version__}")
for kind, e in worst.items():
    print(f"{kind:24} largest error {e:.2e}")
print(f"bootstrap interval ends    largest gap {max(ci):.4f} (different random numbers, not a pass/fail check)")
for x in bad:
    print("DIFFERS", *x)
print(f"{n - len(bad)} of {n} values agree within {TOL}")
sys.exit(bool(bad))
