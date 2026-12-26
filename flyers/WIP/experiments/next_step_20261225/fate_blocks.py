"""The flyers of a fate.py log at the moment where they branched: fate_blocks.py EXE FATE.jsonl OUT.jsonl. Builds each again up to there (EXE prints BLOCKS and stops when ONLY is set) and writes its blocks with how its branches ended. The features have to be the same as in the log."""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs
exe, log, out = os.path.abspath(sys.argv[1]), *sys.argv[2:4]
flyers, tmp = {}, tempfile.mkdtemp()
for r in graphs.rows_of(log): flyers.setdefault((r['text'], r['seed'], r['steps'], r['at']), []).append(r)
def one(job):
    k, ((text, seed, steps, at), rows) = job
    with open(f'{tmp}/{k}.t', 'w') as f: f.write(text)
    said = subprocess.run([exe, 'build', '--timing', f'{tmp}/{k}.t', '--steps', str(steps * len(rows[0]['loads']) // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'AT': str(at), 'ONLY': '1'}).stderr
    line = next(x for x in said.splitlines() if x.startswith('BLOCKS')); again = next(x for x in said.splitlines() if x.startswith('FEATURES'))
    same = all(abs(float(v) - rows[0]['features'][n]) < 1e-3 for n, v in (x.split('=') for x in again.split()[1:]))
    return same, dict(text=text, seed=seed, moves=rows[0]['moves'], cycle=rows[0]['cycle'], steps=steps, at=at, features=rows[0]['features'], ends=[r['loads'] for r in rows], **json.loads(line[7:]))
with ThreadPoolExecutor(4) as pool: got = list(pool.map(one, enumerate(flyers.items())))
print(len(got), 'flyers,', sum(not s for s, _ in got), 'not the same as before')
with open(out, 'w') as f: f.writelines(json.dumps(r) + '\n' for s, r in got if s)
