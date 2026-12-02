/-
**Angry pistons are powered** (`THEORY.md` 1.15 step 1 / 1.16 in
`flyers/WIP/experiments/pl1_constructor_20261202`).

With a permanent source (a rod or a redstone block), a powered piston whose extension fails
becomes angry and stays powered, so calm tick starts (`NoAngry (tickStart _)`) are false for many
honest machines. What the proofs need is weaker: every angry piston at a tick start is in the
power set of that tick (`AngryPw`). An angry powered piston extends exactly like a powered one,
so every extension of the tick is still powered in its own tick.

* `CalmInvP`, `calmInvP_step`: `CalmInv` / `calmInv_step` with `AngryPw` in place of `NoAngry`;
  an unvisited nonmoving angry piston is in the power set.
* `tick_tokenFree'`, `tokenFree_of_angryPw`: such ticks are token-free.
* `pl1_one_source'`, `pl1_one_source_adv'`: `pl1_one_source` / `pl1_one_source_adv` under
  `AngryPw` at every tick start; `angryPw_of_noAngry` shows the old hypothesis implies it.
* `AngryPw` is *not* an invariant (`not_angryPw_of_moving`: a moving angry piston, e.g. one that
  failed in its own turn and was pushed later in the same tick, is never in the power set).
  Angry clearing only gives the nonmoving half (`tickStart_angry_pw`).
* One chunk: `CalmInvM` (an unpowered nonmoving angry piston held a moving angry piston at the
  tick start) and `tick_inv_oneChunk` (in a tick whose pistons start in one chunk, no turn is
  taken at a cell that held a moving piston at the tick start) give `tick_tokenFree_oneChunk`
  with no hypothesis on anger, and `pl1_one_source_1ch`, `pl1_one_source_adv_1ch`,
  `pl1_one_obs_adv_1ch` under `∀ t, OneChunk c (stateAt c o s t)`.
-/
import Formal.PL1.OneSource

namespace FF

open Std

/-- Every angry piston (moving or not) of `s0` is in the power set `pw`. -/
def AngryPw (s0 : St) (pw : ExtTreeSet Pos) : Prop :=
  ∀ p d st k mv, s0.get p = some (.piston d st true k mv) → pw.contains p = true

theorem angryPw_of_noAngry {s0 : St} {pw : ExtTreeSet Pos} (h : NoAngry s0) : AngryPw s0 pw :=
  fun p d st k mv hg => absurd hg (h p d st k mv)

/-- Within a tick: unvisited nonmoving angry pistons are in the power set, every visited piston
in state 1 is in the power set, and the context's power cache is part of the power set. -/
def CalmInvP (pw : ExtTreeSet Pos) (cx : Ctx) (V : List Pos) : Prop :=
  (∀ q, q ∉ V → ∀ d st k, cx.st.get q = some (.piston d st true k false) →
    pw.contains q = true) ∧
  (∀ p ∈ V, HasState cx.st p 1 → pw.contains p = true) ∧
  (∀ q, cx.powered.contains q = true → pw.contains q = true)

theorem calmInvP_start {s : St} (hap : AngryPw (tickStart s) (powerStage s).2) :
    CalmInvP (powerStage s).2 ⟨tickStart s, (powerStage s).2⟩ [] :=
  ⟨fun q _ d st k hg => hap q d st k false hg, fun p hp => by simp at hp, fun q hq => hq⟩

/-- A piston about to fire in an unvisited turn is in the power set. -/
theorem CalmInvP.fire {pw : ExtTreeSet Pos} {cx : Ctx} {V : List Pos} {pos : Pos}
    (hC : CalmInvP pw cx V) (hpos : pos ∉ V) {d : Dir} {st an : Bool}
    (hg : cx.st.get pos = some (.piston d st an 0 false))
    (hfire : (cx.powered.contains pos || an) = true) : pw.contains pos = true := by
  cases an
  · simp only [Bool.or_false] at hfire
    exact hC.2.2 pos hfire
  · exact hC.1 pos hpos d st 0 hg

