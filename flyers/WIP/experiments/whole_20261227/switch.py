"""N2: four pulled chains around a tube (tube.py) that become pushed chains towards the front, each at its own level (idea of the user: the one that switches leans on its neighbours).
switch.py LEVELS STEPS SEEDS WRAP "LAST/FIRST" ..   LAST = for chain 0 to 3 the level from which its last move is a push by the segment behind it, FIRST = the same for its first move
e.g. 3333/5555: all at once; 2345/3456: one after the other. What nobody can pull is pushed anyway. All PLs are of the whole flyer."""
import collections, sys; from paths import *
def text(levels, wrap, last, first):
    at = lambda c, i: 4 * i + c; arrows = collections.Counter()
    for i in range(levels):
        for c in range(4):
            for s, turn in (((c + 1, i) if c < 3 else (0, i + wrap), first[c]), ((c, i + 1), last[c])):
                if i < turn and s[1] < levels: arrows[at(c, i), 'pull', at(*s)] += 1
                else: arrows[at(c, i), 'push', at(c, i - 1)] += 1
    words = ['word ' + ''.join('1' if (t - 2 * c - 4 * i) % 8 in (0, 2) else '0' for t in range(8)) for i in range(levels) for c in range(4)]
    return '\n'.join(words + [f'arrow {v} {w} {s} {x}' for (v, w, s), x in arrows.items()]) + '\n'
def gives(t):
    out = collections.Counter(); [out.update({int(l.split()[3]): int(l.split()[4])}) for l in t.splitlines() if l.startswith('arrow')]; return [out[k] for k in range(t.count('word'))]
show = lambda l: ' | '.join(' '.join(map(str, l[k:k + 4])) for k in range(0, len(l), 4))
if __name__ == '__main__':
    levels, steps, seeds = map(int, sys.argv[1:4]); wrap = int(sys.argv[4]); jobs = []; texts = {}
    for a in sys.argv[5:]:
        t = texts[a] = text(levels, wrap, *[[int(x) for x in p] for p in a.split('/')]); name = f'{HERE}/out/switch{levels}_w{wrap}_{a.replace("/", "_")}'; open(name + '.t', 'w').write(t); jobs += [(a, name, s) for s in range(1, seeds + 1)]
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 6))) as pool: got = list(pool.map(lambda j: dict(switch=j[0], wrap=wrap, levels=levels, steps=steps, seed=j[2], loads=build(j[1], steps, j[2])), jobs))
    open(HERE + '/out/switch.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got)
    for a in sys.argv[5:]:
        mine = sorted((r['loads'] for r in got if r['switch'] == a and r['loads']), key=lambda l: (max(l), l.count(max(l)))); print(a, 'gives', show(gives(texts[a])), 'PLs', *[f'{max(l)}({l.count(max(l))})' for l in mine])
        if mine: print('   ', show(mine[0]), flush=True)
