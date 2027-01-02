"""Takes the lightest graphs on paper that differ in shape: pick.py OUTDIR COUNT FILE.jsonl.."""
import json,sys,os,collections
sys.path.append('../../../../tools'); import graphs
def shape(t):
    g=graphs.parse(t); n=len(g[0]); col=['']*n
    for _ in range(4):  # the same graph with other numbers looks the same
        col=[str(hash((col[i],tuple(sorted((k[1],v,col[k[2]]) for k,v in g[1].items() if k[0]==i)),tuple(sorted((k[1],v,col[k[0]]) for k,v in g[1].items() if k[2]==i))))) for i in range(n)]
    return hash(tuple(sorted(col)))
def loose(t):
    g=graphs.parse(t); return (len(g[0]),tuple(sorted(collections.Counter((sum(v for k,v in g[1].items() if k[0]==i and k[1]=='push'),sum(1 for k in g[1] if k[0]==i and k[1]=='pull')) for i in range(len(g[0]))).items())))
if __name__=='__main__':
    R={}
    for f in sys.argv[3:]:
        for l in open(f): r=json.loads(l); R[r['text']]=r['expected']
    os.makedirs(sys.argv[1],exist_ok=True); seen=collections.Counter(); k=0
    for t,e in sorted(R.items(),key=lambda x:x[1]):
        a,b=shape(t),loose(t)
        if seen[a] or seen[b]>=2: continue
        seen[a]+=1; seen[b]+=1; open(f'{sys.argv[1]}/{k:02}.t','w').write(t); print(k,round(e,2),b); k+=1
        if k>=int(sys.argv[2]): break
