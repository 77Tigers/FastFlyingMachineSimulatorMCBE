"""How far does each segment of the push loop reach back, and what does it weigh? reaches.py FLYER..   e = push contact minus the glue that brings the pushers of the next one, x corrected for time (partners.mean). Around a loop of three the law says: sum 7."""
import sys, os, collections, view as V, budget as B, partners as Q
def planes(W, every, s, r):
    """Of segment s: the planes of its push contacts, and of the glue with which it brings pushers to r."""
    m = Q.mean(''.join('1' if t in W.segments[s].on else '0' for t in range(12)))
    con = [x + W.contact(q, q.roles[0]) + m for q, x, who, _ in every if q.victim == s and not q.sticky]
    car = [min(o.at(t) + x - W.segments[s].made(t) + m for o in q.roles for t in o.track.on if s in o.by[t]) for q, x, who, _ in every if q.victim == r and not q.sticky and s in who]
    return con, car
if __name__ == '__main__':
    for f in sys.argv[1:]:
        try: rings = list(B.loops(f))
        except Exception as e: print(os.path.basename(f), 'not read', e); continue
        if not rings: continue
        w, W = V.world(f); every = V.pistons(w, W)
        for r in rings:
            out = []
            for i, s in enumerate(r['ring']):
                con, car = planes(W, every, s, r['ring'][i - 1]); l, b, p = r['segs'][i]
                out.append((round(sum(con) / len(con) - sum(car) / len(car), 1) if con and car else None, f'{b}+{p}'))
            print(f"{os.path.basename(f)[:-6]:36}", ' '.join(f'e{e}:{b}' for e, b in out), flush=True)
