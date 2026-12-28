"""A back, some copies of a middle and what is in front: chain.py MOVES COPIES STEPS SEEDS UNIT..   How light do the middle and the front get if the back may weigh anything?
UNIT as in tools/chain_floor.py: "0 4 | 0>1:4 1>2:2 1<2:2" (when its segments begin to move, then who pushes > or pulls < whom how often; 2 is segment 0 of the next copy, further on). Arrows from a copy that is not there come from the back, arrows to one fall away.
The back is a ring of pushes. The middle counts 20 blocks heavier than it is (`extra`), so the builder does not care what the back weighs."""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); EXE = os.path.join(R, 'target', 'release', 'graph-construct.exe')
def text(moves, copies, unit, lag=-4, heavier=20):
    c = 2 * moves + 4; starts, arrows = unit.split('|'); starts = list(map(int, starts.split())); p = len(starts); arrows = [(int(s), way, int(v), int(n)) for s, way, v, n in (re.fullmatch(r'(-?\d+)([<>])(-?\d+):(\d+)', x).groups() for x in arrows.split())]
    word = lambda start: ''.join('1' if (t - start) % c in range(0, 2 * moves, 2) else '0' for t in range(c))
    # The ring: each segment pushes the next, that begins 4 ticks earlier. Its length has to come round.
    b = next(n for n in range(4, 99) if 4 * n % c == 0 and n * 4 // c >= 1 and n >= c // 2 - 1 + (c // 2 - 1) % 1); back = [-4 * i % c for i in range(b)]
    at = lambda q, u: (starts[q] + lag * u) % c
    words = [word(s) for s in back] + [word(at(q, u)) for u in range(copies) for q in range(p)]; out = {(i, '>', (i + 1) % b): moves for i in range(b)}; short = 0
    for u in range(copies):
        for s, way, v, n in arrows:
            vu, vq = divmod(v, p); su = u - vu  # the copy whose arrow ends in copy u
            if su >= copies: short += n; continue
            source = b + su * p + s if su >= 0 else next((i for i in range(b) if back[i] == at(s, su)), None)
            if source is None: return None
            key = (source, way, b + u * p + vq); out[key] = out.get(key, 0) + n
    n = len(words); got = [0] * n
    for (s, _, v), k in out.items(): got[v] += k
    # What a copy further on would have done for the last ones, the segments that push them already do.
    for v in range(n):
        if got[v] < moves:
            keys = [k for k in out if k[2] == v and k[1] == '>'] or [k for k in out if k[2] == v]
            if not keys: return None
            out[keys[0]] += moves - got[v]
    lines = [f'word {w}' for w in words] + [f'arrow {v} {"push" if way == ">" else "pull"} {s} {k}' for (s, way, v), k in out.items()] + [f'extra {i} {heavier}' for i in range(b, n)]
    return '\n'.join(lines) + '\n', b, p
def build(moves, copies, unit, steps, seed, out=None, lag=-4, known=None):
    made = text(moves, copies, unit, lag)
    if not made: return None
    with tempfile.NamedTemporaryFile('w', suffix='.t', delete=False) as f: f.write(made[0])
    said = subprocess.run([EXE, 'build', '--timing', f.name, '--steps', str(steps), '--seed', str(seed), *(['-o', out] if out else []), *(['--from', known] if known else [])], capture_output=True, text=True).stdout; os.unlink(f.name); m = re.search(r'loads \[([\d, ]+)\]', said)
    if not m or '(0 problems)' not in said: return said.strip()[-200:]
    loads = list(map(int, m[1].split(', '))); b, p = made[1:]; return loads[:b], [loads[i:i + p] for i in range(b, len(loads), p)]
if __name__ == '__main__':
    moves, copies, steps, seeds = map(int, sys.argv[1:5])
    for unit in sys.argv[5:]:
        for seed in range(1, seeds + 1): got = build(moves, copies, unit, steps, seed); print(unit, '|', got if isinstance(got, str) or not got else f'back {got[0]} middle {got[1]} worst {max(max(x) for x in got[1])}', flush=True)
