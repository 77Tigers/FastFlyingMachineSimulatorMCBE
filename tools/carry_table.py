"""Carry segments of a piston against carrier bodies of any word (6-slot cycle).

A piston fired at slot f is frozen at f and f+1 and moves +1 in every other slot (u = t - f = 2..5).  A carrier body
keeps a constant x offset to it only while both move or both rest, so a contact that starts after a change of offset
lasts until the next change: one *segment*.  Its move slots are the slots in which that contact carries the piston.

A segment is invalid when its contact is still there at the start of the fire slot f and the carrier moves at f.
The carrier may then move before the piston fires and drag it (the checker's fire-slot rule).  The piston's own victim
is exempt for a pusher, because the push itself moves it.

    python tools/carry_table.py P=wmmwmm H1=mwmmmw H2=mmwmwm [--fire 1,4] [--victim P] [--sticky]
    python tools/carry_table.py M0 M1 M2 --fire 1 --victim M0     # presets M0-M2 (mmwmmw classes), T0-T5 (mmmmww)
    python tools/carry_table.py M0 M1 M2 --fire 1 --pos M0        # + carrier offsets to the owner M0

For each fire slot it prints every carrier's segments as absolute move slots, marked `!` when invalid.  It then
prints the exact covers of the piston's four move slots that use valid segments only.  With `--pos OWNER` each
segment also shows the carrier cell's x offset to OWNER at the starts of u0..u5 (u = t - f), for a carrier cell
beside the piston, and the piston's own offsets.  The piston starts at -1 (a pusher behind its contact at 0) or, with
`--sticky`, at +3.
"""
import itertools
import sys


def mmwmmw(c):
    return ''.join('w' if t % 3 == c % 3 else 'm' for t in range(6))


def tower(w):
    return ''.join('w' if (t - w) % 6 in (0, 1) else 'm' for t in range(6))


PRESETS = {**{f'M{c}': mmwmmw(c) for c in range(3)}, **{f'T{w}': tower(w) for w in range(6)}}


def segments(f, word, spans=False):
    """[(slots, touches_at_f)] for a piston fired at f against a carrier with this word (+ span if spans)."""
    pm = [t % 6 not in (f % 6, (f + 1) % 6) for t in range(6)]
    cm = [word[t] == 'm' for t in range(6)]
    change = [t for t in range(6) if pm[t] != cm[t]]          # offset changes during these slots
    if not change:                                            # constant offset: one contact for ever
        slots = tuple(t for t in range(6) if pm[t] and cm[t])
        return [(slots, True, [f % 6])] if spans else [(slots, True)]
    out = []
    for i, x in enumerate(change):
        nxt = change[(i + 1) % len(change)]
        span, t = [], (x + 1) % 6                             # contact from the start of x+1 to the end of nxt
        while True:
            span.append(t)
            if t == nxt: break
            t = (t + 1) % 6
        slots = tuple(t for t in span if pm[t] and cm[t])
        # the contact exists at the start of f if f lies in the span and the offset did not change before it
        at_f = f % 6 in span and all(s not in change for s in span[:span.index(f % 6)])
        if slots: out.append((slots, at_f, span) if spans else (slots, at_f))
    return out


def offsets(f, word, owner, start, span=None):
    """x offsets to the owner at the starts of u0..u5: of the piston (span None) or of a carrier cell beside it."""
    pm = [t % 6 not in (f % 6, (f + 1) % 6) for t in range(6)]
    def pos(moves, u):                                        # moves made in slots f .. f+u-1
        return sum(moves[(f + k) % 6] for k in range(u))
    own = [owner[t] == 'm' for t in range(6)]
    piston = [start + pos(pm, u) - pos(own, u) for u in range(6)]
    if span is None: return piston
    cm = [word[t] == 'm' for t in range(6)]
    us = (span[0] - f) % 6                                    # the contact exists at the start of slot f+us
    base = piston[us] + pos(own, us) - pos(cm, us)
    return [base + pos(cm, u) - pos(own, u) for u in range(6)]


def main(argv):
    bodies, fires, victim, sticky, owner = {}, list(range(6)), None, False, None
    it = iter(argv)
    for a in it:
        if a == '--fire': fires = [int(x) for x in next(it).split(',')]
        elif a == '--victim': victim = next(it)
        elif a == '--sticky': sticky = True
        elif a == '--pos': owner = next(it)
        elif '=' in a:
            n, w = a.split('=', 1); bodies[n] = w
        elif a in PRESETS: bodies[a] = PRESETS[a]
        else: sys.exit(f'unknown argument {a}')
    if not bodies: sys.exit(__doc__)
    for n, w in bodies.items():
        assert len(w) == 6 and set(w) <= set('mw'), (n, w)
        print(f'{n:4} {w}')
    for f in fires:
        need = {(f + u) % 6 for u in range(2, 6)}
        print(f'\nfire {f}: piston moves in slots {sorted(need)}')
        start, ow = (3 if sticky else -1), None
        if owner:
            ow = bodies.get(owner, PRESETS.get(owner))
            print(f'  piston offsets to {owner}: {offsets(f, None, ow, start)}')
        valid = []
        for n, w in bodies.items():
            row = []
            for slots, at_f, span in segments(f, w, spans=True):
                bad = at_f and w[f % 6] == 'm' and (sticky or n != victim)
                pos = f'@{offsets(f, w, ow, start, span)}' if owner else ''
                row.append(('!' if bad else '') + '{' + ','.join(map(str, slots)) + '}' + pos)
                if not bad: valid.append((n, slots))
            print(f'  {n:4} ' + ' '.join(row))
        covers = []
        for r in range(1, 5):
            for c in itertools.combinations(valid, r):
                got = [s for _, sl in c for s in sl]
                if set(got) == need and len(got) == 4:
                    covers.append(' + '.join(f'{n}{{{",".join(map(str, sl))}}}' for n, sl in c))
        print('  exact covers:', '; '.join(covers) if covers else 'none')


if __name__ == '__main__':
    main(sys.argv[1:])
