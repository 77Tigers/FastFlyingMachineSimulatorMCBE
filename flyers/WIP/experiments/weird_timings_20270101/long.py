"""Long builds from nothing for the lightest graphs of some logs, each with other seeds, until the time is over: long.py EXE OUT MINUTES JOBS STEPS TOP LOG..   Every build is a line in OUT/log.jsonl."""
import json, os, sys, threading, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../..')); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
import subprocess; exe, out, minutes, jobs, steps, top = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), *map(int, sys.argv[4:7]); end = time.time() + 60 * minutes; os.makedirs(out + '/flyers', exist_ok=True); best = {}; lock = threading.Lock(); count = [0]
for log in sys.argv[7:]:
    for r in graphs.rows_of(log):
        if r.get('loads') and r.get('text') and not r.get('up'): best[r['text']] = min(best.get(r['text'], 99), float(next_step.level(r['loads'])))
# Of graphs that are as light the smaller ones first: the larger ones are mostly the same with a longer front.
some = sorted(best, key=lambda t: (best[t], t.count('word')))[:top]; print([(round(best[t], 2), t.count('word')) for t in some], flush=True)
def work():
    while end - time.time() > 30:
        with lock: n = count[0]; count[0] += 1
        t = some[n % top]; name = f'{out}/flyers/{n}_{int(time.time())}'; began = time.time()
        try: loads = graphs.build(exe, graphs.parse(t), steps, n + 1, name, builders=1, seconds=end - time.time())
        except subprocess.TimeoutExpired: return
        with lock:
            open(out + '/log.jsonl', 'a').write(json.dumps(dict(name='long', moves=graphs.parse(t)[0][0].count('1'), cycle=len(graphs.parse(t)[0][0]), size=t.count('word'), seed=n + 1, steps=steps, loads=loads, seconds=round(time.time() - began, 1), text=t, flyer=os.path.basename(name) + '.flyer' if loads else None)) + '\n')
            if loads: print(f'{(end - time.time()) / 60:.0f} min left: graph {n % top}: {float(next_step.level(loads)):.2f}', *sorted(loads, reverse=True), f'{time.time() - began:.0f} s', flush=True)
ts = [threading.Thread(target=work) for _ in range(jobs)]; [x.start() for x in ts]; [x.join() for x in ts]
