"""Which flyers of two chains with a tip have a front that needs nothing from the back? alone.py KEEP FLYER..: only KEEP segments per chain stay; counts the pistons that then have no power, and the loads of what stays."""
import sys; from concurrent.futures import ThreadPoolExecutor; from pieces import *
keep = int(sys.argv[1])
def one(j):
    n, f = j
    try: p = pair(f)
    except Exception as e: return None
    q = only(p, {s for s in p['segments'] if s[1] <= keep}); t = f'out/alone_{n}'; open(t + '.txt', 'w').write(text(q)); r = subprocess.run([EXE, 'arrange', '-', t + '.txt', t + '.flyer'], capture_output=True, text=True).stdout.splitlines()
    if not r or not r[0].startswith('loads'): return None
    l = eval(r[0][6:]); names = list(q['segments']); bad = [q['pistons'][int(x.split()[1])][0]['victim'] for x in r if x.startswith('      piston') and x.split()[1].isdigit()]; bad = [b for b in bad if b[1] < keep - 1]
    return len(bad), max(l), sum(x > 5 for x in l), f, bad, l
with ThreadPoolExecutor(8) as p: got = sorted(r for r in p.map(one, enumerate(sys.argv[2:])) if r)
for r in got[:8]: print(*r)
