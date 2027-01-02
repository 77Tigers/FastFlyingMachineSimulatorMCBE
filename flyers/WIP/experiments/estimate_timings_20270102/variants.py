import pickle,sys,numpy as np
sys.path.append('../../../../tools'); import judge_estimate as J
D=pickle.load(open('out/fit.pkl','rb')); good=['hunt','test1','rounds','breedc','backs','like','drawn','ab','ab2']
def kind(k): return 'good' if k in good else 'held' if k[:2]=='H ' else 'old' if '/' in k else 'new'
def rank(a): return np.array(J.ranks(list(a)))
Y={k:rank([x[1] for x in v[1]]) for k,v in D.items()}
def score(w):
    out={}
    for k,(_,v) in D.items():
        e=rank([np.log2(np.sum(2.0**w(x[0]))) for x in v]); out[k]=float(np.corrcoef(e,Y[k])[0,1])
    return out
def show(name,w,full=False):
    s=score(w); m={q:np.mean([v for k,v in s.items() if kind(k)==q]) for q in ('good','new','old','held')}
    print(f'{name:44}',' '.join(f'{q} {v:.3f}' for q,v in m.items()),'|',' '.join(f'{k} {s[k]:+.2f}' for k in good),flush=True)
base=lambda x:x['load']+.5*x['power']-x['red']+.5*x['torn']
if __name__=='__main__':
    show('now',lambda x:base(x)-(x['pulls']>1)); show('no reward for pulls',base)
    show('reward only if nothing pushes it',lambda x:base(x)-((x['pulls']>1)&(x['push']==0)))
    show('only if only pulled, -2',lambda x:base(x)-2*((x['pulls']>1)&(x['push']==0)))
    for a in (.25,.5,.75,1): show(f'that, and {a} per further pull of one arrow',lambda x:base(x)-((x['pulls']>1)&(x['push']==0))+a*x['twice'])
    for a in (-.5,0,.5): show(f'that, and redstone x{a}',lambda x:base(x)+x['red']*(1+a)-((x['pulls']>1)&(x['push']==0)))
    for a in (-.5,-.25,.25): show(f'that, and extra x{a}',lambda x:base(x)+a*x['extra']-((x['pulls']>1)&(x['push']==0)))
    for a in (0,.25): show(f'that, strain {a}',lambda x:base(x)-(.5-a)*x['torn']-((x['pulls']>1)&(x['push']==0)))
    for a in (-.5,.5): show(f'that, pistons {a}',lambda x:base(x)+a*x['pist']-((x['pulls']>1)&(x['push']==0)))
    for a in (-.3,.3): show(f'that, pushes {a}',lambda x:base(x)+a*x['push']-((x['pulls']>1)&(x['push']==0)))
