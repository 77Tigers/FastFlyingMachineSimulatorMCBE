/-
**The leapfrog rule** (`THEORY.md` 1.21 in `flyers/WIP/experiments/pl1_constructor_20261202`):
with any number of power-emitting blocks (observers, rods, redstone blocks: `isEmK`), the largest X
of an emitter rises only when an emitter is pushed `+X` by a piston that a *different* emitter
powers.

Setting as in `pl1_one_emitter` (`OneEmitter.lean`): push limit 1, any blocks, a run whose tick
starts are calm (`NoAngry (tickStart _)`), but now no bound on the number of emitters.

* `LBnd B s`: every emitter at X `≤ B`, every frozen (state `≠ 0`) `-X` piston at X `≤ B + 1`
  (the emitter part of `EBnd`, with no bound on the other blocks).
* `Leap B s p`: in the state `s` before a tick, `p` is a powered `+X` piston with an emitter in
  its first cell `p + X`, and `p.x + 2 > B` (a push would put that emitter above `B`).
* `leap_other` (step 2 of 1.20, kept): the emitter that powers a leaping piston is not the one it
  pushes (`Pos.add2_ne_add`, `Pos.add_dir_inj`), and the pusher sits at `x ≤ x_r + 2`, so the
  pushed emitter lands at `≤ x_r + 4`.
* `turn_lbnd`: one turn keeps `LBnd B`, unless it is the extension of a leaping piston. Pulls are
  bounded as in 1.20: a `-X` piston extends only when powered, so at `x ≤ B + 1` (`src_x`), and
  pulls to `≤ B`.
* `tick_leapfrog`: if a tick breaks `LBnd B`, the state before it holds a leaping piston `p`,
  powered by an emitter `r ≠ p + X` with `r.x ≤ B`.
* `pl1_leapfrog`: if no state of the run has a leap above `B`, then `LBnd B` holds at every time.
  `pl1_leapfrog_one`: with at most one emitter there is never a leap (re-deriving the emitter part
  of `pl1_one_emitter`).
-/
import Formal.PL1.OneEmitter

namespace FF

open Std

/-- The leapfrog bounds: every emitter at X `≤ B`, frozen `-X` pistons at X `≤ B + 1`. -/
structure LBnd (B : Int) (s : St) : Prop where
  src : ∀ q b, s.get q = some b → isEmK b.kind = true → q.x ≤ B
  qx : ∀ q st an (k : Fin 4), s.get q = some (.piston .nx st an k false) → k.val ≠ 0 →
    q.x ≤ B + 1

/-- **A leap above `B` at `p`** (in the state before a tick): `p` is a powered nonmoving `+X`
piston, its first cell `p + X` holds an emitter, and pushing it would put it at `p.x + 2 > B`. -/
def Leap (B : Int) (s : St) (p : Pos) : Prop :=
  pistonPowered s p = true ∧ (∃ st an k, s.get p = some (.piston .px st an k false)) ∧
    (∃ b, s.get (p.add .px) = some b ∧ isEmK b.kind = true) ∧ B < p.x + 2

/-- **The pusher's emitter is another emitter.** A powered `+X` piston `p` is powered from a side
`e ≠ +X` by an emitter `r` (at `p + e`, or behind a hard-powered solid at `p + e`), and `r` is not
the cell `p + X` that the piston pushes; `p.x ≤ r.x + 2`. -/
theorem leap_other {s : St} {p : Pos} {st an : Bool} {k : Fin 4}
    (hp : pistonPowered s p = true) (hg : s.get p = some (.piston .px st an k false)) :
    ∃ (e : Dir) (r : Pos) (nb : Block), e ≠ .px ∧ (r = p.add e ∨ ∃ f, r = (p.add e).add f) ∧
      s.get r = some nb ∧ isEmK nb.kind = true ∧ r ≠ p.add .px ∧ p.x ≤ r.x + 2 := by
  obtain ⟨d', st', an', k', e, r, nb, hp', hed, hnb, hknb, hr⟩ := powered_src hp
  rw [hg] at hp'; cases hp'
  refine ⟨e, r, nb, hed, hr, hnb, hknb, ?_, ?_⟩
  · rcases hr with rfl | ⟨f, rfl⟩
    · exact fun h => hed (Pos.add_dir_inj h)
    · exact Pos.add2_ne_add p e f .px
  · have := src_x hr
    have : e.dx ≥ -1 := by cases e <;> simp [Dir.dx]
    omega

/-- With at most one emitter there is no leap: the pusher's emitter would be a second one. -/
theorem not_leap_of_one {s : St} {B : Int} (hone : OneEm s) (p : Pos) : ¬ Leap B s p := by
  rintro ⟨hp, ⟨st, an, k, hg⟩, ⟨b, hb, hk⟩, -⟩
  obtain ⟨e, r, nb, -, -, hnb, hknb, hne, -⟩ := leap_other hp hg
  exact hne (hone _ _ _ _ hnb hb hknb hk)

