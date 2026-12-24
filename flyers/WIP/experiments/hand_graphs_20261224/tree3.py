"""Graph lines for 3 bps: a back that is only pulled, and a tree of segments, each pushed twice by its parent and pulled once by a child.
tree3.py < TREES. A tree: `name[*copies] : parent>child parent>child ..  : puller puller puller : child~puller ..`. The names are free, r is the back;
the pullers are of slots 0, 1 and 2 of the back (> or < after the name: of the next or the last copy); child~puller: who pulls it, the first child if not said."""
import sys
for l in sys.stdin:
    l=l.split('#')[0].strip()
    if not l: continue
    name,edges,back,*own=[x.strip() for x in l.split(':')]; own=dict(x.split('~') for x in (own[0].split() if own else []))
    ids=['r']; par={}; kids={}
    for e in edges.split():
        path=e.split('>')
        for p,c in zip(path,path[1:]): ids.append(c); assert c not in par,c; par[c]=p; kids.setdefault(p,[]).append(c)
    w={'r':0}
    for c in ids[1:]: w[c]=(w[par[c]]+3)%5
    at={c:i for i,c in enumerate(ids)}
    ref=lambda x: f"{at[x.rstrip('<>')]}{x[len(x.rstrip('<>')):]}"
    for slot,p in enumerate(back.split()): assert w[p.rstrip('<>')]==slot+1,(name,p,w[p.rstrip('<>')])
    out=[' '.join(ref(p)+'l1' for p in back.split())]
    for c in ids[1:]:
        pull=own.get(c) or (kids[c][0] if c in kids else None)
        if pull: assert w[pull.rstrip('<>')]==(w[c]+3)%5
        out.append(f"{at[par[c]]}p2 {ref(pull)}l1" if pull else f"{at[par[c]]}p3")
    print(f"{name}: {' '.join('B%d'%w[c] for c in ids)} : {' / '.join(out)}")
