/-
Per tick cost at any push limit: the weighted X sum `psiW` plus the observers moved in the tick,
bounded by the push limit times the side/X indicator count.
-/
import Formal.ObsCost

namespace FF

open Std

theorem lcount_add_le_pl {c : Config} {s : St} (hL : ListsOK c s)
    {p : Pos} (hp : p ∈ s.lists.keys.toFinset) :
    s.lcount isNOK p + s.lcount isObsK p ≤ c.pushLimit := by
  classical
  obtain ⟨L, hLp, hl⟩ := St.list_of_key hp
  have hlen := (hL p L hLp).1
  unfold St.lcount
  rw [← Finset.card_union_of_disjoint]
  · calc _ ≤ (s.list p).toFinset.card := by
          apply Finset.card_le_card
          intro q hq
          rcases Finset.mem_union.mp hq with hq | hq <;>
            simpa using (Finset.mem_filter.mp hq).2
      _ ≤ (s.list p).length := List.toFinset_card_le _
      _ ≤ c.pushLimit := by rw [hl]; exact hlen
  · rw [Finset.disjoint_left]
    intro q h1 h2
    obtain ⟨b, hb, hk⟩ := St.mem_cls.mp (Finset.mem_filter.mp h1).1
    obtain ⟨b', hb', hk'⟩ := St.mem_cls.mp (Finset.mem_filter.mp h2).1
    rw [hb] at hb'; cases hb'
    simp [isNOK, isObsK] at hk hk'
    rw [hk'] at hk; simp at hk

theorem key_bound_pl {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s)
    {p : Pos} (hp : p ∈ s.lists.keys.toFinset) :
    s.moveDx p * (2 * (s.lcount isNOK p : Int) + (s.lcount isObsK p : Int)) +
      (s.lcount isObsK p : Int) ≤ (c.pushLimit : Int) * costBd s p := by
  have hn := lcount_add_le_pl hL hp
  have hn' : (s.lcount isNOK p : Int) + (s.lcount isObsK p : Int) ≤ (c.pushLimit : Int) := by
    exact_mod_cast hn
  have h0 : 0 ≤ (s.lcount isNOK p : Int) := Int.natCast_nonneg _
  have h1 : 0 ≤ (s.lcount isObsK p : Int) := Int.natCast_nonneg _
  generalize (s.lcount isNOK p : Int) = n at *
  generalize (s.lcount isObsK p : Int) = ob at *
  have hP : 0 ≤ (c.pushLimit : Int) := Int.natCast_nonneg _
  generalize (c.pushLimit : Int) = P at *
  obtain ⟨L, hLp, -⟩ := St.list_of_key hp
  obtain ⟨d, st, an, k, hget, hk⟩ := hW.list_owner p L hLp
  have e1 := mul_nonneg hP (indI_nonneg (s.sdCells 1 .px) p)
  have e2 := mul_nonneg hP (indI_nonneg (s.sdCells 3 .nx) p)
  have e3 := mul_nonneg hP (indI_nonneg (s.sdCells 1 .py) p)
  have e4 := mul_nonneg hP (indI_nonneg (s.sdCells 3 .py) p)
  have e5 := mul_nonneg hP (indI_nonneg (s.sdCells 1 .ny) p)
  have e6 := mul_nonneg hP (indI_nonneg (s.sdCells 3 .ny) p)
  have e7 := mul_nonneg hP (indI_nonneg (s.sdCells 1 .pz) p)
  have e8 := mul_nonneg hP (indI_nonneg (s.sdCells 3 .pz) p)
  have e9 := mul_nonneg hP (indI_nonneg (s.sdCells 1 .nz) p)
  have e10 := mul_nonneg hP (indI_nonneg (s.sdCells 3 .nz) p)
  have hmem : ∀ k' : Fin 4, ∀ d', k = k' → d = d' → indI (s.sdCells k' d') p = 1 := by
    intro k' d' hk' hd'
    subst hk' hd'
    unfold indI
    rw [if_pos (St.mem_sdCells.mpr ⟨st, an, hget⟩)]
  have hmd : s.moveDx p = if k.val = 1 then d.dx else -d.dx := by
    unfold St.moveDx
    rw [hget]
    simp only
    rcases hk with hk | hk <;> simp [hk]
  unfold costBd
  rcases hk with hk | hk
  · have hk1 : k = 1 := Fin.ext (by simpa using hk)
    rw [hmd, if_pos hk]
    cases d
    · have := hmem 1 .px hk1 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith
    · simp only [Dir.dx]; nlinarith
    · have := hmem 1 .py hk1 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith
    · have := hmem 1 .ny hk1 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith
    · have := hmem 1 .pz hk1 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith
    · have := hmem 1 .nz hk1 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith
  · have hk3 : k = 3 := Fin.ext (by simpa using hk)
    rw [hmd, if_neg (by omega)]
    cases d
    · simp only [Dir.dx]; nlinarith
    · have := hmem 3 .nx hk3 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith
    · have := hmem 3 .py hk3 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith
    · have := hmem 3 .ny hk3 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith
    · have := hmem 3 .pz hk3 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith
    · have := hmem 3 .nz hk3 rfl
      simp only [Dir.dx] at *; rw [this]; nlinarith

theorem tick_cost_pl {c : Config} {o : TickOracle} {s s' : St}
    (hW : Wf s) (hL : ListsOK c s) (h : tick c o s = .ok s') :
    s'.psiW + s'.obsMoves ≤ s.psiW + c.pushLimit * (2 * s'.nSD 1 .px + 2 * s'.nSD 3 .nx +
      ((sideDirs.map fun d => s'.nSD 1 d + s'.nSD 3 d).sum : Nat)) := by
  obtain ⟨s1, h1, hR⟩ := tick_spec hW hL o
  rw [h1] at h; cases h
  have hW' := hR.wf
  have hL' := hR.lok
  have x1 := tick_xsum (P := isNOK) (by simp [isNOK]) hW hL o h1
  have x2 := tick_xsum (P := isObsK) (by simp [isObsK]) hW hL o h1
  have hle : ∑ p ∈ s'.lists.keys.toFinset,
      (s'.moveDx p * (2 * (s'.lcount isNOK p : Int) + (s'.lcount isObsK p : Int)) +
        (s'.lcount isObsK p : Int)) ≤
      ∑ p ∈ s'.lists.keys.toFinset, (c.pushLimit : Int) * costBd s' p :=
    Finset.sum_le_sum fun p hp => key_bound_pl hW' hL' hp
  have hb := sum_costBd_le s' s'.lists.keys.toFinset
  have hb2 := mul_le_mul_of_nonneg_left hb (Int.natCast_nonneg c.pushLimit)
  rw [← Finset.mul_sum] at hle
  have e : ∑ p ∈ s'.lists.keys.toFinset,
      (s'.moveDx p * (2 * (s'.lcount isNOK p : Int) + (s'.lcount isObsK p : Int)) +
        (s'.lcount isObsK p : Int)) =
      2 * ∑ p ∈ s'.lists.keys.toFinset, s'.moveDx p * (s'.lcount isNOK p : Int) +
      ∑ p ∈ s'.lists.keys.toFinset, s'.moveDx p * (s'.lcount isObsK p : Int) +
      (s'.obsMoves : Int) := by
    unfold St.obsMoves
    push_cast
    rw [Finset.mul_sum, ← Finset.sum_add_distrib, ← Finset.sum_add_distrib]
    apply Finset.sum_congr rfl
    intro p _
    ring
  have hpsi : s'.psiW = s.psiW + (2 * ∑ p ∈ s'.lists.keys.toFinset,
      s'.moveDx p * (s'.lcount isNOK p : Int) + ∑ p ∈ s'.lists.keys.toFinset,
      s'.moveDx p * (s'.lcount isObsK p : Int)) := by
    unfold St.psiW
    rw [x1, x2]; ring
  simp only [sideDirs, List.map_cons, List.map_nil, List.sum_cons, List.sum_nil]
  push_cast
  linarith

end FF

