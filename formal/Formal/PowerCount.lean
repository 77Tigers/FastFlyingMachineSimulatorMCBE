/-
Power accounting, stage level.

When no rod or redstone block is present and no block is hard-powered, a piston is powered at
a power stage only by an observer with a pending pulse that faces it from a neighbouring cell.
An observer faces one cell, so the pistons powered at the stage are at most the observers with a
pending pulse (`card_powered_le_pulses`). Pulses come only from finished moves of observers
(`finishMovedBlock`; `turn_new_pulse`: a turn creates a pulse only on a block whose move it
finishes), so these are the first steps of the count "extensions + holds <= observer
moves" for observer-powered machines without solid blocks (see
`flyers/WIP/experiments/pl1_constructor_20261202/README.md`, power accounting).
-/
import Formal.NoPower
import Formal.Lemmas.Turn
import Formal.Lemmas.TickPrelude
import Formal.Lemmas.Static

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


/-! ### Where pulses come from -/

/-- A nonmoving observer with a pending pulse, as a property of a cell's contents. -/
def isPulse : Option Block → Bool
  | some (.observer _ true false) => true
  | _ => false

theorem pulseAt_eq (s : St) (q : Pos) : s.pulseAt q = isPulse (s.get q) := by
  unfold St.pulseAt isPulse; rfl

/-- Moving blocks never creates a pulse: moved observers lose theirs and become moving. -/
theorem mw_pulse {s : St} {S : List Pos} {d : Dir} {q : Pos}
    (h : isPulse (moveWorld s S d q) = true) : isPulse (s.get q) = true := by
  unfold moveWorld at h
  split at h
  · cases hg : s.get (q.add d.opp) with
    | none => rw [hg] at h; simp [isPulse] at h
    | some b =>
      rw [hg] at h
      cases b with
      | observer => simp [Block.startMoving, isPulse] at h
      | plain k m => cases k <;> simp [Block.startMoving, Block.withMoving, isPulse] at h
      | rod => simp [Block.startMoving, Block.withMoving, isPulse] at h
      | piston => simp [Block.startMoving, Block.withMoving, isPulse] at h
  · split at h
    · simp [isPulse] at h
    · exact h

