/-
**Reach of a glue-free push** (general model, no monotonicity assumption).

Without glue, a `+X` push by the piston at `pos` moves only blocks of its own row, and every
moved block `r` satisfies `r.x ≤ pos.x + pushLimit`. At push limit 2 a pushed block lands at
`x ≤ pos.x + 3`. This is the push half of the one-emitter port (`THEORY` 2.2 in
`flyers/WIP/experiments/pl2_flyer_20261207`, the PL2 analogue of `turn_bnd`'s `B + 3`).
A `+X` pusher also never pushes a block on one of its non-front sides (`push_misses_side`),
so the rod or redstone block powering it stays put (step 1 of the port).
-/
import Formal.PL2.Rows

namespace FF

open Std

theorem push_reach {c : Config} {s : St} {pos : Pos} {S : List Pos} (hG : NoGlue s)
    (hS : discover c s (pos.add .px) .px (some pos) false = some S) :
    ∀ r ∈ S, r.y = pos.y ∧ r.z = pos.z ∧ r.x ≤ pos.x + c.pushLimit := by
  classical
  intro r hr
  obtain ⟨hy, hz, hlt, hrun⟩ := push_run hG hS r hr
  refine ⟨hy, hz, ?_⟩
  have hsub : (Finset.Ioc pos.x r.x).image (fun x' => (⟨x', pos.y, pos.z⟩ : Pos)) ⊆
      S.toFinset := by
    intro q hq
    obtain ⟨x', hx', rfl⟩ := Finset.mem_image.mp hq
    obtain ⟨h1, h2⟩ := Finset.mem_Ioc.mp hx'
    exact List.mem_toFinset.mpr (hrun x' h1 h2)
  have hinj : Set.InjOn (fun x' => (⟨x', pos.y, pos.z⟩ : Pos)) ↑(Finset.Ioc pos.x r.x) := by
    intro a _ b _ h
    simpa using congrArg Pos.x h
  have hcard := Finset.card_le_card hsub
  rw [Finset.card_image_of_injOn hinj, Int.card_Ioc, List.toFinset_card_of_nodup
    (discover_nodup hS)] at hcard
  have hlen := discover_length_le hS
  omega

/-- At push limit 2 a glue-free `+X` push moves blocks to at most `pos.x + 3`. -/
theorem push_reach_pl2 {c : Config} {s : St} {pos : Pos} {S : List Pos} (hPL : c.pushLimit = 2)
    (hG : NoGlue s) (hS : discover c s (pos.add .px) .px (some pos) false = some S) :
    ∀ r ∈ S, (r.add .px).x ≤ pos.x + 3 := by
  intro r hr
  have := (push_reach hG hS r hr).2.2
  rw [hPL] at this
  simp [Pos.add, Dir.dx]; omega

/-- A `+X` pusher never pushes a block on one of its non-front sides: in particular the rod or
redstone block that powers it (any push limit, no glue). -/
theorem push_misses_side {c : Config} {s : St} {pos : Pos} {S : List Pos} (hG : NoGlue s)
    (hS : discover c s (pos.add .px) .px (some pos) false = some S) {e : Dir} (he : e ≠ .px) :
    pos.add e ∉ S := by
  intro h
  obtain ⟨hy, hz, hx⟩ := push_row hG hS _ h
  cases e <;> simp_all [Pos.add, Dir.dx, Dir.dy, Dir.dz]


/-- Without glue, a push in any direction `d` moves only blocks on the ray `pos + k·d`, `k ≥ 1`. -/
theorem push_ray {c : Config} {s : St} {pos : Pos} {d : Dir} {S : List Pos} (hG : NoGlue s)
    (hS : discover c s (pos.add d) d (some pos) false = some S) :
    ∀ r ∈ S, ∃ k : Int, 1 ≤ k ∧ r.x = pos.x + k * d.dx ∧ r.y = pos.y + k * d.dy ∧
      r.z = pos.z + k * d.dz := by
  refine discover_all (fun r => ∃ k : Int, 1 ≤ k ∧ r.x = pos.x + k * d.dx ∧
      r.y = pos.y + k * d.dy ∧ r.z = pos.z + k * d.dz)
    ⟨1, _root_.le_refl _, by simp [Pos.add], by simp [Pos.add], by simp [Pos.add]⟩ ?_ hS
  intro p q ⟨k, hk, hx, hy, hz⟩ hq
  rcases hq with ⟨-, rfl⟩ | ⟨b, e, nb, hb, hg, -⟩
  · exact ⟨k + 1, by omega, by simp [Pos.add, hx]; ring, by simp [Pos.add, hy]; ring,
      by simp [Pos.add, hz]; ring⟩
  · rw [hG _ _ hb] at hg; cases hg

/-- A pusher in any direction never pushes the block on one of its non-front sides (so never
the rod or redstone block that powers it). -/
theorem push_misses_side' {c : Config} {s : St} {pos : Pos} {d : Dir} {S : List Pos}
    (hG : NoGlue s) (hS : discover c s (pos.add d) d (some pos) false = some S) {e : Dir}
    (he : e ≠ d) : pos.add e ∉ S := by
  intro h
  obtain ⟨k, hk, hx, hy, hz⟩ := push_ray hG hS _ h
  simp only [Pos.add] at hx hy hz
  cases d <;> cases e <;> simp_all [Dir.dx, Dir.dy, Dir.dz] <;> omega

end FF
