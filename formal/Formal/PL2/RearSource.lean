/-
Rear power source (any push limit, real power stage `pistonPowered`, no monotone assumption).

A `+X` piston in the rearmost layer (no block with a smaller X) that is powered has a power
source in the SAME layer: a side neighbour (`±Y`, `±Z`) that is a solid relay, an end rod, a
redstone block or an observer. Its front (`+X`) never powers it, and behind it (`-X`) there is
no block, or only an arm, which powers nothing.

With `Formal/PL2/Needs.lean` (the rearmost layer advances only by pulls of sticky `-X`
pistons) this is the first half of the paper "rear lemma" in
`flyers/WIP/experiments/pl2_flyer_20261207/HANDOFF.md` (22:51): the source is itself a
rear-layer block, so it must be pulled too or only visit the layer.
-/
import Formal.PL2.Needs

namespace FF

open Std

theorem rear_source_side {s : St} {p : Pos} {st an : Bool} {k : Fin 4}
    (hp : s.get p = some (.piston .px st an k false))
    (hmin : ∀ q ∈ s.body, p.x ≤ q.x)
    (hpw : pistonPowered s p = true) :
    ∃ e : Dir, e.dx = 0 ∧ ∃ b, s.get (p.add e) = some b ∧
      (isSolid b = true ∨ b.kind = .rod ∨ b.kind = .redstone ∨ b.kind = .observer) := by
  unfold pistonPowered at hpw
  rw [hp] at hpw
  simp only [List.any_eq_true] at hpw
  obtain ⟨e, -, he⟩ := hpw
  simp only [Bool.and_eq_true, bne_iff_ne, ne_eq, Bool.or_eq_true] at he
  obtain ⟨hne, hsrc⟩ := he
  -- the source cell holds a block with one of the four properties
  have hblk : ∃ b, s.get (p.add e) = some b ∧
      (isSolid b = true ∨ b.kind = .rod ∨ b.kind = .redstone ∨ b.kind = .observer) := by
    rcases hsrc with hh | hm
    · unfold hardPowered at hh
      split at hh
      · rename_i tb htb
        simp only [Bool.and_eq_true] at hh
        exact ⟨tb, htb, Or.inl hh.1⟩
      · cases hh
    · split at hm
      · rename_i nb hnb
        simp only [Bool.and_eq_true, Bool.not_eq_true', Bool.or_eq_true, beq_iff_eq] at hm
        obtain ⟨-, h⟩ := hm
        refine ⟨nb, hnb, ?_⟩
        rcases h with (h | h) | h
        · exact Or.inr (Or.inl h)
        · exact Or.inr (Or.inr (Or.inl h))
        · exact Or.inr (Or.inr (Or.inr h.1.1))
      · cases hm
  obtain ⟨b, hb, hk⟩ := hblk
  refine ⟨e, ?_, b, hb, hk⟩
  cases e with
  | px => exact absurd rfl hne
  | nx =>
    -- a block behind the rear layer: it is an arm (not in the body), and arms power nothing
    exfalso
    have harm : b.kind = .arm := by
      by_contra hna
      have hmem : p.add .nx ∈ s.body := St.mem_body.mpr ⟨b, hb, hna⟩
      have := hmin _ hmem
      simp [Pos.add_x, Dir.dx] at this
    rcases hk with h | h | h | h
    · simp [isSolid, harm] at h
    · rw [harm] at h; cases h
    · rw [harm] at h; cases h
    · rw [harm] at h; cases h
  | py => rfl
  | ny => rfl
  | pz => rfl
  | nz => rfl

/-- Any facing: a powered piston with no block at smaller X takes its power through a face that
is neither its front nor its `-X` face. For a sideways or `-X` piston this face may be `+X`, so
(unlike a `+X` piston) it can be powered from the next layer. -/
theorem rear_source_any {s : St} {p : Pos} {d : Dir} {st an : Bool} {k : Fin 4}
    (hp : s.get p = some (.piston d st an k false))
    (hmin : ∀ q ∈ s.body, p.x ≤ q.x)
    (hpw : pistonPowered s p = true) :
    ∃ e : Dir, e ≠ d ∧ e ≠ .nx ∧ ∃ b, s.get (p.add e) = some b ∧
      (isSolid b = true ∨ b.kind = .rod ∨ b.kind = .redstone ∨ b.kind = .observer) := by
  unfold pistonPowered at hpw
  rw [hp] at hpw
  simp only [List.any_eq_true] at hpw
  obtain ⟨e, -, he⟩ := hpw
  simp only [Bool.and_eq_true, bne_iff_ne, ne_eq, Bool.or_eq_true] at he
  obtain ⟨hne, hsrc⟩ := he
  have hblk : ∃ b, s.get (p.add e) = some b ∧
      (isSolid b = true ∨ b.kind = .rod ∨ b.kind = .redstone ∨ b.kind = .observer) := by
    rcases hsrc with hh | hm
    · unfold hardPowered at hh
      split at hh
      · rename_i tb htb
        simp only [Bool.and_eq_true] at hh
        exact ⟨tb, htb, Or.inl hh.1⟩
      · cases hh
    · split at hm
      · rename_i nb hnb
        simp only [Bool.and_eq_true, Bool.not_eq_true', Bool.or_eq_true, beq_iff_eq] at hm
        obtain ⟨-, h⟩ := hm
        refine ⟨nb, hnb, ?_⟩
        rcases h with (h | h) | h
        · exact Or.inr (Or.inl h)
        · exact Or.inr (Or.inr (Or.inl h))
        · exact Or.inr (Or.inr (Or.inr h.1.1))
      · cases hm
  obtain ⟨b, hb, hk⟩ := hblk
  refine ⟨e, hne, ?_, b, hb, hk⟩
  rintro rfl
  have harm : b.kind = .arm := by
    by_contra hna
    have hmem : p.add .nx ∈ s.body := St.mem_body.mpr ⟨b, hb, hna⟩
    have := hmin _ hmem
    simp [Pos.add_x, Dir.dx] at this
  rcases hk with h | h | h | h
  · simp [isSolid, harm] at h
  · rw [harm] at h; cases h
  · rw [harm] at h; cases h
  · rw [harm] at h; cases h

end FF
