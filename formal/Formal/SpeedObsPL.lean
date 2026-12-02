/-
The weighted-ledger observer bound at any push limit (`THEORY.md` 1.14, last remark).

At push limit `PL` a tick raises the weighted X sum `ψ` (2 per non-observer, 1 per observer)
plus the observers it moves by at most `PL · costF` (`hcost`), so by at most `2 PL` per
extension over a run, while every extension needs an observer move: `ψ` rises by at most
`2 PL - 1` per extension, and extensions are at most `(N - K) / 2` per tick. So

    v ≤ 5 · (2 PL - 1) · (N - K) / (N + K)        (`speed_bound_obsW_of`).

With the forward bound this improves `SpeedObs` slightly above push limit 1 (PL2: 2.61
instead of 2.7, PL3: 3.6 instead of 3.65), see `SpeedObsPL2.lean`.
-/
import Formal.SpeedObs1

namespace FF

open Std

theorem counting_obsm (K C1 m : Nat) (ψ : Nat → Int) (om a pw g cost : Nat → Nat)
    (hm : 1 ≤ m)
    (hcost : ∀ t, ψ (t + 1) + om (t + 1) ≤ ψ t + cost (t + 1))
    (hcs : ∀ T, (Finset.range T).sum (fun t => cost (t + 1)) ≤ m * (Finset.range T).sum a + C1)
    (hrest : ∀ t, a (t + 1) + g (t + 1) ≤ pw t + g t)
    (hg : ∀ t, g t ≤ K) (ha : ∀ t, a t ≤ K)
    (hpw : ∀ t, pw (t + 2) ≤ om (t + 1)) :
    ∀ T, ψ T ≤ ψ 0 + ((m - 1 : Nat) : Int) * ((Finset.range T).sum a : Nat) + C1 + 4 * K := by
  intro T
  have hL : ψ T + (((Finset.range T).sum fun t => om (t + 1) : Nat) : Int) ≤
      ψ 0 + (((Finset.range T).sum fun t => cost (t + 1) : Nat) : Int) := by
    induction T with
    | zero => simp
    | succ T ih =>
      rw [Finset.sum_range_succ, Finset.sum_range_succ]
      have := hcost T
      push_cast at ih ⊢
      linarith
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
  have hA1 := sum_shift_ge a K ha T
  have hA2 := sum_shift_ge (fun t => a (t + 1)) K (fun t => ha (t + 1)) T
  have hA3 := sum_shift_ge (fun t => a (t + 2)) K (fun t => ha (t + 2)) T
  have hRT := hR T
  have hg2 := hg 2
  have hcsT := hcs T
  have key : (Finset.range T).sum a ≤ (Finset.range T).sum (fun t => om (t + 1)) + 4 * K := by
    linarith
  have hcI : (((Finset.range T).sum fun t => cost (t + 1) : Nat) : Int) ≤
      (m : Int) * (((Finset.range T).sum a : Nat) : Int) + C1 := by exact_mod_cast hcsT
  have keyI : (((Finset.range T).sum a : Nat) : Int) ≤
      (((Finset.range T).sum fun t => om (t + 1) : Nat) : Int) + 4 * K := by exact_mod_cast key
  have hm1 : ((m - 1 : Nat) : Int) = (m : Int) - 1 := by omega
  rw [hm1]
  linarith

