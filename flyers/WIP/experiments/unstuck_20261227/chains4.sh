cd "$(dirname "$0")"
until grep -q "over aim" out/over.txt && [ -s out/tilt_long_none.txt ]; do sleep 3; done
for s in 1 2 3 4 5 6 7 8; do ../../../../target/release/gc-lab9.exe build --timing out/n4_24.t --steps 100000 --builders 2 --seed $s -o out/chains/n4_$s.flyer & done; wait
MOVES=4 python tilt.py 57600 2 8 none 0.03 > out/tilt4a.txt 2>&1
MOVES=4 python tilt.py 57600 2 8 shift 0.03 > out/tilt4b.txt 2>&1
MOVES=4 python tilt.py 230000 1 8 shift 0.03 > out/tilt4c.txt 2>&1
python tilt.py 920000 1 8 shift 0.03 > out/tilt_920.txt 2>&1
