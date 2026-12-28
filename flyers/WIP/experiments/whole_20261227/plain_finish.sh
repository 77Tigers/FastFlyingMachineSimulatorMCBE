# plain_finish.sh: the N4 record graph without the longer chain, finished like the one with it: its best builds go on, then short tries with a little heat -> out/plain_finish.log
cd "$(dirname "$0")"
for s in 6 3 4; do for k in 1 2 3 4; do ( f=n4_plain_240000_$s; echo "$f go on seed $k $(SHIFT=20 ../../../../target/release/gc-lab15.exe build --from out/$f.flyer --steps 200000 --seed $k -o out/on_${f}_$k.flyer)" >> out/plain_finish.log ) & done; wait; done
for s in 6 3 4; do for f in out/n4_plain_240000_$s.flyer out/on_n4_plain_240000_${s}_*.flyer; do echo "== kick $f" >> out/plain_finish.log; python kick.py out/n4_plain.t $f 20000 0.1 16 | cut -c1-200 >> out/plain_finish.log; done; done
echo done >> out/plain_finish.log
