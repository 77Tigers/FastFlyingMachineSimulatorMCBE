//! Reads a flyer that exists as a state, so that the builder can go on from there.
use super::*;

/// How often to try to find out which segment is which. It stops when every piston has its arrow.
const TRIES: usize = 500;

/// The layout with the segments of the plan, if it has any in common. Its clock may have to start later: a flyer is written as it is when
/// the fewest blocks move.
pub(super) fn fit(plan: &Plan, layout: &Layout) -> Option<Layout> {
    if layout.world.c != plan.world.c {
        return None;
    }
    let same = |layout: &Layout| {
        let mut left: Vec<u64> = plan.world.segments.iter().map(|s| s.moves).collect();
        layout.world.segments.iter().filter(|s| left.iter().position(|&w| w == s.moves).map(|i| left.swap_remove(i)).is_some()).count()
    };
    let turned: Vec<(usize, Layout)> = (0..plan.world.c).map(|t| layout.later(t)).map(|layout| (same(&layout), layout)).collect();
    let most = turned.iter().map(|t| t.0).max().filter(|&most| most > 0)?;
    let fits = turned.into_iter().filter(|t| t.0 == most).map(|(_, layout)| (names(plan, &layout), layout));
    let ((_, names), layout) = fits.reduce(|best, next| if next.0.0 > best.0.0 { next } else { best })?;
    Some(layout.onto(&plan.world.segments, &names))
}

/// Which segment of the plan each segment of a layout becomes: one that moves the same, chosen so that as many pistons as possible
/// still go between segments that have such an arrow, and then so that the heavy ones count as little as possible. Also how many pistons those are.
fn names(plan: &Plan, layout: &Layout) -> (usize, Vec<Option<usize>>) {
    let (old, new) = (&layout.world, &plan.world);
    let arrows: HashSet<(usize, usize, bool)> = plan.spots.iter().zip(&new.pistons).map(|(spot, q)| (spot.source, q.victim, q.sticky)).collect();
    // Per segment that is pushed or pulled: the segments that do so.
    let mut into = vec![[0u64; 2]; new.segments.len()];
    arrows.iter().for_each(|&(from, to, sticky)| into[to][sticky as usize] |= 1 << from);
    let carry: Vec<u64> = old.pistons.iter().map(|q| q.roles.iter().flat_map(|r| &r.carry).fold(0, |all, set| all | set)).collect();
    let loads = layout.loads();
    let heavy = |names: &[Option<usize>]| names.iter().zip(&loads).map(|(to, load)| to.map_or(0, |to| plan.extra[to] * load)).sum::<usize>();
    let good = |names: &[Option<usize>]| (old.pistons.iter().zip(&carry).filter(|(q, &carry)| names[q.victim].is_some_and(|to| {
        let mut left = carry;
        while left != 0 && names[left.trailing_zeros() as usize].is_none_or(|from| into[to][q.sticky as usize] >> from & 1 == 0) {
            left &= left - 1;
        }
        left != 0
    })).count(), usize::MAX - heavy(names));
    let mut mixer = Mixer(0);
    let mut best: Option<((usize, usize), Vec<Option<usize>>)> = None;
    for _ in 0..TRIES {
        if best.as_ref().is_some_and(|b| b.0.0 == old.pistons.len()) {
            break;
        }
        let mut order: Vec<usize> = (0..old.segments.len()).collect();
        mixer.shuffle(&mut order);
        let mut names = vec![None; order.len()];
        for (to, word) in new.segments.iter().enumerate() {
            if let Some(&from) = order.iter().find(|&&s| names[s].is_none() && old.segments[s].moves == word.moves) {
                names[from] = Some(to);
            }
        }
        // Swap two that move the same for as long as that helps.
        let mut count = good(&names);
        loop {
            let before = count;
            for (a, b) in (0..names.len()).flat_map(|a| (0..a).map(move |b| (a, b))).filter(|&(a, b)| old.segments[a].moves == old.segments[b].moves) {
                names.swap(a, b);
                let new = good(&names);
                if new > count { count = new } else { names.swap(a, b) }
            }
            if count == before {
                break;
            }
        }
        if best.as_ref().is_none_or(|b| count > b.0) {
            best = Some((count, names));
        }
    }
    best.map(|((count, _), names)| (count, names)).unwrap_or_default()
}

