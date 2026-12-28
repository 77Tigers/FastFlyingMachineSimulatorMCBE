"""What did two searches find that they did not start with? judge.py FOLDER..: for each folder of late.sh the lightest new graphs (level of their lightest flyer)"""
import collections, json, os, sys; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
for d in sys.argv[1:]:
    R = graphs.rows_of(d + '/log.jsonl'); old = {r['graph'] for r in R if r['seed'] == 0}; best = {}; kinds = collections.Counter(r['name'] for r in R if r['seed']); again = {}
    for r in R:
        if r['seed'] and r['loads']: b = again if r['graph'] in old else best; b[r['graph']] = min(b.get(r['graph'], 99), next_step.level(r['loads']))
    v = sorted(best.values()); print(f'{os.path.basename(d):18} new graphs {len(v):4} lightest', [round(x, 2) for x in v[:6]], 'known ones again', [round(x, 2) for x in sorted(again.values())[:3]], dict(kinds))
