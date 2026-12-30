//! Redstone blocks that go along with several segments in turn, as pistons do. One is a source that names no segment of its own (`Source::shared`), and to the
//! physics a piston that never fires. The glue that takes it along stays as long as the source, see `Builder::held`.
use super::{lane, number, places, points::apart, squeeze::MOST_GONE, At, Atom, Bits, Builder, Few, HashMap, Job, Kind, Near, Placed, Source, State, Weighed};

/// So many of the cheapest places for a piston with such a block are tried.
const PICK: usize = 8;
/// How far from where it was the piston may go: in the lanes, and along x. And how far from the glue that it pushes or pulls there may be some now.
const ASIDE: i32 = 2;
const ALONG: i32 = 3;
const NEW: i32 = 3;

/// Glue that can take such a block along: where it is, seen from the block, and at which ticks.
pub(super) type Carriers = Vec<(Near, Bits)>;

impl State {
    /// The blocks that always go along with one segment, besides the glue.
    pub(super) fn own(&self) -> impl Iterator<Item = &Source> + Clone {
        self.sources.iter().flatten().filter(|o| o.shared.is_none())
    }
    /// The others, as the pistons that they are to the physics.
    pub(super) fn shared(&self) -> impl Iterator<Item = Placed> + '_ {
        self.sources.iter().flatten().filter_map(|o| Some(Placed {
            job: (usize::MAX, 0, 0), orbit: 0, spot: o.shared?, at: o.at, needs: Few::default(), source: None, blocks: Few::default(), leans: Few::default(),
        }))
    }
}

impl Builder<'_> {
    pub(super) fn shared(&self, q: usize, at: At) -> Source {
        Source { segment: self.plan.spots[q].source, kind: Kind::Redstone, at, through: None, relay: None, shared: Some(q) }
    }

    /// The glue that takes a source along which goes with several segments in turn. Any other source needs none. None: there is not enough.
    pub(super) fn held(&self, state: &State, source: &Source) -> Option<Vec<(usize, At)>> {
        let Some(q) = source.shared else { return Some(vec![]) };
        self.hold(state, q, source.at, |_, _| None).map(|found| found.1)
    }

    /// The cheapest glue that takes the shared block q along whenever it moves, and how much of it is new. `new`: what a block of glue costs that is not there
    /// yet, if it may be.
    fn hold(&self, state: &State, q: usize, at: At, new: impl Fn(usize, At) -> Option<i32>) -> Option<(i32, Vec<(usize, At)>)> {
        let (mut left, mut cost, mut out) = (self.plan.world.pistons[q].roles[0].track.moves.clone(), 0, vec![]);
        while !left.is_empty() {
            let options = self.tables.holds(self.plan, q).iter().flat_map(|(n, ticks)| {
                let makes = ticks.clone().and(&left).count() as i32;
                places(at, n).filter(move |_| makes > 0).map(move |p| (n.segment, p, makes, ticks))
            });
            let priced = options.filter_map(|(s, p, makes, ticks)| Some((if state.glue[s].contains(&p) { 0 } else { new(s, p)? }, makes, s, p, ticks)));
            // The least per move that it makes, and of those the one that makes the most.
            let (more, _, s, p, ticks) = priced.min_by(|a, b| (a.0 * b.1).cmp(&(b.0 * a.1)).then(b.1.cmp(&a.1)))?;
            left = left.minus(ticks);
            cost += more;
            out.push((s, p));
        }
        Some((cost, out))
    }

    /// Takes some neighbouring pistons out, puts one of them back with power from a shared block, and then the others where they cost least: more of them can take
    /// their power from it.
    pub(super) fn repower(&mut self, state: &State, at: At, most: f64) -> Option<Weighed> {
        if self.loose || state.symmetry.is_some() || self.plan.shared().next().is_none() { return self.replace(state, at, most); }
        let gone = Self::some(self.near(state, at).into_iter(), 1 + self.mixer.below(MOST_GONE));
        let mut next = state.clone();
        let (_, lost) = self.remove(&mut next, |p| gone.iter().any(|g| g.0 == p.orbit));
        let mut jobs: Vec<Job> = gone.into_iter().map(|g| g.1).chain(lost).collect();
        self.steps += 1;
        let loads = self.felt(&self.weights(&next));
        let slope: Vec<f64> = (0..self.n).map(|s| self.price.extra(&loads, s, 1)).collect();
        let (first, places) = (0..jobs.len()).find_map(|i| Some((i, Some(self.shared_places(&next, jobs[i], at)).filter(|places| !places.is_empty())?)))?;
        let job = jobs.swap_remove(first);
        let mut best: Option<(f64, State)> = None;
        for (spot, at, source, glue) in places {
            let Some(new) = self.with_shared(&next, (job, spot, at), (source, &glue), &slope) else { continue };
            let energy = self.energy(&self.weights(&new));
            if best.as_ref().is_none_or(|best| energy < best.0) { best = Some((energy, new)); }
        }
        let mut out = self.insert_all(best?.1, jobs, f64::INFINITY)?.0;
        // Perhaps nothing wants it in the end.
        self.remove(&mut out, |_| false);
        let out = self.weigh(out);
        (self.energy(&out.1) <= most).then_some(out)
    }

    /// The places near `at` for a piston with a shared block that powers it where the least new glue is needed: the spot, its place, the block and what holds that.
    fn shared_places(&mut self, state: &State, job: Job, at: At) -> Vec<(usize, At, Source, Vec<(usize, At)>)> {
        let (plan, atoms, (y, z)) = (self.plan, self.atoms(state), lane(at.0));
        if plan.fixed[plan.groups[job.0].victim] { return vec![]; }
        let far = |s: usize, p: At| state.glue[s].iter().map(|&glue| apart(glue, p)).min();
        let new = |s: usize, p: At| far(s, p).filter(|_| self.allowed(state, &atoms, Atom::Glue(s), p));
        // What holds such a block in some place is asked for many times.
        let mut known: HashMap<(usize, At), Option<(i32, Vec<(usize, At)>)>> = HashMap::new();
        let mut found = vec![];
        for (_, spot) in self.spots(state, job, self.column(state, job)).filter(|one| !plan.spots[one.1].shared.is_empty()) {
            let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
            for (a, b, x) in (-ASIDE..=ASIDE).flat_map(|a| (-ASIDE..=ASIDE).flat_map(move |b| (-ALONG..=ALONG).map(move |x| (a, b, x)))) {
                let at = (number((y + a, z + b)), at.1 + x);
                let front = far(victim, (at.0, at.1 + want.contact + want.plate)).unwrap_or(0);
                if a.abs() + b.abs() > ASIDE || front > NEW || !self.allowed(state, &atoms, Atom::Piston(spot), at) { continue; }
                for (q, from) in want.shared.iter().flat_map(|&(q, near)| places(at, &near).map(move |from| (q, from)).collect::<Vec<_>>()) {
                    let held = known.entry((q, from)).or_insert_with(|| {
                        let fits = [Atom::Piston(q), Atom::Shared(q)].into_iter().all(|atom| self.allowed(state, &atoms, atom, from));
                        if fits { self.hold(state, q, from, new) } else { None }
                    });
                    if let Some((cost, _)) = held { found.push((front + *cost, spot, at, q, from)); }
                }
            }
        }
        self.mixer.shuffle(&mut found);
        found.sort_by_key(|one| one.0);
        found.truncate(PICK);
        found.into_iter().filter_map(|(_, spot, at, q, from)| Some((spot, at, self.shared(q, from), known.get(&(q, from))?.as_ref()?.1.clone()))).collect()
    }

    /// Puts this shared block there, and a piston that it powers.
    fn with_shared(&mut self, state: &State, piston: (Job, usize, At), (source, glue): (Source, &[(usize, At)]), slope: &[f64]) -> Option<State> {
        let (mut next, mut atoms) = (state.clone(), self.atoms(state));
        atoms.extend(Self::source_atoms(&source));
        Self::add(&mut next, source);
        for &(s, p) in glue { self.glue(&mut next, &mut atoms, s, p)?; }
        let glue: Vec<Vec<At>> = next.glue.iter().map(<[At]>::to_vec).collect();
        let (_, mut next, _) = self.drop_in(&next, &atoms, piston, slope, &glue, f64::INFINITY)?;
        let touched: Vec<usize> = (0..self.n).filter(|&s| next.glue[s] != state.glue[s]).collect();
        self.join(state, &mut next, &touched)?;
        for s in touched { self.prune(&mut next, s); }
        Some(next)
    }
}

