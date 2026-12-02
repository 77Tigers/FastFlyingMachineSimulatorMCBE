/-
**An oracle that runs the powered piston last** (`THEORY.md` 1.15, "the loophole", in
`flyers/WIP/experiments/pl1_constructor_20261202`).

A piston that is powered, fails to extend and is then moved in the same tick keeps its anger
while it moves and can later extend from that token alone, at a new place. When at most one
piston is powered per tick, the oracle that runs that piston last (its chunk last, it last in
its chunk) prevents this: nothing moves it after its turn.

* `moveLast`, `lastOracle q`: the chunk of `q` last, `q` last in it.
* `tokState`, `tokOracle`, `stateAt_tokOracle`: the run that picks `q` from the power stage of
  the current state at every tick.
* `foldM_turns_inv`, `tick_inv_any`, `lastOracle_tick`: what is known after a tick in terms of
  the turns of the other pistons and one final turn of `q`.
-/
import Formal.PL1.OneObserver

namespace FF

open Std

/-! ### The oracle -/

/-- Moves the elements satisfying `p` to the end, keeping the order otherwise. -/
def moveLast {α : Type} (p : α → Bool) (l : List α) : List α :=
  l.filter (fun x => !p x) ++ l.filter p

theorem moveLast_perm {α : Type} (p : α → Bool) (l : List α) : (moveLast p l).Perm l := by
  unfold moveLast
  exact List.perm_append_comm.trans (List.filter_append_perm p l)

/-- The chunk of `q` last, and `q` last in its chunk (any order when `q = none`). -/
def lastOracle (c : Config) (q : Option Pos) : TickOracle where
  chunks := fun _ l => ⟨moveLast (fun ch => q.map c.chunkOf == some ch) l, moveLast_perm _ _⟩
  pistons := fun _ _ l => ⟨moveLast (fun p => q == some p) l, moveLast_perm _ _⟩

/-- The run with the oracle `lastOracle c (pick st)` at every tick. -/
def tokState (c : Config) (pick : St → Option Pos) (s : St) : Nat → St
  | 0 => s
  | t + 1 =>
    match tick c (lastOracle c (pick (tokState c pick s t))) (tokState c pick s t) with
    | .ok s' => s'
    | .error _ => tokState c pick s t

def tokOracle (c : Config) (pick : St → Option Pos) (s : St) : Oracle :=
  fun t => lastOracle c (pick (tokState c pick s t))

theorem stateAt_tokOracle (c : Config) (pick : St → Option Pos) (s : St) :
    ∀ t, stateAt c (tokOracle c pick s) s t = tokState c pick s t := by
  intro t
  induction t with
  | zero => rfl
  | succ t ih =>
    show (match tick c (tokOracle c pick s t) (stateAt c (tokOracle c pick s) s t) with
      | .ok s' => s' | .error _ => stateAt c (tokOracle c pick s) s t) = _
    rw [ih]
    rfl

/-! ### Folds of turns -/

