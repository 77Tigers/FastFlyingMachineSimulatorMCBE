"""Adds to a log of machine.py the lightest flyer that a build had seen at each moment: lightest_so_far.py EXE MACHINE.jsonl OUT.jsonl (EXE prints LIGHTEST, and stops there with ONLY). Only where the flyer is the same as in the log."""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs
exe, log, out = os.path.abspath(sys.argv[1]), *sys.argv[2:4]; rows = [r for r in graphs.rows_of(log) if r['blocks']]; file = tempfile.mkdtemp() + '/g.t'; text = rows[0]['text']
with open(file, 'w') as f: f.write(text)
def one(r):
    said = subprocess.run([exe, 'build', '--timing', file, '--steps', str(r['steps'] * text.count('word') // 10), '--builders', '4', '--seed', str(r['seed'])], capture_output=True, text=True, env={**os.environ, 'AT': str(r['at']), 'ONLY': '1', 'LEAN': '2.3'}).stderr.splitlines()
    blocks, light = (json.loads(next(x for x in said if x.startswith(k))[n:]) for k, n in (('BLOCKS', 7), ('LIGHTEST', 9)))
    return dict(seed=r['seed'], at=r['at'], lightest=light, same=blocks == r['blocks'])
with ThreadPoolExecutor(4) as pool: got = list(pool.map(one, rows))
print(len(got), 'flyers,', sum(not r['same'] for r in got), 'not the same')
with open(out, 'w') as f: f.writelines(json.dumps(r) + '\n' for r in got if r['same'])
