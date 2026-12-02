/-
**One power emitter in one chunk** (`THEORY.md` 1.20 in
`flyers/WIP/experiments/pl1_constructor_20261202`): `pl1_one_emitter` with no hypothesis on anger.

`pl1_one_emitter` (`Formal/PL1/OneEmitter.lean`) assumes calm tick starts
(`NoAngry (tickStart _)`). Its extension case only uses that a piston that fires in its turn is in
the power set of the tick, which `Formal/PL1/AngryPw.lean` gets in two other ways: from powered
angry pistons (`CalmInvP.fire`) and, with no hypothesis on anger, from one-chunk ticks
(`CalmInvM.fire`). This file does the same upgrade for one emitter as `AngryPw.lean` did for one
source.

* `turn_ebnd_of_fire`: `turn_ebnd` with the calm hypothesis replaced by "a piston that fires this
  turn is in the power set".
* `tick_ebnd_oneChunk`, `pl1_one_emitter_1ch`, `pl1_one_emitter_adv_1ch`: the bounds `EBnd B M`
  (with `B + 4 ≤ M`) and speed 0 along a run whose pistons are in one chunk at every time.
* `tick_ebnd'`, `pl1_one_emitter'`, `pl1_one_emitter_adv'`: the same under `AngryPw` at every
  tick start; the old theorem follows (`angryPw_of_noAngry`).
* `adv_of_ebnd`: the advance bound from `EBnd M0 (M0 + 4)` along the run, shared by both.
-/
import Formal.PL1.AngryPw
import Formal.PL1.OneEmitter

namespace FF

open Std

