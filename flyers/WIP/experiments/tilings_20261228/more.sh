# What is still open in the table of mixtures: more.sh EXE OUT JOBS   (word, own blocks, PL, pulls, seconds)
while read -r w b p k s; do echo "$w b$b PL$p pulls $k: $(timeout $s $1 tile $w --blocks $b --pl $p --pulls $k --jobs $3 2>&1 | tee -a $2.jsonl | grep -o '"pl":[0-9]*,"pulls":[0-9]*\|[0-9.]* s, nothing.*\|^[0-9.]* s$' | tr '\n' ' ') $(date +%H:%M)" >> $2.txt; done <<'L'
101010100000 5 11 3 400
101010100000 6 12 3 900
10101010100000 5 13 1 600
10101010100000 5 13 0 600
10101010100000 6 13 1 1200
101010100000 7 12 3 900
101010100000 6 13 4 900
L
