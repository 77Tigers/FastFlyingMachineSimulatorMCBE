/-
Power accounting, stage level.

When no rod or redstone block is present and no block is hard-powered, a piston is powered at
a power stage only by an observer with a pending pulse that faces it from a neighbouring cell.
An observer faces one cell, so the pistons powered at the stage are at most the observers with a
pending pulse (`card_powered_le_pulses`). Pulses come only from finished moves of observers
(`finishMovedBlock`), so this is the first step of the count "extensions + holds <= observer
moves" for observer-powered machines without solid blocks (see
`flyers/WIP/experiments/pl1_constructor_20261202/README.md`, power accounting).
-/
import Formal.NoPower

namespace FF

open Std

/-- A nonmoving observer with a pending pulse at `q`. -/
def St.pulseAt (s : St) (q : Pos) : Bool :=
  match s.get q with
  | some (.observer _ true false) => true
  | _ => false

/-- Observers with a pending pulse that are not moving. -/
def St.pulses (s : St) : Finset Pos := s.body.filter fun q => s.pulseAt q = true

/-- Pistons that the power stage of `s` powers. -/
def St.poweredSet (s : St) : Finset Pos := s.body.filter fun p => pistonPowered s p = true

/-- The cell an observer at `q` faces. -/
def St.facedBy (s : St) (q : Pos) : Pos := q.add (s.get q).get!.dir

theorem powered_by_pulse {s : St} (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) {p : Pos} (hp : pistonPowered s p = true) :
    ∃ o ∈ s.pulses, s.facedBy o = p := by
  unfold pistonPowered at hp
  split at hp
  · rename_i d st an k hg
    rw [List.any_eq_true] at hp
    obtain ⟨e, -, he⟩ := hp
    rw [hhard] at he
    cases hnb : s.get (p.add e) with
    | none => rw [hnb] at he; simp at he
    | some nb =>
      rw [hnb] at he
      have hs := hsteady _ _ hnb
      cases nb with
      | observer d' pw m =>
        simp [Block.moving, Block.kind, Block.powered, Block.dir] at he
        obtain ⟨-, hm, hpw, h3⟩ := he
        subst hm; subst hpw
        refine ⟨p.add e, ?_, ?_⟩
        · unfold St.pulses
          rw [Finset.mem_filter]
          refine ⟨St.mem_body.mpr ⟨_, hnb, by simp [Block.kind]⟩, ?_⟩
          simp [St.pulseAt, hnb]
        · unfold St.facedBy
          rw [hnb]
          simpa [Block.dir] using h3
      | rod d' m => exact absurd rfl hs.1
      | plain k m =>
        cases k <;> simp [Block.moving, Block.kind] at he hs
      | piston d' st' an' k' m => simp [Block.moving, Block.kind] at he
  · exact absurd hp (by simp)

/-- **At most one powered piston per pulse.** With no rod or redstone block and no hard-powered
block, the pistons powered at a power stage are at most the observers with a pending pulse. -/
theorem card_powered_le_pulses {s : St}
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) : s.poweredSet.card ≤ s.pulses.card := by
  classical
  have hsub : s.poweredSet ⊆ s.pulses.image s.facedBy := by
    intro p hp
    rw [St.poweredSet, Finset.mem_filter] at hp
    obtain ⟨o, ho, he⟩ := powered_by_pulse hsteady hhard hp.2
    exact Finset.mem_image.mpr ⟨o, ho, he⟩
  exact (Finset.card_le_card hsub).trans Finset.card_image_le

end FF