/-- `turn_ebnd`, with the calm hypothesis replaced by what the extension case uses: a piston
that fires in this turn is in the power set. -/
theorem turn_ebnd_of_fire {c : Config} {s : St} {cx cx' : Ctx} {V : List Pos} {pos : Pos}
    {B M : Int} (hPL : c.pushLimit = 1) (hWs : Wf s) (hone : OneEm s) (hBs : EBnd B M s)
    (hBM : B + 4 ≤ M)
    (hI : TickInv2 c (tickStart s) (powerStage s).2 cx V) (hG : StillInv (tickStart s) cx)
    (hfp : ∀ d st an, cx.st.get pos = some (.piston d st an 0 false) →
      (cx.powered.contains pos || an) = true → (powerStage s).2.contains pos = true)
    (hB : EBnd B M cx.st) (h : pistonTurn c cx pos = .ok cx') : EBnd B M cx'.st := by
  have hW := hI.base.wf
  rcases turn_cases hW h with ⟨rfl, -⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR, hfire⟩ |
      ⟨d, st, an, k, next, hg, hkn, hget, -⟩ | ⟨d, st, an, hg, hget, -, -, -⟩
  · exact hB
  · -- failed extension
    refine ⟨fun q b hq => ?_, fun q b hq hk => ?_, fun q st' an' k' hq hk => ?_⟩ <;>
      change (cx.st.set pos _).get q = _ at hq <;> rw [St.get_set] at hq
    · split at hq
      · rename_i e; subst e; exact hB.all _ _ hg
      · exact hB.all q b hq
    · split at hq
      · cases hq; simp [isEmK, Block.kind] at hk
      · exact hB.src q b hq hk
    · split at hq
      · cases hq; simp at hk
      · exact hB.qx q st' an' k' hq hk
  · -- extension: the piston is powered (directly or angry), by the emitter directly or through
    -- a solid
    have hpw := hfp d st an hg hfire
    obtain ⟨d', st', an', k', e, r, nb, hp', hed, hnb, hknb, hr⟩ :=
      powered_src (powerStage_pw_powered hpw)
    obtain ⟨b2, hb2, hs2⟩ := still_s hWs (hG pos _ hg rfl (by simp [Block.kind]))
    rw [hp'] at hb2; cases hb2
    have hdd : d' = d := by
      simp [Block.sig, Block.kind, Block.dir] at hs2; exact hs2.1
    subst d'
    have hxr : r.x ≤ B := hBs.src _ _ hnb hknb
    have hxe := src_x hr
    -- the pushed block is not the emitter
    have hnot : ∀ q b0, q ∈ S → cx.st.get q = some b0 → isEmK b0.kind = false := by
      intro q b0 hq hb0
      have hqf := disc_mem_first hPL hS hq
      subst hqf
      obtain ⟨b0', hb0', hi⟩ := discover_mem hS hq
      rw [hb0] at hb0'; cases hb0'
      cases hk : isEmK b0.kind
      · rfl
      · exfalso
        have hbm : b0.moving = false := by
          cases hm : b0.moving
          · rfl
          · simp [immovable, hm] at hi
        obtain ⟨b1, hb1, hs1⟩ := still_s hWs (hG _ b0 hb0 hbm (by
          intro ha; rw [ha] at hk; simp [isEmK] at hk))
        have hk1 : isEmK b1.kind = true := by
          have := congrArg Prod.fst hs1; simp only [Block.sig] at this; rw [this]; exact hk
        have hrq := hone _ _ _ _ hnb hb1 hknb hk1
        rcases hr with rfl | ⟨f, rfl⟩
        · exact hed (Pos.add_dir_inj hrq)
        · exact Pos.add2_ne_add pos e f d hrq
    have hposx := hB.all pos _ hg
    have hedx : d = .px → e.dx ≥ -1 := fun _ => by cases e <;> simp [Dir.dx]
    refine ⟨fun q b hq => ?_, fun q b hq hk => ?_, fun q st'' an'' k'' hq hk => ?_⟩ <;>
      rw [hR.get] at hq
    · split at hq
      · rename_i e'; subst e'; exact hposx
      · split at hq
        · rename_i e'; subst e'
          rw [Pos.add_x]
          rcases dx_cases d with ⟨h1, rfl⟩ | ⟨h1, -⟩ | h1
          · have := hedx rfl
            rw [h1]; omega
          · rw [h1]; omega
          · rw [h1]; omega
        · rcases mw_cases (discover_moveOK hS) hq with ⟨h1, -, -⟩ | ⟨b0, hm, -, -, -⟩
          · exact hB.all q b h1
          · have hrf := disc_mem_first hPL hS hm
            have hq' : q = (pos.add d).add d := by rw [← hrf]; simp
            subst hq'
            rw [Pos.add_x, Pos.add_x]
            rcases dx_cases d with ⟨h1, rfl⟩ | ⟨h1, -⟩ | h1
            · have := hedx rfl
              rw [h1]; omega
            · rw [h1]; omega
            · rw [h1]; omega
    · split at hq
      · cases hq; simp [isEmK, Block.kind] at hk
      · split at hq
        · cases hq; simp [isEmK, Block.kind] at hk
        · rcases mw_cases (discover_moveOK hS) hq with ⟨h1, -, -⟩ | ⟨b0, hm, hb0, -, rfl⟩
          · exact hB.src q b h1 hk
          · have hsk : isEmK b0.startMoving.kind = isEmK b0.kind := by
              rw [Block.startMoving_kind]
            rw [hsk, hnot _ _ hm hb0] at hk; cases hk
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
    refine ⟨fun q b hq => ?_, fun q b hq hk => ?_, fun q st' an' k' hq hk => ?_⟩ <;>
      rw [hget] at hq
    · split at hq
      · rename_i e; subst e; exact hB.all _ _ hg
      · split at hq
        · cases h1 : cx.st.get q with
          | none => rw [h1] at hq; cases hq
          | some b1 => exact hB.all q b1 h1
        · exact hB.all q b hq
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
  · -- retraction
    have hpx := hB.all pos _ hg
    refine ⟨fun q b hq => ?_, fun q b hq hk => ?_, fun q st' an' k' hq hk => ?_⟩ <;>
      rw [hget] at hq
    · split at hq
      · rename_i e; subst e; exact hpx
      · rename_i hqp
        rcases mw_cases pulled_moveOK hq with ⟨h1, -, -⟩ | ⟨b0, hm, hb0, -, -⟩
        · rw [St.get_remove] at h1
          split at h1
          · cases h1
          · exact hB.all q b h1
        · rw [Dir.opp_opp] at hm hb0
          rw [St.get_remove] at hb0
          split at hb0
          · cases hb0
          · have hsrc := hB.all _ _ hb0
            rw [Pos.add_x] at hsrc
            rcases dx_cases d with ⟨h1, -⟩ | ⟨h1, rfl⟩ | h1
            · omega
            · have hq' : q.add Dir.nx = (pos.add Dir.nx).add Dir.nx := pulled_mem hPL hm
              have hq2 : q = pos.add Dir.nx := Pos.add_inj.mp hq'
              have hqx := hB.qx pos _ _ 2 hg (by decide)
              rw [hq2, Pos.add_x]; simp [Dir.dx]; omega
            · omega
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

/-- The emitter count never changes along the run. -/
theorem stateAt_em_card {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (hone : (s.cls isEmK).card ≤ 1) : ∀ i, ((stateAt c o s i).cls isEmK).card ≤ 1 := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  intro i
  induction i with
  | zero => exact hone
  | succ i ih =>
    rw [tick_cls_card (by decide) (hspec i).2.1 (hspec i).2.2.1 (htk i)]; exact ih

/-- The advance bound from bounds on every state: if every block of every state of the run is at
X `≤ M0 + 4` (`EBnd M0 (M0 + 4)`), the run never advances by more than a constant. -/
theorem adv_of_ebnd {c : Config} {o : Oracle} {s : St} {M0 : Int} (hW : Wf s) (hL : ListsOK c s)
    (hb : ∀ t, EBnd M0 (M0 + 4) (stateAt c o s t)) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  cases hm : s.minX? with
  | none =>
    refine ⟨0, ?_⟩
    rintro t d ⟨s', x, x', -, hx, -, -⟩
    rw [hm] at hx; cases hx
  | some x0 =>
    refine ⟨M0 + 4 - x0, ?_⟩
    rintro t d ⟨s', x, x', hrun, hx, hx', hd⟩
    rw [hm] at hx; cases hx
    have hs' : s' = stateAt c o s t := by
      have := (stateAt_spec (o := o) hW hL t).1
      rw [hrun] at this; cases this; rfl
    subst hs'
    -- the minimum X is the X of some cell
    unfold St.minX? at hx'
    have hmem := List.min?_mem hx'
    obtain ⟨q, hq, rfl⟩ := List.mem_map.mp hmem
    rw [ExtTreeMap.mem_keys] at hq
    obtain ⟨b, hb'⟩ : ∃ b, (stateAt c o s t).get q = some b := by
      cases h' : (stateAt c o s t).world[q]? with
      | none =>
        have := ExtTreeMap.mem_iff_isSome_getElem?.mp hq
        rw [h'] at this; simp at this
      | some b => exact ⟨b, h'⟩
    have := (hb t).all q b hb'
    have h1 : (q.x : ℚ) ≤ M0 + 4 := by exact_mod_cast this
    linarith

/-! ### One chunk -/

/-- **One tick keeps the bounds** when all pistons are in one chunk at its start. -/
theorem tick_ebnd_oneChunk {c : Config} {o : TickOracle} {s s' : St} {B M : Int}
    (hPL : c.pushLimit = 1) (hW : Wf s) (hL : ListsOK c s) (hone : OneEm s)
    (hoc : OneChunk c s) (hBM : B + 4 ≤ M) (hBs : EBnd B M s) (h : tick c o s = .ok s') :
    EBnd B M s' := by
  obtain ⟨cx', V, he, -, ⟨-, -, hQ⟩, -⟩ := tick_inv_oneChunk hW hL hoc h
    (fun cx V => StillInv (tickStart s) cx ∧ CalmInvM (tickStart s) (powerStage s).2 cx V ∧
      EBnd B M cx.st)
    ⟨fun q b hq _ _ => by rw [show (tickStart s).get q = some b from hq]; rfl,
     calmInvM_start, ebnd_tickStart hW hBs⟩
    (fun cx cx' V pos hI hQ hpos hR ht => ⟨stillInv_step hI hQ.1 hpos ht,
      calmInvM_step hI hQ.2.1 hpos hR ht,
      turn_ebnd_of_fire hPL hW hone hBs hBM hI hQ.1
        (fun _ _ _ hg hf => hQ.2.1.fire hpos hR hg hf) hQ.2.2 ht⟩)
  subst he
  exact hQ

/-- **One power emitter is not enough at push limit 1, in one chunk (`THEORY.md` 1.20).** At push
limit 1, from a well-formed state with at most one observer, rod or redstone block (any number of
solid blocks, pistons and other blocks), along a run in which all pistons are in one chunk at
every time, the bounds `EBnd B M` (with `B + 4 ≤ M`) hold at every time: no block ever gets
beyond `M`. Any number of pistons, in any facings. No hypothesis on anger. -/
theorem pl1_one_emitter_1ch {c : Config} {o : Oracle} {s : St} {B M : Int}
    (hPL : c.pushLimit = 1) (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hoc : ∀ t, OneChunk c (stateAt c o s t))
    (hBM : B + 4 ≤ M) (hBs : EBnd B M s) : ∀ t, EBnd B M (stateAt c o s t) := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  have hRc := stateAt_em_card (o := o) hW hL hone
  intro t
  induction t with
  | zero => exact hBs
  | succ t ih =>
    exact tick_ebnd_oneChunk hPL (hspec t).2.1 (hspec t).2.2.1 (oneEm_of_card (hRc t)) (hoc t)
      hBM ih (htk t)

/-- **Speed 0 with one power emitter at push limit 1, in one chunk.** Under the hypotheses of
`pl1_one_emitter_1ch` (the bounds taken from the start state), the run never advances by more
than a constant. -/
theorem pl1_one_emitter_adv_1ch {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hoc : ∀ t, OneChunk c (stateAt c o s t)) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  obtain ⟨M0, hM0⟩ := exists_max_x s
  have hB0 : EBnd M0 (M0 + 4) s :=
    ⟨fun q b h => (hM0 q b h).trans (by omega), fun q b h _ => hM0 q b h,
      fun q st an k h _ => (hM0 q _ h).trans (by omega)⟩
  exact adv_of_ebnd hW hL (pl1_one_emitter_1ch hPL hW hL hone hoc (_root_.le_refl _) hB0)

/-! ### Powered angry pistons -/

/-- **One tick keeps the bounds**, when the angry pistons of the tick start are powered. -/
theorem tick_ebnd' {c : Config} {o : TickOracle} {s s' : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : OneEm s)
    (hap : AngryPw (tickStart s) (powerStage s).2)
    (hBM : B + 4 ≤ M) (hBs : EBnd B M s) (h : tick c o s = .ok s') : EBnd B M s' := by
  obtain ⟨cx', V, he, -, ⟨-, -, hQ⟩, -⟩ := tick_inv hW hL h
    (fun cx V => StillInv (tickStart s) cx ∧ CalmInvP (powerStage s).2 cx V ∧ EBnd B M cx.st)
    ⟨fun q b hq _ _ => by rw [show (tickStart s).get q = some b from hq]; rfl,
     calmInvP_start hap, ebnd_tickStart hW hBs⟩
    (fun cx cx' V pos hI hQ hpos ht => ⟨stillInv_step hI hQ.1 hpos ht,
      calmInvP_step hap hI hQ.2.1 hpos ht,
      turn_ebnd_of_fire hPL hW hone hBs hBM hI hQ.1
        (fun _ _ _ hg hf => hQ.2.1.fire hpos hg hf) hQ.2.2 ht⟩)
  subst he
  exact hQ

/-- **One power emitter is not enough at push limit 1 (`THEORY.md` 1.20), with powered angry
pistons.** At push limit 1, from a well-formed state with at most one observer, rod or redstone
block, along a run in which every angry piston at a tick start is in that tick's power set, the
bounds `EBnd B M` (with `B + 4 ≤ M`) hold at every time. Implies `pl1_one_emitter`
(`angryPw_of_noAngry`). -/
theorem pl1_one_emitter' {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hap : ∀ t, AngryPw (tickStart (stateAt c o s t)) (powerStage (stateAt c o s t)).2)
    (hBM : B + 4 ≤ M) (hBs : EBnd B M s) : ∀ t, EBnd B M (stateAt c o s t) := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  have hRc := stateAt_em_card (o := o) hW hL hone
  intro t
  induction t with
  | zero => exact hBs
  | succ t ih =>
    exact tick_ebnd' hPL (hspec t).2.1 (hspec t).2.2.1 (oneEm_of_card (hRc t)) (hap t) hBM ih
      (htk t)

/-- **Speed 0 with one power emitter at push limit 1, with powered angry pistons.** Under the
hypotheses of `pl1_one_emitter'` (the bounds taken from the start state), the run never advances
by more than a constant. Implies `pl1_one_emitter_adv` (`angryPw_of_noAngry`). -/
theorem pl1_one_emitter_adv' {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hap : ∀ t, AngryPw (tickStart (stateAt c o s t)) (powerStage (stateAt c o s t)).2) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  obtain ⟨M0, hM0⟩ := exists_max_x s
  have hB0 : EBnd M0 (M0 + 4) s :=
    ⟨fun q b h => (hM0 q b h).trans (by omega), fun q b h _ => hM0 q b h,
      fun q st an k h _ => (hM0 q _ h).trans (by omega)⟩
  exact adv_of_ebnd hW hL (pl1_one_emitter' hPL hW hL hone hap (_root_.le_refl _) hB0)

/-- The old theorem from the new one. -/
example {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hna : ∀ t, NoAngry (tickStart (stateAt c o s t)))
    (hBM : B + 4 ≤ M) (hBs : EBnd B M s) : ∀ t, EBnd B M (stateAt c o s t) :=
  pl1_one_emitter' hPL hW hL hone (fun t => angryPw_of_noAngry (hna t)) hBM hBs

end FF
