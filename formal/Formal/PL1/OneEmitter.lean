/-
**One power emitter is not enough at push limit 1** (`THEORY.md` 1.20 in
`flyers/WIP/experiments/pl1_constructor_20261202`), generalising `pl1_one_source` (1.16).

Setting: push limit 1, at most one block `R` that emits power (an observer, a rod or a redstone
block), any number of other blocks of any kind (pistons, solids: stone, glazed terracotta, slime,
honey, glass), and a run whose tick starts are calm (`NoAngry (tickStart _)`, so every extension
is powered in its own tick: `calmInv_step`).

* Step 1 (`powered_src`): a powered piston `S` facing `d` is powered from `S + e`, `e ≠ d`: either
  `R = S + e` (direct power), or `S + e` is a hard-powered solid and `R = (S + e) + f` (the rod or
  pulsing observer behind it). Hence `x_S + e.dx ≤ x_R + 1`: a `-X` piston has `x_S ≤ x_R + 1`, a
  `+X` piston `x_S ≤ x_R + 2`.
* Step 2: `R` is never pushed: the block a powered piston pushes sits at `S + d`, and neither
  `S + e` (`e ≠ d`) nor `(S + e) + f` is `S + d` (`Pos.add2_ne_add`). So `R` moves `+X` only when
  a `-X` piston pulls it, landing at `x_Q - 1`.
* Step 3: the bounds `EBnd B M` (every block `≤ M`, `R ≤ B`, frozen `-X` pistons `≤ B + 1`) are
  kept by every turn when `B + 4 ≤ M` (`turn_ebnd`): a powered `+X` pusher has `x ≤ B + 2`, so its
  pushed block lands at `≤ B + 4`; a `-X` piston extends only at `x ≤ B + 1`, so its pull lands at
  `≤ B`.
* `pl1_one_emitter`: the bounds hold along the whole run; `pl1_one_emitter_adv`: the run never
  advances by more than a constant. At push limit 1 a move holds one block, so glue needs no
  special case and no hypothesis excludes it.
-/
import Formal.PL1.OneSource

namespace FF

open Std

/-- Observer, rod or redstone block: the kinds that emit power. -/
def isEmK (k : Kind) : Bool := k == .rod || k == .redstone || k == .observer

/-- At most one power emitter. -/
def OneEm (s : St) : Prop :=
  ∀ q q' b b', s.get q = some b → s.get q' = some b' → isEmK b.kind = true →
    isEmK b'.kind = true → q = q'

theorem oneEm_of_card {s : St} (h : (s.cls isEmK).card ≤ 1) : OneEm s := by
  intro q q' b b' hb hb' hk hk'
  exact Finset.card_le_one.mp h q (St.mem_cls.mpr ⟨b, hb, hk⟩) q' (St.mem_cls.mpr ⟨b', hb', hk'⟩)

/-- Two unit steps never make one unit step. -/
theorem Pos.add2_ne_add (p : Pos) (e f d : Dir) : (p.add e).add f ≠ p.add d := by
  cases p
  cases e <;> cases f <;> cases d <;> simp [Pos.add, Dir.dx, Dir.dy, Dir.dz] <;> omega

/-- **Step 1.** A powered piston facing `d` has, for some side `e ≠ d`, an emitter at `p + e`
(direct power) or at `(p + e) + f` (behind a hard-powered solid at `p + e`). -/
theorem powered_src {s : St} {p : Pos} (hp : pistonPowered s p = true) :
    ∃ (d : Dir) (st an : Bool) (k : Fin 4) (e : Dir) (r : Pos) (nb : Block),
      s.get p = some (.piston d st an k false) ∧ e ≠ d ∧ s.get r = some nb ∧
      isEmK nb.kind = true ∧ (r = p.add e ∨ ∃ f, r = (p.add e).add f) := by
  unfold pistonPowered at hp
  split at hp
  · rename_i d st an k hg
    rw [List.any_eq_true] at hp
    obtain ⟨e, -, he⟩ := hp
    have hed : e ≠ d := by
      intro h; subst h; simp at he
    simp only [Bool.and_eq_true, bne_iff_ne, ne_eq, Bool.or_eq_true] at he
    rcases he.2 with hh | hd
    · -- hard power: an emitter behind the solid at `p + e`
      unfold hardPowered at hh
      split at hh
      · rw [Bool.and_eq_true, List.any_eq_true] at hh
        obtain ⟨-, f, -, hf⟩ := hh
        split at hf
        · rename_i e' m hr
          exact ⟨d, st, an, k, e, _, _, hg, hed, hr, rfl, Or.inr ⟨f.opp, rfl⟩⟩
        · rename_i e' hr
          exact ⟨d, st, an, k, e, _, _, hg, hed, hr, rfl, Or.inr ⟨f.opp, rfl⟩⟩
        · cases hf
      · cases hh
    · cases hnb : s.get (p.add e) with
      | none => rw [hnb] at hd; simp at hd
      | some nb =>
        rw [hnb] at hd
        refine ⟨d, st, an, k, e, _, nb, hg, hed, hnb, ?_, Or.inl rfl⟩
        cases nb with
        | observer d' pw m => rfl
        | rod d' m => rfl
        | plain k m => cases k <;> simp_all [Block.moving, Block.kind, Block.powered, isEmK]
        | piston d' st' an' k' m => simp [Block.moving, Block.kind] at hd
  · exact absurd hp (by simp)

