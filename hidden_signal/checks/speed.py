# /// script
# requires-python = "==3.13.*"
# dependencies = ["numpy==2.3.5", "scipy==1.16.3"]
# ///
"""Time each stage in AILANG (AILANG_COMPILE off and on), plain Python and NumPy/SciPy. Milliseconds per call.

uv run --no-project checks/speed.py [ROUNDS]     best of ROUNDS, default 3, taking turns

Plain Python runs the same algorithm as the AILANG package, line for line in spirit. NumPy/SciPy does the
same job its own way (compiled C). A dash means there is no fair counterpart.
"""
import math, os, random, struct, subprocess, sys, time, zlib
from pathlib import Path
import numpy as np
from scipy import integrate, optimize, signal
sys.path.insert(0, str(Path(__file__).parent))
from compare import curve, rbj

HERE = Path(__file__).resolve().parent.parent
N, DT = 2048, 1 / 64
T = np.arange(N) * DT
SETTINGS = (1.37, 0.03, 2.23, 40.0, 1.0, -2.0)
W0, WD = 2 * math.pi * SETTINGS[0], 2 * math.pi * SETTINGS[2]
Y = curve(T, *SETTINGS) + 0.5 * np.random.default_rng(1).standard_normal(N)
YS = Y.tolist()


def py_noise():
    r = random.Random(1)
    return [math.sqrt(-2 * math.log(1 - r.random())) * math.cos(2 * math.pi * r.random()) for _ in range(N)]


def rhs(t, y):
    return [y[1], 40.0 * math.cos(WD * t) - 0.06 * W0 * y[1] - W0 * W0 * y[0]]


def py_ode():
    h, y, out = DT / 4, [1.0, -2.0], [1.0]
    for i in range((N - 1) * 4):
        t = i * h
        k1 = rhs(t, y)
        k2 = rhs(t + h / 2, [a + h / 2 * b for a, b in zip(y, k1)])
        k3 = rhs(t + h / 2, [a + h / 2 * b for a, b in zip(y, k2)])
        k4 = rhs(t + h, [a + h * b for a, b in zip(y, k3)])
        y = [a + h / 6 * (p + 2 * q + 2 * r + s) for a, p, q, r, s in zip(y, k1, k2, k3, k4)]
        if i % 4 == 3:
            out.append(y[0])
    return out


LOW, LOW_A = rbj("low", 4.0, 64.0, 0.7071)


def py_filter():
    b0, b1, b2 = (LOW / LOW_A[0]).tolist()
    _, a1, a2 = (LOW_A / LOW_A[0]).tolist()
    z1 = z2 = 0.0
    out = []
    for x in YS:
        y = b0 * x + z1
        z1, z2 = b1 * x - a1 * y + z2, b2 * x - a2 * y
        out.append(y)
    return out


def py_fft(x):
    n, bits = len(x), len(x).bit_length() - 1
    a = [x[int(format(i, f"0{bits}b")[::-1], 2)] for i in range(n)]
    size = 2
    while size <= n:
        half, step = size // 2, -2 * math.pi / size
        for base in range(0, n, size):
            for j in range(half):
                w = complex(math.cos(step * j), math.sin(step * j))
                u, v = a[base + j], w * a[base + j + half]
                a[base + j], a[base + j + half] = u + v, u - v
        size *= 2
    return a


HANN = np.hanning(256)


def py_spectrogram():
    w = HANN.tolist()
    return [[abs(z) ** 2 for z in py_fft([a * b for a, b in zip(YS[i:i + 256], w)] + [0.0] * 768)[:513]]
            for i in range(0, N - 255, 16)]


def np_spectrogram():
    return np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(Y, 256)[::16] * HANN, 1024)) ** 2


