/-
Kinds are preserved by a tick.

`KindsOK P s`: every block of `s` that is not an arm has a kind satisfying `P`. A piston turn
only moves blocks (each block at a new cell came from an old cell with the same kind), sets
the piston's own cell to a piston, places an arm, or removes one; so it keeps `KindsOK P`. So
does the start of a tick (it only changes bits), and hence a whole tick and a whole run.

Corollaries: a run from a state without rods and redstone blocks never has any, and one
without rods and solid blocks never hard-powers a block (`stateAt_no_hard`).
-/
import Formal.SpeedPower

namespace FF

open Std

/-- Every non-arm block's kind satisfies `P`. -/
def KindsOK (P : Kind → Prop) (s : St) : Prop :=
  ∀ q b, s.get q = some b → b.kind ≠ .arm → P b.kind

section
variable {P : Kind → Prop}

/-- Moving blocks keeps the kinds. -/
theorem mw_kinds {s : St} {S : List Pos} {d : Dir} (hK : KindsOK P s) :
    ∀ q b, moveWorld s S d q = some b → b.kind ≠ .arm → P b.kind := by
  intro q b h hb
  unfold moveWorld at h
  split at h
  · cases hg : s.get (q.add d.opp) with
    | none => rw [hg] at h; simp at h
    | some b0 =>
      rw [hg] at h
      simp only [Option.map_some, Option.some.injEq] at h
      subst h
      rw [Block.startMoving_kind] at hb ⊢
      exact hK _ _ hg hb
  · split at h
    · cases h
    · exact hK _ _ h hb

theorem kindsOK_set {s : St} {p : Pos} {b : Block} (hK : KindsOK P s)
    (hb : b.kind ≠ .arm → P b.kind) : KindsOK P (s.set p b) := by
  intro q b' h hk
  rw [St.get_set] at h
  split at h
  · cases h; exact hb hk
  · exact hK _ _ h hk

theorem kindsOK_remove {s : St} {p : Pos} (hK : KindsOK P s) : KindsOK P (s.remove p) := by
  intro q b' h hk
  rw [St.get_remove] at h
  split at h
  · cases h
  · exact hK _ _ h hk

