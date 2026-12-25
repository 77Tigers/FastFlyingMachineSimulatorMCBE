"""The solver and the builder in turns, over many flyers: polish2.py OUT SECONDS FLYER..   Solver: one too heavy segment, alone or with one that it touches, has to come to 14 with 2 lanes and 2 planes of room, whatever the others weigh after that. Builder: `explore --same` for 35 s.
The best flyers first, those whose loads had many steps already later, every step once per flyer. OUT/log.jsonl keeps all steps, so the same command goes on. JOBS=3, EXPLORE=.4: so often the builder."""
import sys, os, json, time, random, subprocess, threading, re, bank, hunt, profiles
from concurrent.futures import ThreadPoolExecutor
out, seconds, *files = sys.argv[1:]; os.makedirs(out, exist_ok=True); end = time.time() + float(seconds); log = out + '/log.jsonl'; lock = threading.Lock(); rng = random.Random(time.time()); P = {}; done = set()
over = lambda l: sum(max(0, x - 14) for x in l); value = lambda l: over(l) + .3 * max(l) + .02 * (sum(l) - 14 * len(l))
def add(f, src='', how=''):
    try: w, a, l = bank.graph(f)
    except Exception: return None
    if l and len(w) == len(l) and l not in [p['l'] for p in P.values() if p['src'] == src]: P[f] = dict(w=w, a=a, l=l, src=src); return l
    return l
for f in files: add(f)
if os.path.exists(log):
    for x in open(log):
        r = json.loads(x); done.add((r['src'], r['step']))
        if r['file'] and os.path.exists(r['file']): add(r['file'], r['src'])
def steps(f):
    p = P[f]; hot = [i for i, x in enumerate(p['l']) if x > 14]; s = [str(i) for i in hot]
    for i in hot: s += [','.join(map(str, sorted((i, j)))) for j in {y for v, _, y, _ in p['a'] if v == i} | {v for v, _, y, _ in p['a'] if y == i}]
    return [x for x in dict.fromkeys(s) if (f, x) not in done], [x for x in ('same1', 'same2') if (f, x) not in done]
def work(_):
    while time.time() < end - 36:
        with lock:
            for f in sorted(P, key=lambda f: value(P[f]['l']) + rng.random() * .8 + .25 * sum(P[g]['l'] == P[f]['l'] for g, _ in done if g in P)):
                s, e = steps(f); step = (e and (not s or rng.random() < float(os.environ.get('EXPLORE', .4))) and e[0]) or (s and s[0]) or (e and e[0])
                if step: break
            else: return
            done.add((f, step)); n = f'{out}/{int(time.time() * 100)}.flyer'
        if step.startswith('same'): subprocess.run([hunt.exe, 'explore', f, '35', str(rng.randrange(1000)), n, '--same'], capture_output=True)
        else: subprocess.run([sys.executable, '../../../../tools/exact_layout.py', f, '--free', step, '--near', '2', '--shift', '2', '--pl', '14', '--hard', '--part', '--jobs', '2', '--time', '28', '--out', n], capture_output=True)
        with lock:
            l = add(n, f, step) if os.path.exists(n) else None; open(log, 'a').write(json.dumps(dict(src=f, step=step, file=l and n, loads=l, old=P[f]['l'])) + '\n')
            if l and (value(l) < value(P[f]['l']) - .01 or not step.startswith('same')): print(f"{over(P[f]['l'])} > {over(l)} {step} {l} {n.split('/')[-1]}", flush=True)
with ThreadPoolExecutor(int(os.environ.get('JOBS', 3))) as ex: list(ex.map(work, range(int(os.environ.get('JOBS', 3)))))
print(len(done), 'steps in all; best:'); [print(over(P[f]['l']), P[f]['l'], f) for f in sorted(P, key=lambda f: value(P[f]['l']))[:4]]
