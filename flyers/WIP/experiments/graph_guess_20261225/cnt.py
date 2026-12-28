"""counts the answers of arms.py: cnt.py OUT.."""
import json, collections, sys
for f in sys.argv[1:]:
    R = [json.loads(l) for l in open(f + '.jsonl')]; print(f, len(R), len({r['shape'] for r in R}), dict(collections.Counter(' '.join(r['said']) for r in R)))
