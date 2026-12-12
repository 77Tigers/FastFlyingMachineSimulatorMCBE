#!/bin/bash
# variant of pipe90.sh: env NOSELF / MINLOAD / OWNR0 pass through, output p90${SFX}_*.pkl
# chain12 geometry INDEX with contact offsets XS (x0 per class): connected flow routing, then rot90-tied descent per
# body type (3 types), 3 passes.  Every python run < 5 s.   bash pipe90.sh INDEX XS
i=$1; xs=$2; ML=${MINLOAD:-}; SFX=${SFX:-x}; tag=${i}_${xs//,/_}
T90=1 FIRST=1 OWNR=${OWNR0:-2} XR=3 NEAR=2 timeout 6 python -u r12.py $i 99 40 $xs > /dev/null 2>&1
[ -f r12_${i}_40.pkl ] || { echo "geom $i xs $xs: no first routing"; exit; }
mv r12_${i}_40.pkl p90${SFX}_$tag.pkl
for p in 1 2 3; do for k in 0 1 2; do XS=$xs T90=1 MINLOAD=$ML OWNR=3 NEAR=2 XR=2 timeout 6 python -u rip12m.py p90${SFX}_$tag.pkl $i $k 30 > /dev/null 2>&1; done; done
python -c "
import pickle,sys; sys.path.insert(0,'.'); import gen2
d=pickle.load(open('p90${SFX}_$tag.pkl','rb')); L=d.loads()
print('geom $i xs $xs cells', [len(d.bodies[f'X{k}'].cells) for k in range(len(d.bodies))], 'max load', max(v[0]+v[1] for v in L.values()))"
