"""All words of 4 moves in 12 ticks, odd ticks too, and who can make all moves of whom alone: who_can.py EXE   A word is written as its rests: 1111 rests a tick after each move (mv4), 0004 is mmmmww, 0202 mmwmmw,
0112 one in between. For every pair: does one segment alone pull, or push, all four moves of the other, without shoving?"""
import sys, re, subprocess, itertools, collections
from concurrent.futures import ThreadPoolExecutor
exe = sys.argv[1]; C = 12
words = [frozenset(p) for p in itertools.combinations(range(C), 4) if all((b - a) % C >= 2 for a, b in zip(p, p[1:] + p[:1]))]; text = lambda w: ''.join('1' if t in w else '0' for t in range(C))
def rests(w): p = sorted(w); r = [(b - a) % C - 2 for a, b in zip(p, p[1:] + p[:1])]; return min(''.join(map(str, r[i:] + r[:i])) for i in range(4))
classes = {}
for w in words: classes.setdefault(rests(w), min(words, key=lambda x: (rests(x) != rests(w), sorted(x))))
def ask(pair):
    v, s = pair; got = collections.defaultdict(set); sure = collections.defaultdict(set)
    for l in subprocess.run([exe, 'behaviours', text(v), text(s)], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'0 +(\d+) (push|pull): fires (.*), moves (.*)$', l)
        if m and 'shoves' not in l and ' and ' not in m[3]:
            got[m[2]].add(int(m[1]))
            if ' or ' not in m[4]: sure[m[2]].add(int(m[1]))
    return {k: (len(got[k]), len(sure[k])) for k in ('push', 'pull')}
jobs = [(v, s) for v in classes.values() for s in words if s != v]
with ThreadPoolExecutor(12) as pool: got = dict(zip(jobs, pool.map(ask, jobs)))
print(len(words), 'words of', len(classes), 'kinds:', *classes)
for k in ('pull', 'push'):
    print(f'\n{k}: which kinds can make all four moves alone (and * without any chance in it), out of all phases'); names = list(classes)
    print('moved by   ' + ' '.join(f'{n:>6}' for n in names))
    for n, v in classes.items():
        row = []
        for m in names:
            some = [got[v, s][k] for s in words if s != v and rests(s) == m]; row.append(f'{sum(a == 4 for a, _ in some)}' + ('*' if any(b == 4 for _, b in some) else ' ') if any(a == 4 for a, _ in some) else f'({max(a for a, _ in some) if some else 0})')
        print(f'{n:9}  ' + ' '.join(f'{r:>6}' for r in row))
