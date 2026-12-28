"""Two segments of a loop at once, with the lanes of the three pushers between them given: tees.py OUT SECONDS STATE ..   (JOBS=5 TIME=10 ONLY=0,1,2 SHAPES=T,B,J,A PL=14)
Alone the solver does not get anywhere with two free segments in 100 s. With the pushers in given lanes it proves or finds within seconds, so every place is asked in turn, those near to where they are now first.
Real flyers at 12 ticks have few shapes (74 pushes of flyers at 14 to 17): T (around one lane, 1 power block and 4 glue do it all), B (two side by side and one a knight's move away, one rod), J and A.
The question is always: one of the two that is too heavy one block less, the other at most PL or what it has. ONLY: the pushers 0 hub to S, 1 S to arm, 2 arm to hub."""
import sys, os, json, time, random, argparse, collections
from multiprocessing import Pool
import lighten as L, core as C, exact_layout as E
TIME = float(os.environ.get('TIME', 10)); SHAPES = dict(T=((0, 0), (0, 2), (1, 1)), B=((0, 0), (0, 1), (1, 2)), J=((0, 0), (0, 2), (1, 3)), A=((0, 0), (0, 1), (2, 0)), L=((0, 0), (0, 1), (1, 0)), I=((0, 0), (0, 1), (0, 2)))
def turned(shape):
    out = set()
    for a in (1, -1):
        for b in (1, -1):
            for t in (0, 1): p = [(a * y, b * z)[::-1 if t else 1] for y, z in shape]; m = min(y for y, _ in p), min(z for _, z in p); out.add(tuple(sorted((y - m[0], z - m[1]) for y, z in p)))
    return sorted(out)
def pushers(some, by, v): return [i for i, p in enumerate(some) if p[0].victim == v and not p[0].sticky and by in p[2]]
def one(a):
    out, n, k, lanes, aim, what = a; d, W, some, feeds, cells = L.load(n); core = d['core']; by, v = core[k], core[(k + 1) % 3]; push = pushers(some, by, v); t = time.time()
    def extra(M, place, glue, solid, mine):
        at = [{c[:2]: u for c, u in place[mine.index(i)].items()} for i in push]
        for lane in lanes: M.add(sum(p[lane] for p in at) == 1)
    no = L.dark(W, core, cells, some, feeds); ask = [{-1} if i in no and not some[i][2] & {by, v} else g for i, g in enumerate(feeds)]
    o = argparse.Namespace(near=1, margin=1, below=2, shift=0, loose=False, verbose=False, off=[], hard=True, plain=True, whole='cuts', jobs=1, pl=L.PL, aim=aim, time=TIME, extra=extra, leave=0, pins={i: lanes for i in push})
    st, new, moved = C.step(W, core, sorted((by, v)), cells, some, ask, o, random.Random(1)); r = f'{os.path.basename(n)[:16]} {d["loads"]} {k} {what} {lanes} {st} {time.time() - t:.0f}'
    if new is None: return k, what, st, r
    g = C.loads(W, core, new, moved); no = L.dark(W, core, new, moved, feeds); return k, what, 'FOUND', r + f' {list(g.values())} dark {len(no)} ' + L.save(out, d['file'], core, new, moved, g, n, len(no))
def questions(out, n, only, shapes):
    d, W, some, feeds, cells = L.load(n); core = d['core']; l = dict(zip(core, d['loads'])); jobs = []
    for k in only:
        by, v = core[k], core[(k + 1) % 3]; now = [some[i][3] for i in pushers(some, by, v)]; lanes = {c[:2] for s in (by, v) for c in cells[s]} | set(now); lanes |= {(y + p, z + q) for y, z in lanes for p, q in E.SIDES}
        if len(now) != 3: continue
        for hot in (by, v):
            if l[hot] <= L.PL: continue
            aim = {s: max(L.PL, l[s]) for s in core} | {hot: l[hot] - 1}
            for shape in shapes:
                for p in turned(SHAPES[shape]):
                    for y, z in lanes:
                        at = [(y + a, z + b) for a, b in p]
                        if all(c in lanes for c in at): jobs.append((sum(min(abs(a - c) + abs(b - e) for c, e in now) for a, b in at) + sum(min(abs(a - c) + abs(b - e) for a, b in at) for c, e in now), (out, n, k, at, aim, shape + ('<' if hot == by else '>'))))
    return jobs
if __name__ == '__main__':
    out, sec = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True); end = time.time() + sec; count = collections.Counter(); jobs = []; i = -1
    for n in sys.argv[3:]: jobs += questions(out, n, list(map(int, os.environ.get('ONLY', '0,1,2').split(','))), os.environ.get('SHAPES', 'T,B,J,A').split(','))
    random.Random(5).shuffle(jobs); jobs.sort(key=lambda j: j[0]); print(len(jobs), 'questions', flush=True)
    with Pool(int(os.environ.get('JOBS', 5))) as p:
        for i, r in enumerate(p.imap_unordered(one, [j[1] for j in jobs])):
            count[r[:3]] += 1
            if r[2] == 'FOUND' or os.environ.get('TELL'): print(r[3], flush=True)
            if time.time() > end: p.terminate(); break
    print(i + 1, 'asked, up to', jobs[max(i, 0)][0], 'lanes away:', dict(sorted(count.items())))
