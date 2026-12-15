"""Slot-level closure test and rider floor for a set of body words (one cycle of S slots, default 6).

Usage: python tools/slot_closure.py BODY [BODY ...] [--assign] [--strict] [--norace] [--budget SEC]
         [--given B,..] [--base B:s=r/s=r,..] [--cap B=N,..]
  --given: these bodies are already driven (their moves need no option); --base: riders they already carry per
  moving slot; --cap: their largest allowed riders (base + new hoppers / rigid pistons).  The floor is then over
  the other bodies.  Example (n4_37's ring at 12 cells, cap 18 -> 6 riders):
  python tools/slot_closure.py T0 T2 T4 M0 M1 M2 --assign --given M0,M1,M2 --cap M0=6,M1=6,M2=6
         --base M0:1=3/2=5/4=3/5=5,M1:0=5/2=4/3=5/5=4,M2:0=4/1=5/3=4/4=5
  BODY = NAME=WORD (WORD over m / w, one letter per slot, m = the body moves +1 in that slot) or a preset:
  M0 M1 M2 (mmwmmw classes, Mc rests at c and c+3) and T0..T5 (mmmmww towers, Tw rests at w and w+1).
  Example: python tools/slot_closure.py M0 T1 T4      (Unit A: the plate closes, the towers do not)

The model (the one tools/spacetime.py checks, reduced to slots): every piston is frozen in its fire slot f and in
f+1 and moves +1 in every other slot (it has a tower word).  A body moving in slot t needs a push fired at t or a
pull (sticky) fired at t-1.  A piston fired at f is
  - rigid on a host H whose word equals the piston's (H rests exactly at f, f+1), or
  - a hopper, if in each of its moving slots some body moving then can carry it (a glue cell beside it) without that
    cell sitting beside it again at the fire slot while the body moves (checker: touches_unfired_piston; with
    --strict the old rule: at neither frozen slot).  A pusher's own victim may touch it at the fire slot.
Race rule (on unless --norace): a push at t on a victim that also moved at t-1 races the pusher's carrier, unless
that carrier is the victim itself: such a push is a hopper carried by its victim in t-1 (bank/pl33/two_body_3bps).
Power: a redstone block on body X with a unique relative offset at the fire slot
(rb:X; not for a push whose victim moved at f-1 while X rested then: the contact would drag X's block), or an
observer on X, which pulses at t iff X moved at t-1, with the fire-slot offset unique among X's pulses (ob:X).

Output: the options of every (body, move slot), and whether every move has one (a necessary condition for a flyer
with these words).  --assign (needs OR-Tools) also picks one option per move and one carrier per hopper and moving
slot so that the largest rider count is smallest: riders of body B in its moving slot s = rigid pistons hosted on B
+ hoppers B carries in s.  Body load >= cells + riders, so this is a floor on (load - cells); it counts each hopper on
one carrier only and ignores power blocks, which are cells of their bodies."""
import sys, itertools, time

PRESETS = {f'M{c}': ''.join('w' if t % 3 == c else 'm' for t in range(6)) for c in range(3)}
PRESETS.update({f'T{w}': ''.join('w' if (t - w) % 6 in (0, 1) else 'm' for t in range(6)) for w in range(6)})


def offsets(wa, wb):
    """offset (a - b) at each slot start, relative to slot 0."""
    o, out = 0, []
    for t in range(len(wa)):
        out.append(o); o += wa[t] - wb[t]
    return out


