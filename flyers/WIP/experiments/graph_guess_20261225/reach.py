"""How far every segment of the loop of pushes reaches back: reach.py FLYER..   For each: load, the mean place (x at even speed) where it is pushed and pulled, and for each partner that it moves the place of the glue that brings those pistons; reach = the first
less the second. Around every lap the reaches add up to 7. Needs view.py and partners.py of ../pl14_theory_20261225."""
import sys, os
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here + '/../pl14_theory_20261225')
import view as V, partners as Q, bank, family, feats as F
def look(f):
    w, a, l = bank.graph(f); w_, W = V.world(f); every = V.pistons(w_, W); mean = lambda s: Q.mean(''.join('1' if t in W.segments[s].on else '0' for t in range(12))); L = {x for y in family.loops(w, a) for x in y}; out = {}
    for s in range(len(w)):
        con = {k: [x + W.contact(q, q.roles[0]) + mean(s) for q, x, _, _ in every if q.victim == s and q.sticky == (k == 'pull')] for k in ('push', 'pull')}; car = {}
        for q, x, who, _ in every:
            if q.victim == s or s not in who: continue
            at = [o.at(t) + x - W.segments[s].made(t) + mean(s) for o in q.roles for t in o.track.on if s in o.by[t]]
            if at: car.setdefault((q.victim, 'pull' if q.sticky else 'push'), []).append(min(at))
        out[s] = con, car
    return w, a, l, L, out
if __name__ == '__main__':
    avg = lambda v: round(sum(v) / len(v), 1)
    for f in sys.argv[1:]:
        w, a, l, L, out = look(f); src = {(v, k, s) for v, k, s, _ in a}; print('==', os.path.basename(f)[:-6], l)
        for s, (con, car) in out.items():
            c = avg(con['push']) if con['push'] else None; print(f"  {s} {F.NAMES[w[s]]} {'loop ' if s in L else 'front'} load {l[s]:2} |", *[f"{k}ed at {sorted(round(x, 1) for x in v)}" for k, v in con.items() if v], '| reach', ', '.join(f"{'pull' if k == 'pull' else 'push'} {v}: {round(c - avg(x), 1)}" for (v, k), x in sorted(car.items()) if (v, k, s) in src and c is not None))
