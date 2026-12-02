/-
**One observer is not enough at push limit 1** (`THEORY.md` 1.15 in
`flyers/WIP/experiments/pl1_constructor_20261202`).

Setting: push limit 1, a machine powered only by observers (`ObsPowered`: no rod, redstone
block or solid block) with at most one observer, and a *token-free* run: every piston that
extends in a tick is in the power set of that tick's power stage (`TokenFree`).

* `turn_cases`: what one piston turn can do, by case.
* `tick_inv`: any invariant of single turns (under `TickInv2`) holds at the end of a tick.
* `StillInv`, `tick_still`: a nonmoving block (not an arm) met during a tick sits where a
  block of the same kind and facing sat at the start of the tick.
* **Step 3, `tick_no_obs_push`**: in a token-free tick, no piston that just extended has the
  observer in its list: a powered piston is powered by the observer at a side `e ≠ d`, and the
  block it pushes is the one at `p + d` at the start of the tick.
* **Step 2, `card_powered_le_one`**: with one observer at most one piston is powered.
* `tick_low`, step 5: the least X of the non-observer blocks rises in a tick by at most the
  non-observers in retraction lists afterwards (a push of the rearmost non-observer needs a
  non-observer piston behind it).
* `counting_one`, step 4: the run-level count; `pl1_one_obs`: the least X of the
  non-observers rises by at most `2K + 2` over any token-free run, so such a machine never
  flies (`pl1_one_obs_speed`: `AlwaysAtMost c s 0`).
-/
import Formal.PL1.Move
import Formal.ObsCost
import Formal.SpeedObs1
import Formal.XLedger

namespace FF

open Std

/-! ### One turn, by case -/

