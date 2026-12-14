import Formal.PL1.MoveStrict

/-
The strict move game with plain or sticky `U` and `D`.

This is `Formal/PL1/MoveGame.lean` with the stickiness of `U` and `D` as parameters: `Q` is sticky,
`P` is plain, `U` is sticky iff `stU`, `D` is sticky iff `stD`. In the strict game (no drops:
sticky pistons only pull, plain pistons only push) the five blocks never return to their shape
shifted one cell in `+X`, for every choice of `stU`, `stD`.

The proof is that of `MoveStrict.lean`. `U` is Y-moved only by `D` and `D` only by `U`, each always
in one direction, so their rows are constant. Lane `y U` is untouched by `U`'s own moves and `D`'s
moves go between two fixed lanes in one direction, so the lane keeps its members. Then `P`, `Q`, `U`
share the lane with a fixed order, which is impossible.
-/

namespace FF.MoveGame2

open FF.MoveGame

/-- `Q` is sticky, `P` plain, `U` sticky iff `stU`, `D` sticky iff `stD`, `O` not a piston. -/
def sticky2 (stU stD : Bool) : Kind → Bool
  | .P => false
  | .Q => true
  | .U => stU
  | .D => stD
  | .O => false

/-- One move (the law of `FF.MoveGame.step` with `sticky2`). -/
def step2 (stU stD : Bool) (c : Config) (s : Spec) : Option Config :=
  if isPiston s.actor && s.actor != s.target then
    if s.pull then
      if sticky2 stU stD s.actor && empty c (c s.actor + face s.actor)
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
def run2 (stU stD : Bool) (c : Config) : List Spec → Option Config
  | [] => some c
  | s :: l => (step2 stU stD c s).bind fun c' => run2 stU stD c' l

/-- A move that is a push by a sticky piston. -/
def isDrop2 (stU stD : Bool) (s : Spec) : Bool := sticky2 stU stD s.actor && !s.pull