section
variable {c : Config} {cx cx' : Ctx} {pos : Pos}

/-- **One turn keeps `KindsOK`.** -/
theorem turn_kindsOK (hW : Wf cx.st) (h : pistonTurn c cx pos = .ok cx')
    (hK : KindsOK P cx.st) : KindsOK P cx'.st := by
  have hid : cx' = cx → KindsOK P cx'.st := fun e => e ▸ hK
  cases hg : cx.st.get pos with
  | none => apply hid; unfold pistonTurn at h; rw [hg] at h; cases h; rfl
  | some b =>
    cases b with
    | piston d st an k mv =>
      have hPp : P .piston := hK _ _ hg (by simp [Block.kind])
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
              exact kindsOK_set hK (fun _ => hPp)
            | some S =>
              obtain ⟨cx1, h1, hR, -⟩ := ext_result hW hg hfire hS
              rw [h1] at h; cases h
              intro q b' hq hb'
              rw [hR.get] at hq
              split at hq
              · cases hq; exact hPp
              · split at hq
                · cases hq; exact absurd rfl hb'
                · exact mw_kinds hK _ _ hq hb'
          · apply hid
            unfold pistonTurn at h; rw [hg] at h
            simp only [Fin.val_zero] at h
            rw [if_neg hfire] at h; cases h; rfl
        · obtain rfl : k = 1 := Fin.ext hk
          obtain ⟨cx1, h1, h2, -⟩ := finish_spec (c := c) (next := 2) hW hg (Or.inl rfl) rfl
          rw [h1] at h; cases h
          intro q b' hq hb'
          rw [h2] at hq
          split at hq
          · cases hq; exact hPp
          · split at hq
            · cases hg' : cx.st.get q with
              | none => rw [hg'] at hq; simp at hq
              | some b0 =>
                rw [hg'] at hq
                simp only [Option.map_some, Option.some.injEq] at hq
                subst hq
                rw [Block.finished_kind] at hb' ⊢
                exact hK _ _ hg' hb'
            · exact hK _ _ hq hb'
        · obtain rfl : k = 2 := Fin.ext hk
          by_cases hpw : cx.powered.contains pos = true
          · apply hid
            unfold pistonTurn at h; rw [hg] at h
            simp only [show (2 : Fin 4).val = 2 from rfl, hpw, ite_true] at h
            cases h; rfl
          · obtain ⟨cx1, h1, h2, -⟩ := retract_spec (c := c) hW hg (Bool.eq_false_iff.mpr hpw)
            rw [h1] at h; cases h
            intro q b' hq hb'
            rw [h2] at hq
            split at hq
            · cases hq; exact hPp
            · exact mw_kinds (kindsOK_remove hK) _ _ hq hb'
        · obtain rfl : k = 3 := Fin.ext hk
          obtain ⟨cx1, h1, h2, -⟩ := finish_spec (c := c) (next := 0) hW hg (Or.inr rfl) rfl
          rw [h1] at h; cases h
          intro q b' hq hb'
          rw [h2] at hq
          split at hq
          · cases hq; exact hPp
          · split at hq
            · cases hg' : cx.st.get q with
              | none => rw [hg'] at hq; simp at hq
              | some b0 =>
                rw [hg'] at hq
                simp only [Option.map_some, Option.some.injEq] at hq
                subst hq
                rw [Block.finished_kind] at hb' ⊢
                exact hK _ _ hg' hb'
            · exact hK _ _ hq hb'
    | _ => apply hid; unfold pistonTurn at h; rw [hg] at h; cases h; rfl

end

/-- The start of a tick only changes bits. -/
theorem tickStart_kindsOK {s : St} (hK : KindsOK P s) : KindsOK P (tickStart s) := by
  intro q b h hb
  rw [tickStart_get] at h
  cases hg : s.get q with
  | none => rw [hg] at h; simp at h
  | some b0 =>
    rw [hg] at h
    simp only [Option.map_some, Option.some.injEq] at h
    subst h
    have hk := (comp_bits (calmAt_bits (powerStage s).2 q) unpulse_bits).kind b0
    rw [hk] at hb ⊢
    exact hK _ _ hg hb

section
variable {c : Config}

theorem turns_kindsOK : ∀ (ps : List Pos) (cx cx' : Ctx), Wf cx.st → ListsOK c cx.st →
    ps.foldlM (pistonTurn c) cx = .ok cx' → KindsOK P cx.st → KindsOK P cx'.st
  | [], cx, cx', _, _, h, hK => by cases h; exact hK
  | p :: ps, cx, cx', hW, hL, h, hK => by
    obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := p) hW hL
    rw [List.foldlM_cons, h1] at h
    exact turns_kindsOK ps cx1 cx' hE.wf hE.lok h (turn_kindsOK hW h1 hK)

theorem chunks_kindsOK (o : TickOracle) :
    ∀ (order : List Chunk) (cx cx' : Ctx), Wf cx.st → ListsOK c cx.st →
    order.foldlM (fun cx ch =>
      (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx = .ok cx' →
    KindsOK P cx.st → KindsOK P cx'.st
  | [], cx, cx', _, _, h, hK => by cases h; exact hK
  | ch :: order, cx, cx', hW, hL, h, hK => by
    rw [List.foldlM_cons] at h
    cases hf : (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx with
    | error e => rw [hf] at h; cases h
    | ok cx1 =>
      rw [hf] at h
      obtain ⟨-, hW1, hL1⟩ := turns_steps1_any (c := c) _ cx cx1 hW hL hf
      exact chunks_kindsOK o order cx1 cx' hW1 hL1 h (turns_kindsOK _ cx cx1 hW hL hf hK)

/-- **One tick keeps `KindsOK`.** -/
theorem tick_kindsOK {o : TickOracle} {s s' : St} (hW : Wf s) (hL : ListsOK c s)
    (h : tick c o s = .ok s') (hK : KindsOK P s) : KindsOK P s' := by
  set s0 := tickStart s with hs0
  set pw := (powerStage s).2 with hpw
  have hW0 : Wf s0 := tickStart_wf hW
  have hL0 : ListsOK c s0 := tickStart_lok hW hL
  cases hfold : (o.chunks s0 (occupiedChunks c s0)).val.foldlM (fun cx ch =>
      (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx)
      (⟨s0, pw⟩ : Ctx) with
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
    exact chunks_kindsOK _ _ ⟨s0, pw⟩ cx' hW0 hL0 hfold (tickStart_kindsOK hK)

/-- **A run keeps `KindsOK`.** -/
theorem stateAt_kindsOK {o : Oracle} {s : St} (hW : Wf s) (hL : ListsOK c s)
    (hK : KindsOK P s) : ∀ t, KindsOK P (stateAt c o s t) := by
  intro t
  induction t with
  | zero => exact hK
  | succ t ih =>
    obtain ⟨-, hWt, hLt, -⟩ := stateAt_spec (o := o) hW hL t
    obtain ⟨s', h, -⟩ := tick_spec hWt hLt (o t)
    have : stateAt c o s (t + 1) = s' := by simp [stateAt, h]
    rw [this]
    exact tick_kindsOK hWt hLt h ih

end

end

/-! ### Corollaries: no rod, redstone or solid block ever appears -/

section
variable {c : Config} {s : St}

/-- **No rods or redstone blocks appear.** -/
theorem stateAt_no_rod_redstone (hW : Wf s) (hL : ListsOK c s)
    (hs : ∀ q b, s.get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone) :
    ∀ (o : Oracle) t q b, (stateAt c o s t).get q = some b → b.kind ≠ .rod ∧ b.kind ≠ .redstone := by
  intro o t q b h
  have hK := stateAt_kindsOK (P := fun k => k ≠ .rod ∧ k ≠ .redstone) (o := o) hW hL
    (fun q b h _ => hs q b h) t
  by_cases ha : b.kind = .arm
  · rw [ha]; exact ⟨by decide, by decide⟩
  · exact hK q b h ha

/-- **No solid block appears, so nothing is ever hard-powered.** -/
theorem stateAt_no_hard (hW : Wf s) (hL : ListsOK c s)
    (hs : ∀ q b, s.get q = some b →
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed) :
    ∀ (o : Oracle) t p, hardPowered (stateAt c o s t) p = false := by
  intro o t p
  have hK := stateAt_kindsOK (P := fun k => k ≠ .slime ∧ k ≠ .honey ∧ k ≠ .stone ∧ k ≠ .glazed)
    (o := o) hW hL (fun q b h _ => hs q b h) t
  unfold hardPowered
  cases hg : (stateAt c o s t).get p with
  | none => rfl
  | some tb =>
    have hsol : isSolid tb = false := by
      have h4 : tb.kind ≠ .slime ∧ tb.kind ≠ .honey ∧ tb.kind ≠ .stone ∧ tb.kind ≠ .glazed := by
        by_cases ha : tb.kind = .arm
        · rw [ha]; exact ⟨by decide, by decide, by decide, by decide⟩
        · exact hK p tb hg ha
      obtain ⟨h1, h2, h3, h5⟩ := h4
      unfold isSolid
      simp [h1, h2, h3, h5]
    simp [hsol]

end

/-! ### The power speed bound with hypotheses on the start state only -/

section
variable {c : Config} {s : St}

/-- The hypotheses of `speed_bound_pow` that concern the states of the run follow from the start
state: no rod, no redstone block, no solid block. Only the pulse bound `W` remains. -/
theorem speed_bound_pow_start (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N) (W : Nat)
    (hrod : ∀ q b, s.get q = some b → b.kind ≠ .rod)
    (hred : ∀ q b, s.get q = some b → b.kind ≠ .redstone)
    (hsol : ∀ q b, s.get q = some b →
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed)
    (hpulse : ∀ o t, (stateAt c o s t).pulses.card ≤ W) :
    AlwaysAtMost c s (10 * c.pushLimit * W / s.N) :=
  speed_bound_pow hW hL hN W
    (fun o t q b h => stateAt_no_rod_redstone hW hL (fun q b h => ⟨hrod q b h, hred q b h⟩) o t q b h)
    (stateAt_no_hard hW hL hsol) hpulse

end

section
variable {c : Config} {s : St}

/-- Pending pulses sit on non-piston body cells: pulses plus pistons are at most the blocks. -/
theorem pulses_add_pistons_le (s : St) : s.pulses.card + (s.cls isPK).card ≤ s.N := by
  have hd : Disjoint s.pulses (s.cls isPK) := by
    rw [Finset.disjoint_left]
    intro q hq hq'
    rw [mem_pulses] at hq
    rw [St.mem_cls] at hq'
    obtain ⟨b, hb, hpk⟩ := hq'
    unfold St.pulseAt at hq
    rw [hb] at hq
    split at hq
    · rename_i d hh; cases hh; simp [Block.kind, isPK] at hpk
    · cases hq
  have hsub : s.pulses ∪ s.cls isPK ⊆ s.body := by
    intro q hq
    rcases Finset.mem_union.mp hq with h | h
    · exact (Finset.mem_filter.mp h).1
    · rw [St.mem_cls] at h
      obtain ⟨b, hb, hpk⟩ := h
      refine St.mem_body.mpr ⟨b, hb, ?_⟩
      intro hk; rw [hk] at hpk; simp [isPK] at hpk
  rw [← Finset.card_union_of_disjoint hd]
  exact Finset.card_le_card hsub

/-- **Power speed bound from the start state alone.** With no rod, no redstone block and no
solid block in `s`, every run has speed at most `10 · PL · (N - K) / N`, where `N` counts the
blocks and `K` the pistons: pending pulses sit on non-piston blocks, and neither `N` nor `K`
changes. -/
theorem speed_bound_pow_NK (hW : Wf s) (hL : ListsOK c s) (hN : 0 < s.N)
    (hrod : ∀ q b, s.get q = some b → b.kind ≠ .rod)
    (hred : ∀ q b, s.get q = some b → b.kind ≠ .redstone)
    (hsol : ∀ q b, s.get q = some b →
      b.kind ≠ .slime ∧ b.kind ≠ .honey ∧ b.kind ≠ .stone ∧ b.kind ≠ .glazed) :
    AlwaysAtMost c s (10 * c.pushLimit * ((s.N - (s.cls isPK).card : Nat) : ℚ) / s.N) := by
  refine speed_bound_pow_start hW hL hN (s.N - (s.cls isPK).card) hrod hred hsol ?_
  intro o t
  have hspec := stateAt_spec (o := o) hW hL
  have hNc : ∀ i, (stateAt c o s i).N = s.N := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(hspec i).2.2.2.count, ih]
  have hKc : ∀ i, ((stateAt c o s i).cls isPK).card = (s.cls isPK).card := by
    intro i
    induction i with
    | zero => rfl
    | succ i ih => rw [(stateAt_tick (o := o) hW hL i).kc, ih]
  have := pulses_add_pistons_le (stateAt c o s t)
  rw [hNc, hKc] at this
  omega

end

end FF
