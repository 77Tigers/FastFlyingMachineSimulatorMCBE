"""Pushes blocks away from some of the heaviest segments for a short time (`extra`: these count so much heavier), then goes on without that; keeps what is not heavier. Does that get further than just going on, in the same time?

    python kicks.py EXE SECONDS JOBS FLYER..

Every flyer is tried with both ways. out/kicks.jsonl: one line per flyer and way, with the level after every step."""
import ctypes, json, os, random, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step

exe, seconds, jobs, flyers = os.path.join(ROOT, 'target/release', sys.argv[1] + '.exe'), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
out = os.path.join(HERE, 'out', 'kicks'); os.makedirs(out, exist_ok=True); lock = threading.Lock()
SHORT, LONG = 300, 1200  # steps for a flyer of 10 segments


def build(graph, old, extras, steps, seed, new):
    """The loads (without the extra) of the flyer that it writes, or None."""
    with open(new + '.t', 'w') as f:
        f.write(graphs.text(graph) + ''.join(f'extra {s} {n}\n' for s, n in extras.items()))
    said = subprocess.run([exe, 'build', '--timing', new + '.t', '--steps', str(steps * len(graph[0]) // 10), '--seed', str(seed), '--builders', '1', '--from', old, '-o', new], capture_output=True, text=True).stdout
    return graphs.look(exe, new)[1] if '(0 problems)' in said else None


def go(job):
    start, way = job
    name = os.path.join(out, f'{os.path.splitext(os.path.basename(start))[0]}_{way}')
    rng, (graph, loads), end = random.Random(name), graphs.look(exe, start), time.time() + seconds
    shutil.copy(start, name + '.flyer')
    level, path = next_step.level(loads), []
    while time.time() < end:
        old, extras = name + '.flyer', {}
        if way == 'kick':
            heavy = [s for s, l in enumerate(loads) if l == max(loads)]
            extras = {s: rng.randint(1, 3) for s in rng.sample(heavy, min(len(heavy), rng.randint(1, 3)))}
            if not build(graph, old, extras, SHORT, rng.randrange(10 ** 6), name + '_a.flyer'):
                continue
            old = name + '_a.flyer'
        new = build(graph, old, {}, LONG + (0 if way == 'kick' else SHORT), rng.randrange(10 ** 6), name + '_b.flyer')
        if new and next_step.level(new) <= level + 1e-9:
            os.replace(name + '_b.flyer', name + '.flyer')
            loads, level = new, next_step.level(new)
        path.append(round(next_step.level(new), 3) if new else None)
    row = dict(flyer=os.path.basename(start), way=way, before=next_step.level(graphs.look(exe, start)[1]), level=level, loads=loads, path=path, text=graphs.text(graph))
    with lock, open(out + '.jsonl', 'a') as f:
        f.write(json.dumps(row) + '\n')
    return row


with ThreadPoolExecutor(jobs) as pool:
    rows = list(pool.map(go, [(f, way) for f in flyers for way in ('kick', 'on')]))
for a, b in zip(rows[::2], rows[1::2]):
    print(f"{a['flyer']:44} {a['before']:.2f}: kick {a['level']:.2f} ({len(a['path'])}), on {b['level']:.2f} ({len(b['path'])})", flush=True)
