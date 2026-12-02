/-
The diamond lemma for monadic folds over permutations, and its use for the piston turns of one
chunk: if every two remaining piston turns commute (from every reachable state), the order in
which the oracle visits a chunk's pistons does not matter.
-/
import Formal.Sim
import Formal.Lemmas.TickPrelude

namespace FF

/-- From `x`, with the steps `L` still to do: every two different steps commute, and the same
holds after each step that succeeds. -/
def DiamondOK {α β ε : Type} [DecidableEq β] (f : α → β → Except ε α) : α → List β → Prop
  | x, L => (∀ p ∈ L, ∀ q ∈ L, p ≠ q →
        (f x p >>= fun y => f y q) = (f x q >>= fun y => f y p)) ∧
      ∀ p ∈ L, ∀ y, f x p = .ok y → DiamondOK f y (L.erase p)
termination_by _ L => L.length
decreasing_by exact List.length_erase_of_mem ‹_› ▸ Nat.sub_one_lt (List.length_pos_of_mem ‹_›).ne'

theorem DiamondOK_iff {α β ε : Type} [DecidableEq β] (f : α → β → Except ε α) (x : α)
    (L : List β) : DiamondOK f x L ↔ ((∀ p ∈ L, ∀ q ∈ L, p ≠ q →
        (f x p >>= fun y => f y q) = (f x q >>= fun y => f y p)) ∧
      ∀ p ∈ L, ∀ y, f x p = .ok y → DiamondOK f y (L.erase p)) := by
  rw [DiamondOK]

