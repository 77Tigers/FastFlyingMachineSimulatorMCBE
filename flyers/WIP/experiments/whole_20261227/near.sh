# near.sh HEAT STEPS SEEDS N..: kick.py from the 4 best long builds of back_3_N_ppp_ppp_hhp each -> out/near.log
cd "$(dirname "$0")"; h=$1; st=$2; n=$3; shift 3
for N in "$@"; do for f in $(python - $N <<'P'
import re,sys
rows=[]
for l in open('out/backs3.log'):
    m=re.match(r'(back_3_(\d+)_ppp_ppp_hhp) steps (\d+) shift \d+ seed (\d+) built: PL (\d+), loads (\[.*?\])',l)
    if m and m[2]==sys.argv[1]: L=eval(m[6]); rows.append((max(L),L.count(max(L)),f'out/{m[1]}_{m[3]}_{m[4]}.flyer'))
print(' '.join(r[2] for r in sorted(rows)[:4]))
P
); do echo "== $f"; python kick.py out/back_3_${N}_ppp_ppp_hhp.t $f $st $h $n 700 | head -2 | cut -c1-200; done; done >> out/near.log
