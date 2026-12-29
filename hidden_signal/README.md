# Find the hidden signal

Simulate a weight on a spring, bury the motion in noise, then work out the spring's settings from the noisy measurements alone. Because the true settings are known, the demo can also check whether its own error bars are honest.

**[Try it in your browser](https://www.sunholo.com/ailang-demos/hidden_signal/)**, or use the command line below. Both run the same AILANG code.

![Noisy measurements above, true and recovered motion below](example/recovered.png)

## Run it

You need the AILANG release in [`.ailang-version`](.ailang-version).

```bash
cd hidden_signal
ailang lock
export AILANG_COMPILE=on     # optional: same output, faster
./run.sh run                 # one experiment, two charts in out/
./run.sh coverage            # 200 experiments: how often are the error bars right?
./run.sh coverage --vary     # the same with a new random system each time
./run.sh find out/signal.csv # settings from a file, with no access to the truth
./run.sh solver              # the same fit with an ODE solver as the model
```

`--seed 3` changes the noise, `--runs 500` the number of experiments and `--out FOLDER` where files go. `find` takes any CSV with a header row and the columns seconds and position, evenly spaced from 0.

## How it finds the settings

The weight rings at its own frequency and fades, while a steady push keeps it moving at another frequency. There are six settings: both frequencies, the friction (`zeta`), the strength of the push, and the starting position and speed. The noise is larger than the steady motion.

1. The push never stops, so it is the strongest frequency in the second half of the measurements.
2. Filter that frequency out. The strongest one left near the start is the ringing.
3. Search for the friction that fits best. The other three settings follow by least squares.
4. Fit all six settings together to the unfiltered measurements.
5. The curvature at the best fit gives a 95% interval for each setting.
6. Test whether what is left over is only noise.

The recovery code is given the measurements and the sample rate, nothing else.

![Loudness of each frequency over time](example/spectrogram.png)

## Are the error bars honest?

A 95% interval should contain the true value in 95% of experiments. Results on 29 December 2026:

| How often the interval held the truth | Repeats | f0 | zeta | fd | drive | x0 | v0 |
|---|---|---|---|---|---|---|---|
| Same system, new noise | 2,000 | 95.0% | 94.3% | 95.9% | 95.3% | 95.0% | 95.0% |
| A new random system each time | 2,000 | 91.7% | 91.6% | 94.0% | 94.0% | 93.2% | 93.8% |
| The same, without those that print a caution | 1,732 | 92.9% | 92.6% | 94.2% | 94.7% | 93.7% | 94.1% |
| SciPy `curve_fit`, random systems | 20,000 | 92.3% | 92.0% | 94.4% | 94.3% | 93.7% | 94.1% |

**For the default system, yes. For random systems, not quite.** When the ringing dies within a second or two, the usual curvature method gives intervals that are a little too narrow. SciPy has the same shortfall, even when it starts from the true settings, so this is a limit of the method. The program prints a caution when the friction is known to worse than a quarter of its value; that catches the worst cases, not all of them.

![Intervals from 100 repeats, with misses in red](example/coverage.png)

## When the answer is wrong

Pure noise also has a strongest frequency. If the push or the ringing is too weak, the program fits a peak in the noise instead, and the interval around that wrong answer is narrow. So it checks whether each motion is stronger than noise alone would produce once in a thousand times, and prints a caution if not.

Results for 600 systems drawn from the full range of the page's sliders, 29 December 2026. "Clearly wrong" means the natural frequency is off by more than 10% or the push frequency by more than 5%.

| The program says | Systems | Clearly wrong |
|---|---|---|
| No caution | 294 | 1 |
| Caution: the ringing is too short | 37 | 1 |
| Caution: a motion does not stand out | 261 | 180 |
| No answer | 8 | - |

So a caution matters, and an answer without one is still wrong now and then.

## The page

[`web.ail`](web.ail) is what the page calls. [`site/`](site) only draws and handles the controls. AILANG does not compile in the browser, so a recovery takes about 4 seconds there, and 100 repeats about 2 minutes with three workers (Chrome on a Mac Studio).

```bash
ailang lock && ../scripts/build-hidden-signal.sh /tmp/signal-site
node test.cjs /tmp/signal-site        # page and command line must agree number for number
(cd /tmp/signal-site && python3 -m http.server 8080)
```

## Where each package is used

| Package | Used for |
|---|---|
| `ode` | Simulating the motion step by step, and as the model in `solver` |
| `prng` | The seeded noise and the random systems |
| `fft` | Spectra, window and spectrogram |
| `dsp` | Removing the average, and the filter that removes the push |
| `optimize` | `brentMin` for the friction, `bfgs` for the full fit |
| `timeseries` | Autocorrelation of what is left over, for step 6 |
| `linalg`, `ndarray` | Least squares and the uncertainties |
| `distributions` | Interval widths, the leftover test, the allowed range of coverage counts |
| `raster` | Writing the PNG files. It has no lines or text, so [`canvas.ail`](canvas.ail) draws those |
| `testing_utils` | Test assertions with readable messages |

`timeseries` is the weakest fit: one function is used.

## Checks

```bash
ailang test --package .
./run.sh run --details && uv run --no-project checks/compare.py
uv run --no-project checks/compare.py --coverage 1 5000
uv run --no-project checks/speed.py
```

Results on 29 December 2026 with AILANG v1.8.0, Python 3.13, NumPy 2.3.5 and SciPy 1.16.3:

- 23 tests pass.
- The browser build and the command line give identical numbers for one full run (`test.cjs`).
- Every exported function of the library modules has a contract. Z3 proves 7 of the 32 contracts; the others are only checked at run time, with `--verify-contracts`, on `run` and on 25 random systems.
- The simulated motion agrees with SciPy's `solve_ivp` to 1.3e-7 of its size; filters and spectrogram agree to 4e-15.
- The six settings and their interval ends agree with `curve_fit` to within 0.0001 standard errors.
- Output is identical with `AILANG_COMPILE` set to `off`, `on` and `always`.

## Speed

Milliseconds per call, best of three rounds, on a Mac Studio that was busy with other work. "Python" is the same algorithm in plain Python. "NumPy" is the usual NumPy or SciPy call, which runs compiled C.

| Stage | AILANG | AILANG, compiled | Python | NumPy |
|---|---|---|---|---|
| Noise, 2,048 values | 2.5 | 0.26 | 0.30 | 0.012 |
| Simulation, 8,188 steps | 32 | 34 | 9.4 | 23 |
| Filter, 2,048 values | 0.26 | 0.030 | 0.10 | 0.013 |
| FFT, 4,096 values | 29 | 3.1 | 5.4 | 0.013 |
| Spectrogram, 113 columns | 713 | 75 | 133 | 0.31 |
| Error of one curve | 0.80 | 0.34 | 0.44 | 0.046 |
| Whole recovery | 542 | 98 | - | - |
| PNG, 1000 by 560 | 530 | 518 | - | 4.1 |

SciPy's simulation uses a different method (DOP853). Two stages gain nothing from compiling:

- **Simulation:** a function that takes another function as an argument is not compiled ([#3016](https://github.com/sunholo-data/ailang/issues/3016)). The same steps with the equation written in take 3 ms.
- **PNG:** AILANG stops compiling after eight rounds, and this comes late in the program. In a program that only writes a PNG, the same call takes about 130 ms.

Whole commands, median of four runs: `run` 3.5 s and 2.6 s compiled; `coverage --runs 20` 13.6 s and 3.7 s; `solver` 5.1 s and 3.2 s.

## Licence and sources

[Apache-2.0](LICENSE), copyright Holosun ApS. All data is simulated by the program; nothing is taken from elsewhere. Methods and the projects used for checking are listed under `[attribution]` in [`ailang.toml`](ailang.toml). NumPy and SciPy are downloaded when you run the checks and are not included here.