section
variable {c : Config} {cx cx' : Ctx} {pos : Pos}

/-- **Pulses come only from finished moves.** After one piston turn, an observer with a pending
pulse either had it before, or is one of the blocks whose move this turn finished (it was in the
piston's list). -/
theorem turn_new_pulse (hW : Wf cx.st) (h : pistonTurn c cx pos = .ok cx') {q : Pos}
    (hq : cx'.st.pulseAt q = true) : cx.st.pulseAt q = true ∨ q ∈ cx.st.list pos := by
  rw [pulseAt_eq] at hq ⊢
  have hid : cx' = cx → isPulse (cx.st.get q) = true ∨ q ∈ cx.st.list pos :=
    fun e => Or.inl (e ▸ hq)
  have hpist : ∀ d st an k mv, isPulse (some (Block.piston d st an k mv)) = false := by
    intros; rfl
  cases hg : cx.st.get pos with
  | none => apply hid; unfold pistonTurn at h; rw [hg] at h; cases h; rfl
  | some b =>
    cases b with
    | piston d st an k mv =>
      cases mv with
      | true => apply hid; unfold pistonTurn at h; rw [hg] at h; cases h; rfl
      | false =>
        have hk4 := k.isLt
        rcases (show k.val = 0 ∨ k.val = 1 ∨ k.val = 2 ∨ k.val = 3 by omega) with
          hk | hk | hk | hk
        · obtain rfl : k = 0 := Fin.ext hk
          by_cases hfire : (cx.powered.contains pos || an) = true
          · cases hS : discover c cx.st (pos.add d) d (some pos) false with
            | none =>
              rw [extFail_spec hg hfire hS] at h; cases h
              left
              simp only [St.get_set] at hq
              split at hq
              · simp [isPulse] at hq
              · exact hq
            | some S =>
              obtain ⟨cx1, h1, hR, -⟩ := ext_result hW hg hfire hS
              rw [h1] at h; cases h
              left
              rw [hR.get] at hq
              split at hq
              · simp [isPulse] at hq
              · split at hq
                · simp [isPulse] at hq
                · exact mw_pulse hq
          · apply hid
            unfold pistonTurn at h; rw [hg] at h
            simp only [Fin.val_zero] at h
            rw [if_neg hfire] at h; cases h; rfl
        · obtain rfl : k = 1 := Fin.ext hk
          obtain ⟨cx1, h1, h2, -⟩ := finish_spec (c := c) (next := 2) hW hg (Or.inl rfl) rfl
          rw [h1] at h; cases h
          rw [h2] at hq
          split at hq
          · simp [isPulse] at hq
          · split at hq
            · right; assumption
            · left; exact hq
        · obtain rfl : k = 2 := Fin.ext hk
          by_cases hpw : cx.powered.contains pos = true
          · apply hid
            unfold pistonTurn at h; rw [hg] at h
            simp only [show (2 : Fin 4).val = 2 from rfl, hpw, ite_true] at h
            cases h; rfl
          · obtain ⟨cx1, h1, h2, -⟩ := retract_spec (c := c) hW hg (Bool.eq_false_iff.mpr hpw)
            rw [h1] at h; cases h
            left
            rw [h2] at hq
            split at hq
            · simp [isPulse] at hq
            · have := mw_pulse hq
              rw [St.get_remove] at this
              split at this
              · simp [isPulse] at this
              · exact this
        · obtain rfl : k = 3 := Fin.ext hk
          obtain ⟨cx1, h1, h2, -⟩ := finish_spec (c := c) (next := 0) hW hg (Or.inr rfl) rfl
          rw [h1] at h; cases h
          rw [h2] at hq
          split at hq
          · simp [isPulse] at hq
          · split at hq
            · right; assumption
            · left; exact hq
    | _ => apply hid; unfold pistonTurn at h; rw [hg] at h; cases h; rfl

end


theorem mem_pulses {s : St} {q : Pos} : q ∈ s.pulses ↔ s.pulseAt q = true := by
  unfold St.pulses
  rw [Finset.mem_filter]
  constructor
  · exact fun h => h.2
  · intro h
    refine ⟨?_, h⟩
    unfold St.pulseAt at h
    split at h
    · rename_i d hq
      exact St.mem_body.mpr ⟨_, hq, by simp [Block.kind]⟩
    · cases h

/-- **Counting form.** One piston turn creates at most as many new pulses as the piston's list
of unfinished moves is long (at push limit `PL` that list has at most `PL` blocks). -/
theorem turn_new_pulses_card {c : Config} {cx cx' : Ctx} {pos : Pos} (hW : Wf cx.st)
    (h : pistonTurn c cx pos = .ok cx') :
    (cx'.st.pulses \ cx.st.pulses).card ≤ (cx.st.list pos).length := by
  classical
  have hsub : cx'.st.pulses \ cx.st.pulses ⊆ (cx.st.list pos).toFinset := by
    intro q hq
    rw [Finset.mem_sdiff, mem_pulses, mem_pulses] at hq
    rcases turn_new_pulse hW h hq.1 with h1 | h1
    · exact absurd h1 hq.2
    · exact List.mem_toFinset.mpr h1
  exact (Finset.card_le_card hsub).trans (List.toFinset_card_le _)


/-- The power stage consumes every pulse: after it (and angry clearing) no observer has one. -/
theorem tickStart_no_pulse (s : St) (q : Pos) : (tickStart s).pulseAt q = false := by
  rw [pulseAt_eq, tickStart_get]
  cases hg : s.get q with
  | none => rfl
  | some b =>
    cases b with
    | observer d p m => cases p <;> cases m <;> rfl
    | plain k m => cases k <;> rfl
    | rod d m => rfl
    | piston d st an k m =>
      cases m
      · simp only [Option.map, Function.comp, unpulse, calmAt]
        split_ifs <;> rfl
      · rfl


/-! ### A potential: pending pulses plus unfinished moves -/

theorem mem_listCells_of {s : St} {p q : Pos} (h : q ∈ s.list p) : q ∈ s.listCells := by
  unfold St.listCells
  rw [Finset.mem_biUnion]
  refine ⟨p, ?_, List.mem_toFinset.mpr h⟩
  rw [List.mem_toFinset, ExtTreeMap.mem_keys]
  by_contra hn
  have : s.lists[p]? = none := ExtTreeMap.getElem?_eq_none hn
  simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, this] at h

/-- **One turn.** Every pending pulse and every unfinished move after a piston turn was a pending
pulse or an unfinished move before it, or is one of the moves this turn started (the piston's new
list). With `turn_new_pulses_card` this bounds the pulses of a tick by the unfinished moves at its
start plus the moves started during it. -/
theorem turn_potential {c : Config} {cx cx' : Ctx} {pos : Pos} (hW : Wf cx.st)
    (hL : ListsOK c cx.st) (h : pistonTurn c cx pos = .ok cx') :
    cx'.st.pulses ∪ cx'.st.listCells ⊆
      cx.st.pulses ∪ cx.st.listCells ∪ (cx'.st.list pos).toFinset := by
  obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := pos) hW hL
  have hcx : cx1 = cx' := by rw [h1] at h; cases h; rfl
  subst hcx
  intro q hq
  rw [Finset.mem_union] at hq
  rcases hq with hq | hq
  · rcases turn_new_pulse hW h1 (mem_pulses.mp hq) with h2 | h2
    · exact Finset.mem_union_left _ (Finset.mem_union_left _ (mem_pulses.mpr h2))
    · exact Finset.mem_union_left _ (Finset.mem_union_right _ (mem_listCells_of h2))
  · unfold St.listCells at hq
    obtain ⟨p, -, hq⟩ := Finset.mem_biUnion.mp hq
    by_cases hp : p = pos
    · subst hp; exact Finset.mem_union_right _ hq
    · have hl : cx1.st.list p = cx.st.list p := by
        simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hE.lists_ne p hp]
      rw [hl] at hq
      exact Finset.mem_union_left _ (Finset.mem_union_right _ (mem_listCells_of (List.mem_toFinset.mp hq)))


/-- Counting form: one turn raises (pending pulses ∪ unfinished moves) by at most the number of
blocks it moves (its new list; at most the push limit). -/
theorem turn_potential_card {c : Config} {cx cx' : Ctx} {pos : Pos} (hW : Wf cx.st)
    (hL : ListsOK c cx.st) (h : pistonTurn c cx pos = .ok cx') :
    (cx'.st.pulses ∪ cx'.st.listCells).card ≤
      (cx.st.pulses ∪ cx.st.listCells).card + (cx'.st.list pos).length :=
  (Finset.card_le_card (turn_potential hW hL h)).trans
    ((Finset.card_union_le _ _).trans (Nat.add_le_add_left (List.toFinset_card_le _) _))


/-- The potential: pending pulses and unfinished moves. -/
def St.potential (s : St) : Nat := (s.pulses ∪ s.listCells).card

theorem list_length_le {c : Config} {s : St} (hL : ListsOK c s) (p : Pos) :
    (s.list p).length ≤ c.pushLimit := by
  cases h : s.lists[p]? with
  | none => simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, h]
  | some L =>
    have : s.list p = L := by simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, h]
    rw [this]; exact (hL p L h).1

section
variable {c : Config}

/-- Over a run of piston turns the potential rises by at most the push limit per turn. -/
theorem turns_potential : ∀ (ps : List Pos) (cx cx' : Ctx), Wf cx.st → ListsOK c cx.st →
    ps.foldlM (pistonTurn c) cx = .ok cx' →
    cx'.st.potential ≤ cx.st.potential + c.pushLimit * ps.length
  | [], cx, cx', _, _, h => by cases h; simp
  | p :: ps, cx, cx', hW, hL, h => by
    obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := p) hW hL
    rw [List.foldlM_cons, h1] at h
    have h1' := turn_potential_card hW hL h1
    have hl := list_length_le hE.lok p
    have ih := turns_potential ps cx1 cx' hE.wf hE.lok h
    unfold St.potential at *
    simp only [List.length_cons]
    nlinarith

end


section
variable {c : Config}

theorem turns_steps1_any : ∀ (ps : List Pos) (cx cx' : Ctx), Wf cx.st →
    ListsOK c cx.st → ps.foldlM (pistonTurn c) cx = .ok cx' → True ∧ Wf cx'.st ∧ ListsOK c cx'.st
  | [], cx, cx', hW, hL, h => by cases h; exact ⟨trivial, hW, hL⟩
  | p :: ps, cx, cx', hW, hL, h => by
    obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := p) hW hL
    rw [List.foldlM_cons, h1] at h
    exact turns_steps1_any ps cx1 cx' hE.wf hE.lok h

end

section
variable {c : Config}

theorem chunks_potential (o : TickOracle) :
    ∀ (order : List Chunk) (cx cx' : Ctx), Wf cx.st → ListsOK c cx.st →
    order.foldlM (fun cx ch =>
      (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx = .ok cx' →
    ∃ n, cx'.st.potential ≤ cx.st.potential + c.pushLimit * n ∧ Wf cx'.st ∧ ListsOK c cx'.st
  | [], cx, cx', hW, hL, h => by cases h; exact ⟨0, by simp, hW, hL⟩
  | ch :: order, cx, cx', hW, hL, h => by
    rw [List.foldlM_cons] at h
    cases hf : (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx with
    | error e => rw [hf] at h; cases h
    | ok cx1 =>
      rw [hf] at h
      have h1 := turns_potential _ cx cx1 hW hL hf
      obtain ⟨-, hW1, hL1⟩ := turns_steps1_any (c := c) _ cx cx1 hW hL hf
      obtain ⟨n, hn, hW', hL'⟩ := chunks_potential o order cx1 cx' hW1 hL1 h
      exact ⟨(o.pistons cx.st ch (candidates c cx.st ch)).val.length + n, by rw [Nat.mul_add]; omega,
        hW', hL'⟩

end


/-- **One tick.** The pulses after a tick (the pistons the next power stage can power, by
`card_powered_le_pulses`) are at most the unfinished moves at the tick's start plus the push limit
times the number `n` of piston turns in the tick. -/
theorem tick_pulses_le {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (h : tick c o s = .ok s') :
    ∃ n, s'.pulses.card ≤ (tickStart s).listCells.card + c.pushLimit * n := by
  set s0 := tickStart s with hs0
  set pw := (powerStage s).2 with hpw
  have hW0 : Wf s0 := tickStart_wf hW
  have hL0 : ListsOK c s0 := tickStart_lok hW hL
  set order := (o.chunks s0 (occupiedChunks c s0)).val with horder
  cases hfold : order.foldlM (fun cx ch =>
      (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) (⟨s0, pw⟩ : Ctx) with
  | error e =>
    have : tick c o s = .error e := by
      unfold tick
      simp only [bind, Except.bind, pure, Except.pure]
      rw [show clearAngry (powerStage s).1 (powerStage s).2 = s0 from rfl]
      rw [hfold]
    rw [this] at h; cases h
  | ok cx' =>
    have : tick c o s = .ok cx'.st := by
      unfold tick
      simp only [bind, Except.bind, pure, Except.pure]
      rw [show clearAngry (powerStage s).1 (powerStage s).2 = s0 from rfl]
      rw [hfold]
    rw [this] at h; cases h
    obtain ⟨n, hn, -, -⟩ := chunks_potential o order ⟨s0, pw⟩ cx' hW0 hL0 hfold
    have hp0 : s0.pulses = ∅ := by
      ext q; simp only [mem_pulses, Finset.notMem_empty, iff_false]
      rw [hs0, tickStart_no_pulse]; simp
    have hpot0 : s0.potential = s0.listCells.card := by
      unfold St.potential; rw [hp0, Finset.empty_union]
    refine ⟨n, ?_⟩
    have : cx'.st.pulses.card ≤ cx'.st.potential :=
      Finset.card_le_card Finset.subset_union_left
    simp only at hn
    omega

end FF