#[cfg(test)]
mod tests {
    use super::super::{known::fit, Plan, Tables};
    use super::*;
    use crate::construct::{import, timing::Timing};

    #[test]
    fn a_redstone_block_goes_along_with_different_segments_in_turn() {
        let mut made = 0;
        for file in ["pl6/ring8_2p5", "pl16/six_segments_3p33", "pl11/nineteen_segments_3bps"] {
            let file = format!("{}/../flyers/bank/{file}.flyer", env!("CARGO_MANIFEST_DIR"));
            let layout = import::layout(&fastflyer::Flyer::load(&file).unwrap()).unwrap();
            let plan = Plan::new(&Timing::of(&layout).unwrap()).unwrap();
            let tables = Tables::new(&plan);
            let mut builder = Builder::new(&plan, &tables, &[1], 1);
            let (state, _) = builder.read(&fit(&plan, &layout).unwrap()).unwrap();
            for p in state.pistons.clone() {
                let Some((next, weights)) = (0..3).find_map(|_| builder.repower(&state, p.at, f64::INFINITY).filter(|next| next.0.shared().count() > 0)) else { continue };
                made += 1;
                let new = builder.layout(&next);
                assert_eq!(new.problems(), Vec::<String>::new(), "{file}");
                assert_eq!(new.loads(), builder.sums(&weights), "{file}");
                assert!(new.flies(new.limit(), 2, 20), "{file}");
                // It is read back as it is.
                let again = import::layout(&new.flyer(new.limit())).unwrap();
                assert_eq!((again.problems(), again.world.pistons.iter().filter(|q| q.is_shared()).count()), (vec![], next.shared().count()), "{file}");
                let (read, todo) = builder.read(&fit(&plan, &again).unwrap()).unwrap();
                assert_eq!((todo.len(), read.pistons.len()), (0, next.pistons.len()), "{file}");
            }
        }
        assert!(made > 10);
    }
}
