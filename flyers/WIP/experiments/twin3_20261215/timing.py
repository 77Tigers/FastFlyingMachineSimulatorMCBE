"""Which move slots of a two-body 5-slot flyer can be a push or a pull (slot-level rules; 2026-12-15).
A piston fires at f, is frozen at f and f+1 and rides in f+2, f+3, f+4.  Rules:
  - every ride slot has one carrier: a body that moves then; a contact made in slot s stays while carrier and piston
    both move, so the same body carries the next slot whenever it moves then (no second body may touch);
  - the victim's contact (in front of a pusher, behind a puller) touches the piston when the gap is 0: then the
    victim carries it if it moves, and a pusher must not move into it while it rests;
  - the carrier of slot f+4 still touches at the start of f: it must rest at f (unless it is a pusher's victim);
  - power: a redstone block or observer on some body meets the piston at the start of f and at no other pulse.
    python timing.py            all word pairs with every move driven"""
import itertools
S = 5
WORDS = sorted({w for w in (''.join(p) for p in itertools.product('mw', repeat=S)) if w.count('m') == 3})


def D(w): return [sum(c == 'm' for c in w[:t]) for t in range(S + 1)]


def ok(words, v, s, push):
    """can body v's move at slot s be made by a push (or pull), with some carrier plan?"""
    f = s % S if push else (s - 1) % S
    W = words
    mv = lambda b, t: W[b][t % S] == 'm'
    rides = [(f + k) % S for k in (2, 3, 4)]
    # gap to the victim's contact at the start of f+2
    g = 1 + mv(v, f + 1) if push else 0
    plans = []
    def walk(i, prev, g, plan):
        if i == 3:
            # start of f: pusher needs gap 0, puller needs gap >= 1 and gap - V[f] == 1
            if push and g != 0: return
            if not push and not (g >= 1 and g - mv(v, f) == 1): return
            last = plan[-1]
            if mv(last, f) and not (push and last == v): return
            plans.append(tuple(plan)); return
        t = rides[i]
        if push and g == 0 and not mv(v, t): return   # a pusher would move into its resting victim
        forced = set()
        if g == 0 and mv(v, t): forced.add(v)
        if prev is not None and mv(prev, t): forced.add(prev)
        if len(forced) > 1: return
        cands = forced or {b for b in (0, 1) if mv(b, t)}
        for c in cands:
            walk(i + 1, c, g + (mv(v, t) - 1 if push else 1 - mv(v, t)), plan + [c])
    walk(0, None, g, [])
    if not plans: return None
    # power at the start of f
    def off(b): 
        P = {f: 0}
        for k in range(1, S + 1): P[f + k] = P[f + k - 1] + (0 if (f + k - 1) % S in (f, (f + 1) % S) else 1)
        return {t % S: P[t] - D(W[b])[t % S] - (0 if t < S else 3) for t in range(f, f + S)}
    pw = []
    for b in (0, 1):
        o = off(b)
        if list(o.values()).count(o[f]) == 1: pw.append(f'rb{"AB"[b]}')
        if mv(b, f - 1) and all(o[t] != o[f] for t in range(S) if t != f and mv(b, t - 1)): pw.append(f'obs{"AB"[b]}')
    if not pw: return None
    return plans, pw


if __name__ == '__main__':
    for a, b in itertools.product(WORDS, WORDS):
        if any(a[t] == b[t] == 'w' for t in range(S)): continue
        rows = []
        for v in (0, 1):
            for s in range(S):
                if (a, b)[v][s] != 'm': continue
                got = [('push' if p else 'pull') for p in (True, False) if ok((a, b), v, s, p)]
                rows.append(f'{"AB"[v]}{s}:{"/".join(got) or "-"}')
        if all(not r.endswith('-') for r in rows): print(a, b, ' '.join(rows))
