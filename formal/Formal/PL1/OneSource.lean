/-
**One rod or redstone block is not enough at push limit 1** (`THEORY.md` 1.16 in
`flyers/WIP/experiments/pl1_constructor_20261202`, token-free form).

Setting: push limit 1, no observer and no solid block (so no hard power), at most one block `R`
that is a rod or a redstone block, any pistons, and a run whose tick starts are calm
(`NoAngry (tickStart _)`, so every extension is powered in its own tick: `calmInv_step`).

* Step 1: `R` is never pushed (a pusher is powered, only through `R` on a non-front side).
* Step 2: so `R` moves `+X` only when a `-X` piston pulls it, landing at `x_Q - 1`.
* Step 3, replacing the window count of the paper: a `-X` piston is frozen (states 1-3) only
  after an extension, when it was powered by `R` on a non-front side, so `x_Q ≤ x_R` then. The
  bounds `Bnd B M` (every block `≤ M`, `R ≤ B`, frozen `-X` pistons `≤ B + 1`) are kept by every
  turn when `B + 3 ≤ M` (`turn_bnd`): a powered `+X` pusher has `x ≤ x_R + 1 ≤ B + 1`, so its
  pushed block lands at `≤ B + 3`; a `-X` pull lands at `x_Q - 1 ≤ B`.
* `pl1_one_source`: the bounds hold along the whole run; `pl1_one_source_adv`: the run never
  advances by more than a constant. This needs no bound on the number of `-X` pistons.
-/
import Formal.PL1.OneObserver

namespace FF

open Std

/-- Rod or redstone block. -/
def isRRK (k : Kind) : Bool := k == .rod || k == .redstone

/-- At most one rod or redstone block. -/
def OneRR (s : St) : Prop :=
  ∀ q q' b b', s.get q = some b → s.get q' = some b' → isRRK b.kind = true →
    isRRK b'.kind = true → q = q'

theorem oneRR_of_card {s : St} (h : (s.cls isRRK).card ≤ 1) : OneRR s := by
  intro q q' b b' hb hb' hk hk'
  exact Finset.card_le_one.mp h q (St.mem_cls.mpr ⟨b, hb, hk⟩) q' (St.mem_cls.mpr ⟨b', hb', hk'⟩)

/-- With no observer and no hard power, a powered piston has a rod or redstone block on a side
other than its front. -/
theorem powered_side_rr {s : St} (hnoobs : ∀ q b, s.get q = some b → b.kind ≠ .observer)
    (hhard : ∀ t, hardPowered s t = false) {p : Pos} (hp : pistonPowered s p = true) :
    ∃ (d : Dir) (st an : Bool) (k : Fin 4) (e : Dir) (nb : Block),
      s.get p = some (.piston d st an k false) ∧ e ≠ d ∧
      s.get (p.add e) = some nb ∧ isRRK nb.kind = true := by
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
      have hk : isRRK nb.kind = true := by
        cases nb with
        | observer d' pw m => exact absurd rfl (hnoobs _ _ hnb)
        | rod d' m => rfl
        | plain k m => cases k <;> simp_all [Block.moving, Block.kind, Block.powered, isRRK]
        | piston d' st' an' k' m => simp [Block.moving, Block.kind] at he
      exact ⟨d, st, an, k, e, nb, hg, hed, hnb, hk⟩
  · exact absurd hp (by simp)

/-- At push limit 1 a discovered set holds at most its first cell. -/
theorem disc_mem_first {c : Config} {s : St} {first : Pos} {dir : Dir} {o : Option Pos}
    {pl : Bool} {S : List Pos} (hPL : c.pushLimit = 1)
    (hS : discover c s first dir o pl = some S) {r : Pos} (hr : r ∈ S) : r = first := by
  have hlen := discover_length_le hS
  rw [hPL] at hlen
  cases hf : s.get first with
  | none => have := discover_empty hS hf; subst this; simp at hr
  | some _ =>
    have hfm := discover_first_mem hS (by rw [hf]; rfl)
    match S, hlen, hr, hfm with
    | [a], _, hr, hfm => simp at hr hfm; rw [hr, hfm]
    | [], _, hr, _ => simp at hr
    | _ :: _ :: _, hlen, _, _ => simp at hlen

theorem pulled_mem {c : Config} {cx : Ctx} {pos : Pos} {d : Dir} {st : Bool}
    (hPL : c.pushLimit = 1) {r : Pos} (hr : r ∈ pulled c cx.st pos d st) :
    r = (pos.add d).add d := by
  rcases pulled_cases (c := c) (cx := cx) (pos := pos) (d := d) (st := st) with h | h
  · rw [h] at hr; simp at hr
  · exact disc_mem_first hPL h hr

/-- The bounds: every block at X `≤ M`, the source `≤ B`, frozen `-X` pistons `≤ B + 1`. -/
structure Bnd (B M : Int) (s : St) : Prop where
  all : ∀ q b, s.get q = some b → q.x ≤ M
  src : ∀ q b, s.get q = some b → isRRK b.kind = true → q.x ≤ B
  qx : ∀ q st an (k : Fin 4), s.get q = some (.piston .nx st an k false) → k.val ≠ 0 →
    q.x ≤ B + 1

theorem dx_cases (d : Dir) : d.dx = 1 ∧ d = .px ∨ d.dx = -1 ∧ d = .nx ∨ d.dx = 0 := by
  cases d <;> simp [Dir.dx]

