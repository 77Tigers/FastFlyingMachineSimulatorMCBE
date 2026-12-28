"""The segments of a flyer with a back and a chain, from the back to the front, with their loads: order.py FLYER"""
import re, subprocess, sys, chain
said = subprocess.run([chain.EXE, 'timing', sys.argv[1]], capture_output=True, text=True).stdout; loads = eval(re.search(r'loads (\[.*?\])', said)[1]); by = {}
dots = re.findall(r'^dot (.*)$', said, re.M)
for v, way, s, n in re.findall(r'arrow (\d+) (\w+) (\d+) (\d+)', said):
    # A dot stands for any of its segments.
    for s in dots[int(s) - len(loads)].split() if int(s) >= len(loads) else [s]: by.setdefault(int(v), []).append((int(s), way, int(n)))
push = {v: [s for s, w, _ in a if w == 'push'] for v, a in by.items()}; far = {}
def depth(v, seen=()): return 0 if v in seen or v not in push or not push[v] else 1 + depth(push[v][0], (*seen, v))
last = max(range(len(loads)), key=lambda v: depth(v)); line = [last]
while push.get(line[-1]) and push[line[-1]][0] not in line: line.append(push[line[-1]][0])
print(' '.join(f'{v}:{loads[v]}' for v in line[::-1])); print('not in it:', {v: loads[v] for v in range(len(loads)) if v not in line}); print({v: by[v] for v in line[:4]})
