/-
Counting for the observer-power bound of `THEORY.md` 1.14 (`pl1_constructor_20261202`):
abstract inequalities on sequences, no semantics.

Along a run, with `ψ` a weighted X sum, `om t` the observers moved in the tick before state
`t`, `a t` the new extensions, `pw t` the pulses, `g t` the angry tokens and `cost t` the move
cost bound of the tick before state `t`:

* `ψ (t+1) + om (t+1) ≤ ψ t + cost (t+1)`       (per tick ledger, push limit 1)
* `Σ cost (t+1) ≤ 2 Σ a t + C1`                  (each cycle costs at most 2)
* `a (t+1) + g (t+1) ≤ pw t + g t`              (one extension per pulse)
* `pw (t+2) ≤ om (t+1)`                          (pulses come from observer moves)

give `ψ T ≤ ψ 0 + Σ_{t<T} a t + C1 + 4K` (`counting_obs1`): every extension pays for itself
with an observer move, so the weighted X sum rises by at most one per extension.
-/
import Mathlib.Tactic

namespace FF

theorem sum_shift_le (x : Nat → Nat) (K : Nat) (hx : ∀ t, x t ≤ K) (T : Nat) :
    (Finset.range T).sum (fun t => x (t + 1)) ≤ (Finset.range T).sum x + K := by
  have h1 := Finset.sum_range_succ x T
  have h2 := Finset.sum_range_succ' x T
  have := hx T
  linarith

theorem sum_shift_ge (x : Nat → Nat) (K : Nat) (hx : ∀ t, x t ≤ K) (T : Nat) :
    (Finset.range T).sum x ≤ (Finset.range T).sum (fun t => x (t + 1)) + K := by
  have h1 := Finset.sum_range_succ x T
  have h2 := Finset.sum_range_succ' x T
  have := hx 0
  linarith

theorem counting_obs1 (K C1 : Nat) (ψ : Nat → Int) (om a pw g cost : Nat → Nat)
    (hcost : ∀ t, ψ (t + 1) + om (t + 1) ≤ ψ t + cost (t + 1))
    (hcs : ∀ T, (Finset.range T).sum (fun t => cost (t + 1)) ≤ 2 * (Finset.range T).sum a + C1)
    (hrest : ∀ t, a (t + 1) + g (t + 1) ≤ pw t + g t)
    (hg : ∀ t, g t ≤ K) (ha : ∀ t, a t ≤ K)
    (hpw : ∀ t, pw (t + 2) ≤ om (t + 1)) :
    ∀ T, ψ T ≤ ψ 0 + (Finset.range T).sum a + C1 + 4 * K := by
  intro T
  -- the ledger summed
  have hL : ψ T + (((Finset.range T).sum fun t => om (t + 1) : Nat) : Int) ≤
      ψ 0 + (((Finset.range T).sum fun t => cost (t + 1) : Nat) : Int) := by
    induction T with
    | zero => simp
    | succ T ih =>
      rw [Finset.sum_range_succ, Finset.sum_range_succ]
      have := hcost T
      push_cast at ih ⊢
      linarith
  -- extensions three ticks later are paid by observer moves
  have hR : ∀ T, (Finset.range T).sum (fun t => a (t + 3)) + g (T + 2) ≤
      (Finset.range T).sum (fun t => pw (t + 2)) + g 2 := by
    intro T
    induction T with
    | zero => simp
    | succ T ih =>
      rw [Finset.sum_range_succ, Finset.sum_range_succ]
      have := hrest (T + 2)
      linarith
  have hP : (Finset.range T).sum (fun t => pw (t + 2)) ≤ (Finset.range T).sum (fun t => om (t + 1)) :=
    Finset.sum_le_sum fun t _ => hpw t
  -- Σ a t ≤ Σ a (t+3) + 3K
  have hA1 := sum_shift_ge a K ha T
  have hA2 := sum_shift_ge (fun t => a (t + 1)) K (fun t => ha (t + 1)) T
  have hA3 := sum_shift_ge (fun t => a (t + 2)) K (fun t => ha (t + 2)) T
  have hRT := hR T
  have hg2 := hg 2
  have hcsT := hcs T
  have key : (Finset.range T).sum a ≤ (Finset.range T).sum (fun t => om (t + 1)) + 4 * K := by
    linarith
  have hcI : (((Finset.range T).sum fun t => cost (t + 1) : Nat) : Int) ≤
      2 * (((Finset.range T).sum a : Nat) : Int) + C1 := by exact_mod_cast hcsT
  have keyI : (((Finset.range T).sum a : Nat) : Int) ≤
      (((Finset.range T).sum fun t => om (t + 1) : Nat) : Int) + 4 * K := by exact_mod_cast key
  linarith

end FF