/-- **Weighted observer bound at any push limit.** -/
theorem speed_bound_obsW_of {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : 0 < c.pushLimit) (hO : ObsPowered s) (ψ : St → Int) (om : St → Nat)
    (hcost : ∀ o t, ψ (stateAt c o s (t + 1)) + om (stateAt c o s (t + 1)) ≤
      ψ (stateAt c o s t) + c.pushLimit * costF (stateAt c o s (t + 1)))
    (hpw : ∀ o t, (stateAt c o s (t + 2)).pulses.card ≤ om (stateAt c o s (t + 1)))
    (hψ : ∀ o t x', (stateAt c o s t).minX? = some x' → 0 ≤ x' →
      ((s.N + (s.cls isPK).card : Nat) : Int) * x' ≤ ψ (stateAt c o s t)) :
    AlwaysAtMost c s (5 * (2 * c.pushLimit - 1) * ((s.N - (s.cls isPK).card : Nat) : ℚ) /
      (s.N + (s.cls isPK).card)) := by
  set K := (s.cls isPK).card
  set N := s.N
  set W := N - K
  set PL := c.pushLimit
  set v : ℚ := 5 * (2 * PL - 1) * (W : ℚ) / (N + K) with hv
  have hNK : (0 : ℚ) < N + K := by
    have h0 : (0 : ℚ) < N := by exact_mod_cast hN
    positivity
  have hPLq : (1 : ℚ) ≤ PL := by exact_mod_cast hPL
  have hv0 : 0 ≤ v := by
    rw [hv]; apply div_nonneg _ hNK.le
    have : (0 : ℚ) ≤ 2 * PL - 1 := by linarith
    positivity
  obtain ⟨m0, hm0⟩ := minX_some_of_body hN
  set B : ℚ := (|(ψ s : ℚ)| + (12 * PL + 4) * K + 2 * PL * (5 * K + W)) / (N + K) with hB
  have hB0 : 0 ≤ B := by rw [hB]; positivity
  refine ⟨B - m0, ?_⟩
  rintro o t d ⟨s', x, x', hrun, hx, hx', hd⟩
  rw [hm0] at hx; cases hx
  have hs' : s' = stateAt c o s t := by
    have := (stateAt_spec (o := o) hW hL t).1
    rw [hrun] at this; cases this; rfl
  subst hs'
  have hd' : d ≤ (x' : ℚ) - m0 := by exact_mod_cast hd
  have ht0 : (0 : ℚ) ≤ v / 10 * t := by positivity
  by_cases hx0 : x' < 0
  · have : (x' : ℚ) < 0 := by exact_mod_cast hx0
    linarith
  push Not at hx0
  have hspec := stateAt_spec (o := o) hW hL
  have hR2 := stateAt_tick (o := o) hW hL
  have hKc : ∀ i, ((stateAt c o s i).cls isPK).card = K := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(hR2 i).kc, ih]
  have hsteady := hO.steady hW hL
  have hhard := hO.hard hW hL
  have hPw : ∀ i, (stateAt c o s i).poweredSet.card ≤ (stateAt c o s i).pulses.card :=
    fun i => card_powered_le_pulses (hsteady o i) (hhard o i)
  have hrest : ∀ i, (stateAt c o s (i + 1)).nState 1 + (stateAt c o s (i + 1)).tokens ≤
      (stateAt c o s i).poweredSet.card + (stateAt c o s i).tokens := fun i => by
    have h1 := (hR2 i).restPw
    have h2 := Finset.card_le_card (cellsWith_pw_sub_powered (stateAt c o s i))
    omega
  have hg : ∀ i, (stateAt c o s i).tokens ≤ K := fun i => by
    rw [← hKc i]; exact tokens_le (hspec i).2.1
  have ha : ∀ i, (stateAt c o s i).nState 1 ≤ K := fun i => by
    rw [← hKc i]
    have := pistons_partition (hspec i).2.1
    omega
  have hcs : ∀ T, (Finset.range T).sum (fun i => PL * costF (stateAt c o s (i + 1))) ≤
      (2 * PL) * (Finset.range T).sum (fun i => (stateAt c o s i).nState 1) + 12 * PL * K := by
    intro T
    have := cost_sum (o := o) hW hL T
    rw [← Finset.mul_sum]
    have := Nat.mul_le_mul_left PL this
    linarith
  have key := counting_obsm K (12 * PL * K) (2 * PL) (fun i => ψ (stateAt c o s i))
    (fun i => om (stateAt c o s i)) (fun i => (stateAt c o s i).nState 1)
    (fun i => (stateAt c o s i).poweredSet.card) (fun i => (stateAt c o s i).tokens)
    (fun i => PL * costF (stateAt c o s i)) (by omega)
    (fun i => by have := hcost o i; push_cast at this ⊢; linarith) hcs hrest hg ha
    (fun i => (hPw (i + 2)).trans (hpw o i)) t
  set A := (Finset.range t).sum fun i => (stateAt c o s i).nState 1 with hA
  have hA2 : 2 * A ≤ W * t + 5 * K + W := by
    have hpair : ∀ i, (stateAt c o s i).poweredSet.card +
        (stateAt c o s (i + 1)).poweredSet.card ≤ W := fun i => by
      have h1 := stateAt_pulses_two (o := o) hW hL i
      have := hPw i; have := hPw (i + 1)
      omega
    have hp := sum_pairs_le (fun i => (stateAt c o s i).poweredSet.card) W hpair t
    have hr : ∀ T, (Finset.range T).sum (fun i => (stateAt c o s (i + 1)).nState 1) +
        (stateAt c o s T).tokens ≤
        (Finset.range T).sum (fun i => (stateAt c o s i).poweredSet.card) + (stateAt c o s 0).tokens := by
      intro T
      induction T with
      | zero => simp
      | succ T ih =>
        rw [Finset.sum_range_succ, Finset.sum_range_succ]
        have := hrest T
        linarith
    have h3 := hr t
    have h4 := sum_shift_ge (fun i => (stateAt c o s i).nState 1) K ha t
    have h5 := hg 0
    have hP0 := hpair 0
    linarith
  have hmin : ((N + K : Nat) : Int) * x' ≤ ψ (stateAt c o s t) := hψ o t x' hx' hx0
  have hm1 : ((2 * PL - 1 : Nat) : ℚ) = 2 * PL - 1 := by
    have : 1 ≤ 2 * PL := by omega
    push_cast [this]; ring
  have hkeyQ : ((N : ℚ) + K) * x' ≤ |(ψ s : ℚ)| + (2 * PL - 1) * A + 12 * PL * K + 4 * K := by
    have e0 : stateAt c o s 0 = s := rfl
    rw [e0] at key
    have h1 : ((((N + K : Nat) : Int) * x' : Int) : ℚ) ≤
        ((ψ s + ((2 * PL - 1 : Nat) : Int) * (A : Int) + (12 * PL * K : Nat) + 4 * K : Int) : ℚ) := by
      exact_mod_cast hmin.trans key
    push_cast at h1
    rw [← hm1]
    have := le_abs_self (ψ s : ℚ)
    linarith
  have hA2q : (2 : ℚ) * A ≤ W * t + 5 * K + W := by exact_mod_cast hA2
  have hW0 : (0 : ℚ) ≤ W := by positivity
  have hK0 : (0 : ℚ) ≤ K := by positivity
  have ht : (0 : ℚ) ≤ t := by positivity
  have hc : (0 : ℚ) ≤ 2 * PL - 1 := by linarith
  have hAq : (2 * PL - 1 : ℚ) * A ≤ (2 * PL - 1) * ((W * t + 5 * K + W) / 2) := by
    apply mul_le_mul_of_nonneg_left _ hc; linarith
  have hvt : v / 10 * t * (N + K) = (2 * PL - 1) * (W / 2) * t := by
    rw [hv]; field_simp; ring
  have hx'le : (x' : ℚ) ≤ B + v / 10 * t := by
    rw [hB, div_add' _ _ _ (ne_of_gt hNK), le_div_iff₀ hNK]
    have : (|(ψ s : ℚ)| + (12 * PL + 4) * K + 2 * PL * (5 * K + W) + v / 10 * t * (N + K)) ≥
        |(ψ s : ℚ)| + (2 * PL - 1) * A + 12 * PL * K + 4 * K := by
      rw [hvt]
      nlinarith
    nlinarith
  linarith

end FF
