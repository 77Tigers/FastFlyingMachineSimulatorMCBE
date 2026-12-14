/-
The PL1 move game.

This is the move law of `Formal/PL1/Move.lean` (`turn_step1`: each piston turn moves at most one
block one cell, pushed from directly behind or pulled by a sticky piston two cells ahead) with
power, timing and arms relaxed: five labelled blocks sit in the plane, and a move is a piston
pushing the block directly in front of it into an empty cell, or a sticky piston pulling the
block two cells ahead into the empty cell in front of it.

Together with `pl1_five_blocks` (`Formal/PL1/Five.lean`: fewer than five blocks never fly) this
shows five is exactly the movement minimum: the 13 move witness below returns the five blocks
`D O P Q U` to their start shape shifted by one cell in X, and repeating it flies forever
(`moveGame_flies`). So movement arguments alone cannot rule out a PL1 flyer.

Block kinds: `P` (+X piston, not sticky), `Q` (-X piston, sticky), `U` (+Y piston, sticky),
`D` (-Y piston, sticky), `O` (not a piston). In the relaxed game every piston may push and the
sticky ones may also pull.
-/
import Mathlib.Tactic

namespace FF.MoveGame

/-- The five blocks. -/
inductive Kind where
  | P | Q | U | D | O
  deriving DecidableEq, Repr

abbrev Pos := Int × Int

/-- A configuration: where each block is. -/
abbrev Config := Kind → Pos

/-- Every block. -/
def allKinds : List Kind := [.P, .Q, .U, .D, .O]

instance : Fintype Kind := Fintype.ofList allKinds (by intro x; cases x <;> decide)

/-- Facing vector (the non-piston `O` faces nowhere). -/
def face : Kind → Pos
  | .P => (1, 0)
  | .Q => (-1, 0)
  | .U => (0, 1)
  | .D => (0, -1)
  | .O => (0, 0)

/-- Sticky pistons can pull. -/
def sticky : Kind → Bool
  | .Q => true
  | .U => true
  | .D => true
  | _ => false

/-- Is `O` a piston? -/
def isPiston : Kind → Bool
  | .O => false
  | _ => true

/-- A move: `actor` pushes or pulls `target`. -/
structure Spec where
  actor : Kind
  target : Kind
  pull : Bool
  deriving DecidableEq, Repr

/-- Nobody is at `q`. -/
def empty (c : Config) (q : Pos) : Bool := allKinds.all fun k => decide (c k ≠ q)

/-- Move block `t` to `q`. -/
def upd (c : Config) (t : Kind) (q : Pos) : Config :=
  fun k => if k = t then q else c k

/-- One move. Push: the target is at `p + f`, the cell `p + 2f` is empty. Pull (sticky only): the
cell `p + f` is empty and the target is at `p + 2f`. -/
def step (c : Config) (s : Spec) : Option Config :=
  if isPiston s.actor && s.actor != s.target then
    if s.pull then
      if sticky s.actor && empty c (c s.actor + face s.actor)
          && decide (c s.target = c s.actor + face s.actor + face s.actor) then
        some (upd c s.target (c s.actor + face s.actor))
      else none
    else
      if empty c (c s.actor + face s.actor + face s.actor)
          && decide (c s.target = c s.actor + face s.actor) then
        some (upd c s.target (c s.actor + face s.actor + face s.actor))
      else none
  else none

/-- Run a list of moves. -/
def run (c : Config) : List Spec → Option Config
  | [] => some c
  | s :: l => (step c s).bind fun c' => run c' l

/-- Translate a configuration. -/
def shift (c : Config) (dx dy : Int) : Config := fun k => ((c k).1 + dx, (c k).2 + dy)

/-- A move that is a push by a sticky piston (a "drop"). -/
def isDrop (s : Spec) : Bool := sticky s.actor && !s.pull

/-- The start shape: `D(0,3) O(3,3) P(0,1) Q(2,2) U(1,1)`. -/
def start : Config
  | .D => (0, 3)
  | .O => (3, 3)
  | .P => (0, 1)
  | .Q => (2, 2)
  | .U => (1, 1)

/-- The 13 move witness. -/
def witness : List Spec :=
  [ ⟨.P, .U, false⟩, ⟨.D, .P, true⟩, ⟨.Q, .P, true⟩, ⟨.U, .Q, false⟩, ⟨.Q, .D, true⟩,
    ⟨.U, .Q, true⟩, ⟨.P, .Q, false⟩, ⟨.Q, .P, true⟩, ⟨.U, .P, false⟩, ⟨.P, .O, false⟩,
    ⟨.U, .P, true⟩, ⟨.Q, .P, false⟩, ⟨.D, .P, false⟩ ]

theorem witness_length : witness.length = 13 := by decide

theorem witness_drops : (witness.filter isDrop).length = 4 := by decide

theorem witness_valid : run start witness = some (shift start 1 0) := by decide

/-! ### Translation invariance and the infinite flight -/

theorem shift_apply (c : Config) (dx dy : Int) (k : Kind) :
    shift c dx dy k = c k + (dx, dy) := rfl

theorem shift_shift (c : Config) (a b a' b' : Int) :
    shift (shift c a b) a' b' = shift c (a + a') (b + b') := by
  funext k
  simp only [shift, add_assoc]

theorem empty_shift (c : Config) (dx dy : Int) (q : Pos) :
    empty (shift c dx dy) (q + (dx, dy)) = empty c q := by
  simp [empty, shift_apply]

theorem upd_shift (c : Config) (dx dy : Int) (t : Kind) (q : Pos) :
    upd (shift c dx dy) t (q + (dx, dy)) = shift (upd c t q) dx dy := by
  funext k
  by_cases h : k = t <;> simp [upd, shift_apply, h]

/-- Moves commute with translation. -/
theorem step_shift (c : Config) (dx dy : Int) (s : Spec) :
    step (shift c dx dy) s = (step c s).map (fun c' => shift c' dx dy) := by
  have h1 : ∀ p f : Pos, p + (dx, dy) + f = p + f + (dx, dy) := fun p f => add_right_comm _ _ _
  simp only [step, shift_apply, h1, empty_shift]
  split_ifs <;> simp_all [upd_shift]

theorem run_shift (dx dy : Int) (l : List Spec) :
    ∀ c : Config, run (shift c dx dy) l = (run c l).map (fun c' => shift c' dx dy) := by
  induction l with
  | nil => intro c; rfl
  | cons s l ih =>
    intro c
    simp only [run, step_shift]
    cases step c s <;> simp [ih]

/-- `n` copies of a move list. -/
def rep (l : List Spec) : Nat → List Spec
  | 0 => []
  | n + 1 => l ++ rep l n

theorem run_append (c : Config) (l₁ l₂ : List Spec) :
    run c (l₁ ++ l₂) = (run c l₁).bind fun c' => run c' l₂ := by
  induction l₁ generalizing c with
  | nil => rfl
  | cons s l ih =>
    simp only [List.cons_append, run]
    cases step c s <;> simp [ih]

/-- The witness repeated `n` times moves the shape `n` cells in X. -/
theorem moveGame_flies : ∀ n : Nat,
    run start (rep witness n) = some (shift start (n : Int) 0) := by
  intro n
  induction n with
  | zero =>
    have : shift start 0 0 = start := by funext k; simp [shift]
    simp [rep, run, this]
  | succ n ih =>
    rw [rep, run_append, witness_valid]
    simp only [Option.bind_some, run_shift, ih, Option.map_some, shift_shift]
    simp

end FF.MoveGame

