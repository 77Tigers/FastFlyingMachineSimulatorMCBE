"""How often does the repair matter, and does it rank better? Graphs of the database at any timing whose estimate changes: trains.py OLD NEW SPEED COUNT"""
import sys,os,json,sqlite3,random,collections,numpy as np; sys.path.append('../../../../tools'); import next_step,judge_estimate as J
d=sqlite3.connect('file:../../../data/builds.sqlite?mode=ro',uri=True); m,c=map(float,sys.argv[3].split('/')); R=[]
for i,w,a in d.execute("select id,words,arrows from graphs where moves=? and cycle=? and words!=''",(m,int(c))):
    A=json.loads(a)
    if all(x[3]==int(x[3]) for x in A): R.append((i,'\n'.join([f'word {x}' for x in w.split()]+[f'arrow {v} {k} {s} {int(n)}' for v,k,s,n in A])+'\n'))
random.Random(1).shuffle(R); R=R[:int(sys.argv[4])]; old,new=[[J.expected(s) for s in J.ask(os.path.abspath(x),[t for _,t in R],12)] for x in sys.argv[1:3]]
Y={}
for g,l,s in d.execute("select graph,loads,steps from builds join graphs on graphs.id=graph where moves=? and cycle=?",(m,int(c))):
    y=next_step.level(json.loads(l))+.35*np.log((s or 4000)/36000); Y[g]=min(Y.get(g,99),y)
Q=[(o,n,Y[i]) for (i,_),o,n in zip(R,old,new) if o is not None and n is not None and i in Y]; A=np.array(Q); k=abs(A[:,0]-A[:,1])>.01
lk=lambda q:[round(float(np.corrcoef(J.ranks(list(q[:,j])),J.ranks(list(q[:,2])))[0,1]),3) for j in (0,1)]
print(sys.argv[3],len(A),'graphs, changed',int(k.sum()),'| link old, new: all',lk(A),'| changed ones',lk(A[k]) if k.sum()>9 else '','| those: expected old, new, built',A[k].mean(0).round(2) if k.any() else '','| the others',A[~k].mean(0).round(2),'| larger by more than .01:',int((A[:,1]>A[:,0]+.01).sum()))
