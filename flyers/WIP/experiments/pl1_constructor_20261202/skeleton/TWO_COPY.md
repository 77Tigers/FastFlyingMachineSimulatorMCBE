# Two copies: one injection replaced by a carried observer (2026-12-02)

`two_copy.py` (run from the repo root) runs two copies of the PQOUD skeleton in the real simulator
at push limit 1:
* copy A in plane z=1, injected from z=0 (injectors face +Z);
* copy B in plane z=2, shifted by **T = 2 ticks and DX = +2 cells**, injected from z=3
  (injectors face -Z).

`timeline.py` records the single-copy injection timeline of `drive.py`, which is the same for
every seed and phase. A's observer faces +Z. Its only pulse each period comes at power stage
34 + 44p, at (6+p, 3). That cell is where B's P sits when it must fire action 10 (pushing B's
observer). So that injection is **dropped**: A's carried observer powers it. B's observer faces
+X and powers nothing.

**Result:** 20/20 pass (seeds 0, 1, 2, 5, 42 × phases 0, 7, 8, 15) over 3 periods. Both planes end
shifted exactly +3 (+1 per period), and all pistons are quiet. Injected pulses per period drop
from 34 to 33. **Control:** with A's observer facing +X, B's P never fires and the run breaks
at tick 60.

**Only one direction works this way.** Copy B's observer pulses at B-time 34 + 44j. For it to
power an A action directly across, and A's observer to power a B action as well, two events
`(τ_A, x_A)` and `(τ_B, x_B)` from the per-period list of plane-y=3 firings would need
`τ_A + τ_B ≡ 24 (mod 44)` and `x_A + x_B = 12 + m`. The list is D hold (0,2), D fire (4,2),
Q fire (14,4), P fire (32,4) and D fire (42,3), normalised to one period. No pair has a τ sum
of 24 or 68. So the cross-facing ±Z observers cannot feed both copies. Replacing more pulses
needs observers that move more often (shuttles) or fan-out.
