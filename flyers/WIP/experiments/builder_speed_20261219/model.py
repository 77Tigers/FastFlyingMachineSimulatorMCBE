import sys,glob,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
data={}
for f in sorted(glob.glob('target/knot/m_*.txt')):
    rows=[l.split() for l in open(f)]
    X=[];y=[];us=[];gain=[]
    last={}
    for r in rows:
        b,rd,used,size=map(int,r[:4]);region=r[4];steps=int(r[5]);t=int(r[6]);ok=r[7]=='1';e0,e1=float(r[8]),float(r[9]);blocks=int(r[10]);freed=float(r[11])
        if used!=0: continue
        g=max(0,(e0-e1)/e0) if ok else 0
        X.append([size,rd,blocks,blocks/size,freed,freed/size]);y.append(g>1e-9);us.append(t);gain.append(g)
    data[f.split('m_')[1][:-4]]=tuple(map(np.array,(X,y,us,gain)))
names=['size','round','blocks freed','blocks per piston','energy freed','energy per piston']
for n,(X,y,us,g) in data.items():
    if y.sum()<30: print(n,'too few'); continue
    others=[d for m,d in data.items() if m[:4]!=n[:4]]
    A=np.vstack([d[0] for d in others]);b=np.concatenate([d[1] for d in others]);w=np.concatenate([np.full(len(d[1]),1/len(d[1])) for d in others])
    def score(cols,kind):
        m=make_pipeline(StandardScaler(),LogisticRegression()) if kind=='lin' else HistGradientBoostingClassifier(max_depth=4)
        m.fit(A[:,cols],b,**({'logisticregression__sample_weight':w} if kind=='lin' else {'sample_weight':w}))
        return m.predict_proba(X[:,cols])[:,1]
    def captured(p):
        # inside each round: the turns with the best odds per microsecond that fill half of the time
        got=0
        cost=np.array([np.mean(us[X[:,0]==s]) for s in X[:,0]])
        for r in range(8):
            i=np.where(X[:,1]==r)[0]
            if len(i)==0: continue
            o=i[np.argsort(-p[i]/cost[i])];c=np.cumsum(us[o]);got+=g[o][c<=c[-1]/2].sum()
        return got/g.sum()
    base=score([0,1],'lin');full=score(list(range(6)),'lin');tree=score(list(range(6)),'gbm')
    print(f"{n:22} {len(y):6} tries {100*y.mean():5.1f}% lighter | AUC size+round {roc_auc_score(y,base):.2f}, +freed linear {roc_auc_score(y,full):.2f}, trees {roc_auc_score(y,tree):.2f} | gain in the best half of the time: {captured(base):.2f} {captured(full):.2f} {captured(tree):.2f}")
A=np.vstack([d[0] for d in data.values()]);b=np.concatenate([d[1] for d in data.values()])
m=make_pipeline(StandardScaler(),LogisticRegression()).fit(A,b);print(dict(zip(names,m[1].coef_[0].round(2))))
