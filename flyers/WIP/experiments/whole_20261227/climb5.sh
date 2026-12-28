# climb5.sh SECONDS FIRST LAST: N4 graphs by estimate and strain, from different starts and heats -> out/est5
cd "$(dirname "$0")"; ST="n4_pl14_24_segments.flyer out/evolve_n4/5.flyer ../../../bank/pl14/twenty_one_segments_333.flyer ../pulled_roots_20261226/best/six_blocks_from_13.flyer ../pulled_roots_20261226/best/one_block_from_14.flyer"
for s in $(seq $2 $3); do PULL=.35 python est_climb.py 4/12 $1 $s out/est5/n4 $(python -c "print([.15,.3,.6,1.2][$s%4])") $ST >> out/est5.log 2>&1 & done; wait; echo done >> out/est5.log
