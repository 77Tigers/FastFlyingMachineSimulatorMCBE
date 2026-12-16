//! Reads a flyer that exists as a state, so that the builder can go on from there.
use super::*;

impl Builder<'_> {
    /// The layout as a state of this plan, whose segments are the same, and the pistons that do not fit it: those still have to be placed. None if
    /// the plan needs other materials.
    pub(super) fn read(&mut self, layout: &Layout) -> Option<(State, Vec<Job>)> {
        let plan = self.plan;
        let low = |of: &dyn Fn(&Cell) -> i32| layout.cells.iter().map(of).min().unwrap_or(0);
        let (y, z, x) = (low(&|c| c.lane.0) - 3, low(&|c| c.lane.1) - 3, low(&|c| c.x) - REACH - 3);
        let place = |to: Lane, at: i32| (number((to.0 - y, to.1 - z)), at - x);
        // A segment without blocks may have any material that goes with the others.
        let bare = |s: usize| layout.cells.iter().all(|c| c.segment != s);
        let mut slime = 0;
        for knot in 0..self.n {
            let of = |s: usize| plan.knots[s].0 == knot;
            let first = (0..self.n).find(|&s| of(s) && !bare(s)).map_or_else(|| self.mixer.below(2) == 1, |s| layout.world.slime[s] ^ plan.knots[s].1);
            (0..self.n).filter(|&s| of(s)).for_each(|s| slime |= ((if bare(s) { first ^ plan.knots[s].1 } else { layout.world.slime[s] }) as u64) << s);
        }
        let mut state = State { choice: vec![vec![]; plan.groups.len()], slime, glue: vec![vec![]; self.n], sources: vec![], pistons: vec![], orbits: 0, symmetry: None, middle: (0, 0) };
        for c in &layout.cells {
            if c.kind == Kind::Glue {
                state.glue[c.segment].push(place(c.lane, c.x));
            }
        }
        for c in &layout.cells {
            let at = place(c.lane, c.x);
            let through = if let Kind::Observer(d) = c.kind { Some(beyond(at, d)).filter(|g| state.glue[c.segment].contains(g)) } else { None };
            if matches!(c.kind, Kind::Redstone | Kind::Observer(_)) {
                state.sources.push(Some(Source { segment: c.segment, kind: c.kind, at, through }));
            }
        }
        let mut taken = vec![false; layout.pistons.len()];
        for (g, group) in plan.groups.iter().enumerate() {
            for (&share, spots) in &group.sets {
                let found: Vec<(usize, Placed)> = (0..taken.len()).filter(|&q| !taken[q])
                    .filter_map(|q| Some((q, self.same(&state, layout, q, spots, &place)?))).collect();
                // Whole columns only.
                let column = |p: &Placed| plan.world.pistons[p.spot].column;
                let Some(first) = found.first().map(|f| column(&f.1)) else { continue };
                let count = share.1.count_ones() as usize;
                let found: Vec<_> = found.into_iter().filter(|f| column(&f.1) == first).take(count).collect();
                let with = [&state.choice[g][..], &[share]].concat();
                if found.len() < count || Self::left(group, &with).is_none() {
                    continue;
                }
                state.choice[g] = with;
                for (i, (q, placed)) in found.into_iter().enumerate() {
                    taken[q] = true;
                    state.pistons.push(Placed { job: (g, share, i), orbit: state.orbits, ..placed });
                    state.orbits += 1;
                }
            }
        }
        let mut todo = vec![];
        for g in 0..plan.groups.len() {
            let new = self.share(&mut state, g).or_else(|| {
                state.choice[g].clear();
                state.pistons.retain(|p| p.job.0 != g);
                self.share(&mut state, g)
            })?;
            todo.extend(new);
        }
        self.centre(&mut state);
        self.remove(&mut state, |_| false);
        Some((state, todo))
    }

    /// Piston q of the layout, if it is one of these spots.
    fn same(&self, state: &State, layout: &Layout, q: usize, spots: &[usize], place: &dyn Fn(Lane, i32) -> At) -> Option<Placed> {
        let (plan, real) = (self.plan, &layout.world.pistons[q]);
        let lives = |p: &super::super::physics::Piston| {
            let mut all: Vec<_> = p.roles.iter().map(|r| (r.fire, r.track.moves)).collect();
            all.sort();
            all
        };
        let hit = place(layout.pistons[q].0, layout.pistons[q].1 + layout.world.contact(real, &real.roles[0]));
        spots.iter().find_map(|&spot| {
            let (want, piston) = (&plan.spots[spot], &plan.world.pistons[spot]);
            if (piston.victim, piston.sticky) != (real.victim, real.sticky) || lives(piston) != lives(real) {
                return None;
            }
            let at = (hit.0, hit.1 - want.contact);
            let mut placed = Placed { job: (0, (0, 0), 0), orbit: 0, spot, at, needs: Few([(0, (0, 0)); 4], 0), source: 0, plate: Few([0; 3], 0) };
            for k in 0..want.plate {
                placed.plate.push(state.sources.iter().flatten().position(|o| o.kind == Kind::Redstone && o.at == (hit.0, hit.1 + k))?);
            }
            let there = |n: &Near| places(at, n).into_iter().find(|p| state.glue[n.segment].contains(p)).map(|p| (n.segment, p));
            placed.needs.push(there(&Near { segment: real.victim, side: false, dx: want.contact + want.plate })?);
            let cover: Vec<_> = want.covers.iter().find_map(|set| set.iter().map(there).collect())?;
            cover.into_iter().for_each(|n| placed.needs.push(n));
            placed.source = state.sources.iter().flatten().position(|o| Self::source_atoms(o).into_iter().any(|a| want.fed(at, a)))?;
            Some(placed)
        })
    }
}
