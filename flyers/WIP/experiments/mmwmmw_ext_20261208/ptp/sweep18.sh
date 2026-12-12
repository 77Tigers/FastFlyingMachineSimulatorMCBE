#!/bin/bash
# PL18 test over distinct tight 6-rings (tightR_6_distinct.json [A:B]): pipe90x.sh (first routing + descent), then
# free-core rips of all three types with MAXLOAD 18 (two tries: the solver budget is 4.8 s and it is nondeterministic).
# Every python run < 6 s, sequential.   bash sweep18.sh A B > sweep18_A_B.log
export RINGJ=tightR_6.json
for i in $(python -c "import json; print(' '.join(map(str, json.load(open('tightR_6_distinct.json'))[$1:$2])))"); do
 for xs in 0,0,0 0,1,0; do
  tag=${i}_${xs//,/_}
  SFX=six bash pipe90x.sh $i $xs
  [ -f p90six_$tag.pkl ] || continue
  for k in 1 2; do
   cp p90six_$tag.pkl s6tmp.pkl
   r=$(CORE=rb OWNR=3 NEAR=2 XR=2 XS=$xs MAXLOAD=18 FIRST=1 timeout 6 python -u rip12m.py s6tmp.pkl $i 0,1,2 30 2>&1 | tail -1)
   echo "ring $i xs $xs ML 18 try $k: $r"
   case "$r" in *saved*) cp s6tmp.pkl s6ok_${tag}_18.pkl; break;; *"no route"*) [ "${r##* }" \< "4.5s" ] && break;; esac
  done
 done
done
echo SWEEP DONE
