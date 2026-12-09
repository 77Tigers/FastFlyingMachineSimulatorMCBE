#!/bin/bash
# per layout line: compact candidates for all 12 modules, local search, routing driver (every run < 5 s)
export W3B=c3
n=0
while read -r lay; do
  n=$((n+1)); [ -n "$ONLY_N" ] && [ "$ONLY_N" != "$n" ] && continue
  export C3LAY="$lay" W3PK=c3_$1_$n.pkl; rm -f $W3PK
  for m in Pr Ph Qr Qh Rr Rh W01h W01r W23h W23r W45h W45r; do timeout 10 python ../w3/w3j.py cand2 $m > /dev/null; done
  ok=0
  for s in 1 2 3; do r=$(timeout 10 python ../w3/w3j.py ls init $s); echo "$n $r"; [ "$r" != "init None" ] && ok=1 && break; done
  [ $ok = 0 ] && continue
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do timeout 10 python ../w3/w3j.py ls step $i > /dev/null; done
  timeout 10 python ../w3/w3j.py show | head -1 | sed "s/^/$n est /"
  timeout 10 python ../w3/w3j.py write c3_$1_$n
  python ../w3/w3opt.py c3_$1_$n 3 | grep -E "saved|order"
done < $2
