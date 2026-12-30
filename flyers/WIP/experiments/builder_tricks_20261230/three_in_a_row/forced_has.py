import sys,json,os; sys.path.insert(0,'tools'); from next_step import level
src=open('target/big/fly/scan2.py').read().split('G={}')[0]; exec(src)
O=E+'row/'; R=[json.loads(l) for l in open(O+'log.jsonl')]
J=[(r,x) for r in R for x in ('free','row0','row1','row2') if r.get(x)]
with ThreadPoolExecutor(4) as p: H=list(p.map(lambda j: go(O+f"{j[0]['graph']}_{j[0]['segment']}_{j[0]['seed']}_{j[1]}.flyer")[2],J))
n=collections.Counter(); D=[]
for (r,x),h in zip(J,H):
    if x=='free': f=level(r['free']); n['free has row',h>1]+=1; continue
    n['forced has row',h>1]+=1
    d=level(r[x])-f
    if h>1: D.append(d); print(r['kind'],r['graph'],r['seed'],x,'%.2f against %.2f: %+.2f'%(level(r[x]),f,d))
print(dict(n)); print('better',sum(d<-.005 for d in D),'same',sum(abs(d)<.005 for d in D),'worse',sum(d>.005 for d in D))
