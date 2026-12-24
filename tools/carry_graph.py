"""Carry graph of a flyer: who carries whose pistons.

    python tools/carry_graph.py FLYER [FLYER ...] [--warm TICKS --window TICKS] [--json OUT]

By default it skips 200 ticks and measures 400. If any push count is not whole, the update order decides who
brings some piston, so it measures 6000 ticks instead and the numbers are averages.

Runs `flyer-trace hops --centres --slot 1` and reads, per piston, its owner (the body it pushes or pulls) and the
bodies it rides (carriers). Edges carrier -> owner, separately for pushes and pulls, have:
  moves    pushes / pulls of the owner per cycle credited to this carrier: the last body other than the
           owner that the piston rode before firing. A body's incoming `moves` add up to its moves per
           cycle. One push or pull that moves several bodies counts on an edge to each of them.
  pistons  how many of the owner's pistons ever ride the carrier. Do NOT add these up: a piston that rides
           two bodies counts on both edges.
  w        piston-slots per cycle (one piston riding one move = 1), on the edge to its owner only.
carrier == owner is a self loop: pistons dragged along by the body they act on. Per body: moves, pushes
and pulls received per cycle, piston riders per move (mean and max), max load (blocks moved by its
heaviest move: its cells plus every block riding it; the flyer's PL is the largest) and its mean x y z
at tick 0. The cycle is the smallest period of the body words.
"""
import json, os, re, subprocess, sys
from collections import defaultdict
from fractions import Fraction

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACE = os.path.join(ROOT, 'target', 'release', 'flyer-trace')


def period(words):
    n = len(words[0])
    for p in range(1, n + 1):
        if all(w[i] == w[i % p] for w in words for i in range(n)):
            return p
    return n


