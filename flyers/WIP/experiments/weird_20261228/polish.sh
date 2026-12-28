# The exact solver makes light symmetric flyers lighter, some segments at a time: polish.sh PL SECONDS FLYER..   (one after the other, 3 threads each, so many at once: PAR)
PL=$1; S=$2; shift 2; cd "$(dirname "$0")/../../../.."; O=flyers/WIP/experiments/weird_20261228/out/polish; mkdir -p $O; E=$PWD/target/release/gc-world.exe
one() { n=$(basename "$(dirname "$(dirname "$1")")")_$(basename "$1" .flyer); timeout $S python tools/exact_layout.py "$1" --pl $PL --free all --near 2 --shift 2 --time ${T:-25} --rounds 1000 --size ${SIZE:-3} --jobs 3 --lazy --exe $E --out $O/$n.flyer > $O/$n.txt 2>&1; echo "$n $(grep over $O/$n.txt | sed 's/.*over/over/' | sort -t' ' -k2n | head -1)"; }
export -f one; export PL S O E; printf '%s\n' "$@" | xargs -P ${PAR:-2} -I{} bash -c 'one {}'
