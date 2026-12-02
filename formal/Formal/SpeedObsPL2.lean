/-
Observer-powered speed bounds at push limits 2 and 3 from the weighted ledger
(`SpeedObsPL.lean`, `tick_cost_pl`) and the forward bound (`SpeedFwd.lean`).

The weighted bound `5 (2PL - 1) (N - K) / (N + K)` falls with the piston share `k = K / N`
and the forward bound `10 PL K / (PL K + 4N)` rises with it, so split at a share `a / b`:

* PL2: the two meet at `k² + k = 6/5`, `k ≈ 0.704`, `v ≈ 2.604`: **at most 2.61 bps**
  (`SpeedObs`: 2.7).
* PL3: they meet at `21k² + 11k = 20`, `k ≈ 0.749`, `v ≈ 3.596`: **at most 3.6 bps**
  (`SpeedObs`: 3.65).
-/
import Formal.SpeedObsPL
import Formal.ObsCostPL
import Formal.SpeedObsPL1
import Formal.SpeedObs

namespace FF

open Std

/-- **The weighted observer bound at any push limit**, `5 (2PL - 1) (N - K) / (N + K)`. -/
theorem speed_bound_obsW {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : 0 < c.pushLimit) (hO : ObsPowered s) :
    AlwaysAtMost c s (5 * (2 * c.pushLimit - 1) * ((s.N - (s.cls isPK).card : Nat) : ℚ) /
      (s.N + (s.cls isPK).card)) := by
  refine speed_bound_obsW_of hW hL hN hPL hO St.psiW St.obsMoves ?_ ?_ ?_
  · intro o t
    have h := tick_cost_pl (stateAt_spec (o := o) hW hL t).2.1 (stateAt_spec (o := o) hW hL t).2.2.1
      (tick_stateAt (o := o) hW hL t)
    simp only [sideDirs, List.map, List.sum_cons, List.sum_nil] at h
    unfold costF
    push_cast at h ⊢
    linarith
  · intro o t
    exact pulses_le_obsMoves (stateAt_spec (o := o) hW hL (t + 1)).2.1
      (stateAt_spec (o := o) hW hL (t + 1)).2.2.1 (tick_stateAt (o := o) hW hL (t + 1))
  · intro o t x hm hx
    have h := psiW_ge hm hx
    have hR2 := stateAt_tick (o := o) hW hL
    have hKc : ∀ i, ((stateAt c o s i).cls isPK).card = (s.cls isPK).card := by
      intro i
      induction i with
      | zero => rfl
      | succ i ih => rw [(hR2 i).kc, ih]
    have hNc : ∀ i, (stateAt c o s i).N = s.N := by
      intro i
      induction i with
      | zero => rfl
      | succ i ih => rw [(stateAt_spec (o := o) hW hL i).2.2.2.count, ih]
    rw [hKc t, hNc t] at h
    exact h

/-- The split for the weighted bound against the forward bound. -/
theorem obsW_split (A PL N K v a b : ℚ) (hA : 0 ≤ A) (hN : 0 < N) (hK : 0 ≤ K) (hPL : 0 < PL)
    (ha : 0 ≤ a) (hb : 0 < b)
    (hhi : A * (b - a) ≤ v * (b + a))
    (hlo : 10 * PL * a ≤ v * (PL * a + 4 * b)) :
    A * (N - K) / (N + K) ≤ v ∨ 10 * PL * K / (PL * K + 4 * N) ≤ v := by
  by_cases hs : a * N ≤ b * K
  · left
    rw [div_le_iff₀ (by positivity)]
    have hba : 0 < b + a := by positivity
    have h0 : (N - K) * (b + a) ≤ (b - a) * (N + K) := by nlinarith
    have h1 : A * ((N - K) * (b + a)) ≤ A * ((b - a) * (N + K)) := mul_le_mul_of_nonneg_left h0 hA
    have h2 : A * (b - a) * (N + K) ≤ v * (b + a) * (N + K) :=
      mul_le_mul_of_nonneg_right hhi (by positivity)
    have : (A * (N - K)) * (b + a) ≤ (v * (N + K)) * (b + a) := by nlinarith
    exact le_of_mul_le_mul_right this hba
  · right
    push Not at hs
    rw [div_le_iff₀ (by positivity)]
    have hpos : 0 < PL * a + 4 * b := by positivity
    have h1 : 10 * PL * K * (PL * a + 4 * b) ≤ 10 * PL * a * (PL * K + 4 * N) := by
      have : 40 * PL * (b * K) ≤ 40 * PL * (a * N) := by nlinarith
      nlinarith
    have h2 : 10 * PL * a * (PL * K + 4 * N) ≤ v * (PL * a + 4 * b) * (PL * K + 4 * N) :=
      mul_le_mul_of_nonneg_right hlo (by positivity)
    have : (10 * PL * K) * (PL * a + 4 * b) ≤ (v * (PL * K + 4 * N)) * (PL * a + 4 * b) := by
      nlinarith
    exact le_of_mul_le_mul_right this hpos

/-- From the weighted bound and a split point `a / b` of the piston share. -/
theorem obsW_bound_split {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : 0 < c.pushLimit) (hO : ObsPowered s) (v a b : ℚ) (ha : 0 ≤ a) (hb : 0 < b)
    (hhi : 5 * (2 * (c.pushLimit : ℚ) - 1) * (b - a) ≤ v * (b + a))
    (hlo : 10 * c.pushLimit * a ≤ v * (c.pushLimit * a + 4 * b)) :
    AlwaysAtMost c s v := by
  have hKN := pistons_le_N s
  have hpow := speed_bound_obsW hW hL hN hPL hO
  have hcast : ((s.N - (s.cls isPK).card : Nat) : ℚ) = (s.N : ℚ) - (s.cls isPK).card := by
    push_cast [hKN]; ring
  rw [hcast] at hpow
  have hA : (0 : ℚ) ≤ 5 * (2 * c.pushLimit - 1) := by
    have : (1 : ℚ) ≤ c.pushLimit := by exact_mod_cast hPL
    linarith
  rcases obsW_split _ c.pushLimit (s.N : ℚ) ((s.cls isPK).card : ℚ) v a b hA
    (by exact_mod_cast hN) (by positivity) (by exact_mod_cast hPL) ha hb hhi hlo with h | h
  · exact hpow.mono h
  · exact (speed_bound_fwd hW hL hN).mono h

/-- **PL2, observer power: at most 2.61 blocks per second** (split at piston share `141/200`;
the exact crossing is `≈ 2.604`). -/
theorem pl2_obs_bound3 {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 2) (hO : ObsPowered s) : AlwaysAtMost c s (261 / 100) :=
  obsW_bound_split hW hL hN (by omega) hO _ 141 200 (by norm_num) (by norm_num)
    (by rw [hPL]; norm_num) (by rw [hPL]; norm_num)

/-- **PL3, observer power: at most 3.6 blocks per second** (split at piston share `3/4`;
the exact crossing is `≈ 3.596`). -/
theorem pl3_obs_bound3 {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 3) (hO : ObsPowered s) : AlwaysAtMost c s (18 / 5) :=
  obsW_bound_split hW hL hN (by omega) hO _ 3 4 (by norm_num) (by norm_num)
    (by rw [hPL]; norm_num) (by rw [hPL]; norm_num)

end FF
