/-
**One rod or redstone block is not enough at push limit 2 without glue** (port of
`Formal/PL1/OneSource.lean`, `THEORY` 1.16/1.20 → 2.2 in `flyers/WIP/experiments/pl2_flyer_20261207`).

Model: the full sim semantics (general model, *not* the monotone one): any pistons in any
facings, no observer, no slime, honey, smooth stone or glazed block, at most one rod or redstone
block `R`, calm tick starts. Changes from PL1:
* step 1 (`R` is never pushed) now uses `push_misses_side'`: a push moves only the ray
  `pos + k·d`, and `R` sits on a non-front side of the pusher;
* pulls are single without glue at any push limit (`pulled_mem_ng`);
* a `+X` pusher has `x ≤ B + 1`, and at push limit 2 its pushed blocks land at `≤ B + 4`
  (`push_reach_pl2`), so the bounds need `B + 4 ≤ M` (PL1: `B + 3`).
The glue loophole (a pushed slime collects `R`) is exactly what `NoGlue` excludes.
-/
import Formal.PL1.OneSource
import Formal.PL2.PushReach

namespace FF

open Std

/-- Without glue a pull moves only the block two cells ahead, at any push limit. -/
theorem pulled_mem_ng {c : Config} {cx : Ctx} {pos : Pos} {d : Dir} {st : Bool}
    (hG : NoGlue cx.st) {r : Pos} (hr : r ∈ pulled c cx.st pos d st) :
    r = (pos.add d).add d := by
  rcases pulled_cases (c := c) (cx := cx) (pos := pos) (d := d) (st := st) with h | h
  · rw [h] at hr; simp at hr
  · exact pull_single (noGlue_remove hG _) (by rw [St.get_remove]; simp) h r hr

theorem noGlue_of_kinds {s : St} (h : KindsOK (fun k => k ≠ .slime ∧ k ≠ .honey) s) :
    NoGlue s := by
  intro q b hq
  by_cases ha : b.kind = .arm
  · simp [isGlue, ha]
  · obtain ⟨h1, h2⟩ := h q b hq ha
    simp [isGlue, h1, h2]

/-- A pushed block of a push along `d ≠ +X` does not gain X. -/
theorem moved_x_le {q pos : Pos} {d : Dir} {k : Int} (hk : 1 ≤ k) (hd : d ≠ .px)
    (h : (q.add d.opp).x = pos.x + k * d.dx) : q.x ≤ pos.x := by
  cases d <;> simp [Pos.add, Dir.opp, Dir.dx] at h hd ⊢ <;> omega

