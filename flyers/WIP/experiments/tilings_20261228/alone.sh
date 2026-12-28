# What a segment weighs at least that is moved by so many pulls and moves nothing itself: alone.sh
for w in 10100000 1010100000 101010100000 10101010100000; do for b in 1 2 3 4 5 6; do for pl in $(seq $b $((b+5))); do
 echo "$w $b own PL$pl: $(timeout 20 ../../../../target/release/gc-tilea.exe tile $w --blocks $b --pl $pl --alone --jobs 5 2>/dev/null | grep -o '"pl":[0-9]*,"pulls":[0-9]*' | sort -u | tr '\n' ' ')"
done; done; done
