"""What the root and the front consist of in the lightest build per graph: parts.py EXE LOG.. ([glue for pistons, connecting glue, power, pistons] per segment)."""
import os, subprocess, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
for log in sys.argv[2:]:
    best = {}
    for r in graphs.rows_of(log):
        if r['loads'] and next_step.level(r['loads']) < best.get(r['graph'], (99,))[0]: best[r['graph']] = next_step.level(r['loads']), r
    for y, r in sorted(best.values(), key=lambda b: b[0]):
        here = os.path.dirname(log); t = os.path.join(here, 'now.t'); open(t, 'w').write(r['text'])
        said = subprocess.run([os.path.abspath(sys.argv[1]), 'parts', t, os.path.join(here, f"{r['graph']}_{r['seed']}.flyer.txt")], capture_output=True, text=True)
        print(f'{y:.2f}', [l for l in r['loads'] if l], ' '.join(f'{v}{"<" if k == "push" else ">"}{s}x{n}' for (v, k, s), n in sorted(graphs.parse(r['text'])[1].items())), '\n   ', (said.stdout + said.stderr).strip()[:300])