/-- A strict move of the target `t` by the actor `a`: only `t` moves, one cell, into an empty cell.
`P` pushes `+X`, `Q` pulls `+X`; sticky `U` pulls from `y+2` down, plain `U` pushes from `y+1` up;
sticky `D` pulls from `y-2` up, plain `D` pushes from `y-1` down. -/
def Mv2 (stU stD : Bool) (c c' : Config) (a t : Kind) : Prop :=
  (∀ k, k ≠ t → c' k = c k) ∧ (∀ k, c k ≠ c' t) ∧
  ((a = .P ∧ (c t).1 = (c .P).1 + 1 ∧ (c t).2 = (c .P).2 ∧
      (c' t).1 = (c t).1 + 1 ∧ (c' t).2 = (c t).2) ∨
   (a = .Q ∧ (c t).1 = (c .Q).1 - 2 ∧ (c t).2 = (c .Q).2 ∧
      (c' t).1 = (c t).1 + 1 ∧ (c' t).2 = (c t).2) ∨
   (a = .U ∧ stU = true ∧ (c t).1 = (c .U).1 ∧ (c t).2 = (c .U).2 + 2 ∧
      (c' t).1 = (c t).1 ∧ (c' t).2 = (c t).2 - 1) ∨
   (a = .U ∧ stU = false ∧ (c t).1 = (c .U).1 ∧ (c t).2 = (c .U).2 + 1 ∧
      (c' t).1 = (c t).1 ∧ (c' t).2 = (c t).2 + 1) ∨
   (a = .D ∧ stD = true ∧ (c t).1 = (c .D).1 ∧ (c t).2 = (c .D).2 - 2 ∧
      (c' t).1 = (c t).1 ∧ (c' t).2 = (c t).2 + 1) ∨
   (a = .D ∧ stD = false ∧ (c t).1 = (c .D).1 ∧ (c t).2 = (c .D).2 - 1 ∧
      (c' t).1 = (c t).1 ∧ (c' t).2 = (c t).2 - 1))

theorem step2_Mv {stU stD : Bool} {c c' : Config} {s : Spec} (hd : isDrop2 stU stD s = false)
    (h : step2 stU stD c s = some c') : Mv2 stU stD c c' s.actor s.target := by
  obtain ⟨a, t, p⟩ := s
  simp only [step2] at h
  cases a <;> cases p <;> simp [isDrop2, sticky2, isPiston, face] at hd h
  case P.false =>
    obtain ⟨-, ⟨he, hc⟩, rfl⟩ := h
    have hc := of_decide_eq_true hc
    rw [empty_iff] at he
    simp only [Prod.ext_iff, Prod.fst_add, Prod.snd_add] at hc
    refine ⟨fun k hk => by simp [upd, hk], fun k => by simpa [upd] using he k, Or.inl ⟨rfl, ?_⟩⟩
    simp [upd]
    omega
  case Q.true =>
    obtain ⟨-, ⟨he, hc⟩, rfl⟩ := h
    have hc := of_decide_eq_true hc
    rw [empty_iff] at he
    simp only [Prod.ext_iff, Prod.fst_add, Prod.snd_add] at hc
    refine ⟨fun k hk => by simp [upd, hk], fun k => by simpa [upd] using he k,
      Or.inr (Or.inl ⟨rfl, ?_⟩)⟩
    simp [upd]
    omega
  case U.true =>
    obtain ⟨-, ⟨⟨hs, he⟩, hc⟩, rfl⟩ := h
    have hc := of_decide_eq_true hc
    rw [empty_iff] at he
    simp only [Prod.ext_iff, Prod.fst_add, Prod.snd_add] at hc
    refine ⟨fun k hk => by simp [upd, hk], fun k => by simpa [upd] using he k,
      Or.inr (Or.inr (Or.inl ⟨rfl, hs, ?_⟩))⟩
    simp [upd]
    omega
  case U.false =>
    obtain ⟨-, ⟨he, hc⟩, rfl⟩ := h
    have hc := of_decide_eq_true hc
    rw [empty_iff] at he
    simp only [Prod.ext_iff, Prod.fst_add, Prod.snd_add] at hc
    refine ⟨fun k hk => by simp [upd, hk], fun k => by simpa [upd] using he k,
      Or.inr (Or.inr (Or.inr (Or.inl ⟨rfl, hd, ?_⟩)))⟩
    simp [upd]
    omega
  case D.true =>
    obtain ⟨-, ⟨⟨hs, he⟩, hc⟩, rfl⟩ := h
    have hc := of_decide_eq_true hc
    rw [empty_iff] at he
    simp only [Prod.ext_iff, Prod.fst_add, Prod.snd_add] at hc
    refine ⟨fun k hk => by simp [upd, hk], fun k => by simpa [upd] using he k,
      Or.inr (Or.inr (Or.inr (Or.inr (Or.inl ⟨rfl, hs, ?_⟩))))⟩
    simp [upd]
    omega
  case D.false =>
    obtain ⟨-, ⟨he, hc⟩, rfl⟩ := h
    have hc := of_decide_eq_true hc
    rw [empty_iff] at he
    simp only [Prod.ext_iff, Prod.fst_add, Prod.snd_add] at hc
    refine ⟨fun k hk => by simp [upd, hk], fun k => by simpa [upd] using he k,
      Or.inr (Or.inr (Or.inr (Or.inr (Or.inr ⟨rfl, hd, ?_⟩))))⟩
    simp [upd]
    omega

theorem Mv2.P {stU stD : Bool} {c c' : Config} {a t : Kind} (h : Mv2 stU stD c c' a t)
    (ha : a = .P) :
    (c t).1 = (c .P).1 + 1 ∧ (c t).2 = (c .P).2 ∧ (c' t).1 = (c t).1 + 1 ∧
      (c' t).2 = (c t).2 := by
  rcases h.2.2 with ⟨_, h⟩ | ⟨h, _⟩ | ⟨h, _⟩ | ⟨h, _⟩ | ⟨h, _⟩ | ⟨h, _⟩
  · exact h
  all_goals exact absurd (h.symm.trans ha) (by decide)

theorem Mv2.Q {stU stD : Bool} {c c' : Config} {a t : Kind} (h : Mv2 stU stD c c' a t)
    (ha : a = .Q) :
    (c t).1 = (c .Q).1 - 2 ∧ (c t).2 = (c .Q).2 ∧ (c' t).1 = (c t).1 + 1 ∧
      (c' t).2 = (c t).2 := by
  rcases h.2.2 with ⟨h, _⟩ | ⟨_, h⟩ | ⟨h, _⟩ | ⟨h, _⟩ | ⟨h, _⟩ | ⟨h, _⟩
  · exact absurd (h.symm.trans ha) (by decide)
  · exact h
  all_goals exact absurd (h.symm.trans ha) (by decide)

theorem run_path2 (stU stD : Bool) : ∀ (l : List Spec) (c ce : Config),
    run2 stU stD c l = some ce → (∀ s ∈ l, isDrop2 stU stD s = false) →
    ∃ (n : ℕ) (path : ℕ → Config), path 0 = c ∧ path n = ce ∧
      ∀ i < n, ∃ a t, Mv2 stU stD (path i) (path (i+1)) a t := by
  intro l
  induction l with
  | nil =>
    intro c ce h _
    simp only [run2, Option.some.injEq] at h
    exact ⟨0, fun _ => c, rfl, h, fun i hi => absurd hi (Nat.not_lt_zero _)⟩
  | cons s l ih =>
    intro c ce h hl
    simp only [run2] at h
    cases hs : step2 stU stD c s with
    | none => simp [hs] at h
    | some c1 =>
      rw [hs] at h
      simp only [Option.bind_some] at h
      obtain ⟨n, path, h0, hn, hmv⟩ :=
        ih c1 ce h (fun s' hs' => hl s' (List.mem_cons_of_mem _ hs'))
      refine ⟨n + 1, fun i => match i with | 0 => c | j + 1 => path j, rfl, hn, ?_⟩
      intro i hi
      cases i with
      | zero =>
        show ∃ a t, Mv2 stU stD c (path 0) a t
        rw [h0]
        exact ⟨_, _, step2_Mv (hl s (by simp)) hs⟩
      | succ i => exact hmv i (by omega)

theorem chain_const' (f : ℕ → ℤ) (n : ℕ)
    (h : (∀ i < n, f i ≤ f (i+1)) ∨ (∀ i < n, f (i+1) ≤ f i)) (h0 : f n = f 0) :
    ∀ i ≤ n, f i = f 0 := by
  rcases h with h | h
  · exact chain_const f n h h0
  · have := chain_const (fun i => -f i) n (fun i hi => by have := h i hi; omega)
      (by simp only [h0])
    intro i hi
    have h2 : -f i = -f 0 := this i hi
    omega

/-- A strict run as a sequence of configurations ending one cell further in `X`. -/
structure Run2 (stU stD : Bool) (n : ℕ) (path : ℕ → Config) : Prop where
  mv : ∀ i < n, ∃ a t, Mv2 stU stD (path i) (path (i+1)) a t
  fin : ∀ k, (path n k).1 = (path 0 k).1 + 1 ∧ (path n k).2 = (path 0 k).2

/-! ### `U` and `D` keep their rows -/

theorem Run2.yU_const {stU stD : Bool} {n : ℕ} {path : ℕ → Config} (R : Run2 stU stD n path) :
    ∀ i ≤ n, (path i .U).2 = (path 0 .U).2 := by
  apply chain_const' (fun i => (path i .U).2) n _ (R.fin .U).2
  by_cases hD : stD = true
  · left
    intro i hi
    obtain ⟨a, t, hk, he, hM⟩ := R.mv i hi
    by_cases ht : t = .U
    · subst ht
      rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ |
        ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ <;>
        first | omega | (exfalso; simp_all)
    · rw [hk .U (fun h => ht h.symm)]
  · right
    intro i hi
    obtain ⟨a, t, hk, he, hM⟩ := R.mv i hi
    by_cases ht : t = .U
    · subst ht
      rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ |
        ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ <;>
        first | omega | (exfalso; simp_all)
    · rw [hk .U (fun h => ht h.symm)]

theorem Run2.yD_const {stU stD : Bool} {n : ℕ} {path : ℕ → Config} (R : Run2 stU stD n path) :
    ∀ i ≤ n, (path i .D).2 = (path 0 .D).2 := by
  apply chain_const' (fun i => (path i .D).2) n _ (R.fin .D).2
  by_cases hU : stU = true
  · right
    intro i hi
    obtain ⟨a, t, hk, he, hM⟩ := R.mv i hi
    by_cases ht : t = .D
    · subst ht
      rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ |
        ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ <;>
        first | omega | (exfalso; simp_all)
    · rw [hk .D (fun h => ht h.symm)]
  · left
    intro i hi
    obtain ⟨a, t, hk, he, hM⟩ := R.mv i hi
    by_cases ht : t = .D
    · subst ht
      rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ |
        ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ <;>
        first | omega | (exfalso; simp_all)
    · rw [hk .D (fun h => ht h.symm)]

/-! ### Every block is moved in `X` -/

theorem Run2.moves_exist {stU stD : Bool} {n : ℕ} {path : ℕ → Config} (R : Run2 stU stD n path)
    (k : Kind) :
    ∃ i < n, ∃ a, Mv2 stU stD (path i) (path (i+1)) a k ∧ (a = .P ∨ a = .Q) := by
  by_contra hcon
  have hcon' : ∀ i < n, ∀ a, Mv2 stU stD (path i) (path (i+1)) a k → a ≠ .P ∧ a ≠ .Q := by
    intro i hi a hM
    by_contra hne
    exact hcon ⟨i, hi, a, hM, by tauto⟩
  have key : ∀ i ≤ n, (path i k).1 = (path 0 k).1 := by
    intro i
    induction i with
    | zero => intro _; rfl
    | succ i ih =>
      intro hi
      have hi' : i < n := by omega
      rw [← ih hi'.le]
      obtain ⟨a, t, hmv, he, hM⟩ := R.mv i hi'
      by_cases ht : t = k
      · subst ht
        have := hcon' i hi' a ⟨hmv, he, hM⟩
        rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ |
          ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩
        · exact absurd rfl this.1
        · exact absurd rfl this.2
        all_goals omega
      · rw [hmv k (fun h => ht h.symm)]
  have h1 := key n le_rfl
  have h2 := (R.fin k).1
  omega

/-! ### Rows keep their members -/

theorem Run2.lane_step {stU stD : Bool} {n : ℕ} {path : ℕ → Config} (R : Run2 stU stD n path)
    (L yD : ℤ) (hU : ∀ i ≤ n, (path i .U).2 = L) (hD : ∀ i ≤ n, (path i .D).2 = yD) :
    ∀ i < n, ∀ k, ((path i k).2 = L ↔ (path (i+1) k).2 = L) := by
  have hmono : ∀ i < n,
      (stD = true → msum (lw L (sg L yD)) (path i) ≤ msum (lw L (sg L yD)) (path (i+1))) ∧
      (stD = false → msum (lw L (sg L yD)) (path (i+1)) ≤ msum (lw L (sg L yD)) (path i)) := by
    intro i hi
    obtain ⟨a, t, hk, he, hM⟩ := R.mv i hi
    have key := msum_move (lw L (sg L yD)) hk
    have u0 := hU i hi.le
    have d0 := hD i hi.le
    rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ |
      ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩
    · rw [h4] at key; exact ⟨fun _ => by omega, fun _ => by omega⟩
    · rw [h4] at key; exact ⟨fun _ => by omega, fun _ => by omega⟩
    · have e1 : lw L (sg L yD) (path (i+1) t).2 = 0 := lw_ne _ _ _ (by omega)
      have e2 : lw L (sg L yD) (path i t).2 = 0 := lw_ne _ _ _ (by omega)
      exact ⟨fun _ => by omega, fun _ => by omega⟩
    · have e1 : lw L (sg L yD) (path (i+1) t).2 = 0 := lw_ne _ _ _ (by omega)
      have e2 : lw L (sg L yD) (path i t).2 = 0 := lw_ne _ _ _ (by omega)
      exact ⟨fun _ => by omega, fun _ => by omega⟩
    · rw [show (path i t).2 = yD - 2 by omega, show (path (i+1) t).2 = yD - 1 by omega] at key
      have := lw_D L yD
      exact ⟨fun _ => by omega, fun hsD => absurd (hs.symm.trans hsD) (by decide)⟩
    · rw [show (path i t).2 = yD - 1 by omega, show (path (i+1) t).2 = yD - 2 by omega] at key
      have := lw_D L yD
      exact ⟨fun hsD => absurd (hs.symm.trans hsD) (by decide), fun _ => by omega⟩
  have hconst := chain_const' (fun i => msum (lw L (sg L yD)) (path i)) n (by
    cases hsD : stD
    · right; exact fun i hi => (hmono i hi).2 hsD
    · left; exact fun i hi => (hmono i hi).1 hsD) (by
    simp only [msum, (R.fin .P).2, (R.fin .Q).2, (R.fin .U).2, (R.fin .D).2, (R.fin .O).2])
  intro i hi k
  have hm : msum (lw L (sg L yD)) (path i) = msum (lw L (sg L yD)) (path (i+1)) := by
    have h1 := hconst i hi.le
    have h2 := hconst (i+1) hi
    omega
  obtain ⟨a, t, hk, he, hM⟩ := R.mv i hi
  by_cases hkt : k = t
  · rw [hkt]
    have key := msum_move (lw L (sg L yD)) hk
    have u0 := hU i hi.le
    have d0 := hD i hi.le
    rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ |
      ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩ | ⟨rfl, hs, h1, h2, h3, h4⟩
    · rw [h4]
    · rw [h4]
    · omega
    · omega
    · rw [show (path i t).2 = yD - 2 by omega, show (path (i+1) t).2 = yD - 1 by omega] at key
      have := D_nontouch L yD (by omega)
      omega
    · rw [show (path i t).2 = yD - 1 by omega, show (path (i+1) t).2 = yD - 2 by omega] at key
      have := D_nontouch L yD (by omega)
      omega
  · rw [hk k hkt]

theorem Run2.lane_const {stU stD : Bool} {n : ℕ} {path : ℕ → Config} (R : Run2 stU stD n path)
    (L yD : ℤ) (hU : ∀ i ≤ n, (path i .U).2 = L) (hD : ∀ i ≤ n, (path i .D).2 = yD)
    (k : Kind) (j : ℕ) (hj : j ≤ n) (h : (path j k).2 = L) : ∀ i ≤ n, (path i k).2 = L := by
  have := chain_iff (fun i => (path i k).2 = L) n (fun i hi => R.lane_step L yD hU hD i hi k)
  intro i hi
  exact (this i hi).2 ((this j hj).1 h)

/-! ### `P`, `Q`, `U` share a row -/

theorem Run2.lanes {stU stD : Bool} {n : ℕ} {path : ℕ → Config} (R : Run2 stU stD n path) :
    (∀ i ≤ n, (path i .P).2 = (path 0 .U).2) ∧ (∀ i ≤ n, (path i .Q).2 = (path 0 .U).2) := by
  have hU := R.yU_const
  have hD := R.yD_const
  have lc : ∀ k j, j ≤ n → (path j k).2 = (path 0 .U).2 →
      ∀ i ≤ n, (path i k).2 = (path 0 .U).2 :=
    fun k j hj h => R.lane_const _ _ hU hD k j hj h
  obtain ⟨jU, hjU, aU, hMU, haU⟩ := R.moves_exist .U
  obtain ⟨jP, hjP, aP, hMP, haP⟩ := R.moves_exist .P
  have hPQ : (path jP .P).2 = (path jP .Q).2 := by
    rcases haP with rfl | rfl
    · have := hMP.P rfl; omega
    · have := hMP.Q rfl; omega
  have hAU : (path jU aU).2 = (path jU .U).2 := by
    rcases haU with rfl | rfl
    · have := hMU.P rfl; omega
    · have := hMU.Q rfl; omega
  have hlaneA : ∀ i ≤ n, (path i aU).2 = (path 0 .U).2 :=
    lc aU jU hjU.le (by rw [hAU]; exact hU jU hjU.le)
  have hPQ' : (∀ i ≤ n, (path i .P).2 = (path 0 .U).2) ↔
      (∀ i ≤ n, (path i .Q).2 = (path 0 .U).2) := by
    constructor
    · intro h; exact lc .Q jP hjP.le (by rw [← hPQ]; exact h jP hjP.le)
    · intro h; exact lc .P jP hjP.le (by rw [hPQ]; exact h jP hjP.le)
  rcases haU with rfl | rfl
  · exact ⟨hlaneA, hPQ'.1 hlaneA⟩
  · exact ⟨hPQ'.2 hlaneA, hlaneA⟩

/-! ### The order inside the row is fixed -/

theorem Mv2.order {stU stD : Bool} {c c' : Config} {a t : Kind} (h : Mv2 stU stD c c' a t)
    (x y : Kind) (L : ℤ)
    (hx : (c x).2 = L) (hy : (c y).2 = L) (hx' : (c' x).2 = L) (hy' : (c' y).2 = L)
    (hlt : (c x).1 < (c y).1) : (c' x).1 < (c' y).1 := by
  by_cases htx : t = x
  · rw [htx] at h
    have hne : y ≠ x := by
      rintro rfl
      omega
    have e : c' y = c y := h.1 y hne
    have hE := h.2.1 y
    have h1 : (c y).1 ≠ (c' x).1 := fun e1 => hE (Prod.ext e1 (by omega))
    rw [e]
    rcases h.2.2 with ⟨ha, p1, p2, p3, p4⟩ | ⟨ha, p1, p2, p3, p4⟩ | ⟨ha, hs, p1, p2, p3, p4⟩ |
      ⟨ha, hs, p1, p2, p3, p4⟩ | ⟨ha, hs, p1, p2, p3, p4⟩ | ⟨ha, hs, p1, p2, p3, p4⟩ <;> omega
  · by_cases hty : t = y
    · rw [hty] at h
      have hne : x ≠ y := by
        rintro rfl
        omega
      have e : c' x = c x := h.1 x hne
      rw [e]
      rcases h.2.2 with ⟨ha, p1, p2, p3, p4⟩ | ⟨ha, p1, p2, p3, p4⟩ | ⟨ha, hs, p1, p2, p3, p4⟩ |
        ⟨ha, hs, p1, p2, p3, p4⟩ | ⟨ha, hs, p1, p2, p3, p4⟩ | ⟨ha, hs, p1, p2, p3, p4⟩ <;> omega
    · rw [h.1 x (fun e => htx e.symm), h.1 y (fun e => hty e.symm)]
      exact hlt

theorem Run2.order_const {stU stD : Bool} {n : ℕ} {path : ℕ → Config} (R : Run2 stU stD n path)
    (L : ℤ) (x y : Kind)
    (hx : ∀ i ≤ n, (path i x).2 = L) (hy : ∀ i ≤ n, (path i y).2 = L) :
    ∀ i ≤ n, ((path i x).1 < (path i y).1 ↔ (path 0 x).1 < (path 0 y).1) := by
  have hstep : ∀ i < n, (path i x).1 < (path i y).1 → (path (i+1) x).1 < (path (i+1) y).1 := by
    intro i hi hlt
    obtain ⟨a, t, hM⟩ := R.mv i hi
    exact Mv2.order hM x y L (hx i hi.le) (hy i hi.le) (hx (i+1) hi) (hy (i+1) hi) hlt
  intro i hi
  constructor
  · intro h
    have h1 := chain_imp (fun i => (path i x).1 < (path i y).1) n hstep i n hi le_rfl h
    have f1 := (R.fin x).1
    have f2 := (R.fin y).1
    omega
  · intro h
    exact chain_imp (fun i => (path i x).1 < (path i y).1) n hstep 0 i (Nat.zero_le _) hi h

/-! ### The contradiction -/

theorem path_no_advance2 {stU stD : Bool} {n : ℕ} {path : ℕ → Config} (R : Run2 stU stD n path) :
    False := by
  obtain ⟨hlP, hlQ⟩ := R.lanes
  have hlU := R.yU_const
  have oPQ := R.order_const _ .P .Q hlP hlQ
  have oPU := R.order_const _ .P .U hlP hlU
  have oUQ := R.order_const _ .U .Q hlU hlQ
  have oQU := R.order_const _ .Q .U hlQ hlU
  obtain ⟨jU, hjU, aU, hMU, haU⟩ := R.moves_exist .U
  obtain ⟨jP, hjP, aP, hMP, haP⟩ := R.moves_exist .P
  have hQ : aP = .Q := by
    rcases haP with rfl | rfl
    · have := hMP.P rfl; omega
    · rfl
  subst hQ
  obtain ⟨q1, q2, q3, q4⟩ := hMP.Q rfl
  have lPA := hlP jP hjP.le
  have lQA := hlQ jP hjP.le
  have lUA := hlU jP hjP.le
  have lPB := hlP jU hjU.le
  have lQB := hlQ jU hjU.le
  have lUB := hlU jU hjU.le
  have eU : (path jP .U).1 ≠ (path jP .P).1 + 1 := by
    intro e
    refine hMP.2.1 .U (Prod.ext ?_ ?_) <;> omega
  have sP : (path (jU+1) .P).1 = (path jU .P).1 := by rw [hMU.1 .P (by decide)]
  have sQ : (path (jU+1) .Q).1 = (path jU .Q).1 := by rw [hMU.1 .Q (by decide)]
  have a1 := oPQ jP hjP.le
  have a2 := oPQ jU hjU.le
  have a3 := oPU jP hjP.le
  have a4 := oPU jU hjU.le
  have a5 := oUQ jP hjP.le
  have a6 := oUQ jU hjU.le
  have a7 := oQU jU hjU.le
  have a8 := oQU (jU+1) hjU
  have a9 := oPU (jU+1) hjU
  rcases haU with rfl | rfl
  · obtain ⟨u1, u2, u3, u4⟩ := hMU.P rfl
    have eQ : (path jU .Q).1 ≠ (path jU .U).1 + 1 := by
      intro e
      refine hMU.2.1 .Q (Prod.ext ?_ ?_) <;> omega
    omega
  · obtain ⟨u1, u2, u3, u4⟩ := hMU.Q rfl
    have eP : (path jU .P).1 ≠ (path jU .Q).1 - 1 := by
      intro e
      refine hMU.2.1 .P (Prod.ext ?_ ?_) <;> omega
    omega

/-- In the strict game with plain or sticky `U` and `D` (no drops: sticky pistons only pull,
plain pistons only push) the five blocks never return to their shape shifted by one cell in
`+X`. -/
theorem strict_no_advance2 (stU stD : Bool) (c : Config) (l : List Spec)
    (hl : ∀ s ∈ l, isDrop2 stU stD s = false) :
    run2 stU stD c l ≠ some (shift c 1 0) := by
  intro h
  obtain ⟨n, path, h0, hn, hmv⟩ := run_path2 stU stD l c _ h hl
  refine path_no_advance2 (n := n) (path := path) ⟨hmv, fun k => ?_⟩
  rw [hn, h0]
  constructor <;> simp [shift]

/-! ### Sanity: both sticky is the original game -/

theorem sticky2_true_true : sticky2 true true = sticky := by
  funext k; cases k <;> rfl

theorem step2_true_true (c : Config) (s : Spec) : step2 true true c s = step c s := by
  simp only [step2, step, sticky2_true_true]

theorem run2_true_true (c : Config) (l : List Spec) : run2 true true c l = run c l := by
  induction l generalizing c with
  | nil => rfl
  | cons s l ih => simp only [run2, run, step2_true_true, ih]

theorem isDrop2_true_true (s : Spec) : isDrop2 true true s = isDrop s := by
  simp only [isDrop2, isDrop, sticky2_true_true]

/-- The original theorem is the case `stU = stD = true`. -/
theorem strict_no_advance_of_2 (c : Config) (l : List Spec) (hl : ∀ s ∈ l, isDrop s = false) :
    run c l ≠ some (shift c 1 0) := by
  rw [← run2_true_true]
  exact strict_no_advance2 true true c l (fun s hs => by rw [isDrop2_true_true]; exact hl s hs)

end FF.MoveGame2
