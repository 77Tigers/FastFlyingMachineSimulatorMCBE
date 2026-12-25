# climbs.sh SEED SECONDS NAME..  : a = mmmmww only, k = from the core with a mmmwmw, g = from the hub; k and g may take any word
E=../../../../gc-round4.exe; s=$1; t=$2; shift 2
for n in "$@"; do case $n in
 a) w=A; f="out/bank6_40000_?.flyer out/helix2_a4_40000_?.flyer";;
 k) w=AKG; f="out/core_a_40000_?.flyer out/core_climbed_40000_?.flyer";;
 c) w=AKG; f="out_g/2_16.flyer out/half_f_40000_?.flyer out/cross_f_40000_?.flyer out/g1_f_40000_?.flyer out/g1_2A_40000_?.flyer";;
 h) w=AKG; f="out/hb_*_40000_[1-6].flyer out/g1_hh_b_40000_?.flyer out_c/5_30.flyer";;
 g) w=AKG; f="out/g1_h_40000_?.flyer out/g1_f_40000_?.flyer out/g1_h_e_20000_?.flyer";; esac
 python climb3.py $E $w out_$n $t 10000 $s 10 $f > out_$n.log.tmp 2>&1; echo "== $n $s"; grep -A3 "^{" out_$n.log.tmp | cut -c1-170; mkdir -p out_$n; cat out_$n.log.tmp >> out_$n/log.txt; rm out_$n.log.tmp; done
