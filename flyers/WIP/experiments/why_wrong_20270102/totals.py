"""All glue, power and pistons of built flyers next to what the estimate says, per graph: totals.py EXE MOST_LEVEL MANY LOG..   (the lightest flyer of every graph, at most MANY per log) and OUT as totals.pkl"""
import sys,os,json,subprocess,collections,numpy as np,pickle
from concurrent.futures import ThreadPoolExecutor
sys.path.append('../../../../tools'); import graphs,next_step
exe,cap,many=os.path.abspath(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); J=[]
for log in sys.argv[4:]:
    best={}
    for r in graphs.rows_of(log):
        f=r.get('flyer') and os.path.join(os.path.dirname(log),'flyers',r['flyer'])
        if r.get('loads') and f and os.path.exists(f):
            y=next_step.level(r['loads'])
            if y<=cap and y<best.get(r['graph'] if 'graph' in r else r['text'],(99,))[0]: best[r.get('graph') or r['text']]=(y,f,r)
    J+=[(log.split('/')[-2],*v) for v in sorted(best.values(),key=lambda v:v[0])[:many]]
def one(j):
    name,y,f,r=j; g,loads=graphs.look(exe,f); s=graphs.estimate(exe,g)
    if not s or 'text' not in s['timing']: return None
    p=subprocess.run([exe,'pistons',os.path.abspath(f)],capture_output=True,text=True).stdout.splitlines(); L=[l.split() for l in p if l.startswith('segment')]
    built=np.array([[int(l[5]),int(l[8]),int(l[11])] for l in L if len(l)>11]); q=s['parts']
    return dict(log=name,level=y,expected=s['expected'],n=len(loads),loads=loads,said=s['loads'],file=f,built=built,parts=np.array([[a['glue'],a['redstone'],a['power'],a['pistons']] for a in q]),graph=g,strain=s['strain'],extra=s['extra'])
with ThreadPoolExecutor(10) as P: R=[x for x in P.map(one,J) if x]
pickle.dump(R,open('out/totals.pkl','wb')); D=collections.defaultdict(list)
for x in R: D[x['log']].append([x['n'],x['expected']-x['level'],*(x['built'].sum(0)/x['n']),x['parts'][:,0].sum()/x['n'],(x['parts'][:,1]+x['parts'][:,2]).sum()/x['n'],x['parts'][:,3].sum()/x['n']])
print('log, flyers, segments, expected - built | per segment, built: glue power pistons | said')
for k,v in D.items(): m=np.mean(v,0); print(f'{k:22} {len(v):3} {m[0]:5.1f} {m[1]:+5.2f} | {m[2]:.2f} {m[3]:.2f} {m[4]:.2f} | {m[5]:.2f} {m[6]:.2f} {m[7]:.2f}')
V=np.array([v for d in D.values() for v in d]); miss=V[:,1]
for n,c in (('glue said - built',V[:,5]-V[:,2]),('power said - built',V[:,6]-V[:,3]),('pistons said - built',V[:,7]-V[:,4]),('size',V[:,0])): print(f'{n:22} link with the miss {np.corrcoef(c,miss)[0,1]:+.2f}, middle {np.median(c):+.2f}')
