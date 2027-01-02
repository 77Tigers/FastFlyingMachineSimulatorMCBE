import pickle,sys,collections,numpy as np
sys.path.append('../../../../tools'); import judge_estimate as J
G=pickle.load(open(sys.argv[1],'rb')); S=collections.defaultdict(list)
for g in G: S[g['speed']].append(g)
S={k:v for k,v in S.items() if len(v)>=20}; rank=lambda a:np.array(J.ranks(list(a)))
def level(builds,light):  # of builds of different lengths: each as if it had the usual number of steps (0.2 PL per e times as many), then the middle or the lightest
    v=sorted(y+.2*np.log(s/36000) for s,y in builds); return v[0] if light else v[len(v)//2]
def link(f,which,light=False):
    out={}
    for k,v in S.items():
        v=[g for g in v if g[which]]
        if len(v)>=20: out[k]=(float(np.corrcoef(rank([f(g['said']) for g in v]),rank([level(g[which],light) for g in v]))[0,1]),len(v))
    return out
add=lambda w:np.log2(np.sum(2.0**w))
F={'now':lambda x:add(x['load']+.5*x['power']-x['red']+.5*x['torn']),
 'no strain':lambda x:add(x['load']+.5*x['power']-x['red']),
 'no extra length':lambda x:add(x['load']-x['extra']+.5*x['power']-x['red']+.5*x['torn']),
 'neither':lambda x:add(x['load']-x['extra']+.5*x['power']-x['red']),
 'no power elsewhere':lambda x:add(x['load']-x['power']-x['red']+.5*x['torn']),
 'load only':lambda x:add(x['load']),
 'pistons only':lambda x:add(x['pist']),
 'heaviest load':lambda x:x['load'].max(),
 'strain only':lambda x:np.sum(x['torn']**2),
 'extra only':lambda x:x['extra'].sum(),
 'size':lambda x:len(x['load']), '-size':lambda x:-len(x['load'])}
if __name__=='__main__':
    for which in ('short','long'):
        print('==',which)
        for n,f in F.items(): print(f'{n:22}',' '.join(f'{k} {r:+.2f} ({c})' for k,(r,c) in link(f,which).items()))
