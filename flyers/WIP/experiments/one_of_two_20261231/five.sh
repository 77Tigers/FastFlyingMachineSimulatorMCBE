# five.sh PL SECONDS JOBS WORD.. : the 2.5 bps flyer around a pair with two more twins G that move like each of these words, going up, a pair for any segment
pl=$1; sec=$2; jobs=$3; shift 3
for g in "$@"; do timeout 560 python fit.py out/up5_${pl}_$g.json 8 $pl $sec $jobs ${BOX:--1,2,-1,2,-1,2} F2:m.....m. G2:$g B:..m.m... --most 3 --no-chance --up --pairs --glue 0,1,6,7,8,9,14,15 > out/up5_${pl}_$g.txt 2>&1; echo "$pl $g: $(grep -c INFEAS out/up5_${pl}_$g.txt) no, $(grep -c UNKNOWN out/up5_${pl}_$g.txt) unknown, $(grep "fly" out/up5_${pl}_$g.txt | cut -c1-120)"; done
