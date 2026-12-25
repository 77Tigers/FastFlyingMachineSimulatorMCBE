"""show.py ROWS BASE: what `turns.py --rows ROWS` wrote, every setting against BASE, paired per graph and seed; the error over all is that of the seeds."""
import collections, json, math, statistics as st, sys
rows = collections.defaultdict(list)
for line in open(sys.argv[1]): g, seed, e, *r = json.loads(line); rows[e, g, seed].append(r)
base = sys.argv[2]; settings = [e for e in dict.fromkeys(k[0] for k in rows) if e != base]; graphs = list(dict.fromkeys(k[1] for k in rows)); avg = lambda l, k: st.mean(r[k] for r in l)
def error(l): return st.stdev(l) / len(l) ** .5 if len(l) > 1 else 0
for e in settings:
    all = []
    for g in graphs:
        both = [(rows[base, g, s], rows[e, g, s]) for (x, y, s) in rows if (x, y) == (e, g) and (base, g, s) in rows]
        if not both: continue
        cpu, clock = [[math.log(avg(n, k) / avg(o, k)) for o, n in both] for k in (0, 1)]; w = [avg(n, 2) - avg(o, 2) for o, n in both]; all.append((st.mean(cpu), st.mean(clock), st.mean(w), error(cpu), error(clock), error(w)))
        print(f'{e:40} {g:26} {len(both):3} seeds  cpu x{math.exp(st.mean(cpu)):.3f}  clock x{math.exp(st.mean(clock)):.3f}  weight {st.mean(w):+.2f} +- {error(w):.2f}')
    m = [st.mean(r[k] for r in all) for k in range(3)]; d = [sum(r[k] ** 2 for r in all) ** .5 / len(all) for k in (3, 4, 5)]
    print(f'{e:40} all: cpu x{math.exp(m[0]):.3f} +- {d[0]:.3f}, clock x{math.exp(m[1]):.3f} +- {d[1]:.3f}, weight {m[2]:+.3f} +- {d[2]:.3f}\n')
