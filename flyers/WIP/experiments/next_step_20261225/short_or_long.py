"""Many short builds of a graph or a few long ones, with the same work? short_or_long.py EXE OUT.jsonl JOBS LOG..   (the lightest graph of every log)"""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs, next_step
exe, out, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]); lock = threading.Lock(); names = {}
for log in sys.argv[4:]: r = min((r for r in graphs.rows_of(log) if r['loads']), key=lambda r: next_step.level(r['loads'])); names[r['text']] = os.path.basename(os.path.dirname(log))
def one(job):
    text, steps, seed = job; path = f'{out}_{names[text]}_{steps}_{seed}'; began = time.time(); loads = graphs.build(exe, graphs.parse(text), steps, seed, path)
    if os.path.exists(path + '.flyer') and (not loads or max(loads) > min(kept.get(text, 99), max(loads))): os.remove(path + '.flyer')
    with lock:
        if loads: kept[text] = min(kept.get(text, 99), max(loads)); open(out, 'a').write(json.dumps(dict(name=names[text], text=text, moves=text.split()[1].count('1'), cycle=len(text.split()[1]), steps=steps, seed=seed, loads=loads, seconds=round(time.time() - began, 1))) + '\n')
kept = {}; todo = [(t, 324000, s) for s in (1, 2) for t in names] + [(t, 36000, s) for s in range(1, 19) for t in names] + [(t, 12000, s) for s in range(1, 55) for t in names]
with ThreadPoolExecutor(jobs) as pool: list(pool.map(one, todo))
for text, name in names.items():
    for steps in (12000, 36000, 324000):
        r = [r for r in graphs.rows_of(out) if r['text'] == text and r['steps'] == steps]; l = sorted(next_step.level(x['loads']) for x in r); print(f"{name:8} {steps // 1000:4}k: {len(l)} builds, {sum(x['seconds'] for x in r):5.0f} s, middle {l[len(l) // 2]:.2f}, lightest", *(f'{x:.2f}' for x in l[:4]))
