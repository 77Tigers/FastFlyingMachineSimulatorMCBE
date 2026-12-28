cd "$(dirname "$0")"
until grep -q "pull   0.1" out/pull.txt; do sleep 4; done
python zone.py 57600 1 "zone 0.01 forward" "zone 0.01 back" "zone 0.01 random" "zone 0.02 forward" "zone 0.02 back" "zone 0.02 random" > out/zone2.txt 2>&1
python tilt.py 230000 1 8 shift 0.03 > out/tilt_long.txt 2>&1
