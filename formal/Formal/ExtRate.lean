/-
The extension rate: `K` pistons start at most `K/4` extensions per tick on average.

A piston that extends in tick `t` is in state 1 after it, in state 2 one tick later, in state 3
at least one tick after that, and it was resting in the tick before (`SpeedRest`). So each
extension occupies a piston for four tick ends, and over `T` ticks

    4 · (extensions in ticks 1..T) ≤ K · T + 4 · K   (`stateAt_ext_rate`).

This is the "one cycle per 4 ticks" half of the observer-power bound sketched in
`flyers/WIP/experiments/pl1_constructor_20261202/THEORY.md` (1.14).
-/
import Formal.SpeedRest

namespace FF

open Std

/-- The counting: `z` resting, `a`/`b`/`c` in states 1/2/3, `m` moving, `g` angry tokens. -/
theorem counting_ext (K : Nat) (a b c m z g : Nat → Nat)
    (hpart : ∀ t, z t + a t + b t + c t + m t = K)
    (hrest : ∀ t, a (t + 1) + g (t + 1) ≤ z t + g t)
    (hg : ∀ t, g t ≤ K)
    (h12 : ∀ t, a t ≤ b (t + 1))
    (h23lo : ∀ t, a t + b t ≤ b (t + 1) + c (t + 1)) :
    ∀ T, 4 * (Finset.range T).sum (fun t => a (t + 1)) ≤ K * T + 4 * K := by
  -- F(T) = 4 A(T) - Σ (z+a+b+c) - (3a+2b+c)(T) + g(T) never increases
  have hF : ∀ T, (4 * ((Finset.range T).sum (fun t => a (t + 1)) : Nat) : Int) -
      ((Finset.range T).sum (fun t => z t + a t + b t + c t) : Nat) -
      (3 * a T + 2 * b T + c T : Nat) + (g T : Int) ≤ (g 0 : Int) := by
    intro T
    induction T with
    | zero =>
      simp only [Finset.range_zero, Finset.sum_empty]
      push_cast; omega
    | succ T ih =>
      rw [Finset.sum_range_succ, Finset.sum_range_succ]
      have := hrest T; have := h12 T; have := h23lo T
      push_cast at ih ⊢
      omega
  intro T
  have h1 := hF T
  have hsum : (Finset.range T).sum (fun t => z t + a t + b t + c t) ≤ K * T := by
    calc (Finset.range T).sum (fun t => z t + a t + b t + c t)
        ≤ (Finset.range T).sum (fun _ => K) := by
          apply Finset.sum_le_sum
          intro t _
          have := hpart t; omega
      _ = K * T := by simp [mul_comm]
  have hT := hpart T
  have hg0 := hg 0
  have : (4 * ((Finset.range T).sum (fun t => a (t + 1)) : Nat) : Int) ≤ K * T + 4 * K := by
    have hs : (((Finset.range T).sum (fun t => z t + a t + b t + c t) : Nat) : Int) ≤ K * T := by
      exact_mod_cast hsum
    push_cast at h1 hs ⊢
    omega
  exact_mod_cast this

/-- **Extension rate.** Along every run, `4 · (pistons newly in state 1 after ticks 1..T)`
is at most `K · T + 4K`. -/
theorem stateAt_ext_rate {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (T : Nat) :
    4 * (Finset.range T).sum (fun t => (stateAt c o s (t + 1)).nState 1) ≤
      (s.cls isPK).card * T + 4 * (s.cls isPK).card := by
  have hspec := stateAt_spec (o := o) hW hL
  have hR2 := stateAt_tick (o := o) hW hL
  have hKc : ∀ i, ((stateAt c o s i).cls isPK).card = (s.cls isPK).card := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(hR2 i).kc, ih]
  exact counting_ext (s.cls isPK).card
    (fun i => (stateAt c o s i).nState 1) (fun i => (stateAt c o s i).nState 2)
    (fun i => (stateAt c o s i).nState 3) (fun i => (stateAt c o s i).movP.card)
    (fun i => (stateAt c o s i).restP.card) (fun i => (stateAt c o s i).tokens)
    (fun i => by have := pistons_partition (hspec i).2.1; rw [hKc i] at this; omega)
    (fun i => (hR2 i).rest)
    (fun i => by rw [← hKc i]; exact tokens_le (hspec i).2.1)
    (fun i => (hspec i).2.2.2.n1_le)
    (fun i => (hR2 i).lo) T

end FF
