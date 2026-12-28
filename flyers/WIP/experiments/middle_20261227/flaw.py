"""How much of what comes out for a long chain is the builder's own fault? flaw.py MOVES UNIT BEST COPIES,.. STEPS,.. SEEDS   BEST is the PL that an endless chain of this unit is known to reach.
Per number of copies and steps: the PL of the chain, and how many blocks above BEST its segments are, without the first 3 copies (the back can help those) and the last one."""
import sys, time, chain
moves, unit, best, copies, steps, seeds = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), *[list(map(int, x.split(','))) for x in sys.argv[4:6]], int(sys.argv[6])
for n in copies:
    for st in steps:
        began = time.time(); got = [chain.build(moves, n, unit, st, s) for s in range(1, seeds + 1)]; got = [[x for c in g[1][3:-1] for x in c] for g in got if g and not isinstance(g, str)]
        flat = [x for g in got for x in g]; print(f'{n} copies, {st} steps: PL {[max(g) for g in got]}, segments at {best} or below {sum(x <= best for x in flat) / len(flat):.0%}, one above {sum(x == best + 1 for x in flat) / len(flat):.0%}, more {sum(x > best + 1 for x in flat) / len(flat):.0%}, {(time.time() - began) / seeds:.0f} s per build', flush=True)
