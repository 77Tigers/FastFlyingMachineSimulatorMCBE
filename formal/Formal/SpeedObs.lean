/-
Speed bounds for machines powered only by observers, at low push limits.

Pending pulses sit on observers, which are not pistons, so a machine with `N` blocks and `K`
pistons never has more than `N - K` pulses (`pulses_add_pistons_le`). With `speed_bound_pow`
this gives (`speed_bound_pow_NK`, `KindPreserve.lean`)

    v ≤ 10 · PL · (N - K) / N                         (few observers: power-limited)

and `speed_bound_fwd` gives

    v ≤ 10 · PL · K / (PL · K + 4 · N)                (few pistons: cycle-limited).

The first falls and the second rises with the piston share `K / N`, so their minimum is at most
its value where they cross. At push limit 1 the crossing is at `K / N = 2√2 - 2` with value
`10 (3 - 2√2) ≈ 1.716`: **an observer-powered PL1 machine never beats 1.72 blocks per second**
(`pl1_obs_bound`), against 2 for arbitrary power. At push limit 2 the bound is 3 bps
(`pl2_obs_bound`, against 3.33), at push limit 3 it is 4 bps (`pl3_obs_bound`, against 4.29).

"Observer-powered" (`ObsPowered`): the start state has no rod, no redstone block and no solid
block (slime, honey, stone, glazed terracotta). Kinds are preserved (`KindPreserve.lean`), so
no reached state has a permanent source or hard power.

**Halving the power side.** An observer pulsing at one power stage is not moving, while a
pulse at the next stage needs a move in progress at the first (`tick_pulses_two`,
`PulseTwo.lean`): two consecutive states together have at most `N - K` pulses. So
(`speed_bound_obs2`)

    v ≤ 5 · PL · (N - K) / N,

and the crossings drop to: **PL1 ≤ 1.5 bps** (exact `5 (7 - √41) / 2 ≈ 1.492`, at piston share
`(√41 - 5)/2 ≈ 0.70`), **PL2 ≤ 2.7** (exact `10 (2 - √3) ≈ 2.68`), **PL3 ≤ 3.65** (exact `2.5 (9 - √57) ≈ 3.625`)
(`pl1_obs_bound2`, `pl2_obs_bound2`, `pl3_obs_bound2`). In particular no observer-powered
machine at push limit 1 reaches 5/3 bps, the speed of the PL3 compact slime flyer.
-/
import Formal.KindPreserve
import Formal.PulseTwo

namespace FF

open Std

/-- Powered by observers only: no rod, no redstone block, no solid block. -/
def ObsPowered (s : St) : Prop :=
  ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone ∧
    b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed

