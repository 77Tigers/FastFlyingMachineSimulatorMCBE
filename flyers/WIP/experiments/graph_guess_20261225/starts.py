"""The lightest saved flyer of every family that is not known yet: starts.py N"""
import json, sys, os, hunt, family, gclimb
away = gclimb.families(1); best = {}
for l in open(hunt.LOG):
    r = json.loads(l); f = f"{hunt.OUT}/{r['name']}.flyer"
    if r['loads'] and os.path.exists(f):
        k = family.family(r['words'], [tuple(a) for a in r['arrows']])
        if k not in away: best[k] = min(best.get(k, (99,)), (gclimb.worth(r['loads']), f))
print(*[f for _, f in sorted(best.values())[:int(sys.argv[1])]])
