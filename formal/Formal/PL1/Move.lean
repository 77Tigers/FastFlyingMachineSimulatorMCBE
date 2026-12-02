/-
The push limit 1 move law, for pistons facing any direction.

At push limit 1 one piston turn either moves no block (arms aside: only piston states, arms and
power bits change) or moves exactly one block `r` one step along some direction `e` into a cell
without a block, and then either
* (push) the piston just behind `r` (at `r - e`) faces `e` and is extending (state 0), or
* (pull) the sticky piston two cells ahead of `r` (at `r + 2e`) faces `-e` and is retracting
  (state 2).
Every other cell keeps whether it holds a block, and its block keeps its kind and facing
(`turn_step1`). Unlike `PL1/Turn.lean` this needs no assumption on the facings, so it covers
sideways pistons and the blocks they move between rows.
-/
import Formal.PL1.NoFlyer

namespace FF

open Std

/-- No block moved: every cell keeps whether it holds a block (arms not counted) and what block. -/
def Same (s s' : St) : Prop :=
  ∀ q, (q ∈ s'.body ↔ q ∈ s.body) ∧ (q ∈ s.body → (s'.get q).map Block.sig = (s.get q).map Block.sig)

/-- The extending piston just behind `r`, facing `e`. -/
def Pusher (s : St) (r : Pos) (e : Dir) : Prop :=
  ∃ st an, s.get (r.add e.opp) = some (.piston e st an 0 false)

/-- The retracting sticky piston two cells ahead of `r` along `e`, facing back (`-e`). -/
def Puller (s : St) (r : Pos) (e : Dir) : Prop :=
  ∃ an, s.get ((r.add e).add e) = some (.piston e.opp true an 2 false)

