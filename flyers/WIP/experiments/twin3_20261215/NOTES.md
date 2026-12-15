# Two-body 3 bps flyer (2026-12-15)

Proof of concept for the graph editor's "twins": two bodies that carry and fire every piston, and nothing else moves.
**Banked: [two_body_3bps](../../../bank/pl33/two_body_3bps.flyer), 3 bps, PL33, 80/80.**

- **Words** (2 rt slots, 5 per cycle, +3 per cycle): A `mmmww` (slime), B `wmwmm` (honey).
  A is pushed at 0 and 2 and pulled at 1; B is pulled at 1 and 4 and pushed at 3.  Six pistons, all hoppers.
- **Why these words:** [timing.py](timing.py) checks every pair of 5-slot words with slot rules.  This pair, up to
  rotation and swapping, is the only one where every move can be driven.  The editor's own words for the twins graph
  (`mmwmw` / `mwmwm`) fail: a carrier that keeps touching a piston into its fire slot drags it, and in a slot where
  both bodies move, a piston may touch only one of them.
- **Why PL33:** the pistons need only 14 blocks per body (`python build.py carry`).  The rest is glue that joins two
  bodies wound through each other.  The editor reads the flyer as the twins graph at PL11.
- **Lessons, now in the tools:**
  - A push right after the victim moved works when the victim itself carried the pusher in that slot.
    `tools/slot_closure.py` used to forbid that.
  - A redstone block joins nothing: glue, then a block, then glue is two pieces.  `tools/spacetime_join.py` used to
    count it as one.
- pA2 pushes a redstone block into its victim's slime, because slime there would drag its observer.

Rebuild:

    python build.py carry                                          # carry.pkl: contacts, power, carriers
    python ../../../../tools/spacetime_join.py free carry.pkl A --margin 3 3   # and B
    python ../../../../tools/spacetime_join.py join carry.pkl --order A,B --out joined.pkl
    python ../../../../tools/spacetime_join.py prune joined.pkl --keep carry.pkl
    python build.py OUT.flyer 33
