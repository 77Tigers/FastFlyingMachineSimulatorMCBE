cd "$(dirname "$0")"
X=../../../../target/release/gc-lab14.exe
until [ -s out/tilt_920.txt ]; do sleep 3; done
# long chains by the real builder, crews of 2, with and without shifts
for m in 3 4; do for v in 0 30 100; do for s in 1 2 3 4 5 6 7 8; do SHIFT=$v $X build --timing out/n${m}_24.t --steps 100000 --builders 2 --seed $s | sed "s/^/MOVES $m SHIFT $v SEED $s /" >> out/shift_real_chains.txt & done; wait; done; done
python ../next_step_20261225/setting.py $X SHIFT 12000 3 12 35 6 0 30 100 > out/shift_real.txt 2>&1
