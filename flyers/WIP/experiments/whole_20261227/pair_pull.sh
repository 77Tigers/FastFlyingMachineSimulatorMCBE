# pair_pull.sh EXE PL SECONDS PARALLEL NAME TURNS: N2, only pulled, endless: a double helix. Two strands, the second an image of the first; the first move pulled in the own strand, the last by the other one -> out/pair_pull_NAME.log
# Four ways to say which copy pulls (a copy a whole cycle further is in the same phase, but at another place).
cd "$(dirname "$0")"; n=0
for u in "0<-2:1 1<-1:1 0<-3:1 1<-4:1" "0<6:1 1<7:1 0<5:1 1<4:1" "0<-2:1 1<-1:1 0<5:1 1<4:1" "0<6:1 1<7:1 0<-3:1 1<-4:1"; do n=$((n+1)); echo "== $u" >> out/pair_pull_$5.log
python ../../../../tools/chain_floor.py 2 8 --exe $1 --unit "0 0 | $u" --pair --lag 2 --copies 12 --pl $2 --box 5 5 --time $3 --parallel $4 --turns $6 --out out/pair_pull_$5_$n.txt 2>&1 | cut -c1-300 >> out/pair_pull_$5.log; done; echo done >> out/pair_pull_$5.log
