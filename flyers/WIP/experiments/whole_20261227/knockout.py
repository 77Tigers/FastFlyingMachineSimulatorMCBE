"""The best flyers of logs (with `text`, `loads` and N.flyer beside them) go on with heat; after each round the better half stays, with half as many steps more: knockout.py OUT FIRST STEPS JOBS HEAT LOG..
One start per graph. Prints every round; OUT/log.jsonl."""
import json, os, sys, threading, time; from concurrent.futures import ThreadPoolExecutor
import evolve as E; from evolve import graphs, then
out, first, steps, jobs, hot = sys.argv[1], *map(int, sys.argv[2:5]), sys.argv[5]; os.makedirs(out, exist_ok=True); best = {}; lock = threading.Lock(); n = len(os.listdir(out)) * 1000
for log in sys.argv[6:]:
    for r in graphs.rows_of(log):
        f = r.get('flyer') or f"{os.path.dirname(log)}/{r['n']}.flyer"
        if r['loads'] and os.path.exists(f) and (r['text'] not in best or then(r['loads']) < then(best[r['text']][0])): best[r['text']] = (r['loads'], f)
pool = sorted(((then(l), t, f, l) for t, (l, f) in best.items()), key=lambda x: x[0])[:first]; print(len(best), 'graphs, first round', len(pool), flush=True)
while True:
    def go(j):
        i, (y, t, f, l) = j; p, o = f'{out}/{n + i}.t', f'{out}/{n + i}.flyer'; open(p, 'w').write(t); began = time.time(); got = E.heat(p, f, steps, hot, n + i, o); os.remove(p)
        with lock: open(out + '/log.jsonl', 'a').write(json.dumps(dict(n=n + i, text=t, loads=got, steps=steps, heat=hot, start=f, seconds=time.time() - began)) + '\n')
        return (then(got), t, o, got) if got and then(got) <= y else (y, t, f, l)
    with ThreadPoolExecutor(jobs) as p: got = sorted(p.map(go, enumerate(pool * max(1, jobs // len(pool)))), key=lambda x: x[0])
    pool = list({t: x for x in reversed(got) for t in [x[1]]}.values())[::-1]; pool.sort(key=lambda x: x[0])  # few flyers get several tries each; the lightest per graph stays
    n += 1000; print(time.strftime('%H:%M'), steps, 'steps, levels', [round(y[0], 2) for y, *_ in pool], flush=True)
    for y, t, f, l in pool[:3]: print('   ', round(y[0], 3), round(y[1], 3), sorted(l, reverse=True), f, flush=True)
    if len(pool) <= 3: break
    pool = pool[:(len(pool) + 1) // 2]; steps = int(steps * 1.5)