theorem ObsPowered.steady {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (h : ObsPowered s) :
    ∀ o t q b, (stateAt c o s t).get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone :=
  stateAt_no_rod_redstone hW hL fun q b hb => ⟨(h q b hb).1, (h q b hb).2.1⟩

theorem ObsPowered.hard {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (h : ObsPowered s) :
    ∀ o t p, hardPowered (stateAt c o s t) p = false :=
  stateAt_no_hard hW hL fun q b hb => (h q b hb).2.2

/-- **Observer power bound**: speed ≤ `10 · PL · (N - K) / N`. -/
theorem speed_bound_obs {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hO : ObsPowered s) :
    AlwaysAtMost c s (10 * c.pushLimit * ((s.N - (s.cls isPK).card : Nat) : ℚ) / s.N) :=
  speed_bound_pow_NK hW hL hN (fun q b hb => (hO q b hb).1) (fun q b hb => (hO q b hb).2.1)
    (fun q b hb => (hO q b hb).2.2)

/-! ### Two consecutive states -/

/-- The counting behind `speed_bound_pow`, with the pulses summed instead of bounded. -/
theorem counting_sum (PL : Nat) (a ap an bn cn g P : Nat → Nat) (lf phi : Nat → Int)
    (hphi : ∀ t, phi (t + 1) ≤ phi t + lf (t + 1))
    (hlf : ∀ t, lf t ≤ PL * (ap t + cn t))
    (hapn : ∀ t, ap t + an t ≤ a t)
    (hhiN : ∀ t, bn (t + 1) + cn (t + 1) ≤ an t + bn t)
    (hrest : ∀ t, a (t + 1) + g (t + 1) ≤ P t + g t) :
    ∀ T, phi T + PL * ((g T + an T + bn T : Nat) : Int) ≤
      phi 0 + PL * ((g 0 + an 0 + bn 0 : Nat) : Int) +
        PL * (((Finset.range T).sum P : Nat) : Int) := by
  intro T
  induction T with
  | zero => simp
  | succ T ih =>
    have h1 : ((ap (T + 1) + cn (T + 1) : Nat) : Int) +
        ((g (T + 1) + an (T + 1) + bn (T + 1) : Nat) : Int) ≤
        P T + ((g T + an T + bn T : Nat) : Int) := by
      have := hapn (T + 1); have := hhiN T; have := hrest T
      push_cast; omega
    have h2 : (PL : Int) * (((ap (T + 1) + cn (T + 1) : Nat) : Int) +
        ((g (T + 1) + an (T + 1) + bn (T + 1) : Nat) : Int)) ≤
        PL * (P T + ((g T + an T + bn T : Nat) : Int)) :=
      mul_le_mul_of_nonneg_left h1 (by positivity)
    have h3 := hphi T
    have h4 : lf (T + 1) ≤ (PL : Int) * ((ap (T + 1) + cn (T + 1) : Nat) : Int) := by
      have := hlf (T + 1); push_cast; exact_mod_cast this
    rw [Finset.sum_range_succ]
    push_cast at h2 h4 ih ⊢
    nlinarith

/-- If every two consecutive terms sum to at most `W`, then
`2 · (P 0 + ... + P (T-1)) + P T ≤ W · T + P 0`. -/
theorem sum_pairs_le (P : Nat → Nat) (W : Nat) (hP : ∀ t, P t + P (t + 1) ≤ W) :
    ∀ T, 2 * (Finset.range T).sum P + P T ≤ W * T + P 0 := by
  intro T
  induction T with
  | zero => simp
  | succ T ih =>
    rw [Finset.sum_range_succ]
    have := hP T
    rw [Nat.mul_succ]
    linarith

/-- **Power bound over pairs of states.** If every reached state is powered only by observers
and every two consecutive states have at most `W` pending pulses together, every run has speed
at most `5 · PL · W / N`. -/
theorem speed_bound_pow2 {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (W : Nat)
    (hsteady : ∀ o t q b, (stateAt c o s t).get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ o t p, hardPowered (stateAt c o s t) p = false)
    (hpulse : ∀ o t, (stateAt c o s t).pulses.card + (stateAt c o s (t + 1)).pulses.card ≤ W) :
    AlwaysAtMost c s (5 * c.pushLimit * W / s.N) := by
  set PL := c.pushLimit
  set N := s.N
  have hNq : (0 : ℚ) < N := by exact_mod_cast hN
  obtain ⟨m0, hm0⟩ := minX_some_of_body hN
  refine ⟨(s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) + PL * W / 2 : ℚ) / N - m0, ?_⟩
  rintro o t d ⟨s', x, x', hrun, hx, hx', hd⟩
  rw [hm0] at hx; cases hx
  have hs' : s' = stateAt c o s t := by
    have := (stateAt_spec (o := o) hW hL t).1
    rw [hrun] at this; cases this; rfl
  subst hs'
  have hspec := stateAt_spec (o := o) hW hL
  have hR2 := stateAt_tick (o := o) hW hL
  have hNc : ∀ i, (stateAt c o s i).N = N := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(hspec i).2.2.2.count, ih]
  have hPw : ∀ i, (stateAt c o s i).poweredSet.card ≤ (stateAt c o s i).pulses.card :=
    fun i => card_powered_le_pulses (hsteady o i) (hhard o i)
  have key := counting_sum PL
    (fun i => (stateAt c o s i).nState 1) (fun i => (stateAt c o s i).nSD 1 .px)
    (fun i => (stateAt c o s i).nSD 1 .nx) (fun i => (stateAt c o s i).nSD 2 .nx)
    (fun i => (stateAt c o s i).nSD 3 .nx) (fun i => (stateAt c o s i).tokens)
    (fun i => (stateAt c o s i).poweredSet.card)
    (fun i => (stateAt c o s i).fwdTotal) (fun i => (stateAt c o s i).phi)
    (fun i => (hR2 i).phiF)
    (fun i => fwdTotal_le (hspec i).2.1 (hspec i).2.2.1)
    (fun i => nSD_px_nx_le _ 1)
    (fun i => (hR2 i).hiD .nx)
    (fun i => by
      have h1 := (hR2 i).restPw
      have h2 := Finset.card_le_card (cellsWith_pw_sub_powered (stateAt c o s i))
      omega) t
  have hpair := sum_pairs_le (fun i => (stateAt c o s i).poweredSet.card) W
    (fun i => by have := hpulse o i; have := hPw i; have := hPw (i + 1); omega) t
  have hP0 : (stateAt c o s 0).poweredSet.card ≤ W := by
    have := hpulse o 0; have := hPw 0; omega
  have hmin := minX_mul_le hx'
  rw [hNc t] at hmin
  set S := (Finset.range t).sum fun i => (stateAt c o s i).poweredSet.card with hS
  have hS2n : 2 * S ≤ W * t + W := by omega
  have hS2 : (2 * S : ℚ) ≤ W * t + W := by exact_mod_cast hS2n
  have hkeyI : (N : Int) * x' ≤
      s.phi + PL * ((s.tokens + s.nSD 1 .nx + s.nSD 2 .nx : Nat) : Int) + PL * (S : Int) := by
    have h0 : (0 : Int) ≤ PL * (((stateAt c o s t).tokens + (stateAt c o s t).nSD 1 .nx +
        (stateAt c o s t).nSD 2 .nx : Nat) : Int) := by positivity
    have e0 : stateAt c o s 0 = s := rfl
    simp only [e0] at key
    linarith
  have hkey : (N : ℚ) * x' ≤ s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) + PL * S := by
    have : (((N : Int) * x' : Int) : ℚ) ≤
        ((s.phi + PL * ((s.tokens + s.nSD 1 .nx + s.nSD 2 .nx : Nat) : Int) + PL * (S : Int) :
          Int) : ℚ) := by exact_mod_cast hkeyI
    push_cast at this ⊢
    linarith
  have hPLq : (0 : ℚ) ≤ PL := by positivity
  have hkey2 : (N : ℚ) * x' ≤
      s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) + PL * W / 2 + PL * W / 2 * t := by
    have : (PL : ℚ) * (2 * S) ≤ PL * (W * t + W) := mul_le_mul_of_nonneg_left hS2 hPLq
    nlinarith
  have hx'le : (x' : ℚ) ≤
      (s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) + PL * W / 2 + PL * W / 2 * t) / N := by
    rw [le_div_iff₀ hNq]; linarith
  have hd' : d ≤ (x' : ℚ) - m0 := by exact_mod_cast hd
  have hsplit : (s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) + PL * W / 2 +
      PL * W / 2 * t : ℚ) / N = 5 * PL * W / N / 10 * t +
        (s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) + PL * W / 2 : ℚ) / N := by
    field_simp
    ring
  linarith

