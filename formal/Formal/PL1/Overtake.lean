/-
**A push never lets an emitter overtake** (`THEORY.md` 1.22 in
`flyers/WIP/experiments/pl1_constructor_20261202`).

Setting of `LeapFrog.lean`: power emitters are observers, rods and redstone blocks (`isEmK`). A
powered `+X` piston `p` pushes the block in its first cell `p + X`. By `powered_src` it is powered
from a side `e ≠ +X`, so `e.dx ≤ 0`:

* direct power: the emitter `r` sits at `p + e`, so `r.x ≤ p.x = (p + X).x - 1`;
* hard power: `p + e` holds a solid (`isSolid`: nonmoving stone, glazed terracotta, slime or honey)
  and `r = (p + e) + f`, so `r.x ≤ p.x + 1 = (p + X).x`, with `r ≠ p + X` (`Pos.add2_ne_add`).

So the emitter that powers a pusher is never ahead of the cell the pusher pushes, and is strictly
behind it unless the power goes through a solid next to `p`. In particular a pushed emitter never
passes the emitter that powers its pusher: it starts at or ahead of it and moves `+X`.

* `powered_src_solid`: `powered_src`, recording that hard power goes through a solid at `p + e`.
* `push_src_behind`: a powered `+X` piston `p` has a powering emitter `r ≠ p + X` with
  `r.x ≤ (p + X).x`, and `r.x + 1 ≤ (p + X).x` when no side neighbour of `p` is a solid.
* `follower_le_pushed`, `follower_not_pushed`: with all emitters in two cells `{r1, r2}`, if a
  powered `+X` piston pushes `r1` (`r1 = p + X`) then `r2.x ≤ r1.x`, and `r2.x < r1.x` without
  solids next to `p`: the pushed emitter is the leading one.
* `tick_leapfrog_leader`: in `tick_leapfrog` with no solids and all emitters in two cells, the
  leaping piston pushes the strictly leading emitter.
-/
import Formal.PL1.LeapFrog

namespace FF

open Std

/-- **`powered_src` with the solid.** A powered piston facing `d` has, for some side `e ≠ d`, an
emitter at `p + e` (direct power), or a solid at `p + e` and an emitter at `(p + e) + f` behind it
(hard power). -/
theorem powered_src_solid {s : St} {p : Pos} (hp : pistonPowered s p = true) :
    ∃ (d : Dir) (st an : Bool) (k : Fin 4) (e : Dir) (r : Pos) (nb : Block),
      s.get p = some (.piston d st an k false) ∧ e ≠ d ∧ s.get r = some nb ∧
      isEmK nb.kind = true ∧
      (r = p.add e ∨ (∃ tb, s.get (p.add e) = some tb ∧ isSolid tb = true) ∧
        ∃ f, r = (p.add e).add f) := by
  unfold pistonPowered at hp
  split at hp
  · rename_i d st an k hg
    rw [List.any_eq_true] at hp
    obtain ⟨e, -, he⟩ := hp
    have hed : e ≠ d := by
      intro h; subst h; simp at he
    simp only [Bool.and_eq_true, bne_iff_ne, ne_eq, Bool.or_eq_true] at he
    rcases he.2 with hh | hd
    · -- hard power: a solid at `p + e`, an emitter behind it
      unfold hardPowered at hh
      split at hh
      · rename_i tb htb
        rw [Bool.and_eq_true, List.any_eq_true] at hh
        obtain ⟨hsol, f, -, hf⟩ := hh
        split at hf
        · rename_i e' m hr
          exact ⟨d, st, an, k, e, _, _, hg, hed, hr, rfl,
            Or.inr ⟨⟨tb, htb, hsol⟩, f.opp, rfl⟩⟩
        · rename_i e' hr
          exact ⟨d, st, an, k, e, _, _, hg, hed, hr, rfl,
            Or.inr ⟨⟨tb, htb, hsol⟩, f.opp, rfl⟩⟩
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

/-- **The pusher's emitter is behind the pushed cell (`THEORY.md` 1.22).** A powered nonmoving
`+X` piston `p` is powered by an emitter `r` other than the cell `p + X` it pushes, with
`r.x ≤ (p + X).x`; if no side neighbour `p + e` (`e ≠ +X`) is a solid, then `r` is strictly
behind: `r.x + 1 ≤ (p + X).x`. -/
theorem push_src_behind {s : St} {p : Pos} {st an : Bool} {k : Fin 4}
    (hg : s.get p = some (.piston .px st an k false)) (hp : pistonPowered s p = true) :
    ∃ (r : Pos) (nb : Block), s.get r = some nb ∧ isEmK nb.kind = true ∧ r ≠ p.add .px ∧
      r.x ≤ (p.add .px).x ∧
      ((∀ e b, e ≠ .px → s.get (p.add e) = some b → isSolid b = false) →
        r.x + 1 ≤ (p.add .px).x) := by
  obtain ⟨d, st', an', k', e, r, nb, hg', hed, hnb, hk, hr⟩ := powered_src_solid hp
  rw [hg] at hg'; cases hg'
  have hedx : e.dx ≤ 0 := by cases e <;> simp_all [Dir.dx]
  have hpx : (p.add .px).x = p.x + 1 := by rw [Pos.add_x]; rfl
  refine ⟨r, nb, hnb, hk, ?_, ?_, ?_⟩
  · rcases hr with rfl | ⟨-, f, rfl⟩
    · exact fun h => hed (Pos.add_dir_inj h)
    · exact Pos.add2_ne_add p e f .px
  · rcases hr with rfl | ⟨-, f, rfl⟩
    · rw [hpx, Pos.add_x]; omega
    · have : f.dx ≤ 1 := by cases f <;> simp [Dir.dx]
      rw [hpx, Pos.add_x, Pos.add_x]; omega
  · intro hns
    rcases hr with rfl | ⟨⟨tb, htb, hsol⟩, -⟩
    · rw [hpx, Pos.add_x]; omega
    · rw [hns e tb hed htb] at hsol; cases hsol

