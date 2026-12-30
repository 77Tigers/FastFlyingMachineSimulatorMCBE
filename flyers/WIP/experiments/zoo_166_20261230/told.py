"""How the pistons get their power: in the flyer, and what the builder tries (told.diff). usage: python told.py TOLD.txt.."""
import sys,collections
for by in ('kind','feeds','pull'):
    C=collections.defaultdict(collections.Counter)
    for f in sys.argv[1:]:
        for l in open(f):
            if l.startswith('TOLD|'):
                _,v,stage,how,label=l.strip().split('|'); kind,_,n=label.partition(' feeds '); C[stage][{'kind':kind,'feeds':n or 'none','pull':how}[by]]+=int(v)
    S=['start','tried','best','kept','end']; print(f'{by:42}',*[f'{s:>8}' for s in S]); T={s:sum(C[s].values()) or 1 for s in S}
    for k in sorted({k for c in C.values() for k in c},key=lambda k:-C['start'][k]): print(f'{k:42}',*[f'{100*C[s][k]/T[s]:7.1f}%' for s in S])
    print(f'{"all":42}',*[f'{T[s]:8}' for s in S])
