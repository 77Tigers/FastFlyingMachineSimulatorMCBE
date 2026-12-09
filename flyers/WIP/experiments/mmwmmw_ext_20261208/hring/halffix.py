"""Half strip + ring-only carrier repair: give each pusher that lost a carrier a new one from 1-3 glue cells on any
body (DFS, cap).  usage: python halffix.py IN.pkl OUT.pkl [--cap 18] [--plen 3] [--width 6]"""
import sys, pickle, time
import drive as D
d = pickle.load(open(sys.argv[1], 'rb'))
dl = time.time() + 5
need = sorted({e[2] for e in d.check() if e[0] == 'no_carrier'})
def rec(d, k):
    if k == len(need): return d
    r = D.fix_carriers(d, need[k], dl)
    if r is None: return None
    return rec(r, k + 1)
r = rec(d, 0)
print('ok', r is not None, 'time %.1f' % (time.time() - dl + 5))
if r is not None:
    r.report(); pickle.dump(r, open(sys.argv[2], 'wb'))