/-- **Two emitters: the pushed one is not behind.** If every emitter of `s` lies in `{r1, r2}` and
a powered nonmoving `+X` piston `p` pushes the cell `r1 = p + X`, then the other emitter cell is
the one powering `p`, and `r2.x ≤ r1.x`. -/
theorem follower_le_pushed {s : St} {p r1 r2 : Pos} {st an : Bool} {k : Fin 4}
    (hem : ∀ q b, s.get q = some b → isEmK b.kind = true → q = r1 ∨ q = r2)
    (hg : s.get p = some (.piston .px st an k false)) (hp : pistonPowered s p = true)
    (h1 : r1 = p.add .px) :
    (∃ nb, s.get r2 = some nb ∧ isEmK nb.kind = true) ∧ r2.x ≤ r1.x := by
  obtain ⟨r, nb, hnb, hk, hne, hle, -⟩ := push_src_behind hg hp
  subst h1
  rcases hem r nb hnb hk with rfl | rfl
  · exact absurd rfl hne
  · exact ⟨⟨nb, hnb, hk⟩, hle⟩

/-- **Two emitters: the pushed one leads (`THEORY.md` 1.22).** If every emitter of `s` lies in
`{r1, r2}`, no side neighbour of the powered nonmoving `+X` piston `p` is a solid, and `p` pushes
the cell `r1 = p + X`, then `r2` is an emitter (the one powering `p`) strictly behind:
`r2.x < r1.x`. A push never moves an emitter past the other one. -/
theorem follower_not_pushed {s : St} {p r1 r2 : Pos} {st an : Bool} {k : Fin 4}
    (hem : ∀ q b, s.get q = some b → isEmK b.kind = true → q = r1 ∨ q = r2)
    (hns : ∀ q b, s.get q = some b → isSolid b = false)
    (hg : s.get p = some (.piston .px st an k false)) (hp : pistonPowered s p = true)
    (h1 : r1 = p.add .px) :
    (∃ nb, s.get r2 = some nb ∧ isEmK nb.kind = true) ∧ r2.x < r1.x := by
  obtain ⟨r, nb, hnb, hk, hne, -, hlt⟩ := push_src_behind hg hp
  have hlt := hlt (fun e b _ hb => hns _ b hb)
  subst h1
  rcases hem r nb hnb hk with rfl | rfl
  · exact absurd rfl hne
  · exact ⟨⟨nb, hnb, hk⟩, by omega⟩

/-- **The leapfrog rule with two emitters and no solids (`THEORY.md` 1.21, 1.22).** Under the
hypotheses of `tick_leapfrog`, if moreover `s` has no solid and all its emitters lie in two cells
`{r1, r2}`, then a tick breaking `LBnd B` has, before it, a leaping piston `p` whose pushed cell
`p + X` holds the strictly leading emitter: every other emitter `q` has `q.x < (p + X).x`, and the
other emitter (which powers `p`) is at X `≤ B`. -/
theorem tick_leapfrog_leader {c : Config} {o : TickOracle} {s s' : St} {B : Int} {r1 r2 : Pos}
    (hPL : c.pushLimit = 1) (hW : Wf s) (hL : ListsOK c s) (hna : NoAngry (tickStart s))
    (hBs : LBnd B s) (h : tick c o s = .ok s') (hbreak : ¬ LBnd B s')
    (hem : ∀ q b, s.get q = some b → isEmK b.kind = true → q = r1 ∨ q = r2)
    (hns : ∀ q b, s.get q = some b → isSolid b = false) :
    ∃ p, Leap B s p ∧ ∃ (r : Pos) (nb : Block), s.get r = some nb ∧ isEmK nb.kind = true ∧
      r ≠ p.add .px ∧ r.x ≤ B ∧
      ∀ q b, s.get q = some b → isEmK b.kind = true → q ≠ p.add .px → q.x < (p.add .px).x := by
  obtain ⟨p, hlp, -⟩ := tick_leapfrog hPL hW hL hna hBs h hbreak
  obtain ⟨hp, ⟨st, an, k, hg⟩, ⟨b0, hb0, hk0⟩, -⟩ := id hlp
  obtain ⟨r, nb, hnb, hk, hne, -, hlt⟩ := push_src_behind hg hp
  have hlt := hlt (fun e b _ hb => hns _ b hb)
  refine ⟨p, hlp, r, nb, hnb, hk, hne, hBs.src _ _ hnb hk, fun q b hq hkq hqne => ?_⟩
  -- `q`, `r` and `p + X` are emitter cells in `{r1, r2}`, and `p + X` differs from `q` and `r`
  have hqr : q = r := by
    rcases hem q b hq hkq with hq' | hq' <;> rcases hem r nb hnb hk with hr' | hr' <;>
      rcases hem _ b0 hb0 hk0 with h0 | h0 <;>
      first
        | exact hq'.trans hr'.symm
        | exact absurd (hq'.trans h0.symm) hqne
        | exact absurd (hr'.trans h0.symm) hne
  subst hqr
  omega

end FF
