"""Pieces of flyers, to lay out next to each other. A piece is a dict of segments {name: (ticks at which it moves, slime?)}, its blocks and its pistons, as `graph-construct world` gives them.
pair(FLYER): the two chains and the tip of a flyer of middle_20261227/merge.py. Names: (chain, places from the tip), the tip is (0, 0)."""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); EXE = os.path.join(ROOT, 'target', 'release', 'graph-construct.exe'); sys.path.insert(0, os.path.join(ROOT, 'tools')); import exact_layout as X
TURN = {'same': (1, 0, 0, 1), 'left': (0, -1, 1, 0), 'half': (-1, 0, 0, -1), 'right': (0, 1, -1, 0), 'flip z': (1, 0, 0, -1), 'flip y': (-1, 0, 0, 1), 'swap': (0, 1, 1, 0), 'swap back': (0, -1, -1, 0)}
def pair(flyer):
    w = json.loads(subprocess.run([EXE, 'world', flyer], capture_output=True, text=True).stdout); said = subprocess.run([EXE, 'timing', flyer], capture_output=True, text=True).stdout; n = len(w['segments']); dots = re.findall(r'^dot (.*)$', said, re.M); push, pull = {}, {}
    for v, way, s in re.findall(r'^arrow (\d+) (\w+) (\d+) ', said, re.M):
        for q in dots[int(s) - n].split() if int(s) >= n else [s]: (push if way == 'push' else pull).setdefault(int(v), set()).add(int(q))
    tip = next(v for v in range(n) if v not in pull and len(push.get(v, ())) == 2 and all(v in pull.get(s, ()) for s in push[v])); name = {tip: (0, 0)}
    for k, s in enumerate(sorted(push[tip])):
        i = 1
        while s not in name: name[s] = (k, i); i += 1; s = next(iter(push[s]))
    return piece(w, name)
def piece(w, name):
    """The segments that `name` names. A piston stays if everybody who may carry it is there too."""
    pistons = []
    for q, at in zip(w['pistons'], w['at']):
        if q['victim'] not in name: continue
        roles = [dict(r, carry=[[a, [name[s] for s in who if s in name]] for a, who in r['carry']]) for r in q['roles'] if all(a or not who or any(s in name for s in who) for a, who in r['carry'])]
        if roles: pistons.append((dict(q, victim=name[q['victim']], roles=roles), tuple(at)))
    return dict(c=w['c'], segments={name[s]: (list(w['segments'][s]), bool(w['slime'][s])) for s in name}, cells=[(name[s], k, y, z, x) for s, k, y, z, x in w['cells'] if s in name], pistons=pistons)
def only(p, keep):
    """The piece with only these segments. Pistons that a missing one had to carry go."""
    pistons = []
    for q, at in p['pistons']:
        if q['victim'] not in keep: continue
        roles = [dict(r, carry=[[a, [s for s in who if s in keep]] for a, who in r['carry']]) for r in q['roles'] if all(a or not who or any(s in keep for s in who) for a, who in r['carry'])]
        if roles: pistons.append((dict(q, roles=roles), at))
    return dict(p, segments={s: v for s, v in p['segments'].items() if s in keep}, cells=[c for c in p['cells'] if c[0] in keep], pistons=pistons)
def moved(p, turn, dy, dz, dx, ticks, name):
    """The piece somewhere else, turned, `ticks` later, with other names. x is where something is at tick 0, so what moved in the last ticks before that is not yet that far."""
    c = p['c']; a, b, d, e = TURN[turn]; lane = lambda y, z: (a * int(y) + b * int(z) + dy, d * int(y) + e * int(z) + dz); late = lambda ts: sorted((t + ticks) % c for t in ts); less = lambda ts: sum(t + ticks >= c for t in ts); face = lambda f: X.DIRS.index((X.DIRS[f][0], *(g - h for g, h in zip(lane(*X.DIRS[f][1:]), (dy, dz)))))
    kind = lambda k: re.sub(r'\((\d+)\)', lambda m: f'({face(int(m[1]))})', k); out = []
    for q, (y, z, x) in p['pistons']:
        roles = [dict(r, shots=[[(f + ticks) % c, h] for f, h in r['shots']], x=r['x'] - less(r['moves']), moves=late(r['moves']), wait=late(r['wait']), shoves=late(r['shoves']), carry=[[r['carry'][(t - ticks) % c][0], [name(s) for s in r['carry'][(t - ticks) % c][1]]] for t in range(c)]) for r in q['roles']]
        out.append((dict(q, victim=name(q['victim']), roles=roles), (*lane(y, z), int(x) + dx)))
    return dict(c=c, segments={name(s): (late(on), slime) for s, (on, slime) in p['segments'].items()}, cells=[(name(s), kind(k), *lane(y, z), int(x) + dx - less(p['segments'][s][0])) for s, k, y, z, x in p['cells']], pistons=out)
def join(*ps): return dict(c=ps[0]['c'], segments={s: v for p in ps for s, v in p['segments'].items()}, cells=[x for p in ps for x in p['cells']], pistons=[x for p in ps for x in p['pistons']])
def overlap(p, q):
    at = lambda r: {c[2:] for c in r['cells']} | {a for _, a in r['pistons']}; return bool(at(p) & at(q))
def number(p): order = {s: i for i, s in enumerate(p['segments'])}; return order
def text(p):
    """What `arrange - TEXT` and `lab TIMING TEXT` read."""
    order = number(p); pistons = [(dict(q, victim=order[q['victim']], roles=[dict(r, carry=[[a, [order[s] for s in who]] for a, who in r['carry']]) for r in q['roles']]), at) for q, at in p['pistons']]
    return '\n'.join([f'{word(p, s)} {"slime" if p["segments"][s][1] else "honey"}' for s in p['segments']] + [X.text(dict(cells=[(order[c[0]], *c[1:]) for c in p['cells']], pistons=pistons))]) + '\n'
def word(p, s): return 'word ' + ''.join('1' if t in p['segments'][s][0] else '0' for t in range(p['c']))
def timing(p, arrows): order = number(p); return '\n'.join([word(p, s) for s in p['segments']] + [f'arrow {order[v]} {way} {order[s]} {n}' for v, way, s, n in arrows]) + '\n'
if __name__ == '__main__':
    p = pair(sys.argv[1]); print({s: (on, slime, [c[1:] for c in p['cells'] if c[0] == s][:4]) for s, (on, slime) in p['segments'].items() if s[1] < 4})
    for t in (0, 2, 4, 6):
        for turn in TURN:
            f = 'out/piece'; q = moved(only(p, {s for s in p['segments'] if s[1] < 10}), turn, 3, 1, 2, t, lambda s: s); open(f + '.txt', 'w').write(text(q)); r = subprocess.run([EXE, 'arrange', '-', f + '.txt', f + '.flyer'], capture_output=True, text=True); print(t, turn, r.stdout.splitlines()[0] if r.stdout else r.stderr[-150:], len(r.stdout.splitlines()))
