"""How good is an estimate at every timing? judge.py EXE|- LOG.. [--held]   (-: the burden in the log, else that exe is asked anew)
Per timing: how well it puts the graphs in order (rank correlation of burden and built level), how far off it is (built level minus estimate: middle, and the spread around it), and what it is for: of 8 random graphs take the one it likes best, how much lighter does that get than a random one, and what part of the best possible that is.
Only the timings for fitting, with --held only those that were set aside."""
import collections, json, os, random, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
def ranks(v):
    order = sorted(range(len(v)), key=v.__getitem__); r = [0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]: j += 1
        for k in range(i, j + 1): r[order[k]] = (i + j) / 2
        i = j + 1
    return r
def table(rows, title=''):
    """rows: {timing: [(estimate, level)]}. Returns {timing: (rank correlation, shift, spread, gain, part)}."""
    out = {}; rng = random.Random(1); print(f'{title:12} graphs  order  shift spread  gain of best-of-8, part of what is possible')
    for name, l in sorted(rows.items()):
        if len(l) < 9: continue
        e, y = zip(*l); off = [b - a for a, b in l]; mid = st.median(off); spread = st.median(abs(o - mid) for o in off) * 1.48; got, top, any_ = [], [], []
        for _ in range(3000): s = rng.sample(l, 8); got.append(min(s)[1]); top.append(min(x[1] for x in s)); any_.append(s[0][1])
        gain, most = st.mean(any_) - st.mean(got), st.mean(any_) - st.mean(top); c = st.correlation(ranks(e), ranks(y)); out[name] = c, mid, spread, gain, gain / most
        print(f'{name:12} {len(l):5}  {c:+.2f}  {mid:+5.1f}  {spread:4.1f}  {gain:5.2f} {100 * gain / most:4.0f}%')
    if out: print(f"{'all':12} {sum(map(len, rows.values())):5}  {st.mean(v[0] for v in out.values()):+.2f}  {min(v[1] for v in out.values()):+.1f} to {max(v[1] for v in out.values()):+.1f}   part {100 * st.mean(v[4] for v in out.values()):.0f}%")
    return out
def read(logs, held=False):
    for f in logs:
        for r in map(json.loads, open(f)):
            if r['loads'] and r['burden'] is not None and r['name'].startswith('H') == held: yield r, float(next_step.level(r['loads']))
def burden(s):
    """None if it finds no timing: a search leaves those out."""
    return s.get('burden', s['expected']) if s and 'text' in s['timing'] else None  # it was called burden at first
def said(exe, rows):
    """The estimates, kept per exe."""
    name = f'out/said_{os.path.basename(exe)}_{int(os.path.getmtime(exe))}.jsonl'; known = {}
    if os.path.exists(name): known = {k: s for k, s in map(json.loads, open(name))}
    need = [t for t in {r['text'] for r, _ in rows} if t not in known]
    with ThreadPoolExecutor(6) as pool, open(name, 'a') as f:
        for t, s in zip(need, pool.map(lambda t: graphs.estimate(exe, graphs.parse(t)), need)): known[t] = s; f.write(json.dumps((t, s)) + '\n')
    return known
if __name__ == '__main__':
    held = '--held' in sys.argv; args = [a for a in sys.argv[1:] if a != '--held']; rows = collections.defaultdict(list)
    all_ = list(read(args[1:], held)); known = {} if args[0] == '-' else said(os.path.abspath(args[0]), all_)
    for r, y in all_:
        e = r['burden'] if args[0] == '-' else burden(known[r['text']])
        if e is not None: rows[r['name']].append((e, y))
    table(rows, 'timing')
