# Is one glue block of the pusher enough for the whole row? The bare flyer without the glue beside the front two, held together by a detour.
import sys,glob; sys.path.insert(0,'.')
from fastflyer import Flyer, research
at=lambda c:(c[2]-72,c[0],c[1]); F='flyers/bank/pl16/three_pistons_in_a_row_bare_3bps.flyer'
glue=Flyer.load(F).get(at((3,16,88))); print(glue.kind)
def run(n,off,on):
    g=Flyer.load(F)
    for c in off: assert g.remove(at(c)) is not None
    for c in on: assert g.get(at(c)) is None,c; g.set(at(c),glue)
    g.push_limit=30
    p=f'target/big/fly/bar_{n}.flyer'; g.save(p)
    R=research.samples(p,None,None,f'target/big/fly/bar_{n}.csv',ticks=10000,distance=3000,jobs=6)
    print(n,sum(str(r['pass'])=='True' for r in R),'of 80',{r['distance'] for r in R},{r['max_successful_action'] for r in R},{r['limit'] for r in R})
D=[(4,16,87),(4,16,88),(4,16,89)]
run('same',[],[]); run('detour_only',[],D); run('gap2',[(3,16,88),(3,16,89)],D); run('gap_front',[(3,16,89)],D); run('gap_mid',[(3,16,88)],D)
