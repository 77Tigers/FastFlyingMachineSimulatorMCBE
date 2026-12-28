# pulling2.sh EXE: the two pulling chains that pulling.sh could not decide, with more time; stores the layouts in out/pull_*.txt, log out/pulling_two.log
cd "$(dirname "$0")"; X=$1; n=0
for u in "0<3:1 0<2:1" "0<3:1 0<-2:1" "0<-1:1 0<-2:1" "0<2:1 0<-1:1"; do n=$((n+1)); echo "== $u" >> out/pulling_two.log; timeout 1200 python ../../../../tools/chain_floor.py 2 8 --exe $X --unit "0 | $u" --lag 2 --copies 12 --pl 10 9 8 7 --time 120 --parallel 12 --jobs 1 --out out/pull_$n.txt 2>&1 | cut -c1-260 >> out/pulling_two.log; done
