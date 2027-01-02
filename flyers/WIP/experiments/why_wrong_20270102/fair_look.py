"""The blind test: how much of what the estimate says is there in short and in long builds"""
import sys,json,os,collections,numpy as np; sys.path.append('../../../../tools'); import graphs,next_step
D=collections.defaultdict(lambda:collections.defaultdict(list)); T={}
for l in open('out/fair/log.jsonl'): r=json.loads(l); D[r['number']][r['steps']].append(next_step.level(r['loads']) if r['loads'] else 99); T[r['number']]=(r['expected'],r['text'],r['size'])
new=[os.path.abspath(x) for x in sys.argv[1:]]; E=[{n:(graphs.estimate(x,graphs.parse(T[n][1])) or {}).get('expected') for n in D} for x in new]
A=[]
for n in sorted(D,key=lambda n:T[n][0]):
    a=sorted(D[n][4000]); b=D[n][150000]; A.append([T[n][0],a[len(a)//2] if a else 99,a[0] if a else 99,min(b),*[e[n] or 99 for e in E]]); print(n,T[n][2],*[round(float(x),2) for x in A[-1]],[round(float(x),1) for x in a])
A=np.array([a for a in A if max(a)<90]); names=['short middle','short best','long']
for c in [0]+list(range(4,A.shape[1])): print('estimate',c,[f"{n}: slope {np.polyfit(A[:,c],A[:,k+1],1)[0]:.2f} link {np.corrcoef(A[:,c],A[:,k+1])[0,1]:.2f}" for k,n in enumerate(names)])
print(len(A),'mean expected, short middle, short best, long',A[:,:4].mean(0).round(2),'spread',A[:,:4].std(0).round(2)); print('short middle with long',np.corrcoef(A[:,1],A[:,3])[0,1].round(2),'short best with long',np.corrcoef(A[:,2],A[:,3])[0,1].round(2))
