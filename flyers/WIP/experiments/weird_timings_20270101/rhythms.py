"""The map: every rhythm of MOVES moves in CYCLE ticks, and what single pistons can do between copies of it that begin at other times.

usage: python rhythms.py OUT.jsonl MOVES/CYCLE[e].. [--exe graph-construct.exe]      (e: moves at even ticks only)

One line per rhythm: for every start of the one that brings the piston and both kinds, the sets of moves that one piston can make (power is not looked at), and the
fewest pistons with which all moves can be made. Without shoves."""
import collections, functools, itertools, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../../..'))
EXE = sys.argv[sys.argv.index('--exe') + 1] if '--exe' in sys.argv else os.path.join(ROOT, 'target/release/graph-construct.exe')
LINE = re.compile(r'0 +(\d+) (push|pull): fires (.*?), moves [01]+(?: or [01]+)*(, shoves [01]+)?$')

def words(moves, cycle, even):
    """One of every set of rhythms that only begin at other times."""
    step = 2 if even else 1
    def gaps(n, left):
        if n == 1:
            if left >= 2: yield (left,)
            return
        for g in range(2, left - 2 * (n - 1) + 1, step):
            for rest in gaps(n - 1, left - g): yield (g, *rest)
    for g in gaps(moves, cycle):
        if g == min(g[i:] + g[:i] for i in range(moves)): yield ''.join('1' + '0' * (n - 1) for n in g)

def turn(word, d): return word[-d:] + word[:-d] if d else word

def able(word, d):
    """What one piston can do that a copy brings which begins d ticks later: {push|pull: sets of moves}."""
    text = subprocess.run([EXE, 'behaviours', word, turn(word, d)], capture_output=True, text=True).stdout
    out = {'push': set(), 'pull': set()}
    for line in text.splitlines():
        m = LINE.match(line)
        if not m or m[4]: continue
        shots = [(int(a), int(b or 0)) for a, b in re.findall(r'(\d+)(?: \(\+(\d+)\))?', m[3])]
        out[m[2]].add(tuple(sorted((a + (2 + b if m[2] == 'pull' else 0)) % len(word) for a, b in shots)))
    return out

def fewest(moves, sets):
    """The fewest sets that have every move exactly once."""
    sets = sorted({frozenset(s) for s in sets}, key=len, reverse=True); moves = frozenset(moves)
    @functools.lru_cache(None)
    def go(left):
        if not left: return 0
        first = min(left)
        return min((1 + go(left - s) for s in sets if first in s and s <= left), default=99)
    return go(moves)

def look(word, pool=None):
    even = len(word) % 2 == 0 and '1' not in word[1::2]
    lags = range(0, len(word), 2 if even else 1)
    table = {d: able(word, d) for d in lags}
    moves = [i for i, b in enumerate(word) if b == '1']
    every = [s for t in table.values() for some in t.values() for s in some]
    pushes = [s for t in table.values() for s in t['push']]; pulls = [s for t in table.values() for s in t['pull']]
    return dict(word=word, moves=len(moves), cycle=len(word), fewest=fewest(moves, every), only_pulls=fewest(moves, pulls), only_pushes=fewest(moves, pushes),
                table={str(d): {k: sorted(map(list, v)) for k, v in t.items() if v} for d, t in table.items() if any(t.values())})

if __name__ == '__main__':
    args = [a for a in sys.argv[2:] if re.fullmatch(r'\d+/\d+e?', a)]
    with open(sys.argv[1], 'a') as out, ThreadPoolExecutor(12) as pool:
        for a in args:
            m, c = map(int, a.rstrip('e').split('/')); all_ = list(words(m, c, a.endswith('e')))
            count = collections.Counter()
            for r in pool.map(look, all_):
                out.write(json.dumps(r) + '\n'); out.flush(); count[r['fewest']] += 1
            print(f'{a}: {10 * m / c:.3f} bps, {len(all_)} rhythms, fewest pistons {dict(sorted(count.items()))}', flush=True)
