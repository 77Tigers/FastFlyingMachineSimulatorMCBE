# waits for nothing: one after the other
cd "$(dirname "$0")"
python tilt.py 57600 3 8 none 0.03 > out/tilt2.txt 2>&1
python tilt.py 57600 3 8 shift 0.03 > out/tilt3.txt 2>&1
for m in 1500 10000 40000; do python basin.py $m core n3 n4 machine >> out/basin.txt 2>&1; done
