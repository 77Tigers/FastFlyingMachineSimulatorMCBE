/-
Power fan-out with solid blocks allowed (no rods, no redstone blocks).

With hard power a pulsing observer at `q` facing `t` powers the piston at `t`, or, when `t` is a
solid block, the pistons next to `t`. The observer `q` is itself a neighbour of `t` and no piston,
so each pulse powers at most `1 + 5 = 6` pistons (`card_powered_le_fan`). With the two-state
pulse bound this gives `speed ≤ 30 · PL · (N - K) / N` (`speed_bound_fan_start`) and, with the
forward bound, **PL1 machines without rods and redstone blocks stay at or below 1.9 bps**
(`pl1_norod_bound`, split at piston share `937/1000`).
-/
import Formal.SpeedObs

namespace FF

open Std

/-- The six neighbours of a cell. -/
def nbrs (t : Pos) : Finset Pos := (Dir.all.map t.add).toFinset

theorem pos_add_opp (t : Pos) (d : Dir) : (t.add d.opp).add d = t := by
  cases t; cases d <;> simp [Pos.add, Dir.opp, Dir.dx, Dir.dy, Dir.dz]

theorem pos_add_add_opp (t : Pos) (d : Dir) : (t.add d).add d.opp = t := by
  cases t; cases d <;> simp [Pos.add, Dir.opp, Dir.dx, Dir.dy, Dir.dz]

theorem mem_nbrs {t p : Pos} (d : Dir) (h : p = t.add d) : p ∈ nbrs t := by
  subst h
  unfold nbrs
  rw [List.mem_toFinset, List.mem_map]
  exact ⟨d, by cases d <;> simp [Dir.all], rfl⟩

theorem nbrs_card_le (t : Pos) : (nbrs t).card ≤ 6 :=
  (List.toFinset_card_le _).trans (by simp [Dir.all])

/-- A pulsing observer lies among the neighbours of the cell it faces. -/
theorem pulse_mem_nbrs {s : St} {q : Pos} (hq : q ∈ s.pulses) : q ∈ nbrs (s.facedBy q) := by
  rw [mem_pulses] at hq
  unfold St.pulseAt at hq
  split at hq
  · rename_i d hg
    refine mem_nbrs d.opp ?_
    unfold St.facedBy
    rw [hg]
    simp only [Option.get!, Block.dir]
    exact (pos_add_add_opp q d).symm
  · cases hq

