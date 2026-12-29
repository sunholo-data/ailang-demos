# /// script
# requires-python = "==3.13.*"
# dependencies = ["numpy==2.3.5", "scipy==1.16.3"]
# ///
"""Repeat the work of `./run.sh run --details` with NumPy and SciPy on the same noisy measurements.

uv run --no-project checks/compare.py [FOLDER]              compare the numbers (default folder: out)
uv run --no-project checks/compare.py --coverage FIRST N    SciPy's own coverage for N random systems
"""
import json, sys
import numpy as np
from scipy import integrate, optimize, signal, stats


def curve(t, f0, zeta, fd, drive, x0, v0):
    w0, wd = 2 * np.pi * f0, 2 * np.pi * fd
    decay, wr = zeta * w0, w0 * np.sqrt(1 - zeta**2)
    force = drive / (w0**2 - wd**2 + 2j * decay * wd)  # steady motion as a complex number
    a = x0 - force.real
    b = (v0 + (1j * wd * force).real * -1 + decay * a) / wr
    return np.exp(-decay * t) * (a * np.cos(wr * t) + b * np.sin(wr * t)) + (force * np.exp(1j * wd * t)).real


def coverage(first, count):
    """Random systems as in system.ail (other random numbers), fitted from the true settings."""
    t = np.arange(2048) / 64
    hits, clear, lost = [], [], 0
    for seed in range(first, first + count):
        rng = np.random.default_rng(seed)
        f0, zeta = rng.uniform(1, 3), rng.uniform(0.015, 0.06)
        fd = f0 * (rng.uniform(0.5, 0.75) if rng.random() < 0.5 else rng.uniform(1.35, 2))
        w0, wd = 2 * np.pi * f0, 2 * np.pi * fd
        drive = rng.uniform(0.25, 0.5) * np.hypot(w0**2 - wd**2, 2 * zeta * w0 * wd)
        truth = np.array([f0, zeta, fd, drive, rng.uniform(0.8, 1.5) * rng.choice([-1, 1]), rng.uniform(-4, 4)])
        y = curve(t, *truth) + 0.5 * rng.standard_normal(len(t))
        try:
            value, cov = optimize.curve_fit(curve, t, y, truth, x_scale="jac", method="trf")
        except RuntimeError:
            lost += 1
            continue
        error = np.sqrt(np.diag(cov))
        hits.append(abs(value - truth) <= stats.t.ppf(0.975, len(t) - 6) * error)
        clear.append(error[1] <= 0.25 * value[1])
    hits, clear = np.array(hits), np.array(clear)
    print(json.dumps({"systems": count, "no fit": lost, "all": hits.sum(0).tolist(),
                      "clear": int(clear.sum()), "clear hits": hits[clear].sum(0).tolist()}))


def rbj(kind, freq, rate, q):
    w = 2 * np.pi * freq / rate
    alpha, c = np.sin(w) / (2 * q), np.cos(w)
    top = {"low": [(1 - c) / 2, 1 - c, (1 - c) / 2], "notch": [1, -2 * c, 1], "band": [alpha, 0, -alpha]}[kind]
    return np.array(top), np.array([1 + alpha, -2 * c, 1 - alpha])


def compare(folder):
    d = json.load(open(f"{folder}/details.json"))
    table = np.loadtxt(f"{folder}/signal.csv", delimiter=",", skiprows=1)
    t, y, rate, truth = table[:, 0], table[:, 1], d["rate"], np.array(d["truth"])
    failed = []

    def check(name, ours, reference, limit, scale=None):
        ours, reference = np.asarray(ours, float), np.asarray(reference, float)
        assert ours.shape == reference.shape, (name, ours.shape, reference.shape)
        size = np.max(np.abs(reference)) if scale is None else scale
        gap = float(np.max(np.abs(ours - reference) / size))
        failed.extend([name] if not gap <= limit else [])
        print(f"{name:42} {ours.size:6} numbers  largest gap {gap:.1e}  {'ok' if gap <= limit else 'DIFFERS'}")

    w0, wd = 2 * np.pi * truth[0], 2 * np.pi * truth[2]
    rhs = lambda s, x: [x[1], truth[3] * np.cos(wd * s) - 2 * truth[1] * w0 * x[1] - w0**2 * x[0]]
    exact = integrate.solve_ivp(rhs, (0, t[-1]), truth[4:], "DOP853", t, rtol=1e-12, atol=1e-13).y[0]
    check("motion (solve_ivp DOP853)", d["clean"], exact, 1e-5)
    for name, args in {"lowpass": ("low", 4.0, rate, 0.7071), "notch": ("notch", truth[2], rate, 2.0),
                       "bandpass": ("band", truth[0], rate, 3.0)}.items():
        check(f"{name} (lfilter)", d[name], signal.lfilter(*rbj(*args), y), 1e-12)
    starts = range(0, len(y) - 256 + 1, 16)
    power = [np.abs(np.fft.rfft(y[i:i + 256] * np.hanning(256), 1024)) ** 2 for i in starts]
    check("spectrogram (numpy.fft)", d["spectrogram"], power, 1e-12)

    fit = d["fit"]
    value, cov = optimize.curve_fit(curve, t, y, fit["start"], x_scale="jac", method="trf",
                                    xtol=1e-14, ftol=1e-14, gtol=1e-14)
    error = np.sqrt(np.diag(cov))
    reach = stats.t.ppf(0.975, len(y) - 6)
    left = y - curve(t, *value)
    check("settings, in standard errors (curve_fit)", fit["value"], value, 1e-3, error)
    check("standard errors (curve_fit)", fit["error"], error, 1e-3, error)
    check("interval ends, in standard errors", fit["low"] + fit["high"],
          np.r_[value - reach * error, value + reach * error], 1e-3, np.r_[error, error])
    check("noise", [fit["noise"]], [np.sqrt(left @ left / (len(y) - 6))], 1e-6)
    c = left - left.mean()
    r2 = np.array([(c[k:] @ c[:-k] / (c @ c)) ** 2 / (len(c) - k) for k in range(1, 21)])
    check("Ljung-Box p-value", [fit["ljungBox"]], [stats.chi2.sf(len(c) * (len(c) + 2) * r2.sum(), 20)], 1e-4)
    sys.exit(f"differs: {failed}" if failed else 0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--coverage"]:
        coverage(int(sys.argv[2]), int(sys.argv[3]))
    else:
        compare(sys.argv[1] if len(sys.argv) > 1 else "out")
