/-
`DiamondOK` from a one-step commutation check (`CHECKLIST.md` 2.8 of
`pl1_constructor_20261202`): `DiamondOK` asks for commutation along every reachable path, which
is exponential to check directly. If an invariant is kept by every step and any two different
steps commute from every state satisfying it, `DiamondOK` holds from every such state
(`diamondOK_of_inv`), and so does `TurnsOK` for every chunk order (`turnsOK_of_inv`), so the
tick does not depend on the piston orders (`tick_eq_of_inv`).
-/
import Formal.Diamond

namespace FF

theorem diamondOK_of_inv {α β ε : Type} [DecidableEq β] (f : α → β → Except ε α)
    (I : α → Prop) (hI : ∀ x p y, I x → f x p = .ok y → I y)
    (hc : ∀ x, I x → ∀ p q, p ≠ q → (f x p >>= fun y => f y q) = (f x q >>= fun y => f y p)) :
    ∀ (L : List β) (x : α), I x → DiamondOK f x L := by
  suffices H : ∀ n (L : List β) (x : α), L.length = n → I x → DiamondOK f x L from
    fun L x => H _ L x rfl
  intro n
  induction n using Nat.strong_induction_on with
  | _ n ih =>
  intro L x hn hx
  rw [DiamondOK_iff]
  refine ⟨fun p _ q _ hpq => hc x hx p q hpq, fun p hp y hy => ?_⟩
  have hlt : (L.erase p).length < n := by
    rw [List.length_erase_of_mem hp, ← hn]
    exact Nat.sub_one_lt (List.length_pos_of_mem hp).ne'
  exact ih _ hlt _ y rfl (hI x p y hx hy)

/-- If piston turns keep `I` and any two different ones commute from every context satisfying
`I`, every chunk order has commuting turns from every such context. -/
theorem turnsOK_of_inv (c : Config) (I : Ctx → Prop)
    (hI : ∀ cx p cy, I cx → pistonTurn c cx p = .ok cy → I cy)
    (hc : ∀ cx, I cx → ∀ p q, p ≠ q →
      (pistonTurn c cx p >>= fun y => pistonTurn c y q) =
        (pistonTurn c cx q >>= fun y => pistonTurn c y p)) :
    ∀ (order : List Chunk) (cx : Ctx), I cx → TurnsOK c order cx := by
  intro order
  induction order with
  | nil => intro cx _; trivial
  | cons ch rest ih =>
    intro cx hx
    refine ⟨diamondOK_of_inv (pistonTurn c) I hI hc _ cx hx, fun cx' h => ih cx' ?_⟩
    -- the invariant survives the fold
    have key : ∀ (L : List _) (cx cx' : Ctx), I cx → L.foldlM (pistonTurn c) cx = .ok cx' →
        I cx' := by
      intro L
      induction L with
      | nil => intro cx cx' hx h; simp [List.foldlM, pure, Except.pure] at h; exact h ▸ hx
      | cons p L ihL =>
        intro cx cx' hx h
        rw [List.foldlM_cons] at h
        cases hp : pistonTurn c cx p with
        | error e => rw [hp] at h; cases h
        | ok y =>
          rw [hp] at h
          exact ihL y cx' (hI cx p y hx hp) h
    exact key _ cx cx' hx h

/-- **Order independence from a one-step check**: with the same chunk order, the tick does not
depend on the piston orders if the piston turns commute pairwise on an invariant that holds
after the power stage. -/
theorem tick_eq_of_inv (c : Config) (o o' : TickOracle) (s : St) (hco : o.chunks = o'.chunks)
    (I : Ctx → Prop)
    (hI : ∀ cx p cy, I cx → pistonTurn c cx p = .ok cy → I cy)
    (hc : ∀ cx, I cx → ∀ p q, p ≠ q →
      (pistonTurn c cx p >>= fun y => pistonTurn c y q) =
        (pistonTurn c cx q >>= fun y => pistonTurn c y p))
    (h0 : I ⟨clearAngry (powerStage s).1 (powerStage s).2, (powerStage s).2⟩) :
    tick c o s = tick c o' s :=
  tick_eq_of_turnsOK c o o' s hco (turnsOK_of_inv c I hI hc _ _ h0)

end FF
