# stagger3.sh STEPS SEEDS: N3, three strands (strands.py), that become only pushed at the same moment, or one by one with 1, 2 .. segments in between -> out/stagger3.log
cd "$(dirname "$0")"; until grep -q "3333/1111 gives" out/switch_h.log 2>/dev/null; do sleep 2; done
THREADS=8 SHOW=99 python strands.py 3 $1 $2 3,3,3,1,1,1,1,1,1,1,1,1,0,0,0 3,3,3,1,1,1,1,1,1,1,0,1,0,0,0 3,3,3,1,1,1,1,1,1,0,1,1,0,0,0 3,3,3,1,1,1,1,0,1,1,0,0,0,0,0 3,3,3,1,1,1,0,1,1,0,1,0,0,0,0 3,3,3,1,1,1,1,1,1,0,0,0,0,0,0 > out/stagger3.log 2>&1; echo done >> out/stagger3.log
