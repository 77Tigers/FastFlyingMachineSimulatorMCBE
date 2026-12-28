"""A loop that makes 13 moves per lap pulls one of its own segments, or pushes the head of the chain 4 times. relieve.py EXE LOG FLYER STEPS SEEDS: the twins of the flyer (all moves of one arrow from the twin), and of each every way
to give one such move to another segment, as a pull of the last move, so that the loops make 12. Goes into the log of grow.py."""
import itertools, json, os, subprocess, sys, re
os.environ['MOST'] = '12'
import grow
exe, log, flyer, steps, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
starts, jobs = grow.read(exe, flyer); n = len(starts); found = {}
twins = [jobs] + [[({**{k: m for k, m in j.items() if k != a}, (a[0], a[1], 1): j[a]} if i == v else j) for i, j in enumerate(jobs)] for v in range(n) for a in jobs[v]]
for t in twins:
    for v, j in enumerate(t):
        for a, m in j.items():
            pull = a[0] == 'pull'
            if m != 4 and not pull: continue
            for s, twin in itertools.product(range(n), (0, 1)):
                if (starts[s] - starts[v]) % 12 != 8: continue
                g = (starts, [({**{k: c for k, c in x.items() if k != a}, **({} if pull else {a: 3}), ('pull', s, twin): 1} if i == v else x) for i, x in enumerate(t)])
                if grow.good(g): found[grow.key(g)] = g
rows = grow.table(log); todo = [k for k in found if len(rows.get(k, [])) < seeds]; print(len(found), 'graphs,', len(todo), 'to build', flush=True)
for k in todo:
    path = os.path.join(os.path.dirname(os.path.abspath(log)), 'relieve.t'); open(path, 'w').write(grow.text(found[k])); L = []
    for s in range(1, seeds + 1):
        said = subprocess.run([exe, 'build', '--timing', path, '--steps', str(steps * 2 * n // 18), '--seed', str(s), '-o', path + f'{s}.flyer'], capture_output=True, text=True).stdout; m = re.search(r'loads \[(.*?)\]', said)
        loads = [int(x) for x in m[1].split(',')] if m and '(0 problems)' in said else None; open(log, 'a').write(json.dumps(dict(graph=k, seed=s, loads=loads)) + '\n')
        if loads:
            L.append(loads); over = sum(max(0, x - 14) for x in loads)
            if over <= 5: os.replace(path + f'{s}.flyer', os.path.join(os.path.dirname(path), f'over{over}_weight{sum(loads)}_relieved_{abs(hash(k)) % 9999}_{s}.flyer'))
    print([sum(max(0, x - 14) for x in l) for l in L], sorted(min(L, key=grow.price), reverse=True) if L else '', flush=True)
