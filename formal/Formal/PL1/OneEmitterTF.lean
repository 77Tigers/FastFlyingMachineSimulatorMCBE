/-
**One power emitter along a token-free run** (`THEORY.md` 1.20 in
`flyers/WIP/experiments/pl1_constructor_20261202`): `pl1_one_emitter` under the run-level
hypothesis `TokenFree` (every piston in state 1 after a tick is in that tick's power set), the
same hypothesis as `pl1_one_obs` (1.15).

`turn_ebnd_of_fire` (`Formal/PL1/OneEmitterChunk.lean`) needs, per turn, that a piston that fires
is in the power set. `TokenFree` speaks of the tick's result. The bridge: a piston that extends in
its turn is in state 1 right after it, and a visited piston in state 1 stays in state 1 for the
rest of the tick (`TurnEffect.frozen_ne`: a turn changes no other piston's frozen state). So the
tick invariant carries the bounds *conditionally*: if every visited piston now in state 1 is in
the power set, then `EBnd B M` holds now. At the end of the tick the condition is `TokenFree`.

* `turn_ebnd_tf`: one turn keeps the bounds if the turning piston, once in state 1 after its
  turn, is in the power set.
* `tick_ebnd_tf`: one tick keeps the bounds if every piston in state 1 after it is in the power
  set.
* `pl1_one_emitter_tf`, `pl1_one_emitter_adv_tf`: the bounds `EBnd B M` (with `B + 4 ≤ M`) and
  speed 0 along a token-free run. The calm, powered-angry and one-chunk versions follow
  (`tokenFree_of_noAngry`, `tokenFree_of_angryPw`, `tokenFree_of_oneChunk`).
-/
import Formal.PL1.OneEmitterChunk

namespace FF

open Std

/-- **One turn keeps the bounds**, if the turning piston, when it is in state 1 after its turn,
is in the power set. -/
theorem turn_ebnd_tf {c : Config} {s : St} {cx cx' : Ctx} {V : List Pos} {pos : Pos}
    {B M : Int} (hPL : c.pushLimit = 1) (hWs : Wf s) (hone : OneEm s) (hBs : EBnd B M s)
    (hBM : B + 4 ≤ M)
    (hI : TickInv2 c (tickStart s) (powerStage s).2 cx V) (hG : StillInv (tickStart s) cx)
    (hfp : HasState cx'.st pos 1 → (powerStage s).2.contains pos = true)
    (hB : EBnd B M cx.st) (h : pistonTurn c cx pos = .ok cx') : EBnd B M cx'.st := by
  have hW := hI.base.wf
  rcases turn_cases hW h with ⟨rfl, -⟩ | ⟨d, st, an, hg, rfl⟩ | ⟨d, st, an, S, hg, hS, hR, -⟩ |
      ⟨d, st, an, k, next, hg, hkn, -, -⟩ | ⟨d, st, an, hg, -, -, -, -⟩
  · exact hB
  · -- failed extension: only the piston's angry bit changes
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
  · -- extension: the piston is in state 1 afterwards, hence in the power set
    have hpw : (powerStage s).2.contains pos = true :=
      hfp ⟨d, st, false, by rw [hR.get]; simp⟩
    exact turn_ebnd_of_fire hPL hWs hone hBs hBM hI hG (fun _ _ _ _ _ => hpw) hB h
  · -- finish: the piston is in state 1 or 3, so it does not fire
    refine turn_ebnd_of_fire hPL hWs hone hBs hBM hI hG (fun d' st' an' hg' _ => ?_) hB h
    rw [hg] at hg'
    simp only [Option.some.injEq, Block.piston.injEq] at hg'
    obtain ⟨-, -, -, rfl, -⟩ := hg'
    rcases hkn with ⟨h1, -⟩ | ⟨h1, -⟩ <;> simp at h1
  · -- retraction: the piston is in state 2, so it does not fire
    refine turn_ebnd_of_fire hPL hWs hone hBs hBM hI hG (fun d' st' an' hg' _ => ?_) hB h
    rw [hg] at hg'
    simp at hg'

/-- **One tick keeps the bounds**, if every piston in state 1 after the tick is in the power set
of its power stage (the tick is token-free). -/
theorem tick_ebnd_tf {c : Config} {o : TickOracle} {s s' : St} {B M : Int}
    (hPL : c.pushLimit = 1) (hW : Wf s) (hL : ListsOK c s) (hone : OneEm s) (hBM : B + 4 ≤ M)
    (hBs : EBnd B M s) (h : tick c o s = .ok s')
    (htf : ∀ p, HasState s' p 1 → (powerStage s).2.contains p = true) : EBnd B M s' := by
  obtain ⟨cx', V, he, -, ⟨-, hQ⟩, -⟩ := tick_inv hW hL h
    (fun cx V => StillInv (tickStart s) cx ∧
      ((∀ p ∈ V, HasState cx.st p 1 → (powerStage s).2.contains p = true) → EBnd B M cx.st))
    ⟨fun q b hq _ _ => by rw [show (tickStart s).get q = some b from hq]; rfl,
     fun _ => ebnd_tickStart hW hBs⟩
    (fun cx cx' V pos hI hQ hpos ht => by
      refine ⟨stillInv_step hI hQ.1 hpos ht, fun hV' => ?_⟩
      obtain ⟨cx1, h1, hE⟩ := turn_effect (c := c) (pos := pos) hI.base.wf hI.base.lok
      rw [ht] at h1; cases h1
      -- a visited piston in state 1 stays in state 1 through this turn
      have hV : ∀ p ∈ V, HasState cx.st p 1 → (powerStage s).2.contains p = true := by
        rintro p hp ⟨d, st, an, hg⟩
        have hne : p ≠ pos := fun e => hpos (e ▸ hp)
        exact hV' p (List.mem_append_left _ hp)
          ⟨d, st, an, ((hE.frozen_ne p hne d st an 1).mpr ⟨by decide, hg⟩).2⟩
      exact turn_ebnd_tf hPL hW hone hBs hBM hI hQ.1 (hV' pos (by simp)) (hQ.2 hV) ht)
  subst he
  exact hQ fun p _ h1 => htf p h1

/-- **One power emitter is not enough at push limit 1 (`THEORY.md` 1.20).** At push limit 1, from
a well-formed state with at most one observer, rod or redstone block (any number of solid
blocks, pistons and other blocks), along a token-free run (`TokenFree`: every piston in state 1
after a tick is in that tick's power set), the bounds `EBnd B M` (with `B + 4 ≤ M`) hold at every
time: no block ever gets beyond `M`. Any number of pistons, in any facings, any chunks, no
hypothesis on anger. -/
theorem pl1_one_emitter_tf {c : Config} {o : Oracle} {s : St} {B M : Int}
    (hPL : c.pushLimit = 1) (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (htf : TokenFree c o s) (hBM : B + 4 ≤ M) (hBs : EBnd B M s) :
    ∀ t, EBnd B M (stateAt c o s t) := by
  have hspec := stateAt_spec (o := o) hW hL
  have htk := tick_stateAt (o := o) hW hL
  have hRc := stateAt_em_card (o := o) hW hL hone
  intro t
  induction t with
  | zero => exact hBs
  | succ t ih =>
    exact tick_ebnd_tf hPL (hspec t).2.1 (hspec t).2.2.1 (oneEm_of_card (hRc t)) hBM ih
      (htk t) (htf t)

/-- **Speed 0 with one power emitter at push limit 1, along a token-free run.** Under the
hypotheses of `pl1_one_emitter_tf` (the bounds taken from the start state), the run never
advances by more than a constant. -/
theorem pl1_one_emitter_adv_tf {c : Config} {o : Oracle} {s : St} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1) (htf : TokenFree c o s) :
    ∃ C : ℚ, ∀ (t : Nat) (d : ℚ), AdvancedBy c o s t d → d ≤ C := by
  obtain ⟨M0, hM0⟩ := exists_max_x s
  have hB0 : EBnd M0 (M0 + 4) s :=
    ⟨fun q b h => (hM0 q b h).trans (by omega), fun q b h _ => hM0 q b h,
      fun q st an k h _ => (hM0 q _ h).trans (by omega)⟩
  exact adv_of_ebnd hW hL (pl1_one_emitter_tf hPL hW hL hone htf (_root_.le_refl _) hB0)

/-- The powered-angry version from the token-free one. -/
example {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hap : ∀ t, AngryPw (tickStart (stateAt c o s t)) (powerStage (stateAt c o s t)).2)
    (hBM : B + 4 ≤ M) (hBs : EBnd B M s) : ∀ t, EBnd B M (stateAt c o s t) :=
  pl1_one_emitter_tf hPL hW hL hone (tokenFree_of_angryPw hW hL hap) hBM hBs

/-- The one-chunk version from the token-free one. -/
example {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hoc : ∀ t, OneChunk c (stateAt c o s t))
    (hBM : B + 4 ≤ M) (hBs : EBnd B M s) : ∀ t, EBnd B M (stateAt c o s t) :=
  pl1_one_emitter_tf hPL hW hL hone (tokenFree_of_oneChunk hW hL hoc) hBM hBs

/-- The calm version from the token-free one. -/
example {c : Config} {o : Oracle} {s : St} {B M : Int} (hPL : c.pushLimit = 1)
    (hW : Wf s) (hL : ListsOK c s) (hone : (s.cls isEmK).card ≤ 1)
    (hna : ∀ t, NoAngry (tickStart (stateAt c o s t)))
    (hBM : B + 4 ≤ M) (hBs : EBnd B M s) : ∀ t, EBnd B M (stateAt c o s t) :=
  pl1_one_emitter_tf hPL hW hL hone (tokenFree_of_noAngry hW hL hna) hBM hBs

end FF
