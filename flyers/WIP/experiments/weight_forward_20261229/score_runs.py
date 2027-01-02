"""The lightest builds of whole searches: score_runs.py FOLDER.. """
import json, sys; sys.path.insert(0, '../../../../tools'); import next_step
for d in sys.argv[1:]:
    R = [json.loads(l) for l in open(d + '/log.jsonl')]; ys = sorted(next_step.level(r['loads']) for r in R if r.get('loads')); print(d, len(R), 'builds', sum(r.get('steps', 0) for r in R) // 10 ** 6, 'M steps', [round(y, 2) for y in ys[:8]])
