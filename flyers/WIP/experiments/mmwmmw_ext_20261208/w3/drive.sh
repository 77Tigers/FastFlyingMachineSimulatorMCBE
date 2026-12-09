#!/bin/bash
# usage: drive.sh LAYFILE TAG   one layout per line; per layout: candidates, local search, routing (every run < 5 s)
i=0
while read -r lay; do
  i=$((i+1)); export W3LAY="$lay" W3PK="${2}_$i.pkl"; rm -f $W3PK
  for m in Pr Ph Qr Qh Rr Rh; do timeout 10 python w3j.py cand $m ${CX0:-0} ${CX1:-7} > /dev/null; done
  timeout 10 python w3j.py ls init 1 > /dev/null
  for s in 1 2 3 4 5 6 7 8; do timeout 10 python w3j.py ls step $s > /dev/null; done
  L=$(timeout 10 python w3j.py show | head -1)
  timeout 10 python w3j.py write ${2}_$i
  echo "== $i est $L $lay"
  ./w3try.sh ${2}_$i 1 | grep -E "errors|max load|saved"
done < $1
