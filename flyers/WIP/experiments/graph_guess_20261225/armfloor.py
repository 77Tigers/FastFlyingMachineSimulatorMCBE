"""The least that hub, S and arm of a flyer need alone (view.py: x and time as they are, all lanes free, nothing of others): armfloor.py SECONDS START FLYER..   Blocks without pistons."""
import sys, os, collections
files = sys.argv[3:]; sec, start = float(sys.argv[1]), int(sys.argv[2]); sys.argv[1:] = ['out/lp', '0', files[0]]
import share, bank, profiles, view as V
for f in files:
    l, e = profiles.profile(f); w, a, _ = bank.graph(f); c = share.canon(dict(reach=[[*x, y] for x, y in e.items()], w=w, a=a)); w_, W = V.world(f); some = V.pistons(w_, W); real = collections.Counter(x[0] for x in w_['cells'])
    for n, s, r in list(zip(('hub', 'S', 'arm'), c[:3], c[3:]))[int(os.environ.get('SKIP', 0)):]:
        low, got, _ = V.climb(W, [s], some, start, sec, size=5, power=None, weigh=False, margin=1); print(f.split('/')[-1][:34], n, f'load {l[s]} reach {r:g}: blocks {real[s]}, least', got and sum(got.values()) or f'open, at least {low}', flush=True)
