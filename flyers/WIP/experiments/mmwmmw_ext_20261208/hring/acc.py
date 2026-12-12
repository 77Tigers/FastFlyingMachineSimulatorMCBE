"""Accumulate helper self-drives: for each helper in order, grow K cells then drive (5 s), keep the first success.
usage: python acc.py IN.pkl OUT.pkl H1 H2 ... [--cap N] [--ks 2,4,3,5] [-- drive.py options]"""
import sys, pickle, copy, subprocess
import v1add  # sets sys.path
args = sys.argv[1:]
extra = []
if '--' in args: i = args.index('--'); extra = args[i+1:]; del args[i:]
cap = '18'; ks = [2, 4, 3, 5]
if '--cap' in args: i = args.index('--cap'); cap = args[i+1]; del args[i:i+2]
if '--ks' in args: i = args.index('--ks'); ks = [int(k) for k in args[i+1].split(',')]; del args[i:i+2]
src, out, helpers = args[0], args[1], args[2:]
def driven(d):
    return {p.victim for p in d.pistons}
cur = src
for h in helpers:
    if h in driven(pickle.load(open(cur, 'rb'))): print(h, 'already driven'); continue
    ok = False
    for K in ks:
        subprocess.run([sys.executable, 'grow.py', cur, h, str(K), '_acc_g.pkl'], capture_output=True)
        r = subprocess.run([sys.executable, 'drive.py', '_acc_g.pkl', h, '_acc_d.pkl', '--budget', '5', '--cap', cap] + extra,
                           capture_output=True, text=True, timeout=30)
        last = [l for l in r.stdout.splitlines() if l.startswith('ok ') or l.startswith('max load')]
        print(h, 'K', K, last, flush=True)
        if 'ok True' in r.stdout:
            from sym import symmetrize
            b0 = pickle.load(open(cur, 'rb')); n0 = pickle.load(open('_acc_d.pkl', 'rb'))
            s = symmetrize(b0, n0); es = s.check()
            print('  sym errors', len(es), es[:2], flush=True)
            pickle.dump(s if not es else n0, open(out, 'wb')); cur = out; ok = True; break
    if not ok: print(h, 'FAILED')
print('final', cur)