/-- The diamond lemma: if every two remaining steps commute from every reachable state, a
monadic fold over a duplicate-free list gives the same result for every permutation. -/
theorem foldlM_perm_of_diamond {α β ε : Type} [DecidableEq β] (f : α → β → Except ε α) :
    ∀ (x : α) (L L' : List β), L.Nodup → L'.Perm L → DiamondOK f x L →
      L'.foldlM f x = L.foldlM f x := by
  suffices H : ∀ n (x : α) (L L' : List β), L.length = n → L.Nodup → L'.Perm L →
      DiamondOK f x L → L'.foldlM f x = L.foldlM f x from
    fun x L L' => H _ x L L' rfl
  intro n
  induction n using Nat.strong_induction_on with
  | _ n ih =>
  intro x L L' hn hnd hp hD
  have hD' := (DiamondOK_iff f x L).mp hD
  cases L with
  | nil => rw [List.perm_nil.mp hp]
  | cons q R =>
  cases L' with
  | nil => exact absurd (List.nil_perm.mp hp) (by simp)
  | cons p R' =>
  have hndR : R.Nodup := (List.nodup_cons.mp hnd).2
  have hqR : q ∉ R := (List.nodup_cons.mp hnd).1
  by_cases hpq : p = q
  · subst hpq
    rw [List.foldlM_cons, List.foldlM_cons]
    cases h : f x p with
    | error e => simp [bind, Except.bind]
    | ok y =>
      simp only [bind, Except.bind]
      have hy := hD'.2 p (by simp) y h
      rw [List.erase_cons_head] at hy
      exact ih R.length (by simp at hn; omega) y R R' rfl hndR (List.Perm.cons_inv hp) hy
  · have hpR : p ∈ R := by
      have : p ∈ q :: R := hp.subset (by simp)
      simpa [hpq] using this
    have hE : (q :: R).erase p = q :: R.erase p := by
      rw [List.erase_cons_tail (by simpa using Ne.symm hpq)]
    have hM : (R.erase p).Nodup := hndR.erase p
    have hqM : q ∉ R.erase p := fun h => hqR (List.mem_of_mem_erase h)
    -- the permuted fold starts with `p`, then continues like `p :: q :: M`
    have hA : (p :: R').foldlM f x = (p :: q :: R.erase p).foldlM f x := by
      rw [List.foldlM_cons, List.foldlM_cons]
      cases h : f x p with
      | error e => simp [bind, Except.bind]
      | ok y =>
        simp only [bind, Except.bind]
        have hy := hD'.2 p (by simp [hpR]) y h
        rw [hE] at hy
        have hperm : R'.Perm (q :: R.erase p) := by
          have h1 := List.perm_cons_erase (a := p) (l := q :: R) (by simp [hpR])
          rw [hE] at h1
          exact List.Perm.cons_inv (hp.trans h1)
        have hlen : (q :: R.erase p).length < n := by
          rw [← hE, List.length_erase_of_mem (by simp [hpR])]; simp at hn ⊢; omega
        exact ih _ hlen y (q :: R.erase p) R' rfl (List.nodup_cons.mpr ⟨hqM, hM⟩) hperm hy
    -- the original fold starts with `q`, then continues like `q :: p :: M`
    have hB : (q :: R).foldlM f x = (q :: p :: R.erase p).foldlM f x := by
      rw [List.foldlM_cons, List.foldlM_cons]
      cases h : f x q with
      | error e => simp [bind, Except.bind]
      | ok y =>
        simp only [bind, Except.bind]
        have hy := hD'.2 q (by simp) y h
        rw [List.erase_cons_head] at hy
        have hperm : (p :: R.erase p).Perm R := (List.perm_cons_erase hpR).symm
        exact (ih R.length (by simp at hn; omega) y R (p :: R.erase p) rfl hndR hperm hy).symm
    rw [hA, hB]
    have hcomm := hD'.1 p (by simp [hpR]) q (by simp) hpq
    simp only [List.foldlM_cons]
    have e1 : ∀ (a b : β) (M : List β) (x : α),
        (f x a >>= fun y => f y b >>= fun z => M.foldlM f z) =
          ((f x a >>= fun y => f y b) >>= fun z => M.foldlM f z) := by
      intro a b M x; rw [bind_assoc]
    rw [e1, e1, hcomm]

/-! ## The piston turns of one chunk -/

/-- The order in which the oracle visits a chunk's pistons does not matter, if every two
remaining piston turns commute (from every reachable state). -/
theorem chunkTurn_eq_of_diamond (c : Config) (o : TickOracle) (cx : Ctx) (ch : Chunk)
    (h : DiamondOK (pistonTurn c) cx (candidates c cx.st ch)) :
    (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx =
      (candidates c cx.st ch).foldlM (pistonTurn c) cx :=
  foldlM_perm_of_diamond (pistonTurn c) cx _ _ candidates_nodup
    (o.pistons cx.st ch (candidates c cx.st ch)).property h

/-- Every chunk turn of the chunk order `order`, started from `cx`, has commuting piston turns
(checked along the canonical visiting order, which gives the same result by the diamond lemma). -/
def TurnsOK (c : Config) : List Chunk → Ctx → Prop
  | [], _ => True
  | ch :: rest, cx =>
    DiamondOK (pistonTurn c) cx (candidates c cx.st ch) ∧
      ∀ cx', (candidates c cx.st ch).foldlM (pistonTurn c) cx = .ok cx' → TurnsOK c rest cx'

/-- If all chunk turns of `order` have commuting piston turns, the chunk fold does not depend on
the piston orders. -/
theorem chunkFoldM_eq_of_turnsOK (c : Config) (o o' : TickOracle) :
    ∀ (order : List Chunk) (cx : Ctx), TurnsOK c order cx →
      order.foldlM (fun cx ch =>
        (o.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx =
      order.foldlM (fun cx ch =>
        (o'.pistons cx.st ch (candidates c cx.st ch)).val.foldlM (pistonTurn c) cx) cx := by
  intro order
  induction order with
  | nil => intro cx _; rfl
  | cons ch rest ih =>
    intro cx hT
    rw [TurnsOK] at hT
    simp only [List.foldlM_cons]
    rw [chunkTurn_eq_of_diamond c o cx ch hT.1, chunkTurn_eq_of_diamond c o' cx ch hT.1]
    cases h : (candidates c cx.st ch).foldlM (pistonTurn c) cx with
    | error e => simp [bind, Except.bind]
    | ok cx' => simp only [bind, Except.bind]; exact ih cx' (hT.2 cx' h)

/-- The tick result does not depend on the piston orders, if every chunk turn (of the chunk
order in use) has commuting piston turns. -/
theorem tick_eq_of_turnsOK (c : Config) (o o' : TickOracle) (s : St)
    (hc : o.chunks = o'.chunks)
    (h : TurnsOK c
      (o.chunks (clearAngry (powerStage s).1 (powerStage s).2)
        (occupiedChunks c (clearAngry (powerStage s).1 (powerStage s).2))).val
      ⟨clearAngry (powerStage s).1 (powerStage s).2, (powerStage s).2⟩) :
    tick c o s = tick c o' s := by
  unfold tick
  rcases hps : powerStage s with ⟨s1, pw⟩
  rw [hps] at h
  dsimp only at h
  rw [← hc]
  simp only [bind, Except.bind]
  rw [chunkFoldM_eq_of_turnsOK c o o' _ _ h]

end FF