/-- An invariant kept by the turns of every piston other than `q` survives a fold over a list
without `q`. -/
theorem foldM_turns_inv (c : Config) (Inv : Ctx → Prop) (q : Pos)
    (hstep : ∀ cx cx' p, Inv cx → p ≠ q → pistonTurn c cx p = .ok cx' → Inv cx') :
    ∀ (ps : List Pos) (cx cx' : Ctx), q ∉ ps → Inv cx →
      ps.foldlM (pistonTurn c) cx = .ok cx' → Inv cx' := by
  intro ps
  induction ps with
  | nil =>
    intro cx cx' _ hI h
    simp only [List.foldlM, pure, Except.pure] at h
    cases h; exact hI
  | cons p ps ih =>
    intro cx cx' hq hI h
    rw [List.foldlM_cons] at h
    have hpq : p ≠ q := fun e => hq (e ▸ List.mem_cons_self)
    have hq' : q ∉ ps := fun h' => hq (List.mem_cons_of_mem _ h')
    cases h1 : pistonTurn c cx p with
    | error e => rw [h1] at h; cases h
    | ok cx1 =>
      rw [h1] at h
      exact ih cx1 cx' hq' (hstep cx cx1 p hI hpq h1) h

theorem filter_eq_nil_or_single {α : Type} (p : α → Bool) (a : α) (hp : ∀ x, p x = true ↔ x = a) :
    ∀ (l : List α), l.Nodup → l.filter p = [] ∨ l.filter p = [a] := by
  intro l hl
  induction l with
  | nil => left; rfl
  | cons x l ih =>
    have hxl := (List.nodup_cons.mp hl).1
    have ih := ih (List.nodup_cons.mp hl).2
    by_cases hx : x = a
    · subst hx
      right
      have h1 : l.filter p = [] := by
        rw [List.filter_eq_nil_iff]
        intro y hy hyx
        exact hxl ((hp y).mp hyx ▸ hy)
      have h2 : p x = true := (hp x).mpr rfl
      simp [List.filter_cons, h1, h2]
    · have h2 : p x = false := by
        cases h : p x
        · rfl
        · exact absurd ((hp x).mp h) hx
      simp only [List.filter_cons, h2]
      exact ih

theorem not_mem_filter_not {α : Type} (p : α → Bool) (a : α) (ha : p a = true) (l : List α) :
    a ∉ l.filter (fun x => !p x) := by
  intro h
  have := (List.mem_filter.mp h).2
  simp [ha] at this

theorem foldlM_turns_any (c : Config) (Inv : Ctx → Prop)
    (hstep : ∀ cx cx' p, Inv cx → pistonTurn c cx p = .ok cx' → Inv cx') :
    ∀ (ps : List Pos) (cx cx' : Ctx), Inv cx →
      ps.foldlM (pistonTurn c) cx = .ok cx' → Inv cx' := by
  intro ps
  induction ps with
  | nil =>
    intro cx cx' hI h
    simp only [List.foldlM, pure, Except.pure] at h
    cases h; exact hI
  | cons p ps ih =>
    intro cx cx' hI h
    rw [List.foldlM_cons] at h
    cases h1 : pistonTurn c cx p with
    | error e => rw [h1] at h; cases h
    | ok cx1 => rw [h1] at h; exact ih cx1 cx' (hstep cx cx1 p hI h1) h

/-- A chunk fold keeps an invariant of the turns it may make: chunks other than `q`'s never
visit `q`. -/
theorem foldM_chunks_inv (c : Config) (o : TickOracle) (Inv : Ctx → Prop) (q : Pos)
    (hstep : ∀ cx cx' p, Inv cx → p ≠ q → pistonTurn c cx p = .ok cx' → Inv cx') :
    ∀ (L : List Chunk) (cx cx' : Ctx), c.chunkOf q ∉ L → Inv cx →
      L.foldlM (fun cx ch => (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM
          (pistonTurn c) cx) cx = .ok cx' → Inv cx' := by
  intro L
  induction L with
  | nil =>
    intro cx cx' _ hI h
    simp only [List.foldlM, pure, Except.pure] at h
    cases h; exact hI
  | cons ch L ih =>
    intro cx cx' hq hI h
    rw [List.foldlM_cons] at h
    have hch : c.chunkOf q ≠ ch := fun e => hq (e ▸ List.mem_cons_self)
    have hq' : c.chunkOf q ∉ L := fun h' => hq (List.mem_cons_of_mem _ h')
    cases h1 : (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx with
    | error e => rw [h1] at h; cases h
    | ok cx1 =>
      rw [h1] at h
      refine ih cx1 cx' hq' ?_ h
      refine foldM_turns_inv c Inv q hstep _ cx cx1 ?_ hI h1
      intro hm
      have hm' := (o.pistons cx.st ch (candidates c cx.st ch)).property.subset hm
      exact hch (mem_candidates.mp hm').2

theorem foldM_chunks_any (c : Config) (o : TickOracle) (Inv : Ctx → Prop)
    (hstep : ∀ cx cx' p, Inv cx → pistonTurn c cx p = .ok cx' → Inv cx') :
    ∀ (L : List Chunk) (cx cx' : Ctx), Inv cx →
      L.foldlM (fun cx ch => (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM
          (pistonTurn c) cx) cx = .ok cx' → Inv cx' := by
  intro L
  induction L with
  | nil =>
    intro cx cx' hI h
    simp only [List.foldlM, pure, Except.pure] at h
    cases h; exact hI
  | cons ch L ih =>
    intro cx cx' hI h
    rw [List.foldlM_cons] at h
    cases h1 : (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx with
    | error e => rw [h1] at h; cases h
    | ok cx1 => rw [h1] at h; exact ih cx1 cx' (foldlM_turns_any c Inv hstep _ cx cx1 hI h1) h

/-- The chunk fold of a tick, and its result. -/
theorem tick_fold {c : Config} {o : TickOracle} {s s' : St} (h : tick c o s = .ok s') :
    ∃ cx', (o.chunks (tickStart s) (occupiedChunks c (tickStart s))).val.foldlM
      (fun cx ch => (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx)
      (⟨tickStart s, (powerStage s).2⟩ : Ctx) = .ok cx' ∧ cx'.st = s' := by
  unfold tick at h
  unfold tickStart
  rcases hps : powerStage s with ⟨s1, pw⟩
  rw [hps] at h
  dsimp only at h ⊢
  revert h
  cases (o.chunks (clearAngry s1 pw) (occupiedChunks c (clearAngry s1 pw))).val.foldlM
      (fun cx ch => (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx)
      (⟨clearAngry s1 pw, pw⟩ : Ctx) with
  | error e => intro h; cases h
  | ok cx' => intro h; cases h; exact ⟨cx', rfl, rfl⟩

/-- Any invariant of all turns holds at the end of a tick, for any oracle. -/
theorem tick_inv_any {c : Config} {o : TickOracle} {s s' : St} (Inv : Ctx → Prop)
    (hstep : ∀ cx cx' p, Inv cx → pistonTurn c cx p = .ok cx' → Inv cx')
    (h0 : Inv ⟨tickStart s, (powerStage s).2⟩)
    (h : tick c o s = .ok s') : ∃ cx, Inv cx ∧ cx.st = s' := by
  obtain ⟨cx', hf, hs⟩ := tick_fold h
  exact ⟨cx', foldM_chunks_any c o Inv hstep _ _ _ h0 hf, hs⟩

/-- **The last turn.** After a tick with `lastOracle c (some q)`, the state is reached from a
context satisfying any invariant `Inv` of the other pistons' turns, by at most one turn of
`q`. -/
theorem lastOracle_tick {c : Config} {s s' : St} (q : Pos) (Inv : Ctx → Prop)
    (hstep : ∀ cx cx' p, Inv cx → p ≠ q → pistonTurn c cx p = .ok cx' → Inv cx')
    (h0 : Inv ⟨tickStart s, (powerStage s).2⟩)
    (h : tick c (lastOracle c (some q)) s = .ok s') :
    ∃ cx1 cx', Inv cx1 ∧ cx'.st = s' ∧ (cx' = cx1 ∨ pistonTurn c cx1 q = .ok cx') := by
  obtain ⟨cx', hf, hs'⟩ := tick_fold h
  set o := lastOracle c (some q)
  set S0 := tickStart s
  have hchq : ∀ x, (some (c.chunkOf q) == some x) = true ↔ x = c.chunkOf q := by
    intro x; simp only [beq_iff_eq, Option.some.injEq]; exact eq_comm
  have hqq : ∀ x, (some q == some x) = true ↔ x = q := by
    intro x; simp only [beq_iff_eq, Option.some.injEq]; exact eq_comm
  have hord : (o.chunks S0 (occupiedChunks c S0)).val =
      (occupiedChunks c S0).filter (fun ch => !(some (c.chunkOf q) == some ch)) ++
      (occupiedChunks c S0).filter (fun ch => some (c.chunkOf q) == some ch) := rfl
  rw [hord, List.foldlM_append] at hf
  cases h1 : List.foldlM (fun cx ch => (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM
      (pistonTurn c) cx) (⟨S0, (powerStage s).2⟩ : Ctx)
      ((occupiedChunks c S0).filter (fun ch => !(some (c.chunkOf q) == some ch))) with
  | error e => rw [h1] at hf; cases hf
  | ok cx1 =>
    rw [h1] at hf
    simp only [bind, Except.bind] at hf
    have hI1 : Inv cx1 := foldM_chunks_inv c o Inv q hstep _ _ _
      (not_mem_filter_not (fun ch => some (c.chunkOf q) == some ch) _ ((hchq _).mpr rfl) _) h0 h1
    rcases filter_eq_nil_or_single (fun ch => some (c.chunkOf q) == some ch) _ hchq _ occupiedChunks_nodup with h2 | h2
    · rw [h2] at hf
      simp only [List.foldlM, pure, Except.pure] at hf
      cases hf
      exact ⟨_, _, hI1, hs', Or.inl rfl⟩
    · rw [h2] at hf
      simp only [List.foldlM_cons, List.foldlM_nil] at hf
      have hP : (o.pistons cx1.st (c.chunkOf q) (candidates c cx1.st (c.chunkOf q))).val =
          (candidates c cx1.st (c.chunkOf q)).filter (fun p => !(some q == some p)) ++
          (candidates c cx1.st (c.chunkOf q)).filter (fun p => some q == some p) := rfl
      have hF1 : (o.pistons cx1.st (c.chunkOf q) (candidates c cx1.st (c.chunkOf q))).val.foldlM
          (pistonTurn c) cx1 = .ok cx' := by
        revert hf
        cases (o.pistons cx1.st (c.chunkOf q) (candidates c cx1.st (c.chunkOf q))).val.foldlM
            (pistonTurn c) cx1 with
        | error e => intro hf; cases hf
        | ok y => intro hf; cases hf; rfl
      rw [hP, List.foldlM_append] at hF1
      cases h3 : List.foldlM (pistonTurn c) cx1
          ((candidates c cx1.st (c.chunkOf q)).filter (fun p => !(some q == some p))) with
      | error e => rw [h3] at hF1; cases hF1
      | ok cx2 =>
        rw [h3] at hF1
        simp only [bind, Except.bind] at hF1
        have hI2 : Inv cx2 := foldM_turns_inv c Inv q hstep _ _ _
          (not_mem_filter_not (fun p => some q == some p) _ ((hqq _).mpr rfl) _) hI1 h3
        rcases filter_eq_nil_or_single (fun p => some q == some p) _ hqq _ candidates_nodup with h4 | h4
        · rw [h4] at hF1
          simp only [List.foldlM, pure, Except.pure] at hF1
          cases hF1
          exact ⟨_, _, hI2, hs', Or.inl rfl⟩
        · rw [h4] at hF1
          simp only [List.foldlM_cons, List.foldlM_nil] at hF1
          cases h5 : pistonTurn c cx2 q with
          | error e => rw [h5] at hF1; cases hF1
          | ok cx3 =>
            rw [h5] at hF1
            simp only [bind, Except.bind, pure, Except.pure] at hF1
            cases hF1
            exact ⟨_, _, hI2, hs', Or.inr h5⟩

/-! ### Anger in one turn -/

theorem startMoving_angry {b : Block} {d : Dir} {st : Bool} {k : Fin 4} {mv : Bool}
    (h : b.startMoving = .piston d st true k mv) : ∃ mv', b = .piston d st true k mv' := by
  cases b with
  | piston d' st' an' k' mv' =>
    simp only [Block.startMoving, Block.withMoving, Block.piston.injEq] at h
    obtain ⟨rfl, rfl, rfl, rfl, -⟩ := h
    exact ⟨_, rfl⟩
  | _ => simp [Block.startMoving, Block.withMoving] at h

theorem finished_angry {b : Block} {d : Dir} {st : Bool} {k : Fin 4} {mv : Bool}
    (h : b.finished = .piston d st true k mv) : ∃ mv', b = .piston d st true k mv' := by
  cases b with
  | piston d' st' an' k' mv' =>
    simp only [Block.finished, Block.withMoving, Block.piston.injEq] at h
    obtain ⟨rfl, rfl, rfl, rfl, -⟩ := h
    exact ⟨_, rfl⟩
  | _ => simp [Block.finished, Block.withMoving] at h

/-- **Anger in one turn.** From a state with no angry piston, a turn leaves an angry piston only
at the turning piston itself, nonmoving, and only if that piston was powered. -/
theorem turn_angry {c : Config} {cx cx' : Ctx} {pos : Pos} (hW : Wf cx.st) (hna : NoAngry cx.st)
    (h : pistonTurn c cx pos = .ok cx') :
    ∀ p d st k mv, cx'.st.get p = some (.piston d st true k mv) →
      p = pos ∧ mv = false ∧ cx.powered.contains pos = true := by
  intro p d st k mv hg
  rcases turn_cases hW h with ⟨rfl, -⟩ | ⟨d', st', an', hg', rfl⟩ | ⟨d', st', an', S, hg', hS, hR, -⟩ |
      ⟨d', st', an', k', next, hg', -, hget, -⟩ | ⟨d', st', an', hg', hget, -, -, -⟩
  · exact absurd hg (hna p d st k mv)
  · -- failed extension
    change (cx.st.set pos _).get p = _ at hg
    rw [St.get_set] at hg
    split at hg
    · rename_i hpp
      subst hpp
      simp only [Option.some.injEq, Block.piston.injEq] at hg
      obtain ⟨-, -, -, -, hmv⟩ := hg
      refine ⟨rfl, hmv.symm, ?_⟩
      by_contra hpw
      have han : an' = false := by
        cases an'
        · rfl
        · exact absurd hg' (hna pos d' st' 0 false)
      subst han
      have h0 : pistonTurn c cx pos = .ok cx := by
        unfold pistonTurn
        rw [hg']
        simp [hpw]
        rfl
      rw [h0] at h
      have h2 := congrArg (fun x : Except Err Ctx => match x with
        | .ok y => y.st.get pos | .error _ => none) h
      simp only [St.get_set_self] at h2
      rw [hg'] at h2
      simp at h2
    · exact absurd hg (hna p d st k mv)
  · -- extension
    rw [hR.get] at hg
    split at hg
    · simp at hg
    · split at hg
      · simp at hg
      · rcases mw_cases (discover_moveOK hS) hg with ⟨h1, -, -⟩ | ⟨b0, -, hb0, -, he⟩
        · exact absurd h1 (hna p d st k mv)
        · obtain ⟨mv', rfl⟩ := startMoving_angry he.symm
          exact absurd hb0 (hna _ d st k mv')
  · -- finish
    rw [hget] at hg
    split at hg
    · rename_i hpp
      subst hpp
      simp only [Option.some.injEq, Block.piston.injEq] at hg
      obtain ⟨-, -, rfl, -, -⟩ := hg
      exact absurd hg' (hna p d' st' k' false)
    · split at hg
      · cases h1 : cx.st.get p with
        | none => rw [h1] at hg; cases hg
        | some b1 =>
          rw [h1] at hg
          simp only [Option.map_some, Option.some.injEq] at hg
          obtain ⟨mv', rfl⟩ := finished_angry hg
          exact absurd h1 (hna p d st k mv')
      · exact absurd hg (hna p d st k mv)
  · -- retraction
    rw [hget] at hg
    split at hg
    · rename_i hpp
      subst hpp
      simp only [Option.some.injEq, Block.piston.injEq] at hg
      obtain ⟨-, -, rfl, -, -⟩ := hg
      exact absurd hg' (hna p d' st' 2 false)
    · rcases mw_cases pulled_moveOK hg with ⟨h1, -, -⟩ | ⟨b0, -, hb0, -, he⟩
      · rw [St.get_remove] at h1
        split at h1
        · cases h1
        · exact absurd h1 (hna p d st k mv)
      · obtain ⟨mv', rfl⟩ := startMoving_angry he.symm
        rw [St.get_remove] at hb0
        split at hb0
        · cases hb0
        · exact absurd hb0 (hna _ d st k mv')

/-! ### Calm tick starts along the oracle run -/

/-- Every angry piston is nonmoving and not powered at the coming power stage. -/
def AngryOK (s : St) : Prop := ∀ p d st k mv, s.get p = some (.piston d st true k mv) →
  mv = false ∧ (powerStage s).2.contains p = false

theorem noAngry_tickStart {s : St} (h : AngryOK s) : NoAngry (tickStart s) := by
  intro p d st k mv hg
  rw [tickStart_get] at hg
  cases h1 : s.get p with
  | none => rw [h1] at hg; cases hg
  | some b =>
    rw [h1] at hg
    simp only [Option.map_some, Option.some.injEq, Function.comp] at hg
    cases b with
    | piston d' st' an' k' mv' =>
      cases mv' with
      | true =>
        simp only [unpulse, calmAt, Block.piston.injEq] at hg
        obtain ⟨rfl, rfl, rfl, rfl, -⟩ := hg
        have := (h p _ _ _ true h1).1
        cases this
      | false =>
        by_cases hc : (powerStage s).2.contains p = true
        · simp only [unpulse, calmAt, hc, ite_true, Block.piston.injEq] at hg
          obtain ⟨rfl, rfl, rfl, rfl, -⟩ := hg
          have := (h p _ _ _ false h1).2
          rw [hc] at this; cases this
        · simp only [unpulse, calmAt, hc, Block.piston.injEq] at hg
          simp at hg
    | observer d' pu m =>
      cases pu <;> cases m <;> simp [unpulse, calmAt] at hg
    | plain kk m => simp [unpulse, calmAt] at hg
    | rod d' m => simp [unpulse, calmAt] at hg

/-- **One tick of the oracle run keeps `AngryOK`**, if the oracle's pick is the only powered
piston and a powered piston is not powered again at the next stage. -/
theorem angryOK_tick {c : Config} {s s' : St} (hW : Wf s) (hL : ListsOK c s) (hA : AngryOK s)
    (q : Option Pos) (hq : ∀ p, (powerStage s).2.contains p = true → q = some p)
    (hnext : ∀ p, (powerStage s).2.contains p = true → (powerStage s').2.contains p = false)
    (h : tick c (lastOracle c q) s = .ok s') : AngryOK s' := by
  let Inv : Ctx → Prop := fun cx => Wf cx.st ∧ ListsOK c cx.st ∧ NoAngry cx.st ∧
    (∀ p, cx.powered.contains p = true → (powerStage s).2.contains p = true)
  have h0 : Inv ⟨tickStart s, (powerStage s).2⟩ :=
    ⟨tickStart_wf hW, tickStart_lok hW hL, noAngry_tickStart hA, fun _ hp => hp⟩
  have hstep : ∀ cx cx' p, Inv cx → q ≠ some p → pistonTurn c cx p = .ok cx' → Inv cx' := by
    intro cx cx' p ⟨hWc, hLc, hna, hpw⟩ hqp ht
    obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := p) hWc hLc
    rw [ht] at h1; cases h1
    refine ⟨hE.wf, hE.lok, ?_, fun r hr => hpw r (hE.powered r hr)⟩
    intro r d st k mv hg
    obtain ⟨rfl, -, hpp⟩ := turn_angry hWc hna ht r d st k mv hg
    exact hqp (hq r (hpw r hpp))
  cases q with
  | none =>
    obtain ⟨cx, ⟨-, -, hna, -⟩, rfl⟩ := tick_inv_any Inv
      (fun cx cx' p hI ht => hstep cx cx' p hI (by simp) ht) h0 h
    intro p d st k mv hg
    exact absurd hg (hna p d st k mv)
  | some q =>
    obtain ⟨cx1, cx', ⟨hW1, -, hna1, hpw1⟩, rfl, hlast⟩ := lastOracle_tick q Inv
      (fun cx cx' p hI hpq ht => hstep cx cx' p hI (fun e => hpq (Option.some.inj e).symm) ht)
      h0 h
    rcases hlast with rfl | ht
    · intro p d st k mv hg
      exact absurd hg (hna1 p d st k mv)
    · intro p d st k mv hg
      obtain ⟨rfl, hmv, hpp⟩ := turn_angry hW1 hna1 ht p d st k mv hg
      exact ⟨hmv, hnext p (hpw1 p hpp)⟩

/-- **Calm tick starts along the oracle run.** -/
theorem tokOracle_calm {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hA0 : AngryOK s)
    (pick : St → Option Pos)
    (hpick : ∀ t p, (powerStage (stateAt c (tokOracle c pick s) s t)).2.contains p = true →
      pick (stateAt c (tokOracle c pick s) s t) = some p)
    (hnext : ∀ t p, (powerStage (stateAt c (tokOracle c pick s) s t)).2.contains p = true →
      (powerStage (stateAt c (tokOracle c pick s) s (t + 1))).2.contains p = false) :
    ∀ t, NoAngry (tickStart (stateAt c (tokOracle c pick s) s t)) := by
  set o := tokOracle c pick s
  have hA : ∀ t, AngryOK (stateAt c o s t) := by
    intro t
    induction t with
    | zero => exact hA0
    | succ t ih =>
      have ht := tick_stateAt (o := o) hW hL t
      have ho : o t = lastOracle c (pick (stateAt c o s t)) := by
        show lastOracle c (pick (tokState c pick s t)) = _
        rw [stateAt_tokOracle]
      rw [ho] at ht
      exact angryOK_tick (stateAt_spec (o := o) hW hL t).2.1 (stateAt_spec (o := o) hW hL t).2.2.1
        ih _ (hpick t) (hnext t) ht
  exact fun t => noAngry_tickStart (hA t)

/-! ### One observer -/

open Classical in
/-- The powered piston of the coming power stage, if any. -/
noncomputable def pwPick (s : St) : Option Pos :=
  if h : ∃ p, (powerStage s).2.contains p = true then some (Classical.choose h) else none

theorem pwPick_eq {s : St} (huniq : ∀ p p', (powerStage s).2.contains p = true →
    (powerStage s).2.contains p' = true → p = p') {p : Pos}
    (hp : (powerStage s).2.contains p = true) : pwPick s = some p := by
  have h : ∃ p, (powerStage s).2.contains p = true := ⟨p, hp⟩
  unfold pwPick
  rw [dif_pos h]
  exact congrArg some (huniq _ _ (Classical.choose_spec h) hp)

/-- A powered piston of a state without rods, redstone or hard power is powered by a pulse. -/
theorem pw_pulse {s : St} (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) {p : Pos} (hp : (powerStage s).2.contains p = true) :
    ∃ o ∈ s.pulses, s.facedBy o = p :=
  powered_by_pulse hsteady hhard (powerStage_pw_powered hp)

theorem pw_uniq {s : St} (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneObs s) {p p' : Pos}
    (hp : (powerStage s).2.contains p = true) (hp' : (powerStage s).2.contains p' = true) :
    p = p' := by
  obtain ⟨o1, ho1, rfl⟩ := pw_pulse hsteady hhard hp
  obtain ⟨o2, ho2, rfl⟩ := pw_pulse hsteady hhard hp'
  have := Finset.card_le_one.mp (card_pulses_le_one hone) o1 ho1 o2 ho2
  rw [this]

/-- With one observer, two consecutive stages never both power a piston. -/
theorem pw_not_twice {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false)
    (hsteady' : ∀ q b, s'.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard' : ∀ t, hardPowered s' t = false) (hone : OneObs s)
    (h : tick c o s = .ok s') {p p' : Pos}
    (hp : (powerStage s).2.contains p = true) : (powerStage s').2.contains p' = false := by
  by_contra hc
  rw [Bool.not_eq_false] at hc
  obtain ⟨o1, ho1, -⟩ := pw_pulse hsteady hhard hp
  obtain ⟨o2, ho2, -⟩ := pw_pulse hsteady' hhard' hc
  obtain ⟨-, b, hb, hmv, hk⟩ := tick_pulses_obs hW hL h o2 ho2
  have h1 := mem_pulses.mp ho1
  unfold St.pulseAt at h1
  cases hg : s.get o1 with
  | none => rw [hg] at h1; cases h1
  | some b1 =>
    rw [hg] at h1
    cases b1 with
    | observer d pu m =>
      cases pu <;> cases m <;> simp at h1
      have := hone o1 o2 _ _ hg hb rfl hk
      subst this
      rw [hg] at hb; cases hb
      simp [Block.moving] at hmv
    | _ => simp at h1

/-- **The oracle run of a one-observer machine has calm tick starts**, hence is token-free. -/
theorem oneObs_calm {c : Config} {s : St} (hW : Wf s) (hL : ListsOK c s) (hO : ObsPowered s)
    (hone : (s.cls isObsK).card ≤ 1) (hA0 : AngryOK s) :
    ∀ t, NoAngry (tickStart (stateAt c (tokOracle c pwPick s) s t)) := by
  set o := tokOracle c pwPick s
  have hOc : ∀ i, OneObs (stateAt c o s i) := by
    intro i
    apply oneObs_of_card
    induction i with
    | zero => exact hone
    | succ i ih =>
      rw [tick_cls_card (by rfl) (stateAt_spec (o := o) hW hL i).2.1
        (stateAt_spec (o := o) hW hL i).2.2.1 (tick_stateAt hW hL i)]
      exact ih
  have hsteady := hO.steady hW hL
  have hhard := hO.hard hW hL
  refine tokOracle_calm hW hL hA0 pwPick ?_ ?_
  · intro t p hp
    exact pwPick_eq (fun a b ha hb => pw_uniq (hsteady o t) (hhard o t) (hOc t) ha hb) hp
  · intro t p hp
    exact pw_not_twice (stateAt_spec (o := o) hW hL t).2.1 (stateAt_spec (o := o) hW hL t).2.2.1
      (hsteady o t) (hhard o t) (hsteady o (t + 1)) (hhard o (t + 1)) (hOc t)
      (tick_stateAt hW hL t) hp

/-- **No single-observer PL1 machine flies under every order (`THEORY.md` 1.15).** For a
well-formed observer-powered start state (`ObsPowered`: no rod, redstone block or solid) with at
most one observer and every angry piston nonmoving and unpowered (`AngryOK`, e.g. no angry piston
at all), the oracle that runs the powered piston last keeps every tick start calm, and along it
the machine advances at most a constant. -/
theorem pl1_one_obs_no_flight {c : Config} {s : St} (hPL : c.pushLimit = 1) (hW : Wf s)
    (hL : ListsOK c s) (hO : ObsPowered s) (hone : (s.cls isObsK).card ≤ 1)
    (hnok : (s.cls isNOK).Nonempty) (hA0 : AngryOK s) :
    ∃ o : Oracle, ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C :=
  ⟨tokOracle c pwPick s,
    pl1_one_obs_adv_calm hPL hW hL hO hone hnok (oneObs_calm hW hL hO hone hA0)⟩

theorem angryOK_of_noAngry {s : St} (h : NoAngry s) : AngryOK s :=
  fun p d st k mv hg => absurd hg (h p d st k mv)

end FF
