"""Which jobs can a segment with two starts (K mmmwmw, G mmwmmw) do for a mmmmww segment A0, and A0 for it? jobs.py EXE
Per word: every push or pull of a single move, the step of the law of reaching back (NOTES.md of five_directions, 7), and who can power that piston without glue of its own: V the victim, S the one that
brings it, and by name any of the other two phases of the loop (A2, A4) if they were there. A * is a redstone block, a ' an observer."""
import sys, os, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here + '/../five_directions_20261224'); exe = os.path.abspath(sys.argv[1]); sys.argv[1] = exe
import paper as P, second_pull as R
P.exe = exe; word = P.word
def feeds(v, s):
    """(kind, move of v) -> who powers it, in the company of v, s and the other phases of the loop."""
    names = {'V': v, 'S': s}
    for k in (0, 2, 4):
        if word('A', k) not in names.values(): names[f'A{k}'] = word('A', k)
    t = subprocess.run([exe, 'free', *names.values()], capture_output=True, text=True).stdout
    t = ''.join(l + '\n' for l in t.splitlines() if l.startswith('word') or l.split()[1] != '0' or l.split()[3] == '1'); f = f'{here}/tmp_{v}_{s}.t'; open(f, 'w').write(t)
    said = subprocess.run([exe, 'spots', f], capture_output=True, text=True).stdout.splitlines(); os.remove(f); got = collections.defaultdict(set); ids = {}; seg = None; order = list(names)
    for i, l in enumerate(said):
        m = re.match(r'segment (\d+)', l); seg = int(m[1]) if m else seg
        m = re.match(r'  \d+ \{([\d, ]+)\}: \[(.*)\]', l)
        if m and seg == 0:
            for q in m[2].split(', '): ids[q] = m[1]
        m = re.match(r'(\d+): (push|pull) 0 fires', l)
        if m and m[1] in ids and ',' not in ids[m[1]]:
            for f in re.findall(r'Feed \{ on: (\w+), direct: \w+, glue: (\w+), near: Near \{ segment: (\d+), .*?relay: (\w+)', said[i + 1]):
                if f[3] == 'None': got[m[2], int(ids[m[1]]) // 2].add(order[int(f[2])] + {'Still': '*', 'Pulse': "'"}[f[0]])
    return got
def line(v, s):
    st = R.steps(v, s); p = feeds(v, s); out = []
    for kind in ('push', 'pull'):
        for t, x in sorted(st.get(kind, {}).items()):
            if t % 2 == 0: w = p.get((kind, t // 2), set()); out.append(f"{kind}{sum(v[:t].count('1') for _ in '1') if v[0] == '1' else t // 2}@{t // 2}({'/'.join(f'{a:+.1f}' for a in sorted(x))} by {' '.join(sorted(w)) or '-'})")
    return '; '.join(out)
A = word('A', 0); others = [f'{b}{k}' for b in 'AKG' for k in range(6 if b != 'G' else 3)]; others.remove('A0')
with ThreadPoolExecutor(3) as pool: rows = list(pool.map(lambda n: (n, line(A, word(n[0], int(n[1]))), line(word(n[0], int(n[1])), A)), others))
for n, a, b in rows: print(f'{n}\n   for A0: {a}\n   by A0:  {b}')
