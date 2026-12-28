cd "$(dirname "$0")"; eval "$(sed -n '/^r()/p' bend.sh)"; E=../../../../target/release/gc-bend.exe
for bp in "6 11" "7 11" "7 12" "8 12" "8 13"; do for x in 0 1 2; do for p in 2 3; do r 101010100000 $bp $x $p 400; done; done; done
for bp in "5 8" "6 9" "7 10"; do for x in 0 1 2; do for p in 1 2; do r 1010100000 $bp $x $p 200; done; done; done
