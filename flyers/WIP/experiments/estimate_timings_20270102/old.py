"""Older builds of the database as a log for judge.py: usual timings, long builds, good graphs. old.py OUT   Up to 90 graphs of each of 14 sets, every set a name of its own, as each was built with another effort. None of them is used to fit."""
import json, os, random, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers', 'data')]; import builds, graphs
B = builds.Builds(); rng = random.Random(1); out = open(sys.argv[1], 'w')
for source, speed in [('strange_tasks_20261225__lessons.jsonl', 2.5), ('strange_tasks_20261225__lessons.jsonl', 3.0), ('strange_tasks_20261225__lessons.jsonl', 3.33), ('pulled_roots_20261226__bred3d__log.jsonl', 3.0), ('weight_forward_20261229__n3.jsonl', 3.0), ('pulled_roots_20261226__bred1__log.jsonl', 3.33), ('pulled_roots_20261226__bred6__log.jsonl', 3.33), ('weird_20261228__leaf2__log.jsonl', 3.33), ('weight_forward_20261229__a.jsonl', 3.33), ('weird_20261228__way43__log.jsonl', 3.33), ('graph_guess_20261225__from_lab-graphs__c_twin__log.jsonl', 3.33), ('pulled_roots_20261226__fam57__log.jsonl', 3.57), ('pulled_roots_20261226__score_357_first__log.jsonl', 3.57), ('tight_backs_20261229__paired_2_8.jsonl.builds.jsonl', 2.5)]:
    got = {}
    for w, a, l, h, s in B.db.execute("select words, arrows, loads, how, steps from builds join graphs on graphs.id = graph where source = ? and abs(speed - ?) < .006 and words != '' and steps >= 4000", (source, speed)):
        if h.endswith('?') or any(m != int(m) for *_, m in json.loads(a)): continue
        k = (w, a); got[k] = min(got.get(k, (1e9, 0, 0)), (max(json.loads(l)), sorted(json.loads(l))[::-1], json.loads(l)))
    keys = sorted(got); rng.shuffle(keys)
    for w, a in keys[:90]:
        words = w.split(); g = (words, {(v, k, s): int(m) for v, k, s, m in json.loads(a)}); c = len(words[0]); m = words[0].count('1')
        try: text = graphs.text(g)
        except Exception as e: print(e); break
        out.write(json.dumps(dict(name=f'{m}/{c} {source.split("__")[1][:6]} {"" if source[0] != "s" else "r"}', moves=m, cycle=c, size=len(words), loads=got[w, a][2], burden=0, text=text, seed=0)) + '\n')
    print(source, speed, len(keys), sum(len(k[0].split()) for k in keys) // max(1, len(keys)), 'segments')