theorem calmInvP_step {c : Config} {s0 : St} {pw : ExtTreeSet Pos} {cx cx' : Ctx} {V : List Pos}
    {pos : Pos} (hap : AngryPw s0 pw) (hI : TickInv2 c s0 pw cx V) (hC : CalmInvP pw cx V)
    (hpos : pos ∉ V) (h : pistonTurn c cx pos = .ok cx') : CalmInvP pw cx' (V ++ [pos]) := by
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
    rcases hcases with ⟨rfl, -⟩ | ⟨d', st', an', hg', rfl⟩ | ⟨d', st', an', S, hg', hS, hR, -⟩ |
        ⟨d', st', an', k', next, hg', -, hget, -⟩ | ⟨d', st', an', hg', hget, -, -, -⟩
    · exact hA q hqV d st k hg
    · change (cx.st.set pos _).get q = _ at hg
      rw [St.get_set_ne (Ne.symm hqp)] at hg
      exact hA q hqV d st k hg
    · rw [hR.get, if_neg hqp] at hg
      split at hg
      · cases hg
      · rcases mw_cases (discover_moveOK hS) hg with ⟨h1, -, -⟩ | ⟨b0, -, -, -, he⟩
        · exact hA q hqV d st k h1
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
            have han : an1 = true := by
              simp [Block.finished, Block.withMoving] at hg; exact hg.2.2.1
            subst han
            exact hap q d1 st1 k1 mv1 h1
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
      rcases hcases with ⟨rfl, hk⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR, hfire⟩ |
          ⟨d, st, an, k, next, hg, hkn, hget, -⟩ | ⟨d, st, an, hg, hget, -, -, -⟩
      · obtain ⟨d, st, an, hg⟩ := h1p
        rcases hk d st an 1 hg with h | h <;> simp at h
      · obtain ⟨d', st', an', hg'⟩ := h1p
        change (cx.st.set p _).get p = _ at hg'
        rw [St.get_set] at hg'; simp at hg'
      · exact hC.fire hpos hg hfire
      · obtain ⟨d', st', an', hg'⟩ := h1p
        rw [hget, if_pos rfl] at hg'
        simp only [Option.some.injEq, Block.piston.injEq] at hg'
        obtain ⟨-, -, -, hn, -⟩ := hg'
        subst hn
        rcases hkn with ⟨-, h2⟩ | ⟨-, h2⟩ <;> simp at h2
      · obtain ⟨d', st', an', hg'⟩ := h1p
        rw [hget, if_pos rfl] at hg'; simp at hg'

/-- **A tick whose angry pistons are powered is token-free**: every piston that extends in the
tick is in the power set. -/
theorem tick_tokenFree' {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (hap : AngryPw (tickStart s) (powerStage s).2) (h : tick c o s = .ok s') :
    ∀ p, HasState s' p 1 → (powerStage s).2.contains p = true := by
  obtain ⟨cx', V, he, hI, ⟨-, hB, -⟩, hvis⟩ := tick_inv hW hL h
    (fun cx V => CalmInvP (powerStage s).2 cx V) (calmInvP_start hap)
    (fun cx cx' V pos hI hQ hpos ht => calmInvP_step hap hI hQ hpos ht)
  subst he
  intro p h1
  have hpV : p ∈ V := by
    by_contra hpV
    obtain ⟨d, st, an, hg⟩ := h1
    have := (hI.base.frozen p hpV d st an 1).mp ⟨by decide, hg⟩
    exact hpV (hvis p ⟨d, st, an, 1, this⟩)
  exact hB p hpV h1

/-- A run whose tick starts have only powered angry pistons is token-free. -/
theorem tokenFree_of_angryPw {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (hap : ∀ t, AngryPw (tickStart (stateAt c o s t)) (powerStage (stateAt c o s t)).2) :
    TokenFree c o s := fun t =>
  tick_tokenFree' (stateAt_spec (o := o) hW hL t).2.1 (stateAt_spec (o := o) hW hL t).2.2.1
    (hap t) (tick_stateAt hW hL t)

/-! ### One source, with powered angry pistons -/

/-- `turn_bnd`, with the calm hypothesis replaced by what the extension case uses: a piston
that fires in this turn is in the power set. -/
theorem turn_bnd_of_fire {c : Config} {s : St} {cx cx' : Ctx} {V : List Pos} {pos : Pos}
    {B M : Int} (hPL : c.pushLimit = 1) (hWs : Wf s)
    (hnoobs : ∀ q b, s.get q = some b → b.kind ≠ .observer)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneRR s) (hBs : Bnd B M s)
    (hBM : B + 3 ≤ M)
    (hI : TickInv2 c (tickStart s) (powerStage s).2 cx V) (hG : StillInv (tickStart s) cx)
    (hfp : ∀ d st an, cx.st.get pos = some (.piston d st an 0 false) →
      (cx.powered.contains pos || an) = true → (powerStage s).2.contains pos = true)
    (hB : Bnd B M cx.st) (h : pistonTurn c cx pos = .ok cx') : Bnd B M cx'.st := by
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
      · cases hq; simp [isRRK, Block.kind] at hk
      · exact hB.src q b hq hk
    · split at hq
      · cases hq; simp at hk
      · exact hB.qx q st' an' k' hq hk
  · -- extension: the piston is powered (directly or angry), by the source on a non-front side
    have hpw := hfp d st an hg hfire
    obtain ⟨d', st', an', k', e, nb, hp', hed, hnb, hknb⟩ :=
      powered_side_rr hnoobs hhard (powerStage_pw_powered hpw)
    obtain ⟨b2, hb2, hs2⟩ := still_s hWs (hG pos _ hg rfl (by simp [Block.kind]))
    rw [hp'] at hb2; cases hb2
    have hdd : d' = d := by
      simp [Block.sig, Block.kind, Block.dir] at hs2; exact hs2.1
    subst d'
    have hxe : (pos.add e).x ≤ B := hBs.src _ _ hnb hknb
    rw [Pos.add_x] at hxe
    -- the pushed block is not the source
    have hnot : ∀ r b0, r ∈ S → cx.st.get r = some b0 → isRRK b0.kind = false := by
      intro r b0 hr hb0
      have hrf := disc_mem_first hPL hS hr
      subst hrf
      obtain ⟨b0', hb0', hi⟩ := discover_mem hS hr
      rw [hb0] at hb0'; cases hb0'
      cases hk : isRRK b0.kind
      · rfl
      · exfalso
        have hbm : b0.moving = false := by
          cases hm : b0.moving
          · rfl
          · simp [immovable, hm] at hi
        obtain ⟨b1, hb1, hs1⟩ := still_s hWs (hG _ b0 hb0 hbm (by
          intro ha; rw [ha] at hk; simp [isRRK] at hk))
        have hk1 : isRRK b1.kind = true := by
          have := congrArg Prod.fst hs1; simp only [Block.sig] at this; rw [this]; exact hk
        exact hed (Pos.add_dir_inj (hone _ _ _ _ hnb hb1 hknb hk1))
    have hposx := hB.all pos _ hg
    refine ⟨fun q b hq => ?_, fun q b hq hk => ?_, fun q st'' an'' k'' hq hk => ?_⟩ <;>
      rw [hR.get] at hq
    · split at hq
      · rename_i e'; subst e'; exact hposx
      · split at hq
        · rename_i e'; subst e'
          rw [Pos.add_x]
          rcases dx_cases d with ⟨h1, rfl⟩ | ⟨h1, -⟩ | h1
          · have : e.dx ≥ -1 := by cases e <;> simp_all [Dir.dx]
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
            · have : e.dx ≥ -1 := by cases e <;> simp_all [Dir.dx]
              rw [h1]; omega
            · rw [h1]; omega
            · rw [h1]; omega
    · split at hq
      · cases hq; simp [isRRK, Block.kind] at hk
      · split at hq
        · cases hq; simp [isRRK, Block.kind] at hk
        · rcases mw_cases (discover_moveOK hS) hq with ⟨h1, -, -⟩ | ⟨b0, hm, hb0, -, rfl⟩
          · exact hB.src q b h1 hk
          · rw [Block.startMoving_kind, hnot _ _ hm hb0] at hk; cases hk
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
      · cases hq; simp [isRRK, Block.kind] at hk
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
      · cases hq; simp [isRRK, Block.kind] at hk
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

/-- **One tick keeps the bounds**, when the angry pistons of the tick start are powered. -/
theorem tick_bnd' {c : Config} {o : TickOracle} {s s' : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hnoobs : ∀ q b, s.get q = some b → b.kind ≠ .observer)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneRR s)
    (hap : AngryPw (tickStart s) (powerStage s).2)
    (hBM : B + 3 ≤ M) (hBs : Bnd B M s) (h : tick c o s = .ok s') : Bnd B M s' := by
  obtain ⟨cx', V, he, -, ⟨-, -, hQ⟩, -⟩ := tick_inv hW hL h
    (fun cx V => StillInv (tickStart s) cx ∧ CalmInvP (powerStage s).2 cx V ∧ Bnd B M cx.st)
    ⟨fun q b hq _ _ => by rw [show (tickStart s).get q = some b from hq]; rfl,
     calmInvP_start hap, bnd_tickStart hW hBs⟩
    (fun cx cx' V pos hI hQ hpos ht => ⟨stillInv_step hI hQ.1 hpos ht,
      calmInvP_step hap hI hQ.2.1 hpos ht,
      turn_bnd_of_fire hPL hW hnoobs hhard hone hBs hBM hI hQ.1
        (fun _ _ _ hg hf => hQ.2.1.fire hpos hg hf) hQ.2.2 ht⟩)
  subst he
  exact hQ

/-- **One source is not enough at push limit 1 (`THEORY.md` 1.16, token-free), with powered
angry pistons.** At push limit 1, from a well-formed state with no observer and no solid block
and at most one rod or redstone block, along a run in which every angry piston at a tick start is
in that tick's power set, the bounds `Bnd B M` (with `B + 3 ≤ M`) hold at every time: no block
ever gets beyond `M`. Any number of pistons, in any facings. Implies `pl1_one_source`
(`angryPw_of_noAngry`). -/
theorem pl1_one_source' {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s)
    (hK : ∀ q b, s.get q = some b → b.kind ≠ .observer ∧
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hone : (s.cls isRRK).card ≤ 1)
    (hap : ∀ t, AngryPw (tickStart (stateAt c o s t)) (powerStage (stateAt c o s t)).2)
    (hBM : B + 3 ≤ M) (hBs : Bnd B M s) : ∀ t, Bnd B M (stateAt c o s t) := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  have hobs := stateAt_kindsOK (P := fun k => k ≠ .observer) (o := o) hW hL
    (fun q b h _ => (hK q b h).1)
  have hhard := stateAt_no_hard hW hL (fun q b h => (hK q b h).2)
  have hRc : ∀ i, ((stateAt c o s i).cls isRRK).card ≤ 1 := by
    intro i
    induction i with
    | zero => exact hone
    | succ i ih =>
      rw [tick_cls_card (by decide) (hspec i).2.1 (hspec i).2.2.1 (htk i)]; exact ih
  intro t
  induction t with
  | zero => exact hBs
  | succ t ih =>
    refine tick_bnd' hPL (hspec t).2.1 (hspec t).2.2.1 ?_ (hhard o t) (oneRR_of_card (hRc t))
      (hap t) hBM ih (htk t)
    intro q b hq hk
    exact hobs t q b hq (by rw [hk]; decide) hk

/-- **Speed 0 with one source at push limit 1, with powered angry pistons.** Under the
hypotheses of `pl1_one_source'` (the bounds taken from the start state), the run never advances
by more than a constant. Implies `pl1_one_source_adv` (`angryPw_of_noAngry`). -/
theorem pl1_one_source_adv' {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s)
    (hK : ∀ q b, s.get q = some b → b.kind ≠ .observer ∧
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hone : (s.cls isRRK).card ≤ 1)
    (hap : ∀ t, AngryPw (tickStart (stateAt c o s t)) (powerStage (stateAt c o s t)).2) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  obtain ⟨M0, hM0⟩ := exists_max_x s
  have hB0 : Bnd M0 (M0 + 3) s :=
    ⟨fun q b h => (hM0 q b h).trans (by omega), fun q b h _ => hM0 q b h,
      fun q st an k h _ => (hM0 q _ h).trans (by omega)⟩
  have hb := pl1_one_source' hPL hW hL hK hone hap (_root_.le_refl _) hB0
  cases hm : s.minX? with
  | none =>
    refine ⟨0, ?_⟩
    rintro t d ⟨s', x, x', -, hx, -, -⟩
    rw [hm] at hx; cases hx
  | some x0 =>
    refine ⟨M0 + 3 - x0, ?_⟩
    rintro t d ⟨s', x, x', hrun, hx, hx', hd⟩
    rw [hm] at hx; cases hx
    have hs' : s' = stateAt c o s t := by
      have := (stateAt_spec (o := o) hW hL t).1
      rw [hrun] at this; cases this; rfl
    subst hs'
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
    have h1 : (q.x : ℚ) ≤ M0 + 3 := by exact_mod_cast this
    have h2 : (x0 : ℚ) ≤ x0 := _root_.le_refl _
    linarith

/-- The old theorem from the new one. -/
example {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s)
    (hK : ∀ q b, s.get q = some b → b.kind ≠ .observer ∧
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hone : (s.cls isRRK).card ≤ 1) (hna : ∀ t, NoAngry (tickStart (stateAt c o s t)))
    (hBM : B + 3 ≤ M) (hBs : Bnd B M s) : ∀ t, Bnd B M (stateAt c o s t) :=
  pl1_one_source' hPL hW hL hK hone (fun t => angryPw_of_noAngry (hna t)) hBM hBs

/-! ### One chunk

`AngryPw` itself is not an invariant: a powered piston that fails in its own turn and is then
pushed by a later turn of the same tick is moving and angry at the next tick start, and the power
set holds only nonmoving pistons (`not_angryPw_of_moving`). What angry clearing gives at every
tick start is the nonmoving half (`tickStart_angry_pw`). When all pistons sit in one chunk at the
tick start, a piston that is moving at the tick start gets no turn in that tick (it is not among
its chunk's candidates, read when the chunk's turn starts, which is the tick start), so a
nonmoving angry piston that is not in the power set (one finished during the tick) never fires:
the tick is still token-free (`tick_tokenFree_oneChunk`). -/

/-- At a tick start every nonmoving angry piston is in the power set (angry clearing). -/
theorem tickStart_angry_pw {s : St} {q : Pos} {d : Dir} {st : Bool} {k : Fin 4}
    (h : (tickStart s).get q = some (.piston d st true k false)) :
    (powerStage s).2.contains q = true := by
  rw [tickStart_get] at h
  cases hq : s.get q with
  | none => rw [hq] at h; cases h
  | some b =>
    rw [hq] at h
    simp only [Option.map_some, Option.some.injEq, Function.comp] at h
    cases b with
    | piston d' st' an' k' mv' =>
      cases mv'
      · simp only [unpulse, calmAt] at h
        split at h
        · assumption
        · simp at h
      · simp [unpulse, calmAt] at h
    | observer d' p m => cases p <;> simp [unpulse, calmAt] at h
    | plain kk m => simp [unpulse, calmAt] at h
    | rod d' m => simp [unpulse, calmAt] at h

/-- **`AngryPw` fails at the tick start after any state with a moving angry piston**: the power
set holds only nonmoving pistons, and angry clearing keeps the anger of moving ones. -/
theorem not_angryPw_of_moving {s : St} {p : Pos} {d : Dir} {st : Bool} {k : Fin 4}
    (h : s.get p = some (.piston d st true k true)) :
    ¬ AngryPw (tickStart s) (powerStage s).2 := by
  intro hap
  have h' : (tickStart s).get p = some (.piston d st true k true) := by
    rw [tickStart_get, h]; rfl
  obtain ⟨d', st', an', k', hg⟩ := powerStage_pw_piston (hap p d st k true h')
  rw [h] at hg; cases hg

/-- All pistons of `s` are in one chunk. -/
def OneChunk (c : Config) (s : St) : Prop :=
  ∃ ch : Chunk, ∀ q b, s.get q = some b → b.kind = .piston → c.chunkOf q = ch

/-- `pos` holds no moving piston in `s0`. -/
def NoMovP (s0 : St) (pos : Pos) : Prop :=
  ∀ d st an k, s0.get pos ≠ some (.piston d st an k true)

/-- Within a tick: an unvisited nonmoving angry piston is in the power set or held a moving
angry piston at the tick start (it was finished during the tick); every visited piston in
state 1 is in the power set; the context's power cache is part of the power set. -/
def CalmInvM (s0 : St) (pw : ExtTreeSet Pos) (cx : Ctx) (V : List Pos) : Prop :=
  (∀ q, q ∉ V → ∀ d st k, cx.st.get q = some (.piston d st true k false) →
    pw.contains q = true ∨ ∃ d' st' k', s0.get q = some (.piston d' st' true k' true)) ∧
  (∀ p ∈ V, HasState cx.st p 1 → pw.contains p = true) ∧
  (∀ q, cx.powered.contains q = true → pw.contains q = true)

theorem calmInvM_start {s : St} :
    CalmInvM (tickStart s) (powerStage s).2 ⟨tickStart s, (powerStage s).2⟩ [] :=
  ⟨fun _ _ _ _ _ hg => Or.inl (tickStart_angry_pw hg), fun p hp => by simp at hp,
    fun q hq => hq⟩

/-- A piston that held no moving piston at the tick start and fires in an unvisited turn is in
the power set. -/
theorem CalmInvM.fire {s0 : St} {pw : ExtTreeSet Pos} {cx : Ctx} {V : List Pos} {pos : Pos}
    (hC : CalmInvM s0 pw cx V) (hpos : pos ∉ V) (hR : NoMovP s0 pos) {d : Dir} {st an : Bool}
    (hg : cx.st.get pos = some (.piston d st an 0 false))
    (hfire : (cx.powered.contains pos || an) = true) : pw.contains pos = true := by
  cases an
  · simp only [Bool.or_false] at hfire
    exact hC.2.2 pos hfire
  · rcases hC.1 pos hpos d st 0 hg with h | ⟨d', st', k', h⟩
    · exact h
    · exact absurd h (hR d' st' true k')

theorem calmInvM_step {c : Config} {s0 : St} {pw : ExtTreeSet Pos} {cx cx' : Ctx}
    {V : List Pos} {pos : Pos} (hI : TickInv2 c s0 pw cx V) (hC : CalmInvM s0 pw cx V)
    (hpos : pos ∉ V) (hR : NoMovP s0 pos) (h : pistonTurn c cx pos = .ok cx') :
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
      · exact hC.fire hpos hR hg hfire
      · obtain ⟨d', st', an', hg'⟩ := h1p
        rw [hget, if_pos rfl] at hg'
        simp only [Option.some.injEq, Block.piston.injEq] at hg'
        obtain ⟨-, -, -, hn, -⟩ := hg'
        subst hn
        rcases hkn with ⟨-, h2⟩ | ⟨-, h2⟩ <;> simp at h2
      · obtain ⟨d', st', an', hg'⟩ := h1p
        rw [hget, if_pos rfl] at hg'; simp at hg'

/-! #### Folds whose turns satisfy a side condition -/

section FoldR
variable {c : Config} {s0 : St} {pw0 : ExtTreeSet Pos}

theorem inv_foldR (R : Pos → Prop) (Q : Ctx → List Pos → Prop)
    (hstep : ∀ cx cx' V pos, TickInv2 c s0 pw0 cx V → Q cx V → pos ∉ V → R pos →
      pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos]))
    (ps : List Pos) : ∀ (cx : Ctx) (V : List Pos), TickInv2 c s0 pw0 cx V →
    Q cx V → ps.Nodup → (∀ p ∈ ps, p ∉ V) → (∀ p ∈ ps, R p) →
    ∃ cx', ps.foldlM (pistonTurn c) cx = .ok cx' ∧ TickInv2 c s0 pw0 cx' (V ++ ps) ∧
      Q cx' (V ++ ps) := by
  induction ps with
  | nil => intro cx V hI hP _ _ _; exact ⟨cx, rfl, by simpa using hI, by simpa using hP⟩
  | cons p ps ih =>
    intro cx V hI hP hnd hdis hR
    obtain ⟨cx1, h1, hI1⟩ := tickInv2_step hI (hdis p (by simp))
    have hP1 := hstep cx cx1 V p hI hP (hdis p (by simp)) (hR p (by simp)) h1
    have hnd' := List.nodup_cons.mp hnd
    obtain ⟨cx', h', hI', hP'⟩ := ih cx1 (V ++ [p]) hI1 hP1 hnd'.2 (by
      intro q hq hqV
      rcases List.mem_append.mp hqV with h | h
      · exact hdis q (by simp [hq]) h
      · simp at h; subst h; exact hnd'.1 hq) (fun q hq => hR q (by simp [hq]))
    refine ⟨cx', ?_, by simpa using hI', by simpa using hP'⟩
    simp only [List.foldlM_cons]
    rw [h1]
    exact h'

theorem inv_chunkR (R : Pos → Prop) (Q : Ctx → List Pos → Prop)
    (hstep : ∀ cx cx' V pos, TickInv2 c s0 pw0 cx V → Q cx V → pos ∉ V → R pos →
      pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos]))
    (o : TickOracle) {cx : Ctx} {V : List Pos} {D : List Chunk} {ch : Chunk}
    (hI : ChunkInv2 c s0 pw0 cx V D) (hP : Q cx V) (hch : ch ∉ D)
    (hR : ∀ p ∈ candidates c cx.st ch, R p) :
    ∃ cx', (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx = .ok cx' ∧
      ChunkInv2 c s0 pw0 cx' (V ++ (o.pistons cx.st ch (candidates c cx.st ch)).val)
        (D ++ [ch]) ∧ Q cx' (V ++ (o.pistons cx.st ch (candidates c cx.st ch)).val) := by
  set ps := (o.pistons cx.st ch (candidates c cx.st ch)).val with hps
  have hperm := (o.pistons cx.st ch (candidates c cx.st ch)).property
  have hnd : ps.Nodup := hperm.nodup_iff.mpr candidates_nodup
  have hmem : ∀ p, p ∈ ps ↔ p ∈ candidates c cx.st ch := fun p => hperm.mem_iff
  have hdis : ∀ p ∈ ps, p ∉ V := by
    intro p hp hpV
    have := ((mem_candidates.mp ((hmem p).mp hp)).2)
    exact hch (this ▸ hI.vchunks p hpV)
  obtain ⟨cx', h, hT, hP'⟩ := inv_foldR R Q hstep ps cx V hI.tick hP hnd hdis
    (fun p hp => hR p ((hmem p).mp hp))
  refine ⟨cx', h, ⟨hT, ?_, ?_⟩, hP'⟩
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

/-- The chunk fold when every piston of `s0` is in `ch0`: the chunks before `ch0` have no
candidates and change nothing, the candidates of `ch0` are read from `s0`, and those of the
chunks after `ch0` are outside `ch0`. -/
theorem inv_chunksR (R : Pos → Prop) (Q : Ctx → List Pos → Prop)
    (hstep : ∀ cx cx' V pos, TickInv2 c s0 pw0 cx V → Q cx V → pos ∉ V → R pos →
      pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos]))
    (o : TickOracle) (ch0 : Chunk)
    (hstart : ∀ p ∈ candidates c s0 ch0, R p)
    (hother : ∀ (st : St) ch, ch ≠ ch0 → ∀ p ∈ candidates c st ch, R p)
    (hempty : ∀ ch, ch ≠ ch0 → candidates c s0 ch = [])
    (order : List Chunk) :
    ∀ (cx : Ctx) (V : List Pos) (D : List Chunk), ChunkInv2 c s0 pw0 cx V D → Q cx V →
      (ch0 ∉ D → cx = ⟨s0, pw0⟩ ∧ V = []) →
      order.Nodup → (∀ ch ∈ order, ch ∉ D) →
      ∃ cx', order.foldlM (fun cx ch =>
          (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx = .ok cx' ∧
        ∃ V', ChunkInv2 c s0 pw0 cx' V' (D ++ order) ∧ Q cx' V' := by
  induction order with
  | nil => intro cx V D hI hP _ _ _; exact ⟨cx, rfl, V, by simpa using hI, hP⟩
  | cons ch order ih =>
    intro cx V D hI hP h0 hnd hdis
    have hchD : ch ∉ D := hdis ch (by simp)
    have hR : ∀ p ∈ candidates c cx.st ch, R p := by
      by_cases hc : ch = ch0
      · subst hc
        rw [(h0 hchD).1]
        exact hstart
      · exact hother cx.st ch hc
    obtain ⟨cx1, h1, hI1, hP1⟩ := inv_chunkR R Q hstep o hI hP hchD hR
    have h01 : ch0 ∉ D ++ [ch] → cx1 = ⟨s0, pw0⟩ ∧
        V ++ (o.pistons cx.st ch (candidates c cx.st ch)).val = [] := by
      intro hn
      have hc : ch ≠ ch0 := fun e => hn (by simp [e])
      have hn' : ch0 ∉ D := fun e => hn (List.mem_append_left _ e)
      obtain ⟨hcx, hV⟩ := h0 hn'
      have hnil : (o.pistons cx.st ch (candidates c cx.st ch)).val = [] := by
        have hperm := (o.pistons cx.st ch (candidates c cx.st ch)).property
        have he : candidates c cx.st ch = [] := by rw [hcx]; exact hempty ch hc
        exact List.Perm.eq_nil (hperm.trans (List.Perm.of_eq he))
      rw [hnil] at h1 ⊢
      simp only [List.foldlM_nil, pure, Except.pure, Except.ok.injEq] at h1
      subst h1
      exact ⟨hcx, by simp [hV]⟩
    have hnd' := List.nodup_cons.mp hnd
    obtain ⟨cx', h', V', hI', hP'⟩ := ih cx1 _ (D ++ [ch]) hI1 hP1 h01 hnd'.2 (by
      intro c' hc' hcD
      rcases List.mem_append.mp hcD with h | h
      · exact hdis c' (by simp [hc']) h
      · simp at h; subst h; exact hnd'.1 hc')
    refine ⟨cx', ?_, V', by simpa using hI', hP'⟩
    simp only [List.foldlM_cons]
    rw [h1]
    exact h'

