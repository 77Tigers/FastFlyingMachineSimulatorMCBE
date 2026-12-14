/-
Per-direction piston counts over a run.

* `nState_eq_sum_nSD`: the pistons in state `k` split by facing.
* `stateAt_retract_le`: over a run, the pistons facing `d` that are in state 3 after ticks
  `1..T` are at most those facing `d` in state 1 after ticks `0..T-1`, plus a constant: each
  retraction (state 3) follows its own extension, two or more ticks earlier
  (`TickResult2.dirHi`, through the state 2 chain).

Pieces for the observer ledger of `THEORY.md` 1.14 (`pl1_constructor_20261202`).
-/
import Formal.SpeedFwd

namespace FF

open Std

/-- The six facings. -/
def Dir.list : List Dir := [.px, .nx, .py, .ny, .pz, .nz]

theorem Dir.mem_list (d : Dir) : d ∈ Dir.list := by cases d <;> simp [Dir.list]

/-- The pistons in state `k`, split by facing. -/
theorem nState_eq_sum_nSD (s : St) (k : Fin 4) :
    s.nState k = (Dir.list.map fun d => s.nSD k d).sum := by
  classical
  have hU : s.stateCells k = Dir.list.toFinset.biUnion fun d => s.sdCells k d := by
    ext q
    simp only [Finset.mem_biUnion, List.mem_toFinset, St.mem_stateCells, St.mem_sdCells]
    constructor
    · rintro ⟨d, st, an, h⟩; exact ⟨d, Dir.mem_list d, st, an, h⟩
    · rintro ⟨d, -, st, an, h⟩; exact ⟨d, st, an, h⟩
  have hD : (Dir.list.toFinset : Set Dir).PairwiseDisjoint fun d => s.sdCells k d := by
    intro d1 _ d2 _ hne
    rw [Function.onFun, Finset.disjoint_left]
    intro q h1 h2
    obtain ⟨_, _, e1⟩ := St.mem_sdCells.mp h1
    obtain ⟨_, _, e2⟩ := St.mem_sdCells.mp h2
    rw [e1] at e2; cases e2; exact hne rfl
  unfold St.nState
  rw [hU, Finset.card_biUnion hD]
  simp [Dir.list, St.nSD]

/-- Telescoping a chain `b (t+1) + c (t+1) ≤ a t + b t`. -/
theorem chain_sum (a b c : Nat → Nat) (h : ∀ t, b (t + 1) + c (t + 1) ≤ a t + b t) :
    ∀ T, (Finset.range T).sum (fun t => c (t + 1)) + b T ≤
      (Finset.range T).sum a + b 0 := by
  intro T
  induction T with
  | zero => simp
  | succ T ih =>
    rw [Finset.sum_range_succ, Finset.sum_range_succ]
    have := h T
    linarith

/-- Over a run, retractions of pistons facing `d` are at most their extensions plus the
pistons facing `d` in state 2 at the start. -/
theorem stateAt_retract_le {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (d : Dir) (T : Nat) :
    (Finset.range T).sum (fun t => (stateAt c o s (t + 1)).nSD 3 d) ≤
      (Finset.range T).sum (fun t => (stateAt c o s t).nSD 1 d) + s.nSD 2 d := by
  have hR2 := stateAt_tick (o := o) hW hL
  have := chain_sum (fun t => (stateAt c o s t).nSD 1 d) (fun t => (stateAt c o s t).nSD 2 d)
    (fun t => (stateAt c o s t).nSD 3 d) (fun t => (hR2 t).hiD d) T
  have e : stateAt c o s 0 = s := rfl
  rw [e] at this
  linarith

end FF
