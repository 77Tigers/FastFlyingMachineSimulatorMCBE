"""Variants of the formula on builds of good graphs and on all others: fit.py EXE. Each row: link with what was built, per set."""
import sys,os,collections,numpy as np,pickle
sys.path.append('../../../../tools'); import graphs,next_step,judge_estimate as J
def load(exe,files,same=True):
    """(per graph: table of its segments, level, size); builds of one length only, as longer ones are lighter."""
    by=collections.defaultdict(lambda:collections.defaultdict(list)); G={}
    for f in files:
        for r in graphs.rows_of(f):
            if r.get('loads') and r.get('text') and r.get('name') not in ('on','change','start'): by[r.get('steps') or 0][r['text']].append(next_step.level(r['loads']))
    steps=max(by,key=lambda s:len(by[s])) if same else None
    T=by[steps] if same else {t:v for s in by.values() for t,v in s.items()}; L=list(T); out=[]
    for t,s in zip(L,J.ask(exe,L,8)):
        if J.expected(s) is None: continue
        g=graphs.parse(t); n=len(g[0]); m=g[0][0].count('1'); torn=np.zeros(n); pulls=np.zeros(n); push=np.zeros(n); frm=np.zeros(n); twice=np.zeros(n)
        for l,v in zip([l.split() for l in t.splitlines() if l.startswith('arrow')],s['strain']):
            a,b,k=int(l[1]),int(l[3]),int(l[4]); torn[a]+=v; torn[b]+=v
            if l[2]=='pull': pulls[a]+=k; frm[a]+=1; twice[a]+=k-1
            else: push[a]+=k
        p=s['parts']; X=dict(load=np.array(s['loads'],float),glue=np.array([q['glue'] for q in p]),pist=np.array([q['pistons'] for q in p]),power=np.array([q['power'] for q in p]),red=np.array([q['redstone'] for q in p]),torn=np.sqrt(torn),pulls=pulls,push=push,frm=frm,twice=twice,extra=np.array(s['extra'],float),near=[(int(l[1]),int(l[3]),l[2]=='pull',int(l[4])) for l in (l.split() for l in t.splitlines() if l.startswith('arrow'))],words=g[0])
        out.append((X,float(np.mean(T[t])),n,T[t]))
    return steps,out
E_=sys.argv[1] if len(sys.argv)>1 else 'out/new6.exe'; X_='../one_of_two_20261231/out/'
SETS={'hunt':['out/hunt/log.jsonl'],'test1':['out/test1/log.jsonl','out/test2/log.jsonl'],'rounds':[X_+'rounds308/log.jsonl'],'breedc':[X_+'breed_308c/log.jsonl'],'backs':['../backs_308_20270101/out/breed_best/log.jsonl'],'like':['../backs_308_20270101/out/like/log.jsonl'],'drawn':['../backs_308_20270101/out/drawn/log.jsonl'],'ab':['out/ab_old/log.jsonl'],'ab2':['out/ab2_new/log.jsonl']}
if __name__=='__main__':
    D={k:load(E_,v) for k,v in SETS.items()}
    R=collections.defaultdict(list)
    for held,files in ((0,['out/first.jsonl','out/old.jsonl']),(1,['out/first.jsonl'])):
        for r,y in J.read(files,bool(held)): R[('H ' if held else '')+r['name']].append(r)
    import tempfile,json
    for k,v in R.items():
        if len(v)>=30:
            f=f'out/part_{k.replace("/","_").replace(" ","_")}.jsonl'; open(f,'w').write('\n'.join(json.dumps(dict(r,name='x')) for r in v)); D[k]=load(E_,[f],False); os.remove(f)
    pickle.dump(D,open('out/fit.pkl','wb')); print({k:(v[0],len(v[1])) for k,v in D.items()})
