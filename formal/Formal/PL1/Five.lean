/-
A push limit 1 flyer has at least five blocks.

`pl1_flyer_needs` asks for a `+X` piston, a sticky `-X` piston, a sideways piston and a power
source; `pl1_needs_opposite` asks for two sideways pistons facing opposite ways. These are five
different blocks, so a machine with fewer than five blocks (arms not counted) has speed 0 under
every update order. Five is the best that movement alone can give: in the PL1 move game (the
move law `turn_step1` with power and timing relaxed) five such blocks do fly
(`flyers/WIP/experiments/pl1_constructor_20261202/movegame/`).
-/
import Formal.PL1.Needs
import Formal.PL1.SideClosure

namespace FF

open Std

theorem tyAt_P {s : St} {q : Pos} (h : s.tyAt q = .P) :
    ∃ st an k mv, s.get q = some (.piston .px st an k mv) := by
  unfold St.tyAt at h
  cases hg : s.get q with
  | none => rw [hg] at h; cases h
  | some b =>
    rw [hg] at h
    cases b with
    | plain k m => cases k <;> simp [Block.sig, Block.kind, Block.sticky, tyOfSig] at h
    | observer d p m => simp [Block.sig, Block.kind, Block.sticky, tyOfSig] at h
    | rod d m => simp [Block.sig, Block.kind, Block.sticky, tyOfSig] at h
    | piston d st an k mv =>
      cases d <;> cases st <;> simp [Block.sig, Block.kind, Block.dir, Block.sticky, tyOfSig] at h
      all_goals exact ⟨_, _, _, _, rfl⟩

theorem tyAt_Q {s : St} {q : Pos} (h : s.tyAt q = .Q) :
    ∃ an k mv, s.get q = some (.piston .nx true an k mv) := by
  unfold St.tyAt at h
  cases hg : s.get q with
  | none => rw [hg] at h; cases h
  | some b =>
    rw [hg] at h
    cases b with
    | plain k m => cases k <;> simp [Block.sig, Block.kind, Block.sticky, tyOfSig] at h
    | observer d p m => simp [Block.sig, Block.kind, Block.sticky, tyOfSig] at h
    | rod d m => simp [Block.sig, Block.kind, Block.sticky, tyOfSig] at h
    | piston d st an k mv =>
      cases d <;> cases st <;> simp [Block.sig, Block.kind, Block.dir, Block.sticky, tyOfSig] at h
      exact ⟨_, _, _, rfl⟩

