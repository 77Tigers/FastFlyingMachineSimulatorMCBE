/-
Per tick cost at push limit 1: the weighted X sum `psiW` plus the observers moved in the tick.
-/
import Formal.XLedger
import Formal.DirChain
import Formal.PulseTwo

namespace FF

open Std

def isObsK (k : Kind) : Bool := k == .observer
def isNOK (k : Kind) : Bool := k != .observer && k != .arm
/-- The weighted X sum: non-observers count twice. -/
def St.psiW (s : St) : Int := 2 * s.xsum isNOK + s.xsum isObsK
/-- Observers in the lists of `s` (moved in the tick that made `s`). -/
def St.obsMoves (s : St) : Nat := ∑ p ∈ s.lists.keys.toFinset, s.lcount isObsK p
def sideDirs : List Dir := [.py, .ny, .pz, .nz]

theorem pulses_le_obsMoves {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (h : tick c o s = .ok s') : s'.pulses.card ≤ s.obsMoves := by
  classical
  have hsub : s'.pulses ⊆ s.lists.keys.toFinset.biUnion
      (fun p => (s.cls isObsK).filter (· ∈ s.list p)) := by
    intro q hq
    obtain ⟨h1, b, hb, -, hk⟩ := tick_pulses_obs hW hL h q hq
    unfold St.listCells at h1
    rw [Finset.mem_biUnion] at h1 ⊢
    obtain ⟨p, hp, hq'⟩ := h1
    refine ⟨p, hp, Finset.mem_filter.mpr ⟨St.mem_cls.mpr ⟨b, hb, by simp [hk, isObsK]⟩, ?_⟩⟩
    simpa using hq'
  exact (Finset.card_le_card hsub).trans (Finset.card_biUnion_le)

open Classical in
/-- Indicator of membership in a finset, as an integer. -/
noncomputable def indI (A : Finset Pos) (p : Pos) : Int := if p ∈ A then 1 else 0

theorem indI_nonneg (A : Finset Pos) (p : Pos) : 0 ≤ indI A p := by
  unfold indI; split_ifs <;> simp

theorem sum_indI_le (K A : Finset Pos) : ∑ p ∈ K, indI A p ≤ (A.card : Int) := by
  classical
  unfold indI
  rw [Finset.sum_boole]
  have : K.filter (· ∈ A) ⊆ A := fun q hq => (Finset.mem_filter.mp hq).2
  exact_mod_cast Finset.card_le_card this

theorem lcount_add_le {c : Config} {s : St} (hPL : c.pushLimit = 1) (hL : ListsOK c s)
    {p : Pos} (hp : p ∈ s.lists.keys.toFinset) :
    s.lcount isNOK p + s.lcount isObsK p ≤ 1 := by
  classical
  obtain ⟨L, hLp, hl⟩ := St.list_of_key hp
  have hlen := (hL p L hLp).1
  rw [hPL] at hlen
  unfold St.lcount
  rw [← Finset.card_union_of_disjoint]
  · calc _ ≤ (s.list p).toFinset.card := by
          apply Finset.card_le_card
          intro q hq
          rcases Finset.mem_union.mp hq with hq | hq <;>
            simpa using (Finset.mem_filter.mp hq).2
      _ ≤ (s.list p).length := List.toFinset_card_le _
      _ ≤ 1 := by rw [hl]; exact hlen
  · rw [Finset.disjoint_left]
    intro q h1 h2
    obtain ⟨b, hb, hk⟩ := St.mem_cls.mp (Finset.mem_filter.mp h1).1
    obtain ⟨b', hb', hk'⟩ := St.mem_cls.mp (Finset.mem_filter.mp h2).1
    rw [hb] at hb'; cases hb'
    simp [isNOK, isObsK] at hk hk'
    rw [hk'] at hk; simp at hk

/-- The per key bound, as a sum of indicators. -/
noncomputable def costBd (s : St) (p : Pos) : Int :=
  2 * indI (s.sdCells 1 .px) p + 2 * indI (s.sdCells 3 .nx) p +
    (indI (s.sdCells 1 .py) p + indI (s.sdCells 3 .py) p) +
    (indI (s.sdCells 1 .ny) p + indI (s.sdCells 3 .ny) p) +
    (indI (s.sdCells 1 .pz) p + indI (s.sdCells 3 .pz) p) +
    (indI (s.sdCells 1 .nz) p + indI (s.sdCells 3 .nz) p)

theorem key_bound {c : Config} {s : St} (hPL : c.pushLimit = 1) (hW : Wf s) (hL : ListsOK c s)
    {p : Pos} (hp : p ∈ s.lists.keys.toFinset) :
    s.moveDx p * (2 * (s.lcount isNOK p : Int) + (s.lcount isObsK p : Int)) +
      (s.lcount isObsK p : Int) ≤ costBd s p := by
  have hn := lcount_add_le hPL hL hp
  have hn' : (s.lcount isNOK p : Int) + (s.lcount isObsK p : Int) ≤ 1 := by exact_mod_cast hn
  have h0 : 0 ≤ (s.lcount isNOK p : Int) := Int.natCast_nonneg _
  have h1 : 0 ≤ (s.lcount isObsK p : Int) := Int.natCast_nonneg _
  generalize (s.lcount isNOK p : Int) = n at *
  generalize (s.lcount isObsK p : Int) = ob at *
  obtain ⟨L, hLp, -⟩ := St.list_of_key hp
  obtain ⟨d, st, an, k, hget, hk⟩ := hW.list_owner p L hLp
  have e1 := indI_nonneg (s.sdCells 1 .px) p
  have e2 := indI_nonneg (s.sdCells 3 .nx) p
  have e3 := indI_nonneg (s.sdCells 1 .py) p
  have e4 := indI_nonneg (s.sdCells 3 .py) p
  have e5 := indI_nonneg (s.sdCells 1 .ny) p
  have e6 := indI_nonneg (s.sdCells 3 .ny) p
  have e7 := indI_nonneg (s.sdCells 1 .pz) p
  have e8 := indI_nonneg (s.sdCells 3 .pz) p
  have e9 := indI_nonneg (s.sdCells 1 .nz) p
  have e10 := indI_nonneg (s.sdCells 3 .nz) p
  have e11 := indI_nonneg (s.sdCells 1 .nx) p
  have e12 := indI_nonneg (s.sdCells 3 .px) p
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
      simp only [Dir.dx] at *; nlinarith
    · simp only [Dir.dx]; nlinarith
    · have := hmem 1 .py hk1 rfl
      simp only [Dir.dx] at *; nlinarith
    · have := hmem 1 .ny hk1 rfl
      simp only [Dir.dx] at *; nlinarith
    · have := hmem 1 .pz hk1 rfl
      simp only [Dir.dx] at *; nlinarith
    · have := hmem 1 .nz hk1 rfl
      simp only [Dir.dx] at *; nlinarith
  · have hk3 : k = 3 := Fin.ext (by simpa using hk)
    rw [hmd, if_neg (by omega)]
    cases d
    · simp only [Dir.dx]; nlinarith
    · have := hmem 3 .nx hk3 rfl
      simp only [Dir.dx] at *; nlinarith
    · have := hmem 3 .py hk3 rfl
      simp only [Dir.dx] at *; nlinarith
    · have := hmem 3 .ny hk3 rfl
      simp only [Dir.dx] at *; nlinarith
    · have := hmem 3 .pz hk3 rfl
      simp only [Dir.dx] at *; nlinarith
    · have := hmem 3 .nz hk3 rfl
      simp only [Dir.dx] at *; nlinarith

theorem sum_costBd_le (s : St) (K : Finset Pos) :
    ∑ p ∈ K, costBd s p ≤ 2 * (s.nSD 1 .px : Int) + 2 * (s.nSD 3 .nx : Int) +
      ((s.nSD 1 .py : Int) + s.nSD 3 .py) + ((s.nSD 1 .ny : Int) + s.nSD 3 .ny) +
      ((s.nSD 1 .pz : Int) + s.nSD 3 .pz) + ((s.nSD 1 .nz : Int) + s.nSD 3 .nz) := by
  unfold costBd
  simp only [Finset.sum_add_distrib, ← Finset.mul_sum]
  have a1 := sum_indI_le K (s.sdCells 1 .px)
  have a2 := sum_indI_le K (s.sdCells 3 .nx)
  have a3 := sum_indI_le K (s.sdCells 1 .py)
  have a4 := sum_indI_le K (s.sdCells 3 .py)
  have a5 := sum_indI_le K (s.sdCells 1 .ny)
  have a6 := sum_indI_le K (s.sdCells 3 .ny)
  have a7 := sum_indI_le K (s.sdCells 1 .pz)
  have a8 := sum_indI_le K (s.sdCells 3 .pz)
  have a9 := sum_indI_le K (s.sdCells 1 .nz)
  have a10 := sum_indI_le K (s.sdCells 3 .nz)
  unfold St.nSD
  linarith

theorem tick_cost {c : Config} {o : TickOracle} {s s' : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (h : tick c o s = .ok s') :
    s'.psiW + s'.obsMoves ≤ s.psiW + 2 * s'.nSD 1 .px + 2 * s'.nSD 3 .nx +
      ((sideDirs.map fun d => s'.nSD 1 d + s'.nSD 3 d).sum : Nat) := by
  obtain ⟨s1, h1, hR⟩ := tick_spec hW hL o
  rw [h1] at h; cases h
  have hW' := hR.wf
  have hL' := hR.lok
  have x1 := tick_xsum (P := isNOK) (by simp [isNOK]) hW hL o h1
  have x2 := tick_xsum (P := isObsK) (by simp [isObsK]) hW hL o h1
  have hle : ∑ p ∈ s'.lists.keys.toFinset,
      (s'.moveDx p * (2 * (s'.lcount isNOK p : Int) + (s'.lcount isObsK p : Int)) +
        (s'.lcount isObsK p : Int)) ≤ ∑ p ∈ s'.lists.keys.toFinset, costBd s' p :=
    Finset.sum_le_sum fun p hp => key_bound hPL hW' hL' hp
  have hb := sum_costBd_le s' s'.lists.keys.toFinset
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
