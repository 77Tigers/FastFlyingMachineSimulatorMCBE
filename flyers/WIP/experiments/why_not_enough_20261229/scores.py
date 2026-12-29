"""What the formula of the first layout says: scores.py EXE COUNT WAY.. (WAY as in compare.py). Per graph of `tune` and way the middle and lowest score of COUNT first layouts, and ms each."""
import os, re, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare
exe, count, ways = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
def one(job):
    name, way = job; env = compare.settings(way, name)
    if env.get('HINT') == '1':
        if not os.path.exists(env['HINT']): return '-'
    said = subprocess.run([exe, 'build', '--timing', compare.timing(name), '--steps', '15000', '--builders', '1'], capture_output=True, text=True, env=dict(os.environ, SCORES=count, SHOW='1', **env)).stdout
    s = [float(v) for v in re.findall(r'^score ([\d.]+)', said, re.M)]
    return f"{st.median(s):5.1f} {min(s):5.1f} {re.search(r'ms (.*)', said)[1]:>5}" if s else 'none'
names = compare.SETS[os.environ.get('SET', 'tune')]; jobs = [(n, w) for n in names for w in ways]
for k, w in enumerate(ways): print(k, w)
with ThreadPoolExecutor(int(os.environ.get('JOBS', 6))) as pool: got = dict(zip(jobs, pool.map(one, jobs)))
for n in names: print(f'{n[:30]:30}', ' | '.join(f'{got[n, w]:>17}' for w in ways))
