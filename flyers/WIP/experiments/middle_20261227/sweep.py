"""Which endless chains of one repeated segment are possible at a push limit? sweep.py MOVES PL TIME PARALLEL OUT [LAG..]
Goes through all ways in which each segment can get its moves from two others (push or pull, at most FAR copies away) and asks tools/chain_floor.py for each. One line per graph in OUT, those that are there are not asked again."""
import itertools, math, os, subprocess, sys
moves, pl, time, parallel, out = *map(int, sys.argv[1:5]), sys.argv[5]; cycle = 2 * moves + 4; lags = list(map(int, sys.argv[6:])) or range(2, cycle // 2 + 1, 2)
FAR = int(os.environ.get('FAR', 3)); more = os.environ.get('MORE', '').split(); R = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])
done = {l.split('  ')[0] for l in open(out)} if os.path.exists(out) else set()
for lag in lags:
    copies = next(n for n in range(12, 99) if n * lag % cycle == 0); arrows = [f'0{way}{o}' for way in '<>' for o in range(-FAR, FAR + 1) if o]; seen = set()
    asked = [((a, moves),) for a in arrows] + [((a, k), (b, moves - k)) for a, b in itertools.combinations(arrows, 2) for k in range(1, moves)]
    for graph in asked:
        # The same chain seen from its other end.
        if 2 * lag == cycle:
            turned = tuple(sorted((a[:2] + str(-int(a[2:])), k) for a, k in graph))
            if turned in seen: continue
        seen.add(tuple(sorted(graph))); unit = '0 | ' + ' '.join(f'{a}:{k}' for a, k in graph); name = f'lag {lag} {unit}'
        # Copies that never touch are several chains beside each other, not one.
        if name in done or math.gcd(copies, *(int(a[2:]) for a, _ in graph)) > 1: continue
        said = subprocess.run([sys.executable, os.path.join(R, 'tools', 'chain_floor.py'), str(moves), str(cycle), '--unit', unit, '--lag', str(lag), '--copies', str(copies), '--pl', str(pl), '--time', str(time), '--parallel', str(parallel), *more], capture_output=True, text=True, cwd=R)
        lines = (said.stdout + said.stderr).strip().splitlines(); last = next((l for l in lines if l.startswith('step')), lines[-1] if lines else '-')
        with open(out, 'a') as f: f.write(f'{name}  {last}\n')
