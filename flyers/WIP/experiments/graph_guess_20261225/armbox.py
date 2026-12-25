"""Can one segment of the loop alone (x and time as they are, any lanes, nothing of others) have at most MOST blocks? armbox.py hub|S|arm MOST SECONDS FLYER..
A segment in one piece that is SPAN planes long has at most MOST - 1 - SPAN steps left for the lanes, so it fits in a few small boxes, that are asked one by one: a proof in seconds, where all lanes at once stay open. The load is that and the pistons that it brings."""
import sys, os, time
who, most, sec, files = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4:]; sys.argv[1:] = ['out/lp', '0', files[0]]
import share, bank, profiles, view as V
LOAD = int(os.environ.get('LOAD', 0))  # LOAD=14: also so many blocks and pistons together, with all those that ride along by chance (of the ones that the segment touches in the flyer)
def boxes(steps): return [(a + 1, steps - a + 1) for a in range(steps + 1) if a <= steps - a]
def least_span(W, some, s):
    """planes between the outermost contacts that must be there"""
    x = [x + W.contact(q, q.roles[0]) for q, x, by, *_ in some if q.victim == s]; back = []
    for q, x0, by, *_ in some:
        if q.victim != s and s in by:
            c = [[r.at(t) + x0 - W.segments[s].made(t) + d for d in (-1, 0, 1, 2)] for r in q.roles for t in r.track.on if r.by[t] == {s}]
            if c: back.append((min(min(v) for v in c), max(max(v) for v in c)))
    return x, back
if __name__ == '__main__':
    for f in files:
        l, e = profiles.profile(f); w, a, _ = bank.graph(f); c = share.canon(dict(reach=[[*x, y] for x, y in e.items()], w=w, a=a)); i = ('hub', 'S', 'arm').index(who); s = c[i]; w_, W = V.world(f); some = V.pistons(w_, W)
        x, back = least_span(W, some, s); span = max(max(x) - min(lo_hi[1] for lo_hi in back), max(x) - min(x), 0) if back else max(x) - min(x); out = []; t = time.time()
        for b in boxes(most - 1 - span):
            st, got, _, lay = V.solve(W, [s], some, seconds=sec, workers=int(os.environ.get('WORKERS', 2)), most=None if LOAD else most, box=b, weigh=bool(LOAD), limit={s: LOAD} if LOAD else None); out.append(f'{b[0]}x{b[1]} {st}')
            if got: V.show(lay); break
        print(f.split('/')[-1][:40], who, f'load {l[s]} reach {c[3 + i]:g}, contacts {sorted(x)}, brings {back}, span {span}, at most {most}:', *out, f'{time.time() - t:.0f} s', flush=True)
