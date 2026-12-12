#!/bin/bash
# local search seeds on the compact candidate pool + routing driver; every run < 5 s
export W3LAY='{"P": [[0,0],[1,0]], "Q": [[2,3],[0,1]], "R": [[-2,2],[0,-1]]}' W3ONLY='{"Ph": [[6,0,1],[6,1,1]]}'
for s in 11 12 13 14 15; do
  for cw in 1 1.5; do
    export W3PK=w3c2_${s}_${cw}.pkl W3CW="{\"P\":$cw,\"Q\":$cw,\"R\":$cw}"; cp w3c2.pkl $W3PK
    timeout 10 python w3j.py ls init $s > /dev/null
    for i in 1 2 3 4 5 6 7 8 9 10; do timeout 10 python w3j.py ls step $((s*100+i)) > /dev/null; done
    est=$(timeout 10 python w3j.py show | head -1); p=ws${s}_${cw/./}; timeout 10 python w3j.py write $p
    echo "== $p est $est"
    python w3opt.py $p 3 | grep -E "saved|order"
  done
done
