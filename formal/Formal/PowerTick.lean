/-
Power accounting over ticks and runs: every extension needs power (or an angry token).

`TickResult2.restPw` (`Lemmas/RestTick.lean`): after one tick, the pistons in state 1 (exactly
the pistons that started an extension in that tick) plus the angry tokens left are at most the
pistons that tick's power stage powers plus the angry tokens before. Here:

* `tick_ext_le_powered`: the same with `St.poweredSet`;
* `tick_ext_le_pulses`: with no rod, no redstone block and no hard-powered block, at most one
  extension per observer pulse (`card_powered_le_pulses`);
* `run_ext_le_powered`, `run_ext_le_pulses`: summed over a run, the extensions started in the
  first `n` ticks are at most the powered pistons (pulses) at those ticks plus the angry tokens
  at the start. So a machine powered only by observers makes at most one extension per pulse,
  up to a constant;
* `tick_pulses_sub`: every pending pulse after a tick sits on a cell that held a moving block
  (in some piston's list) at the tick's start, i.e. a move started in the tick before;
* `run_ext_le_moves`: so, powered only by observers, the extensions started in ticks
  `2 .. n+1` are at most the blocks moving at the starts of ticks `0 .. n-1`, plus a constant:
  every extension is paid for by a move two ticks earlier (the pulse tree of
  `flyers/WIP/experiments/pl1_constructor_20261202/THEORY.md` 1.3).
-/
import Formal.SpeedRest
import Formal.PowerCount

namespace FF

open Std

/-- The cells the power stage powers lie in `poweredSet`. -/
theorem cellsWith_pw_sub_powered (s : St) :
    (s.cellsWith fun q _ => (powerStage s).2.contains q) ⊆ s.poweredSet := by
  intro q hq
  obtain ⟨b, hb, hk⟩ := St.mem_cellsWith.mp hq
  have hp := powerStage_pw_powered hk
  obtain ⟨d, st, an, k, hg⟩ := powerStage_pw_piston hk
  unfold St.poweredSet
  rw [Finset.mem_filter]
  exact ⟨St.mem_body.mpr ⟨_, hg, by simp [Block.kind]⟩, hp⟩

/-- **One tick: extensions need power.** The pistons that start an extension in a tick (those
in state 1 afterwards), plus the angry tokens left, are at most the powered pistons plus the
angry tokens before. -/
theorem tick_ext_le_powered {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s)
    (hL : ListsOK c s) (h : tick c o s = .ok s') :
    s'.nState 1 + s'.tokens ≤ s.poweredSet.card + s.tokens := by
  obtain ⟨s'', h', hR⟩ := tick_spec2 hW hL o
  rw [h] at h'; cases h'
  have := Finset.card_le_card (cellsWith_pw_sub_powered s)
  have := hR.restPw
  omega

/-- **One tick, observers only: at most one extension per pulse** (plus angry tokens). -/
theorem tick_ext_le_pulses {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s)
    (hL : ListsOK c s) (h : tick c o s = .ok s')
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) :
    s'.nState 1 + s'.tokens ≤ s.pulses.card + s.tokens := by
  have := tick_ext_le_powered hW hL h
  have := card_powered_le_pulses hsteady hhard
  omega

/-- **A run: extensions need power.** Over the first `n` ticks, the extensions started are at
most the powered pistons at those ticks plus the angry tokens at the start. -/
theorem run_ext_le_powered {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (n : Nat) :
    (∑ t ∈ Finset.range n, (stateAt c o s (t + 1)).nState 1) + (stateAt c o s n).tokens ≤
      (∑ t ∈ Finset.range n, (stateAt c o s t).poweredSet.card) + s.tokens := by
  induction n with
  | zero => simp [stateAt]
  | succ n ih =>
    rw [Finset.sum_range_succ, Finset.sum_range_succ]
    have hR := stateAt_tick (o := o) hW hL n
    have h1 := hR.restPw
    have h2 := Finset.card_le_card (cellsWith_pw_sub_powered (stateAt c o s n))
    omega

/-- **A run, observers only: at most one extension per pulse**, up to the angry tokens at the
start. The hypotheses ask for no rod, no redstone block and no hard-powered block at every
tick. -/
theorem run_ext_le_pulses {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (n : Nat)
    (hsteady : ∀ t < n, ∀ q b, (stateAt c o s t).get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t < n, ∀ p, hardPowered (stateAt c o s t) p = false) :
    (∑ t ∈ Finset.range n, (stateAt c o s (t + 1)).nState 1) ≤
      (∑ t ∈ Finset.range n, (stateAt c o s t).pulses.card) + s.tokens := by
  have h := run_ext_le_powered (o := o) hW hL n
  have hle : (∑ t ∈ Finset.range n, (stateAt c o s t).poweredSet.card) ≤
      ∑ t ∈ Finset.range n, (stateAt c o s t).pulses.card := by
    apply Finset.sum_le_sum
    intro t ht
    exact card_powered_le_pulses (hsteady t (Finset.mem_range.mp ht))
      (hhard t (Finset.mem_range.mp ht))
  omega

/-! ### Pulses after a tick come from moves that were unfinished at its start -/

section
variable {c : Config} {s0 : St} {pw0 : ExtTreeSet Pos}

/-- Every pending pulse sits on a cell of `s0`'s piston lists. -/
def PulseInv (s0 : St) (cx : Ctx) : Prop := ∀ q, cx.st.pulseAt q = true → q ∈ s0.listCells

theorem pulseInv_step {cx cx' : Ctx} {V : List Pos} {pos : Pos} (hI : TickInv2 c s0 pw0 cx V)
    (hP : PulseInv s0 cx) (hpos : pos ∉ V) (h : pistonTurn c cx pos = .ok cx') :
    PulseInv s0 cx' := by
  intro q hq
  rcases turn_new_pulse hI.base.wf h hq with h1 | h1
  · exact hP q h1
  · have e : cx.st.list pos = s0.list pos := by
      simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hI.lists_unv pos hpos]
    rw [e] at h1
    exact mem_listCells_of h1

theorem pulseInv_fold (ps : List Pos) : ∀ (cx : Ctx) (V : List Pos), TickInv2 c s0 pw0 cx V →
    PulseInv s0 cx → ps.Nodup → (∀ p ∈ ps, p ∉ V) →
    ∃ cx', ps.foldlM (pistonTurn c) cx = .ok cx' ∧ TickInv2 c s0 pw0 cx' (V ++ ps) ∧
      PulseInv s0 cx' := by
  induction ps with
  | nil => intro cx V hI hP _ _; exact ⟨cx, rfl, by simpa using hI, hP⟩
  | cons p ps ih =>
    intro cx V hI hP hnd hdis
    obtain ⟨cx1, h1, hI1⟩ := tickInv2_step hI (hdis p (by simp))
    have hP1 := pulseInv_step hI hP (hdis p (by simp)) h1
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

theorem pulseInv_chunk (o : TickOracle) {cx : Ctx} {V : List Pos} {D : List Chunk} {ch : Chunk}
    (hI : ChunkInv2 c s0 pw0 cx V D) (hP : PulseInv s0 cx) (hch : ch ∉ D) :
    ∃ cx', (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx = .ok cx' ∧
      (∃ V', ChunkInv2 c s0 pw0 cx' V' (D ++ [ch])) ∧ PulseInv s0 cx' := by
  set ps := (o.pistons cx.st ch (candidates c cx.st ch)).val with hps
  have hperm := (o.pistons cx.st ch (candidates c cx.st ch)).property
  have hnd : ps.Nodup := hperm.nodup_iff.mpr candidates_nodup
  have hmem : ∀ p, p ∈ ps ↔ p ∈ candidates c cx.st ch := fun p => hperm.mem_iff
  have hdis : ∀ p ∈ ps, p ∉ V := by
    intro p hp hpV
    have := ((mem_candidates.mp ((hmem p).mp hp)).2)
    exact hch (this ▸ hI.vchunks p hpV)
  obtain ⟨cx', h, hT, hP'⟩ := pulseInv_fold ps cx V hI.tick hP hnd hdis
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

theorem pulseInv_chunks (o : TickOracle) (order : List Chunk) :
    ∀ (cx : Ctx) (V : List Pos) (D : List Chunk), ChunkInv2 c s0 pw0 cx V D → PulseInv s0 cx →
      order.Nodup → (∀ ch ∈ order, ch ∉ D) →
      ∃ cx', order.foldlM (fun cx ch =>
          (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx = .ok cx' ∧
        PulseInv s0 cx' := by
  induction order with
  | nil => intro cx V D _ hP _ _; exact ⟨cx, rfl, hP⟩
  | cons ch order ih =>
    intro cx V D hI hP hnd hdis
    obtain ⟨cx1, h1, ⟨V1, hI1⟩, hP1⟩ := pulseInv_chunk o hI hP (hdis ch (by simp))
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

/-- **Pulses after a tick come from moves unfinished at its start.** Every observer with a
pending pulse after a tick was a moving block in some piston's list at the tick start (after
the power stage, which consumes the old pulses). -/
theorem tick_pulses_sub {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (h : tick c o s = .ok s') : s'.pulses ⊆ (tickStart s).listCells := by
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
  have hP0 : PulseInv s0 ⟨s0, pw⟩ := by
    intro q hq
    have := tickStart_no_pulse s q
    simp only at hq
    rw [hs0] at hq
    rw [this] at hq; cases hq
  set order := (o.chunks s0 (occupiedChunks c s0)).val with horder
  have hperm := (o.chunks s0 (occupiedChunks c s0)).property
  obtain ⟨cx', hfold, hP⟩ := pulseInv_chunks o order ⟨s0, pw⟩ [] [] hI0 hP0
    (hperm.nodup_iff.mpr occupiedChunks_nodup) (fun _ _ h => by simp at h)
  have htick : tick c o s = .ok cx'.st := by
    unfold tick
    simp only [bind, Except.bind, pure, Except.pure]
    rw [show clearAngry (powerStage s).1 (powerStage s).2 = s0 from rfl]
    rw [hfold]
  rw [h] at htick; cases htick
  intro q hq
  exact hP q (mem_pulses.mp hq)

theorem tickStart_listCells {s : St} (hW : Wf s) : (tickStart s).listCells = s.listCells := by
  have e : (tickStart s).lists = s.lists := ExtTreeMap.ext_getElem? (fun q => tickStart_lists hW q)
  unfold St.listCells St.list
  rw [e]

theorem tick_stateAt {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s) (t : Nat) :
    tick c (o t) (stateAt c o s t) = .ok (stateAt c o s (t + 1)) := by
  have h1 := (stateAt_spec (o := o) hW hL (t + 1)).1
  have h0 := (stateAt_spec (o := o) hW hL t).1
  simp only [run, h0, bind, Except.bind] at h1
  exact h1

/-- **Extensions need earlier moves.** In a run powered only by observers (no rod, no redstone
block, no hard-powered block), the extensions started in ticks `2 .. n+1` are at most the blocks
that were moving at the starts of ticks `0 .. n-1` (each a move started one tick earlier), plus
the angry tokens after the first tick. So every extension is paid for by a move two ticks
before it. -/
theorem run_ext_le_moves {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (n : Nat)
    (hsteady : ∀ t < n, ∀ q b, (stateAt c o s (t + 1)).get q = some b →
      b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t < n, ∀ p, hardPowered (stateAt c o s (t + 1)) p = false) :
    (∑ t ∈ Finset.range n, (stateAt c o s (t + 2)).nState 1) + (stateAt c o s (n + 1)).tokens ≤
      (∑ t ∈ Finset.range n, (stateAt c o s t).listCells.card) + (stateAt c o s 1).tokens := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [Finset.sum_range_succ, Finset.sum_range_succ]
    have ih' := ih (fun t ht => hsteady t (by omega)) (fun t ht => hhard t (by omega))
    obtain ⟨-, hW1, hL1, -⟩ := stateAt_spec (o := o) hW hL (n + 1)
    obtain ⟨-, hW0, hL0, -⟩ := stateAt_spec (o := o) hW hL n
    have hE := tick_ext_le_pulses hW1 hL1 (tick_stateAt hW hL (n + 1))
      (hsteady n (by omega)) (hhard n (by omega))
    have hP := Finset.card_le_card (tick_pulses_sub hW0 hL0 (tick_stateAt hW hL n))
    rw [tickStart_listCells hW0] at hP
    have e2 : n + 1 + 1 = n + 2 := rfl
    simp only [e2] at hE ⊢
    omega

end FF