/-! ### The crossing with the forward bound -/

/-- With a split point `a / b` of the piston share: `v` bounds the power side `A·PL·(N-K)/N`
above the split and the forward side `10·PL·K/(PL·K+4N)` below it. -/
theorem obs_split (A PL N K : ℚ) (v : ℚ) (hA : 0 ≤ A) (hN : 0 < N) (hK : 0 ≤ K) (hPL : 0 < PL)
    (a b : ℚ) (hb : 0 < b)
    (hhi : A * PL * (b - a) ≤ v * b)
    (hlo : 10 * PL * a ≤ v * (PL * a + 4 * b)) :
    A * PL * (N - K) / N ≤ v ∨ 10 * PL * K / (PL * K + 4 * N) ≤ v := by
  by_cases hs : a * N ≤ b * K
  · left
    rw [div_le_iff₀ hN]
    have hAP : 0 ≤ A * PL := by positivity
    have h1 : A * PL * (N - K) * b ≤ A * PL * (b - a) * N := by nlinarith
    have h2 : A * PL * (b - a) * N ≤ v * b * N := by nlinarith
    nlinarith
  · right
    push Not at hs
    rw [div_le_iff₀ (by positivity)]
    have ha : 0 ≤ a := by
      by_contra ha; push Not at ha
      nlinarith
    have hpos : 0 < PL * a + 4 * b := by positivity
    have h1 : 10 * PL * K * (PL * a + 4 * b) ≤ 10 * PL * a * (PL * K + 4 * N) := by
      have : 40 * PL * (b * K) ≤ 40 * PL * (a * N) := by nlinarith
      nlinarith
    have h2 : 10 * PL * a * (PL * K + 4 * N) ≤ v * (PL * a + 4 * b) * (PL * K + 4 * N) :=
      mul_le_mul_of_nonneg_right hlo (by positivity)
    have : (10 * PL * K) * (PL * a + 4 * b) ≤ (v * (PL * K + 4 * N)) * (PL * a + 4 * b) := by
      nlinarith
    exact le_of_mul_le_mul_right this hpos

