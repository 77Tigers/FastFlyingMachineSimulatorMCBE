/-
The observer-power bound of `THEORY.md` 1.14 (`pl1_constructor_20261202`), run level.

`costF s'` bounds the cost of the moves made in the tick that produced `s'`: 2 per `+X`
piston that just extended or `-X` piston that just retracted, 1 per sideways piston that just
extended or retracted. Over a run this is at most two per extension (`cost_sum`).

`speed_bound_obs1_of` turns a per-tick ledger for a weighted X sum `ψ` (moves cost at most
`costF`, minus one per observer moved) into a speed bound: the weighted sum rises by at most
one per extension, extensions are at most `K/4` per tick (`ExtRate`) and at most
`(N - K)/2` per tick (`PulseTwo`, pulses on two consecutive states), and `ψ ≥ (N + K) · minX`.
-/
import Formal.Obs1Count
import Formal.ExtRate
import Formal.DirChain
import Formal.SpeedObs

namespace FF

open Std

/-- The move cost bound of the tick that produced `s`. -/
def costF (s : St) : Nat :=
  2 * s.nSD 1 .px + 2 * s.nSD 3 .nx + (s.nSD 1 .py + s.nSD 3 .py) + (s.nSD 1 .ny + s.nSD 3 .ny) +
    (s.nSD 1 .pz + s.nSD 3 .pz) + (s.nSD 1 .nz + s.nSD 3 .nz)

theorem nSD_le_K (s : St) (k : Fin 4) (d : Dir) : s.nSD k d ≤ (s.cls isPK).card := by
  apply Finset.card_le_card
  intro q hq
  obtain ⟨st, an, h⟩ := St.mem_sdCells.mp hq
  exact St.mem_cls.mpr ⟨_, h, rfl⟩

theorem cost_sum {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s) (T : Nat) :
    (Finset.range T).sum (fun t => costF (stateAt c o s (t + 1))) ≤
      2 * (Finset.range T).sum (fun t => (stateAt c o s t).nState 1) + 12 * (s.cls isPK).card := by
  set K := (s.cls isPK).card
  have hspec := stateAt_spec (o := o) hW hL
  have hR2 := stateAt_tick (o := o) hW hL
  have hKc : ∀ i, ((stateAt c o s i).cls isPK).card = K := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(hR2 i).kc, ih]
  have hb : ∀ k d i, (stateAt c o s i).nSD k d ≤ K := fun k d i => by
    rw [← hKc i]; exact nSD_le_K _ k d
  have sh : ∀ d, (Finset.range T).sum (fun t => (stateAt c o s (t + 1)).nSD 1 d) ≤
      (Finset.range T).sum (fun t => (stateAt c o s t).nSD 1 d) + K :=
    fun d => sum_shift_le (fun t => (stateAt c o s t).nSD 1 d) K (fun t => hb 1 d t) T
  have rt : ∀ d, (Finset.range T).sum (fun t => (stateAt c o s (t + 1)).nSD 3 d) ≤
      (Finset.range T).sum (fun t => (stateAt c o s t).nSD 1 d) + K := fun d => by
    have := stateAt_retract_le (o := o) hW hL d T
    have := hb 2 d 0
    simp only [stateAt] at this
    omega
  have hsplit : (Finset.range T).sum (fun t => (stateAt c o s t).nState 1) =
      (Finset.range T).sum (fun t => (stateAt c o s t).nSD 1 .px) +
      (Finset.range T).sum (fun t => (stateAt c o s t).nSD 1 .nx) +
      (Finset.range T).sum (fun t => (stateAt c o s t).nSD 1 .py) +
      (Finset.range T).sum (fun t => (stateAt c o s t).nSD 1 .ny) +
      (Finset.range T).sum (fun t => (stateAt c o s t).nSD 1 .pz) +
      (Finset.range T).sum (fun t => (stateAt c o s t).nSD 1 .nz) := by
    simp only [← Finset.sum_add_distrib]
    apply Finset.sum_congr rfl
    intro t _
    rw [nState_eq_sum_nSD]
    simp [Dir.list]
    ring
  unfold costF
  simp only [Finset.sum_add_distrib, ← Finset.mul_sum]
  have := sh .px; have := rt .nx; have := sh .py; have := rt .py; have := sh .ny; have := rt .ny
  have := sh .pz; have := rt .pz; have := sh .nz; have := rt .nz
  omega

