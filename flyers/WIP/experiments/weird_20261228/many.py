"""One graph many times with other seeds: many.py EXE LOG.jsonl FLYER_NAME OUT MINUTES JOBS --speed M/C [--steps 108000]. For a graph whose light builds are rare: this says how rare."""
import json, os, random, time, helix; from helix import graphs; import next_step
from concurrent.futures import ThreadPoolExecutor
if __name__ == '__main__':
    arg, add = helix.options(__doc__); import sys; log, name = sys.argv.pop(2), sys.argv.pop(2); a = arg.parse_args(); exe = os.path.abspath(a.exe); os.makedirs(a.out + '/flyers', exist_ok=True); end = time.time() + 60 * a.minutes; rng = random.Random(a.seed)
    g = graphs.parse(next(r for r in graphs.rows_of(log) if r.get('flyer') == name)['text']); m, c = map(int, a.speed.split('/')); out = open(a.out + '/log.jsonl', 'a'); best = [99]
    def one(seed):
        if time.time() > end: return
        t = time.time()
        try: loads = graphs.build(exe, g, a.steps, seed, f'{a.out}/flyers/{seed}', builders=1, seconds=max(1, end - t))
        except Exception: return
        if not loads: return
        level = next_step.level(loads); out.write(json.dumps(dict(name='many', moves=m, cycle=c, size=len(loads), seed=seed, steps=a.steps, loads=loads, seconds=round(time.time() - t, 2), graph=name, text=graphs.text(g), flyer=f'{seed}.flyer')) + '\n'); out.flush()
        if level < best[0]: best[0] = level; print(f'{(end - time.time()) / 60:.1f} min left: {level:.2f}', *loads, seed, flush=True)
    with ThreadPoolExecutor(a.jobs) as pool: list(pool.map(one, [rng.randrange(10 ** 6) for _ in range(10000)]))
