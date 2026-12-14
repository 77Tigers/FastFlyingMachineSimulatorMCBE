#!/bin/bash
# v4 sweep: rotation-symmetric designs (--sym 4 / 2), one quotient block per orbit, so fan-out
# hubs on the centre row come for free. Every flyer contains a -X puller (mover-cycle law), so
# seeding Q at every quotient row (and the centre) covers all symmetric designs of the size.
# (At --pl 3 the sym 4 search finds 4-copy compact_slime machines, 20/20 real sim.)
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  SY=$1; RA=$2; N=$3; L=$4; SR=$5
  D=$OUT/v4_s${SY}_r${RA}_n${N}/L${L}_q${SR/,/_}
  timeout 1500 python tools/pl2_ugame.py $L $N --sym $SY --radius $RA --seed Q --seed-row $SR --out $D > /dev/null 2>&1
  echo "v4 sym=$SY r=$RA n=$N L=$L row=$SR exit $? $(date +%H:%M)" >> $OUT/progress4.txt
}
export -f job; export OUT
{
 for L in 6 7 8 9 10 11 12; do for y in 0 1 2 3; do for z in 0 1 2 3; do
   if [ $y -gt 0 ] || [ $z -eq 0 ]; then echo "4 3 9 $L $y,$z"; fi; done; done; done
 for L in 6 7 8 9 10 11 12; do for y in -2 -1 0 1 2; do for z in -2 -1 0 1 2; do
   if [ $y -gt 0 ] || { [ $y -eq 0 ] && [ $z -ge 0 ]; }; then echo "2 2 8 $L $y,$z"; fi; done; done; done
 for L in 8 9 10; do for y in 0 1 2 3; do for z in 0 1 2 3; do
   if [ $y -gt 0 ] || [ $z -eq 0 ]; then echo "4 3 10 $L $y,$z"; fi; done; done; done
} | xargs -P 8 -n 5 bash -c 'job "$0" "$1" "$2" "$3" "$4"'
echo "sweep4 done $(date +%H:%M)" >> $OUT/progress4.txt
