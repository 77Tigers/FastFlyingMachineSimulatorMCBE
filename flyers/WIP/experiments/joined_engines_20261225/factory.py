"""Makes many flyers of a few graphs, of any speed, and polishes the promising ones longer and longer: factory.py EXE OUT MINUTES FLYER..
Everything is built anew from nothing (60,000 steps per segment). Then a flyer goes through stages of `explore --same`: 60, 180, 480 and 900 seconds. About 1 in 3 goes on from one stage to the next, always the one that is worth the lowest PL (`screen.worth`)
and has not gone on yet. OUT/log.jsonl keeps all, so it goes on where it stopped. New bests are printed."""
import collections, os, re, statistics as st, subprocess, sys, time, json
import screen
exe, out, minutes, flyers = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), sys.argv[4:]; os.makedirs(out, exist_ok=True); log = os.path.join(out, 'log.jsonl'); end = time.time() + 60 * minutes
STAGES = [0, 60, 180, 480, 900]; SHARE = 1 / 3; rows = [r for r in screen.rows_of(log) if r['loads']]; value = lambda r: screen.worth(r['loads']); best = min(map(value, rows), default=999)
graphs = {os.path.basename(f)[:-6]: screen.read(exe, f) for f in flyers}; seeds = collections.Counter(r['graph'] for r in screen.rows_of(log) if r['stage'] == 0)
def add(**r):
    global best
    open(log, 'a').write(json.dumps(r) + '\n')
    if not r['loads']: return
    rows.append(r)
    if value(r) < best - 1e-3: best = value(r); print(f"{time.strftime('%H:%M')} worth {best:.2f}, PL {max(r['loads'])}, stage {r['stage']}: {sorted(r['loads'], reverse=True)} {r['file']}", flush=True)
while time.time() < end:
    used = {r['of'] for r in rows}; many = collections.Counter(r['stage'] for r in rows); stage = 0
    for s in range(len(STAGES) - 1, 0, -1):
        ready = [r for r in rows if r['stage'] == s - 1 and r['file'] not in used]
        if ready and many[s] < SHARE * many[s - 1] - .5 and time.time() + STAGES[s] < end + 60: stage = s; break
    if stage:
        r = min(ready, key=value); f = r['file'].replace('.flyer', f'-{stage}.flyer')
        said = subprocess.run([exe, 'explore', os.path.join(out, r['file']), str(STAGES[stage]), str(len(rows)), os.path.join(out, f), '--same'], capture_output=True, text=True).stdout; m = re.findall(r'loads \[(.*?)\]', said)
        add(graph=r['graph'], stage=stage, of=r['file'], file=f if m else r['file'], loads=[int(x) for x in m[-1].split(',')] if m else r['loads'])
    else:
        name = min(graphs, key=lambda g: seeds[g]); seeds[name] += 1; f = f'{name}_{seeds[name]}'; add(graph=name, stage=0, of=None, file=f + '.flyer', loads=screen.build(exe, graphs[name], 330000, seeds[name] + 100, os.path.join(out, f)))
for s in range(len(STAGES)):
    for g in graphs:
        L = sorted(value(r) for r in rows if r['stage'] == s and r['graph'] == g)
        if L: print(f'stage {s} ({STAGES[s]} s) {g:44} {len(L):3} flyers, worth: middle {st.median(L):.2f}, best {[round(x, 2) for x in L[:5]]}')
