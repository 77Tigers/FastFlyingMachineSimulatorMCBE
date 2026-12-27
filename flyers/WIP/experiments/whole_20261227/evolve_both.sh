# evolve_both.sh MINUTES JOBS_N4 JOBS_N3: both searches of 2026-12-27 go on from their logs
cd "$(dirname "$0")"
python -u evolve.py 4/12 out/evolve_n4 $1 $2 n4_pl14_24_segments.flyer n4_pl14_26_segments.flyer out/explore/n4a_1.flyer out/explore/n4a_2.flyer out/n4_plain_240000_6.flyer >> out/evolve_n4.log 2>&1 &
python -u evolve.py 3/10 out/evolve_n3 $1 $3 ../pulled_roots_20261226/best/seven_blocks_from_9_3bps.flyer strands18_n3_pl11.flyer ../pulled_roots_20261226/out/bred3c/flyers/3_179826385206.flyer >> out/evolve_n3.log 2>&1 &
wait
