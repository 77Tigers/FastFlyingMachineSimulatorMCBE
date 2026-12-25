"""Makes many flyers of a few graphs, and polishes the best ones longer and longer: factory.py EXE OUT MINUTES FLYER..
The graphs are those of the FLYERs, everything is built anew from nothing. A flyer goes through stages of polishing with `explore --same`: 0 = as built (600,000 steps per 18 segments), then 60, 180, 480 and 900 seconds. The next step is always the stage
with the fewest flyers compared with its share: about 1 in 3 goes on from one stage to the next, the best that has not been polished yet. Everything is in OUT/log.jsonl, so it goes on where it stopped. New bests are printed."""
import collections, json, os, re, subprocess, sys, time
import screen
exe, out, minutes, flyers = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), sys.argv[4:]; os.makedirs(out, exist_ok=True); log = os.path.join(out, 'log.jsonl'); end = time.time() + 60 * minutes
STAGES = [0, 60, 180, 480, 900]; SHARE = 1 / 3
rows = [json.loads(l) for l in open(log)] if os.path.exists(log) else []; over = lambda l: sum(max(0, x - 14) for x in l)
price = lambda r: screen.price(r['loads'], 1)  # the graphs of one factory should have the same number of engines
graphs = {}
for f in flyers:
    text = subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout; name = os.path.basename(f)[:-6]; graphs[name] = os.path.join(out, name + '.t'); open(graphs[name], 'w').write(text.split('\n', 1)[1])
best = min((over(r['loads']) for r in rows), default=99)
def add(**r):
    global best
    rows.append(r); open(log, 'a').write(json.dumps(r) + '\n'); o = over(r['loads'])
    if o < best or o == best and r['stage'] >= 2: print(f"{time.strftime('%H:%M')} {o} too many, {sum(r['loads'])} of {14 * len(r['loads'])}, stage {r['stage']}: {sorted(r['loads'], reverse=True)} {r['file']}", flush=True)
    best = min(best, o)
while time.time() < end and best > 0:
    used = {r['of'] for r in rows}; many = collections.Counter(r['stage'] for r in rows); stage = 0
    for s in range(len(STAGES) - 1, 0, -1):
        ready = [r for r in rows if r['stage'] == s - 1 and r['file'] not in used]
        if ready and many[s] < SHARE * many[s - 1] - .5: stage = s; break
    if stage and time.time() + STAGES[stage] < end + 60:
        r = min(ready, key=price); f = r['file'].replace('.flyer', f'-{stage}.flyer')
        said = subprocess.run([exe, 'explore', os.path.join(out, r['file']), str(STAGES[stage]), str(len(rows)), os.path.join(out, f), '--same'], capture_output=True, text=True).stdout; m = re.findall(r'loads \[(.*?)\]', said)
        if m: add(graph=r['graph'], stage=stage, of=r['file'], file=f, loads=[int(x) for x in m[-1].split(',')])
        else: add(graph=r['graph'], stage=stage, of=r['file'], file=r['file'], loads=r['loads'])
    else:
        name = min(graphs, key=lambda g: sum(r['graph'] == g and r['stage'] == 0 for r in rows)); seed = 1 + sum(r['graph'] == name and r['stage'] == 0 for r in rows); n = open(graphs[name]).read().count('word'); f = f'{name}_{seed}.flyer'
        said = subprocess.run([exe, 'build', '--timing', graphs[name], '--steps', str(600000 * n // 18), '--seed', str(seed + 100), '-o', os.path.join(out, f)], capture_output=True, text=True).stdout; m = re.search(r'loads \[(.*?)\]', said)
        if m and '(0 problems)' in said: add(graph=name, stage=0, of=None, file=f, loads=[int(x) for x in m[1].split(',')])
        else: add(graph=name, stage=0, of=None, file=f, loads=[99] * n)
for s in range(len(STAGES)):
    for g in graphs:
        L = [over(r['loads']) for r in rows if r['stage'] == s and r['graph'] == g and r['loads'][0] < 99]
        if L: print(f'stage {s} ({STAGES[s]} s) {g:44} {len(L):3} flyers, too many: mean {sum(L) / len(L):.1f}, best {sorted(L)[:6]}')
