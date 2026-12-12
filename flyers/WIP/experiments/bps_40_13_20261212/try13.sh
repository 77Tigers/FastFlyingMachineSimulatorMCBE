#!/bin/bash
# one ring13 attempt, every python run < 5 s: bash try13.sh NA PAT   (env CORNERS, OWNR, R)
NA=$1; P=$2
echo "== NA $NA PAT $P CORNERS ${CORNERS:-default}"
timeout 6 python skel13.py $NA $P | head -3
bash cands13.sh $NA $P
TRANS=1 timeout 7 python -u route13.py route $NA $P 2>&1 | tail -1
PHASE=2 TRANS=1 R=${R:-2} FIRST=1 CONNB=X0,X1,X$((NA-1)),X$NA,X$((NA+1)),X12 timeout 7 python -u route13.py route $NA $P 2>&1 | grep -E "round|no cand" | tail -1
