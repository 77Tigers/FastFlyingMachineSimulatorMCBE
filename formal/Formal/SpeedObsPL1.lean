/-
**An observer-powered machine at push limit 1 never beats 1 block per second.**

(`THEORY.md` 1.14 in `flyers/WIP/experiments/pl1_constructor_20261202`.) Weigh the X sum of
the blocks with 2 for non-observers and 1 for observers (`St.psiW`). At push limit 1 a tick
raises this weighted sum plus the number of observers it moves by at most 2 per new
extension of a `+X` piston or retraction of a `-X` piston and 1 per sideways one
(`tick_cost`), so at most 2 per extension over a run (`cost_sum`); every extension needs a
pulse and every pulse an observer move (`pulses_le_obsMoves`), so the weighted sum rises by at
most one per extension. Extensions are at most `K/4` per tick (`stateAt_ext_rate`) and at
most `(N - K)/2` per tick (an observer pulses at most every other stage,
`stateAt_pulses_two`), and the weighted sum is at least `(N + K) · minX`. So the speed is at
most `10 · min(K/4, (N-K)/2) / (N + K) ≤ 1`, the maximum at `K = 2N/3`.
-/
import Formal.ObsCost
import Formal.SpeedObs1

namespace FF

open Std

/-- The weighted X sum is at least `(N + K) · minX` when `minX ≥ 0`. -/
theorem psiW_ge {s : St} {x : Int} (hm : s.minX? = some x) (hx : 0 ≤ x) :
    ((s.N + (s.cls isPK).card : Nat) : Int) * x ≤ s.psiW := by
  classical
  have hsum : ∀ P : Kind → Bool, (∀ k, P k = true → k ≠ .arm) →
      ((s.cls P).card : Int) * x ≤ s.xsum P := by
    intro P hP
    unfold St.xsum
    have : ∑ _q ∈ s.cls P, x ≤ ∑ q ∈ s.cls P, q.x := by
      apply Finset.sum_le_sum
      intro q hq
      obtain ⟨b, hb, hk⟩ := St.mem_cls.mp hq
      exact keys_x_ge hm (St.mem_body.mpr ⟨b, hb, hP _ hk⟩)
    simpa [Finset.sum_const, nsmul_eq_mul] using this
  have h1 := hsum isNOK (by intro k hk; cases k <;> simp_all [isNOK])
  have h2 := hsum isObsK (by intro k hk; cases k <;> simp_all [isObsK])
  -- body = non-observers ∪ observers, and pistons are non-observers
  have hpart : (s.cls isNOK).card + (s.cls isObsK).card = s.N := by
    have hU : s.body = s.cls isNOK ∪ s.cls isObsK := by
      ext q
      simp only [Finset.mem_union, St.mem_body, St.mem_cls]
      constructor
      · rintro ⟨b, hb, hk⟩
        by_cases ho : b.kind = .observer
        · exact Or.inr ⟨b, hb, by simp [isObsK, ho]⟩
        · exact Or.inl ⟨b, hb, by simp [isNOK, ho, hk]⟩
      · rintro (⟨b, hb, hk⟩ | ⟨b, hb, hk⟩)
        · exact ⟨b, hb, by intro h; simp [isNOK, h] at hk⟩
        · exact ⟨b, hb, by intro h; simp [isObsK, h] at hk⟩
    have hD : Disjoint (s.cls isNOK) (s.cls isObsK) := by
      rw [Finset.disjoint_left]
      intro q h1 h2
      obtain ⟨b, hb, hk⟩ := St.mem_cls.mp h1
      obtain ⟨b', hb', hk'⟩ := St.mem_cls.mp h2
      rw [hb] at hb'; cases hb'
      simp_all [isNOK, isObsK]
    unfold St.N
    rw [hU, Finset.card_union_of_disjoint hD]
  have hK : (s.cls isPK).card ≤ (s.cls isNOK).card := by
    apply Finset.card_le_card
    intro q hq
    obtain ⟨b, hb, hk⟩ := St.mem_cls.mp hq
    refine St.mem_cls.mpr ⟨b, hb, ?_⟩
    have : b.kind = .piston := by simpa [isPK] using hk
    simp [isNOK, this]
  unfold St.psiW
  have hKx : ((s.cls isPK).card : Int) * x ≤ ((s.cls isNOK).card : Int) * x :=
    mul_le_mul_of_nonneg_right (by exact_mod_cast hK) hx
  have hpI : ((s.cls isNOK).card : Int) + (s.cls isObsK).card = s.N := by exact_mod_cast hpart
  push_cast
  nlinarith

/-- **Observer-powered PL1 machines go at most 1 block per second.** -/
theorem pl1_obs_one {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 1) (hO : ObsPowered s) : AlwaysAtMost c s 1 := by
  refine speed_bound_obs1_of hW hL hN hO St.psiW St.obsMoves ?_ ?_ ?_ 1 (by norm_num) ?_
  · intro o t
    have h := tick_cost hPL (stateAt_spec (o := o) hW hL t).2.1 (stateAt_spec (o := o) hW hL t).2.2.1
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
  · have hKN := pistons_le_N s
    by_cases hk : 3 * (s.cls isPK).card ≤ 2 * s.N
    · left
      have : (3 : ℚ) * (s.cls isPK).card ≤ 2 * s.N := by exact_mod_cast hk
      linarith
    · right
      push Not at hk
      have : (2 : ℚ) * s.N < 3 * (s.cls isPK).card := by exact_mod_cast hk
      have hc : ((s.N - (s.cls isPK).card : Nat) : ℚ) = s.N - (s.cls isPK).card := by
        push_cast [hKN]; ring
      rw [hc]
      linarith

end FF
