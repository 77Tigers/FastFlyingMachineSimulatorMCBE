"""N2 at PL5: the known middle and front (two chains side by side with their tip, FILE from middle_20261227/longer.py), and NO other segments: the two last segments push each other (twist.py, chains of n and n - 1). Only the first FAR segments of each chain are worked on. twist_neat.py FILE FAR STEPS HEAT SEEDS [CUT]   CUT: leave out so many segments at the back of both chains."""
import collections, json, os, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
import twist; from grow import EXE
HERE = twist.HERE; LAB = EXE.replace('lab15', 'lab16'); file, far, steps, heat, seeds = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]); cut = int(sys.argv[6]) if len(sys.argv) > 6 else 0
lines = open(file + '.txt').read().splitlines(); old = [l for l in lines if l.startswith('word')]; L = (len(old) - 5) // 2; best = []
for shorter in (0, 1):
    n, m = (L - cut, L - cut - 1) if shorter else (L - cut - 1, L - cut); new = {len(old) - 1: 0}
    for k, size in ((0, n), (1, m)):
        for u in range(L):
            i = L - u
            if i <= size: new[4 + k * L + u] = i if k == 0 else n + i
    t = twist.text(n, m, (1, m), (0, n)).splitlines(); w = [None] * (n + m + 1)
    for o, s in new.items(): w[s] = old[o]
    t = [' '.join(x.split()[:2]) for x in w] + [l for l in t if not l.startswith('word')]; out, on = [], False; listed = lambda x: x if x in '-*' else ','.join(str(new[int(s)]) for s in x.split(',') if int(s) in new) or '-'
    for l in lines[len(old):]:
        p = l.split(' ')
        if p[0] in ('cell', 'piston'): on = int(p[1]) in new
        if on: out.append(' '.join([p[0], str(new[int(p[1])]), *p[2:]]) if p[0] in ('cell', 'piston') else ' '.join([*p[:6], *map(listed, p[6:])]))
    name = f'{HERE}/out/twn_{os.path.basename(file)}_{n}_{m}'; open(name + '.t', 'w').write('\n'.join(t) + '\n'); open(name + '.txt', 'w').write('\n'.join(w + out)); hot = {n - i for i in range(far)} | {n + m - i for i in range(far)}; field = ','.join('1' if s in hot else '0' for s in range(n + m + 1))
    def one(s):
        r = subprocess.run([LAB, 'lab', name + '.t', name + '.txt', '--phases', f'{steps}:{heat}:0:{field}', '--hold', '5', '--seed', str(s), '-o', f'{name}_{far}_{steps}_{s}.flyer'], capture_output=True, text=True); return (json.loads(r.stdout)['best'], s) if r.stdout.startswith('{') else print(r.stderr[-200:])
    with ThreadPoolExecutor(8) as p: got = [r for r in p.map(one, range(1, seeds + 1)) if r]
    open(HERE + '/out/twist_neat.jsonl', 'a').writelines(json.dumps(dict(name=name, far=far, steps=steps, heat=heat, seed=s, loads=l)) + '\n' for l, s in got)
    for l, s in sorted(got, key=lambda r: (max(r[0]), r[0].count(max(r[0]))))[:3]: print(f'{n}+{m} seed {s} PL', max(l), 'from the back', l[1:n + 1][::-1], l[n + 1:][::-1], 'tip', l[0], flush=True)
