"""How a built pattern does its work: pistons per segment, how often each fires, and the blocks per segment. usage: python count.py FILE.. (.txt of patch.py, or flyers)"""
import collections, os, re, subprocess, sys
EXE = os.environ.get('EXE') or '../../../../target/release/graph-construct.exe'
for file in sys.argv[1:]:
    text = subprocess.run([EXE, 'pistons', file], capture_output=True, text=True).stdout
    seg = [tuple(map(int, m)) for m in re.findall(r'segment \d+: load (\d+) = (\d+) glue \+ (\d+) power \+ (-?\d+) pistons', text)]
    pistons = collections.defaultdict(collections.Counter); columns = collections.Counter()
    for m in re.finditer(r'^(push|pull) (\d+) at .*\n((?:   fires .*\n)+)', text, re.M):
        ways = [1 + len(re.findall(r' and ', l.split(' contact')[0])) for l in m[3].splitlines()]
        pistons[int(m[2])][m[1], tuple(ways)] += 1
    print(file, 'PL', max(s[0] for s in seg) if seg else None)
    for v in sorted(pistons): print(f'  segment {v}: {sum(pistons[v].values())} pistons', ', '.join(f"{n} {k} firing {'/'.join(map(str, w))}x" for (k, w), n in sorted(pistons[v].items())), '| load, glue, power, riding', seg[v])
