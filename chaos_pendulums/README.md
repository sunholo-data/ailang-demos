# Chaos pendulums

[Try it](https://www.sunholo.com/ailang-demos/chaos_pendulums/) (once merged)

Up to 200 double pendulums start almost alike, then fan out into a swirl of colour. An AILANG program computes the physics, the starting positions and the colours in your browser. JavaScript draws the lines and handles the controls.

## Run it

You need Python 3, `curl` and the AILANG release in [`.ailang-version`](.ailang-version).

```bash
chaos_pendulums/run.sh serve
```

Then open <http://localhost:8080/>. The page takes about 4 seconds to start, because AILANG loads its standard library first.

You can restart, pick a new start, pause, and set the number of pendulums, how far apart they start, the speed, the trails and the seed. The space bar pauses. The same seed always gives the same picture. If your system asks for reduced motion, the page opens on a still picture and waits for Play.

## The equations

Two weights of 1 kg hang on two rods of 1 m that weigh nothing. There is no friction, and g = 9.81 m/s². The angles a and b are measured from hanging straight down, and u and v are how fast they change. The weights are at

    x₁ = sin a          y₁ = −cos a
    x₂ = x₁ + sin b     y₂ = y₁ − cos b

Differentiating the positions gives the kinetic energy T, and the heights give the potential energy V:

    T = u² + ½v² + u v cos(a − b)
    V = −2g cos a − g cos b

Lagrange's equation, d/dt(∂T/∂u) = ∂(T − V)/∂a, and the same for v and b, give two equations for the accelerations u′ and v′. With s = sin(a − b) and c = cos(a − b):

    2u′ + c v′ = −v² s − 2g sin a  = p
    c u′ + v′  =  u² s −  g sin b  = q

Solving the pair:

    u′ = (p − c q) / (2 − c²)
    v′ = (2q − c p) / (2 − c²)

The divisor is never less than 1, so nothing can blow up. This is `accel` in [`pendulum.ail`](pendulum.ail). The motion is computed with the classical fourth-order Runge-Kutta method, 240 steps per second.

## Is it right?

Results of 29 December 2026 with AILANG v1.8.0.

**Energy.** Without friction the energy must stay the same. Over 10 simulated minutes, all 300 pendulums tried (seeds 2, 5 and 7) lost a little and none gained. The largest loss was 0.006%. Half the step size loses about 32 times less, so the loss comes from the method. The page shows the current figure.

**The fast version.** `trace` in `pendulum.ail` writes the whole step out in one function, for speed. It must give exactly the same bits as `accel` with `rk4Step` from the `ode` package, and a test checks that over ten seconds for five seeds.

**Browser and command line.** They agree bit for bit over 30 simulated seconds, for three different swarms. `AILANG_COMPILE` off, on and always give the same output too.

**SciPy.** [`checks/scipy_compare.py`](checks/scipy_compare.py) sets up the equations separately and solves them with a more accurate method (DOP853, SciPy 1.16.3). The largest difference in angle, in radians, for seed 7:

| Up to | AILANG and SciPy | SciPy with two tolerances |
|---|---|---|
| 1 s | 0.00000003 | 0.000000000005 |
| 2 s | 0.0000017 | 0.000000000005 |
| 5 s | 0.000077 | 0.0000000006 |
| 10 s | 0.76 | 0.0000069 |
| 20 s | 52 | 1.5 |

They differ by more than 0.1 radians from 9.3 seconds on (9.6 and 10.6 for seeds 1 and 2). That is expected: chaos multiplies any small difference again and again, and our steps are coarser than SciPy's. Two checks support this:

- In the first 2 seconds, before chaos takes over, each halving of our step cuts the difference by 16 to 25 times, as a fourth-order method should.
- SciPy parts from itself in the same way, at 19 seconds for seed 7, when only its tolerance changes from 3e-14 to 1e-12.

So the picture is a correct example of the motion, but no computer could say where one real pendulum is after half a minute.

## Is it fast enough?

Yes. In Chrome 159 on an M4 Max, 200 pendulums ran at 60 frames a second without a late frame, even at double speed. Phones were not tested.

Milliseconds per frame (4 steps), median, with other work running on the machine (load average 30 to 65):

| Design | Browser: 1 | 10 | 50 | 200 | Command line: 200 | with `AILANG_COMPILE=on` |
|---|---|---|---|---|---|---|
| `ode`, one call per pendulum | 0.1 | 0.9 | 4.3 | 17 to 52 | 5.1 | 4.2 |
| `ode`, one call for all | 0.1 | 0.8 | 3.6 | 25 to 36 | 4.6 | 0.67 |
| Step written out, with tuples and records | under 0.1 | 0.3 | 1.2 | 4.6 | 1.3 | 0.45 |
| **Step in one function, numbers only (used)** | under 0.1 | 0.2 | 0.9 | 3.4 | 1.2 | 0.49 |
| Whole-array operations | 0.3 | 0.4 | 1.0 | 3.0 | 0.96 | 0.84 |

A frame has 16.7 ms. The page asks for six frames at a time from a worker and keeps half a second ready, which hides the pauses for garbage collection. That way a frame costs 3.0 ms for 200 pendulums, positions included. Whole-array operations are slightly faster at 200, but slower for few pendulums and with longer pauses.

Where the time goes in the browser, per pendulum step of 3.3 µs:

- **Sines and cosines: 2.1 µs**, about two thirds. A step needs 16.
- **Tuples and records:** the readable version takes 8 µs per step where the plain one takes 3.3, and its pauses are longer (mean 7 ms against 4.5 for 200 pendulums).
- **Passing results to JavaScript is cheap as bytes:** 4,000 numbers take 0.1 ms as bytes and 1.0 ms as a list.

v1.8.0 made this demo possible. In the same browser v1.7.0 needed 218 µs for the readable step that now takes 8. `fib(20)` went from 73 to 1.5 ms. Start-up did not change: about 3 seconds.

To measure on your machine, open `/speed.html` after `run.sh serve`, or run:

```bash
ailang run --caps IO,Clock --entry main bench/time.ail
```

## Checks

```bash
cd chaos_pendulums
ailang lock
ailang test --package .
uv run checks/scipy_compare.py 7
./run.sh energy 10 100 7
../scripts/build-chaos-pendulums.sh .site
node test.cjs .site
```

## Packages

| Package | Used for |
|---|---|
| [`ode`](https://github.com/sunholo-data/ailang-packages/tree/main/packages/ode) 0.2.0 | The reference step the fast one must match, and two of the designs timed |
| [`color`](https://github.com/sunholo-data/ailang-packages/tree/main/packages/color) 0.2.1 | Equally light colours around the hue circle |
| [`prng`](https://github.com/sunholo-data/ailang-packages/tree/main/packages/prng) 0.1.1 | The starting position from the seed |
| [`testing_utils`](https://github.com/sunholo-data/ailang-packages/tree/main/packages/testing_utils) 0.3.0 | Comparisons in the tests |

## Licence

Apache-2.0, copyright 2026 Holosun ApS. See [LICENSE](LICENSE). No outside code or data is included. The equations are derived above. SciPy and NumPy are only used to compare. The built page contains the AILANG runtime, which includes Go: see [THIRD_PARTY_LICENSES.md](../THIRD_PARTY_LICENSES.md).
