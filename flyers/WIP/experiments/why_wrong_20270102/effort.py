"""Which terms of the estimate say how light a graph can get, and which only how hard it is to build? The same graphs of the database in short and in long builds: effort.py EXE OUT.pkl   (then look.py)"""
import sys,os,json,sqlite3,collections,pickle,numpy as np
sys.path.append('../../../../tools'); import graphs,next_step,judge_estimate as J
d=sqlite3.connect('file:../../../data/builds.sqlite?mode=ro',uri=True); G={}
LONG=9e4
ids="select distinct graph from builds where steps>=90000"
for i,m,c,w,a in d.execute(f"select id,moves,cycle,words,arrows from graphs where words!='' and id in ({ids})"):
    A=json.loads(a)
    if any(x[3]!=int(x[3]) for x in A): continue
    G[i]=dict(speed=f'{m:g}/{c}',text='\n'.join([f'word {x}' for x in w.split()]+[f'arrow {v} {k} {s} {int(n)}' for v,k,s,n in A])+'\n',A=A,short=[],long=[])
for i,l,s,how,src in d.execute(f"select graph,loads,steps,how,source from builds where graph in ({ids}) and steps>=1000"):
    if i in G and not how.endswith('?'): G[i]['long' if s>=LONG else 'short'].append((s,float(next_step.level(json.loads(l)))))
G=[g for g in G.values() if g['long']]
for g,s in zip(G,J.ask(os.path.abspath(sys.argv[1]),[g['text'] for g in G],10)):
    g['said']=None
    if J.expected(s) is None: continue
    n=len(s['loads']); torn=np.zeros(n); push=np.zeros(n); pull=np.zeros(n)
    for (v,k,b,c),x in zip(g['A'],s['strain']):
        torn[v]+=x; torn[b]+=x
        if k=='push': push[v]+=c
        else: pull[v]+=c
    p=s['parts']; g['said']=dict(expected=s['expected'],load=np.array(s['loads'],float),power=np.array([q['power'] for q in p]),red=np.array([q['redstone'] for q in p]),glue=np.array([q['glue'] for q in p]),pist=np.array([q['pistons'] for q in p]),far=np.array([q['dbg'][4] if 'dbg' in q else 0 for q in p]),extra=np.array(s['extra'],float),torn=np.sqrt(torn),push=push,pull=pull)
pickle.dump([g for g in G if g['said']],open(sys.argv[2],'wb')); print(collections.Counter(g['speed'] for g in G if g['said']),collections.Counter(g['speed'] for g in G if not g['said']))