/-- **A push limit 1 flyer has at least five blocks.** -/
theorem pl1_five_blocks {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (hPL : c.pushLimit = 1) (hN : 0 < s.N) (h5 : s.N < 5) : AlwaysAtMost c s 0 := by
  classical
  by_cases hP : NoTy .P s
  · exact pl1_flyer_needs hW hL hPL hN (Or.inl hP)
  by_cases hQ : NoTy .Q s
  · exact pl1_flyer_needs hW hL hPL hN (Or.inr (Or.inl hQ))
  by_cases hX : XOnly s
  · exact pl1_flyer_needs hW hL hPL hN (Or.inr (Or.inr (Or.inl hX)))
  by_cases hO : NoPow s
  · exact pl1_flyer_needs hW hL hPL hN (Or.inr (Or.inr (Or.inr hO)))
  -- witnesses
  obtain ⟨p, -, hp⟩ : ∃ p ∈ s.body, s.tyAt p = .P := by
    unfold NoTy at hP; push_neg at hP; exact hP
  obtain ⟨q, -, hq⟩ : ∃ q ∈ s.body, s.tyAt q = .Q := by
    unfold NoTy at hQ; push_neg at hQ; exact hQ
  obtain ⟨stp, anp, kp, mvp, hgp⟩ := tyAt_P hp
  obtain ⟨anq, kq, mvq, hgq⟩ := tyAt_Q hq
  obtain ⟨w, bw, hgw, hkw⟩ : ∃ w bw, s.get w = some bw ∧
      (bw.kind = .rod ∨ bw.kind = .redstone ∨ bw.kind = .observer) := by
    unfold NoPow at hO; push_neg at hO
    obtain ⟨w, bw, hgw, hk⟩ := hO
    refine ⟨w, bw, hgw, ?_⟩
    by_cases h1 : bw.kind = .rod
    · exact Or.inl h1
    · by_cases h2 : bw.kind = .redstone
      · exact Or.inr (Or.inl h2)
      · exact Or.inr (Or.inr (hk h1 h2))
  obtain ⟨q1, b1, hg1, hk1, hd1⟩ : ∃ q1 b1, s.get q1 = some b1 ∧ b1.kind = .piston ∧
      ¬ (b1.dir = .px ∨ b1.dir = .nx) := by
    unfold XOnly at hX; push_neg at hX
    obtain ⟨q1, b1, h1, h2, h3⟩ := hX
    exact ⟨q1, b1, h1, h2, by push_neg; exact h3⟩
  have hside : IsSide s q1 := by
    cases b1 with
    | piston d st an k mv =>
      simp only [Block.dir, not_or] at hd1
      exact ⟨d, st, an, k, mv, hg1, hd1.1, hd1.2⟩
    | plain k m => cases k <;> simp [Block.kind] at hk1
    | observer => simp [Block.kind] at hk1
    | rod => simp [Block.kind] at hk1
  by_cases hopp : (HasFacing s .py ∧ HasFacing s .ny) ∨ (HasFacing s .pz ∧ HasFacing s .nz)
  swap
  · push_neg at hopp
    exact pl1_needs_opposite hW hL hPL hside (fun h => hopp.1 h.1 h.2) (fun h => hopp.2 h.1 h.2)
  exfalso
  obtain ⟨a, b, da, db, hda, hdb, hab⟩ : ∃ a b da db, (∃ st an k mv, s.get a = some (.piston da st an k mv)) ∧
      (∃ st an k mv, s.get b = some (.piston db st an k mv)) ∧
      ((da = .py ∧ db = .ny) ∨ (da = .pz ∧ db = .nz)) := by
    rcases hopp with ⟨⟨a, sa, aa, ka, ma, ha⟩, ⟨b, sb, ab, kb, mb, hb⟩⟩ | ⟨⟨a, sa, aa, ka, ma, ha⟩, ⟨b, sb, ab, kb, mb, hb⟩⟩
    · exact ⟨a, b, _, _, ⟨_, _, _, _, ha⟩, ⟨_, _, _, _, hb⟩, Or.inl ⟨rfl, rfl⟩⟩
    · exact ⟨a, b, _, _, ⟨_, _, _, _, ha⟩, ⟨_, _, _, _, hb⟩, Or.inr ⟨rfl, rfl⟩⟩
  obtain ⟨sa, aa, ka, ma, hga⟩ := hda
  obtain ⟨sb, ab, kb, mb, hgb⟩ := hdb
  -- the five cells are distinct: their blocks differ
  have hwp : ¬ bw.kind = .piston := by rcases hkw with h | h | h <;> rw [h] <;> decide
  have ne_of_get {x y : Pos} {bx by' : Block} (hx : s.get x = some bx) (hy : s.get y = some by')
      (hne : bx ≠ by') : x ≠ y := by
    rintro rfl; rw [hx] at hy; exact hne (Option.some.inj hy)
  have hpq : p ≠ q := ne_of_get hgp hgq (by simp)
  have hpw : p ≠ w := ne_of_get hgp hgw (by rintro rfl; exact hwp rfl)
  have hqw : q ≠ w := ne_of_get hgq hgw (by rintro rfl; exact hwp rfl)
  have haw : a ≠ w := ne_of_get hga hgw (by rintro rfl; exact hwp rfl)
  have hbw : b ≠ w := ne_of_get hgb hgw (by rintro rfl; exact hwp rfl)
  have hpa : p ≠ a := ne_of_get hgp hga (by rcases hab with ⟨rfl, -⟩ | ⟨rfl, -⟩ <;> simp)
  have hpb : p ≠ b := ne_of_get hgp hgb (by rcases hab with ⟨-, rfl⟩ | ⟨-, rfl⟩ <;> simp)
  have hqa : q ≠ a := ne_of_get hgq hga (by rcases hab with ⟨rfl, -⟩ | ⟨rfl, -⟩ <;> simp)
  have hqb : q ≠ b := ne_of_get hgq hgb (by rcases hab with ⟨-, rfl⟩ | ⟨-, rfl⟩ <;> simp)
  have hab' : a ≠ b := ne_of_get hga hgb (by rcases hab with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> simp)
  have hmem : ∀ x bx, s.get x = some bx → bx.kind ≠ .arm → x ∈ s.body := fun x bx hx hk =>
    St.mem_body.mpr ⟨bx, hx, by simp [hk]⟩
  have hsub : ({p, q, w, a, b} : Finset Pos) ⊆ s.body := by
    intro x hx
    simp only [Finset.mem_insert, Finset.mem_singleton] at hx
    rcases hx with rfl | rfl | rfl | rfl | rfl
    · exact hmem _ _ hgp (by simp [Block.kind])
    · exact hmem _ _ hgq (by simp [Block.kind])
    · exact hmem _ _ hgw (by rcases hkw with h | h | h <;> rw [h] <;> decide)
    · exact hmem _ _ hga (by simp [Block.kind])
    · exact hmem _ _ hgb (by simp [Block.kind])
  have hcard : ({p, q, w, a, b} : Finset Pos).card = 5 := by
    rw [Finset.card_insert_of_notMem (by simp [hpq, hpw, hpa, hpb]),
      Finset.card_insert_of_notMem (by simp [hqw, hqa, hqb]),
      Finset.card_insert_of_notMem (by simp [haw.symm, hbw.symm]),
      Finset.card_insert_of_notMem (by simp [hab'])]
    rfl
  have := Finset.card_le_card hsub
  unfold St.N at h5
  omega

end FF
