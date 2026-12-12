#!/bin/bash
# usage: w3try.sh PICK [margin] [order]   full route (init, gen+route per body), prints show; keeps PICK_sol.json if better
p=$1; m=${2:-1}; order=${3:-"P Q R W01 W23 W45"}
timeout 10 python w3seq.py $p init > /dev/null
for b in $order; do timeout 10 python w3seq.py $p gen $b $m > /dev/null; timeout 10 python w3seq.py $p route $b 4 ${CAP:+$CAP} > /dev/null; done
timeout 10 python w3seq.py $p show > $p.show.txt; grep errors $p.show.txt | cut -c1-200; grep -v "errors\|^$" $p.show.txt
python - $p <<'PY'
import sys, pickle, json, re, os
p = sys.argv[1]; s = open(f'{p}.show.txt').read()
mx = int(re.search(r'max load (\d+)', s).group(1)); ok = 'errors 0' in s and all(v == '(1, 0)' for v in re.findall(r"'\w+': (\(\d+, \d+\))", [l for l in s.splitlines() if ' errors ' in l][0]))
best = json.load(open(f'{p}_best.json'))['load'] if os.path.exists(f'{p}_best.json') else 999
if ok and mx < best:
    st = pickle.load(open(f'{p}_seq.pkl', 'rb'))
    json.dump({b: [list(c) for c in cs] for b, cs in st['added'].items()}, open(f'{p}_sol.json', 'w'))
    json.dump({'load': mx}, open(f'{p}_best.json', 'w')); print('saved best', mx)
PY