/-- **One turn keeps the leapfrog bounds**, unless it is the extension of a leaping piston. -/
theorem turn_lbnd {c : Config} {s : St} {cx cx' : Ctx} {V : List Pos} {pos : Pos} {B : Int}
    (hPL : c.pushLimit = 1) (hWs : Wf s) (hBs : LBnd B s) (hnl : ¬ Leap B s pos)
    (hI : TickInv2 c (tickStart s) (powerStage s).2 cx V) (hG : StillInv (tickStart s) cx)
    (hC : CalmInv (powerStage s).2 cx V) (hB : LBnd B cx.st) (hpos : pos ∉ V)
    (h : pistonTurn c cx pos = .ok cx') : LBnd B cx'.st := by
  have hW := hI.base.wf
  rcases turn_cases hW h with ⟨rfl, -⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR, hfire⟩ |
      ⟨d, st, an, k, next, hg, hkn, hget, -⟩ | ⟨d, st, an, hg, hget, -, -, -⟩
  · exact hB
  · -- failed extension
    refine ⟨fun q b hq hk => ?_, fun q st' an' k' hq hk => ?_⟩ <;>
      change (cx.st.set pos _).get q = _ at hq <;> rw [St.get_set] at hq
    · split at hq
      · cases hq; simp [isEmK, Block.kind] at hk
      · exact hB.src q b hq hk
    · split at hq
      · cases hq; simp at hk
      · exact hB.qx q st' an' k' hq hk
  · -- extension: the piston is powered, by an emitter directly or through a solid
    have han := hC.1 pos hpos d st an 0 hg
    subst han
    simp only [Bool.or_false] at hfire
    have hpw := hC.2.2 pos hfire
    have hpp := powerStage_pw_powered hpw
    obtain ⟨d', st', an', k', e, r, nb, hp', hed, hnb, hknb, hr⟩ := powered_src hpp
    obtain ⟨b2, hb2, hs2⟩ := still_s hWs (hG pos _ hg rfl (by simp [Block.kind]))
    rw [hp'] at hb2; cases hb2
    have hdd : d' = d := by
      simp [Block.sig, Block.kind, Block.dir] at hs2; exact hs2.1
    subst d'
    have hxr : r.x ≤ B := hBs.src _ _ hnb hknb
    have hxe := src_x hr
    refine ⟨fun q b hq hk => ?_, fun q st'' an'' k'' hq hk => ?_⟩ <;>
      rw [hR.get] at hq
    · split at hq
      · cases hq; simp [isEmK, Block.kind] at hk
      · split at hq
        · cases hq; simp [isEmK, Block.kind] at hk
        · rcases mw_cases (discover_moveOK hS) hq with ⟨h1, -, -⟩ | ⟨b0, hm, hb0, hi, rfl⟩
          · exact hB.src q b h1 hk
          · rw [Block.startMoving_kind] at hk
            have hrf := disc_mem_first hPL hS hm
            have hx0 := hB.src _ _ hb0 hk
            rw [hrf] at hx0 hb0
            have hq' : q = (pos.add d).add d := by rw [← hrf]; simp
            subst hq'
            rw [Pos.add_x]
            rcases dx_cases d with ⟨h1, rfl⟩ | ⟨h1, -⟩ | h1
            · -- the pushed block is an emitter pushed `+X`: a leap, unless it stays `≤ B`
              by_contra hgt
              apply hnl
              have hbm : b0.moving = false := by
                cases hm' : b0.moving
                · rfl
                · simp [immovable, hm'] at hi
              obtain ⟨b1, hb1, hs1⟩ := still_s hWs (hG _ b0 hb0 hbm (by
                intro ha; rw [ha] at hk; simp [isEmK] at hk))
              have hk1 : isEmK b1.kind = true := by
                have := congrArg Prod.fst hs1; simp only [Block.sig] at this; rw [this]; exact hk
              refine ⟨hpp, ⟨st', an', k', hp'⟩, ⟨b1, hb1, hk1⟩, ?_⟩
              rw [Pos.add_x] at hgt
              omega
            · rw [h1]; omega
            · rw [h1]; omega
    · split at hq
      · rename_i e'; subst e'
        cases hq
        have : e.dx ≥ 0 := by cases e <;> simp_all [Dir.dx]
        omega
      · split at hq
        · cases hq
        · rcases mw_cases (discover_moveOK hS) hq with ⟨h1, -, -⟩ | ⟨b0, -, -, -, he'⟩
          · exact hB.qx q _ _ _ h1 hk
          · have := congrArg Block.moving he'; rw [Block.startMoving_moving] at this; cases this
  · -- finishing
    refine ⟨fun q b hq hk => ?_, fun q st' an' k' hq hk => ?_⟩ <;>
      rw [hget] at hq
    · split at hq
      · cases hq; simp [isEmK, Block.kind] at hk
      · split at hq
        · cases h1 : cx.st.get q with
          | none => rw [h1] at hq; cases hq
          | some b1 =>
            rw [h1] at hq; cases hq
            refine hB.src q b1 h1 ?_
            have := Block.sig_finished b1
            have := congrArg Prod.fst this; simp only [Block.sig] at this
            rw [← this]; exact hk
        · exact hB.src q b hq hk
    · split at hq
      · rename_i e; subst e
        cases hq
        exact hB.qx _ _ _ _ hg (by rcases hkn with ⟨h1, -⟩ | ⟨h1, -⟩ <;> omega)
      · split at hq
        · rename_i hql
          cases h1 : cx.st.get q with
          | none => rw [h1] at hq; cases hq
          | some b1 =>
            rw [h1] at hq
            simp only [Option.map_some, Option.some.injEq] at hq
            obtain ⟨an1, mv1, rfl⟩ := Block.finished_piston hq
            obtain ⟨b2, hb2, hm2⟩ := list_cell_moving hW hql
            rw [h1] at hb2; cases hb2
            simp [Block.moving] at hm2; subst hm2
            exact absurd (hW.moving_piston _ _ _ _ _ h1) hk
        · exact hB.qx q _ _ _ hq hk
  · -- retraction: a pull lands just behind its frozen `-X` puller, so at `≤ B`
    refine ⟨fun q b hq hk => ?_, fun q st' an' k' hq hk => ?_⟩ <;>
      rw [hget] at hq
    · split at hq
      · cases hq; simp [isEmK, Block.kind] at hk
      · rcases mw_cases pulled_moveOK hq with ⟨h1, -, -⟩ | ⟨b0, hm, hb0, -, rfl⟩
        · rw [St.get_remove] at h1
          split at h1
          · cases h1
          · exact hB.src q b h1 hk
        · rw [Dir.opp_opp] at hm hb0
          rw [Block.startMoving_kind] at hk
          rw [St.get_remove] at hb0
          split at hb0
          · cases hb0
          · have hsrc := hB.src _ _ hb0 hk
            rw [Pos.add_x] at hsrc
            rcases dx_cases d with ⟨h1, -⟩ | ⟨h1, rfl⟩ | h1
            · omega
            · have hq' : q.add Dir.nx = (pos.add Dir.nx).add Dir.nx := pulled_mem hPL hm
              have hq2 : q = pos.add Dir.nx := Pos.add_inj.mp hq'
              have hqx := hB.qx pos _ _ 2 hg (by decide)
              rw [hq2, Pos.add_x]; simp [Dir.dx]; omega
            · omega
    · split at hq
      · rename_i e; subst e
        cases hq
        exact hB.qx _ _ _ 2 hg (by decide)
      · rcases mw_cases pulled_moveOK hq with ⟨h1, -, -⟩ | ⟨b0, -, -, -, he'⟩
        · rw [St.get_remove] at h1
          split at h1
          · cases h1
          · exact hB.qx q _ _ _ h1 hk
        · have := congrArg Block.moving he'; rw [Block.startMoving_moving] at this; cases this

theorem lbnd_tickStart {s : St} (hW : Wf s) {B : Int} (h : LBnd B s) : LBnd B (tickStart s) := by
  refine ⟨fun q b hq hk => ?_, fun q st an k hq hk => ?_⟩
  · rw [tickStart_get] at hq
    cases h1 : s.get q with
    | none => rw [h1] at hq; cases hq
    | some b1 =>
      rw [h1] at hq
      simp only [Option.map_some, Option.some.injEq] at hq
      refine h.src q b1 h1 ?_
      have := (tickStart_bits hW q).kind b1
      rw [hq] at this; rw [← this]; exact hk
  · obtain ⟨an', h'⟩ := mapBits_piston (tickStart_bits hW) (tickStart_get s) (tickStart_lists hW) hq
    exact h.qx q st an' k h' hk

/-- **One tick keeps the leapfrog bounds**, from a calm tick start with no leap above `B`. -/
theorem tick_lbnd {c : Config} {o : TickOracle} {s s' : St} {B : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hna : NoAngry (tickStart s)) (hnl : ∀ p, ¬ Leap B s p)
    (hBs : LBnd B s) (h : tick c o s = .ok s') : LBnd B s' := by
  obtain ⟨cx', V, he, -, ⟨-, -, hQ⟩, -⟩ := tick_inv hW hL h
    (fun cx V => StillInv (tickStart s) cx ∧ CalmInv (powerStage s).2 cx V ∧ LBnd B cx.st)
    ⟨fun q b hq _ _ => by rw [show (tickStart s).get q = some b from hq]; rfl,
     ⟨fun q _ d st an k hg => by
        cases an
        · rfl
        · exact absurd hg (hna q d st k false),
      fun p hp => by simp at hp, fun q hq => hq⟩,
     lbnd_tickStart hW hBs⟩
    (fun cx cx' V pos hI hQ hpos ht => ⟨stillInv_step hI hQ.1 hpos ht,
      calmInv_step hna hI hQ.2.1 hpos ht,
      turn_lbnd hPL hW hBs (hnl pos) hI hQ.1 hQ.2.1 hQ.2.2 hpos ht⟩)
  subst he
  exact hQ

/-- **The leapfrog rule, one tick (`THEORY.md` 1.21).** If a tick from a calm start breaks the
bounds `LBnd B` (some emitter ends above `B`, or a frozen `-X` piston above `B + 1`), then before
the tick some powered `+X` piston `p` had an emitter in its first cell `p + X`, and `p` is powered
(from a side `e ≠ +X`, directly or through a solid) by an emitter `r` *other than* `p + X`, with
`r.x ≤ B` and `p.x ≤ r.x + 2`: the pushed emitter lands at `≤ r.x + 4`. -/
theorem tick_leapfrog {c : Config} {o : TickOracle} {s s' : St} {B : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hna : NoAngry (tickStart s)) (hBs : LBnd B s)
    (h : tick c o s = .ok s') (hbreak : ¬ LBnd B s') :
    ∃ p, Leap B s p ∧ ∃ (e : Dir) (r : Pos) (nb : Block), e ≠ .px ∧
      (r = p.add e ∨ ∃ f, r = (p.add e).add f) ∧ s.get r = some nb ∧ isEmK nb.kind = true ∧
      r ≠ p.add .px ∧ r.x ≤ B ∧ p.x ≤ r.x + 2 := by
  by_cases hl : ∃ p, Leap B s p
  · obtain ⟨p, hlp⟩ := hl
    obtain ⟨hp, ⟨st, an, k, hg⟩, -, -⟩ := id hlp
    obtain ⟨e, r, nb, hed, hr, hnb, hknb, hne, hx⟩ := leap_other hp hg
    exact ⟨p, hlp, e, r, nb, hed, hr, hnb, hknb, hne, hBs.src _ _ hnb hknb, hx⟩
  · exact absurd (tick_lbnd hPL hW hL hna (fun p hp => hl ⟨p, hp⟩) hBs h) hbreak

/-- **The leapfrog rule along a run (`THEORY.md` 1.21).** At push limit 1, from a well-formed
state satisfying `LBnd B`, along a run whose tick starts are calm, if no state of the run has a
leap above `B` (a powered `+X` piston with an emitter in front that a push would put above `B`),
then every emitter stays at X `≤ B` and every frozen `-X` piston at X `≤ B + 1` forever. Any
number of emitters, pistons and other blocks. So the largest X of an emitter rises only through a
leap, which by `tick_leapfrog` is a push of one emitter by a piston that another emitter powers. -/
theorem pl1_leapfrog {c : Config} {o : Oracle} {s : St} {B : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hna : ∀ t, NoAngry (tickStart (stateAt c o s t)))
    (hnl : ∀ t p, ¬ Leap B (stateAt c o s t) p) (hBs : LBnd B s) :
    ∀ t, LBnd B (stateAt c o s t) := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  intro t
  induction t with
  | zero => exact hBs
  | succ t ih =>
    exact tick_lbnd hPL (hspec t).2.1 (hspec t).2.2.1 (hna t) (hnl t) ih (htk t)

/-- **One emitter never leaps.** With at most one observer, rod or redstone block, the hypothesis
of `pl1_leapfrog` holds by itself (`not_leap_of_one`), so `LBnd B` holds along the run: the
emitter part of `pl1_one_emitter`, without its bound on the other blocks. -/
theorem pl1_leapfrog_one {c : Config} {o : Oracle} {s : St} {B : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hna : ∀ t, NoAngry (tickStart (stateAt c o s t))) (hBs : LBnd B s) :
    ∀ t, LBnd B (stateAt c o s t) := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  have hRc : ∀ i, ((stateAt c o s i).cls isEmK).card ≤ 1 := by
    intro i
    induction i with
    | zero => exact hone
    | succ i ih =>
      rw [tick_cls_card (by decide) (hspec i).2.1 (hspec i).2.2.1 (htk i)]; exact ih
  exact pl1_leapfrog hPL hW hL hna (fun t p => not_leap_of_one (oneEm_of_card (hRc t)) p) hBs

end FF
