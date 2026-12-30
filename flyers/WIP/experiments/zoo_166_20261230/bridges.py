"""Glue that a flyer does not need: takes out one block of glue at a time and lets `graph-construct check` and `timing` say whether it still flies, and what it weighs then.
Mostly these are blocks beside an observer or a rod or redstone of the same segment that has glue in front of it: glue takes that block along, and the block pushes the glue.
usage: python bridges.py OUT FLYER.. (each is made lighter one block at a time, always the one that helps the most)"""
import sys,os,re,subprocess; sys.path[:0]=['.','tools']
from fastflyer import Flyer, Kind; from next_step import level
from concurrent.futures import ThreadPoolExecutor
X=os.path.abspath('target/release/graph-construct.exe'); O=sys.argv[1]; os.makedirs(O,exist_ok=True)
def loads(f):
    if '1 accepted' not in subprocess.run([X,'check',f],stdin=subprocess.DEVNULL,capture_output=True,text=True).stdout: return None
    m=re.search(r'loads \[([\d, ]+)\]',subprocess.run([X,'timing',f],stdin=subprocess.DEVNULL,capture_output=True,text=True).stdout); return m and [int(x) for x in m[1].split(',')]
def less(j):
    f,at,i=j; g=Flyer.load(f); g.remove(at); p=f'{O}/{os.path.basename(f)[:-6]}_{i}.tmp.flyer'; g.save(p); return loads(p),p
with ThreadPoolExecutor(3) as pool:
    for f in sys.argv[2:]:
        name=os.path.basename(f)[:-6]; now,was,n=f,loads(f),0
        if not was: print(name,'not read'); continue
        first=was
        while True:
            glue=[at for at,b in Flyer.load(now).blocks() if b.kind in (Kind.HONEY,Kind.SLIME)]
            got=[(l,p) for l,p in pool.map(less,[(now,at,i) for i,at in enumerate(glue)]) if l]
            if n==0: print(name,'glue',len(glue),'can go alone',len(got),flush=True)
            if not got: break
            l,p=min(got,key=lambda r:(level(r[0]),sum(r[0]))); n+=1; keep=f'{O}/{name}_less{n}.flyer'; os.replace(p,keep); now,was=keep,l
        print(name,'level',round(level(first),2),'->',round(level(was),2),'after',n,'blocks',sorted(was)[::-1][:12],flush=True)
for f in os.listdir(O):
    if f.endswith('.tmp.flyer'): os.remove(f'{O}/{f}')
