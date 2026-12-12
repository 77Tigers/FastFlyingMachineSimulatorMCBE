"""Slot-level closure test for a set of body words (6-slot cycle, +4).  A body moving at t needs a push fired at t or a
pull fired at t-1.  A piston fired at f is rigid on a host resting at exactly f, f+1, or a hopper carriable in all its
moving slots (carry.py rule).  Power: RB on X with unique offset at f (pushes: not if the victim moves at f-1 while X
rests at f-1 - the contact would drag X's RB), or an observer on X (pulses at t iff X moved at t-1) with unique offset
among X's pulses.  Prints feasible sets and the options per (body, slot)."""
import sys, itertools
from geo import word, mmwmmw, tower
from power import traj_piston, offsets

RACE = True      # pushes only right after the victim rested
STRICT = False   # True: glue may not sit beside the hopper in either frozen slot (old rule); False: checker rule -
                 # only the fire slot matters (touches_unfired_piston); at f+1 the piston is extended, i.e. immovable
def carriable(f, B, victim=None, sticky=True):
    wp = traj_piston(f)
    for t in range(6):
        if not wp[t]: continue
        ok = False
        for n, wx in B.items():
            if not wx[t]: continue
            off = offsets(wp, wx)
            bad = [s for s in range(6) if wx[s] and not wp[s]] if STRICT else ([f] if wx[f] and (sticky or n != victim) else [])
            if any(off[s] == off[t] for s in bad): continue
            ok = True
        if not ok: return False
    return True

def sources(f, B, victim, push):
    wp = traj_piston(f); out = []
    for n, wx in B.items():
        off = offsets(wp, wx)
        if off.count(off[f]) == 1:
            if not (push and n != victim and B[victim][(f - 1) % 6] and not wx[(f - 1) % 6]): out.append('rb:' + n)
        pulses = [t for t in range(6) if wx[(t - 1) % 6]]
        if f in pulses and [off[t] for t in pulses].count(off[f]) == 1: out.append('ob:' + n)
    return out

def hosts(f, B, victim):
    wp = traj_piston(f)
    r = [n for n, wx in B.items() if tuple(wx) == tuple(wp) and n != victim]
    if carriable(f, B, victim): r.append('hop')
    return r

def options(B):
    opts = {}
    for v, wv in B.items():
        for t in range(6):
            if not wv[t]: continue
            o = []
            for kind, f in (('push', t), ('pull', (t - 1) % 6)):
                # a push at t on a victim that moved at t-1 races the pusher's carrier at t-1 (they were adjacent)
                if kind == 'push' and wv[(t - 1) % 6] and RACE: continue
                h = hosts(f, B, v); s = sources(f, B, v, kind == 'push')
                if h and s: o.append((kind, f, h, s))
            opts[(v, t)] = o
    return opts

WORDS = {}
for c in range(3): WORDS[f'M{c}'] = mmwmmw(c)
for w in range(6): WORDS[f'T{w}'] = tower(w)
# other 2-w words
for i, j in itertools.combinations(range(6), 2):
    s = ''.join('w' if t in (i, j) else 'm' for t in range(6))
    if s not in WORDS.values(): WORDS[f'W{i}{j}'] = s

if __name__ == '__main__':
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    if len(sys.argv) > 2: STRICT = True
    pool = [n for n in WORDS if n != 'M0']
    found = []
    for extra in itertools.combinations(pool, k):
        names = ('M0',) + extra
        B = {n: word(WORDS[n]) for n in names}
        o = options(B)
        if all(o.values()):
            # symmetric under +3?
            sh = lambda s: s[3:] + s[:3]
            sym = sorted(WORDS[n] for n in names) == sorted(sh(WORDS[n]) for n in names)
            found.append((not sym, names))
    found.sort()
    for f in found[:40]: print(('SYM ' if not f[0] else '    ') + ' '.join(f[1]), ' '.join(WORDS[n] for n in f[1]))
    print(len(found), 'feasible sets of size', k + 1)
