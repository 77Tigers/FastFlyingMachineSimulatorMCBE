"""Do squeezers work better at some stage, or right after certain others? Reads the rows of LOG=1 ROWS=... builds (target/knot/m_*.txt)."""
import glob,numpy as np
N=['1','2','3','4','5','6','share','glue'];K=len(N)
stage=np.zeros((4,K,3));follow=np.zeros((K+1,K,3));after=np.zeros((2,K,2))
graphs=sorted(glob.glob('target/knot/m_*.txt'))
for f in graphs:
    rows=[l.split() for l in open(f)]
    arm=np.array([int(r[3])-1 if r[2]=='0' else 5+int(r[2]) for r in rows]);rd=np.array([int(r[1]) for r in rows]);b=np.array([int(r[0]) for r in rows])
    us=np.array([int(r[6]) for r in rows],float);e0=np.array([float(r[8]) for r in rows]);e1=np.array([float(r[9]) for r in rows]);ok=np.array([r[7]=='1' for r in rows])
    g=np.where(ok,np.maximum(0,(e0-e1)/e0),0);hit=g>1e-9
    # expected chance and gain of each arm in this graph and round, so that only the order is left
    for r in range(8):
        for a in range(K):
            m=(rd==r)&(arm==a)
            if not m.any():continue
            stage[r//2,a]+=[g[m].sum()/g.sum(),us[m].sum()/us.sum(),m.sum()]
            p=hit[m].mean()
            for i in np.where(m)[0]:
                if i and b[i-1]==b[i] and rd[i-1]==r:
                    follow[arm[i-1],a]+=[hit[i],p,1]; after[int(hit[i-1]),a]+=[hit[i],p]
print('share of the gain / share of the time, per pair of rounds (1 = average)')
for s in range(4):print(f'rounds {2*s}-{2*s+1}',' '.join(f'{n}:{stage[s,a,0]/stage[s,a,1]:5.2f}' for a,n in enumerate(N)))
print('chance of a gain right after (row), compared with the usual chance of that squeezer (column) in that round')
print('      ',' '.join(f'{n:>11}' for n in N))
for p in range(K):print(f'{N[p]:>6}',' '.join(f'{follow[p,a,0]/follow[p,a,1]:5.2f}+-{np.sqrt(follow[p,a,0])/follow[p,a,1]:4.2f}' for a in range(K)))
for h in (0,1):print('after a gain' if h else 'after nothing',' '.join(f'{N[a]}:{after[h,a,0]/after[h,a,1]:.2f}' for a in range(K)))
