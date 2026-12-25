F=../../../bank/pl15/loop_of_3_two_at_15.flyer
for x in 1 0 -1; do python split.py $F 3,5 logs/sb_x${x}_near1.log 5p:$x --with 4 --near 1 --seconds 900 --time 25 --parallel 3 --found out/sb_x$x.json; done
