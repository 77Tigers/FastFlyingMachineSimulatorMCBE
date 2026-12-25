F=../../../bank/pl15/loop_of_3_two_at_15.flyer
python split.py $F 3,5 logs/sb_x1_near1.log 5p:1 --with 4 --near 1 --seconds 1500 --time 25 --parallel 2 --found out/sb_x1.json
python split.py $F 3,5 logs/sb_x0_near1.log 5p:0 --with 4 --near 1 --seconds 1500 --time 25 --parallel 2 --found out/sb_x0.json
cd ../../../..
T=flyers/WIP/experiments/pl14_theory_20261225
python tools/cases.py flyers/bank/pl15/loop_of_6_backs_at_15.flyer 2,1,3 --free 0,1,2,3 --near 1 --shift 2 --pl 14 --part --time 40 --parallel 2 --seconds 2400 --log $T/logs/backs_0123_near1.log --out $T/out/b0123.flyer
