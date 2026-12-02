"""Trace every gadget variant (5 seeds x 4 phases) for TICKS ticks (default 10; optional gadget names after it) and compare their actions.
Run from the repo root after build.py. Prints, per gadget, the number of distinct action
signatures (tick, action, piston offset from the gadget's min corner, sources, failure)."""
import re, subprocess, sys
from collections import defaultdict
from pathlib import Path
EXE = Path("target/release/fastflyer-research")
G = Path(__file__).parent / "gadgets"
ACT = re.compile(r"ACTION Tick (\d+) · (\w+(?: failed)?) @ \((-?\d+), (-?\d+), (-?\d+)\).*sources=(\d+) failure=(\S+)")
INIT = re.compile(r"INITIAL Coord \{ x: (-?\d+), y: (-?\d+), z: (-?\d+) \}")
ticks = int(sys.argv[1]) if len(sys.argv) > 1 else 10
only = set(sys.argv[2:])  # optional gadget names
sigs = defaultdict(lambda: defaultdict(list))
example = {}
for f in sorted(G.glob("*.flyer")):
    name = f.stem.rsplit("_s", 1)[0]
    if only and name not in only:
        continue
    out = subprocess.run([str(EXE), "trace", str(f), "0", str(ticks)], capture_output=True, text=True, encoding="utf-8").stdout
    init = [tuple(map(int, m.groups())) for m in INIT.finditer(out)]
    mn = tuple(min(c[i] for c in init) for i in range(3))
    acts = []
    for m in ACT.finditer(out):
        t, kind, x, y, z, src, fail = m.groups()
        acts.append((int(t), kind, (int(x) - mn[0], int(y) - mn[1], int(z) - mn[2]), int(src), fail))
    sig = tuple(sorted(acts))
    sigs[name][sig].append(f.stem)
    example.setdefault(name, sig)
for name, d in sigs.items():
    print(f"== {name}: {sum(len(v) for v in d.values())} runs, {len(d)} distinct action sequence(s)")
    for sig, files in d.items():
        print(f"   [{len(files)} runs, e.g. {files[0]}]")
        for a in sig:
            print("     ", a)