def carry(path, warm=40, window=240, _again=False):
    out = subprocess.run([TRACE, 'hops', path, str(warm + window), str(warm), str(window), '--centres', '--slot', '1'],
                         capture_output=True, encoding='utf-8',
                         check=True).stdout
    cells, cen, words, rows, others = {}, {}, {}, [], []
    for ln in out.splitlines():
        if m := re.match(r'body (\S) = (\d+) (\w+) cells', ln):
            cells[m[1]] = (int(m[2]), m[3])
        elif m := re.match(r'centre (\S) (\S+) (\S+) (\S+)', ln):
            cen[m[1]] = tuple(float(v) for v in m.group(2, 3, 4))
        elif m := re.match(r'word (\S) (\S+)', ln):
            words[m[1]] = m[2]
        elif m := re.match(r'\s*(\d+) ([PS][+-][xyz])\s+(.*)', ln):
            rows.append((int(m[1]), m[2], m[3].replace('|', '').split()))
        elif m := re.match(r'\s*(\d+) (\S+)\s+(.*)', ln):
            others.append(m[3].replace('|', '').split())
    slots = len(next(iter(words.values())))  # 1-tick slots
    p = period(list(words.values()))
    p *= 1 + p % 2  # whole redstone ticks
    if slots % p and not _again:
        return carry(path, warm, p * -(-slots // p), True)
    cyc = Fraction(slots, p)
    nodes = {b: dict(id=b, cells=cells[b][0], glue=cells[b][1], x=cen[b][0], y=cen[b][1],
                     z=cen[b][2], moves=float(Fraction(words[b].count('m')) / cyc), push=0.0,
                     pull=0.0, pistons=0, riders=0.0) for b in cells}
    edges = defaultdict(lambda: dict(w=Fraction(0), pistons=0, moves=Fraction(0)))
    unowned = 0
    # a token may name several bodies when one push moves them together (e.g. 'rBA'): then a piston
    # rides all of them, its owner is the body common to all its actions (else the most frequent),
    # and the load of that move is their cells together plus everything riding it
    good = lambda t: t != '' and all(ch in nodes for ch in t)
    for pid, kind, toks in rows:
        fire = [t[1:] for t in toks if t[0] == 'F' and good(t[1:])]
        pull = [t[1:] for t in toks if t[0] == 'R' and good(t[1:])]
        acts = fire + pull
        if not acts:
            unowned += 1
            continue
        common = set(acts[0]).intersection(*acts)
        cnt = defaultdict(int)
        for t in acts:
            for ch in t: cnt[ch] += 1
        o = min(common) if len(common) == 1 else max(cnt, key=lambda ch: (cnt[ch], ch))
        nodes[o]['pistons'] += 1
        nodes[o]['push'] += float(Fraction(len(fire)) / cyc)
        nodes[o]['pull'] += float(Fraction(len(pull)) / cyc)
        rides = defaultdict(int)
        for t in toks:
            if t[0] == 'r' and good(t[1:]):
                for ch in t[1:]: rides[ch] += 1
        # each action is credited to the body that last brought the piston there: the last body other
        # than the owner it rode (in a joint move, the one it rides most on its own); actions before the
        # first such ride in the window wrap around to the last one
        solo = defaultdict(int)
        for t in toks:
            if t[0] == 'r' and len(t) == 2: solo[t[1]] += 1
        brought = [max((ch for ch in t[1:] if ch != o), key=lambda ch: (solo[ch], ch))
                   if t[0] == 'r' and good(t[1:]) and o not in t[1:] else None for t in toks]
        last, also = next((c for c in reversed(brought) if c), o), set()
        for t, c in zip(toks, brought):
            last = c or last
            if t[0] in 'FR' and good(t[1:]):
                kind = 'push' if t[0] == 'F' else 'pull'
                for ch in {o, *t[1:]} - ({last} - {o}):  # one edge for each body it moves
                    edges[(last, ch, kind)]['moves'] += 1 / cyc
                    if ch != o:
                        nodes[ch][kind] += float(1 / cyc)
                        also.add((last, ch, kind))
        for e in also:
            edges[e]['pistons'] += 1
        for c, k in rides.items():
            e = edges[(c, o, 'pull' if pull else 'push')]
            e['w'] += Fraction(k) / cyc
            e['pistons'] += 1
            nodes[c]['riders'] += float(Fraction(k) / cyc)
    per, rid = defaultdict(int), defaultdict(int)  # (moved set, slot) -> pistons / all non-glue riders
    for src, toks in [(1, r[2]) for r in rows] + [(0, t) for t in others]:
        for i, t in enumerate(toks):
            if t[0] == 'r' and good(t[1:]):
                rid[(t[1:], i)] += 1
                per[(t[1:], i)] += src
    for b, n in nodes.items():
        n['max_riders'] = max([v for (k, i), v in per.items() if b in k] or [0])
        n['max_load'] = max([n['cells']] + [sum(nodes[ch]['cells'] for ch in k) + v
                                            for (k, i), v in rid.items() if b in k])
    for n in nodes.values():
        n['riders'] = round(n['riders'] / n['moves'], 2) if n['moves'] else 0.0
        n['push'], n['pull'] = round(n['push'], 2), round(n['pull'], 2)
    es = [dict(src=c, dst=o, w=round(float(e['w']), 2), pistons=e['pistons'],
               moves=round(float(e['moves']), 2), kind=k)
          for (c, o, k), e in sorted(edges.items())]
    rank = {b: i for i, b in enumerate(cells)}  # flyer-trace order = mean x
    nm = lambda c: (lambda i: chr(65 + i) if i < 26 else chr(71 + i) if i < 52 else f'z{i - 51}')(rank[c])
    for n in nodes.values():
        n['id'] = nm(n['id'])
    for e in es:
        e['src'], e['dst'] = nm(e['src']), nm(e['dst'])
    return dict(file=os.path.relpath(path, ROOT).replace('\\', '/'), period_slots=p // 2,
                unowned_pistons=unowned, nodes=list(nodes.values()), edges=es)


def steady(path):
    g = carry(path, 200, 400)
    if any(e['moves'] % 1 for e in g['edges']):
        g = carry(path, 200, 6000)
    return g


def main(a):
    warm, window, js = 200, None, None
    files = []
    i = 0
    while i < len(a):
        if a[i] == '--warm': warm = int(a[i + 1]); i += 2
        elif a[i] == '--window': window = int(a[i + 1]); i += 2
        elif a[i] == '--json': js = a[i + 1]; i += 2
        else: files.append(a[i]); i += 1
    res = []
    for f in files:
        g = carry(f, warm, window) if window else steady(f)
        res.append(g)
        print(f"{g['file']}  cycle {g['period_slots']} slots  unowned pistons {g['unowned_pistons']}")
        for n in g['nodes']:
            print(f"  {n['id']} moves {n['moves']:g} push {n['push']:g} pull {n['pull']:g} "
                  f"pistons {n['pistons']} riders/move {n['riders']:g} max {n['max_riders']} load {n['max_load']}")
        for e in g['edges']:
            print(f"  {e['src']}->{e['dst']} {e['kind']} {e['moves']:g} per cycle "
                  f"(carries {e['pistons']} pistons, {e['w']:g} piston-slots)")
    if js:
        with open(js, 'w') as fh:
            json.dump(res, fh, indent=1)


if __name__ == '__main__':
    main(sys.argv[1:])
