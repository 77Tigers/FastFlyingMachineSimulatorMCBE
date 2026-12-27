"""8: a push in a direction that chance picks. Scrambled flyers of sched.py, straight 0.1 to 0, 16,000 placements; a change that brings the flyer one block further in that direction may be PULL heavier (0.02 = 2%), one back must be as much lighter; not in the last quarter.   pull.py DIRECTIONS PULL.."""
import sys; import lab, sched; from sched import *
lab.EXE = lab.EXE.replace('gc-lab4.exe', 'gc-lab12.exe'); steps = 16000
if __name__ == '__main__':
    count, pulls = int(sys.argv[1]), sys.argv[2:]
    run('pull', [([g, s, p, k], g, begin(g, s), ['--phases', f'{steps}:0.1:0', '--growth', '1.6,1.6', '--pull', p, '--seed', 100 * k + s]) for k in range(count) for s in range(1, 13) for p in pulls for g in GRAPHS if os.path.exists(begin(g, s))], slim=lambda r: dict(went=r['went'], begin=r['begin'], end=r['end'], best=r['best']))
    v = {}; [v.setdefault((x['key'][0], x['key'][1]), {}).setdefault(x['key'][2], []).append(x) for x in rows('pull') if 'best' in x and x['key'][2] in pulls and x['key'][3] < count]; v = {k: d for k, d in v.items() if all(len(d.get(p, [])) == count for p in pulls)}
    rank = lambda x: sorted(x['best'], reverse=True); s = lambda a: f'{np.mean(a):+.2f} +- {np.std(a, ddof=1) / len(a) ** .5:.2f}'
    for p in pulls:
        diff = lambda f, pick: [np.mean([f(x['best']) for x in pick(d[p])]) - np.mean([f(x['best']) for x in pick(d[pulls[0]])]) for d in v.values()]; every, least = (lambda r: r), (lambda r: [min(r, key=rank)])
        print(f'pull {p:>5}: goes {np.mean([abs(x["went"]) for d in v.values() for x in d[p]]):.1f} blocks that way (with sign {np.mean([x["went"] for d in v.values() for x in d[p]]):+.1f}) | against no pull, {len(v)} flyers: level {s(diff(level, every))}, weight {s(diff(weight, every))} | lightest of {count}: level {s(diff(level, least))}, weight {s(diff(weight, least))}', flush=True)
