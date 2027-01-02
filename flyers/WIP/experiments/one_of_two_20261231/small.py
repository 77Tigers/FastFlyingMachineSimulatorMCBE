"""Every timing for a few segments, without symmetry, going up (--side: sideways, without pairs): small.py SEGMENTS PL SECONDS JOBS BOX [CYCLE MOVES] [--side] : which of them have a flyer with that push limit? Each timing once, whatever tick it starts at."""
import sys, itertools, subprocess, time
from concurrent.futures import ThreadPoolExecutor, as_completed
args = [x for x in sys.argv[1:] if not x.startswith('--')]; n, pl, seconds, jobs = map(int, args[:4]); box = args[4]; c, m = map(int, args[5:7]) if len(args) > 5 else (8, 2); side = '--side' in sys.argv
words = [w for w in itertools.combinations(range(0, c, 2), m)]; seen, all_ = set(), []
for some in itertools.combinations_with_replacement(words, n):
    turns = [tuple(sorted(tuple(sorted((t + s) % c for t in w)) for w in some)) for s in range(0, c, 2)]
    if min(turns) not in seen: seen.add(min(turns)); all_.append(min(turns))
def one(some):
    text = [f'{"ABCDEFG"[i]}:' + ''.join('m' if t in w else '.' for t in range(c)) for i, w in enumerate(some)]; out = f'out/small_{n}_{pl}_{"s" if side else "u"}_' + '_'.join(x[2:] for x in text) + '.json'
    r = subprocess.run([sys.executable, 'fit.py', out, str(c), str(pl), str(seconds), '2', box, *text, '--free', '--most', '3', '--no-chance', *([] if side else ['--up', '--pairs'])], capture_output=True, text=True)
    lines = [x for x in r.stdout.splitlines() if 'clashes' not in x]; return text, lines, r.stderr[-200:]
if __name__ == '__main__':
    print(len(all_), 'timings', flush=True); began = time.time(); no = open_ = 0
    with ThreadPoolExecutor(jobs) as pool:
        for f in as_completed([pool.submit(one, s) for s in all_]):
            text, lines, wrong = f.result(); found = any('OPTIMAL' in x or 'FEASIBLE' in x.replace('INFEASIBLE', '') for x in lines); open_ += not found and any('UNKNOWN' in x for x in lines); no += not found and not any('UNKNOWN' in x for x in lines)
            if found or wrong: print(f'{time.time() - began:.0f} s', *text, 'pairs:', sum('(False' in x or '(True,' in x and 'makes' in x and 'None' not in x for x in lines), lines[-1][:120] if lines else '', wrong, flush=True)
    print('impossible', no, 'no answer', open_)