section
variable {c : Config} {cx cx' : Ctx} {pos : Pos}

/-- What one piston turn can do: nothing (the piston was not a frozen state-1/3 piston), a failed
extension, an extension, a finish (state 1 to 2 or 3 to 0), or a retraction. -/
def TurnCase (c : Config) (cx cx' : Ctx) (pos : Pos) : Prop :=
    (cx' = cx ∧ ∀ d st an (k : Fin 4), cx.st.get pos = some (.piston d st an k false) →
      k.val = 0 ∨ k.val = 2) ∨
    (∃ (d : Dir) (st an : Bool), cx.st.get pos = some (.piston d st an 0 false) ∧
      cx' = { cx with st := cx.st.set pos (.piston d st true 0 false) }) ∨
    (∃ (d : Dir) (st an : Bool) (S : List Pos), cx.st.get pos = some (.piston d st an 0 false) ∧
      discover c cx.st (pos.add d) d (some pos) false = some S ∧ ExtResult cx cx' pos d st S ∧
      (cx.powered.contains pos || an) = true) ∨
    (∃ (d : Dir) (st an : Bool) (k next : Fin 4), cx.st.get pos = some (.piston d st an k false) ∧
      ((k.val = 1 ∧ next.val = 2) ∨ (k.val = 3 ∧ next.val = 0)) ∧
      (∀ q, cx'.st.get q =
        if q = pos then some (.piston d st an next false)
        else if q ∈ cx.st.list pos then (cx.st.get q).map Block.finished else cx.st.get q) ∧
      (∀ q, q ≠ pos → cx'.st.lists[q]? = cx.st.lists[q]?)) ∨
    (∃ (d : Dir) (st an : Bool), cx.st.get pos = some (.piston d st an 2 false) ∧
      (∀ q, cx'.st.get q =
        if q = pos then some (.piston d st an 3 false)
        else moveWorld (cx.st.remove (pos.add d)) (pulled c cx.st pos d st) d.opp q) ∧
      (∀ q, q ≠ pos → cx'.st.lists[q]? = cx.st.lists[q]?) ∧
      (∀ L, cx'.st.lists[pos]? = some L → L.Perm ((pulled c cx.st pos d st).map (·.add d.opp))) ∧
      (pulled c cx.st pos d st ≠ [] → ∃ L, cx'.st.lists[pos]? = some L))

theorem turn_cases (hW : Wf cx.st) (h : pistonTurn c cx pos = .ok cx') : TurnCase c cx cx' pos := by
  have hid : cx' = cx → (∀ d st an (k : Fin 4), cx.st.get pos = some (.piston d st an k false) →
      k.val = 0 ∨ k.val = 2) → TurnCase c cx cx' pos := fun e hk => Or.inl ⟨e, hk⟩
  cases hg : cx.st.get pos with
  | none =>
    refine hid (by unfold pistonTurn at h; rw [hg] at h; cases h; rfl) ?_
    intro d st an k h'; rw [hg] at h'; cases h'
  | some b =>
    cases b with
    | piston d st an k mv =>
      cases mv with
      | true =>
        refine hid (by unfold pistonTurn at h; rw [hg] at h; cases h; rfl) ?_
        intro d' st' an' k' h'; rw [hg] at h'; cases h'
      | false =>
        have hk4 := k.isLt
        rcases (show k.val = 0 ∨ k.val = 1 ∨ k.val = 2 ∨ k.val = 3 by omega) with
          hk | hk | hk | hk
        · obtain rfl : k = 0 := Fin.ext hk
          by_cases hfire : (cx.powered.contains pos || an) = true
          · cases hS : discover c cx.st (pos.add d) d (some pos) false with
            | none =>
              rw [extFail_spec hg hfire hS] at h; cases h
              exact Or.inr (Or.inl ⟨d, st, an, hg, rfl⟩)
            | some S =>
              obtain ⟨cx1, h1, hR, -⟩ := ext_result hW hg hfire hS
              rw [h1] at h; cases h
              exact Or.inr (Or.inr (Or.inl ⟨d, st, an, S, hg, hS, hR, hfire⟩))
          · refine hid ?_ ?_
            · unfold pistonTurn at h; rw [hg] at h
              simp only [Fin.val_zero] at h
              rw [if_neg hfire] at h; cases h; rfl
            · intro d' st' an' k' h'; rw [hg] at h'; cases h'; left; rfl
        · obtain rfl : k = 1 := Fin.ext hk
          obtain ⟨cx1, h1, h2, h3, -⟩ := finish_spec (c := c) (next := 2) hW hg (Or.inl rfl) rfl
          rw [h1] at h; cases h
          exact Or.inr (Or.inr (Or.inr (Or.inl
            ⟨d, st, an, 1, 2, hg, Or.inl ⟨rfl, rfl⟩, h2, h3⟩)))
        · obtain rfl : k = 2 := Fin.ext hk
          by_cases hpw : cx.powered.contains pos = true
          · refine hid ?_ ?_
            · unfold pistonTurn at h; rw [hg] at h
              simp only [show (2 : Fin 4).val = 2 from rfl, hpw, ite_true] at h
              cases h; rfl
            · intro d' st' an' k' h'; rw [hg] at h'; cases h'; right; rfl
          · obtain ⟨cx1, h1, h2, h3, h4, h5, -⟩ := retract_spec (c := c) hW hg
              (Bool.eq_false_iff.mpr hpw)
            rw [h1] at h; cases h
            refine Or.inr (Or.inr (Or.inr (Or.inr ⟨d, st, an, hg, h2, h3, ?_,
              fun h => (h5 h).imp fun _ h' => h'.1⟩)))
            intro L hL'
            by_cases hS0 : pulled c cx.st pos d st = []
            · rw [h4 hS0] at hL'; cases hL'
            · obtain ⟨L', hL'', hperm⟩ := h5 hS0
              rw [hL'] at hL''; cases hL''
              exact hperm
        · obtain rfl : k = 3 := Fin.ext hk
          obtain ⟨cx1, h1, h2, h3, -⟩ := finish_spec (c := c) (next := 0) hW hg (Or.inr rfl) rfl
          rw [h1] at h; cases h
          exact Or.inr (Or.inr (Or.inr (Or.inl
            ⟨d, st, an, 3, 0, hg, Or.inr ⟨rfl, rfl⟩, h2, h3⟩)))
    | plain k m =>
      refine hid (by unfold pistonTurn at h; rw [hg] at h; cases h; rfl) ?_
      intro d st an k h'; rw [hg] at h'; cases h'
    | observer d p m =>
      refine hid (by unfold pistonTurn at h; rw [hg] at h; cases h; rfl) ?_
      intro d st an k h'; rw [hg] at h'; cases h'
    | rod d m =>
      refine hid (by unfold pistonTurn at h; rw [hg] at h; cases h; rfl) ?_
      intro d st an k h'; rw [hg] at h'; cases h'

end

/-! ### Invariants of single turns hold at the end of a tick -/

section Fold
variable {c : Config} {s0 : St} {pw0 : ExtTreeSet Pos}

theorem inv_fold (Q : Ctx → List Pos → Prop)
    (hstep : ∀ cx cx' V pos, TickInv2 c s0 pw0 cx V → Q cx V → pos ∉ V →
      pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos]))
    (ps : List Pos) : ∀ (cx : Ctx) (V : List Pos), TickInv2 c s0 pw0 cx V →
    Q cx V → ps.Nodup → (∀ p ∈ ps, p ∉ V) →
    ∃ cx', ps.foldlM (pistonTurn c) cx = .ok cx' ∧ TickInv2 c s0 pw0 cx' (V ++ ps) ∧
      Q cx' (V ++ ps) := by
  induction ps with
  | nil => intro cx V hI hP _ _; exact ⟨cx, rfl, by simpa using hI, by simpa using hP⟩
  | cons p ps ih =>
    intro cx V hI hP hnd hdis
    obtain ⟨cx1, h1, hI1⟩ := tickInv2_step hI (hdis p (by simp))
    have hP1 := hstep cx cx1 V p hI hP (hdis p (by simp)) h1
    have hnd' := List.nodup_cons.mp hnd
    obtain ⟨cx', h', hI', hP'⟩ := ih cx1 (V ++ [p]) hI1 hP1 hnd'.2 (by
      intro q hq hqV
      rcases List.mem_append.mp hqV with h | h
      · exact hdis q (by simp [hq]) h
      · simp at h; subst h; exact hnd'.1 hq)
    refine ⟨cx', ?_, by simpa using hI', by simpa using hP'⟩
    simp only [List.foldlM_cons]
    rw [h1]
    exact h'

theorem inv_chunk (Q : Ctx → List Pos → Prop)
    (hstep : ∀ cx cx' V pos, TickInv2 c s0 pw0 cx V → Q cx V → pos ∉ V →
      pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos]))
    (o : TickOracle) {cx : Ctx} {V : List Pos} {D : List Chunk} {ch : Chunk}
    (hI : ChunkInv2 c s0 pw0 cx V D) (hP : Q cx V) (hch : ch ∉ D) :
    ∃ cx', (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx = .ok cx' ∧
      ∃ V', ChunkInv2 c s0 pw0 cx' V' (D ++ [ch]) ∧ Q cx' V' := by
  set ps := (o.pistons cx.st ch (candidates c cx.st ch)).val with hps
  have hperm := (o.pistons cx.st ch (candidates c cx.st ch)).property
  have hnd : ps.Nodup := hperm.nodup_iff.mpr candidates_nodup
  have hmem : ∀ p, p ∈ ps ↔ p ∈ candidates c cx.st ch := fun p => hperm.mem_iff
  have hdis : ∀ p ∈ ps, p ∉ V := by
    intro p hp hpV
    have := ((mem_candidates.mp ((hmem p).mp hp)).2)
    exact hch (this ▸ hI.vchunks p hpV)
  obtain ⟨cx', h, hT, hP'⟩ := inv_fold Q hstep ps cx V hI.tick hP hnd hdis
  refine ⟨cx', h, V ++ ps, ⟨hT, ?_, ?_⟩, hP'⟩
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

theorem inv_chunks (Q : Ctx → List Pos → Prop)
    (hstep : ∀ cx cx' V pos, TickInv2 c s0 pw0 cx V → Q cx V → pos ∉ V →
      pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos]))
    (o : TickOracle) (order : List Chunk) :
    ∀ (cx : Ctx) (V : List Pos) (D : List Chunk), ChunkInv2 c s0 pw0 cx V D → Q cx V →
      order.Nodup → (∀ ch ∈ order, ch ∉ D) →
      ∃ cx', order.foldlM (fun cx ch =>
          (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx = .ok cx' ∧
        ∃ V', ChunkInv2 c s0 pw0 cx' V' (D ++ order) ∧ Q cx' V' := by
  induction order with
  | nil => intro cx V D hI hP _ _; exact ⟨cx, rfl, V, by simpa using hI, hP⟩
  | cons ch order ih =>
    intro cx V D hI hP hnd hdis
    obtain ⟨cx1, h1, V1, hI1, hP1⟩ := inv_chunk Q hstep o hI hP (hdis ch (by simp))
    have hnd' := List.nodup_cons.mp hnd
    obtain ⟨cx', h', V', hI', hP'⟩ := ih cx1 V1 (D ++ [ch]) hI1 hP1 hnd'.2 (by
      intro c' hc' hcD
      rcases List.mem_append.mp hcD with h | h
      · exact hdis c' (by simp [hc']) h
      · simp at h; subst h; exact hnd'.1 hc')
    refine ⟨cx', ?_, V', by simpa using hI', hP'⟩
    simp only [List.foldlM_cons]
    rw [h1]
    exact h'

end Fold

/-- **Turn invariants hold at the end of the tick.** If `Q` holds at the tick start and every
piston turn keeps it (given the tick invariant `TickInv2` and that the turning piston was not
visited before), then `Q` holds at the end, for the visited list `V`, which contains every
frozen piston of the tick start. -/
theorem tick_inv {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (h : tick c o s = .ok s') (Q : Ctx → List Pos → Prop)
    (h0 : Q ⟨tickStart s, (powerStage s).2⟩ [])
    (hstep : ∀ cx cx' V pos, TickInv2 c (tickStart s) (powerStage s).2 cx V → Q cx V → pos ∉ V →
      pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos])) :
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
  obtain ⟨cx', hfold, V, hI, hP⟩ := inv_chunks Q hstep o order ⟨s0, pw⟩ [] [] hI0 h0
    (hperm.nodup_iff.mpr occupiedChunks_nodup) (fun _ _ h => by simp at h)
  have htick : tick c o s = .ok cx'.st := by
    unfold tick
    simp only [bind, Except.bind, pure, Except.pure]
    rw [show clearAngry (powerStage s).1 (powerStage s).2 = s0 from rfl]
    rw [hfold]
  rw [h] at htick; cases htick
  refine ⟨cx', V, rfl, hI.tick, hP, ?_⟩
  intro q hf
  refine hI.done q ?_ hf
  obtain ⟨d, st, an, k, -, hq⟩ := hf
  simp only [List.nil_append]
  exact hperm.mem_iff.mpr (chunk_mem_occupied (by rw [hq]; rfl))

/-! ### Nonmoving blocks stay put during a tick -/

/-- Every nonmoving block (not an arm) of the context sits where a block with the same signature
(kind, a piston's facing and stickiness) sat in `s0`. -/
def StillInv (s0 : St) (cx : Ctx) : Prop :=
  ∀ q b, cx.st.get q = some b → b.moving = false → b.kind ≠ .arm →
    (s0.get q).map Block.sig = some b.sig

theorem stillInv_step {c : Config} {s0 : St} {pw0 : ExtTreeSet Pos} {cx cx' : Ctx}
    {V : List Pos} {pos : Pos} (hI : TickInv2 c s0 pw0 cx V) (hG : StillInv s0 cx)
    (hpos : pos ∉ V) (h : pistonTurn c cx pos = .ok cx') : StillInv s0 cx' := by
  have hW := hI.base.wf
  have hpiston : ∀ d st an (k : Fin 4) an' (k' : Fin 4) mv',
      cx.st.get pos = some (.piston d st an k false) →
      (s0.get pos).map Block.sig = some (Block.piston d st an' k' mv').sig := by
    intro d st an k an' k' mv' hg
    rw [hG pos _ hg rfl (by simp [Block.kind])]; rfl
  intro q b hq hm hk
  rcases turn_cases hW h with ⟨rfl, -⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR, -⟩ |
      ⟨d, st, an, k, next, hg, -, hget, -⟩ | ⟨d, st, an, hg, hget, -, -, -⟩
  · exact hG q b hq hm hk
  · change (cx.st.set pos _).get q = _ at hq
    rw [St.get_set] at hq
    split at hq
    · rename_i e; subst e; cases hq; exact hpiston d st an 0 true 0 false hg
    · exact hG q b hq hm hk
  · rw [hR.get] at hq
    split at hq
    · rename_i e; subst e; cases hq; exact hpiston d st an 0 false 1 false hg
    · split at hq
      · cases hq; simp [Block.kind] at hk
      · rcases mw_cases (discover_moveOK hS) hq with ⟨h1, -, -⟩ | ⟨b0, -, -, -, rfl⟩
        · exact hG q b h1 hm hk
        · simp at hm
  · rw [hget] at hq
    split at hq
    · rename_i e; subst e; cases hq; exact hpiston d st an k an next false hg
    · split at hq
      · rename_i hql
        have hc := hI.cells_unv pos hpos q hql
        cases h1 : cx.st.get q with
        | none => rw [h1] at hq; cases hq
        | some b1 =>
          rw [h1] at hq; cases hq
          rw [← hc, h1]; simp [Block.sig_finished]
      · exact hG q b hq hm hk
  · rw [hget] at hq
    split at hq
    · rename_i e; subst e; cases hq; exact hpiston d st an 2 an 3 false hg
    · rcases mw_cases pulled_moveOK hq with ⟨h1, -, -⟩ | ⟨b0, -, -, -, rfl⟩
      · rw [St.get_remove] at h1
        split at h1
        · cases h1
        · exact hG q b h1 hm hk
      · simp at hm

/-- From the tick start back to the state before the power stage. -/
theorem still_s {s : St} (hW : Wf s) {q : Pos} {g : Kind × Dir × Bool}
    (h : ((tickStart s).get q).map Block.sig = some g) : ∃ b, s.get q = some b ∧ b.sig = g := by
  rw [tickStart_get] at h
  cases hq : s.get q with
  | none => rw [hq] at h; cases h
  | some b =>
    rw [hq] at h
    simp only [Option.map_some, Option.some.injEq] at h
    refine ⟨b, rfl, ?_⟩
    rw [← h]
    exact (BitsOnly.sig (tickStart_bits hW q) b).symm

/-! ### Step 3: the only observer is never pushed -/

theorem Pos.add_dir_inj {p : Pos} {d e : Dir} (h : p.add e = p.add d) : e = d := by
  cases p
  cases d <;> cases e <;> simp only [Pos.add, Dir.dx, Dir.dy, Dir.dz, Pos.mk.injEq] at h <;>
    first | rfl | omega

/-- With no rod, redstone block or hard power, a powered piston has an observer on a side other
than its front. -/
theorem powered_side {s : St}
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) {p : Pos} (hp : pistonPowered s p = true) :
    ∃ (d : Dir) (st an : Bool) (k : Fin 4) (e : Dir) (ob : Block),
      s.get p = some (.piston d st an k false) ∧ e ≠ d ∧
      s.get (p.add e) = some ob ∧ ob.kind = .observer := by
  unfold pistonPowered at hp
  split at hp
  · rename_i d st an k hg
    rw [List.any_eq_true] at hp
    obtain ⟨e, -, he⟩ := hp
    rw [hhard] at he
    have hed : e ≠ d := by
      intro h; subst h; simp at he
    cases hnb : s.get (p.add e) with
    | none => rw [hnb] at he; simp at he
    | some nb =>
      rw [hnb] at he
      have hs := hsteady _ _ hnb
      cases nb with
      | observer d' pw m => exact ⟨d, st, an, k, e, _, hg, hed, hnb, rfl⟩
      | rod d' m => exact absurd rfl hs.1
      | plain k m => cases k <;> simp [Block.moving, Block.kind] at he hs
      | piston d' st' an' k' m => simp [Block.moving, Block.kind] at he
  · exact absurd hp (by simp)

/-- At most one observer. -/
def OneObs (s : St) : Prop :=
  ∀ q q' b b', s.get q = some b → s.get q' = some b' → b.kind = .observer →
    b'.kind = .observer → q = q'

/-- The pistons that extended in this tick (visited, now in state 1) and are in the power set do
not hold the observer in their lists. -/
def NoObsPush (pw : ExtTreeSet Pos) (cx : Ctx) (V : List Pos) : Prop :=
  ∀ p ∈ V, HasState cx.st p 1 → pw.contains p = true →
    ∀ q ∈ cx.st.list p, ∀ b, cx.st.get q = some b → b.kind ≠ .observer

theorem noObsPush_step {c : Config} {s : St} {cx cx' : Ctx} {V : List Pos} {pos : Pos}
    (hPL : c.pushLimit = 1) (hWs : Wf s)
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneObs s)
    (hI : TickInv2 c (tickStart s) (powerStage s).2 cx V) (hG : StillInv (tickStart s) cx)
    (hJ : NoObsPush (powerStage s).2 cx V) (hpos : pos ∉ V)
    (h : pistonTurn c cx pos = .ok cx') : NoObsPush (powerStage s).2 cx' (V ++ [pos]) := by
  have hW := hI.base.wf
  obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := pos) hW hI.base.lok
  rw [h] at h1; cases h1
  obtain ⟨cx2, h2, hM⟩ := turn_more (c := c) (pos := pos) hW
  rw [h] at h2; cases h2
  intro p hp h1p hpw q hq b hb
  rcases List.mem_append.mp hp with hpV | hpP
  · -- an earlier piston: its state, list and listed blocks are unchanged
    have hne : p ≠ pos := fun e => hpos (e ▸ hpV)
    have h1c : HasState cx.st p 1 := by
      obtain ⟨d, st, an, hg⟩ := h1p
      exact ⟨d, st, an, ((hE.frozen_ne p hne d st an 1).mp ⟨by decide, hg⟩).2⟩
    have hl : cx'.st.list p = cx.st.list p := by
      simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hE.lists_ne p hne]
    rw [hl] at hq
    obtain ⟨b1, hb1, hm1⟩ := list_cell_moving hW hq
    have hkeep := hM.keep q b1 hb1 hm1 (fun hq' => hne (list_cells_disjoint hW hq hq'))
    rw [hkeep] at hb; cases hb
    exact hJ p hpV h1c hpw q hq _ hb1
  · simp at hpP; subst hpP
    rcases turn_cases hW h with ⟨rfl, hk⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR, -⟩ |
        ⟨d, st, an, k, next, hg, hkn, hget, -⟩ | ⟨d, st, an, hg, hget, -, -, -⟩
    · obtain ⟨d, st, an, hg⟩ := h1p
      rcases hk d st an 1 hg with h | h <;> simp at h
    · obtain ⟨d', st', an', hg'⟩ := h1p
      change (cx.st.set p _).get p = _ at hg'
      rw [St.get_set] at hg'; simp at hg'
    · -- the extension: the key case
      have hlen := discover_length_le hS
      rw [hPL] at hlen
      have hqL : ∃ r ∈ S, q = r.add d := by
        cases hl : cx'.st.lists[p]? with
        | none => simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hl] at hq
        | some L =>
          have e : cx'.st.list p = L := by simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hl]
          rw [e] at hq
          have := (hR.lists_pos L hl).mem_iff.mp hq
          obtain ⟨r, hr, rfl⟩ := List.mem_map.mp this
          exact ⟨r, hr, rfl⟩
      obtain ⟨r, hrS, rfl⟩ := hqL
      obtain ⟨br, hbr, hir⟩ := discover_mem hS hrS
      have hrf : r = p.add d := by
        cases hf : cx.st.get (p.add d) with
        | none => have := discover_empty hS hf; subst this; simp at hrS
        | some _ =>
          have hfm := discover_first_mem hS (by rw [hf]; rfl)
          match S, hlen, hrS, hfm with
          | [a], _, hrS, hfm => simp at hrS hfm; rw [hrS, hfm]
          | [], _, hrS, _ => simp at hrS
          | _ :: _ :: _, hlen, _, _ => simp at hlen
      subst hrf
      have hq2 : cx'.st.get ((p.add d).add d) = some br.startMoving := by
        rw [hR.get, if_neg (Pos.add2_ne_self p d), if_neg (Pos.add_ne_self _ d), mw_dest hrS,
          hbr]; rfl
      rw [hq2] at hb; cases hb
      rw [Block.startMoving_kind]
      intro hko
      have hbm : br.moving = false := by
        cases hm : br.moving
        · rfl
        · simp [immovable, hm] at hir
      -- the pushed observer sat in front of the piston before the power stage
      obtain ⟨b1, hb1, hs1⟩ := still_s hWs (hG _ br hbr hbm (by rw [hko]; decide))
      have hk1 : b1.kind = .observer := by
        have := congrArg Prod.fst hs1; simpa [Block.sig, hko] using this
      -- and so did the piston, facing `d`
      obtain ⟨b2, hb2, hs2⟩ := still_s hWs (hG p _ hg rfl (by simp [Block.kind]))
      obtain ⟨d', st', an', k', e, ob, hp', hed, hob, hko'⟩ :=
        powered_side hsteady hhard (powerStage_pw_powered hpw)
      rw [hp'] at hb2; cases hb2
      have hdd : d' = d := by
        simp [Block.sig, Block.kind, Block.dir] at hs2; exact hs2.1
      subst hdd
      exact hed (Pos.add_dir_inj (hone _ _ _ _ hob hb1 hko' hk1))
    · obtain ⟨d', st', an', hg'⟩ := h1p
      rw [hget, if_pos rfl] at hg'
      simp only [Option.some.injEq, Block.piston.injEq] at hg'
      obtain ⟨-, -, -, hn, -⟩ := hg'
      subst hn
      rcases hkn with ⟨-, h2⟩ | ⟨-, h2⟩ <;> simp at h2
    · obtain ⟨d', st', an', hg'⟩ := h1p
      rw [hget, if_pos rfl] at hg'; simp at hg'

/-- **Step 3 (`THEORY.md` 1.15).** At push limit 1, with no rod, redstone block or hard power and
at most one observer, if every piston that extends in the tick is in the power set of its power
stage (token-free), then no piston that just extended (state 1 afterwards) holds the observer in
its list: the observer is never pushed. -/
theorem tick_no_obs_push {c : Config} {o : TickOracle} {s s' : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s)
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneObs s) (h : tick c o s = .ok s')
    (htf : ∀ p, HasState s' p 1 → (powerStage s).2.contains p = true) :
    ∀ p, HasState s' p 1 → ∀ q ∈ s'.list p, ∀ b, s'.get q = some b → b.kind ≠ .observer := by
  obtain ⟨cx', V, he, hI, ⟨-, hJ⟩, hvis⟩ := tick_inv hW hL h
    (fun cx V => StillInv (tickStart s) cx ∧ NoObsPush (powerStage s).2 cx V)
    ⟨fun q b hq _ _ => by
      rw [show (tickStart s).get q = some b from hq]; rfl, fun p hp => by simp at hp⟩
    (fun cx cx' V pos hI hQ hpos ht => ⟨stillInv_step hI hQ.1 hpos ht,
      noObsPush_step hPL hW hsteady hhard hone hI hQ.1 hQ.2 hpos ht⟩)
  subst he
  intro p h1 q hq b hb
  have hpV : p ∈ V := by
    by_contra hpV
    obtain ⟨d, st, an, hg⟩ := h1
    have := (hI.base.frozen p hpV d st an 1).mp ⟨by decide, hg⟩
    exact hpV (hvis p ⟨d, st, an, 1, this⟩)
  exact hJ p hpV h1 (htf p h1) q hq b hb

/-! ### Step 2: one observer powers at most one piston -/

theorem card_pulses_le_one {s : St} (hone : OneObs s) : s.pulses.card ≤ 1 := by
  rw [Finset.card_le_one]
  intro a ha b hb
  have hobs : ∀ q ∈ s.pulses, ∃ ob, s.get q = some ob ∧ ob.kind = .observer := by
    intro q hq
    have hp := mem_pulses.mp hq
    unfold St.pulseAt at hp
    cases hg : s.get q with
    | none => rw [hg] at hp; simp at hp
    | some ob =>
      rw [hg] at hp
      cases ob with
      | observer => exact ⟨_, rfl, rfl⟩
      | _ => simp at hp
  obtain ⟨oa, ha', hka⟩ := hobs a ha
  obtain ⟨ob, hb', hkb⟩ := hobs b hb
  exact hone _ _ _ _ ha' hb' hka hkb

/-- **Step 2 (`THEORY.md` 1.15).** With no rod, redstone block or hard power and at most one
observer, at most one piston is powered at a power stage. -/
theorem card_powered_le_one {s : St}
    (hsteady : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneObs s) : s.poweredSet.card ≤ 1 :=
  (card_powered_le_pulses hsteady hhard).trans (card_pulses_le_one hone)

/-! ### Kind counts are kept -/

theorem turn_cls_card {c : Config} {cx cx' : Ctx} {pos : Pos} {P : Kind → Bool}
    (hP : P .arm = false) (hW : Wf cx.st) (h : pistonTurn c cx pos = .ok cx') :
    (cx'.st.cls P).card = (cx.st.cls P).card := by
  rcases turn_cases hW h with ⟨rfl, -⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR, -⟩ |
      ⟨d, st, an, k, next, hg, -, hget, -⟩ | ⟨d, st, an, hg, hget, -, hlp, hls⟩
  · rfl
  · exact congrArg Finset.card (cls_fail (P := P) hg)
  · exact (cls_ext_eq hP hW hg hS hR).1
  · exact congrArg Finset.card (cls_finish (P := P) hg hget)
  · exact (cls_retract_eq hP hW hg hget hlp hls).1

theorem tick_cls_card {c : Config} {o : TickOracle} {s s' : St} {P : Kind → Bool}
    (hP : P .arm = false) (hW : Wf s) (hL : ListsOK c s) (h : tick c o s = .ok s') :
    (s'.cls P).card = (s.cls P).card := by
  obtain ⟨cx', V, he, -, hQ, -⟩ := tick_inv hW hL h
    (fun cx _ => (cx.st.cls P).card = ((tickStart s).cls P).card) rfl
    (fun cx cx' V pos hI hQ _ ht => (turn_cls_card hP hI.base.wf ht).trans hQ)
  subst he
  rw [hQ, ts_cls hW]

theorem oneObs_of_card {s : St} (h : (s.cls isObsK).card ≤ 1) : OneObs s := by
  intro q q' b b' hb hb' hk hk'
  exact Finset.card_le_one.mp h q (St.mem_cls.mpr ⟨b, hb, by simp [isObsK, hk]⟩)
    q' (St.mem_cls.mpr ⟨b', hb', by simp [isObsK, hk']⟩)

/-! ### Step 5: the rear non-observer -/

/-- Some non-observer block (not an arm) has X at most `m`. -/
def Low (s : St) (m : Int) : Prop := ∃ q ∈ s.cls isNOK, q.x ≤ m

theorem Low.mono {s : St} {m m' : Int} (h : Low s m) (hm : m ≤ m') : Low s m' := by
  obtain ⟨q, hq, hx⟩ := h; exact ⟨q, hq, by omega⟩

/-- Non-observers in the list of a piston in state 3 (pulled in the tick that made the state). -/
def St.pullN (s : St) (p : Pos) : Nat := if p ∈ s.stateCells 3 then s.lcount isNOK p else 0

theorem mw_keep_occ {s : St} {S : List Pos} {dir : Dir} {o : Option Pos} (hM : MoveOK s S dir o)
    {q : Pos} {b : Block} (hq : s.get q = some b) (hqS : q ∉ S) : moveWorld s S dir q = some b := by
  unfold moveWorld
  rw [if_neg, if_neg hqS, hq]
  intro hm
  have := hM.2 _ hm (by rw [Pos.add_opp_add, hq]; rfl)
  rw [Pos.add_opp_add] at this
  exact hqS this

theorem piston_nok {s : St} {q : Pos} {d : Dir} {st an mv : Bool} {k : Fin 4}
    (h : s.get q = some (.piston d st an k mv)) : q ∈ s.cls isNOK :=
  St.mem_cls.mpr ⟨_, h, by simp [isNOK, Block.kind]⟩

/-- **The rear lemma, one turn.** At push limit 1, if a non-observer has X at most `m`, then after
the turn one has X at most `m` plus the non-observers the turning piston pulled. A push of a
non-observer forward leaves the non-observer pusher behind it. -/
theorem turn_low {c : Config} {cx cx' : Ctx} {pos : Pos} (hPL : c.pushLimit = 1) (hW : Wf cx.st)
    (h : pistonTurn c cx pos = .ok cx') {m : Int} (hlow : Low cx.st m) :
    Low cx'.st (m + cx'.st.pullN pos) := by
  obtain ⟨q0, hq0, hx⟩ := hlow
  obtain ⟨b0, hb0, hk0⟩ := St.mem_cls.mp hq0
  have hnn : m ≤ m + (cx'.st.pullN pos : Int) := by omega
  rcases turn_cases hW h with ⟨rfl, -⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR, -⟩ |
      ⟨d, st, an, k, next, hg, -, hget, -⟩ | ⟨d, st, an, hg, hget, -, hlp, hls⟩
  · exact Low.mono ⟨q0, hq0, hx⟩ hnn
  · refine Low.mono ⟨q0, ?_, hx⟩ hnn
    show q0 ∈ (cx.st.set pos _).cls isNOK
    rw [cls_fail hg]; exact hq0
  · have hpos' : cx'.st.get pos = some (.piston d st false 1 false) := by rw [hR.get]; simp
    have hM := discover_moveOK hS
    by_cases hq0S : q0 ∈ S
    · have hlen := discover_length_le hS
      rw [hPL] at hlen
      have hrf : q0 = pos.add d := by
        cases hf : cx.st.get (pos.add d) with
        | none => have := discover_empty hS hf; subst this; simp at hq0S
        | some _ =>
          have hfm := discover_first_mem hS (by rw [hf]; rfl)
          match S, hlen, hq0S, hfm with
          | [a], _, hrS, hfm => simp at hrS hfm; rw [hrS, hfm]
          | [], _, hrS, _ => simp at hrS
          | _ :: _ :: _, hlen, _, _ => simp at hlen
      by_cases hd : d = .px
      · subst hd
        refine Low.mono ⟨pos, piston_nok hpos', ?_⟩ hnn
        rw [hrf, Pos.add_x] at hx; simp [Dir.dx] at hx; omega
      · refine Low.mono ⟨q0.add d, St.mem_cls.mpr ⟨b0.startMoving, ?_, by simpa using hk0⟩, ?_⟩ hnn
        · rw [hR.get, hrf, if_neg (Pos.add2_ne_self pos d), if_neg (Pos.add_ne_self _ d),
            mw_dest (hrf ▸ hq0S), ← hrf, hb0]; rfl
        · rw [Pos.add_x]; cases d <;> simp_all [Dir.dx] <;> omega
    · by_cases hqp : q0 = pos
      · subst hqp; exact Low.mono ⟨q0, piston_nok hpos', hx⟩ hnn
      · have hqf : q0 ≠ pos.add d := by
          rintro rfl
          exact hq0S (discover_first_mem hS (by rw [hb0]; rfl))
        refine Low.mono ⟨q0, St.mem_cls.mpr ⟨b0, ?_, hk0⟩, hx⟩ hnn
        rw [hR.get, if_neg hqp, if_neg hqf]
        exact mw_keep_occ hM hb0 hq0S
  · refine Low.mono ⟨q0, ?_, hx⟩ hnn
    rw [cls_finish hg hget]; exact hq0
  · have hpos' : cx'.st.get pos = some (.piston d st an 3 false) := by rw [hget]; simp
    have harm := hW.arm_front pos d st an 2 false hg (Or.inr rfl)
    have hqf : q0 ≠ pos.add d := by
      rintro rfl; rw [harm] at hb0; cases hb0; simp [isNOK, Block.kind] at hk0
    have hrem : (cx.st.remove (pos.add d)).get q0 = some b0 := by
      rw [St.get_remove_ne (Ne.symm hqf), hb0]
    by_cases hq0P : q0 ∈ pulled c cx.st pos d st
    · have hne : q0.add d.opp ≠ pos := by
        intro e; apply hqf; rw [← e]; simp
      have hget' : cx'.st.get (q0.add d.opp) = some b0.startMoving := by
        rw [hget, if_neg hne, mw_dest hq0P, hrem]; rfl
      refine ⟨q0.add d.opp, St.mem_cls.mpr ⟨_, hget', by simpa using hk0⟩, ?_⟩
      by_cases hd : d = .nx
      · subst hd
        have h1 : 1 ≤ cx'.st.pullN pos := by
          have hs3 : pos ∈ cx'.st.stateCells 3 := St.mem_stateCells.mpr ⟨_, _, _, hpos'⟩
          unfold St.pullN; rw [if_pos hs3]
          obtain ⟨L, hL⟩ := hls (List.ne_nil_of_mem hq0P)
          have hlist : cx'.st.list pos = L := by
            simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hL]
          apply Finset.card_pos.mpr
          refine ⟨q0.add Dir.nx.opp, Finset.mem_filter.mpr
            ⟨St.mem_cls.mpr ⟨_, hget', by simpa using hk0⟩, ?_⟩⟩
          rw [hlist]
          exact (hlp L hL).mem_iff.mpr (List.mem_map.mpr ⟨q0, hq0P, rfl⟩)
        rw [Pos.add_x]; simp [Dir.opp, Dir.dx]; omega
      · rw [Pos.add_x]; cases d <;> simp_all [Dir.opp, Dir.dx] <;> omega
    · by_cases hqp : q0 = pos
      · subst hqp; exact Low.mono ⟨q0, piston_nok hpos', hx⟩ hnn
      · refine Low.mono ⟨q0, St.mem_cls.mpr ⟨b0, ?_, hk0⟩, hx⟩ hnn
        rw [hget, if_neg hqp]
        exact mw_keep_occ pulled_moveOK hrem hq0P

/-- Over the rest of the tick, an earlier piston's pulled count does not change. -/
theorem pullN_keep {c : Config} {cx cx' : Ctx} {pos p : Pos} (hW : Wf cx.st)
    (hE : TurnEffect c cx cx' pos) (hM : TurnMore cx cx' pos) (hne : p ≠ pos) :
    cx'.st.pullN p = cx.st.pullN p := by
  have h3 : p ∈ cx'.st.stateCells 3 ↔ p ∈ cx.st.stateCells 3 := by
    rw [St.mem_stateCells, St.mem_stateCells]
    constructor
    · rintro ⟨d, st, an, hg⟩
      exact ⟨d, st, an, ((hE.frozen_ne p hne d st an 3).mp ⟨by decide, hg⟩).2⟩
    · rintro ⟨d, st, an, hg⟩
      exact ⟨d, st, an, ((hE.frozen_ne p hne d st an 3).mpr ⟨by decide, hg⟩).2⟩
  have hl : cx'.st.list p = cx.st.list p := by
    simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hE.lists_ne p hne]
  have hc : cx'.st.lcount isNOK p = cx.st.lcount isNOK p := by
    unfold St.lcount
    congr 1
    ext q
    simp only [Finset.mem_filter, St.mem_cls, hl]
    constructor
    · rintro ⟨⟨b, hb, hk⟩, hq⟩
      obtain ⟨b1, hb1, hm1⟩ := list_cell_moving hW hq
      have hkeep := hM.keep q b1 hb1 hm1 (fun hq' => hne (list_cells_disjoint hW hq hq'))
      rw [hkeep] at hb; cases hb
      exact ⟨⟨_, hb1, hk⟩, hq⟩
    · rintro ⟨⟨b, hb, hk⟩, hq⟩
      obtain ⟨b1, hb1, hm1⟩ := list_cell_moving hW hq
      have hkeep := hM.keep q b1 hb1 hm1 (fun hq' => hne (list_cells_disjoint hW hq hq'))
      rw [hb] at hb1; cases hb1
      exact ⟨⟨_, hkeep, hk⟩, hq⟩
  unfold St.pullN
  by_cases hp3 : p ∈ cx.st.stateCells 3
  · rw [if_pos (h3.mpr hp3), if_pos hp3, hc]
  · rw [if_neg (fun h => hp3 (h3.mp h)), if_neg hp3]

/-- Non-observers in retraction lists (pistons in state 3). -/
def St.pullR (s : St) : Nat := ∑ p ∈ s.stateCells 3, s.lcount isNOK p

/-- **The rear lemma, one tick.** At push limit 1 the least X of the non-observers rises in a tick
by at most the number of non-observers in retraction lists afterwards. -/
theorem tick_low {c : Config} {o : TickOracle} {s s' : St} (hPL : c.pushLimit = 1) (hW : Wf s)
    (hL : ListsOK c s) (h : tick c o s = .ok s') {m : Int} (hlow : Low s m) :
    Low s' (m + s'.pullR) := by
  classical
  obtain ⟨cx', V, he, hI, hQ, -⟩ := tick_inv hW hL h
    (fun cx V => Low cx.st (m + ((V.map cx.st.pullN).sum : Nat)))
    (by simpa [Low, ts_cls hW] using hlow)
    (fun cx cx' V pos hI hQ hpos ht => by
      have hW1 := hI.base.wf
      obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := pos) hW1 hI.base.lok
      rw [ht] at h1; cases h1
      obtain ⟨cx2, h2, hM⟩ := turn_more (c := c) (pos := pos) hW1
      rw [ht] at h2; cases h2
      have hsum : V.map cx'.st.pullN = V.map cx.st.pullN := by
        apply List.map_congr_left
        intro p hp
        exact pullN_keep hW1 hE hM (fun e => hpos (e ▸ hp))
      have := turn_low hPL hW1 ht hQ
      simp only [List.map_append, List.sum_append, List.map_cons, List.map_nil, List.sum_cons,
        List.sum_nil, hsum]
      refine Low.mono this ?_
      push_cast; omega)
  subst he
  refine Low.mono hQ ?_
  have hV : (V.map cx'.st.pullN).sum = ∑ p ∈ V.toFinset, cx'.st.pullN p := by
    rw [List.sum_toFinset _ hI.base.nodup]
  have hle : ∑ p ∈ V.toFinset, cx'.st.pullN p ≤ cx'.st.pullR := by
    unfold St.pullN St.pullR
    rw [← Finset.sum_filter]
    apply Finset.sum_le_sum_of_subset
    intro p hp
    exact (Finset.mem_filter.mp hp).2
  have : ((V.map cx'.st.pullN).sum : Int) ≤ cx'.st.pullR := by rw [hV]; exact_mod_cast hle
  omega

/-! ### Step 4: counting -/

theorem sum_le_head (x : Nat → Nat) (T : Nat) :
    (Finset.range T).sum x ≤ x 0 + (Finset.range T).sum (fun t => x (t + 1)) := by
  have h1 := Finset.sum_range_succ x T
  have h2 := Finset.sum_range_succ' x T
  linarith

/-- **The count of `THEORY.md` 1.15, step 4**, on sequences: `a` extensions, `b`, `r` pistons in
states 2 and 3, `pu` pulses, `om` observer moves, `R` non-observer pulls. Every extension uses a
pulse of the tick before, every pulse an observer move before it, observer moves are pulls (they
share the retractions with the non-observer pulls), and retractions follow extensions. Then all
non-observer pulls of a run number at most `K + 2`. -/
theorem counting_one (K : Nat) (a b r pu om R : Nat → Nat)
    (h1 : ∀ t, a (t + 1) ≤ pu t) (h2 : ∀ t, pu (t + 1) ≤ om t)
    (h3 : ∀ t, R (t + 1) + om (t + 1) ≤ r (t + 1))
    (h4 : ∀ t, b (t + 1) + r (t + 1) ≤ a t + b t)
    (h0 : a 0 + b 0 ≤ K) (hpu : pu 0 ≤ 1) (hom : om 0 ≤ 1) (T : Nat) :
    (Finset.range T).sum (fun t => R (t + 1)) ≤ K + 2 := by
  have hc := chain_sum a b r h4 T
  have ha := sum_le_head a T
  have hpu' := sum_le_head pu T
  have hom' := sum_le_head om T
  have s1 : (Finset.range T).sum (fun t => a (t + 1)) ≤ (Finset.range T).sum pu :=
    Finset.sum_le_sum fun t _ => h1 t
  have s2 : (Finset.range T).sum (fun t => pu (t + 1)) ≤ (Finset.range T).sum om :=
    Finset.sum_le_sum fun t _ => h2 t
  have s3 : (Finset.range T).sum (fun t => R (t + 1)) +
      (Finset.range T).sum (fun t => om (t + 1)) ≤ (Finset.range T).sum (fun t => r (t + 1)) := by
    rw [← Finset.sum_add_distrib]; exact Finset.sum_le_sum fun t _ => h3 t
  omega

/-- Observer moves of a state are at most its observers. -/
theorem obsMoves_le {s : St} (hW : Wf s) : s.obsMoves ≤ (s.cls isObsK).card := by
  classical
  unfold St.obsMoves St.lcount
  rw [← Finset.card_biUnion]
  · apply Finset.card_le_card
    intro q hq
    obtain ⟨p, -, hq⟩ := Finset.mem_biUnion.mp hq
    exact (Finset.mem_filter.mp hq).1
  · intro p _ p' _ hne
    rw [Function.onFun, Finset.disjoint_left]
    intro q hq hq'
    exact hne (list_cells_disjoint hW (Finset.mem_filter.mp hq).2 (Finset.mem_filter.mp hq').2)

/-- Non-observer and observer cells of one list are at most its length. -/
theorem lcount_two_le (s : St) (p : Pos) :
    s.lcount isNOK p + s.lcount isObsK p ≤ (s.list p).length := by
  classical
  unfold St.lcount
  rw [← Finset.card_union_of_disjoint]
  · refine (Finset.card_le_card ?_).trans (List.toFinset_card_le _)
    intro q hq
    rcases Finset.mem_union.mp hq with h | h <;> exact List.mem_toFinset.mpr (Finset.mem_filter.mp h).2
  · rw [Finset.disjoint_left]
    intro q h1 h2
    obtain ⟨b, hb, hk⟩ := St.mem_cls.mp (Finset.mem_filter.mp h1).1
    obtain ⟨b', hb', hk'⟩ := St.mem_cls.mp (Finset.mem_filter.mp h2).1
    rw [hb] at hb'; cases hb'
    simp [isNOK, isObsK] at hk hk'
    exact hk.1 hk'

/-- After a token-free tick (step 3): non-observer pulls plus observer moves are at most the
retractions (each retraction list holds at most one block). -/
theorem pullR_obsMoves_le {c : Config} {s : St} (hPL : c.pushLimit = 1) (hW : Wf s)
    (hL : ListsOK c s)
    (h3 : ∀ p, HasState s p 1 → ∀ q ∈ s.list p, ∀ b, s.get q = some b → b.kind ≠ .observer) :
    s.pullR + s.obsMoves ≤ s.nState 3 := by
  classical
  have hom : s.obsMoves ≤ ∑ p ∈ s.stateCells 3, s.lcount isObsK p := by
    unfold St.obsMoves
    have hz : ∀ p ∈ s.lists.keys.toFinset, p ∉ s.stateCells 3 → s.lcount isObsK p = 0 := by
      intro p hp hp3
      rw [List.mem_toFinset, ExtTreeMap.mem_keys] at hp
      obtain ⟨L, hL'⟩ : ∃ L, s.lists[p]? = some L := by
        cases hh : s.lists[p]? with
        | some L => exact ⟨L, rfl⟩
        | none =>
          have := ExtTreeMap.mem_iff_isSome_getElem?.mp hp
          rw [hh] at this; simp at this
      obtain ⟨d, st, an, k, hk, h13⟩ := hW.list_owner p L hL'
      rcases h13 with h1 | h1
      · have hk1 : k = 1 := Fin.ext h1
        subst hk1
        unfold St.lcount
        rw [Finset.card_eq_zero, Finset.filter_eq_empty_iff]
        intro q hq hql
        obtain ⟨b, hb, hkb⟩ := St.mem_cls.mp hq
        exact h3 p ⟨d, st, an, hk⟩ q hql b hb (by simpa [isObsK] using hkb)
      · exact absurd (St.mem_stateCells.mpr ⟨d, st, an, (show k = 3 from Fin.ext h1) ▸ hk⟩) hp3
    calc ∑ p ∈ s.lists.keys.toFinset, s.lcount isObsK p
        = ∑ p ∈ s.lists.keys.toFinset.filter (· ∈ s.stateCells 3), s.lcount isObsK p := by
          rw [Finset.sum_filter]
          apply Finset.sum_congr rfl
          intro p hp
          split
          · rfl
          · rename_i hp3; exact hz p hp hp3
      _ ≤ ∑ p ∈ s.stateCells 3, s.lcount isObsK p := by
          apply Finset.sum_le_sum_of_subset
          intro p hp; exact (Finset.mem_filter.mp hp).2
  have hsum : ∑ p ∈ s.stateCells 3, (s.lcount isNOK p + s.lcount isObsK p) ≤
      ∑ _p ∈ s.stateCells 3, 1 := by
    apply Finset.sum_le_sum
    intro p _
    have := list_length_le hL p
    have := lcount_two_le s p
    omega
  rw [Finset.sum_add_distrib] at hsum
  simp only [Finset.sum_const, smul_eq_mul, mul_one] at hsum
  unfold St.pullR St.nState
  omega

/-! ### The run -/

/-- **Token-free run** (oracle `o`): every piston in state 1 after tick `t` (it extended in that
tick) is in the power set of tick `t`'s power stage. -/
def TokenFree (c : Config) (o : Oracle) (s : St) : Prop :=
  ∀ t p, HasState (stateAt c o s (t + 1)) p 1 → (powerStage (stateAt c o s t)).2.contains p = true

/-- **One observer is not enough at push limit 1 (`THEORY.md` 1.15).** At push limit 1, from a
well-formed observer-powered state (`ObsPowered`) with at most one observer, along a token-free
run, if a non-observer block has X at most `m` at the start, then at every time one has X at most
`m + K + 2` (`K` = pistons). -/
theorem pl1_one_obs {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1) (hW : Wf s)
    (hL : ListsOK c s) (hO : ObsPowered s) (hone : (s.cls isObsK).card ≤ 1)
    (htf : TokenFree c o s) {m : Int} (hm : Low s m) (t : Nat) :
    Low (stateAt c o s t) (m + (s.cls isPK).card + 2) := by
  set K := (s.cls isPK).card
  have hspec := stateAt_spec (o := o) hW hL
  have hR2 := stateAt_tick (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  have hKc : ∀ i, ((stateAt c o s i).cls isPK).card = K := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(hR2 i).kc, ih]
  have hOc : ∀ i, ((stateAt c o s i).cls isObsK).card ≤ 1 := by
    intro i
    induction i with
    | zero => exact hone
    | succ i ih =>
      rw [tick_cls_card (by decide) (hspec i).2.1 (hspec i).2.2.1 (htk i)]; exact ih
  have hsteady := hO.steady hW hL
  have hhard := hO.hard hW hL
  -- step 3 at every tick
  have hno : ∀ i, ∀ p, HasState (stateAt c o s (i + 1)) p 1 → ∀ q ∈ (stateAt c o s (i + 1)).list p,
      ∀ b, (stateAt c o s (i + 1)).get q = some b → b.kind ≠ .observer := fun i =>
    tick_no_obs_push hPL (hspec i).2.1 (hspec i).2.2.1 (hsteady o i) (hhard o i)
      (oneObs_of_card (hOc i)) (htk i) (htf i)
  -- the rear lemma along the run
  have hlow : ∀ T, Low (stateAt c o s T)
      (m + ((Finset.range T).sum fun i => (stateAt c o s (i + 1)).pullR : Nat)) := by
    intro T
    induction T with
    | zero => simp only [Finset.range_zero, Finset.sum_empty, Nat.cast_zero, add_zero]; exact hm
    | succ T ih =>
      have := tick_low hPL (hspec T).2.1 (hspec T).2.2.1 (htk T) ih
      refine Low.mono this ?_
      rw [Finset.sum_range_succ]; push_cast; omega
  -- the count
  have hcount := counting_one K (fun i => (stateAt c o s i).nState 1)
    (fun i => (stateAt c o s i).nState 2) (fun i => (stateAt c o s i).nState 3)
    (fun i => (stateAt c o s i).pulses.card) (fun i => (stateAt c o s i).obsMoves)
    (fun i => (stateAt c o s i).pullR)
    (fun i => by
      -- token-free: the new extensions are powered pistons
      have hsub : (stateAt c o s (i + 1)).stateCells 1 ⊆ (stateAt c o s i).poweredSet := by
        intro p hp
        have hpw := htf i p (St.mem_stateCells.mp hp)
        obtain ⟨d, st, an, k, hg⟩ := powerStage_pw_piston hpw
        exact Finset.mem_filter.mpr ⟨St.mem_body.mpr ⟨_, hg, by simp [Block.kind]⟩,
          powerStage_pw_powered hpw⟩
      exact (Finset.card_le_card hsub).trans (card_powered_le_pulses (hsteady o i) (hhard o i)))
    (fun i => pulses_le_obsMoves (hspec i).2.1 (hspec i).2.2.1 (htk i))
    (fun i => pullR_obsMoves_le hPL (hspec (i + 1)).2.1 (hspec (i + 1)).2.2.1 (hno i))
    (fun i => (hR2 i).hi)
    (by have := pistons_partition hW (s := s); simp only [stateAt]; omega)
    (by simpa [stateAt] using card_pulses_le_one (oneObs_of_card hone))
    (by simpa [stateAt] using (obsMoves_le hW).trans hone) t
  refine Low.mono (hlow t) ?_
  have h' : (((Finset.range t).sum fun i => (stateAt c o s (i + 1)).pullR : Nat) : Int) ≤
      (K : Int) + 2 := by exact_mod_cast hcount
  omega

theorem cls_nok_body {s : St} {q : Pos} (h : q ∈ s.cls isNOK) : q ∈ s.body := by
  obtain ⟨b, hb, hk⟩ := St.mem_cls.mp h
  exact St.mem_body.mpr ⟨b, hb, by intro e; simp [isNOK, e] at hk⟩

/-- **Speed 0 along a token-free run.** Under the hypotheses of `pl1_one_obs`, with some
non-observer block, the run never advances by more than a constant. -/
theorem pl1_one_obs_adv {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1) (hW : Wf s)
    (hL : ListsOK c s) (hO : ObsPowered s) (hone : (s.cls isObsK).card ≤ 1)
    (hnok : (s.cls isNOK).Nonempty) (htf : TokenFree c o s) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  obtain ⟨q, hq⟩ := hnok
  have hN : 0 < s.N := Finset.card_pos.mpr ⟨q, cls_nok_body hq⟩
  obtain ⟨x0, hx0⟩ := minX_some_of_body hN
  refine ⟨q.x + (s.cls isPK).card + 2 - x0, ?_⟩
  rintro t d ⟨s', x, x', hrun, hx, hx', hd⟩
  rw [hx0] at hx; cases hx
  have hs' : s' = stateAt c o s t := by
    have := (stateAt_spec (o := o) hW hL t).1
    rw [hrun] at this; cases this; rfl
  subst hs'
  obtain ⟨r, hr, hrx⟩ := pl1_one_obs hPL hW hL hO hone htf ⟨q, hq, _root_.le_refl _⟩ t
  have := keys_x_ge hx' (cls_nok_body hr)
  have h1 : (x' : ℚ) ≤ q.x + (s.cls isPK).card + 2 := by exact_mod_cast this.trans hrx
  linarith

/-- **No flight with one observer at push limit 1**, when every run is token-free:
`AlwaysAtMost c s 0`. -/
theorem pl1_one_obs_speed {c : Config} {s : St} (hPL : c.pushLimit = 1) (hW : Wf s)
    (hL : ListsOK c s) (hO : ObsPowered s) (hone : (s.cls isObsK).card ≤ 1)
    (hnok : (s.cls isNOK).Nonempty) (htf : ∀ o, TokenFree c o s) : AlwaysAtMost c s 0 := by
  obtain ⟨q, hq⟩ := hnok
  have hN : 0 < s.N := Finset.card_pos.mpr ⟨q, cls_nok_body hq⟩
  obtain ⟨x0, hx0⟩ := minX_some_of_body hN
  refine ⟨q.x + (s.cls isPK).card + 2 - x0, ?_⟩
  rintro o t d ⟨s', x, x', hrun, hx, hx', hd⟩
  rw [hx0] at hx; cases hx
  have hs' : s' = stateAt c o s t := by
    have := (stateAt_spec (o := o) hW hL t).1
    rw [hrun] at this; cases this; rfl
  subst hs'
  obtain ⟨r, hr, hrx⟩ := pl1_one_obs hPL hW hL hO hone (htf o) ⟨q, hq, _root_.le_refl _⟩ t
  have := keys_x_ge hx' (cls_nok_body hr)
  have h1 : (x' : ℚ) ≤ q.x + (s.cls isPK).card + 2 := by exact_mod_cast this.trans hrx
  simp only [zero_div, zero_mul, zero_add]
  linarith

/-! ### Token-free ticks from calm tick starts -/

/-- No angry piston (moving or not). -/
def NoAngry (s : St) : Prop := ∀ p d st k mv, s.get p ≠ some (.piston d st true k mv)

/-- Within a tick: unvisited nonmoving pistons are calm, every visited piston in state 1 is in the
power set, and the context's power cache is part of the power set. -/
def CalmInv (pw : ExtTreeSet Pos) (cx : Ctx) (V : List Pos) : Prop :=
  (∀ q, q ∉ V → ∀ d st an k, cx.st.get q = some (.piston d st an k false) → an = false) ∧
  (∀ p ∈ V, HasState cx.st p 1 → pw.contains p = true) ∧
  (∀ q, cx.powered.contains q = true → pw.contains q = true)

theorem calmInv_step {c : Config} {s0 : St} {pw : ExtTreeSet Pos} {cx cx' : Ctx} {V : List Pos}
    {pos : Pos} (hna : NoAngry s0) (hI : TickInv2 c s0 pw cx V) (hC : CalmInv pw cx V)
    (hpos : pos ∉ V) (h : pistonTurn c cx pos = .ok cx') : CalmInv pw cx' (V ++ [pos]) := by
  have hW := hI.base.wf
  obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := pos) hW hI.base.lok
  rw [h] at h1; cases h1
  obtain ⟨hA, hB, hP⟩ := hC
  have hcases := turn_cases hW h
  refine ⟨?_, ?_, fun q hq => hP q (hE.powered q hq)⟩
  · intro q hq d st an k hg
    have hqV : q ∉ V := fun h' => hq (List.mem_append_left _ h')
    have hqp : q ≠ pos := fun e => hq (by simp [e])
    rcases hcases with ⟨rfl, -⟩ | ⟨d', st', an', hg', rfl⟩ | ⟨d', st', an', S, hg', hS, hR, -⟩ |
        ⟨d', st', an', k', next, hg', -, hget, -⟩ | ⟨d', st', an', hg', hget, -, -, -⟩
    · exact hA q hqV d st an k hg
    · change (cx.st.set pos _).get q = _ at hg
      rw [St.get_set_ne (Ne.symm hqp)] at hg
      exact hA q hqV d st an k hg
    · rw [hR.get, if_neg hqp] at hg
      split at hg
      · cases hg
      · rcases mw_cases (discover_moveOK hS) hg with ⟨h1, -, -⟩ | ⟨b0, -, -, -, he⟩
        · exact hA q hqV d st an k h1
        · have := congrArg Block.moving he; rw [Block.startMoving_moving] at this; cases this
    · rw [hget, if_neg hqp] at hg
      split at hg
      · rename_i hql
        have hc := hI.cells_unv pos hpos q hql
        cases h1 : cx.st.get q with
        | none => rw [h1] at hg; cases hg
        | some b1 =>
          rw [h1] at hg
          rw [hc] at h1
          cases b1 with
          | piston d1 st1 an1 k1 mv1 =>
            have han : an1 = an := by
              simp [Block.finished, Block.withMoving] at hg; exact hg.2.2.1
            subst han
            cases an1
            · rfl
            · exact absurd h1 (hna q d1 st1 k1 mv1)
          | observer => simp [Block.finished] at hg
          | plain kk m => cases kk <;> simp [Block.finished, Block.withMoving] at hg
          | rod => simp [Block.finished, Block.withMoving] at hg
      · exact hA q hqV d st an k hg
    · rw [hget, if_neg hqp] at hg
      rcases mw_cases pulled_moveOK hg with ⟨h1, -, -⟩ | ⟨b0, -, -, -, he⟩
      · rw [St.get_remove] at h1
        split at h1
        · cases h1
        · exact hA q hqV d st an k h1
      · have := congrArg Block.moving he; rw [Block.startMoving_moving] at this; cases this
  · intro p hp h1p
    rcases List.mem_append.mp hp with hpV | hpP
    · have hne : p ≠ pos := fun e => hpos (e ▸ hpV)
      obtain ⟨d, st, an, hg⟩ := h1p
      exact hB p hpV ⟨d, st, an, ((hE.frozen_ne p hne d st an 1).mp ⟨by decide, hg⟩).2⟩
    · simp at hpP; subst hpP
      rcases hcases with ⟨rfl, hk⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR, hfire⟩ |
          ⟨d, st, an, k, next, hg, hkn, hget, -⟩ | ⟨d, st, an, hg, hget, -, -, -⟩
      · obtain ⟨d, st, an, hg⟩ := h1p
        rcases hk d st an 1 hg with h | h <;> simp at h
      · obtain ⟨d', st', an', hg'⟩ := h1p
        change (cx.st.set p _).get p = _ at hg'
        rw [St.get_set] at hg'; simp at hg'
      · have han := hA p hpos d st an 0 hg
        subst han
        simp only [Bool.or_false] at hfire
        exact hP p hfire
      · obtain ⟨d', st', an', hg'⟩ := h1p
        rw [hget, if_pos rfl] at hg'
        simp only [Option.some.injEq, Block.piston.injEq] at hg'
        obtain ⟨-, -, -, hn, -⟩ := hg'
        subst hn
        rcases hkn with ⟨-, h2⟩ | ⟨-, h2⟩ <;> simp at h2
      · obtain ⟨d', st', an', hg'⟩ := h1p
        rw [hget, if_pos rfl] at hg'; simp at hg'

/-- **A tick from a calm tick start is token-free**: if no piston is angry after the power stage
and angry clearing, every piston that extends in the tick is in the power set. (Anger is set only
by a failed extension in the piston's own turn, a piston has at most one turn per tick, and a
moved piston is moving and gets no turn.) -/
theorem tick_tokenFree {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (hna : NoAngry (tickStart s)) (h : tick c o s = .ok s') :
    ∀ p, HasState s' p 1 → (powerStage s).2.contains p = true := by
  obtain ⟨cx', V, he, hI, ⟨-, hB, -⟩, hvis⟩ := tick_inv hW hL h
    (fun cx V => CalmInv (powerStage s).2 cx V)
    ⟨fun q _ d st an k hg => by
        cases an
        · rfl
        · exact absurd hg (hna q d st k false),
     fun p hp => by simp at hp, fun q hq => hq⟩
    (fun cx cx' V pos hI hQ hpos ht => calmInv_step hna hI hQ hpos ht)
  subst he
  intro p h1
  have hpV : p ∈ V := by
    by_contra hpV
    obtain ⟨d, st, an, hg⟩ := h1
    have := (hI.base.frozen p hpV d st an 1).mp ⟨by decide, hg⟩
    exact hpV (hvis p ⟨d, st, an, 1, this⟩)
  exact hB p hpV h1

/-- A run whose tick starts are all calm is token-free. -/
theorem tokenFree_of_noAngry {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (hna : ∀ t, NoAngry (tickStart (stateAt c o s t))) : TokenFree c o s := fun t =>
  tick_tokenFree (stateAt_spec (o := o) hW hL t).2.1 (stateAt_spec (o := o) hW hL t).2.2.1
    (hna t) (tick_stateAt hW hL t)

/-- `pl1_one_obs_adv` with calm tick starts in place of the token-free hypothesis. -/
theorem pl1_one_obs_adv_calm {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hO : ObsPowered s) (hone : (s.cls isObsK).card ≤ 1)
    (hnok : (s.cls isNOK).Nonempty) (hna : ∀ t, NoAngry (tickStart (stateAt c o s t))) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C :=
  pl1_one_obs_adv hPL hW hL hO hone hnok (tokenFree_of_noAngry hW hL hna)

/-- `pl1_one_obs_speed` with calm tick starts in place of the token-free hypothesis. -/
theorem pl1_one_obs_speed_calm {c : Config} {s : St} (hPL : c.pushLimit = 1) (hW : Wf s)
    (hL : ListsOK c s) (hO : ObsPowered s) (hone : (s.cls isObsK).card ≤ 1)
    (hnok : (s.cls isNOK).Nonempty)
    (hna : ∀ o t, NoAngry (tickStart (stateAt c o s t))) : AlwaysAtMost c s 0 :=
  pl1_one_obs_speed hPL hW hL hO hone hnok fun o => tokenFree_of_noAngry hW hL (hna o)

end FF
