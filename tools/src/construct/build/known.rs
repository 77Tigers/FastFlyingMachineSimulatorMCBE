//! Reads a flyer that exists as a state, so that the builder can go on from there.
use super::*;

impl Builder<'_> {
    /// The layout as a state of this plan, and the pistons that do not fit it: those still have to be placed.
    pub(super) fn read(&mut self, layout: &Layout) -> (State, Vec<Job>) {
        let plan = self.plan;
        let low = |of: &dyn Fn(&Cell) -> i32| layout.cells.iter().map(of).min().unwrap_or(0);
        let (y, z, x) = (low(&|c| c.lane.0) - 3, low(&|c| c.lane.1) - 3, low(&|c| c.x) - REACH - 3);
        let place = |to: Lane, at: i32| (number((to.0 - y, to.1 - z)), at - x);
        let slime = layout.world.slime.iter().enumerate().fold(0, |set, (s, &is)| set | (is as u64) << s);
        let mut state = State { choice: vec![0; plan.groups.len()], slime, glue: vec![vec![]; self.n], sources: vec![], pistons: vec![] };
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
        let mut todo = vec![];
        for (g, group) in plan.groups.iter().enumerate() {
            // The way to share out the moves that fits most of the pistons.
            let tries = (0..group.options.len()).map(|o| {
                let mut taken = vec![false; layout.pistons.len()];
                let found: Vec<Option<Placed>> = (0..group.options[o].len()).map(|i| (0..taken.len()).find_map(|q| {
                    let placed = (!taken[q]).then(|| self.same(&state, layout, q, (g, i), &group.options[o][i], &place)).flatten()?;
                    taken[q] = true;
                    Some(placed)
                })).collect();
                (o, found)
            });
            let (choice, found) = tries.max_by_key(|t| t.1.iter().flatten().count()).unwrap();
            state.choice[g] = choice;
            todo.extend((0..found.len()).filter(|&i| found[i].is_none()).map(|i| (g, i)));
            state.pistons.extend(found.into_iter().flatten());
        }
        self.centre(&mut state);
        self.remove(&mut state, |_| false);
        (state, todo)
    }

    /// Piston q of the layout, if it is one of these spots.
    fn same(&self, state: &State, layout: &Layout, q: usize, job: Job, spots: &[usize], place: &dyn Fn(Lane, i32) -> At) -> Option<Placed> {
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
            let mut placed = Placed { job, spot, at, needs: Few([(0, (0, 0)); 4], 0), source: 0, plate: Few([0; 3], 0) };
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