theorem turn_bnd2 {c : Config} {s : St} {cx cx' : Ctx} {V : List Pos} {pos : Pos} {B M : Int}
    (hPL : c.pushLimit = 2) (hGc : NoGlue cx.st) (hWs : Wf s)
    (hnoobs : ∀ q b, s.get q = some b → b.kind ≠ .observer)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneRR s) (hBs : Bnd B M s)
    (hBM : B + 4 ≤ M)
    (hI : TickInv2 c (tickStart s) (powerStage s).2 cx V) (hG : StillInv (tickStart s) cx)
    (hC : CalmInv (powerStage s).2 cx V) (hB : Bnd B M cx.st) (hpos : pos ∉ V)
    (h : pistonTurn c cx pos = .ok cx') : Bnd B M cx'.st := by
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
  · -- extension: the piston is powered, by the source on a non-front side
    have han := hC.1 pos hpos d st an 0 hg
    subst han
    simp only [Bool.or_false] at hfire
    have hpw := hC.2.2 pos hfire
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
        have hre : pos.add e = r := hone _ _ _ _ hnb hb1 hknb hk1
        exact push_misses_side' hGc hS hed (hre ▸ hr)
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
          · obtain ⟨k0, hk0, hrx, -, -⟩ := push_ray hGc hS _ hm
            by_cases hdp : d = .px
            · subst hdp
              have h3 := push_reach_pl2 hPL hGc hS _ hm
              simp only [Pos.add_x, Dir.opp, Dir.dx] at h3
              have : e.dx ≥ -1 := by cases e <;> simp_all [Dir.dx]
              omega
            · have := moved_x_le hk0 hdp hrx
              omega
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
            · have hq' : q.add Dir.nx = (pos.add Dir.nx).add Dir.nx := pulled_mem_ng hGc hm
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
            · have hq' : q.add Dir.nx = (pos.add Dir.nx).add Dir.nx := pulled_mem_ng hGc hm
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

/-- **One tick keeps the bounds**, from a calm tick start. -/
theorem tick_bnd2 {c : Config} {o : TickOracle} {s s' : St} {B M : Int} (hPL : c.pushLimit = 2)
    (hW : Wf s) (hL : ListsOK c s) (hnoobs : ∀ q b, s.get q = some b → b.kind ≠ .observer)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneRR s) (hna : NoAngry (tickStart s))
    (hKg : KindsOK (fun k => k ≠ .slime ∧ k ≠ .honey) s)
    (hBM : B + 4 ≤ M) (hBs : Bnd B M s) (h : tick c o s = .ok s') : Bnd B M s' := by
  obtain ⟨cx', V, he, -, ⟨-, -, hQ, -⟩, -⟩ := tick_inv hW hL h
    (fun cx V => StillInv (tickStart s) cx ∧ CalmInv (powerStage s).2 cx V ∧ Bnd B M cx.st ∧
      KindsOK (fun k => k ≠ .slime ∧ k ≠ .honey) cx.st)
    ⟨fun q b hq _ _ => by rw [show (tickStart s).get q = some b from hq]; rfl,
     ⟨fun q _ d st an k hg => by
        cases an
        · rfl
        · exact absurd hg (hna q d st k false),
      fun p hp => by simp at hp, fun q hq => hq⟩,
     bnd_tickStart hW hBs, tickStart_kindsOK hKg⟩
    (fun cx cx' V pos hI hQ hpos ht => ⟨stillInv_step hI hQ.1 hpos ht,
      calmInv_step hna hI hQ.2.1 hpos ht,
      turn_bnd2 hPL (noGlue_of_kinds hQ.2.2.2) hW hnoobs hhard hone hBs hBM hI hQ.1 hQ.2.1
        hQ.2.2.1 hpos ht, turn_kindsOK hI.base.wf ht hQ.2.2.2⟩)
  subst he
  exact hQ

/-- **One source is not enough at push limit 2 without glue (port of 1.16, token-free).**
General model (any facings, blocks may move any way). At push limit 2, from a well-formed state with no observer and no solid block and at most one rod or redstone
block, along a run whose tick starts are calm, the bounds `Bnd B M` (with `B + 4 ≤ M`) hold at
every time: no block ever gets beyond `M`. Any number of pistons, in any facings. -/
theorem pl2_one_source {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 2)
    (hW : Wf s) (hL : ListsOK c s)
    (hK : ∀ q b, s.get q = some b → b.kind ≠ .observer ∧
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hone : (s.cls isRRK).card ≤ 1) (hna : ∀ t, NoAngry (tickStart (stateAt c o s t)))
    (hBM : B + 4 ≤ M) (hBs : Bnd B M s) : ∀ t, Bnd B M (stateAt c o s t) := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  have hobs := stateAt_kindsOK (P := fun k => k ≠ .observer) (o := o) hW hL
    (fun q b h _ => (hK q b h).1)
  have hhard := stateAt_no_hard hW hL (fun q b h => (hK q b h).2)
  have hKg := stateAt_kindsOK (P := fun k => k ≠ .slime ∧ k ≠ .honey) (o := o) hW hL
    (fun q b h _ => ⟨(hK q b h).2.1, (hK q b h).2.2.1⟩)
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
    refine tick_bnd2 hPL (hspec t).2.1 (hspec t).2.2.1 ?_ (hhard o t) (oneRR_of_card (hRc t))
      (hna t) (hKg t) hBM ih (htk t)
    intro q b hq hk
    exact hobs t q b hq (by rw [hk]; decide) hk

/-- **Speed 0 with one source at push limit 2.** Under the hypotheses of `pl2_one_source`
(the bounds taken from the start state), the run never advances by more than a constant. -/
theorem pl2_one_source_adv {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 2)
    (hW : Wf s) (hL : ListsOK c s)
    (hK : ∀ q b, s.get q = some b → b.kind ≠ .observer ∧
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hone : (s.cls isRRK).card ≤ 1) (hna : ∀ t, NoAngry (tickStart (stateAt c o s t))) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  obtain ⟨M0, hM0⟩ := exists_max_x s
  have hB0 : Bnd M0 (M0 + 4) s :=
    ⟨fun q b h => (hM0 q b h).trans (by omega), fun q b h _ => hM0 q b h,
      fun q st an k h _ => (hM0 q _ h).trans (by omega)⟩
  have hb := pl2_one_source hPL hW hL hK hone hna (_root_.le_refl _) hB0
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
    have h2 : (x0 : ℚ) ≤ x0 := _root_.le_refl _
    linarith

end FF
