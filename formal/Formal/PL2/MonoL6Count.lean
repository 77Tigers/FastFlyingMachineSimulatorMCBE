/-
Counting core of the paper theorem "no MONOTONE PL2 flyer has period L <= 6"
(`flyers/WIP/experiments/pl2_flyer_20261207/HANDOFF.md`, section 22:33).

Scope: this file checks only the arithmetic. The hypotheses are the paper facts, which hold in the
monotone model (every block moves +X exactly once per period) at L = 6. They are NOT derived from
`Formal/Sim.lean` here:

* bodies sit in mover cycles; a cycle has `e1` bodies of offset -1 (glued/single pushed), `e2` of
  offset -2 (eye lines `[O, P]` and relay lines `[S, P]`), `v2` of offset +2 (glued/single pulled)
  and `v3` of offset +3 (in-row pulled `[Q, g]`); the mover-cycle law at L = 6 gives
  `5 v2 + 8 v3 = 8 e2 + 5 e1` per cycle;
* a cycle without `e1` and `v2` bodies never switches between pushers and pullers, so it is
  push-only (`v3 = 0`) or pull-only (`e2 = 0`);
* every body holds exactly one piston, and every piston fires once per period;
* with `a` eye lines and `b <= a` relay lines (so `e2 = a + b` in total), the observers fire at
  most `a + 3 b` pistons per period.
-/

namespace FF.PL2Mono

/-- Body counts of one mover cycle. -/
structure Cyc where
  e1 : Nat
  e2 : Nat
  v2 : Nat
  v3 : Nat

/-- Sum of one count over all cycles. -/
def tot (f : Cyc → Nat) : List Cyc → Nat
  | [] => 0
  | c :: cs => f c + tot f cs

theorem le_tot (f : Cyc → Nat) : ∀ {cs : List Cyc} {c : Cyc}, c ∈ cs → f c ≤ tot f cs
  | [], _, h => by cases h
  | d :: cs, c, h => by
    simp only [tot]
    rcases List.mem_cons.mp h with rfl | h
    · omega
    · have := le_tot f h; omega

theorem tot_balance : ∀ {cs : List Cyc},
    (∀ c ∈ cs, 5 * c.v2 + 8 * c.v3 = 8 * c.e2 + 5 * c.e1) →
    5 * tot Cyc.v2 cs + 8 * tot Cyc.v3 cs = 8 * tot Cyc.e2 cs + 5 * tot Cyc.e1 cs
  | [], _ => by simp [tot]
  | c :: cs, h => by
    simp only [tot]
    have h1 := h c (List.mem_cons_self ..)
    have h2 := tot_balance (cs := cs) (fun d hd => h d (List.mem_cons_of_mem _ hd))
    omega

/-- **No monotone PL2 flyer with period 6, counting core.** -/
theorem no_flyer_L6 (cs : List Cyc) (a b : Nat)
    (hne : cs ≠ [])
    (hbody : ∀ c ∈ cs, 0 < c.e1 + c.e2 + c.v2 + c.v3)
    (hbal : ∀ c ∈ cs, 5 * c.v2 + 8 * c.v3 = 8 * c.e2 + 5 * c.e1)
    (hpure : ∀ c ∈ cs, c.e1 = 0 → c.v2 = 0 → c.e2 = 0 ∨ c.v3 = 0)
    (he2 : tot Cyc.e2 cs = a + b) (hba : b ≤ a)
    (hfire : tot Cyc.e1 cs + tot Cyc.e2 cs + tot Cyc.v2 cs + tot Cyc.v3 cs ≤ a + 3 * b) :
    False := by
  have hB := tot_balance hbal
  obtain ⟨c, hc⟩ : ∃ c, c ∈ cs := by
    cases cs with
    | nil => exact absurd rfl hne
    | cons c _ => exact ⟨c, List.mem_cons_self ..⟩
  have h1 := le_tot Cyc.e1 hc
  have h2 := le_tot Cyc.v2 hc
  have hz1 : c.e1 = 0 := by omega
  have hz2 : c.v2 = 0 := by omega
  have := hbody c hc
  have := hbal c hc
  rcases hpure c hc hz1 hz2 with h | h <;> omega

end FF.PL2Mono
