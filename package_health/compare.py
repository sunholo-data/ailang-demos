"""Compare package_health with Python libraries. Development check, not part of the tool.

uv run --no-project --python 3.13 --with packaging==26.4 --with semver==3.2.2 --with networkx==3.7 \
    python compare.py PACKAGES_FOLDER [MORE_FOLDERS]

Random cases use a fixed seed. Exit 1 on any difference.
"""
import json, os, random, subprocess, sys, tempfile, tomllib
from importlib.metadata import version
from pathlib import Path

import networkx as nx
import semver
from packaging.version import Version

HERE = Path(__file__).resolve().parent
differences = 0


def ail(*args):
    done = subprocess.run(["ailang", "run", "--caps", "IO,FS,Env", "--entry", "main", "dump.ail", *args],
                          cwd=HERE, capture_output=True, text=True, check=True)
    return done.stdout.splitlines()


def lines_file(rows):
    f = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
    f.write("\n".join(rows) + "\n")
    f.close()
    return f.name


def report(what, total, bad):
    global differences
    differences += len(bad)
    print(f"{what}: {total - len(bad)} of {total} agree")
    for b in bad[:5]:
        print("   ", b)


def typed(v):
    """The same tagged form dump.ail prints, so 1, 1.0 and true stay apart."""
    if isinstance(v, dict):
        return ["dict", {k: typed(x) for k, x in v.items()}]
    if isinstance(v, list):
        return ["list", [typed(x) for x in v]]
    return [type(v).__name__, v]


def untext(v):
    """Floats travel as text."""
    kind, x = v
    if kind == "dict":
        return [kind, {k: untext(y) for k, y in x.items()}]
    if kind == "list":
        return [kind, [untext(y) for y in x]]
    return [kind, float(x) if kind == "float" else x]


def manifests(folder):
    rows = [json.loads(r) for r in ail("manifests", os.path.abspath(folder))]
    files = sorted(str(p) for p in Path(os.path.abspath(folder)).rglob("ailang.toml"))
    bad = [] if sorted(r["file"] for r in rows) == files else ["the lists of files differ"]
    for r in rows:
        try:
            expected = tomllib.loads(Path(r["file"]).read_bytes().decode())
        except tomllib.TOMLDecodeError as e:
            if "error" not in r:
                bad.append(f"{r['file']}: tomllib refuses it ({e}), the package accepts it")
            continue
        if "error" in r or typed(expected) != untext(r["value"]):
            bad.append(f"{r['file']}: {r.get('error', 'different value')}")
    report(f"manifests in {folder}, tomllib", len(files), bad)


def versions(rng):
    def pre():
        return rng.choice(["", "", "-alpha", "-alpha.1", "-alpha.beta", "-rc.2", "-rc.10", "-1", "-a-b", "-rc.1.1"])

    def one():
        return ".".join(str(rng.choice([0, 1, 2, 9, 10, 11, 100])) for _ in range(3)) + pre()
    pairs = [(one(), one()) for _ in range(3000)]
    pairs += [(a, a.split("-")[0] + pre()) for a, _ in pairs[:1000]]
    got = [int(x) for x in ail("versions", lines_file([f"{a} {b}" for a, b in pairs]))]
    bad = [f"{a} {b}: package {g}, semver {semver.Version.parse(a).compare(b)}"
           for (a, b), g in zip(pairs, got, strict=True) if semver.Version.parse(a).compare(b) != g]
    report("version pairs, semver", len(pairs), bad)
    # packaging follows PEP 440, whose prereleases differ, so only plain releases are comparable.
    plain = [(a, b, g) for (a, b), g in zip(pairs, got) if "-" not in a + b]
    report("release pairs, packaging", len(plain),
           [f"{a} {b}" for a, b, g in plain if (Version(a) > Version(b)) - (Version(a) < Version(b)) != g])


def graphs(rng):
    cases = []
    for _ in range(400):
        n = rng.randint(1, 12)
        names = [f"n{i:02}" for i in range(n)]
        p = rng.choice([0.05, 0.1, 0.2, 0.4])
        acyclic = rng.random() < 0.5
        order = rng.sample(names, n)
        g = nx.DiGraph()
        g.add_nodes_from(names)
        for i, a in enumerate(order):
            for j, b in enumerate(order):
                if (j > i or not acyclic) and rng.random() < p:
                    g.add_edge(a, b)  # a needs b
        cases.append(g)
    text = [";".join(n + (">" + ",".join(g[n]) if g[n] else "") for n in g) for g in cases]
    got = [json.loads(r) for r in ail("graphs", lines_file(text))]
    bad_order, bad_loops, bad_reach, cyclic = [], [], [], 0
    for g, t, r in zip(cases, text, got, strict=True):
        dag = nx.is_directed_acyclic_graph(g)
        cyclic += not dag
        if dag:
            place = {n: i for i, n in enumerate(r["order"] or [])}
            if len(place) != len(g) or any(place[b] > place[a] for a, b in g.edges):
                bad_order.append(t)
        elif r["order"] is not False:
            bad_order.append(t)
        groups = {frozenset(c) for c in nx.strongly_connected_components(g) if len(c) > 1 or g.has_edge(*(list(c) * 2))}
        shown = [frozenset(p) for p in r["loops"]]
        real = all(p[0] == p[-1] and len(p) > 1 and nx.is_path(g, p) for p in r["loops"])
        if not real or len(shown) != len(groups) or not all(any(s <= c for c in groups) for s in shown):
            bad_loops.append(t)
        users = g.reverse()
        expected = {n: {k: v for k, v in nx.single_source_shortest_path_length(users, n).items() if k != n} for n in g}
        if r["affected"] != expected:
            bad_reach.append(t)
    print(f"random graphs: {len(cases)}, of which {cyclic} have loops")
    report("  build order valid or refused, networkx", len(cases), bad_order)
    report("  loops are real, one for each group, networkx", len(cases), bad_loops)
    report("  affected packages and steps, networkx", len(cases), bad_reach)


print("python", sys.version.split()[0], *(f"{p} {version(p)}" for p in ("packaging", "semver", "networkx")))
print(subprocess.run(["ailang", "--version"], capture_output=True, text=True).stdout.splitlines()[0])
for folder in sys.argv[1:]:
    manifests(folder)
versions(random.Random(20261228))
graphs(random.Random(20261228))
print("differences:", differences)
sys.exit(differences > 0)
