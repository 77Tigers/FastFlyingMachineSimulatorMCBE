/-
Power accounting over ticks and runs: every extension needs power (or an angry token).

`TickResult2.restPw` (`Lemmas/RestTick.lean`): after one tick, the pistons in state 1 (exactly
the pistons that started an extension in that tick) plus the angry tokens left are at most the
pistons that tick's power stage powers plus the angry tokens before. Here:

* `tick_ext_le_powered`: the same with `St.poweredSet`;
* `tick_ext_le_pulses`: with no rod, no redstone block and no hard-powered block, at most one
  extension per observer pulse (`card_powered_le_pulses`);
* `run_ext_le_powered`, `run_ext_le_pulses`: summed over a run, the extensions started in the
  first `n` ticks are at most the powered pistons (pulses) at those ticks plus the angry tokens
  at the start. So a machine powered only by observers makes at most one extension per pulse,
  up to a constant.
-/
import Formal.SpeedRest
import Formal.PowerCount

namespace FF

open Std

/-- The cells the power stage powers lie in `poweredSet`. -/
theorem cellsWith_pw_sub_powered (s : St) :
    (s.cellsWith fun q _ => (powerStage s).2.contains q) ⊆ s.poweredSet := by
  intro q hq
  obtain ⟨b, hb, hk⟩ := St.mem_cellsWith.mp hq
  have hp := powerStage_pw_powered hk
  obtain ⟨d, st, an, k, hg⟩ := powerStage_pw_piston hk
  unfold St.poweredSet
  rw [Finset.mem_filter]
  exact ⟨St.mem_body.mpr ⟨_, hg, by simp [Block.kind]⟩, hp⟩

/-- **One tick: extensions need power.** The pistons that start an extension in a tick (those
in state 1 afterwards), plus the angry tokens left, are at most the powered pistons plus the
angry tokens before. -/
theorem tick_ext_le_powered {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s)
    (hL : ListsOK c s) (h : tick c o s = .ok s') :
    s'.nState 1 + s'.tokens ≤ s.poweredSet.card + s.tokens := by
  obtain ⟨s'', h', hR⟩ := tick_spec2 hW hL o
  rw [h] at h'; cases h'
  have := Finset.card_le_card (cellsWith_pw_sub_powered s)
  have := hR.restPw
  omega

/-- **One tick, observers only: at most one extension per pulse** (plus angry tokens). -/
theorem tick_ext_le_pulses {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s)
    (hL : ListsOK c s) (h : tick c o s = .ok s')
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) :
    s'.nState 1 + s'.tokens ≤ s.pulses.card + s.tokens := by
  have := tick_ext_le_powered hW hL h
  have := card_powered_le_pulses hsteady hhard
  omega

/-- **A run: extensions need power.** Over the first `n` ticks, the extensions started are at
most the powered pistons at those ticks plus the angry tokens at the start. -/
theorem run_ext_le_powered {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (n : Nat) :
    (∑ t ∈ Finset.range n, (stateAt c o s (t + 1)).nState 1) + (stateAt c o s n).tokens ≤
      (∑ t ∈ Finset.range n, (stateAt c o s t).poweredSet.card) + s.tokens := by
  induction n with
  | zero => simp [stateAt]
  | succ n ih =>
    rw [Finset.sum_range_succ, Finset.sum_range_succ]
    have hR := stateAt_tick (o := o) hW hL n
    have h1 := hR.restPw
    have h2 := Finset.card_le_card (cellsWith_pw_sub_powered (stateAt c o s n))
    omega

/-- **A run, observers only: at most one extension per pulse**, up to the angry tokens at the
start. The hypotheses ask for no rod, no redstone block and no hard-powered block at every
tick. -/
theorem run_ext_le_pulses {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (n : Nat)
    (hsteady : ∀ t < n, ∀ q b, (stateAt c o s t).get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t < n, ∀ p, hardPowered (stateAt c o s t) p = false) :
    (∑ t ∈ Finset.range n, (stateAt c o s (t + 1)).nState 1) ≤
      (∑ t ∈ Finset.range n, (stateAt c o s t).pulses.card) + s.tokens := by
  have h := run_ext_le_powered (o := o) hW hL n
  have hle : (∑ t ∈ Finset.range n, (stateAt c o s t).poweredSet.card) ≤
      ∑ t ∈ Finset.range n, (stateAt c o s t).pulses.card := by
    apply Finset.sum_le_sum
    intro t ht
    exact card_powered_le_pulses (hsteady t (Finset.mem_range.mp ht))
      (hhard t (Finset.mem_range.mp ht))
  omega

end FF
