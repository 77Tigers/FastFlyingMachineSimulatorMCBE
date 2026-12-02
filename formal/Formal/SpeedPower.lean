/-
A power speed bound: a machine powered only by observers, with at most `W` pending pulses at
any power stage (for instance `W` observers), has speed at most

    10 · PL · W / N   blocks per second.

Why: every extension needs a powered piston or an angry token (`TickResult2.restPw`), and
with observers only, one pulse powers at most one piston (`card_powered_le_pulses`); so at most
`W` extensions start per tick, up to the angry tokens. Each push-pull cycle carries at most
`PL` blocks forward by one (as in `SpeedFwd`), so the X sum of the blocks rises by at most
`PL · W` per tick, and the minimum X by at most `PL · W / N`.

At push limit 1 with a single observer this is `10 / N` bps: below the forward bound of 2 bps
as soon as `N ≥ 6`.
-/
import Formal.SpeedFwd
import Formal.PowerTick

namespace FF

open Std

/-- The counting behind the power bound. `a` = new extensions (state 1), `ap`/`an` = those
facing `+X`/`-X`, `bn`/`cn` = `-X` pistons in states 2/3, `g` = angry tokens, `P` = pulses,
`lf` = forward-moving list cells, `phi` = X sum of the blocks. -/
theorem counting_pow (PL W : Nat) (a ap an bn cn g P : Nat → Nat) (lf phi : Nat → Int)
    (hphi : ∀ t, phi (t + 1) ≤ phi t + lf (t + 1))
    (hlf : ∀ t, lf t ≤ PL * (ap t + cn t))
    (hapn : ∀ t, ap t + an t ≤ a t)
    (hhiN : ∀ t, bn (t + 1) + cn (t + 1) ≤ an t + bn t)
    (hrest : ∀ t, a (t + 1) + g (t + 1) ≤ P t + g t)
    (hP : ∀ t, P t ≤ W) :
    ∀ T, phi T + PL * ((g T + an T + bn T : Nat) : Int) ≤
      phi 0 + PL * ((g 0 + an 0 + bn 0 : Nat) : Int) + PL * W * T := by
  intro T
  induction T with
  | zero => simp
  | succ T ih =>
    have h1 : ((ap (T + 1) + cn (T + 1) : Nat) : Int) +
        ((g (T + 1) + an (T + 1) + bn (T + 1) : Nat) : Int) ≤
        W + ((g T + an T + bn T : Nat) : Int) := by
      have := hapn (T + 1); have := hhiN T; have := hrest T; have := hP T
      push_cast; omega
    have h2 : (PL : Int) * (((ap (T + 1) + cn (T + 1) : Nat) : Int) +
        ((g (T + 1) + an (T + 1) + bn (T + 1) : Nat) : Int)) ≤
        PL * (W + ((g T + an T + bn T : Nat) : Int)) :=
      mul_le_mul_of_nonneg_left h1 (by positivity)
    have h3 := hphi T
    have h4 : lf (T + 1) ≤ (PL : Int) * ((ap (T + 1) + cn (T + 1) : Nat) : Int) := by
      have := hlf (T + 1); push_cast; exact_mod_cast this
    push_cast at h2 h4 ih ⊢
    nlinarith

/-- **The power speed bound.** If every state reached by every run is powered only by
observers (no rod, no redstone block, no hard-powered block) and has at most `W` pending
pulses, then every run has speed at most `10 · PL · W / N` blocks per second. -/
theorem speed_bound_pow {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (W : Nat)
    (hsteady : ∀ o t q b, (stateAt c o s t).get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ o t p, hardPowered (stateAt c o s t) p = false)
    (hpulse : ∀ o t, (stateAt c o s t).pulses.card ≤ W) :
    AlwaysAtMost c s (10 * c.pushLimit * W / s.N) := by
  set PL := c.pushLimit
  set N := s.N
  have hNq : (0 : ℚ) < N := by exact_mod_cast hN
  obtain ⟨m0, hm0⟩ := minX_some_of_body hN
  refine ⟨(s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) : ℚ) / N - m0, ?_⟩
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
  have key := counting_pow PL W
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
      omega)
    (fun i => (card_powered_le_pulses (hsteady o i) (hhard o i)).trans (hpulse o i)) t
  have hmin := minX_mul_le hx'
  rw [hNc t] at hmin
  simp only [stateAt] at key
  have hkey : (N : ℚ) * x' ≤ s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) + PL * W * t := by
    have hk : ((stateAt c o s t).phi : ℚ) ≤
        s.phi + PL * ((s.tokens + s.nSD 1 .nx + s.nSD 2 .nx : Nat) : ℚ) + PL * W * t := by
      have h0 : (0 : Int) ≤ PL * (((stateAt c o s t).tokens + (stateAt c o s t).nSD 1 .nx +
          (stateAt c o s t).nSD 2 .nx : Nat) : Int) := by positivity
      have : (stateAt c o s t).phi ≤
          s.phi + PL * ((s.tokens + s.nSD 1 .nx + s.nSD 2 .nx : Nat) : Int) + PL * W * t := by
        linarith
      exact_mod_cast this
    have hm : ((N : Int) : ℚ) * (x' : ℚ) ≤ ((stateAt c o s t).phi : ℚ) := by exact_mod_cast hmin
    push_cast at hk hm ⊢
    linarith
  have hx'le : (x' : ℚ) ≤ (s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) + PL * W * t) / N := by
    rw [le_div_iff₀ hNq]; linarith
  have hd' : d ≤ (x' : ℚ) - m0 := by exact_mod_cast hd
  have hsplit : (s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) + PL * W * t : ℚ) / N =
      10 * PL * W / N / 10 * t + (s.phi + PL * (s.tokens + s.nSD 1 .nx + s.nSD 2 .nx) : ℚ) / N := by
    field_simp
    ring
  linarith

end FF
