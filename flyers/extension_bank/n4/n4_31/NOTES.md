# n4_31  n4_27 powered by eight front bodies of four tower words: six mmwmmw ring bodies at load 18 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/pow4/ (pick4.py, enum4.py, tools/spacetime_join.py, hring/run_fs1.py).
Same ring as n4_27 / n4_30: the PL19 ring without its six front RBs (12 cells per body, every carrier and pad kept).
n4_30 powers the 12 stickies from twelve 2-cell bodies of all six tower words.  Here only four words are used:
X0Pb/X3Pb wmmmmw (RB, the only tower word that fits), X0Qb/X3Qb mmwwmm (RB), X1Pb/X4Pb wwmmmm (RB),
X1Qb/X4Qb mmwwmm (observer), X2Pb/X5Pb wwmmmm (observer), X2Qb/X5Qb mmmmww (RB).  Power cells of the same word and
material share one body, so the front is 8 bodies (each word twice, slime / honey, 2-fold images):
wwmmmm 15 cells (powers 2 stickies, joined by an 11-cell glue path), mmwwmm 6 (2 stickies), mmmmww 2, wmmmmw 2.
Picked by backtracking over every checker-clean (RB or observer, glue side, material) option per sticky pair; the
wwmmmm pieces are joined over precomputed free cells (tools/spacetime_join.py).
Ports: the 8 front bodies are prescribed inputs (caps 18); the six ring bodies are natural outputs.
Loads: ring bodies 12 + <= 6 riders = 18; fails at 17 (push limit exceeded at tick 2).
Why: fewer words and bodies to drive.  At slot level (tools/slot_closure.py) the four words do not close alone
(wwmmmm@4, mmmmww@2, wmmmmw@2, wmmmmw@4 have no option); with one more word, mwmwmm, they close with rider floor 5
(all six tower words close with floor 4 but need 12 bodies).  The ring cannot carry the missing hoppers: they ride
it only in its 18-load slots.
Open: a closed flyer needs an engine of these 8 bodies + a mwmwmm pair with loads <= 18.
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/pow4 && python pick4.py --opts && python enum4.py --force X1Pb:6 --max 3 --save 0 pick4b.pkl && for B in F_T0S F_T2S; do for i in 0 1; do python ../../../../../tools/spacetime_join.py free pick4b.pkl $B --part $i 2 --tie tie4:tie; done; done && python ../../../../../tools/spacetime_join.py join pick4b.pkl --order F_T0S,F_T2S --tie tie4:tie --out join4b.pkl && cp join4b.pkl ../hring/pow4_join4b.pkl && cd ../hring && python run_fs1.py 18 --pkl pow4_join4b.pkl --tag pow4 --cap 18 --samples
