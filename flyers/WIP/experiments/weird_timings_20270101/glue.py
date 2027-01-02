"""How much glue do the pistons of a rhythm need, at the least? For a pattern of copies that each begin SHIFT ticks before the last: the cheapest pistons that together make all moves of one segment. usage: python glue.py OUT.jsonl EXE SECONDS JOBS WORD:SHIFT..   (or from standard input)
A line per rhythm: for every number of pistons the fewest places of glue for all of them together (`graph-construct behaviours --one`)."""
import functools, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
LINE = re.compile(r'0 +(\d+) (push|pull): fires (.*?), glue (\d+), moves .*?(?:, shoves ([01]+))?$')
def turn(w, d): d %= len(w); return w[-d:] + w[:-d] if d else w
def pistons(exe, word, shift, seconds, near=3):
    others = [turn(word, -shift * k) for k in range(-near, near + 1) if k]; others = [w for w in dict.fromkeys(others) if w != word]
    try: said = subprocess.run([exe, 'behaviours', word, *others, '--one'], capture_output=True, text=True, timeout=seconds).stdout
    except subprocess.TimeoutExpired: return None
    c = len(word); best = {}
    for line in said.splitlines():
        m = LINE.match(line)
        if not m or m[5]: continue    # a shove needs no piston for its move, but who shoves has to be light enough for that: two heavy neighbours cannot
        pull = m[2] == 'pull'; fires = [re.match(r'(\d+)(?: \(\+(\d+)\))?', f) for f in m[3].split(' and ')]
        made = frozenset((int(f[1]) + (2 + int(f[2] or 0) if pull else 0)) % c for f in fires)
        best[made] = min(best.get(made, 99), int(m[4]))
    return best
def table(word, best):
    """{number of pistons: least glue}, each move made once."""
    moves = frozenset(t for t, b in enumerate(word) if b == '1')
    @functools.lru_cache(None)
    def rest(left):
        if not left: return {0: 0}
        first, out = min(left), {}
        for made, glue in best.items():
            if first in made and made <= left:
                for n, g in rest(left - made).items(): out[n + 1] = min(out.get(n + 1, 999), g + glue)
        return out
    return rest(moves)
if __name__ == '__main__':
    out, exe, seconds, jobs = sys.argv[1], os.path.abspath(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]); some = sys.argv[5:] or sys.stdin.read().split()
    def go(one):
        w, s = one.split(':'); best = pistons(exe, w, int(s), seconds); return dict(word=w, shift=int(s), table=table(w, best) if best is not None else None)
    with ThreadPoolExecutor(jobs) as pool, open(out, 'w') as f:
        for r in pool.map(go, some): f.write(json.dumps(r) + '\n')
