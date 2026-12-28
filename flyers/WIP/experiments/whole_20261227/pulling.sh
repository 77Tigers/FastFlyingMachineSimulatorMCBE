# The lightest endless chain at N2 in which everything is only pulled (exact solver). One and two segments that repeat. pulling.sh EXE PL.. -> out/pulling_*.log
cd "$(dirname "$0")"; X=$1; shift
for u in "0<-1:1 0<-2:1" "0<3:1 0<2:1" "0<3:1 0<-2:1" "0<2:1 0<-1:1"; do echo "one segment, $u: $(python ../../../../tools/chain_floor.py 2 8 --exe $X --unit "0 | $u" --lag 2 --copies 12 --pl $* --time 15 --parallel 7 2>&1 | grep -v "^  PL" | cut -c1-300 | tr '\n' ';')" >> out/pulling_one.log; done
