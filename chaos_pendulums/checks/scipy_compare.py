# /// script
# requires-python = ">=3.11"
# dependencies = ["scipy==1.16.3", "numpy==2.3.5"]
# ///
"""Compare one pendulum with SciPy. Run: uv run checks/scipy_compare.py [SEED]

The equations are set up here as a 2x2 linear system and solved by NumPy, not
copied from pendulum.ail.
"""
import pathlib
import subprocess
import sys

import numpy as np
import scipy
from scipy.integrate import solve_ivp

seed = sys.argv[1] if len(sys.argv) > 1 else "7"
here = pathlib.Path(__file__).resolve().parent.parent
G = 9.81


def rate(_, y):
    a1, a2, w1, w2 = y
    s, c = np.sin(a1 - a2), np.cos(a1 - a2)
    mass = np.array([[2.0, c], [c, 1.0]])
    force = np.array([-w2 * w2 * s - 2 * G * np.sin(a1), w1 * w1 * s - G * np.sin(a2)])
    return np.concatenate([[w1, w2], np.linalg.solve(mass, force)])



def ailang_path(steps_per_frame):
    cmd = [here / "run.sh", "path", seed, "1800", str(steps_per_frame)]
    text = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    return np.array([[float(v) for v in line.split(",")] for line in text.split()[1:]])


rows = ailang_path(4)
t, ours = rows[:, 0], rows[:, 1:]
finer = {n: ailang_path(n)[:, 1:] for n in (8, 16)}


def scipy_path(tol):
    s = solve_ivp(rate, (0, t[-1]), ours[0], method="DOP853", t_eval=t, rtol=tol, atol=tol)
    assert s.success, s.message
    return s.y.T


def gap(a, b):
    return np.abs(a[:, :2] - b[:, :2]).max(axis=1)


def first_above(g, limit):
    over = np.nonzero(g > limit)[0]
    return f"{t[over[0]]:.2f} s" if len(over) else "never"


best, loose = scipy_path(3e-14), scipy_path(1e-12)
print(f"seed {seed}, start {ours[0]}, SciPy {scipy.__version__}, NumPy {np.__version__}")
print("largest angle difference in radians up to each time")
print("  time   AILANG and SciPy   SciPy with two tolerances")
for sec in (1, 2, 5, 10, 15, 20, 30):
    k = t <= sec + 1e-9
    print(f"{sec:4d} s   {gap(ours, best)[k].max():16.2e}   {gap(loose, best)[k].max():16.2e}")
for limit in (1e-6, 1e-3, 1e-1):
    print(f"above {limit:g}: AILANG and SciPy at {first_above(gap(ours, best), limit)}, SciPy with itself at {first_above(gap(loose, best), limit)}")
two = t <= 2 + 1e-9
gaps = [gap(a, best)[two].max() for a in (ours, finer[8], finer[16])]
print("largest difference in the first 2 s with 240, 480 and 960 steps a second:", ", ".join(f"{g:.2e}" for g in gaps))
print("each halving divides it by:", ", ".join(f"{a / b:.1f}" for a, b in zip(gaps, gaps[1:])))
