/-
**Ordered chunks make a tick token-free** (`THEORY.md` 1.17a in
`flyers/WIP/experiments/pl1_constructor_20261202`).

`tick_tokenFree_oneChunk` needs all pistons in one chunk. What its proof uses is weaker: no piston
that is *dangerous* at the tick start (angry and moving) takes a turn in the tick. A dangerous
piston `p` stays moving until its *finisher* `f` (the piston whose list contains `p`) takes its
turn, and `p` can only take a turn in its own chunk's turn, whose candidates are read when that
turn starts. So if, in the tick's chunk order, `p`'s chunk comes no later than `f`'s chunk (or they
are the same chunk), `p` is still moving when its chunk's candidates are read and takes no turn.
A piston finished in the tick and moved again in the same tick is still moving later, so it takes
no turn either; and a moving piston in no list is never finished in the tick.

* `tickOrder`: the chunk order of a tick (the oracle's permutation of the chunks occupied at the
  tick start; no other chunk gets a turn).
* `OrderedTick`: every dangerous piston of the tick start comes, in `tickOrder`, no later than its
  finisher (`List.idxOf`; equal chunks are allowed, a finisher's chunk not in the order counts as
  last).
* `KeepInv`, `keepInv_step`: a cell holding a moving block at the tick start keeps it while no
  piston whose list contains the cell has taken its turn.
* `calmInvM_stepA`: `calmInvM_step` with `NoMovA` (no moving *angry* piston) in place of `NoMovP`.
* `inv_chunksO`, `tick_inv_ordered`: turn invariants over an ordered tick, with `NoMovA` of the
  turning piston's cell at the tick start in each step.
* `tick_tokenFree_ordered`, `tokenFree_of_ordered`: an ordered tick (run) is token-free.
* `orderedTick_of_oneChunk`: a one-chunk tick is ordered, so this generalises
  `tick_tokenFree_oneChunk`.
-/
import Formal.PL1.AngryPw

namespace FF

open Std

/-- The chunk order of the tick `tick c o s`: the oracle's permutation of the chunks occupied at
the tick start. Chunks not in it get no turn in the tick. -/
def tickOrder (c : Config) (o : TickOracle) (s : St) : List Chunk :=
  (o.chunks (tickStart s) (occupiedChunks c (tickStart s))).val

/-- `pos` holds no moving angry piston in `s0` (it is not *dangerous*). -/
def NoMovA (s0 : St) (pos : Pos) : Prop :=
  ∀ d st k, s0.get pos ≠ some (.piston d st true k true)

/-- **Ordered tick**: every dangerous piston `p` of the tick start (angry and moving) has its
chunk, in the tick's chunk order, no later than the chunk of its finisher `f` (the piston whose
list contains `p`); they may share a chunk. -/
def OrderedTick (c : Config) (o : TickOracle) (s : St) : Prop :=
  ∀ p f d st k, (tickStart s).get p = some (.piston d st true k true) →
    p ∈ (tickStart s).list f →
    (tickOrder c o s).idxOf (c.chunkOf p) ≤ (tickOrder c o s).idxOf (c.chunkOf f)

