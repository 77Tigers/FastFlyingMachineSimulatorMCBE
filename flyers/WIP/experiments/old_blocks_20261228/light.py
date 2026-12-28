"""A log of breed.py for a folder of flyers, so that a search can go on from them: light.py EXE OUT FLYER.. (copies them; the 60 lightest)"""
import json, os, shutil, sys; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import breed, graphs, next_step
exe, out = os.path.abspath(sys.argv[1]), sys.argv[2]; os.makedirs(out + '/flyers', exist_ok=True)
def look(f):
    try: return (f, *graphs.look(exe, f))
    except Exception: return None
with ThreadPoolExecutor(14) as p: G = sorted((g for g in p.map(look, sys.argv[3:]) if g), key=lambda g: next_step.level(g[2]))[:60]
with open(out + '/log.jsonl', 'w') as log:
    for f, g, l in G: n = os.path.basename(f); shutil.copy(f, out + '/flyers/' + n); log.write(json.dumps(dict(name='start', moves=g[0][0].count('1'), cycle=len(g[0][0]), size=len(g[0]), seed=0, steps=36000, loads=l, seconds=20, thinking=1, graph=breed.name_of(g), parent=None, flyer=n, text=graphs.text(g))) + '\n')
print(len(G), 'flyers, levels', [round(next_step.level(g[2]), 2) for g in G[:8]])
