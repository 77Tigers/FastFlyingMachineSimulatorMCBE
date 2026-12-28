"""The builds behind the numbers of the page (estimate_20261225), with what the estimate says now: again.py IN.jsonl OUT.jsonl"""
import json, os, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'target/release/graph-construct.exe'); rows = [json.loads(l) for l in open(sys.argv[1])]; rows = [r for r in rows if r['pl']]
def ask(r):
    try: g = json.loads(subprocess.run([EXE, 'estimate'], input=r['graph'], capture_output=True, text=True, timeout=30).stdout); return dict(r, est=g['pl'], loads=g['loads'], extra=g['extra'], strain=g['strain'])
    except (ValueError, subprocess.TimeoutExpired): return None
with ThreadPoolExecutor(14) as p, open(sys.argv[2], 'w') as f: n = [bool(r) and f.write(json.dumps(r) + '\n') for r in p.map(ask, rows)]
print(sys.argv[1], len(rows), sum(map(bool, n)))
