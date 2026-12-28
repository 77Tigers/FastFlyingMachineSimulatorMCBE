"""Can some segments of a flyer be light enough together, if the blocks of all others are gone? In parts, so that the answer can be a proof: split.py FLYER SEGMENTS LOG [2p:-1 ..] [--near 0] [--pl 14] [--aim 4:14] [--time 20] [--seconds 160] [--parallel 3] [--found STATE] [--with 1,2]
Everything that moves or is carried by these segments is there, at its place along x (but for the slides), in any lane within NEAR of where the segments and pistons are now; who carries what is free. Part: which lane each piston has, one piston after the other,
those of the same kind in order. LOG keeps the answers, so the same command goes on. --with: these stay as they are."""
import argparse, collections, itertools, json, os, random, time
from concurrent.futures import ProcessPoolExecutor, FIRST_COMPLETED, wait
import core as C, view as V
def options():
    p = argparse.ArgumentParser(); add = p.add_argument; add('flyer'); add('segments'); add('log'); add('moved', nargs='*'); add('--near', type=int, default=0); add('--margin', type=int, default=1); add('--pl', type=int, default=14); add('--aim', type=lambda t: {int(x.split(':')[0]): int(x.split(':')[1]) for x in t.split(',')}, default={})
    add('--time', type=float, default=20); add('--seconds', type=float, default=160); add('--parallel', type=int, default=3); add('--found'); add('--with', dest='beside', type=lambda t: list(map(int, t.split(','))), default=[]); a = p.parse_args(); a.shift, a.loose, a.verbose, a.off, a.hard, a.plain, a.jobs = 0, False, False, [], True, True, 1; return a
KEEP = {}
def load(a):
    if not KEEP:
        w, W = V.world(a.flyer); free = list(map(int, a.segments.split(','))); core = sorted(set(free) | set(a.beside)); by = {m.split(':')[0]: int(m.split(':')[1]) for m in a.moved}; every = V.pistons(w, W); index = [i for i, p in enumerate(every) if p[2] & set(core)]
        feeds = [V.feeder(W, w, every[i], True) for i in index]; some = [V.freed(w, W, every)[i] for i in index]; some = [(q, x + by.get(f"{q.victim}{'l' if q.sticky else 'p'}", 0), who, l) for q, x, who, l in some]
        cells = {s: {tuple(c[2:]): C.KIND.get(c[1], 'R') for c in w['cells'] if c[0] == s} for s in core}; lanes = {c[:2] for s in free for c in cells[s]} | {p[3] for p in some if p[2] & set(free)}
        for _ in range(a.near): lanes |= {(y + p, z + r) for y, z in lanes for p, r in C.E.SIDES}
        kinds = collections.defaultdict(list)
        for i, p in enumerate(some):
            if p[2] & set(free) and not p[2] & set(core) - set(free): kinds[id(p[0]), p[1]].append(i)
        # the bundles with the most pistons first, those between two free segments before all others
        order = [g for g in sorted(kinds.values(), key=lambda g: (-len(some[g[0]][2] & set(free)), -len(g), g))]; KEEP.update(w=w, W=W, free=free, core=core, feeds=feeds, some=some, cells=cells, lanes=sorted(lanes), groups=order, order=[i for g in order for i in g])
    return KEEP
def ask(job):
    a, case = job; k = load(a); same = {i: g for g in k['groups'] for i in g}
    def extra(M, place, glue, solid, mine):
        at = {i: place[n] for n, i in enumerate(mine)}
        for i, l in zip(k['order'], case): M.add(sum(v for c, v in at[i].items() if c[:2] == tuple(k['lanes'][l])) == 1)
        for g in k['groups']:
            for i, j in zip(g, g[1:]): M.add(sum(n * v for n, v in enumerate(at[i].values())) < sum(n * v for n, v in enumerate(at[j].values())))
    a.extra = extra; a.lanes = k['lanes']; t = time.time()
    st, got, moved = C.step(k['W'], k['core'], k['free'], k['cells'], k['some'], k['feeds'], a, random.Random(1)); a.extra = None
    return case, 'FOUND' if got else st, time.time() - t, got and (dict(cells={s: [[c, x] for c, x in v.items()] for s, v in got.items()}, lanes=[p[3] for p in moved], xs=[p[1] for p in moved], core=k['core'], slide={m.split(':')[0]: int(m.split(':')[1]) for m in a.moved}, loads=C.loads(k['W'], k['core'], got, moved)))
def main():
    a = options(); k = load(a); known = {}; end = time.time() + a.seconds
    if os.path.exists(a.log): known = {tuple(c): s for c, s in map(json.loads, open(a.log))}
    log = open(a.log, 'a'); todo, busy, count, found = [()], {}, collections.Counter(), False; first = {i: n for g in k['groups'] for n, i in enumerate(g)}
    def parts(case):
        """The next piston in every lane, after the one before it of the same kind."""
        i = k['order'][len(case)]; low = case[-1] + 1 if first[i] else 0; return [(*case, l) for l in range(low, len(k['lanes']))]
    with ProcessPoolExecutor(a.parallel) as pool:
        while todo or busy:
            while todo and len(busy) < a.parallel and time.time() < end and not found:
                case = todo.pop()
                if case in known: count[known[case]] += 1; todo += parts(case) if known[case] == 'UNKNOWN' and len(case) < len(k['order']) else []; continue
                busy[pool.submit(ask, (a, case))] = case
            if not busy: break
            for f in wait(busy, return_when=FIRST_COMPLETED)[0]:
                case = busy.pop(f); _, st, took, state = f.result(); count[st] += 1; log.write(json.dumps([case, st]) + '\n'); log.flush()
                if st == 'UNKNOWN' and len(case) < len(k['order']): todo += parts(case)
                if state: found = True; print('FOUND', state['loads'], case, flush=True); json.dump(state, open(a.found or 'out/found.json', 'w'))
    print(a.segments, *a.moved, f'near {a.near}:', dict(count), 'found' if found else f'{len(todo)} parts left' if todo else 'PROVEN: none', f'({len(k["lanes"])} lanes, {len(k["order"])} pistons to place)')
if __name__ == '__main__': main()
