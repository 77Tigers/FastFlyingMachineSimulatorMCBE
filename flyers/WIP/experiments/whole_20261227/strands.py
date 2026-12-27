"""From pulled to pushed along one flyer, for any speed (idea of the user): strands.py MOVES STEPS SEEDS "PULLS PER SEGMENT, FROM THE BACK" ..   e.g. strands.py 2 12000 2 2,2,2,1,1,1,0,0
Segment k begins 2 ticks after segment k - 1. Then move i can be pulled by segment k + i + 1, and every move can be pushed by segment k - m. So m strands run beside each other, and every segment can choose for each move: from the front, or from behind. A segment with j pulls gets its last j moves by pulls (the first ones for MODE=first).
The m segments at the back have nobody behind them (m pulls), the last ones nobody in front. The back needs no loop."""
import collections, sys; from paths import *
def text(m, pulls, first=False):
    n = len(pulls); c = 2 * m + 4; arrows = collections.Counter()
    for k, j in enumerate(pulls):
        for i in range(m):
            by_pull = (i < j) if first else (i >= m - j)
            if by_pull and k + i + 1 >= n: by_pull = False
            if not by_pull and k - m < 0:
                if k + i + 1 >= n: return None
                by_pull = True
            arrows[(k, 'pull', k + i + 1) if by_pull else (k, 'push', k - m)] += 1
    return '\n'.join(['word ' + ''.join('1' if (t - 2 * k) % c in range(0, 2 * m, 2) else '0' for t in range(c)) for k in range(n)] + [f'arrow {v} {w} {s} {x}' for (v, w, s), x in arrows.items()]) + '\n'
def gives(t):
    out = collections.Counter(); [out.update({int(l.split()[3]): int(l.split()[4])}) for l in t.splitlines() if l.startswith('arrow')]; return [out[k] for k in range(t.count('word'))]
if __name__ == '__main__':
    m, steps, seeds = map(int, sys.argv[1:4]); first = os.environ.get('MODE') == 'first'; jobs = []
    for a in sys.argv[4:]:
        t = text(m, list(map(int, a.split(','))), first)
        if not t: print(a, 'does not go'); continue
        name = f'{HERE}/out/strands_{m}_{"f" if first else "l"}_{a.replace(",", "")}'; open(name + '.t', 'w').write(t); jobs += [(a, name, t, s) for s in range(1, seeds + 1)]
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 8))) as pool: got = list(pool.map(lambda j: dict(pulls=j[0], moves=m, first=first, steps=steps, seed=j[3], gives=gives(j[2]), loads=build(j[1], steps, j[3])), jobs))
    open(HERE + '/out/strands.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got)
    for r in sorted((r for r in got if r['loads']), key=lambda r: (max(r['loads']), r['loads'].count(max(r['loads']))))[:int(os.environ.get('SHOW', 8))]: print('pulls', r['pulls'], 'gives', *r['gives'], 'PL', max(r['loads']), r['loads'], flush=True)