theorem powered_fan_mem {s : St}
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    {p : Pos} (hp : pistonPowered s p = true) :
    ∃ q ∈ s.pulses, p = s.facedBy q ∨ (p ∈ nbrs (s.facedBy q) ∧ p ≠ q) := by
  unfold pistonPowered at hp
  split at hp
  · rename_i d st an k hg
    rw [List.any_eq_true] at hp
    obtain ⟨e, -, he⟩ := hp
    simp only [Bool.and_eq_true, Bool.or_eq_true] at he
    obtain ⟨-, he | he⟩ := he
    · -- hard power
      unfold hardPowered at he
      cases hgt : s.get (p.add e) with
      | none => rw [hgt] at he; simp at he
      | some tb =>
        rw [hgt] at he
        simp only [Bool.and_eq_true, List.any_eq_true] at he
        obtain ⟨-, d', -, hd'⟩ := he
        cases hq : s.get ((p.add e).add d'.opp) with
        | none => rw [hq] at hd'; simp at hd'
        | some nb =>
          rw [hq] at hd'
          have hs := hsteady _ _ hq
          cases nb with
          | observer d'' pw m =>
            cases pw <;> cases m <;> simp at hd'
            have hd : d'' = d' := by simpa using hd'
            subst hd
            have hqp : ((p.add e).add d''.opp) ∈ s.pulses := by
              rw [mem_pulses]; simp [St.pulseAt, hq]
            have hf : s.facedBy ((p.add e).add d''.opp) = p.add e := by
              unfold St.facedBy; rw [hq]
              simp only [Option.get!, Block.dir]
              exact pos_add_opp _ _
            refine ⟨_, hqp, Or.inr ⟨?_, ?_⟩⟩
            · rw [hf]; exact mem_nbrs e.opp (pos_add_add_opp p e).symm
            · intro hpq
              rw [← hpq, hg] at hq; cases hq
          | rod d' m => exact absurd rfl hs.1
          | plain k m => cases k <;> simp at hd'
          | piston d' st' an' k' m => simp at hd'
    · cases hnb : s.get (p.add e) with
      | none => rw [hnb] at he; simp at he
      | some nb =>
        rw [hnb] at he
        have hs := hsteady _ _ hnb
        cases nb with
        | observer d' pw m =>
          simp [Block.moving, Block.kind, Block.powered, Block.dir] at he
          obtain ⟨hm, hpw, h3⟩ := he
          subst hm; subst hpw
          refine ⟨p.add e, ?_, Or.inl ?_⟩
          · rw [mem_pulses]; simp [St.pulseAt, hnb]
          · unfold St.facedBy
            rw [hnb]
            simpa [Block.dir] using h3.symm
        | rod d' m => exact absurd rfl hs.1
        | plain k m =>
          cases k <;> simp [Block.moving, Block.kind] at he hs
        | piston d' st' an' k' m => simp [Block.moving, Block.kind] at he
  · exact absurd hp (by simp)


/-- **At most six powered pistons per pulse.** Without rods and redstone blocks (solid blocks
allowed), every powered piston is the cell a pulsing observer faces, or (through a hard-powered
solid block there) one of the other five neighbours of that cell. -/
theorem card_powered_le_fan {s : St}
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone) :
    s.poweredSet.card ≤ 6 * s.pulses.card := by
  classical
  have hsub : s.poweredSet ⊆ s.pulses.biUnion
      (fun q => insert (s.facedBy q) ((nbrs (s.facedBy q)).erase q)) := by
    intro p hp
    rw [St.poweredSet, Finset.mem_filter] at hp
    obtain ⟨q, hq, h | ⟨h1, h2⟩⟩ := powered_fan_mem hsteady hp.2
    · exact Finset.mem_biUnion.mpr ⟨q, hq, Finset.mem_insert.mpr (Or.inl h)⟩
    · exact Finset.mem_biUnion.mpr ⟨q, hq,
        Finset.mem_insert_of_mem (Finset.mem_erase.mpr ⟨h2, h1⟩)⟩
  refine (Finset.card_le_card hsub).trans (Finset.card_biUnion_le.trans ?_)
  have : ∀ q ∈ s.pulses,
      (insert (s.facedBy q) ((nbrs (s.facedBy q)).erase q)).card ≤ 6 := by
    intro q hq
    refine Finset.card_insert_le _ _ |>.trans ?_
    rw [Finset.card_erase_of_mem (pulse_mem_nbrs hq)]
    have := nbrs_card_le (s.facedBy q)
    have h0 : 0 < (nbrs (s.facedBy q)).card := Finset.card_pos.mpr ⟨q, pulse_mem_nbrs hq⟩
    omega
  calc _ ≤ ∑ _q ∈ s.pulses, 6 := Finset.sum_le_sum this
    _ = 6 * s.pulses.card := by simp [mul_comm]

/-! ### Speed -/

theorem speed_bound_pow2_pw {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (W : Nat)
    (hpp : ∀ o t, (stateAt c o s t).poweredSet.card + (stateAt c o s (t + 1)).poweredSet.card ≤ W) :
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
    (fun i => hpp o i) t
  have hP0 : (stateAt c o s 0).poweredSet.card ≤ W := by
    have := hpp o 0; omega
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

/-- **Fan bound** (rods and redstone blocks absent, solid blocks allowed): with `W` pulses in two
consecutive states, speed ≤ `5 · 6 · PL · W / N`. -/
theorem speed_bound_fan {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (W : Nat)
    (hsteady : ∀ o t q b, (stateAt c o s t).get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hpulse : ∀ o t, (stateAt c o s t).pulses.card + (stateAt c o s (t + 1)).pulses.card ≤ W) :
    AlwaysAtMost c s (5 * 6 * c.pushLimit * W / s.N) := by
  have h := speed_bound_pow2_pw hW hL hN (6 * W) (fun o t => by
    have h1 := card_powered_le_fan (hsteady o t)
    have h2 := card_powered_le_fan (hsteady o (t + 1))
    have := hpulse o t
    nlinarith)
  refine h.mono (_root_.le_of_eq ?_)
  push_cast; ring

/-- **No rods or redstone blocks, any push limit**: speed ≤ `5 · 6 · PL · (N - K) / N`. -/
theorem speed_bound_fan_start {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hrr : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone) :
    AlwaysAtMost c s (5 * 6 * c.pushLimit * ((s.N - (s.cls isPK).card : Nat) : ℚ) / s.N) :=
  speed_bound_fan hW hL hN _ (stateAt_no_rod_redstone hW hL hrr)
    fun _ t => stateAt_pulses_two hW hL t

/-- **PL1 without rods and redstone blocks: below 2 blocks per second** (at most 1.9; split at
piston share `937/1000`). Solid blocks, slime and honey allowed. -/
theorem pl1_norod_bound {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hPL : c.pushLimit = 1)
    (hrr : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone) :
    AlwaysAtMost c s (19 / 10) :=
  obs_bound_split hW hL hN (5 * 6) (by norm_num) (speed_bound_fan_start hW hL hN hrr) (by omega)
    _ 937 1000 (by norm_num) (by rw [hPL]; norm_num) (by rw [hPL]; norm_num)

end FF
