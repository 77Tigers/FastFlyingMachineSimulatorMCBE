# pow4: n4_27's ring powered by four tower words (extension n4_31), and the engine it needs

## Build (each step < 5 s)
- `python pick4.py --opts` caches every checker-clean power option per sticky (RB or observer beside the sticky's
  base at its fire slot, one glue cell on any side, slime or honey) for the words X0Pb T5, X0Qb T2, X1Pb T0,
  X1Qb T2 (observer), X2Pb T0 (observer), X2Qb T4 (from `../tfront/pow2.py`).
- `python enum4.py --force X1Pb:6 --save 0 pick4b.pkl` picks one 2-fold symmetric option per sticky pair, with
  same-word, same-material cells in one body (F_T0S, F_T0H, ...).  The X1Pb option with its RB forward at
  (5, 3, 2) keeps the T0 pieces reachable; the default pick encloses one T0 piece.
- `tools/spacetime_join.py free` (F_T0S, F_T2S, two parts each) and `join --tie tie4:tie` connect the pieces:
  T0 15 cells, T2 6, T4 2, T5 2.  `../hring/run_fs1.py 18 --pkl pow4_join4b.pkl --tag pow4 --cap 18 --samples`
  exports and simulates it: 80/80 both orders at 18, push limit exceeded at 17.

## The engine it needs (slot level, `tools/slot_closure.py`)
{T0, T2, T4, T5} do not close.  Every move but four has a rigid host among them:
- T0: @2 push + @3 pull fired 2 on T2 (one push-then-pull lane), @5 pull fired 4 on T4;
- T2: @4 push + @5 pull fired 4 on T4, @0 pull fired 5 on T5, @1 pull fired 0 on T0;
- T4: @0 push + @1 pull fired 0 on T0, @3 pull fired 2 on T2;
- T5: @1 pull fired 0 on T0, @3 pull fired 2 on T2.
The four missing moves are T4@2 and T5@2 (pulls fired at 1) and T0@4 and T5@4 (pulls fired at 3).  Such hoppers
need a carrier in the slot just before they fire that rests in the fire slot (otherwise it touches the piston in
its fire slot): slot 0 for fire 1, slot 2 for fire 3.  Among the tower words only T1 / T3 qualify; the n4_27 ring
qualifies only in its 18-load slots (X1 / X4 at 0, X0 / X3 at 2).  mwmwmm (Y) does both, and is itself driven
rigidly: @0 pull fired 5 on T5, @2 push fired 2 on T2, @4 push + @5 pull fired 4 on T4.
So the closing engine is 10 bodies (T0, T2, T4, T5 with their feet at the ring, plus a Y pair) and 8 hoppers:
fired 1, carried by T0 / T5 at 3-5 and by Y at 0; fired 3, carried by T2 / T0 at 5, T2 at 0 and 1, Y at 2.
Powers: fire 1 ob:T4 or rb:T5, fire 3 ob:T0.  Lane count per body: T2 hosts 4 lanes and is victim of 3; the others
5-6 lane ends plus hopper contacts, as many as in the six-tower screw (`../tscrew/README.md`).  Not built.
