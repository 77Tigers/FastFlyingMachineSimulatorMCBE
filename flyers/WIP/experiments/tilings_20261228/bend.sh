# How heavy does it get when the copy that pushes stands further ahead than it wants to, as in a loop? bend.sh  -> out/bend.txt
cd "$(dirname "$0")"; E=../../../../target/release/gc-bend.exe
r() { echo "$1 b$2 PL$3 X$4 pulls $5: $(timeout $6 $E tile $1 --blocks $2 --pl $3 --pusher $4 --pulls $5 --jobs ${J:-13} 2>&1 | tee -a out/bend.jsonl | grep -o '"pl":[0-9]*,"pulls":[0-9]*\|[0-9.]* s, nothing.*\|^[0-9.]* s$' | tr '\n' ' ') $(date +%H:%M)" | tee -a out/bend.txt; }
for x in 1 2; do for p in 1 0; do r 1010100000 7 10 $x $p 200; done; done
for bp in "6 10" "7 11" "8 12"; do for x in 0 1; do for p in 1 0; do r 101010100000 $bp $x $p 500; done; done; done