/-- Exactly the block at `r` moved one step along `e`, by a pusher or a puller. -/
structure OneMove (s s' : St) (r : Pos) (e : Dir) : Prop where
  src : r ∈ s.body
  dst : r.add e ∉ s.body
  src' : r ∉ s'.body
  sig : (s'.get (r.add e)).map Block.sig = (s.get r).map Block.sig
  others : ∀ q, q ≠ r → q ≠ r.add e →
    (q ∈ s'.body ↔ q ∈ s.body) ∧ (q ∈ s.body → (s'.get q).map Block.sig = (s.get q).map Block.sig)
  mover : Pusher s r e ∨ Puller s r e

/-- One step at push limit 1: nothing moved, or one block moved one cell. -/
def Step1 (s s' : St) : Prop := Same s s' ∨ ∃ r e, OneMove s s' r e

theorem Pos.add2_ne_self (p : Pos) (d : Dir) : (p.add d).add d ≠ p := by
  intro h
  have hx := congrArg Pos.x h
  have hy := congrArg Pos.y h
  have hz := congrArg Pos.z h
  cases d <;> simp [Pos.add, Dir.dx, Dir.dy, Dir.dz] at hx hy hz <;> omega

theorem same_of_sig {s s' : St} (hs : ∀ q, (s'.get q).map Block.sig = (s.get q).map Block.sig) :
    Same s s' := fun q => ⟨body_iff_of_sig (hs q), fun _ => hs q⟩

/-- Only the cell `a`, holding no block before and after, may change. -/
theorem same_of_sig_off {s s' : St} (a : Pos) (ha : a ∉ s.body) (ha' : a ∉ s'.body)
    (hs : ∀ q, q ≠ a → (s'.get q).map Block.sig = (s.get q).map Block.sig) : Same s s' := by
  intro q
  by_cases h : q = a
  · subst h; exact ⟨⟨fun h => absurd h ha', fun h => absurd h ha⟩, fun h => absurd h ha⟩
  · exact ⟨body_iff_of_sig (hs q h), fun _ => hs q h⟩

section
variable {c : Config} {cx cx' : Ctx} {pos : Pos} {d : Dir} {st an : Bool}

theorem step1_ext {S : List Pos} (hPL : c.pushLimit = 1)
    (hb : cx.st.get pos = some (.piston d st an 0 false))
    (hS : discover c cx.st (pos.add d) d (some pos) false = some S)
    (hR : ExtResult cx cx' pos d st S) : Step1 cx.st cx'.st := by
  have hlen := discover_length_le hS
  rw [hPL] at hlen
  have hpd : pos.add d ≠ pos := Pos.add_ne_self pos d
  have hpos' : cx'.st.get pos = some (.piston d st false 1 false) := by rw [hR.get]; simp
  have hsigpos : (cx'.st.get pos).map Block.sig = (cx.st.get pos).map Block.sig := by
    rw [hpos', hb]; rfl
  have harm' : cx'.st.get (pos.add d) = some (.plain .arm false) := by
    rw [hR.get, if_neg hpd]; simp
  match S, hS, hR, hlen with
  | [], hS, hR, _ =>
    left
    have hf : cx.st.get (pos.add d) = none := by
      cases h : cx.st.get (pos.add d) with
      | none => rfl
      | some _ => have := discover_first_mem hS (by rw [h]; rfl); simp at this
    refine same_of_sig_off (pos.add d) (not_body_of_none hf) (not_body_of_arm harm') ?_
    intro q hq
    by_cases hqp : q = pos
    · subst hqp; exact hsigpos
    · rw [hR.get, if_neg hqp, if_neg hq]; simp [moveWorld]
  | [r], hS, hR, _ =>
    right
    have hM := discover_moveOK hS
    have hr : r = pos.add d := by
      cases h : cx.st.get (pos.add d) with
      | none => have := discover_empty hS h; simp at this
      | some _ =>
        have := discover_first_mem hS (by rw [h]; rfl)
        simp at this; exact this.symm
    have hdest : cx.st.get (r.add d) = none := by
      cases h : cx.st.get (r.add d) with
      | none => rfl
      | some _ =>
        have := hM.2 r (by simp) (by rw [h]; rfl)
        simp at this; exact absurd this (Pos.add_ne_self r d)
    obtain ⟨br, hbr, hir⟩ := discover_mem hS (show r ∈ [r] by simp)
    have hrB : r ∈ cx.st.body :=
      St.mem_body.mpr ⟨br, hbr, by simpa [isNonArm] using immovable_arm hir⟩
    have hr'p : r.add d ≠ pos := by rw [hr]; exact Pos.add2_ne_self pos d
    have hr'r : r.add d ≠ pos.add d := by rw [← hr]; exact Pos.add_ne_self r d
    refine ⟨r, d, hrB, not_body_of_none hdest, by rw [hr]; exact not_body_of_arm harm', ?_, ?_, ?_⟩
    · rw [hR.get, if_neg hr'p, if_neg hr'r, mw_dest (by simp), hbr]
      simp [Block.sig_startMoving]
    · intro q hq1 hq2
      by_cases hqp : q = pos
      · subst hqp
        exact ⟨body_iff_of_sig hsigpos, fun _ => hsigpos⟩
      · have e : cx'.st.get q = cx.st.get q := by
          rw [hR.get, if_neg hqp, if_neg (by rw [← hr]; exact hq1)]
          unfold moveWorld
          rw [if_neg, if_neg (by simpa using hq1)]
          intro h
          simp at h
          apply hq2; rw [← h]; simp
        have hs : (cx'.st.get q).map Block.sig = (cx.st.get q).map Block.sig := by rw [e]
        exact ⟨body_iff_of_sig hs, fun _ => hs⟩
    · left
      refine ⟨st, an, ?_⟩
      rw [hr, Pos.add_add_opp]; exact hb
  | _ :: _ :: _, _, _, hlen => simp at hlen

theorem step1_retract (hPL : c.pushLimit = 1) (hW : Wf cx.st)
    (hb : cx.st.get pos = some (.piston d st an 2 false))
    (hget : ∀ q, cx'.st.get q =
      if q = pos then some (.piston d st an 3 false)
      else moveWorld (cx.st.remove (pos.add d)) (pulled c cx.st pos d st) d.opp q) :
    Step1 cx.st cx'.st := by
  have harm := hW.arm_front pos d st an 2 false hb (Or.inr rfl)
  have hpd : pos.add d ≠ pos := Pos.add_ne_self pos d
  have hlen := (pulled_length (c := c) (cx := cx) (pos := pos) (d := d) (st := st)).1
  rw [hPL] at hlen
  have hsigpos : (cx'.st.get pos).map Block.sig = (cx.st.get pos).map Block.sig := by
    rw [hget, if_pos rfl, hb]; rfl
  have hW1 : ∀ q, q ≠ pos.add d → (cx.st.remove (pos.add d)).get q = cx.st.get q :=
    fun q hq => St.get_remove_ne (Ne.symm hq)
  rcases hP : pulled c cx.st pos d st with _ | ⟨r, _ | ⟨r2, rest⟩⟩
  · -- nothing pulled
    left
    have harm' : cx'.st.get (pos.add d) = none := by
      rw [hget, if_neg hpd, hP]; simp [moveWorld]
    refine same_of_sig_off (pos.add d) (not_body_of_arm harm) (not_body_of_none harm') ?_
    intro q hq
    by_cases hqp : q = pos
    · subst hqp; exact hsigpos
    · rw [hget, if_neg hqp, hP]; simp [moveWorld, hW1 q hq]
  · -- one block pulled
    right
    have hst : st = true := by
      cases st
      · simp [pulled] at hP
      · rfl
    have hdisc : discover c (cx.st.remove (pos.add d)) ((pos.add d).add d) d.opp (some pos) true =
        some [r] := by
      rcases pulled_cases (c := c) (cx := cx) (pos := pos) (d := d) (st := st) with h | h
      · rw [hP] at h; cases h
      · rw [hP] at h; exact h
    have hr : r = (pos.add d).add d := by
      cases h : (cx.st.remove (pos.add d)).get ((pos.add d).add d) with
      | none => have := discover_empty hdisc h; simp at this
      | some _ =>
        have := discover_first_mem hdisc (by rw [h]; rfl)
        simp at this; exact this.symm
    have hrf : r ≠ pos.add d := by rw [hr]; exact Pos.add_ne_self _ d
    have hrp : r ≠ pos := by rw [hr]; exact Pos.add2_ne_self pos d
    obtain ⟨br, hbr, hir⟩ := discover_mem hdisc (show r ∈ [r] by simp)
    rw [hW1 r hrf] at hbr
    have hrB : r ∈ cx.st.body :=
      St.mem_body.mpr ⟨br, hbr, by simpa [isNonArm] using immovable_arm hir⟩
    have hr' : r.add d.opp = pos.add d := by rw [hr]; simp
    refine ⟨r, d.opp, hrB, by rw [hr']; exact not_body_of_arm harm, ?_, ?_, ?_, ?_⟩
    · rw [St.mem_body]
      rintro ⟨b, hb', -⟩
      rw [hget, if_neg hrp, hP] at hb'
      unfold moveWorld at hb'
      rw [if_neg (by simp; exact Pos.add_ne_self r d), if_pos (by simp)] at hb'
      cases hb'
    · rw [hget, if_neg (by rw [hr']; exact hpd), hP, mw_dest (by simp), hW1 r hrf, hbr]
      simp [Block.sig_startMoving]
    · intro q hq1 hq2
      by_cases hqp : q = pos
      · subst hqp
        exact ⟨body_iff_of_sig hsigpos, fun _ => hsigpos⟩
      · have hqf : q ≠ pos.add d := by rw [← hr']; exact hq2
        have e : cx'.st.get q = cx.st.get q := by
          rw [hget, if_neg hqp, hP]
          unfold moveWorld
          rw [if_neg, if_neg (by simpa using hq1), hW1 q hqf]
          intro h
          simp at h
          apply hqf
          have := congrArg (fun p => p.add d.opp) h
          simp at this
          rw [this, hr]; simp
        have hs : (cx'.st.get q).map Block.sig = (cx.st.get q).map Block.sig := by rw [e]
        exact ⟨body_iff_of_sig hs, fun _ => hs⟩
    · right
      subst hst
      refine ⟨an, ?_⟩
      rw [hr', Dir.opp_opp, Pos.add_add_opp]; exact hb
  · rw [hP] at hlen; simp at hlen

theorem same_set_piston {k k' : Fin 4} {an' : Bool}
    (hb : cx.st.get pos = some (.piston d st an k false)) :
    Same cx.st (cx.st.set pos (.piston d st an' k' false)) := by
  refine same_of_sig fun q => ?_
  rw [St.get_set]
  split
  · rename_i h; subst h; rw [hb]; rfl
  · rfl

theorem same_finish {k next : Fin 4} (hb : cx.st.get pos = some (.piston d st an k false))
    (hget : ∀ q, cx'.st.get q =
      if q = pos then some (.piston d st an next false)
      else if q ∈ cx.st.list pos then (cx.st.get q).map Block.finished else cx.st.get q) :
    Same cx.st cx'.st := by
  refine same_of_sig fun q => ?_
  rw [hget]
  split
  · rename_i h; subst h; rw [hb]; rfl
  · split
    · rw [Option.map_map]
      congr 1
      funext b
      simp [Block.sig_finished]
    · rfl

/-- **The push limit 1 move law.** One piston turn moves at most one block, one cell, and a
moved block was pushed by the extending piston just behind it or pulled by the retracting sticky
piston two cells ahead of it. Any facings. -/
theorem turn_step1 (hPL : c.pushLimit = 1) (hW : Wf cx.st)
    (h : pistonTurn c cx pos = .ok cx') : Step1 cx.st cx'.st := by
  have hid : cx' = cx → Step1 cx.st cx'.st :=
    fun e => e ▸ Or.inl (same_of_sig fun _ => rfl)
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
              exact Or.inl (same_set_piston hg)
            | some S =>
              obtain ⟨cx1, h1, hR, -⟩ := ext_result hW hg hfire hS
              rw [h1] at h; cases h
              exact step1_ext hPL hg hS hR
          · apply hid
            unfold pistonTurn at h; rw [hg] at h
            simp only [Fin.val_zero] at h
            rw [if_neg hfire] at h; cases h; rfl
        · obtain rfl : k = 1 := Fin.ext hk
          obtain ⟨cx1, h1, h2, -⟩ := finish_spec (c := c) (next := 2) hW hg (Or.inl rfl) rfl
          rw [h1] at h; cases h
          exact Or.inl (same_finish hg h2)
        · obtain rfl : k = 2 := Fin.ext hk
          by_cases hpw : cx.powered.contains pos = true
          · apply hid
            unfold pistonTurn at h; rw [hg] at h
            simp only [show (2 : Fin 4).val = 2 from rfl, hpw, ite_true] at h
            cases h; rfl
          · obtain ⟨cx1, h1, h2, -⟩ := retract_spec (c := c) hW hg (Bool.eq_false_iff.mpr hpw)
            rw [h1] at h; cases h
            exact step1_retract hPL hW hg h2
        · obtain rfl : k = 3 := Fin.ext hk
          obtain ⟨cx1, h1, h2, -⟩ := finish_spec (c := c) (next := 0) hW hg (Or.inr rfl) rfl
          rw [h1] at h; cases h
          exact Or.inl (same_finish hg h2)
    | _ => apply hid; unfold pistonTurn at h; rw [hg] at h; cases h; rfl

end


/-! ### Whole ticks and runs -/

/-- Any number of push limit 1 steps. -/
abbrev Steps1 : St → St → Prop := Relation.ReflTransGen Step1

theorem same_tickStart {s : St} : Same s (tickStart s) := by
  refine same_of_sig fun q => ?_
  rw [tickStart_get, Option.map_map]
  congr 1
  funext b
  exact BitsOnly.sig (comp_bits (calmAt_bits _ q) unpulse_bits) b

section
variable {c : Config}

theorem turns_steps1 (hPL : c.pushLimit = 1) : ∀ (ps : List Pos) (cx cx' : Ctx), Wf cx.st →
    ListsOK c cx.st → ps.foldlM (pistonTurn c) cx = .ok cx' →
    Steps1 cx.st cx'.st ∧ Wf cx'.st ∧ ListsOK c cx'.st
  | [], cx, cx', hW, hL, h => by cases h; exact ⟨Relation.ReflTransGen.refl, hW, hL⟩
  | p :: ps, cx, cx', hW, hL, h => by
    obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := p) hW hL
    rw [List.foldlM_cons, h1] at h
    have hs1 := turn_step1 hPL hW h1
    obtain ⟨hr, hW', hL'⟩ := turns_steps1 hPL ps cx1 cx' hE.wf hE.lok h
    exact ⟨Relation.ReflTransGen.head hs1 hr, hW', hL'⟩

theorem chunks_steps1 (hPL : c.pushLimit = 1) (o : TickOracle) :
    ∀ (order : List Chunk) (cx cx' : Ctx), Wf cx.st → ListsOK c cx.st →
    order.foldlM (fun cx ch =>
      (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx = .ok cx' →
    Steps1 cx.st cx'.st ∧ Wf cx'.st ∧ ListsOK c cx'.st
  | [], cx, cx', hW, hL, h => by cases h; exact ⟨Relation.ReflTransGen.refl, hW, hL⟩
  | ch :: order, cx, cx', hW, hL, h => by
    rw [List.foldlM_cons] at h
    cases hf : (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx with
    | error e => rw [hf] at h; cases h
    | ok cx1 =>
      rw [hf] at h
      obtain ⟨hr1, hW1, hL1⟩ := turns_steps1 hPL _ cx cx1 hW hL hf
      obtain ⟨hr, hW', hL'⟩ := chunks_steps1 hPL o order cx1 cx' hW1 hL1 h
      exact ⟨hr1.trans hr, hW', hL'⟩

theorem tick_steps1 (hPL : c.pushLimit = 1) {o : TickOracle} {s s' : St} (hW : Wf s)
    (hL : ListsOK c s) (h : tick c o s = .ok s') : Steps1 s s' := by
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
    obtain ⟨hr, -, -⟩ := chunks_steps1 hPL o order ⟨s0, pw⟩ cx' hW0 hL0 hfold
    exact Relation.ReflTransGen.head (Or.inl same_tickStart) hr

/-- **The move law over a whole run**: at push limit 1, under every update order, the state at
any time is reached from the start by single-block, single-cell moves, each made by the pusher
just behind the block or the sticky puller two cells ahead of it, whatever the facings. -/
theorem stateAt_steps1 (hPL : c.pushLimit = 1) {o : Oracle} {s : St} (hW : Wf s)
    (hL : ListsOK c s) : ∀ t, Steps1 s (stateAt c o s t) := by
  intro t
  induction t with
  | zero => exact Relation.ReflTransGen.refl
  | succ t ih =>
    obtain ⟨-, hWt, hLt, -⟩ := stateAt_spec (o := o) hW hL t
    obtain ⟨s', h, -⟩ := tick_spec hWt hLt (o t)
    have he : stateAt c o s (t + 1) = s' := by simp [stateAt, h]
    rw [he]
    exact ih.trans (tick_steps1 hPL hWt hLt h)

end

/-- At push limit 1 a block moves forward (`+X`) only when the extending `+X` piston just behind
it pushes it or the retracting sticky `-X` piston two cells ahead pulls it: sideways pistons
included. -/
theorem OneMove.forward {s s' : St} {r : Pos} (h : OneMove s s' r .px) :
    (∃ st an, s.get (r.add .nx) = some (.piston .px st an 0 false)) ∨
      (∃ an, s.get ((r.add .px).add .px) = some (.piston .nx true an 2 false)) :=
  h.mover

end FF
