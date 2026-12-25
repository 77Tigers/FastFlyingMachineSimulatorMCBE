"""Many graphs, one computer: always does what has the best score. campaign.py EXE OUT MINUTES [--jobs 4] [--steps 40000] ENGINE..
The options are all graphs that the engines make as pieces (../joined_engines_20261225/lego.py) and the engines themselves, each to be built once more from nothing, and all flyers so far, each to be polished longer. The score (NOTES.md): how much PL per second of work is it expected to gain below the best flyer so far? For any speed. What a graph will give is not known before it was built: its estimate is
wrong by some PL (`chances.ERROR`), and that is learned per family while it goes on: relatives of a graph that came out heavier than its estimate are expected to do so too. OUT/log.jsonl has every step and is where it goes on; OUT/flyers all flyers that are the lightest of their graph."""
import argparse, collections, json, os, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225'))
import chances, lego, screen
flyers = screen
TIMES = [4.0, 12.0, 36.0, 110.0]
class Family:
    """How much heavier than their estimates the graphs of a family get: what all graphs say, worth 4 builds, and then its own ones."""
    def __init__(self): self.seen = collections.Counter()
    def error(self): n = sum(self.seen.values()); return {d: (4 * chances.ERROR.get(d, 0) + self.seen[d]) / (4 + n) for d in {*chances.ERROR, *self.seen}}
