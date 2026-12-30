"""Is a new design better when half of the asking goes into changing it? python polish.py EXE SPEED:M/C CASES STEPS ASKS JOBS

Per case, with the same number of graphs asked: `random`, the least `burden` of ASKS designs; `polished`, the least of a quarter of them, then changed for the rest and every change kept that has less burden. Both are built with STEPS steps. out/polish.jsonl."""
import ctypes, json, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *4 * ['..'])); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe = os.path.join(ROOT, 'target/release', sys.argv[1] + '.exe'); name, speed = sys.argv[2].split(':'); cases, steps, asks, jobs = map(int, sys.argv[3:7])
space, out, lock = graphs.Space(exe, *map(int, speed.split('/'))), os.path.join(HERE, 'out', 'polish'), threading.Lock(); os.makedirs(out, exist_ok=True)


def ask(inner):
    graph = space.graph(inner)
    said = graphs.whole(graph) and graphs.estimate(exe, graph)
    return (said['burden'], inner, [int(x) for x in said['loads']]) if said and 'text' in said['timing'] else None


def designs(size, rng, count):
    best = None
    while count > 0:
        for inner, _ in sorted((d for d in (space.design(size, rng) for _ in range(300)) if d), key=lambda d: d[1])[:count]:
            count -= 1
            if (one := ask(inner)) and (not best or one[0] < best[0]):
                best = one
    return best


def polish(best, rng, count):
    while count > 0:
        count -= 1
        inner = space.child(best[1], rng, best[2])
        if inner and (one := ask(inner)) and one[0] <= best[0]:
            best = one
    return best


def go(case):
    size, row = random.Random(case).randrange(9, 31), []
    for way in 'random', 'polished':
        rng, began = random.Random(1000 + case), time.time()
        best = designs(size, rng, asks if way == 'random' else asks // 4)
        if way == 'polished':
            best = polish(best, rng, asks - asks // 4)
        thinking, graph = time.time() - began, space.graph(best[1])
        loads = graphs.build(exe, graph, steps, case, os.path.join(out, f'{name}_{case}_{way}'), 1)
        row.append(next_step.level(loads) if loads else 99)
        with lock, open(out + '.jsonl', 'a') as f:
            f.write(json.dumps(dict(name='design', way=way, case=case, asks=asks, moves=space.m, cycle=space.cycle, size=len(graph[0]), steps=steps, seed=case, loads=loads, burden=best[0], thinking=round(thinking, 1), seconds=round(time.time() - began - thinking, 1), text=graphs.text(graph))) + '\n')
    return row


if __name__ == '__main__':
    with ThreadPoolExecutor(jobs) as pool:
        rows = [r for r in pool.map(go, range(cases)) if max(r) < 99]
    more = [b - a for a, b in rows]; middle = sum(more) / len(more); off = (sum((x - middle) ** 2 for x in more) / max(1, len(more) - 1) / len(more)) ** .5
    print(f'{name}: polished - random {middle:+.2f} +- {off:.2f} in {len(rows)} of {cases}; lightest random {sorted(round(a, 2) for a, _ in rows)[:5]}, polished {sorted(round(b, 2) for _, b in rows)[:5]}')
