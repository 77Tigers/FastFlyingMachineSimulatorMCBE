/-
An exact X-sum ledger by block kind: one piston turn changes the X sum of the cells of any
class `P` (with `P .arm = false`) by exactly the signed move direction times the number of
class cells in the piston's new list; over a tick the changes add up over the lists.
-/
import Formal.Lemmas.Cls
import Formal.Lemmas.Tick
import Formal.Lemmas.RestTick

namespace FF

open Std

theorem Dir.dx_opp (d : Dir) : d.opp.dx = -d.dx := by cases d <;> rfl

/-- The signed X direction in which the blocks of `p`'s list move in the turn that made it:
`d` for an extended piston (state 1), `-d` for a retracted one (state 3), `0` otherwise. -/
def St.moveDx (s : St) (p : Pos) : Int :=
  match s.get p with
  | some (.piston d _ _ k false) => if k.val = 1 then d.dx else if k.val = 3 then -d.dx else 0
  | _ => 0

/-- A move along `d` of the cells `S` maps the class injectively; the X sum rises by exactly
`d.dx` times the number of class cells among the destinations. -/
theorem cls_shift_eq {s s' : St} {P : Kind → Bool} {S : List Pos} {d : Dir}
    (hdest : ∀ a ∈ S, ∀ b ∈ s.cls P, b ∉ S → a.add d ≠ b)
    (hmem : ∀ q, q ∈ s'.cls P ↔ ∃ r ∈ s.cls P, (if r ∈ S then r.add d else r) = q) :
    (s'.cls P).card = (s.cls P).card ∧
      s'.xsum P = s.xsum P + d.dx * (((s'.cls P).filter (· ∈ S.map (·.add d))).card : Int) := by
  classical
  set σ : Pos → Pos := fun r => if r ∈ S then r.add d else r with hσ
  have hinjOn : Set.InjOn σ (s.cls P) := by
    intro a ha b hb h
    simp only [hσ] at h
    by_cases haS : a ∈ S <;> by_cases hbS : b ∈ S <;> simp only [haS, hbS, ite_true, ite_false] at h
    · exact Pos.add_inj.mp h
    · exact absurd h (hdest a haS b hb hbS)
    · exact absurd h.symm (hdest b hbS a ha haS)
    · exact h
  have himg : s'.cls P = (s.cls P).image σ := by
    ext q; rw [hmem, Finset.mem_image]
  have hfil : (s'.cls P).filter (· ∈ S.map (·.add d)) = ((s.cls P).filter (· ∈ S)).image σ := by
    ext q
    simp only [Finset.mem_filter, Finset.mem_image, himg, List.mem_map]
    constructor
    · rintro ⟨⟨r, hr, rfl⟩, ⟨a, haS, ha⟩⟩
      by_cases hrS : r ∈ S
      · exact ⟨r, ⟨hr, hrS⟩, rfl⟩
      · simp only [hσ, hrS, ite_false] at ha
        exact absurd ha (hdest a haS r hr hrS)
    · rintro ⟨r, ⟨hr, hrS⟩, rfl⟩
      exact ⟨⟨r, hr, rfl⟩, ⟨r, hrS, by simp [hσ, hrS]⟩⟩
  refine ⟨by rw [himg, Finset.card_image_of_injOn hinjOn], ?_⟩
  rw [hfil, Finset.card_image_of_injOn (hinjOn.mono (Finset.filter_subset _ _)), St.xsum,
    St.xsum, himg, Finset.sum_image hinjOn]
  have heq : ∀ r ∈ s.cls P, (σ r).x = r.x + (if r ∈ S then d.dx else 0) := by
    intro r _
    simp only [hσ]
    split
    · rw [Pos.add_x]
    · simp
  rw [Finset.sum_congr rfl heq, Finset.sum_add_distrib, ← Finset.sum_filter]
  simp [mul_comm]

section
variable {c : Config} {cx cx' : Ctx} {pos : Pos} {d : Dir} {st an : Bool} {S : List Pos}
  {P : Kind → Bool}

theorem cls_ext_eq (hP0 : P .arm = false)
    (hW : Wf cx.st) (hb : cx.st.get pos = some (.piston d st an 0 false))
    (hS : discover c cx.st (pos.add d) d (some pos) false = some S)
    (hR : ExtResult cx cx' pos d st S) :
    (cx'.st.cls P).card = (cx.st.cls P).card ∧
      cx'.st.xsum P = cx.st.xsum P + d.dx * (cx'.st.lcount P pos : Int) := by
  have hM := discover_moveOK hS
  have hposI : immovable (some pos) pos (.piston d st an 0 false) = true := by simp [immovable]
  have hposS : pos ∉ S := mw_not_mem_of_immovable hM hb hposI
  have hdest_ne_pos : ∀ r ∈ S, r.add d ≠ pos := by
    intro r hr he
    exact mw_src_not_mem_of_immovable hM hb hposI (by rw [← he, Pos.add_add_opp]; exact hr)
  have hdest_ne_front : ∀ r ∈ S, r.add d ≠ pos.add d := by
    intro r hr he; rw [Pos.add_inj] at he; subst he; exact hposS hr
  have hlc : cx'.st.lcount P pos = ((cx'.st.cls P).filter (· ∈ S.map (·.add d))).card := by
    unfold St.lcount
    congr 1
    apply Finset.filter_congr
    intro q _
    exact list_mem_of_perm hR.lists_pos (fun h => hR.lists_some (by simpa using h)) q
  rw [hlc]
  refine cls_shift_eq (d := d) ?_ ?_
  · intro a haS b hbc hbS he
    obtain ⟨bb, hbb, -⟩ := St.mem_cls.mp hbc
    exact hbS (he ▸ discover_dest_mem hS haS (by rw [he, hbb]; rfl))
  · intro q
    constructor
    · intro hq
      obtain ⟨b', hb', hk⟩ := St.mem_cls.mp hq
      rcases ext_cases hW hb hS hR hb' with ⟨rfl, hbe⟩ | ⟨-, h⟩ | ⟨-, -, h⟩ | ⟨b, hS', hb'', hi, h⟩
      · subst hbe
        exact ⟨q, St.mem_cls.mpr ⟨_, hb, by simpa [Block.kind] using hk⟩, by simp [hposS]⟩
      · subst h; simp [Block.kind, hP0] at hk
      · refine ⟨q, St.mem_cls.mpr ⟨b', h, hk⟩, ?_⟩
        have : q ∉ S := by
          intro hqS
          obtain ⟨b0, hb0, hi0⟩ := discover_mem hS hqS
          rw [h] at hb0; cases hb0
          have hq1 : q ≠ pos := by rintro rfl; exact hposS hqS
          have hq2 : q ≠ pos.add d := by
            rintro rfl
            rw [hR.get, if_neg (Pos.add_ne_self pos d), if_pos rfl] at hb'
            cases hb'; simp [Block.kind, hP0] at hk
          rw [hR.get, if_neg hq1, if_neg hq2] at hb'
          unfold moveWorld at hb'
          split at hb'
          · cases hsrc : cx.st.get (q.add d.opp) with
            | none => rw [hsrc] at hb'; cases hb'
            | some x =>
              rw [hsrc] at hb'
              simp only [Option.map_some, Option.some.injEq] at hb'
              have hm : b'.moving = true := by rw [← hb']; simp
              simp [immovable, hm] at hi0
          · simp [hqS] at hb'
        simp [this]
      · refine ⟨q.add d.opp, St.mem_cls.mpr ⟨b, hb'', ?_⟩, by simp [hS']⟩
        rw [h, Block.startMoving_kind] at hk; exact hk
    · rintro ⟨r, hr, rfl⟩
      obtain ⟨b, hb', hk⟩ := St.mem_cls.mp hr
      by_cases hrS : r ∈ S
      · simp only [hrS, ite_true]
        refine St.mem_cls.mpr ⟨b.startMoving, ?_, by simpa using hk⟩
        rw [hR.get, if_neg (hdest_ne_pos r hrS), if_neg (hdest_ne_front r hrS), mw_dest hrS, hb']
        rfl
      · simp only [hrS, ite_false]
        by_cases hrp : r = pos
        · subst hrp
          rw [hb] at hb'; cases hb'
          exact St.mem_cls.mpr ⟨.piston d st false 1 false, by rw [hR.get]; simp,
            by simpa [Block.kind] using hk⟩
        · have hrf : r ≠ pos.add d := by
            rintro rfl; exact hrS (discover_first_mem hS (by rw [hb']; rfl))
          refine St.mem_cls.mpr ⟨b, ?_, hk⟩
          rw [hR.get, if_neg hrp, if_neg hrf]
          unfold moveWorld
          have hsrc : r.add d.opp ∉ S := by
            intro h
            have := discover_dest_mem hS h (by rw [Pos.add_opp_add, hb']; rfl)
            rw [Pos.add_opp_add] at this; exact hrS this
          rw [if_neg hsrc, if_neg hrS, hb']

theorem cls_retract_eq (hP0 : P .arm = false)
    (hW : Wf cx.st) (hb : cx.st.get pos = some (.piston d st an 2 false))
    (hget : ∀ q, cx'.st.get q =
      if q = pos then some (.piston d st an 3 false)
      else moveWorld (cx.st.remove (pos.add d)) (pulled c cx.st pos d st) d.opp q)
    (hlp : ∀ L, cx'.st.lists[pos]? = some L →
      L.Perm ((pulled c cx.st pos d st).map (·.add d.opp)))
    (hls : pulled c cx.st pos d st ≠ [] → ∃ L, cx'.st.lists[pos]? = some L) :
    (cx'.st.cls P).card = (cx.st.cls P).card ∧
      cx'.st.xsum P = cx.st.xsum P + d.opp.dx * (cx'.st.lcount P pos : Int) := by
  set S := pulled c cx.st pos d st with hS
  set W1 := cx.st.remove (pos.add d) with hW1
  have hM : MoveOK W1 S d.opp (some pos) := pulled_moveOK
  have harm := hW.arm_front pos d st an 2 false hb (Or.inr rfl)
  have hfront : pos.add d ≠ pos := Pos.add_ne_self pos d
  have hW1get : ∀ q, q ≠ pos.add d → W1.get q = cx.st.get q := fun q hq =>
    St.get_remove_ne (Ne.symm hq)
  have hpos1 : W1.get pos = some (.piston d st an 2 false) := by
    rw [hW1get pos (Ne.symm hfront), hb]
  have hposI : immovable (some pos) pos (.piston d st an 2 false) = true := by simp [immovable]
  have hposS : pos ∉ S := mw_not_mem_of_immovable hM hpos1 hposI
  have hfrontS : pos.add d ∉ S := by
    intro h; obtain ⟨b, hb', -⟩ := hM.1 _ h; simp [hW1] at hb'
  have hdest_ne_pos : ∀ r ∈ S, r.add d.opp ≠ pos := by
    intro r hr he
    have : r = pos.add d := by rw [← he]; simp
    exact hfrontS (this ▸ hr)
  have hnf : ∀ q, q ∈ cx.st.cls P → q ≠ pos.add d := by
    intro q hq e
    obtain ⟨b, hb', hk⟩ := St.mem_cls.mp hq
    rw [e, harm] at hb'; cases hb'; simp [Block.kind, hP0] at hk
  have hlc : cx'.st.lcount P pos = ((cx'.st.cls P).filter (· ∈ S.map (·.add d.opp))).card := by
    unfold St.lcount
    congr 1
    apply Finset.filter_congr
    intro q _
    exact list_mem_of_perm hlp (fun h => hls (by simpa using h)) q
  rw [hlc]
  refine cls_shift_eq (d := d.opp) ?_ ?_
  · intro a haS b hbc hbS he
    obtain ⟨bb, hbb, -⟩ := St.mem_cls.mp hbc
    have h1 : W1.get b = some bb := by rw [hW1get b (hnf b hbc), hbb]
    exact hbS (he ▸ hM.2 a haS (by rw [he, h1]; rfl))
  · intro q
    constructor
    · intro hq
      obtain ⟨b', hb', hk⟩ := St.mem_cls.mp hq
      rw [hget] at hb'
      split at hb'
      · rename_i e; subst e
        cases hb'
        exact ⟨q, St.mem_cls.mpr ⟨_, hb, by simpa [Block.kind] using hk⟩, by simp [hposS]⟩
      · rcases mw_cases hM hb' with ⟨h1, hqS, -⟩ | ⟨b, hS', hb'', hi, h⟩
        · have hqf : q ≠ pos.add d := by rintro rfl; simp [hW1] at h1
          refine ⟨q, St.mem_cls.mpr ⟨b', by rw [← hW1get q hqf]; exact h1, hk⟩, by simp [hqS]⟩
        · have hrf : q.add d.opp.opp ≠ pos.add d := by
            rintro e; rw [e] at hS'; exact hfrontS hS'
          refine ⟨q.add d.opp.opp, St.mem_cls.mpr ⟨b, by rw [← hW1get _ hrf]; exact hb'', ?_⟩,
            by rw [if_pos hS']; exact Pos.add_opp_add q d.opp⟩
          rw [h, Block.startMoving_kind] at hk; exact hk
    · rintro ⟨r, hr, rfl⟩
      obtain ⟨b, hb', hk⟩ := St.mem_cls.mp hr
      have hrf := hnf r hr
      by_cases hrS : r ∈ S
      · simp only [hrS, ite_true]
        refine St.mem_cls.mpr ⟨b.startMoving, ?_, by simpa using hk⟩
        rw [hget, if_neg (hdest_ne_pos r hrS), mw_dest hrS, hW1get r hrf, hb']
        rfl
      · simp only [hrS, ite_false]
        by_cases hrp : r = pos
        · subst hrp
          rw [hb] at hb'; cases hb'
          exact St.mem_cls.mpr ⟨.piston d st an 3 false, by rw [hget]; simp,
            by simpa [Block.kind] using hk⟩
        · refine St.mem_cls.mpr ⟨b, ?_, hk⟩
          rw [hget, if_neg hrp]
          unfold moveWorld
          have h1 : W1.get r = some b := by rw [hW1get r hrf, hb']
          have hsrc : r.add d.opp.opp ∉ S := by
            intro h
            have := hM.2 _ h (by rw [Pos.add_opp_add, h1]; rfl)
            rw [Pos.add_opp_add] at this; exact hrS this
          rw [if_neg hsrc, if_neg hrS, h1]

end

/-! ### One turn -/

theorem turn_xsum_ex {c : Config} {cx : Ctx} {pos : Pos} {P : Kind → Bool} (hP : P .arm = false)
    (hW : Wf cx.st) :
    ∃ cx', pistonTurn c cx pos = .ok cx' ∧
      cx'.st.xsum P = cx.st.xsum P + cx'.st.moveDx pos * (cx'.st.lcount P pos : Int) := by
  cases hg : cx.st.get pos with
  | none =>
    exact ⟨cx, by unfold pistonTurn; rw [hg]; rfl, by simp [St.moveDx, hg]⟩
  | some b =>
    cases b with
    | piston d st an k mv =>
      cases mv with
      | true => exact ⟨cx, by unfold pistonTurn; rw [hg]; rfl, by simp [St.moveDx, hg]⟩
      | false =>
        have hk4 := k.isLt
        rcases (show k.val = 0 ∨ k.val = 1 ∨ k.val = 2 ∨ k.val = 3 by omega) with
          hk | hk | hk | hk
        · obtain rfl : k = 0 := Fin.ext hk
          by_cases hfire : (cx.powered.contains pos || an) = true
          · cases hS : discover c cx.st (pos.add d) d (some pos) false with
            | none =>
              refine ⟨_, extFail_spec hg hfire hS, ?_⟩
              have hcl := cls_fail (P := P) hg
              have hget : (cx.st.set pos (.piston d st true 0 false)).get pos =
                  some (.piston d st true 0 false) := by rw [St.get_set]; simp
              show (cx.st.set pos _).xsum P = _ + (cx.st.set pos _).moveDx pos * _
              have hm : (cx.st.set pos (.piston d st true 0 false)).moveDx pos = 0 := by
                simp [St.moveDx, hget]
              rw [hm]; unfold St.xsum; rw [hcl]; simp
            | some S =>
              obtain ⟨cx', h1, hR, hpw⟩ := ext_result hW hg hfire hS
              obtain ⟨-, hps⟩ := cls_ext_eq (P := P) hP hW hg hS hR
              have hm : cx'.st.moveDx pos = d.dx := by
                have : cx'.st.get pos = some (.piston d st false 1 false) := by
                  rw [hR.get]; simp
                simp [St.moveDx, this]
              exact ⟨cx', h1, by rw [hm]; exact hps⟩
          · refine ⟨cx, ?_, by simp [St.moveDx, hg]⟩
            unfold pistonTurn; rw [hg]
            simp only [Fin.val_zero]
            rw [if_neg hfire]; rfl
        · obtain rfl : k = 1 := Fin.ext hk
          obtain ⟨cx', h1, h2, h3, h4, h5⟩ := finish_spec (c := c) (next := 2) hW hg
            (Or.inl rfl) rfl
          have hm : cx'.st.moveDx pos = 0 := by
            unfold St.moveDx; rw [h2 pos, if_pos rfl]; simp
          refine ⟨cx', h1, ?_⟩
          rw [hm]; unfold St.xsum; rw [cls_finish hg h2]; simp
        · obtain rfl : k = 2 := Fin.ext hk
          by_cases hpw : cx.powered.contains pos = true
          · refine ⟨cx, ?_, by simp [St.moveDx, hg]⟩
            unfold pistonTurn; rw [hg]
            simp only [show (2 : Fin 4).val = 2 from rfl, hpw, ite_true]; rfl
          · obtain ⟨cx', h1, h2, h3, h4, h5, h6⟩ := retract_spec (c := c) hW hg
              (Bool.eq_false_iff.mpr hpw)
            have hlp : ∀ L, cx'.st.lists[pos]? = some L →
                L.Perm ((pulled c cx.st pos d st).map (·.add d.opp)) := by
              intro L hL'
              by_cases hS0 : pulled c cx.st pos d st = []
              · rw [h4 hS0] at hL'; cases hL'
              · obtain ⟨L', hL'', hperm⟩ := h5 hS0
                rw [hL'] at hL''; cases hL''
                exact hperm
            obtain ⟨-, hps⟩ := cls_retract_eq (P := P) hP hW hg h2 hlp
              (fun h => (h5 h).imp fun _ h' => h'.1)
            have hm : cx'.st.moveDx pos = -d.dx := by
              unfold St.moveDx; rw [h2 pos, if_pos rfl]; simp
            refine ⟨cx', h1, ?_⟩
            rw [hm, ← Dir.dx_opp]; exact hps
        · obtain rfl : k = 3 := Fin.ext hk
          obtain ⟨cx', h1, h2, h3, h4, h5⟩ := finish_spec (c := c) (next := 0) hW hg
            (Or.inr rfl) rfl
          have hm : cx'.st.moveDx pos = 0 := by
            unfold St.moveDx; rw [h2 pos, if_pos rfl]; simp
          refine ⟨cx', h1, ?_⟩
          rw [hm]; unfold St.xsum; rw [cls_finish hg h2]; simp
    | _ => exact ⟨cx, by unfold pistonTurn; rw [hg]; rfl, by simp [St.moveDx, hg]⟩

/-- **The exact turn ledger.** A piston turn changes the X sum of the class cells by the signed
move direction of the new list's owner times the class cells in that list (`0` for turns
that move nothing, since then the owner is not in state 1 or 3 afterwards). -/
theorem turn_xsum {c : Config} {cx cx' : Ctx} {pos : Pos} {P : Kind → Bool}
    (hW : Wf cx.st) (h : pistonTurn c cx pos = .ok cx') (hP : P .arm = false) :
    cx'.st.xsum P = cx.st.xsum P + cx'.st.moveDx pos * (cx'.st.lcount P pos : Int) := by
  obtain ⟨cx1, h1, h2⟩ := turn_xsum_ex (c := c) (pos := pos) (P := P) hP hW
  rw [h1] at h; cases h
  exact h2

/-! ### One tick -/

section
variable {c : Config} {s0 : St} {P : Kind → Bool}

/-- The ledger of the turns done so far in a tick (those at the positions `V`). -/
def XEq (P : Kind → Bool) (s0 : St) (cx : Ctx) (V : List Pos) : Prop :=
  cx.st.xsum P = s0.xsum P + (V.map fun p => cx.st.moveDx p * (cx.st.lcount P p : Int)).sum

/-- The signed move direction of a frozen piston. -/
theorem moveDx_frozen {s : St} {q : Pos} {d : Dir} {st an : Bool} {k : Fin 4}
    (h : Frozen s q d st an k) :
    s.moveDx q = if k.val = 1 then d.dx else if k.val = 3 then -d.dx else 0 := by
  unfold St.moveDx; rw [h.2]

theorem moveDx_nofrozen {s : St} {q : Pos} (h : ∀ d st an k, ¬ Frozen s q d st an k) :
    s.moveDx q = 0 := by
  unfold St.moveDx
  split
  · rename_i d st an k hg
    by_cases hk : k.val = 0
    · simp [hk]
    · exact absurd ⟨hk, hg⟩ (h d st an k)
  · rfl

/-- Other turns do not change the signed move direction of a list owner. -/
theorem moveDx_ne {cx cx' : Ctx} {pos p : Pos} (hE : TurnEffect c cx cx' pos) (hp : p ≠ pos) :
    cx'.st.moveDx p = cx.st.moveDx p := by
  by_cases hF : ∃ d st an k, Frozen cx.st p d st an k
  · obtain ⟨d, st, an, k, hf⟩ := hF
    rw [moveDx_frozen hf, moveDx_frozen ((hE.frozen_ne p hp d st an k).mpr hf)]
  · rw [moveDx_nofrozen (fun d st an k h => hF ⟨d, st, an, k, h⟩),
      moveDx_nofrozen (fun d st an k h => hF ⟨d, st, an, k, (hE.frozen_ne p hp d st an k).mp h⟩)]

theorem xeq_step {cx cx' : Ctx} {V : List Pos} {pos : Pos} (hP : P .arm = false)
    (hI : TickInv c s0 cx V) (hpos : pos ∉ V) (h : pistonTurn c cx pos = .ok cx')
    (hX : XEq P s0 cx V) : XEq P s0 cx' (V ++ [pos]) := by
  have hW := hI.wf
  obtain ⟨cx1, h1, hM⟩ := turn_more (c := c) (pos := pos) hW
  rw [h] at h1; cases h1
  obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := pos) hW hI.lok
  rw [h] at h1; cases h1
  have hkeepL : ∀ p, p ≠ pos → ∀ q ∈ cx.st.list p, cx'.st.get q = cx.st.get q := by
    intro p hp q hq
    obtain ⟨b, hb, hm⟩ := list_cell_moving hW hq
    rw [hM.keep q b hb hm (fun hq' => hp (list_cells_disjoint hW hq hq')), hb]
  have hlist : ∀ p, p ≠ pos → cx'.st.list p = cx.st.list p := by
    intro p hp
    simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hE.lists_ne p hp]
  have hsum : (V.map fun p => cx'.st.moveDx p * (cx'.st.lcount P p : Int)) =
      (V.map fun p => cx.st.moveDx p * (cx.st.lcount P p : Int)) := by
    apply List.map_congr_left
    intro p hp
    have hne : p ≠ pos := by rintro rfl; exact hpos hp
    have hl : cx'.st.lcount P p = cx.st.lcount P p := by
      unfold St.lcount
      congr 1
      ext q
      simp only [Finset.mem_filter, St.mem_cls, hlist p hne]
      constructor
      · rintro ⟨⟨b, hb, hk⟩, hq⟩
        exact ⟨⟨b, by rw [← hkeepL p hne q hq]; exact hb, hk⟩, hq⟩
      · rintro ⟨⟨b, hb, hk⟩, hq⟩
        exact ⟨⟨b, by rw [hkeepL p hne q hq]; exact hb, hk⟩, hq⟩
    rw [hl, moveDx_ne hE hne]
  unfold XEq
  rw [turn_xsum hW h hP]
  simp only [List.map_append, List.map_cons, List.map_nil, List.sum_append, List.sum_cons,
    List.sum_nil, hsum]
  unfold XEq at hX
  omega

theorem xInv_fold (hP : P .arm = false) (ps : List Pos) : ∀ (cx : Ctx) (V : List Pos),
    TickInv c s0 cx V → XEq P s0 cx V → ps.Nodup → (∀ p ∈ ps, p ∉ V) →
    ∃ cx', ps.foldlM (pistonTurn c) cx = .ok cx' ∧
      TickInv c s0 cx' (V ++ ps) ∧ XEq P s0 cx' (V ++ ps) := by
  induction ps with
  | nil => intro cx V hI hX _ _; exact ⟨cx, rfl, by simpa using hI, by simpa using hX⟩
  | cons p ps ih =>
    intro cx V hI hX hnd hdis
    obtain ⟨cx1, h1, hI1⟩ := tickInv_step hI (hdis p (by simp))
    have hX1 := xeq_step hP hI (hdis p (by simp)) h1 hX
    have hnd' := List.nodup_cons.mp hnd
    obtain ⟨cx', h', hI', hX'⟩ := ih cx1 (V ++ [p]) hI1 hX1 hnd'.2 (by
      intro q hq hqV
      rcases List.mem_append.mp hqV with h | h
      · exact hdis q (by simp [hq]) h
      · simp at h; subst h; exact hnd'.1 hq)
    refine ⟨cx', ?_, by simpa using hI', by simpa using hX'⟩
    simp only [List.foldlM_cons]
    rw [h1]
    exact h'

theorem xChunk_step (hP : P .arm = false) (o : TickOracle) {cx : Ctx} {V : List Pos}
    {D : List Chunk} {ch : Chunk} (hI : ChunkInv c s0 cx V D) (hX : XEq P s0 cx V)
    (hch : ch ∉ D) :
    ∃ cx', (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx = .ok cx' ∧
      ∃ V', ChunkInv c s0 cx' V' (D ++ [ch]) ∧ XEq P s0 cx' V' := by
  set ps := (o.pistons cx.st ch (candidates c cx.st ch)).val with hps
  have hperm := (o.pistons cx.st ch (candidates c cx.st ch)).property
  have hnd : ps.Nodup := hperm.nodup_iff.mpr candidates_nodup
  have hmem : ∀ p, p ∈ ps ↔ p ∈ candidates c cx.st ch := fun p => hperm.mem_iff
  have hdis : ∀ p ∈ ps, p ∉ V := by
    intro p hp hpV
    have := ((mem_candidates.mp ((hmem p).mp hp)).2)
    exact hch (this ▸ hI.vchunks p hpV)
  obtain ⟨cx', h, hT, hX'⟩ := xInv_fold hP ps cx V hI.tick hX hnd hdis
  refine ⟨cx', h, V ++ ps, ⟨hT, ?_, ?_⟩, hX'⟩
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
        have hfz' := (hI.tick.frozen q hqV d st an k).mpr hfz
        have : q ∈ candidates c cx.st ch :=
          mem_candidates.mpr ⟨⟨_, hfz'.2, rfl, rfl⟩, hq⟩
        exact List.mem_append.mpr (Or.inr ((hmem q).mpr this))

theorem xChunk_fold (hP : P .arm = false) (o : TickOracle) (order : List Chunk) :
    ∀ (cx : Ctx) (V : List Pos) (D : List Chunk), ChunkInv c s0 cx V D → XEq P s0 cx V →
      order.Nodup → (∀ ch ∈ order, ch ∉ D) →
      ∃ cx', order.foldlM (fun cx ch =>
          (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx = .ok cx' ∧
        ∃ V', ChunkInv c s0 cx' V' (D ++ order) ∧ XEq P s0 cx' V' := by
  induction order with
  | nil => intro cx V D hI hX _ _; exact ⟨cx, rfl, V, by simpa using hI, hX⟩
  | cons ch order ih =>
    intro cx V D hI hX hnd hdis
    obtain ⟨cx1, h1, V1, hI1, hX1⟩ := xChunk_step hP o hI hX (hdis ch (by simp))
    have hnd' := List.nodup_cons.mp hnd
    obtain ⟨cx', h', V', hI', hX'⟩ := ih cx1 V1 (D ++ [ch]) hI1 hX1 hnd'.2 (by
      intro c' hc' hcD
      rcases List.mem_append.mp hcD with h | h
      · exact hdis c' (by simp [hc']) h
      · simp at h; subst h; exact hnd'.1 hc')
    refine ⟨cx', ?_, V', by simpa using hI', hX'⟩
    simp only [List.foldlM_cons]
    rw [h1]
    exact h'

theorem tick_xsum_ex (hP : P .arm = false) {s : St} (hW : Wf s) (hL : ListsOK c s)
    (o : TickOracle) :
    ∃ s', tick c o s = .ok s' ∧
      s'.xsum P = s.xsum P +
        ∑ p ∈ s'.lists.keys.toFinset, s'.moveDx p * (s'.lcount P p : Int) := by
  classical
  set s0 := tickStart s with hs0
  set pw := (powerStage s).2 with hpw
  have hW0 : Wf s0 := tickStart_wf hW
  have hL0 : ListsOK c s0 := tickStart_lok hW hL
  have hI0 : ChunkInv c s0 ⟨s0, pw⟩ [] [] :=
    ⟨⟨hW0, hL0, List.nodup_nil, fun _ _ _ _ _ _ => Iff.rfl, fun _ h => by simp at h,
      fun _ h => by simp at h, rfl, by simp, by simp, fun _ h => by simp at h⟩,
      fun _ h => by simp at h, fun _ h => by simp at h⟩
  have hX0 : XEq P s0 ⟨s0, pw⟩ [] := by simp [XEq]
  set order := (o.chunks s0 (occupiedChunks c s0)).val with horder
  have hperm := (o.chunks s0 (occupiedChunks c s0)).property
  obtain ⟨cx', hfold, V, hI, hX⟩ := xChunk_fold hP o order ⟨s0, pw⟩ [] [] hI0 hX0
    (hperm.nodup_iff.mpr occupiedChunks_nodup) (fun _ _ h => by simp at h)
  have htick : tick c o s = .ok cx'.st := by
    unfold tick
    simp only [bind, Except.bind, pure, Except.pure]
    rw [show clearAngry (powerStage s).1 (powerStage s).2 = s0 from rfl]
    rw [hfold]
  have hT := hI.tick
  have hWe := hT.wf
  have hvis : ∀ q, (∃ d st an k, Frozen s0 q d st an k) → q ∈ V := by
    intro q hf
    refine hI.done q ?_ hf
    obtain ⟨d, st, an, k, -, hq⟩ := hf
    simp only [List.nil_append]
    exact hperm.mem_iff.mpr (chunk_mem_occupied (by rw [hq]; rfl))
  refine ⟨cx'.st, htick, ?_⟩
  have h3 : s0.xsum P = s.xsum P := by unfold St.xsum; rw [ts_cls hW]
  unfold XEq at hX
  rw [hX, h3]
  congr 1
  set f : Pos → Int := fun p => cx'.st.moveDx p * (cx'.st.lcount P p : Int) with hf
  have hnolist : ∀ p, cx'.st.lists[p]? = none → f p = 0 := by
    intro p hp
    have : cx'.st.list p = [] := by simp [St.list, ExtTreeMap.getD_eq_getD_getElem?, hp]
    simp [hf, St.lcount, this]
  have hV : (V.map f).sum = ∑ p ∈ V.toFinset, f p := by
    rw [List.sum_toFinset _ hT.nodup]
  rw [hV]
  have hsubV : ∀ p ∈ V.toFinset ∪ cx'.st.lists.keys.toFinset, p ∉ V.toFinset → f p = 0 := by
    intro p hp hpV
    have hk : p ∈ cx'.st.lists.keys.toFinset := by
      rcases Finset.mem_union.mp hp with h | h
      · exact absurd h hpV
      · exact h
    rw [List.mem_toFinset, ExtTreeMap.mem_keys] at hk
    have hpV2 : p ∉ V := by simpa using hpV
    obtain ⟨L, hL2⟩ : ∃ L, cx'.st.lists[p]? = some L := by
      cases hh : cx'.st.lists[p]? with
      | some L => exact ⟨L, rfl⟩
      | none =>
        have := ExtTreeMap.mem_iff_isSome_getElem?.mp hk
        rw [hh] at this; simp at this
    obtain ⟨d, st, an, k, hk2, h13⟩ := hWe.list_owner p L hL2
    have hfz : Frozen cx'.st p d st an k := ⟨by omega, hk2⟩
    have hfz0 := (hT.frozen p hpV2 d st an k).mp hfz
    exact absurd (hvis p ⟨d, st, an, k, hfz0⟩) hpV2
  have hsubK : ∀ p ∈ V.toFinset ∪ cx'.st.lists.keys.toFinset,
      p ∉ cx'.st.lists.keys.toFinset → f p = 0 := by
    intro p _ hp
    rw [List.mem_toFinset, ExtTreeMap.mem_keys] at hp
    exact hnolist p (ExtTreeMap.getElem?_eq_none hp)
  rw [Finset.sum_subset Finset.subset_union_left hsubV,
    Finset.sum_subset Finset.subset_union_right hsubK]

/-- **The exact tick ledger.** Over a tick, the X sum of the class cells rises by the signed
move directions times the class cells in the piston lists left at its end (each list is the
one created by its owner during the tick). -/
theorem tick_xsum {c : Config} {s s' : St} {P : Kind → Bool} (hP : P .arm = false)
    (hW : Wf s) (hL : ListsOK c s) (o : TickOracle) (h : tick c o s = .ok s') :
    s'.xsum P = s.xsum P +
      ∑ p ∈ s'.lists.keys.toFinset, s'.moveDx p * (s'.lcount P p : Int) := by
  obtain ⟨s1, h1, h2⟩ := tick_xsum_ex (c := c) (P := P) hP hW hL o
  rw [h1] at h; cases h
  exact h2

end

end FF
