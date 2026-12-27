cd "$(dirname "$0")"
python -u swaps.py 4/12 out/evolve_n4/39.flyer out/swaps_n4 20000 0.15 9 > out/swaps_n4.log 2>&1; python -u knockout.py out/knock_n4 60 40000 9 0.15 out/swaps_n4/log.jsonl > out/knock_n4.log 2>&1; echo done >> out/knock_n4.log