/-- **The observer-power bound from a per-tick ledger.** `ψ` is a weighted X sum with
`ψ ≥ (N + K) · minX` whenever `minX ≥ 0`, each tick raises `ψ` plus the observers it moves by at
most `costF`, and the pulses of each state lie on observers moved in the tick before last. Then
every run has speed at most `v` whenever `v / 10 · (N + K)` covers `K/4` or `(N - K)/2`
extensions per tick. -/
theorem speed_bound_obs1_of {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hO : ObsPowered s) (ψ : St → Int) (om : St → Nat)
    (hcost : ∀ o t, ψ (stateAt c o s (t + 1)) + om (stateAt c o s (t + 1)) ≤
      ψ (stateAt c o s t) + costF (stateAt c o s (t + 1)))
    (hpw : ∀ o t, (stateAt c o s (t + 2)).pulses.card ≤ om (stateAt c o s (t + 1)))
    (hψ : ∀ o t x', (stateAt c o s t).minX? = some x' → 0 ≤ x' →
      ((s.N + (s.cls isPK).card : Nat) : Int) * x' ≤ ψ (stateAt c o s t))
    (v : ℚ) (hv0 : 0 ≤ v)
    (hv : 10 * ((s.cls isPK).card : ℚ) ≤ 4 * v * (s.N + (s.cls isPK).card) ∨
      10 * ((s.N - (s.cls isPK).card : Nat) : ℚ) ≤ 2 * v * (s.N + (s.cls isPK).card)) :
    AlwaysAtMost c s v := by
  set K := (s.cls isPK).card
  set N := s.N
  set W := N - K
  have hNK : (0 : ℚ) < N + K := by
    have h0 : (0 : ℚ) < N := by exact_mod_cast hN
    positivity
  obtain ⟨m0, hm0⟩ := minX_some_of_body hN
  set B : ℚ := (|(ψ s : ℚ)| + 30 * K + W) / (N + K) with hB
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
  have hNc : ∀ i, (stateAt c o s i).N = N := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(hspec i).2.2.2.count, ih]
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
  -- the weighted sum rises by at most one per extension
  have key := counting_obs1 K (12 * K) (fun i => ψ (stateAt c o s i))
    (fun i => om (stateAt c o s i)) (fun i => (stateAt c o s i).nState 1)
    (fun i => (stateAt c o s i).poweredSet.card) (fun i => (stateAt c o s i).tokens)
    (fun i => costF (stateAt c o s i))
    (fun i => hcost o i) (fun T => cost_sum hW hL T) hrest hg ha
    (fun i => (hPw (i + 2)).trans (hpw o i)) t
  set A := (Finset.range t).sum fun i => (stateAt c o s i).nState 1 with hA
  -- two bounds on the extensions
  have hA1 : 4 * A ≤ K * t + 8 * K := by
    have h1 : 4 * (Finset.range t).sum (fun i => (stateAt c o s (i + 1)).nState 1) ≤
        K * t + 4 * K := stateAt_ext_rate (o := o) hW hL t
    have h2 := sum_shift_ge (fun i => (stateAt c o s i).nState 1) K ha t
    linarith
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
  -- to the rationals
  have hmin : ((N + K : Nat) : Int) * x' ≤ ψ (stateAt c o s t) := hψ o t x' hx' hx0
  have hkeyQ : ((N : ℚ) + K) * x' ≤ |(ψ s : ℚ)| + A + 12 * K + 4 * K := by
    have e0 : stateAt c o s 0 = s := rfl
    rw [e0] at key
    have h1 : ((((N + K : Nat) : Int) * x' : Int) : ℚ) ≤ ((ψ s + A + 12 * K + 4 * K : Int) : ℚ) := by
      exact_mod_cast hmin.trans key
    push_cast at h1
    have := le_abs_self (ψ s : ℚ)
    linarith
  have hA1q : (4 : ℚ) * A ≤ K * t + 8 * K := by exact_mod_cast hA1
  have hA2q : (2 : ℚ) * A ≤ W * t + 5 * K + W := by exact_mod_cast hA2
  have hW0 : (0 : ℚ) ≤ W := by positivity
  have hK0 : (0 : ℚ) ≤ K := by positivity
  have ht : (0 : ℚ) ≤ t := by positivity
  have hrate : ((N : ℚ) + K) * x' ≤ |(ψ s : ℚ)| + 30 * K + W + v / 10 * t * (N + K) := by
    rcases hv with h | h
    · have : (A : ℚ) ≤ K / 4 * t + 2 * K := by linarith
      have : (K : ℚ) / 4 * t ≤ v / 10 * t * (N + K) := by
        have : (K : ℚ) / 4 ≤ v / 10 * (N + K) := by linarith
        nlinarith
      linarith
    · have hWq : ((N - K : Nat) : ℚ) = W := rfl
      rw [hWq] at h
      have : (A : ℚ) ≤ W / 2 * t + 5 / 2 * K + W / 2 := by linarith
      have : (W : ℚ) / 2 * t ≤ v / 10 * t * (N + K) := by
        have : (W : ℚ) / 2 ≤ v / 10 * (N + K) := by linarith
        nlinarith
      linarith
  have hx'le : (x' : ℚ) ≤ B + v / 10 * t := by
    rw [hB, div_add' _ _ _ (ne_of_gt hNK), le_div_iff₀ hNK]
    nlinarith
  linarith

end FF