def py_misfit():
    total = 0.0
    decay, wr = 0.03 * W0, W0 * math.sqrt(1 - 0.03**2)
    for i, y in enumerate(YS):
        t = i * DT
        x = math.exp(-decay * t) * (math.cos(wr * t) + math.sin(wr * t)) + 0.3 * math.cos(WD * t) + 0.1 * math.sin(WD * t)
        total += (y - x) ** 2
    return total


def np_fit():
    return optimize.curve_fit(curve, T, Y, (1.365, 0.0326, 2.231, 38.7, 1.01, -3.4), x_scale="jac", method="trf")


def np_png():
    rows = np.full((560, 1000, 4), 255, np.uint8)
    raw = np.insert(rows.reshape(560, 4000), 0, 0, axis=1).tobytes()
    body = zlib.compress(raw, 6)
    return struct.pack(">I", zlib.crc32(b"IDAT" + body)) + body


def py_autocorr():
    m = sum(YS) / N
    c = [y - m for y in YS]
    return sum(a * b for a, b in zip(c, c[7:])) / sum(a * a for a in c)


def rosen(x):
    return sum(100 * (b - a * a) ** 2 + (1 - a) ** 2 for a, b in zip(x, x[1:]))


START = np.array([-1.2, 1, -1.2, 1, -1.2, 1.0])
C = Y - Y.mean()
ODE = lambda: integrate.solve_ivp(rhs, (0, T[-1]), [1.0, -2.0], "DOP853", T, rtol=1e-6, atol=1e-6)
WORK = {  # stage: plain Python, NumPy/SciPy
    "noise": (py_noise, lambda: np.random.default_rng(1).standard_normal(N)),
    "ode": (py_ode, ODE),
    "filter": (py_filter, lambda: signal.lfilter(LOW, LOW_A, Y)),
    "rfft4096": (lambda: py_fft([1.0] * 4096), lambda: np.fft.rfft(np.ones(4096))),
    "spectrogram": (py_spectrogram, np_spectrogram),
    "misfit": (py_misfit, lambda: np.sum((Y - curve(T, *SETTINGS)) ** 2)),
    "curve": (None, lambda: curve(T, *SETTINGS)),
    "bfgs6": (None, lambda: optimize.minimize(rosen, START, method="BFGS")),
    "start": (None, None),
    "recover": (None, None),
    "png": (None, np_png),
    "autocorr": (py_autocorr, lambda: (C[7:] @ C[:-7]) / (C @ C)),
}


def per_call(work):
    work()
    calls, begin = 0, time.perf_counter()
    while time.perf_counter() - begin < 0.1 or calls == 0:
        work()
        calls += 1
    return (time.perf_counter() - begin) / calls * 1000


def ailang(mode):
    out = subprocess.run(["ailang", "run", "--caps", "IO,Clock", "--entry", "main", "speed.ail"], cwd=HERE, text=True,
                         check=True, stdout=subprocess.PIPE, env={**os.environ, "AILANG_COMPILE": mode}).stdout
    return {line.split()[0]: float(line.split()[1]) for line in out.splitlines() if line.count(" ") == 2}


best = {}
for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):
    for column, found in (("off", ailang("off")), ("on", ailang("on")),
                          ("python", {k: per_call(p) for k, (p, _) in WORK.items() if p}),
                          ("numpy", {k: per_call(q) for k, (_, q) in WORK.items() if q})):
        for name, ms in found.items():
            best[name, column] = min(ms, best.get((name, column), 1e9))
print(f"best of rounds, ms per call; load average {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores")
print(f"{'stage':12}{'off':>10}{'on':>10}{'Python':>10}{'NumPy':>10}   off/on  on/Python")
for name in WORK:
    row = [best.get((name, c)) for c in ("off", "on", "python", "numpy")]
    cells = "".join(f"{v:10.3f}" if v is not None else f"{'-':>10}" for v in row)
    print(f"{name:12}{cells}{row[0] / row[1]:9.1f}" + (f"{row[1] / row[2]:11.2f}" if row[2] else ""))
