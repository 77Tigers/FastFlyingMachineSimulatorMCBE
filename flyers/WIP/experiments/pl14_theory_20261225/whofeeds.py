"""Which segment can power the pushers of another, with which block, exactly: whofeeds.py FLYER [VICTIM..]   For every pusher or puller of those victims and every way it spends a cycle: the offsets (x of the powered cell minus x of the piston, at tick 0) at
which a segment of any phase or word gives power when it fires and never at a wrong moment. A piston takes turns in several roles: 'all' counts only what is right in all of them. Physics: World.fires and World.trouble of exact_layout.py."""
import sys, itertools, collections
import view as V, exact_layout as E, partners as Q
KINDS = {'red': (E.POWER, E.STILL), 'obs+glue': (E.POWER, E.PULSE), 'obs->piston': (E.POINT, E.PULSE, 1), 'rod->piston': (E.POINT, E.STILL, 1)}
def table(W, q, words):
    """{(name of the source, kind): [(side, offset)]} for a piston, right in all of its roles."""
    out = {}; first = len(W.segments)
    for z, (name, track) in enumerate(words, first):
        W.segments = W.segments[:first] + [None] * (z - first) + [track]
        for kname, kind in KINDS.items():
            good = [(side, d) for side in (True, False) for d in range(-9, 10) if all(W.fires(kind, z, q, r, side, d, shot) for r in q.roles for shot in r.shots) and not any(W.piston_clash(kind, z, q, r, side, d, t) for r in q.roles for t in range(W.c))]
            if good: out[name, kname] = good
    W.segments = W.segments[:first]; return out
if __name__ == '__main__':
    w, W = V.world(sys.argv[1]); W.trouble.cache_clear() if hasattr(W.trouble, 'cache_clear') else None
    words = [(f'{b}{k}', E.Track(12, [i for i, c in enumerate(Q.P.word(b, k)) if c == '1'])) for b in 'AKG' for k in range(6 if b != 'G' else 3)]
    name = {tuple(sorted(t.on)): n for n, t in words}; seen = set()
    for q, x, who, lane in V.pistons(w, W):
        if sys.argv[2:] and str(q.victim) not in sys.argv[2:]: continue
        roles = tuple((tuple(sorted(r.track.on)), r.fire) for r in q.roles); key = (q.victim, q.sticky, roles)
        if key in seen: continue
        seen.add(key); con = x + W.contact(q, q.roles[0]); src = {s for r in q.roles for by in r.by for s in by} - {q.victim}
        print(f"{'pull' if q.sticky else 'push'} of {q.victim} ({name.get(tuple(sorted(W.segments[q.victim].on)))}) by {[(s, name.get(tuple(sorted(W.segments[s].on)))) for s in src]}, fires {[r.fire for r in q.roles]}")
        for (n, k), good in table(W, q, words).items(): print(f"    {n:3} {k:12} beside {[d for s, d in good if s]} in lane {[d for s, d in good if not s]}")