/-- A piston that held no moving angry piston at the tick start and fires in an unvisited turn is
in the power set. -/
theorem CalmInvM.fireA {s0 : St} {pw : ExtTreeSet Pos} {cx : Ctx} {V : List Pos} {pos : Pos}
    (hC : CalmInvM s0 pw cx V) (hpos : pos ∉ V) (hR : NoMovA s0 pos) {d : Dir} {st an : Bool}
    (hg : cx.st.get pos = some (.piston d st an 0 false))
    (hfire : (cx.powered.contains pos || an) = true) : pw.contains pos = true := by
  cases an
  · simp only [Bool.or_false] at hfire
    exact hC.2.2 pos hfire
  · rcases hC.1 pos hpos d st 0 hg with h | ⟨d', st', k', h⟩
    · exact h
    · exact absurd h (hR d' st' k')

/-- `calmInvM_step` when the turning piston's cell held no moving *angry* piston at the tick
start. -/
theorem calmInvM_stepA {c : Config} {s0 : St} {pw : ExtTreeSet Pos} {cx cx' : Ctx}
    {V : List Pos} {pos : Pos} (hI : TickInv2 c s0 pw cx V) (hC : CalmInvM s0 pw cx V)
    (hpos : pos ∉ V) (hR : NoMovA s0 pos) (h : pistonTurn c cx pos = .ok cx') :
    CalmInvM s0 pw cx' (V ++ [pos]) := by
  have hW := hI.base.wf
  obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := pos) hW hI.base.lok
  rw [h] at h1; cases h1
  have hA := hC.1
  have hB := hC.2.1
  have hP := hC.2.2
  have hcases := turn_cases hW h
  refine ⟨?_, ?_, fun q hq => hP q (hE.powered q hq)⟩
  · intro q hq d st k hg
    have hqV : q ∉ V := fun h' => hq (List.mem_append_left _ h')
    have hqp : q ≠ pos := fun e => hq (by simp [e])
    rcases hcases with ⟨rfl, -⟩ | ⟨d', st', an', hg', rfl⟩ | ⟨d', st', an', S, hg', hS, hR', -⟩ |
        ⟨d', st', an', k', next, hg', -, hget, -⟩ | ⟨d', st', an', hg', hget, -, -, -⟩
    · exact hA q hqV d st k hg
    · change (cx.st.set pos _).get q = _ at hg
      rw [St.get_set_ne (Ne.symm hqp)] at hg
      exact hA q hqV d st k hg
    · rw [hR'.get, if_neg hqp] at hg
      split at hg
      · cases hg
      · rcases mw_cases (discover_moveOK hS) hg with ⟨h1, -, -⟩ | ⟨b0, -, -, -, he⟩
        · exact hA q hqV d st k h1
        · have := congrArg Block.moving he; rw [Block.startMoving_moving] at this; cases this
    · rw [hget, if_neg hqp] at hg
      split at hg
      · rename_i hql
        have hc := hI.cells_unv pos hpos q hql
        obtain ⟨bm, hbm, hmv⟩ := list_cell_moving hW hql
        cases h1 : cx.st.get q with
        | none => rw [h1] at hg; cases hg
        | some b1 =>
          rw [h1] at hg
          have hmv1 : b1.moving = true := by
            rw [h1] at hbm; cases hbm; exact hmv
          rw [hc] at h1
          cases b1 with
          | piston d1 st1 an1 k1 mv1 =>
            have han : an1 = true := by
              simp [Block.finished, Block.withMoving] at hg; exact hg.2.2.1
            subst han
            simp only [Block.moving] at hmv1
            subst hmv1
            exact Or.inr ⟨d1, st1, k1, h1⟩
          | observer => simp [Block.finished] at hg
          | plain kk m => cases kk <;> simp [Block.finished, Block.withMoving] at hg
          | rod => simp [Block.finished, Block.withMoving] at hg
      · exact hA q hqV d st k hg
    · rw [hget, if_neg hqp] at hg
      rcases mw_cases pulled_moveOK hg with ⟨h1, -, -⟩ | ⟨b0, -, -, -, he⟩
      · rw [St.get_remove] at h1
        split at h1
        · cases h1
        · exact hA q hqV d st k h1
      · have := congrArg Block.moving he; rw [Block.startMoving_moving] at this; cases this
  · intro p hp h1p
    rcases List.mem_append.mp hp with hpV | hpP
    · have hne : p ≠ pos := fun e => hpos (e ▸ hpV)
      obtain ⟨d, st, an, hg⟩ := h1p
      exact hB p hpV ⟨d, st, an, ((hE.frozen_ne p hne d st an 1).mp ⟨by decide, hg⟩).2⟩
    · simp at hpP; subst hpP
      rcases hcases with ⟨rfl, hk⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR', hfire⟩ |
          ⟨d, st, an, k, next, hg, hkn, hget, -⟩ | ⟨d, st, an, hg, hget, -, -, -⟩
      · obtain ⟨d, st, an, hg⟩ := h1p
        rcases hk d st an 1 hg with h | h <;> simp at h
      · obtain ⟨d', st', an', hg'⟩ := h1p
        change (cx.st.set p _).get p = _ at hg'
        rw [St.get_set] at hg'; simp at hg'
      · exact hC.fireA hpos hR hg hfire
      · obtain ⟨d', st', an', hg'⟩ := h1p
        rw [hget, if_pos rfl] at hg'
        simp only [Option.some.injEq, Block.piston.injEq] at hg'
        obtain ⟨-, -, -, hn, -⟩ := hg'
        subst hn
        rcases hkn with ⟨-, h2⟩ | ⟨-, h2⟩ <;> simp at h2
      · obtain ⟨d', st', an', hg'⟩ := h1p
        rw [hget, if_pos rfl] at hg'; simp at hg'

/-! ### Moving blocks wait for their finisher -/

/-- Within a tick: a cell that held a moving block at the tick start still holds it while no
piston whose list (at the tick start) contains the cell has taken its turn. -/
def KeepInv (s0 : St) (cx : Ctx) (V : List Pos) : Prop :=
  ∀ q b, s0.get q = some b → b.moving = true → (∀ f, q ∈ s0.list f → f ∉ V) →
    cx.st.get q = some b

theorem keepInv_start (s0 : St) (pw : ExtTreeSet Pos) : KeepInv s0 ⟨s0, pw⟩ [] :=
  fun _ _ h _ _ => h

theorem keepInv_step {c : Config} {s0 : St} {pw0 : ExtTreeSet Pos} {cx cx' : Ctx}
    {V : List Pos} {pos : Pos} (hI : TickInv2 c s0 pw0 cx V) (hK : KeepInv s0 cx V)
    (hpos : pos ∉ V) (h : pistonTurn c cx pos = .ok cx') : KeepInv s0 cx' (V ++ [pos]) := by
  obtain ⟨cx'', h', hM⟩ := turn_more (c := c) (pos := pos) hI.base.wf
  rw [h] at h'; cases h'
  intro q b hq hm hf
  have hcx := hK q b hq hm (fun f hf' hfV => hf f hf' (List.mem_append_left _ hfV))
  refine hM.keep q b hcx hm ?_
  intro hql
  have hl : cx.st.list pos = s0.list pos := by
    simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hI.lists_unv pos hpos]
  rw [hl] at hql
  exact hf pos hql (by simp)

/-! ### The chunk fold in a given order -/

section FoldO
variable {c : Config} {s0 : St} {pw0 : ExtTreeSet Pos}

/-- The chunk fold, when the candidates of each chunk, read when its turn starts, satisfy `R`
given the invariants at that moment and the chunks `D` already done (`order = D ++ ch :: rest`). -/
theorem inv_chunksO (R : Pos → Prop) (Q : Ctx → List Pos → Prop)
    (hstep : ∀ cx cx' V pos, TickInv2 c s0 pw0 cx V → Q cx V → pos ∉ V → R pos →
      pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos]))
    (o : TickOracle) (order : List Chunk)
    (hR : ∀ cx V D ch rest, order = D ++ ch :: rest → ChunkInv2 c s0 pw0 cx V D → Q cx V →
      ∀ p ∈ candidates c cx.st ch, R p) :
    ∀ (rest : List Chunk) (cx : Ctx) (V : List Pos) (D : List Chunk), order = D ++ rest →
      ChunkInv2 c s0 pw0 cx V D → Q cx V → rest.Nodup → (∀ ch ∈ rest, ch ∉ D) →
      ∃ cx', rest.foldlM (fun cx ch =>
          (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx = .ok cx' ∧
        ∃ V', ChunkInv2 c s0 pw0 cx' V' (D ++ rest) ∧ Q cx' V' := by
  intro rest
  induction rest with
  | nil => intro cx V D _ hI hP _ _; exact ⟨cx, rfl, V, by simpa using hI, hP⟩
  | cons ch rest ih =>
    intro cx V D he hI hP hnd hdis
    have hchD : ch ∉ D := hdis ch (by simp)
    obtain ⟨cx1, h1, hI1, hP1⟩ := inv_chunkR R Q hstep o hI hP hchD (hR cx V D ch rest he hI hP)
    have hnd' := List.nodup_cons.mp hnd
    obtain ⟨cx', h', V', hI', hP'⟩ := ih cx1 _ (D ++ [ch]) (by simp [he]) hI1 hP1 hnd'.2 (by
      intro c' hc' hcD
      rcases List.mem_append.mp hcD with h | h
      · exact hdis c' (by simp [hc']) h
      · simp at h; subst h; exact hnd'.1 hc')
    refine ⟨cx', ?_, V', by simpa using hI', hP'⟩
    simp only [List.foldlM_cons]
    rw [h1]
    exact h'

