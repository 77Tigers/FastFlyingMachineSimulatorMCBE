# Lets the exact solver change a flyer a few segments at a time, to have fewer blocks above a push limit: sh polish.sh EXE FLYER PL SIZE NEAR SECONDS SEED OUT
D=$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd)); R=$D/../../../..; X=$(cd "$(dirname "$1")" && (pwd -W 2>/dev/null || pwd))/$(basename "$1")
timeout $6 python $R/tools/exact_layout.py "$2" --rounds 1000 --size $4 --near $5 --pl $3 --lazy --jobs 3 --time 45 --seed $7 --exe "$X" --out "$8.flyer" > "$8.log" 2>&1; grep -v Trace "$8.log" | tail -1 | cut -c1-260; "$X" close "$8.flyer" | cut -c1-230