impl Builder<'_> {
    /// The layout as a state of this plan, whose segments are the same, and the pistons that do not fit it: those still have to be placed. None if
    /// the plan needs other materials.
    pub(super) fn read(&mut self, layout: &Layout) -> Option<(State, Vec<Job>)> {
        self.read_part(layout, 0)
    }

    /// The same, but the glue of the segments `loose` (as bits) is only a hint: what is in the way of others goes, and their power too.
    pub(super) fn read_part(&mut self, layout: &Layout, loose: u64) -> Option<(State, Vec<Job>)> {
        let plan = self.plan;
        // It gets to the middle of the board, if it is not too large for that.
        let middle = |of: &dyn Fn(&Cell) -> i32, size: usize| {
            let (low, high) = layout.cells.iter().map(of).fold((i32::MAX, i32::MIN), |r, v| (r.0.min(v), r.1.max(v)));
            (high - low < size as i32 - 2).then_some((low + high + 1).div_euclid(2) - size as i32 / 2)
        };
        let (y, z, x) = (middle(&|c| c.lane.0, SIZE)?, middle(&|c| c.lane.1, SIZE)?, middle(&|c| c.x, LONG)?);
        let place = |to: Lane, at: i32| (number((to.0 - y, to.1 - z)), at - x);
        // A segment without blocks may have any material that goes with the others.
        let bare = |s: usize| layout.cells.iter().all(|c| c.segment != s);
        let mut slime = 0;
        for knot in 0..self.n {
            let of = |s: usize| plan.knots[s].0 == knot;
            let first = (0..self.n).find(|&s| of(s) && !bare(s)).map_or_else(|| self.mixer.below(2) == 1, |s| layout.world.slime[s] ^ plan.knots[s].1);
            (0..self.n).filter(|&s| of(s)).for_each(|s| slime |= ((if bare(s) { first ^ plan.knots[s].1 } else { layout.world.slime[s] }) as u64) << s);
        }
        let mut loose = loose;
        if plan.without.glue().is_some() {
            // Those that get the other glue may stick to their neighbours now.
            let old = slime;
            slime = self.materials(&None);
            loose |= old ^ slime;
        }
        let fixed = |c: &&Cell| loose >> c.segment & 1 == 0;
        let mut state = State { choice: vec![vec![]; plan.groups.len()], slime, glue: vec![vec![]; self.n], sources: vec![], pistons: vec![], orbits: 0, symmetry: None, middle: (0, 0) };
        for c in layout.cells.iter().filter(fixed) {
            if c.kind == Kind::Glue {
                state.glue[c.segment].push(place(c.lane, c.x));
            }
        }
        for c in layout.cells.iter().filter(fixed) {
            let at = place(c.lane, c.x);
            let through = if let Kind::Observer(d) | Kind::Rod(d) = c.kind { Some(beyond(at, d)).filter(|g| state.glue[c.segment].contains(g)) } else { None };
            if c.kind != Kind::Glue && !plan.without.bars(c.kind, true) {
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
        let mut atoms = self.atoms(&state);
        for c in layout.cells.iter().filter(|c| !fixed(c) && c.kind == Kind::Glue) {
            let _ = self.glue(&mut state, &mut atoms, c.segment, place(c.lane, c.x));
        }
        // Of those only one piece stays.
        for glue in state.glue.iter_mut().enumerate().filter(|(s, glue)| loose >> s & 1 == 1 && (1..=128).contains(&glue.len())).map(|g| g.1) {
            let next_to = neighbours(glue);
            let (mut left, mut most) = (u128::MAX >> (128 - glue.len()), 0u128);
            while left != 0 {
                let one = piece(&next_to, left);
                left &= !one;
                if one.count_ones() > most.count_ones() {
                    most = one;
                }
            }
            let mut i = 0;
            glue.retain(|_| { i += 1; most >> (i - 1) & 1 == 1 });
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
                placed.plate.push(state.sources.iter().flatten().position(|o| o.at == (hit.0, hit.1 + k))?);
            }
            let there = |n: &Near| places(at, n).into_iter().find(|p| state.glue[n.segment].contains(p)).map(|p| (n.segment, p));
            placed.needs.push(there(&Near { segment: real.victim, side: false, dx: want.contact + want.plate })?);
            let cover: Vec<_> = want.covers.iter().find_map(|set| set.iter().map(there).collect())?;
            cover.into_iter().for_each(|n| placed.needs.push(n));
            placed.source = state.sources.iter().flatten().position(|o| Self::source_atoms(o).any(|a| want.fed(at, a)))?;
            Some(placed)
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::construct::{import, timing::Timing};

    #[test]
    fn a_flyer_is_read_whole_whenever_its_clock_starts() {
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl16/six_segments_3p33.flyer");
        let layout = import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap();
        let plan = Plan::new(&Timing::of(&layout).unwrap()).unwrap();
        let tables = Tables::new(&plan);
        for t in 0..layout.world.c {
            let turned = layout.later(t);
            assert_eq!(turned.problems(), Vec::<String>::new());
            let mut builder = Builder::new(&plan, &tables, &[1], 0);
            let (state, todo) = builder.read(&fit(&plan, &turned).unwrap()).unwrap();
            assert_eq!((todo.len(), state.pistons.len()), (0, layout.pistons.len()));
        }
    }

    #[test]
    fn a_flyer_keeps_its_symmetry() {
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl18/nk_lat_n4.flyer");
        let layout = import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap();
        let plan = Plan::new(&Timing::of(&layout).unwrap()).unwrap();
        let tables = Tables::new(&plan);
        let mut builder = Builder::new(&plan, &tables, &[1], 0);
        let (state, _) = builder.read(&fit(&plan, &layout).unwrap()).unwrap();
        let again = builder.again(&state).unwrap();
        assert_eq!((again.order(), again.pistons.len()), (4, state.pistons.len()));
        assert_eq!(builder.layout(&again).problems(), Vec::<String>::new());
    }
}
