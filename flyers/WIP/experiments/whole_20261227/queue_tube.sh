# queue_tube.sh: after stagger3.sh: tubes with more room between the switches, then short heated tries from the PL7 tube -> out/switch_i.log, out/climb_tube.log
cd "$(dirname "$0")"; until grep -q "^done" out/stagger3.log 2>/dev/null; do sleep 2; done
THREADS=8 python switch.py 6 100000 8 2 1234/1111 1235/1111 2345/1111 > out/switch_i.log 2>&1
JOBS=8 python climb.py out/switch5_w2_1234_1111.t out/climb_tube 5 24 30000 0.1 out/switch5_w2_1234_1111_150000_6.flyer out/switch5_w2_1234_1111_150000_2.flyer out/switch5_w2_1234_1111_150000_3.flyer > out/climb_tube.log 2>&1; echo done >> out/climb_tube.log