/-- From a power bound `A · PL · (N - K) / N` and a split point `a / b` of the piston share. -/
theorem obs_bound_split {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (A : ℚ) (hA : 0 ≤ A)
    (hpow : AlwaysAtMost c s (A * c.pushLimit * ((s.N - (s.cls isPK).card : Nat) : ℚ) / s.N))
    (hPL : 0 < c.pushLimit) (v a b : ℚ) (hb : 0 < b)
    (hhi : A * c.pushLimit * (b - a) ≤ v * b)
    (hlo : 10 * c.pushLimit * a ≤ v * (c.pushLimit * a + 4 * b)) :
    AlwaysAtMost c s v := by
  have hKN := pistons_le_N s
  have hcast : ((s.N - (s.cls isPK).card : Nat) : ℚ) = (s.N : ℚ) - (s.cls isPK).card := by
    push_cast [hKN]; ring
  rw [hcast] at hpow
  rcases obs_split A _ (s.N : ℚ) ((s.cls isPK).card : ℚ) v hA (by exact_mod_cast hN) (by positivity)
    (by exact_mod_cast hPL) a b hb hhi hlo with h | h
  · exact hpow.mono h
  · exact (speed_bound_fwd hW hL hN).mono h

/-- **PL1, observer power: at most 1.72 blocks per second** (the exact crossing is
`10 (3 - 2√2) ≈ 1.716`; split at piston share `207/250`). -/
theorem pl1_obs_bound {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 1) (hO : ObsPowered s) : AlwaysAtMost c s (43 / 25) :=
  obs_bound_split hW hL hN 10 (by norm_num) (speed_bound_obs hW hL hN hO) (by omega) _ 207 250
    (by norm_num) (by rw [hPL]; norm_num) (by rw [hPL]; norm_num)

/-- PL2, observer power: at most 3 blocks per second (split at piston share `17/20`). -/
theorem pl2_obs_bound {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 2) (hO : ObsPowered s) : AlwaysAtMost c s 3 :=
  obs_bound_split hW hL hN 10 (by norm_num) (speed_bound_obs hW hL hN hO) (by omega) _ 17 20
    (by norm_num) (by rw [hPL]; norm_num) (by rw [hPL]; norm_num)

/-- PL3, observer power: at most 4 blocks per second (split at piston share `13/15`). -/
theorem pl3_obs_bound {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 3) (hO : ObsPowered s) : AlwaysAtMost c s 4 :=
  obs_bound_split hW hL hN 10 (by norm_num) (speed_bound_obs hW hL hN hO) (by omega) _ 13 15
    (by norm_num) (by rw [hPL]; norm_num) (by rw [hPL]; norm_num)

/-- **Observer power bound, pairs of states**: speed ≤ `5 · PL · (N - K) / N`. -/
theorem speed_bound_obs2 {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hO : ObsPowered s) :
    AlwaysAtMost c s (5 * c.pushLimit * ((s.N - (s.cls isPK).card : Nat) : ℚ) / s.N) :=
  speed_bound_pow2 hW hL hN _ (hO.steady hW hL) (hO.hard hW hL)
    fun _ t => stateAt_pulses_two hW hL t

/-- **PL1, observer power: at most 1.5 blocks per second** (split at piston share `7/10`). -/
theorem pl1_obs_bound2 {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 1) (hO : ObsPowered s) : AlwaysAtMost c s (3 / 2) :=
  obs_bound_split hW hL hN 5 (by norm_num) (speed_bound_obs2 hW hL hN hO) (by omega) _ 7 10
    (by norm_num) (by rw [hPL]; norm_num) (by rw [hPL]; norm_num)

/-- PL2, observer power: at most 2.7 blocks per second (split at piston share `73/100`). -/
theorem pl2_obs_bound2 {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 2) (hO : ObsPowered s) : AlwaysAtMost c s (27 / 10) :=
  obs_bound_split hW hL hN 5 (by norm_num) (speed_bound_obs2 hW hL hN hO) (by omega) _ 73 100
    (by norm_num) (by rw [hPL]; norm_num) (by rw [hPL]; norm_num)

/-- PL3, observer power: at most 3.65 blocks per second (split at piston share `19/25`). -/
theorem pl3_obs_bound2 {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 3) (hO : ObsPowered s) : AlwaysAtMost c s (73 / 20) :=
  obs_bound_split hW hL hN 5 (by norm_num) (speed_bound_obs2 hW hL hN hO) (by omega) _ 19 25
    (by norm_num) (by rw [hPL]; norm_num) (by rw [hPL]; norm_num)

end FF
