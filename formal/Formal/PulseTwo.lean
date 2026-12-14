/-
One observer pulses at most every other tick.

A pending pulse sits on a non-moving observer. A pulse after a tick is created only by finishing
a move, at a cell that was a moving list cell (so a moving observer) at the start of the tick.
So the observers pulsing in `s` and the cells pulsing in the next state are disjoint sets of
non-piston cells of `s`: `tick_pulses_two`, `stateAt_pulses_two`.
-/
import Formal.PowerTick

namespace FF

open Std

theorem finished_obs {o : Option Block} (h : isPulse (o.map Block.finished) = true) :
    ∃ b, o = some b ∧ b.kind = .observer := by
  cases o with
  | none => simp [isPulse] at h
  | some b =>
    refine ⟨b, rfl, ?_⟩
    cases b with
    | observer => rfl
    | plain k m => cases k <;> simp [Block.finished, Block.withMoving, isPulse] at h
    | rod => simp [Block.finished, Block.withMoving, isPulse] at h
    | piston => simp [Block.finished, Block.withMoving, isPulse] at h

section
variable {c : Config} {cx cx' : Ctx} {pos : Pos}

theorem turn_new_pulse_obs (hW : Wf cx.st) (h : pistonTurn c cx pos = .ok cx') {q : Pos}
    (hq : cx'.st.pulseAt q = true) : cx.st.pulseAt q = true ∨
      (q ∈ cx.st.list pos ∧ ∃ b, cx.st.get q = some b ∧ b.kind = .observer) := by
  rw [pulseAt_eq] at hq ⊢
  have hid : cx' = cx → isPulse (cx.st.get q) = true ∨
      (q ∈ cx.st.list pos ∧ ∃ b, cx.st.get q = some b ∧ b.kind = .observer) :=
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
            rw [ite_eq_right_iff.mpr (fun h => absurd h hfire)] at h; cases h; rfl
        · obtain rfl : k = 1 := Fin.ext hk
          obtain ⟨cx1, h1, h2, -⟩ := finish_spec (c := c) (next := 2) hW hg (Or.inl rfl) rfl
          rw [h1] at h; cases h
          rw [h2] at hq
          split at hq
          · simp [isPulse] at hq
          · split at hq
            · rename_i hmem; right; exact ⟨hmem, finished_obs hq⟩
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
            · rename_i hmem; right; exact ⟨hmem, finished_obs hq⟩
            · left; exact hq
    | _ => apply hid; unfold pistonTurn at h; rw [hg] at h; cases h; rfl

end

section
variable {c : Config} {s0 : St} {pw0 : ExtTreeSet Pos}

/-- Every pending pulse sits on a cell of `s0`'s piston lists that held an observer in `s0`. -/
def PulseInvO (s0 : St) (cx : Ctx) : Prop :=
  ∀ q, cx.st.pulseAt q = true → q ∈ s0.listCells ∧ ∃ b, s0.get q = some b ∧ b.kind = .observer

theorem pulseInvO_step {cx cx' : Ctx} {V : List Pos} {pos : Pos} (hI : TickInv2 c s0 pw0 cx V)
    (hP : PulseInvO s0 cx) (hpos : pos ∉ V) (h : pistonTurn c cx pos = .ok cx') :
    PulseInvO s0 cx' := by
  intro q hq
  rcases turn_new_pulse_obs hI.base.wf h hq with h1 | ⟨h1, b, hb, hk⟩
  · exact hP q h1
  · have e : cx.st.list pos = s0.list pos := by
      simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hI.lists_unv pos hpos]
    rw [e] at h1
    refine ⟨mem_listCells_of h1, b, ?_, hk⟩
    rw [← hI.cells_unv pos hpos q (e ▸ h1)]; exact hb

theorem pulseInvO_fold (ps : List Pos) : ∀ (cx : Ctx) (V : List Pos), TickInv2 c s0 pw0 cx V →
    PulseInvO s0 cx → ps.Nodup → (∀ p ∈ ps, p ∉ V) →
    ∃ cx', ps.foldlM (pistonTurn c) cx = .ok cx' ∧ TickInv2 c s0 pw0 cx' (V ++ ps) ∧
      PulseInvO s0 cx' := by
  induction ps with
  | nil => intro cx V hI hP _ _; exact ⟨cx, rfl, by simpa using hI, hP⟩
  | cons p ps ih =>
    intro cx V hI hP hnd hdis
    obtain ⟨cx1, h1, hI1⟩ := tickInv2_step hI (hdis p (by simp))
    have hP1 := pulseInvO_step hI hP (hdis p (by simp)) h1
    have hnd' := List.nodup_cons.mp hnd
    obtain ⟨cx', h', hI', hP'⟩ := ih cx1 (V ++ [p]) hI1 hP1 hnd'.2 (by
      intro q hq hqV
      rcases List.mem_append.mp hqV with h | h
      · exact hdis q (by simp [hq]) h
      · simp at h; subst h; exact hnd'.1 hq)
    refine ⟨cx', ?_, by simpa using hI', hP'⟩
    simp only [List.foldlM_cons]
    rw [h1]
    exact h'

theorem pulseInvO_chunk (o : TickOracle) {cx : Ctx} {V : List Pos} {D : List Chunk} {ch : Chunk}
    (hI : ChunkInv2 c s0 pw0 cx V D) (hP : PulseInvO s0 cx) (hch : ch ∉ D) :
    ∃ cx', (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx = .ok cx' ∧
      (∃ V', ChunkInv2 c s0 pw0 cx' V' (D ++ [ch])) ∧ PulseInvO s0 cx' := by
  set ps := (o.pistons cx.st ch (candidates c cx.st ch)).val with hps
  have hperm := (o.pistons cx.st ch (candidates c cx.st ch)).property
  have hnd : ps.Nodup := hperm.nodup_iff.mpr candidates_nodup
  have hmem : ∀ p, p ∈ ps ↔ p ∈ candidates c cx.st ch := fun p => hperm.mem_iff
  have hdis : ∀ p ∈ ps, p ∉ V := by
    intro p hp hpV
    have := ((mem_candidates.mp ((hmem p).mp hp)).2)
    exact hch (this ▸ hI.vchunks p hpV)
  obtain ⟨cx', h, hT, hP'⟩ := pulseInvO_fold ps cx V hI.tick hP hnd hdis
  refine ⟨cx', h, ⟨V ++ ps, hT, ?_, ?_⟩, hP'⟩
  · intro p hp
    rcases List.mem_append.mp hp with hp | hp
    · exact List.mem_append.mpr (Or.inl (hI.vchunks p hp))
    · have := ((mem_candidates.mp ((hmem p).mp hp)).2)
      simp [this]
  · intro q hq hf
    rcases List.mem_append.mp hq with hq | hq
    · exact List.mem_append.mpr (Or.inl (hI.done q hq hf))
    · simp at hq
      by_cases hqV : q ∈ V
      · exact List.mem_append.mpr (Or.inl hqV)
      · obtain ⟨d, st, an, k, hfz⟩ := hf
        have hfz' := (hI.tick.base.frozen q hqV d st an k).mpr hfz
        have : q ∈ candidates c cx.st ch :=
          mem_candidates.mpr ⟨⟨_, hfz'.2, rfl, rfl⟩, hq⟩
        exact List.mem_append.mpr (Or.inr ((hmem q).mpr this))

theorem pulseInvO_chunks (o : TickOracle) (order : List Chunk) :
    ∀ (cx : Ctx) (V : List Pos) (D : List Chunk), ChunkInv2 c s0 pw0 cx V D → PulseInvO s0 cx →
      order.Nodup → (∀ ch ∈ order, ch ∉ D) →
      ∃ cx', order.foldlM (fun cx ch =>
          (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx = .ok cx' ∧
        PulseInvO s0 cx' := by
  induction order with
  | nil => intro cx V D _ hP _ _; exact ⟨cx, rfl, hP⟩
  | cons ch order ih =>
    intro cx V D hI hP hnd hdis
    obtain ⟨cx1, h1, ⟨V1, hI1⟩, hP1⟩ := pulseInvO_chunk o hI hP (hdis ch (by simp))
    have hnd' := List.nodup_cons.mp hnd
    obtain ⟨cx', h', hP'⟩ := ih cx1 V1 (D ++ [ch]) hI1 hP1 hnd'.2 (by
      intro c' hc' hcD
      rcases List.mem_append.mp hcD with h | h
      · exact hdis c' (by simp [hc']) h
      · simp at h; subst h; exact hnd'.1 hc')
    refine ⟨cx', ?_, hP'⟩
    simp only [List.foldlM_cons]
    rw [h1]
    exact h'

end
theorem tick_pulses_subO {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (h : tick c o s = .ok s') : ∀ q ∈ s'.pulses, q ∈ (tickStart s).listCells ∧
      ∃ b, (tickStart s).get q = some b ∧ b.kind = .observer := by
  classical
  set s0 := tickStart s with hs0
  set pw := (powerStage s).2 with hpw
  have hW0 : Wf s0 := tickStart_wf hW
  have hL0 : ListsOK c s0 := tickStart_lok hW hL
  have hI0 : ChunkInv2 c s0 pw ⟨s0, pw⟩ [] [] := by
    refine ⟨⟨⟨hW0, hL0, List.nodup_nil, fun _ _ _ _ _ _ => Iff.rfl, fun _ h => by simp at h,
      fun _ h => by simp at h, rfl, by simp, by simp, fun _ h => by simp at h⟩, fun _ _ => rfl,
      fun _ _ _ _ => rfl, ?_, rfl, by simp, _root_.le_refl _, fun _ h => by simp at h,
      fun _ h => by simp at h⟩, fun _ h => by simp at h, fun _ h => by simp at h⟩
    intro q hq
    obtain ⟨d, st, an, k, h⟩ := powerStage_pw_piston hq
    obtain ⟨an', h'⟩ := (ts_get_piston hW).mpr ⟨an, h⟩
    exact ⟨d, st, an', k, h'⟩
  have hP0 : PulseInvO s0 ⟨s0, pw⟩ := by
    intro q hq
    have := tickStart_no_pulse s q
    simp only at hq
    rw [hs0] at hq
    rw [this] at hq; cases hq
  set order := (o.chunks s0 (occupiedChunks c s0)).val with horder
  have hperm := (o.chunks s0 (occupiedChunks c s0)).property
  obtain ⟨cx', hfold, hP⟩ := pulseInvO_chunks o order ⟨s0, pw⟩ [] [] hI0 hP0
    (hperm.nodup_iff.mpr occupiedChunks_nodup) (fun _ _ h => by simp at h)
  have htick : tick c o s = .ok cx'.st := by
    unfold tick
    simp only [bind, Except.bind, pure, Except.pure]
    rw [show clearAngry (powerStage s).1 (powerStage s).2 = s0 from rfl]
    rw [hfold]
  rw [h] at htick; cases htick
  intro q hq
  exact hP q (mem_pulses.mp hq)


/-- The pulses of `s'` after a tick sit on moving list cells of `s` holding observers. -/
theorem tick_pulses_obs {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (h : tick c o s = .ok s') :
    ∀ q ∈ s'.pulses, q ∈ s.listCells ∧ ∃ b, s.get q = some b ∧ b.moving = true ∧
      b.kind = .observer := by
  intro q hq
  obtain ⟨h1, b, hb, hk⟩ := tick_pulses_subO hW hL h q hq
  rw [tickStart_listCells hW] at h1
  rw [tickStart_get] at hb
  cases hg : s.get q with
  | none => rw [hg] at hb; simp at hb
  | some b0 =>
    rw [hg] at hb
    simp only [Option.map_some, Option.some.injEq] at hb
    subst hb
    have hk0 : b0.kind = .observer := by
      have := (tickStart_bits hW q).kind b0
      simp only [Function.comp] at this
      rw [← this]; exact hk
    refine ⟨h1, b0, rfl, ?_, hk0⟩
    obtain ⟨b1, hb1, hm⟩ := mem_listCells_moving hW hL h1
    rw [hg] at hb1; cases hb1; exact hm

/-- Pulses now and pulses after the tick are on disjoint non-piston cells. -/
theorem tick_pulses_two {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (h : tick c o s = .ok s') :
    s.pulses.card + s'.pulses.card ≤ s.N - (s.cls isPK).card := by
  classical
  have hdis : Disjoint s.pulses s'.pulses := by
    rw [Finset.disjoint_left]
    intro q h1 h2
    have hp := mem_pulses.mp h1
    obtain ⟨-, b, hb, hm, -⟩ := tick_pulses_obs hW hL h q h2
    unfold St.pulseAt at hp
    rw [hb] at hp
    cases b with
    | observer d p m => simp [Block.moving] at hm; subst hm; simp at hp
    | _ => simp at hp
  have hsub : s.pulses ∪ s'.pulses ⊆ s.body \ s.cls isPK := by
    intro q hq
    rw [Finset.mem_sdiff]
    rcases Finset.mem_union.mp hq with hq | hq
    · have hp := mem_pulses.mp hq
      unfold St.pulseAt at hp
      cases hg : s.get q with
      | none => rw [hg] at hp; simp at hp
      | some b =>
        rw [hg] at hp
        refine ⟨St.mem_body.mpr ⟨b, hg, ?_⟩, ?_⟩
        · cases b <;> simp [Block.kind] at hp ⊢
        · intro hc
          obtain ⟨b', hb', hk⟩ := St.mem_cls.mp hc
          rw [hg] at hb'; cases hb'
          cases b <;> simp [isPK, Block.kind] at hp hk
    · obtain ⟨-, b, hb, -, hk⟩ := tick_pulses_obs hW hL h q hq
      refine ⟨St.mem_body.mpr ⟨b, hb, by rw [hk]; simp⟩, ?_⟩
      intro hc
      obtain ⟨b', hb', hk'⟩ := St.mem_cls.mp hc
      rw [hb] at hb'; cases hb'
      rw [hk] at hk'; simp [isPK] at hk'
  have := Finset.card_le_card hsub
  rw [Finset.card_union_of_disjoint hdis, Finset.card_sdiff_of_subset] at this
  · exact this
  · intro q hq
    obtain ⟨b, hb, hk⟩ := St.mem_cls.mp hq
    exact St.mem_body.mpr ⟨b, hb, by intro h; rw [h] at hk; simp [isPK] at hk⟩

theorem stateAt_pulses_two {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (t : Nat) :
    (stateAt c o s t).pulses.card + (stateAt c o s (t + 1)).pulses.card ≤
      s.N - (s.cls isPK).card := by
  have hspec := stateAt_spec (o := o) hW hL
  have hR2 := stateAt_tick (o := o) hW hL
  have hNc : ∀ i, (stateAt c o s i).N = s.N := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(hspec i).2.2.2.count, ih]
  have hKc : ∀ i, ((stateAt c o s i).cls isPK).card = (s.cls isPK).card := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(hR2 i).kc, ih]
  have := tick_pulses_two (hspec t).2.1 (hspec t).2.2.1 (tick_stateAt hW hL t)
  rw [hNc t, hKc t] at this
  exact this

end FF