/-- **One turn keeps the bounds.** -/
theorem turn_bnd {c : Config} {s : St} {cx cx' : Ctx} {V : List Pos} {pos : Pos} {B M : Int}
    (hPL : c.pushLimit = 1) (hWs : Wf s)
    (hnoobs : ∀ q b, s.get q = some b → b.kind ≠ .observer)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneRR s) (hBs : Bnd B M s)
    (hBM : B + 3 ≤ M)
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

theorem bnd_tickStart {s : St} (hW : Wf s) {B M : Int} (h : Bnd B M s) : Bnd B M (tickStart s) := by
  refine ⟨fun q b hq => ?_, fun q b hq hk => ?_, fun q st an k hq hk => ?_⟩
  · rw [tickStart_get] at hq
    cases h1 : s.get q with
    | none => rw [h1] at hq; cases hq
    | some b1 => exact h.all q b1 h1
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

/-- **One tick keeps the bounds**, from a calm tick start. -/
theorem tick_bnd {c : Config} {o : TickOracle} {s s' : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hnoobs : ∀ q b, s.get q = some b → b.kind ≠ .observer)
    (hhard : ∀ t, hardPowered s t = false) (hone : OneRR s) (hna : NoAngry (tickStart s))
    (hBM : B + 3 ≤ M) (hBs : Bnd B M s) (h : tick c o s = .ok s') : Bnd B M s' := by
  obtain ⟨cx', V, he, -, ⟨-, -, hQ⟩, -⟩ := tick_inv hW hL h
    (fun cx V => StillInv (tickStart s) cx ∧ CalmInv (powerStage s).2 cx V ∧ Bnd B M cx.st)
    ⟨fun q b hq _ _ => by rw [show (tickStart s).get q = some b from hq]; rfl,
     ⟨fun q _ d st an k hg => by
        cases an
        · rfl
        · exact absurd hg (hna q d st k false),
      fun p hp => by simp at hp, fun q hq => hq⟩,
     bnd_tickStart hW hBs⟩
    (fun cx cx' V pos hI hQ hpos ht => ⟨stillInv_step hI hQ.1 hpos ht,
      calmInv_step hna hI hQ.2.1 hpos ht,
      turn_bnd hPL hW hnoobs hhard hone hBs hBM hI hQ.1 hQ.2.1 hQ.2.2 hpos ht⟩)
  subst he
  exact hQ

/-- **One source is not enough at push limit 1 (`THEORY.md` 1.16, token-free).** At push limit
1, from a well-formed state with no observer and no solid block and at most one rod or redstone
block, along a run whose tick starts are calm, the bounds `Bnd B M` (with `B + 3 ≤ M`) hold at
every time: no block ever gets beyond `M`. Any number of pistons, in any facings. -/
theorem pl1_one_source {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s)
    (hK : ∀ q b, s.get q = some b → b.kind ≠ .observer ∧
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hone : (s.cls isRRK).card ≤ 1) (hna : ∀ t, NoAngry (tickStart (stateAt c o s t)))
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
    refine tick_bnd hPL (hspec t).2.1 (hspec t).2.2.1 ?_ (hhard o t) (oneRR_of_card (hRc t))
      (hna t) hBM ih (htk t)
    intro q b hq hk
    exact hobs t q b hq (by rw [hk]; decide) hk

/-- The X of every cell of a world is at most some bound. -/
theorem exists_max_x (s : St) : ∃ M0 : Int, ∀ q b, s.get q = some b → q.x ≤ M0 := by
  have key : ∀ l : List Pos, ∀ q ∈ l, q.x ≤ l.foldr (fun p m => max p.x m) 0 := by
    intro l
    induction l with
    | nil => intro q hq; simp at hq
    | cons a l ih =>
      intro q hq
      simp only [List.foldr_cons]
      rcases List.mem_cons.mp hq with rfl | hq
      · exact le_max_left _ _
      · exact (ih q hq).trans (le_max_right _ _)
  refine ⟨s.world.keys.foldr (fun p m => max p.x m) 0, fun q b hq => key _ q ?_⟩
  rw [ExtTreeMap.mem_keys]
  exact ExtTreeMap.mem_iff_isSome_getElem?.mpr (by simp [St.get] at hq; simp [hq])

/-- **Speed 0 with one source at push limit 1.** Under the hypotheses of `pl1_one_source`
(the bounds taken from the start state), the run never advances by more than a constant. -/
theorem pl1_one_source_adv {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s)
    (hK : ∀ q b, s.get q = some b → b.kind ≠ .observer ∧
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hone : (s.cls isRRK).card ≤ 1) (hna : ∀ t, NoAngry (tickStart (stateAt c o s t))) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  obtain ⟨M0, hM0⟩ := exists_max_x s
  have hB0 : Bnd M0 (M0 + 3) s :=
    ⟨fun q b h => (hM0 q b h).trans (by omega), fun q b h _ => hM0 q b h,
      fun q st an k h _ => (hM0 q _ h).trans (by omega)⟩
  have hb := pl1_one_source hPL hW hL hK hone hna (_root_.le_refl _) hB0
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
    have h1 : (q.x : ℚ) ≤ M0 + 3 := by exact_mod_cast this
    have h2 : (x0 : ℚ) ≤ x0 := _root_.le_refl _
    linarith

end FF
