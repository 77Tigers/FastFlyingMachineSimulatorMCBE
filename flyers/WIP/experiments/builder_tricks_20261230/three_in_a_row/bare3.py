# Stone sticks and terracotta does not: with stone nothing else needs the glue below the middle piston.
import sys; sys.path.insert(0,'.')
from fastflyer import Flyer, research
at=lambda c:(c[2]-72,c[0],c[1])
g0=Flyer.load('target/big/fly/v25_1.flyer'); glue=g0.get(at((2,17,90))); stone=g0.get(at((2,17,87)))
def run(n,off,on):
    g=Flyer.load('target/big/fly/v25_1.flyer'); g.remove(at((1,16,89))); g.set(at((1,16,89)),stone)
    for c in off: g.remove(at(c))
    for c in on: g.set(at(c),glue)
    p=f'target/big/fly/bare_{n}.flyer'; g.save(p)
    R=research.samples(p,None,None,'target/big/fly/bare_x.csv',ticks=10000,distance=3000,jobs=8)
    print(n,len(g.blocks()),'blocks',sum(str(r['pass'])=='True' for r in R),'of 80',{r['distance'] for r in R},{r['max_successful_action'] for r in R})
ON=[(1,17,89),(1,17,90)]; OFF=[(2,17,88),(2,17,89)]
run('stone',[],[]); run('stone_one',OFF,ON); run('stone_none',OFF+[(1,16,88)],ON); run('stone_only_below_off',[(1,16,88)],[])
