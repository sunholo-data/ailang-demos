# Game of Life, proved

[Try it](https://www.sunholo.com/ailang-demos/life/)

A verification example for a common situation: you have a simple rule that is obviously right and a
fast version that is not. A contract says the two agree, and Z3 checks it for every input.

The simulation comes from the [`sunholo/life`](https://github.com/sunholo-data/ailang-packages/tree/main/packages/life)
package. It updates 60 cells at a time with bitwise adders and never counts a neighbour.

## What is proved

[`proof.ail`](proof.ail) has three functions. Each takes a neighbourhood as nine bits: eight
neighbours, then the cell.

| Function | What it is | `ailang verify` |
|---|---|---|
| `conway` | The specification: count neighbours, apply the rule | verified (returns 0 or 1) |
| `fastRule` | The package's bitwise adders | verified, equals `conway` for every neighbourhood |
| `brokenRule` | The same idea with a counter one bit too small | violation, with a counterexample |

```bash
cd life && ailang lock
ailang verify proof.ail
```

`verify` exits 1, because `brokenRule` is meant to fail. A typical counterexample is 375, a live cell
with six neighbours: the broken counter reads six as two and keeps the cell alive.

There are only 512 neighbourhoods, so the page also runs all of them in your browser. The fast rule
agrees on 512 and the broken one is wrong on 44. `test.cjs` fails if Z3's counterexample is not one
of those 44.

**What the proof does not cover:** it is about one cell. That neighbouring cells are shifted into
place correctly, including at row ends and across the wrapped edges, is covered by tests in the
package that compare the fast engine with a plain one.

## Build and test

Needs `z3` and the AILANG release in [`.ailang-version`](.ailang-version). This demo pins its own
release because the package needs AILANG 1.3.0 or later.

```bash
(cd life && ailang lock)
scripts/build-life.sh _site/life
node life/test.cjs _site/life
```

The build copies the package source from the locked registry version, runs Z3, and stops if any of
the three results changes. The page shows that run's `verify.json`.

## In a terminal

```bash
ailang pkg install sunholo/life
life
```