end FoldO

/-- In a duplicate-free order `D ++ ch :: rest`, a chunk whose index is at least that of `ch` is
not among the chunks `D` before `ch`. -/
theorem not_mem_of_idxOf_le {order D rest : List Chunk} {ch x : Chunk} (hnd : order.Nodup)
    (he : order = D ++ ch :: rest) (hle : order.idxOf ch ≤ order.idxOf x) : x ∉ D := by
  intro hx
  subst he
  have hch : ch ∉ D := fun h => List.disjoint_of_nodup_append hnd h (by simp)
  rw [List.idxOf_append_of_mem hx, List.idxOf_append_of_notMem hch, List.idxOf_cons_self] at hle
  have := List.idxOf_lt_length_of_mem hx
  omega

/-- **Turn invariants over an ordered tick.** Like `tick_inv`, for an `OrderedTick`, with the extra
knowledge in each step that the turning piston's cell held no dangerous (moving angry) piston at
the tick start. -/
theorem tick_inv_ordered {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s)
    (hL : ListsOK c s) (hord : OrderedTick c o s) (h : tick c o s = .ok s')
    (Q : Ctx → List Pos → Prop)
    (h0 : Q ⟨tickStart s, (powerStage s).2⟩ [])
    (hstep : ∀ cx cx' V pos, TickInv2 c (tickStart s) (powerStage s).2 cx V → Q cx V →
      pos ∉ V → NoMovA (tickStart s) pos → pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos])) :
    ∃ cx' V, cx'.st = s' ∧ TickInv2 c (tickStart s) (powerStage s).2 cx' V ∧ Q cx' V ∧
      ∀ q, (∃ d st an k, Frozen (tickStart s) q d st an k) → q ∈ V := by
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
  set order := (o.chunks s0 (occupiedChunks c s0)).val with horder
  have hperm := (o.chunks s0 (occupiedChunks c s0)).property
  have hnd : order.Nodup := hperm.nodup_iff.mpr occupiedChunks_nodup
  have hR : ∀ cx V D ch rest, order = D ++ ch :: rest → ChunkInv2 c s0 pw cx V D →
      (KeepInv s0 cx V ∧ Q cx V) → ∀ p ∈ candidates c cx.st ch, NoMovA s0 p := by
    intro cx V D ch rest he hI hQ p hp d st k hg
    obtain ⟨⟨b, hb, -, hm⟩, hpc⟩ := mem_candidates.mp hp
    have hkeep := hQ.1 p _ hg rfl (fun f hf hfV => by
      have hle : order.idxOf ch ≤ order.idxOf (c.chunkOf f) := by
        rw [← hpc]; exact hord p f d st k hg hf
      exact not_mem_of_idxOf_le hnd he hle (hI.vchunks f hfV))
    rw [hkeep] at hb; cases hb; simp [Block.moving] at hm
  obtain ⟨cx', hfold, V, hI, hP⟩ := inv_chunksO (NoMovA s0)
    (fun cx V => KeepInv s0 cx V ∧ Q cx V)
    (fun cx cx' V pos hI hQ hpos hRp ht =>
      ⟨keepInv_step hI hQ.1 hpos ht, hstep cx cx' V pos hI hQ.2 hpos hRp ht⟩)
    o order hR order ⟨s0, pw⟩ [] [] (by simp) hI0 ⟨keepInv_start s0 pw, h0⟩ hnd
    (fun _ _ h => by simp at h)
  have htick : tick c o s = .ok cx'.st := by
    unfold tick
    simp only [bind, Except.bind, pure, Except.pure]
    rw [show clearAngry (powerStage s).1 (powerStage s).2 = s0 from rfl]
    rw [hfold]
  rw [h] at htick; cases htick
  refine ⟨cx', V, rfl, hI.tick, hP.2, ?_⟩
  intro q hf
  refine hI.done q ?_ hf
  obtain ⟨d, st, an, k, -, hq⟩ := hf
  simp only [List.nil_append]
  exact hperm.mem_iff.mpr (chunk_mem_occupied (by rw [hq]; rfl))

/-- **An ordered tick is token-free** (`THEORY.md` 1.17a): if every dangerous piston of the tick
start comes, in the tick's chunk order, no later than its finisher, every piston that extends in
the tick is in the power set. No hypothesis on anger otherwise. -/
theorem tick_tokenFree_ordered {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s)
    (hL : ListsOK c s) (hord : OrderedTick c o s) (h : tick c o s = .ok s') :
    ∀ p, HasState s' p 1 → (powerStage s).2.contains p = true := by
  obtain ⟨cx', V, he, hI, ⟨-, hB, -⟩, hvis⟩ := tick_inv_ordered hW hL hord h
    (fun cx V => CalmInvM (tickStart s) (powerStage s).2 cx V) calmInvM_start
    (fun cx cx' V pos hI hQ hpos hR ht => calmInvM_stepA hI hQ hpos hR ht)
  subst he
  intro p h1
  have hpV : p ∈ V := by
    by_contra hpV
    obtain ⟨d, st, an, hg⟩ := h1
    have := (hI.base.frozen p hpV d st an 1).mp ⟨by decide, hg⟩
    exact hpV (hvis p ⟨d, st, an, 1, this⟩)
  exact hB p hpV h1

/-- A run whose every tick is ordered is token-free. -/
theorem tokenFree_of_ordered {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (hord : ∀ t, OrderedTick c (o t) (stateAt c o s t)) : TokenFree c o s := fun t =>
  tick_tokenFree_ordered (stateAt_spec (o := o) hW hL t).2.1
    (stateAt_spec (o := o) hW hL t).2.2.1 (hord t) (tick_stateAt hW hL t)

/-- A tick whose pistons start in one chunk is ordered: a dangerous piston and its finisher (a
piston, by `Wf`) share the chunk. -/
theorem orderedTick_of_oneChunk {c : Config} {o : TickOracle} {s : St} (hW : Wf s)
    (hone : OneChunk c s) : OrderedTick c o s := by
  obtain ⟨ch0, hch0⟩ := hone
  intro p f d st k hp hf
  have hpc : c.chunkOf p = ch0 := by
    obtain ⟨b0, hb0, hk0⟩ := tickStart_kind hW hp
    exact hch0 p b0 hb0 (by rw [hk0]; rfl)
  have hfc : c.chunkOf f = ch0 := by
    have hW0 := tickStart_wf hW
    cases hl : (tickStart s).lists[f]? with
    | none => simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hl] at hf
    | some L =>
      obtain ⟨d', st', an', k', hg, -⟩ := hW0.list_owner f L hl
      obtain ⟨b0, hb0, hk0⟩ := tickStart_kind hW hg
      exact hch0 f b0 hb0 (by rw [hk0]; rfl)
  rw [hpc, hfc]

end FF