class Closure:
    def __init__(self, words, race=True, strict=False):
        self.B = {n: tuple(1 if c == 'm' else 0 for c in w) for n, w in words.items()}
        self.S = len(next(iter(self.B.values())))
        assert all(len(w) == self.S for w in self.B.values()), 'all words need the same length'
        adv = {sum(w) for w in self.B.values()}
        assert len(adv) == 1, f'all words must advance equally per cycle, got {adv}'
        self.race, self.strict = race, strict

    def traj(self, f):
        S = self.S
        return tuple(0 if t % S in (f % S, (f + 1) % S) else 1 for t in range(S))

    def carriers(self, f, victim, sticky, race=False):
        """{moving slot of the hopper: [bodies that can carry it there]}; race: only the victim may carry it in f-1"""
        wp = self.traj(f); S = self.S; out = {}
        for t in range(S):
            if not wp[t]: continue
            out[t] = []
            for n, wx in self.B.items():
                if not wx[t]: continue
                off = offsets(wp, wx)
                if self.strict: bad = [s for s in range(S) if wx[s] and not wp[s]]
                else: bad = [f] if wx[f] and (sticky or n != victim) else []
                if any(off[s] == off[t] for s in bad): continue
                if race and t == (f - 1) % S and n != victim: continue
                out[t].append(n)
        return out

    def sources(self, f, victim, push):
        wp = self.traj(f); S = self.S; out = []
        for n, wx in self.B.items():
            off = offsets(wp, wx)
            if off.count(off[f]) == 1:
                if not (push and n != victim and self.B[victim][(f - 1) % S] and not wx[(f - 1) % S]): out.append('rb:' + n)
            pulses = [t for t in range(S) if wx[(t - 1) % S]]
            if f in pulses and [off[t] for t in pulses].count(off[f]) == 1: out.append('ob:' + n)
        return out

    def hosts(self, f, victim, sticky, race=False):
        wp = self.traj(f)
        r = [] if race else [n for n, wx in self.B.items() if wx == wp and n != victim]
        if all(self.carriers(f, victim, sticky, race).values()): r.append('hop')
        return r

    def options(self):
        S = self.S; opts = {}
        for v, wv in self.B.items():
            for t in range(S):
                if not wv[t]: continue
                o = []
                for kind, f in (('push', t), ('pull', (t - 1) % S)):
                    race = kind == 'push' and wv[(t - 1) % S] and self.race
                    h = self.hosts(f, v, kind == 'pull', race); s = self.sources(f, v, kind == 'push')
                    if h and s: o.append((kind, f, h, s))
                opts[(v, t)] = o
        return opts

    def assign(self, budget=4.0, given=(), base=None, cap=None):
        """given: bodies whose moves are already driven (no option picked for them); base[(b, s)]: riders b already
        has in moving slot s; cap[b]: largest riders b may have (base + new).  The floor is over bodies without a cap."""
        base = base or {}; cap = cap or {}
        from ortools.sat.python import cp_model
        opts = self.options()
        opts = {k: o for k, o in opts.items() if k[0] not in given}
        if not all(opts.values()): return None
        m = cp_model.CpModel(); S = self.S
        rid = {(b, s): [] for b, w in self.B.items() for s in range(S) if w[s]}
        choice = {}
        for (v, t), os_ in opts.items():
            ys = []
            for kind, f, hs, _ in os_:
                for h in hs:
                    y = m.NewBoolVar(''); ys.append(y); choice[(v, t, kind, f, h)] = y
                    if h != 'hop':
                        for s in range(S):
                            if self.B[h][s]: rid[(h, s)].append(y)
                    else:
                        race = kind == 'push' and self.B[v][(t - 1) % S] and self.race
                        for s, cs in self.carriers(f, v, kind == 'pull', race).items():
                            zs = [m.NewBoolVar('') for _ in cs]
                            m.Add(sum(zs) == y)
                            for c, z in zip(cs, zs):
                                rid[(c, s)].append(z); choice[(v, t, kind, f, 'hop', s, c)] = z
            m.AddExactlyOne(ys)
        top = m.NewIntVar(0, 8 * len(self.B), 'top')
        for k, xs in rid.items():
            if k[0] in cap: m.Add(sum(xs) + base.get(k, 0) <= cap[k[0]])
            else: m.Add(sum(xs) + base.get(k, 0) <= top)
        m.Minimize(top)
        sol = cp_model.CpSolver(); sol.parameters.max_time_in_seconds = budget; sol.parameters.num_workers = 8
        st = sol.Solve(m)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
        picked = [k for k, y in choice.items() if sol.Value(y)]
        riders = {k: sum(sol.Value(x) for x in xs) + base.get(k, 0) for k, xs in rid.items()}
        return dict(status=sol.StatusName(st), floor=sol.Value(top), bound=sol.BestObjectiveBound(), picked=picked, riders=riders)


def main(argv):
    flags = [a for a in argv if a.startswith('--')]
    budget = 4.0
    if '--budget' in argv: budget = float(argv[argv.index('--budget') + 1])
    names = [a for a in argv if not a.startswith('--') and not (argv.index(a) > 0 and argv[argv.index(a) - 1] in ('--budget', '--given', '--base', '--cap'))]
    words = {}
    for a in names:
        if '=' in a: n, w = a.split('=', 1); words[n] = w
        else: words[a] = PRESETS[a]
    c = Closure(words, race='--norace' not in flags, strict='--strict' in flags)
    opts = c.options()
    for n, w in words.items(): print(f'{n:4} {w}')
    for (v, t), os_ in sorted(opts.items()):
        txt = '; '.join(f"{k}@{t if k == 'push' else (f + 1) % c.S} fired {f} on {'/'.join(h)} power {'/'.join(s)}" for k, f, h, s in os_)
        print(f'  {v} moves at {t}: {txt or "NO OPTION"}')
    given = set(argv[argv.index('--given') + 1].split(',')) if '--given' in argv else set()
    base, cap = {}, {}
    if '--base' in argv:   # B:s=r/s=r,B2:...
        for part in argv[argv.index('--base') + 1].split(','):
            b, rest = part.split(':')
            for sr in rest.split('/'): s_, r_ = sr.split('='); base[(b, int(s_))] = int(r_)
    if '--cap' in argv:
        for part in argv[argv.index('--cap') + 1].split(','): b, n = part.split('='); cap[b] = int(n)
    ok = all(o for (v, t), o in opts.items() if v not in given)
    print('every move has an option' if ok else 'not closable: ' + ', '.join(f'{v}@{t}' for (v, t), o in sorted(opts.items()) if not o))
    if ok and '--assign' in flags:
        t0 = time.time(); r = c.assign(budget, given, base, cap)
        if r is None: print('assignment: none found'); return
        print(f"rider floor {r['floor']} ({r['status']}, bound {r['bound']:.0f}, {time.time() - t0:.1f}s)")
        for k in sorted(k for k in r['picked'] if len(k) == 5):
            v, t, kind, f, h = k
            car = sorted((kk[5], kk[6]) for kk in r['picked'] if len(kk) == 7 and kk[:5] == k)
            print(f'  {v}@{t}: {kind} fired {f} ' + (f'rigid on {h}' if h != 'hop' else 'hopper carried ' + ' '.join(f'{s}:{b}' for s, b in car)))
        for b in words:
            print(f'  riders {b}: ' + ' '.join(f"{s}:{r['riders'][(b, s)]}" for s in range(c.S) if (b, s) in r['riders']))


if __name__ == '__main__':
    main(sys.argv[1:])
