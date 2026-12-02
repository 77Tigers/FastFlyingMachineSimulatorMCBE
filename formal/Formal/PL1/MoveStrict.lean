import Formal.PL1.MoveGame

namespace FF.MoveGame

theorem empty_iff {c : Config} {q : Pos} : empty c q = true ↔ ∀ k, c k ≠ q := by
  constructor
  · intro h k
    simp only [empty, allKinds, List.all_cons, List.all_nil, Bool.and_true, Bool.and_eq_true,
      decide_eq_true_eq] at h
    obtain ⟨h1, h2, h3, h4, h5⟩ := h
    cases k <;> assumption
  · intro h
    simp only [empty, allKinds, List.all_cons, List.all_nil, Bool.and_true, Bool.and_eq_true,
      decide_eq_true_eq]
    exact ⟨h _, h _, h _, h _, h _⟩

/-- A strict move of the target `t` by the actor `a`: only `t` moves; `P` pushes it one cell in
`+X`, `Q` pulls it one cell in `+X`, `U` pulls it one cell down, `D` pulls it one cell up; the
destination is empty. -/
def Mv (c c' : Config) (a t : Kind) : Prop :=
  (∀ k, k ≠ t → c' k = c k) ∧ (∀ k, c k ≠ c' t) ∧
  ((a = .P ∧ (c t).1 = (c .P).1 + 1 ∧ (c t).2 = (c .P).2 ∧
      (c' t).1 = (c t).1 + 1 ∧ (c' t).2 = (c t).2) ∨
   (a = .Q ∧ (c t).1 = (c .Q).1 - 2 ∧ (c t).2 = (c .Q).2 ∧
      (c' t).1 = (c t).1 + 1 ∧ (c' t).2 = (c t).2) ∨
   (a = .U ∧ (c t).1 = (c .U).1 ∧ (c t).2 = (c .U).2 + 2 ∧
      (c' t).1 = (c t).1 ∧ (c' t).2 = (c t).2 - 1) ∨
   (a = .D ∧ (c t).1 = (c .D).1 ∧ (c t).2 = (c .D).2 - 2 ∧
      (c' t).1 = (c t).1 ∧ (c' t).2 = (c t).2 + 1))

theorem step_Mv {c c' : Config} {s : Spec} (hd : isDrop s = false) (h : step c s = some c') :
    Mv c c' s.actor s.target := by
  obtain ⟨a, t, p⟩ := s
  simp only [step] at h
  cases a <;> cases p <;> simp [isDrop, sticky, isPiston, face] at hd h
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
    obtain ⟨-, ⟨he, hc⟩, rfl⟩ := h
    have hc := of_decide_eq_true hc
    rw [empty_iff] at he
    simp only [Prod.ext_iff, Prod.fst_add, Prod.snd_add] at hc
    refine ⟨fun k hk => by simp [upd, hk], fun k => by simpa [upd] using he k,
      Or.inr (Or.inr (Or.inl ⟨rfl, ?_⟩))⟩
    simp [upd]
    omega
  case D.true =>
    obtain ⟨-, ⟨he, hc⟩, rfl⟩ := h
    have hc := of_decide_eq_true hc
    rw [empty_iff] at he
    simp only [Prod.ext_iff, Prod.fst_add, Prod.snd_add] at hc
    refine ⟨fun k hk => by simp [upd, hk], fun k => by simpa [upd] using he k,
      Or.inr (Or.inr (Or.inr ⟨rfl, ?_⟩))⟩
    simp [upd]
    omega


theorem Mv.P {c c' : Config} {a t : Kind} (h : Mv c c' a t) (ha : a = .P) :
    (c t).1 = (c .P).1 + 1 ∧ (c t).2 = (c .P).2 ∧ (c' t).1 = (c t).1 + 1 ∧
      (c' t).2 = (c t).2 := by
  rcases h.2.2 with ⟨_, h⟩ | ⟨h, _⟩ | ⟨h, _⟩ | ⟨h, _⟩
  · exact h
  all_goals exact absurd (h.symm.trans ha) (by decide)

theorem Mv.Q {c c' : Config} {a t : Kind} (h : Mv c c' a t) (ha : a = .Q) :
    (c t).1 = (c .Q).1 - 2 ∧ (c t).2 = (c .Q).2 ∧ (c' t).1 = (c t).1 + 1 ∧
      (c' t).2 = (c t).2 := by
  rcases h.2.2 with ⟨h, _⟩ | ⟨_, h⟩ | ⟨h, _⟩ | ⟨h, _⟩
  · exact absurd (h.symm.trans ha) (by decide)
  · exact h
  all_goals exact absurd (h.symm.trans ha) (by decide)

theorem run_path : ∀ (l : List Spec) (c ce : Config), run c l = some ce →
    (∀ s ∈ l, isDrop s = false) →
    ∃ (n : ℕ) (path : ℕ → Config), path 0 = c ∧ path n = ce ∧
      ∀ i < n, ∃ a t, Mv (path i) (path (i+1)) a t := by
  intro l
  induction l with
  | nil =>
    intro c ce h _
    simp only [run, Option.some.injEq] at h
    exact ⟨0, fun _ => c, rfl, h, fun i hi => absurd hi (Nat.not_lt_zero _)⟩
  | cons s l ih =>
    intro c ce h hl
    simp only [run] at h
    cases hs : step c s with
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
        show ∃ a t, Mv c (path 0) a t
        rw [h0]
        exact ⟨_, _, step_Mv (hl s (by simp)) hs⟩
      | succ i => exact hmv i (by omega)

/-! ### Chains -/

theorem chain_imp (p : ℕ → Prop) (n : ℕ) (h : ∀ i < n, p i → p (i+1)) :
    ∀ i j, i ≤ j → j ≤ n → p i → p j := by
  intro i j hij hj
  induction j, hij using Nat.le_induction with
  | base => exact id
  | succ j hij ih => exact fun hp => h j (by omega) (ih (by omega) hp)

theorem chain_le (f : ℕ → ℤ) (n : ℕ) (h : ∀ i < n, f i ≤ f (i+1)) :
    ∀ i j, i ≤ j → j ≤ n → f i ≤ f j := by
  intro i j hij hj
  induction j, hij using Nat.le_induction with
  | base => exact le_rfl
  | succ j hij ih => exact (ih (by omega)).trans (h j (by omega))

theorem chain_const (f : ℕ → ℤ) (n : ℕ) (h : ∀ i < n, f i ≤ f (i+1)) (h0 : f n = f 0) :
    ∀ i ≤ n, f i = f 0 := by
  intro i hi
  have h1 := chain_le f n h 0 i (Nat.zero_le _) hi
  have h2 := chain_le f n h i n hi le_rfl
  omega

theorem chain_iff (p : ℕ → Prop) (n : ℕ) (h : ∀ i < n, p i ↔ p (i+1)) :
    ∀ i ≤ n, p i ↔ p 0 := by
  intro i
  induction i with
  | zero => intro _; exact Iff.rfl
  | succ i ih => intro hi; exact ((h i (by omega)).symm).trans (ih (by omega))

/-- A strict run as a sequence of configurations ending one cell further in `X`. -/
structure Run (n : ℕ) (path : ℕ → Config) : Prop where
  mv : ∀ i < n, ∃ a t, Mv (path i) (path (i+1)) a t
  fin : ∀ k, (path n k).1 = (path 0 k).1 + 1 ∧ (path n k).2 = (path 0 k).2

/-! ### Step 2: `U` and `D` keep their rows -/

theorem Run.yU_const {n : ℕ} {path : ℕ → Config} (R : Run n path) :
    ∀ i ≤ n, (path i .U).2 = (path 0 .U).2 := by
  apply chain_const (fun i => (path i .U).2) n
  · intro i hi
    obtain ⟨a, t, hk, he, hM⟩ := R.mv i hi
    by_cases ht : t = .U
    · subst ht
      rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ |
        ⟨rfl, h1, h2, h3, h4⟩ <;> omega
    · rw [hk .U (fun h => ht h.symm)]
  · exact (R.fin .U).2

theorem Run.yD_const {n : ℕ} {path : ℕ → Config} (R : Run n path) :
    ∀ i ≤ n, (path i .D).2 = (path 0 .D).2 := by
  have := chain_const (fun i => -(path i .D).2) n ?_ (by have := (R.fin .D).2; omega)
  · intro i hi
    have := this i hi
    omega
  · intro i hi
    obtain ⟨a, t, hk, he, hM⟩ := R.mv i hi
    by_cases ht : t = .D
    · subst ht
      rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ |
        ⟨rfl, h1, h2, h3, h4⟩ <;> omega
    · rw [hk .D (fun h => ht h.symm)]


/-! ### Every block is moved in `X` -/

theorem Run.moves_exist {n : ℕ} {path : ℕ → Config} (R : Run n path) (k : Kind) :
    ∃ i < n, ∃ a, Mv (path i) (path (i+1)) a k ∧ (a = .P ∨ a = .Q) := by
  by_contra hcon
  have hcon' : ∀ i < n, ∀ a, Mv (path i) (path (i+1)) a k → a ≠ .P ∧ a ≠ .Q := by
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
        rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ |
          ⟨rfl, h1, h2, h3, h4⟩
        · exact absurd rfl this.1
        · exact absurd rfl this.2
        · omega
        · omega
      · rw [hmv k (fun h => ht h.symm)]
  have h1 := key n le_rfl
  have h2 := (R.fin k).1
  omega

/-! ### Step 3: rows keep their members -/

def sg (L yD : ℤ) : ℤ := if yD = L + 1 then 1 else if yD = L + 2 then -1 else 0

def lw (L σ v : ℤ) : ℤ := if v = L then σ else 0

def msum (w : ℤ → ℤ) (c : Config) : ℤ :=
  w (c .P).2 + w (c .Q).2 + w (c .U).2 + w (c .D).2 + w (c .O).2

theorem msum_move (w : ℤ → ℤ) {c c' : Config} {t : Kind} (hk : ∀ k, k ≠ t → c' k = c k) :
    msum w c' + w (c t).2 = msum w c + w (c' t).2 := by
  unfold msum
  cases t <;> simp [hk] <;> ring

theorem lw_D (L yD : ℤ) : 0 ≤ lw L (sg L yD) (yD - 1) - lw L (sg L yD) (yD - 2) := by
  unfold lw sg
  split_ifs <;> omega

theorem lw_ne (L σ v : ℤ) (h : v ≠ L) : lw L σ v = 0 := by simp [lw, h]

theorem D_nontouch (L yD : ℤ) (h : lw L (sg L yD) (yD - 1) = lw L (sg L yD) (yD - 2)) :
    yD - 1 ≠ L ∧ yD - 2 ≠ L := by
  unfold lw sg at h
  split_ifs at h <;> omega

theorem Run.lane_step {n : ℕ} {path : ℕ → Config} (R : Run n path) (L yD : ℤ)
    (hU : ∀ i ≤ n, (path i .U).2 = L) (hD : ∀ i ≤ n, (path i .D).2 = yD) :
    ∀ i < n, ∀ k, ((path i k).2 = L ↔ (path (i+1) k).2 = L) := by
  have hmono : ∀ i < n, msum (lw L (sg L yD)) (path i) ≤ msum (lw L (sg L yD)) (path (i+1)) := by
    intro i hi
    obtain ⟨a, t, hk, he, hM⟩ := R.mv i hi
    have key := msum_move (lw L (sg L yD)) hk
    have u0 := hU i hi.le
    have d0 := hD i hi.le
    rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ |
      ⟨rfl, h1, h2, h3, h4⟩
    · rw [h4] at key; omega
    · rw [h4] at key; omega
    · have e1 : lw L (sg L yD) (path (i+1) t).2 = 0 := lw_ne _ _ _ (by omega)
      have e2 : lw L (sg L yD) (path i t).2 = 0 := lw_ne _ _ _ (by omega)
      omega
    · rw [show (path i t).2 = yD - 2 by omega, show (path (i+1) t).2 = yD - 1 by omega] at key
      have := lw_D L yD
      omega
  have hconst := chain_const (fun i => msum (lw L (sg L yD)) (path i)) n hmono (by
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
    rcases hM with ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ | ⟨rfl, h1, h2, h3, h4⟩ |
      ⟨rfl, h1, h2, h3, h4⟩
    · rw [h4]
    · rw [h4]
    · omega
    · rw [show (path i t).2 = yD - 2 by omega, show (path (i+1) t).2 = yD - 1 by omega] at key
      have := D_nontouch L yD (by omega)
      omega
  · rw [hk k hkt]

theorem Run.lane_const {n : ℕ} {path : ℕ → Config} (R : Run n path) (L yD : ℤ)
    (hU : ∀ i ≤ n, (path i .U).2 = L) (hD : ∀ i ≤ n, (path i .D).2 = yD)
    (k : Kind) (j : ℕ) (hj : j ≤ n) (h : (path j k).2 = L) : ∀ i ≤ n, (path i k).2 = L := by
  have := chain_iff (fun i => (path i k).2 = L) n (fun i hi => R.lane_step L yD hU hD i hi k)
  intro i hi
  exact (this i hi).2 ((this j hj).1 h)

/-! ### Step 4: `P`, `Q`, `U` share a row -/

theorem Run.lanes {n : ℕ} {path : ℕ → Config} (R : Run n path) :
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

/-! ### Step 5: the order inside the row is fixed -/

theorem Mv.order {c c' : Config} {a t : Kind} (h : Mv c c' a t) (x y : Kind) (L : ℤ)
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
    rcases h.2.2 with ⟨ha, p1, p2, p3, p4⟩ | ⟨ha, p1, p2, p3, p4⟩ | ⟨ha, p1, p2, p3, p4⟩ |
      ⟨ha, p1, p2, p3, p4⟩ <;> omega
  · by_cases hty : t = y
    · rw [hty] at h
      have hne : x ≠ y := by
        rintro rfl
        omega
      have e : c' x = c x := h.1 x hne
      rw [e]
      rcases h.2.2 with ⟨ha, p1, p2, p3, p4⟩ | ⟨ha, p1, p2, p3, p4⟩ | ⟨ha, p1, p2, p3, p4⟩ |
        ⟨ha, p1, p2, p3, p4⟩ <;> omega
    · rw [h.1 x (fun e => htx e.symm), h.1 y (fun e => hty e.symm)]
      exact hlt

theorem Run.order_const {n : ℕ} {path : ℕ → Config} (R : Run n path) (L : ℤ) (x y : Kind)
    (hx : ∀ i ≤ n, (path i x).2 = L) (hy : ∀ i ≤ n, (path i y).2 = L) :
    ∀ i ≤ n, ((path i x).1 < (path i y).1 ↔ (path 0 x).1 < (path 0 y).1) := by
  have hstep : ∀ i < n, (path i x).1 < (path i y).1 → (path (i+1) x).1 < (path (i+1) y).1 := by
    intro i hi hlt
    obtain ⟨a, t, hM⟩ := R.mv i hi
    exact Mv.order hM x y L (hx i hi.le) (hy i hi.le) (hx (i+1) hi) (hy (i+1) hi) hlt
  intro i hi
  constructor
  · intro h
    have h1 := chain_imp (fun i => (path i x).1 < (path i y).1) n hstep i n hi le_rfl h
    have f1 := (R.fin x).1
    have f2 := (R.fin y).1
    omega
  · intro h
    exact chain_imp (fun i => (path i x).1 < (path i y).1) n hstep 0 i (Nat.zero_le _) hi h

/-! ### Step 6: the contradiction -/

theorem path_no_advance {n : ℕ} {path : ℕ → Config} (R : Run n path) : False := by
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

/-- In the strict game (no drops: sticky pistons only pull, `P` only pushes) the five blocks never
return to their shape shifted by one cell in `+X`. -/
theorem strict_no_advance (c : Config) (l : List Spec) (hl : ∀ s ∈ l, isDrop s = false) :
    run c l ≠ some (shift c 1 0) := by
  intro h
  obtain ⟨n, path, h0, hn, hmv⟩ := run_path l c _ h hl
  refine path_no_advance (n := n) (path := path) ⟨hmv, fun k => ?_⟩
  rw [hn, h0]
  constructor <;> simp [shift]

end FF.MoveGame
