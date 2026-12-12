#!/bin/bash
# full pipeline for one chain4.json geometry: any connected routing (flow, feasibility) then 2 descent passes; every
# step is one python run < 5 s.   bash pipe12.sh INDEX
i=$1
FIRST=1 OWNR=2 XR=3 NEAR=2 timeout 6 python -u r12.py $i 99 40 > /dev/null 2>&1
[ -f r12_${i}_40.pkl ] || { echo "geom $i: no first routing"; exit; }
mv r12_${i}_40.pkl c12_$i.pkl
for p in 1 2; do for k in 0 1 2 3 4 5; do OWNR=3 timeout 6 python -u rip12.py c12_$i.pkl $i $k 30 > /dev/null 2>&1; done; done
python -c "
import pickle,sys; sys.path.insert(0,'.'); import gen2
d=pickle.load(open('c12_$i.pkl','rb')); L=d.loads()
print('geom $i cells', [len(d.bodies[f'X{k}'].cells) for k in range(6)], 'max load', max(v[0]+v[1] for v in L.values()))"
