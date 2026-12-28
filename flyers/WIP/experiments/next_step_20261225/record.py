"""Records what building and polishing do, so that ways to choose the next step can be raced over and over afterwards: record.py EXE OUT.jsonl MINUTES NUMBER TIMING..   (a file for `graph-construct build --timing`, or a flyer: only its graph is used)
Every graph is built NUMBER times from nothing, and every flyer goes through all stages of polishing (`explore --same`, STAGES seconds, each from the one before), whether it looks good or not. One line per step: {graph, speed, seed, stage, seconds, loads}. Goes on where OUT stopped,
all graphs in turns."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "joined_engines_20261225"))
import screen as flyers
STAGES = [0] + [float(x) for x in os.environ.get('STAGES', '1,3,9,27').split(',')]; STEPS = int(os.environ.get('STEPS', 2000))  # per 10 segments, for a build: rough, else there is nothing left to choose
def main():
    exe, out, end, number = os.path.abspath(sys.argv[1]), sys.argv[2], time.time() + 60 * float(sys.argv[3]), int(sys.argv[4]); keep = out[:-6] + '_flyers'; os.makedirs(keep, exist_ok=True); graphs = {}
    for f in sys.argv[5:]:
        lines = (subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout if f.endswith('.flyer') else open(f).read()).splitlines()
        graphs[os.path.basename(f).rsplit('.', 1)[0]] = ([l.split()[1] for l in lines if l.startswith('word')], {(int(p[1]), p[2], int(p[3])): int(p[4]) for p in map(str.split, lines) if p and p[0] == 'arrow'})
    done = {(r['graph'], r['seed'], r['stage']): r for r in flyers.rows_of(out)}
    def add(**r): done[r['graph'], r['seed'], r['stage']] = r; open(out, 'a').write(json.dumps(r) + '\n')
    def one(job):
        name, seed = job; g = graphs[name]; path = lambda s: os.path.join(keep, f'{name}_{seed}_{s}'); speed = round(10 * g[0][0].count('1') / len(g[0][0]), 2)
        for s, seconds in enumerate(STAGES):
            if (name, seed, s) in done:
                if not done[name, seed, s]['loads']: return
                continue
            if time.time() + seconds > end: return
            began = time.time()
            if s == 0: loads = flyers.build(exe, g, STEPS, seed, path(0))
            else:
                said = subprocess.run([exe, 'explore', path(s - 1) + '.flyer', str(seconds), str(seed), path(s) + '.flyer', '--same'], capture_output=True, text=True).stdout; m = re.findall(r'loads \[(.*?)\]', said); loads = [int(x) for x in m[-1].split(',')] if m else None
            add(graph=name, speed=speed, seed=seed, stage=s, steps=STEPS, given=seconds, seconds=round(time.time() - began, 1), loads=loads)
            if not loads: return
    with ThreadPoolExecutor(3) as pool: list(pool.map(one, [(n, s) for s in range(1, number + 1) for n in graphs]))
if __name__ == '__main__': main()
