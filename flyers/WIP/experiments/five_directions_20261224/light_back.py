"""The user's goal: a light segment that is only pulled, only by light segments, behind everything else; the others may be heavier.
light_back.py OUT SECONDS STEPS SEEDS LIGHT REST NAME=GRAPH..   LIGHT, REST: the push limits, like 13 18. GRAPH: `NAME:WORD ..; NAME p|l NAME [MOVES], ..`, WORD like A3 (mmmmww 3 slots later), K (mmmwmw), G (mmwmmw).
B is the back; whoever pulls it has to be light too. Prints what is too much, the loads, and how far behind all others the back is (blocks, on average over the cycle; more than 0 is what we want)."""
import sys, os, re, subprocess, time, json
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
base = {'A': (0, 1, 2, 3), 'K': (0, 1, 2, 4), 'G': (0, 1, 3, 4)}
def parse(graph):
    head, tail = graph.split(';'); names, words, arrows = [], [], []
    for one in head.split(): n, w = one.split(':'); names.append(n); words.append(''.join('10' if (s - int(w[1:])) % 6 in base[w[0]] else '00' for s in range(6)))
    for one in tail.split(','):
        s, k, v, *m = one.split(); arrows.append((names.index(v), dict(p='push', l='pull')[k], names.index(s), m[0] if m else '4'))
    return names, words, arrows
def behind(path, names, words):
    """How much further back the rearmost block of the back is than that of the rearmost other one, on average over a cycle. Read from the flyer itself, where the segments have other numbers."""
    w = json.loads(subprocess.run([exe, 'world', path], capture_output=True, text=True).stdout); c = w['c']; pulled = {}
    for d in w['pistons']: pulled.setdefault(d['victim'], set()).add(d['sticky'])
    x = {}
    for s, k, y, z, at in w['cells']: x[s] = min(x.get(s, 10 ** 6), at)
    mean = {s: x[s] + sum(sum(t < q for t in w['segments'][s]) for q in range(c)) / c for s in x}; only = [s for s in x if pulled.get(s) == {True}]
    return max((round(min(v for t, v in mean.items() if t != s) - mean[s], 1) for s in only), default=None)
if __name__ == '__main__':
    out, seconds, steps, seeds, light, rest = sys.argv[1], *map(int, sys.argv[2:7]); os.makedirs(out, exist_ok=True); end = time.time() + seconds
    def build(job):
        name, graph, seed = job
        if time.time() > end: return None
        names, words, arrows = parse(graph); b = names.index('B'); low = [b] + sorted({s for v, _, s, _ in arrows if v == b}); p = f'{out}/{name}_{seed}'
        open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words] + [f'arrow {v} {k} {s} {m}' for v, k, s, m in arrows] + [f'extra {s} {rest - light}' for s in low]) + '\n')
        said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True); said = said.stdout or said.stderr; m = re.search(r'loads \[(.*?)\]', said)
        if not m: return 999, 999, name, seed, said.strip()[:110]
        got = list(map(int, m[1].split(', '))); a, r = [got[s] for s in low], [g for s, g in enumerate(got) if s not in low]
        return sum(max(0, g - light) for g in a) + sum(max(0, g - rest) for g in r), max(a), name, seed, 'light', dict(zip([names[s] for s in low], a)), 'rest', r, 'behind by', behind(p + '.flyer', names, words)
    with ThreadPoolExecutor(10) as pool: got = [g for g in pool.map(build, [(*a.split('=', 1), s) for s in range(1, seeds + 1) for a in sys.argv[7:]]) if g]
    for g in sorted(got, key=lambda g: g[:4])[:14]: print(*g)