def main():
    arg = argparse.ArgumentParser(); add = arg.add_argument; add('exe'); add('out'); add('minutes', type=float); add('engines', nargs='+'); add('--jobs', type=int, default=4); add('--steps', type=int, default=40000); o = arg.parse_args()
    exe, end, rng = os.path.abspath(o.exe), time.time() + 60 * o.minutes, np.random.default_rng(0); os.makedirs(o.out + '/flyers', exist_ok=True); log = os.path.join(o.out, 'log.jsonl')
    E = lego.engines(exe, o.engines); graphs, _ = lego.pieces(E); graphs.update({f'engine: {n}': g for n, g in E.items()}); family = lambda name: name.split(':')[0]
    path = os.path.join(o.out, 'estimates.json'); guess = json.load(open(path)) if os.path.exists(path) else {}; new = [n for n in graphs if n not in guess]; print(len(graphs), 'graphs,', len(new), 'to estimate', flush=True)
    def ask(n):
        words = graphs[n][0]; lines = screen.text(graphs[n]).splitlines(); said = subprocess.run([exe, 'estimate'], input='\n'.join([f"graph {len(words)} {words[0].count('1')} {len(words[0])}", *(l for l in lines if l[0] == 'a'), 'steps 100', 'prefer ' + ' '.join(words)]) + '\n', capture_output=True, text=True).stdout
        try: return json.loads(said)['loads']
        except json.JSONDecodeError: return None
    with ThreadPoolExecutor(6) as pool: guess.update(zip(new, pool.map(ask, new)))
    json.dump(guess, open(path, 'w')); graphs = {n: g for n, g in graphs.items() if guess[n]}; print(len(graphs), 'estimated', time.strftime('%H:%M'), flush=True)
    belief = chances.learn(flyers.rows_of(os.path.join(here, 'track.jsonl'))); families = collections.defaultdict(Family); speed = [.06]  # seconds per segment and 1000 steps, learned below
    world = {}; G = {n: chances.Graph(guess[n], belief, 5.0, families[family(n)].error(), world) for n in graphs}; F = {}; known, busy, lock = {}, set(), threading.Lock(); best = [99]
    def did(r):
        g = G[r['graph']]
        if not r['loads']: g.failed = True; known.pop(r['graph'], None); return
        if r['of'] is None:
            f = g.built(r['loads'], r['seconds']); F[r['file']] = f
            if len(g.flyers) == 1:
                fam = families[family(r['graph'])]; fam.seen[max(-3, min(8, max(r['loads']) - round(max(guess[r['graph']]))))] += 1
                for n, other in G.items():
                    if family(n) == family(r['graph']): other.error = fam.error(); known.pop(n, None) if not other.flyers else None
        else: f = F.pop(r['of']); f.saw(r['given'], r['loads']); F[r['file']] = f
        f.file = r['file']; known.pop(r['graph'], None); top = max(r['loads']); low = min(top, best[0]); tried = sum(len(x.flyers) >= 3 for x in G.values() if x.flyers)
        if world != dict(best=low, tried=tried): world.update(best=low, tried=tried); known.clear(); [setattr(x, '_both', None) for x in G.values()]
        if (top, sum(x == top for x in r['loads'])) < tuple(best) if len(best) > 1 else True: best[:] = [top, sum(x == top for x in r['loads'])]; print(f"{time.strftime('%H:%M')} PL {top}: {sorted(r['loads'], reverse=True)} {r['graph']} {r['file']}", flush=True)
    for r in flyers.rows_of(log): did(r)
    line = collections.defaultdict(list); [line[family(n)].append(n) for n in sorted(graphs, key=lambda n: flyers.worth(guess[n]))]
    def options():
        """All graphs that were built, and of every family the next ones by the estimate: the others cannot be better."""
        for L in line.values():
            new = 0
            for n in L:
                if G[n].flyers: yield n
                elif not getattr(G[n], 'failed', False) and new < 1 + o.jobs: new += 1; yield n
    size = lambda n: len(graphs[n][0]); typical = lambda n: o.steps * size(n) / 10 * speed[0] / 1000
    below = lambda: best[0] if best[0] < 99 else 3 + max(max(guess[n]) for n in graphs)
    def score(n):
        g = G[n]
        if not g.flyers: g.build_seconds = typical(n)
        fresh = -1 if getattr(g, 'failed', False) else g.new_speed(TIMES, below(), rng)
        if not g.flyers: return fresh, (-1, None, 0)
        old, times = g.speeds(g.flyers, TIMES, below()); i = int(old.argmax()); return fresh, (float(old[i]), g.flyers[i], float(times[i]))
    def worker(k):
        while time.time() < end:
            with lock:
                pick, now = (-2,), below()
                for n in options():
                    if n in busy: continue
                    if n not in known or known[n][0] != now: known[n] = (now, *score(n))
                    _, fresh, (old, f, t) = known[n]; pick = max(pick, (fresh, n, None, 0), (old, n, f, t), key=lambda x: x[0])
                z, n, f, t = pick; busy.add(n); number = 1 + len(G[n].flyers)
            base = os.path.join(o.out, 'flyers', re.sub(r'\W+', '_', n)); began = time.time()
            if f is None: name = f'{base}_{number}'; loads = flyers.build(exe, graphs[n], o.steps, number, name); r = dict(graph=n, of=None, file=name + '.flyer', loads=loads)
            else:
                name = re.sub(r'(~\d+)?\.flyer$', '', f.file) + f'~{int(f.worked + t)}.flyer'; said = subprocess.run([exe, 'explore', f.file, str(int(t)), str(k + int(f.worked)), name, '--same'], capture_output=True, text=True).stdout; m = re.findall(r'loads \[(.*?)\]', said); r = dict(graph=n, of=f.file, given=t, file=name if os.path.exists(name) else f.file, loads=[int(x) for x in m[-1].split(',')] if m else f.loads)
            r.update(seconds=round(time.time() - began, 1), score=round(3600 * z, 3), at=time.strftime('%H:%M:%S'))
            with lock: open(log, 'a').write(json.dumps(r) + '\n'); did(r); busy.discard(n); speed[0] = .95 * speed[0] + .05 * r['seconds'] / (o.steps * size(n) / 10 / 1000) if f is None else speed[0]
    with ThreadPoolExecutor(o.jobs) as pool: list(pool.map(worker, range(o.jobs)))
    built = {n: g for n, g in G.items() if g.flyers}; print(len(built), 'graphs built,', sum(len(g.flyers) for g in built.values()), 'flyers'); P = collections.defaultdict(list)
    for n, g in built.items(): P[family(n)].append((min(f.top for f in g.flyers), len(g.flyers)))
    for n, L in sorted(P.items(), key=lambda x: min(x[1])): print(f'  {n:60} {len(L):3} graphs, {sum(x[1] for x in L):3} flyers, PLs {dict(sorted(collections.Counter(x[0] for x in L).items()))}')
    for n, g in sorted(built.items(), key=lambda x: min(flyers.worth(f.loads) for f in x[1].flyers))[:12]: f = min(g.flyers, key=lambda f: flyers.worth(f.loads)); print(f'{flyers.worth(f.loads):.2f} {sorted(f.loads, reverse=True)} {n}, {len(g.flyers)} flyers, {f.file}')
if __name__ == '__main__': main()
