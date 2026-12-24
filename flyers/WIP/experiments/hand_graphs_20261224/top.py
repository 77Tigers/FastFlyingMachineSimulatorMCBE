"""The lightest tries of evolve.py: top.py OUT [HOW_MANY]   Also how many tries there were, and whether they are still getting lighter."""
import json, sys
r = [json.loads(l) for l in open(sys.argv[1] + '/tries.jsonl')]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
print(len(r), 'tries, the best so far after each eighth:', *(f"{min(x['e'] for x in r[:max(1, len(r) * k // 8)]):.2f}" for k in range(1, 9)))
for x in sorted(r, key=lambda x: x['e'])[:n]: print(f"{x['e']:.2f} PL{x['pl']} {x['loads']} from {x['parent']}  {x['line']}")