/-- The X bound of step 1: `x_p + e.dx ≤ x_r + 1`. -/
theorem src_x {p r : Pos} {e : Dir} (hr : r = p.add e ∨ ∃ f, r = (p.add e).add f) :
    p.x + e.dx ≤ r.x + 1 := by
  rcases hr with rfl | ⟨f, rfl⟩
  · rw [Pos.add_x]; omega
  · rw [Pos.add_x, Pos.add_x]
    have : f.dx ≥ -1 := by cases f <;> simp [Dir.dx]
    omega

/-- The bounds: every block at X `≤ M`, the emitter `≤ B`, frozen `-X` pistons `≤ B + 1`. -/
structure EBnd (B M : Int) (s : St) : Prop where
  all : ∀ q b, s.get q = some b → q.x ≤ M
  src : ∀ q b, s.get q = some b → isEmK b.kind = true → q.x ≤ B
  qx : ∀ q st an (k : Fin 4), s.get q = some (.piston .nx st an k false) → k.val ≠ 0 →
    q.x ≤ B + 1

/-- **One turn keeps the bounds.** -/
theorem turn_ebnd {c : Config} {s : St} {cx cx' : Ctx} {V : List Pos} {pos : Pos} {B M : Int}
    (hPL : c.pushLimit = 1) (hWs : Wf s) (hone : OneEm s) (hBs : EBnd B M s)
    (hBM : B + 4 ≤ M)
    (hI : TickInv2 c (tickStart s) (powerStage s).2 cx V) (hG : StillInv (tickStart s) cx)
    (hC : CalmInv (powerStage s).2 cx V) (hB : EBnd B M cx.st) (hpos : pos ∉ V)
    (h : pistonTurn c cx pos = .ok cx') : EBnd B M cx'.st := by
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
  · -- extension: the piston is powered, by the emitter directly or through a solid
    have han := hC.1 pos hpos d st an 0 hg
    subst han
    simp only [Bool.or_false] at hfire
    have hpw := hC.2.2 pos hfire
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

theorem ebnd_tickStart {s : St} (hW : Wf s) {B M : Int} (h : EBnd B M s) :
    EBnd B M (tickStart s) := by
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
theorem tick_ebnd {c : Config} {o : TickOracle} {s s' : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : OneEm s) (hna : NoAngry (tickStart s))
    (hBM : B + 4 ≤ M) (hBs : EBnd B M s) (h : tick c o s = .ok s') : EBnd B M s' := by
  obtain ⟨cx', V, he, -, ⟨-, -, hQ⟩, -⟩ := tick_inv hW hL h
    (fun cx V => StillInv (tickStart s) cx ∧ CalmInv (powerStage s).2 cx V ∧ EBnd B M cx.st)
    ⟨fun q b hq _ _ => by rw [show (tickStart s).get q = some b from hq]; rfl,
     ⟨fun q _ d st an k hg => by
        cases an
        · rfl
        · exact absurd hg (hna q d st k false),
      fun p hp => by simp at hp, fun q hq => hq⟩,
     ebnd_tickStart hW hBs⟩
    (fun cx cx' V pos hI hQ hpos ht => ⟨stillInv_step hI hQ.1 hpos ht,
      calmInv_step hna hI hQ.2.1 hpos ht,
      turn_ebnd hPL hW hone hBs hBM hI hQ.1 hQ.2.1 hQ.2.2 hpos ht⟩)
  subst he
  exact hQ

/-- **One power emitter is not enough at push limit 1 (`THEORY.md` 1.20).** At push limit 1, from
a well-formed state with at most one observer, rod or redstone block (any number of solid blocks,
pistons and other blocks), along a run whose tick starts are calm, the bounds `EBnd B M` (with
`B + 4 ≤ M`) hold at every time: no block ever gets beyond `M`. Any number of pistons, in any
facings. -/
theorem pl1_one_emitter {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hna : ∀ t, NoAngry (tickStart (stateAt c o s t)))
    (hBM : B + 4 ≤ M) (hBs : EBnd B M s) : ∀ t, EBnd B M (stateAt c o s t) := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  have hRc : ∀ i, ((stateAt c o s i).cls isEmK).card ≤ 1 := by
    intro i
    induction i with
    | zero => exact hone
    | succ i ih =>
      rw [tick_cls_card (by decide) (hspec i).2.1 (hspec i).2.2.1 (htk i)]; exact ih
  intro t
  induction t with
  | zero => exact hBs
  | succ t ih =>
    exact tick_ebnd hPL (hspec t).2.1 (hspec t).2.2.1 (oneEm_of_card (hRc t)) (hna t) hBM ih
      (htk t)

/-- **Speed 0 with one power emitter at push limit 1.** Under the hypotheses of
`pl1_one_emitter` (the bounds taken from the start state), the run never advances by more than a
constant. -/
theorem pl1_one_emitter_adv {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hna : ∀ t, NoAngry (tickStart (stateAt c o s t))) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  obtain ⟨M0, hM0⟩ := exists_max_x s
  have hB0 : EBnd M0 (M0 + 4) s :=
    ⟨fun q b h => (hM0 q b h).trans (by omega), fun q b h _ => hM0 q b h,
      fun q st an k h _ => (hM0 q _ h).trans (by omega)⟩
  have hb := pl1_one_emitter hPL hW hL hone hna (_root_.le_refl _) hB0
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

end FF
