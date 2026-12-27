"""Can one of the heaviest segments be a block lighter, if nobody gets above the limit that it has now (those below the push limit PL-1 may go up to it)? Exact solver, the heavy ones and their partners free.
one_less.py FLYER NEAR SECONDS JOBS WORKERS [STEPS=1]: free are the segments within STEPS links of the target. Prints and logs (out/one_less.log) the answers; what is found is out/less/FLYER_SEGMENT.flyer"""
import os, re, subprocess, sys, time; from concurrent.futures import ThreadPoolExecutor; from paths import EXE, HERE
f, near, seconds, jobs, workers = sys.argv[1], *map(int, sys.argv[2:6]); steps = int(sys.argv[6]) if len(sys.argv) > 6 else 1; os.makedirs('out/less', exist_ok=True)
T = subprocess.run([EXE, 'timing', f], capture_output=True, text=True).stdout.splitlines(); links = [(int(a[1]), int(a[3])) for l in T if (a := l.split())[0] == 'arrow']; loads = eval(next(l for l in T if l.startswith('loads'))[6:]); pl = max(loads)
def one(s):
    free = {s}
    for _ in range(steps): free |= {x for a, b in links if a in free or b in free for x in (a, b)}
    aim = ','.join(f'{x}:{pl - 1 if x == s else max(pl - 1, loads[x])}' for x in range(len(loads))); out = f'out/less/{os.path.basename(f)[:-6]}_{s}.flyer'; began = time.time()
    said = subprocess.run([sys.executable, os.path.join(HERE, *4 * ['..'], 'tools', 'exact_layout.py'), f, '--free', ','.join(map(str, sorted(free))), '--near', str(near), '--pl', str(pl - 1), '--aim', aim, '--lazy', '--exe', os.path.abspath(EXE), '--jobs', str(workers), '--time', str(seconds), '--out', out], capture_output=True, text=True)
    m = re.findall(r'INFEASIBLE|UNKNOWN|FEASIBLE|OPTIMAL', said.stdout); return s, len(free), m[-1] if m else 'ERROR ' + (said.stdout + said.stderr)[-300:], round(time.time() - began), os.path.exists(out)
with ThreadPoolExecutor(jobs) as pool:
    for r in pool.map(one, [s for s, l in enumerate(loads) if l == pl]):
        line = f'{f} PL{pl} near {near} steps {steps}: segment {r[0]} one less, {r[1]} free: {r[2]} {r[3]} s {"FOUND" if r[4] else ""}'; print(line, flush=True); open('out/one_less.log', 'a').write(line + '\n')
