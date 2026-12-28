cd "$(dirname "$0")"
while pgrep -f queue1.sh > /dev/null; do sleep 3; done
X=../../../../target/release/gc-lab10.exe; S=../next_step_20261225/setting.py
python $S $X PRESS 12000 2 12 35 5 13 0 4 > out/press_large.txt 2>&1
python $S $X HOT_SMALL 12000 2 5 9 6 0.5 0.2 0.1 > out/hot_small.txt 2>&1
python price.py 16000 12 0.01,0.03 1.6-1.6p > out/price_cool_press.txt 2>&1