end FoldR

theorem tickStart_kind {s : St} (hW : Wf s) {q : Pos} {b : Block}
    (h : (tickStart s).get q = some b) : ∃ b0, s.get q = some b0 ∧ b0.kind = b.kind := by
  rw [tickStart_get] at h
  cases hq : s.get q with
  | none => rw [hq] at h; cases h
  | some b0 =>
    rw [hq] at h
    simp only [Option.map_some, Option.some.injEq] at h
    refine ⟨b0, rfl, ?_⟩
    rw [← h]; exact ((tickStart_bits hW q).kind b0).symm

/-- **Turn invariants over a one-chunk tick.** Like `tick_inv`, when all pistons are in one chunk
at the start of the tick, with the extra knowledge in each step that the turning piston's cell
held no moving piston at the tick start. -/
theorem tick_inv_oneChunk {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s)
    (hL : ListsOK c s) (hone : OneChunk c s) (h : tick c o s = .ok s')
    (Q : Ctx → List Pos → Prop)
    (h0 : Q ⟨tickStart s, (powerStage s).2⟩ [])
    (hstep : ∀ cx cx' V pos, TickInv2 c (tickStart s) (powerStage s).2 cx V → Q cx V →
      pos ∉ V → NoMovP (tickStart s) pos → pistonTurn c cx pos = .ok cx' → Q cx' (V ++ [pos])) :
    ∃ cx' V, cx'.st = s' ∧ TickInv2 c (tickStart s) (powerStage s).2 cx' V ∧ Q cx' V ∧
      ∀ q, (∃ d st an k, Frozen (tickStart s) q d st an k) → q ∈ V := by
  classical
  obtain ⟨ch0, hch0⟩ := hone
  set s0 := tickStart s with hs0
  set pw := (powerStage s).2 with hpw
  have hone0 : ∀ q b, s0.get q = some b → b.kind = .piston → c.chunkOf q = ch0 := by
    intro q b hq hk
    obtain ⟨b0, hb0, hk0⟩ := tickStart_kind hW hq
    exact hch0 q b0 hb0 (hk0.trans hk)
  have hstart : ∀ p ∈ candidates c s0 ch0, NoMovP s0 p := by
    intro p hp d st an k hg
    obtain ⟨⟨b, hb, -, hm⟩, -⟩ := mem_candidates.mp hp
    rw [hg] at hb; cases hb; simp [Block.moving] at hm
  have hother : ∀ (st : St) ch, ch ≠ ch0 → ∀ p ∈ candidates c st ch, NoMovP s0 p := by
    intro st ch hc p hp d st' an k hg
    exact hc ((mem_candidates.mp hp).2.symm.trans (hone0 p _ hg rfl))
  have hempty : ∀ ch, ch ≠ ch0 → candidates c s0 ch = [] := by
    intro ch hc
    apply List.eq_nil_iff_forall_not_mem.mpr
    intro p hp
    obtain ⟨⟨b, hb, hpk, -⟩, hpc⟩ := mem_candidates.mp hp
    exact hc (hpc.symm.trans (hone0 p b hb (by simpa [Block.isPiston] using hpk)))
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
  obtain ⟨cx', hfold, V, hI, hP⟩ := inv_chunksR (NoMovP s0) Q hstep o ch0 hstart hother hempty
    order ⟨s0, pw⟩ [] [] hI0 h0 (fun _ => ⟨rfl, rfl⟩)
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

/-- **A one-chunk tick is token-free**, with no hypothesis on anger: every piston that extends in
the tick is in the power set. -/
theorem tick_tokenFree_oneChunk {c : Config} {o : TickOracle} {s s' : St} (hW : Wf s)
    (hL : ListsOK c s) (hone : OneChunk c s) (h : tick c o s = .ok s') :
    ∀ p, HasState s' p 1 → (powerStage s).2.contains p = true := by
  obtain ⟨cx', V, he, hI, ⟨-, hB, -⟩, hvis⟩ := tick_inv_oneChunk hW hL hone h
    (fun cx V => CalmInvM (tickStart s) (powerStage s).2 cx V) calmInvM_start
    (fun cx cx' V pos hI hQ hpos hR ht => calmInvM_step hI hQ hpos hR ht)
  subst he
  intro p h1
  have hpV : p ∈ V := by
    by_contra hpV
    obtain ⟨d, st, an, hg⟩ := h1
    have := (hI.base.frozen p hpV d st an 1).mp ⟨by decide, hg⟩
    exact hpV (hvis p ⟨d, st, an, 1, this⟩)
  exact hB p hpV h1

/-- A run whose states all have their pistons in one chunk is token-free. -/
theorem tokenFree_of_oneChunk {c : Config} {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (hoc : ∀ t, OneChunk c (stateAt c o s t)) : TokenFree c o s := fun t =>
  tick_tokenFree_oneChunk (stateAt_spec (o := o) hW hL t).2.1
    (stateAt_spec (o := o) hW hL t).2.2.1 (hoc t) (tick_stateAt hW hL t)

/-- **One tick keeps the bounds** when all pistons are in one chunk at its start. -/
theorem tick_bnd_oneChunk {c : Config} {o : TickOracle} {s s' : St} {B M : Int}
    (hPL : c.pushLimit = 1) (hW : Wf s) (hL : ListsOK c s)
    (hnoobs : ∀ q b, s.get q = some b → b.kind ≠ .observer)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneRR s) (hoc : OneChunk c s)
    (hBM : B + 3 ≤ M) (hBs : Bnd B M s) (h : tick c o s = .ok s') : Bnd B M s' := by
  obtain ⟨cx', V, he, -, ⟨-, -, hQ⟩, -⟩ := tick_inv_oneChunk hW hL hoc h
    (fun cx V => StillInv (tickStart s) cx ∧ CalmInvM (tickStart s) (powerStage s).2 cx V ∧
      Bnd B M cx.st)
    ⟨fun q b hq _ _ => by rw [show (tickStart s).get q = some b from hq]; rfl,
     calmInvM_start, bnd_tickStart hW hBs⟩
    (fun cx cx' V pos hI hQ hpos hR ht => ⟨stillInv_step hI hQ.1 hpos ht,
      calmInvM_step hI hQ.2.1 hpos hR ht,
      turn_bnd_of_fire hPL hW hnoobs hhard hone hBs hBM hI hQ.1
        (fun _ _ _ hg hf => hQ.2.1.fire hpos hR hg hf) hQ.2.2 ht⟩)
  subst he
  exact hQ

/-- **One source is not enough at push limit 1, in one chunk (`THEORY.md` 1.16).** At push
limit 1, from a well-formed state with no observer and no solid block and at most one rod or
redstone block, along a run in which all pistons are in one chunk at every time, the bounds
`Bnd B M` (with `B + 3 ≤ M`) hold at every time. No hypothesis on anger. -/
theorem pl1_one_source_1ch {c : Config} {o : Oracle} {s : St} {B M : Int}
    (hPL : c.pushLimit = 1) (hW : Wf s) (hL : ListsOK c s)
    (hK : ∀ q b, s.get q = some b → b.kind ≠ .observer ∧
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hone : (s.cls isRRK).card ≤ 1) (hoc : ∀ t, OneChunk c (stateAt c o s t))
    (hBM : B + 3 ≤ M) (hBs : Bnd B M s) : ∀ t, Bnd B M (stateAt c o s t) := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  have hobs := stateAt_kindsOK (P := fun k => k ≠ .observer) (o := o) hW hL
    (fun q b h _ => (hK q b h).1)
  have hhard := stateAt_no_hard hW hL (fun q b h => (hK q b h).2)
  have hRc : ∀ i, ((stateAt c o s i).cls isRRK).card ≤ 1 := by
    intro i
    induction i with
    | zero => exact hone
    | succ i ih =>
      rw [tick_cls_card (by decide) (hspec i).2.1 (hspec i).2.2.1 (htk i)]; exact ih
  intro t
  induction t with
  | zero => exact hBs
  | succ t ih =>
    refine tick_bnd_oneChunk hPL (hspec t).2.1 (hspec t).2.2.1 ?_ (hhard o t)
      (oneRR_of_card (hRc t)) (hoc t) hBM ih (htk t)
    intro q b hq hk
    exact hobs t q b hq (by rw [hk]; decide) hk

/-- **Speed 0 with one source at push limit 1, in one chunk.** Under the hypotheses of
`pl1_one_source_1ch` (the bounds taken from the start state), the run never advances by more
than a constant. -/
theorem pl1_one_source_adv_1ch {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s)
    (hK : ∀ q b, s.get q = some b → b.kind ≠ .observer ∧
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hone : (s.cls isRRK).card ≤ 1) (hoc : ∀ t, OneChunk c (stateAt c o s t)) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  obtain ⟨M0, hM0⟩ := exists_max_x s
  have hB0 : Bnd M0 (M0 + 3) s :=
    ⟨fun q b h => (hM0 q b h).trans (by omega), fun q b h _ => hM0 q b h,
      fun q st an k h _ => (hM0 q _ h).trans (by omega)⟩
  have hb := pl1_one_source_1ch hPL hW hL hK hone hoc (_root_.le_refl _) hB0
  cases hm : s.minX? with
  | none =>
    refine ⟨0, ?_⟩
    rintro t d ⟨s', x, x', -, hx, -, -⟩
    rw [hm] at hx; cases hx
  | some x0 =>
    refine ⟨M0 + 3 - x0, ?_⟩
    rintro t d ⟨s', x, x', hrun, hx, hx', hd⟩
    rw [hm] at hx; cases hx
    have hs' : s' = stateAt c o s t := by
      have := (stateAt_spec (o := o) hW hL t).1
      rw [hrun] at this; cases this; rfl
    subst hs'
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
    have h1 : (q.x : ℚ) ≤ M0 + 3 := by exact_mod_cast this
    have h2 : (x0 : ℚ) ≤ x0 := _root_.le_refl _
    linarith

/-- `pl1_one_obs_adv` in one chunk: no token-free hypothesis. -/
theorem pl1_one_obs_adv_1ch {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hO : ObsPowered s) (hone : (s.cls isObsK).card ≤ 1)
    (hnok : (s.cls isNOK).Nonempty) (hoc : ∀ t, OneChunk c (stateAt c o s t)) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C :=
  pl1_one_obs_adv hPL hW hL hO hone hnok (tokenFree_of_oneChunk hW hL hoc)

end FF
