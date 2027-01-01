//! What changes a flyer: the squeezers, and what they need.
use super::{Builder, State, Weighed, Weights, At, Group, Bits, Job, Never, Placed, Share, lane};

/// Changes a flyer near a place to make it lighter. Nothing if that does not work out, or if the energy would get above the last number.
type Squeezer = fn(&mut Builder, &State, At, f64) -> Option<Weighed>;
/// All squeezers: the name, how many of the turns it gets, and what it does.
pub(super) const SQUEEZERS: [(&str, usize, Squeezer); 5] = [
    ("replace", 49, |b, state, at, most| b.replace(state, at, most)),
    ("share", 7, |b, state, at, most| b.reshare(state, at, most)),
    ("glue", 8, |b, state, at, most| b.reglue(state, at, most)),
    ("shift", 7, |b, state, at, most| b.shift(state, at, most)),
    ("power", 7, |b, state, at, most| b.repower(state, at, most)),
];

/// So many neighbouring pistons at most are built anew at once.
pub(super) const MOST_GONE: usize = 6;

/// One in so many turns goes with what is seldom better and takes long to look through, see `Builder::shoving`.
pub(super) const SELDOM: usize = 4;

/// One in so many turns makes the step of a flyer longer or shorter, if it is made of steps.
const STRIDES: usize = 4;

impl Builder<'_> {
    /// The same pistons with another step: everything is built anew, as nothing fits any more.
    fn stride(&mut self, state: &State, most: f64) -> Option<Weighed> {
        let mut next = State { choice: state.choice.clone(), ..self.empty(state.symmetry.clone()) };
        self.rejoin(&mut next).ok()?;
        let mut by = [0; 3];
        by[self.mixer.below(3)] = if self.mixer.below(2) == 0 { 1 } else { -1 };
        if self.mixer.below(2) == 0 { by[self.mixer.below(3)] += if self.mixer.below(2) == 0 { 1 } else { -1 }; }
        (next.middle, next.along) = ((state.middle.0 + by[0], state.middle.1 + by[1]), state.along + by[2]);
        let jobs = Self::some(state.pistons.iter(), usize::MAX).into_iter().map(|p| p.1).collect();
        self.insert_all(next, jobs, most)
    }

    /// The moves of a group that are left after these shares, in all and per arrow. None if they do not go together.
    pub(super) fn left(group: &Group, choice: &[usize]) -> Option<(Bits, Vec<usize>)> {
        let (mut left, mut counts) = (group.moves.clone(), group.counts.clone());
        for share in choice.iter().map(|&share| &group.shares[share]) {
            if !share.moves.within(&left) { return None; }
            counts = share.take(&counts)?;
            left = left.minus(&share.moves);
        }
        Some((left, counts))
    }

    /// Completes the choice for a group and its images at random, with what the materials allow. Returns the pistons
    /// to place.
    pub(super) fn share(&mut self, state: &mut State, group: usize) -> Option<Vec<Job>> {
        let (plan, g) = (self.plan, &self.plan.groups[group]);
        let mut jobs = vec![];
        loop {
            let (left, counts) = Self::left(g, &state.choice[group])?;
            if left.is_empty() {
                return Some(jobs);
            }
            let (works, mut never) = (|share: &Share| share.spots.iter().any(|&s| self.works(state, s)), Never::new());
            let mut options: Vec<Vec<(usize, usize)>> = plan.next(g, &left, &counts, &works).filter_map(|(share, ..)| {
                let images = state.shares(group, share)?;
                let here: Vec<usize> = images.iter().filter(|i| i.0 == group).map(|i| i.1).collect();
                let (left, counts) = Self::left(g, &[&state.choice[group], &here[..]].concat())?;
                // At the end of a step the image may have other moves to make.
                let fits = |to: usize| Self::left(&plan.groups[to], &images.iter().filter(|i| i.0 == to).map(|i| i.1).chain(state.choice[to].iter().copied()).collect::<Vec<_>>()).is_some();
                ((!state.symmetry.as_ref().is_some_and(|y| y.is_step()) || images.iter().all(|i| fits(i.0))) && plan.covers(g, &left, &counts, &works, &mut never)).then_some(images)
            }).collect();
            if options.is_empty() {
                return None;
            }
            // Where one piston can do several moves by shoving there are many more ways, but seldom better ones: those get their turn now and then.
            let shoves = |images: &Vec<(usize, usize)>| !g.shares[images[0].1].shoves.is_empty();
            if options.iter().any(|images| !shoves(images)) && options.iter().any(shoves) {
                options.retain(|images| shoves(images) == self.shoving);
            }
            let likely: Vec<f64> = options.iter().map(|images| self.tables.likely[group][images[0].1]).collect();
            let images = options.swap_remove(self.mixer.weighted(&likely));
            // Those that are no images of each other.
            for job in (0..g.shares[images[0].1].pistons).map(|i| (group, images[0].1, i)) {
                if self.copies(state, job)?.iter().all(|image| !jobs.contains(image)) { jobs.push(job); }
            }
            for (group, share) in images {
                if let Some(source) = self.tables.apart[group][share] {
                    state.ties.tie(plan.groups[group].victim, &[source as u32]).then_some(())?;
                }
                state.choice.push(group, share);
            }
        }
    }

    /// The first `count` of these pistons that are not images of each other: the orbit and the job of each.
    pub(super) fn some<'b>(pistons: impl Iterator<Item = &'b Placed>, count: usize) -> Vec<(usize, Job)> {
        let mut out: Vec<(usize, Job)> = vec![];
        for p in pistons {
            if out.len() < count && out.iter().all(|o| o.0 != p.orbit) {
                out.push((p.orbit, p.job));
            }
        }
        out
    }

    /// A place in the flyer, mostly near one of the heavy segments.
    pub(super) fn somewhere(&mut self, state: &State, weights: &Weights) -> At {
        let loads = self.felt(weights);
        let prices: Vec<f64> = loads.iter().map(|&load| self.price.of(load)).collect();
        let heavy = self.mixer.weighted(&prices);
        let own: Vec<&Placed> = state.pistons.iter().filter(|p| self.plan.may_change(p.spot)).filter(|p| self.plan.world.pistons[p.spot].victim == heavy || p.needs.iter().any(|n| n.0 == heavy)).collect();
        let mut any = || if own.is_empty() { state.pistons[self.mixer.below(state.pistons.len())].at } else { own[self.mixer.below(own.len())].at };
        (any().0, any().1)
    }

    /// The pistons that may change, those closest to a place first.
    pub(super) fn near<'b>(&mut self, state: &'b State, (i, x): At) -> Vec<&'b Placed> {
        let (y, z) = lane(i);
        let plan = self.plan;
        let mut near: Vec<(i32, &Placed)> = state.pistons.iter().filter(|p| plan.may_change(p.spot)).map(|p| {
            let to = lane(p.at.0);
            ((to.0 - y).abs() + (to.1 - z).abs() + (p.at.1 - x).abs() + self.mixer.below(3) as i32, p)
        }).collect();
        near.sort_by_key(|n| (n.0, n.1.job));
        near.into_iter().map(|n| n.1).collect()
    }

    /// Lets one of the squeezers change the flyer near a place.
    pub(super) fn change(&mut self, state: &State, at: At, most: f64) -> Option<Weighed> {
        if state.symmetry.as_ref().is_some_and(|y| y.is_step()) && self.mixer.below(STRIDES) == 0 {
            return self.stride(state, most);
        }
        let mut turn = self.mixer.below(self.mix.iter().sum());
        let which = self.mix.iter().position(|&turns| {
            let own = turn < turns;
            turn = turn.wrapping_sub(turns);
            own
        })?;
        self.used = which;
        SQUEEZERS[which].2(self, state, at, most)
    }

    /// One of the pistons closest to a place.
    pub(super) fn close<'b>(&mut self, state: &'b State, at: At) -> &'b Placed {
        let near = self.near(state, at);
        near[self.mixer.below(near.len().min(6))]
    }

    /// Puts these pistons in, in any order.
    pub(super) fn insert_all(&mut self, state: State, mut jobs: Vec<Job>, most: f64) -> Option<Weighed> {
        self.mixer.shuffle(&mut jobs);
        let mut now = self.weigh(state);
        for job in jobs {
            now = self.insert(&now, job, 4, most)?;
        }
        Some(now)
    }

    /// Takes some neighbouring pistons out and puts them back.
    pub(super) fn replace(&mut self, state: &State, mut at: At, most: f64) -> Option<Weighed> {
        if self.mixer.below(2) == 0 {
            at = self.close(state, at).at;
        }
        let gone = Self::some(self.near(state, at).into_iter(), 1 + self.mixer.below(MOST_GONE));
        let mut next = state.clone();
        let (_, lost) = self.remove(&mut next, |p| gone.iter().any(|g| g.0 == p.orbit));
        self.insert_all(next, gone.into_iter().map(|g| g.1).chain(lost).collect(), most)
    }

    /// Shares out some of the moves of a segment another way.
    fn reshare(&mut self, state: &State, at: At, most: f64) -> Option<Weighed> {
        let g = self.close(state, at).job.0;
        let mut gone = state.choice[g].to_vec();
        self.mixer.shuffle(&mut gone);
        gone.truncate(1 + self.mixer.below(gone.len()));
        let gone: Vec<(usize, usize)> = gone.into_iter().filter_map(|share| state.shares(g, share)).flatten().collect();
        let mut next = state.clone();
        next.choice.retain(|g, share| !gone.contains(&(g, share)));
        let (_, lost) = self.remove(&mut next, |p| gone.contains(&(p.job.0, p.job.1)));
        let mut jobs = self.share(&mut next, g)?;
        jobs.extend(lost);
        self.rejoin(&mut next).ok()?;
        self.insert_all(next, jobs, most)
    }

    /// The same pistons, other glue between them.
    fn reglue(&mut self, state: &State, at: At, most: f64) -> Option<Weighed> {
        if self.loose {
            return self.replace(state, at, most);
        }
        self.steps += 1;
        let close = self.close(state, at);
        let s = if self.mixer.below(2) == 0 { close.needs.last().unwrap().0 } else { self.plan.world.pistons[close.spot].victim };
        let mut next = state.clone();
        for s in state.segments(s) {
            self.bare(&mut next, s);
        }
        let bare = next.clone();
        self.join(&bare, &mut next, &[s])?;
        for s in next.leaders([s].into_iter()) { self.prune(&mut next, s); }
        Some(self.weigh(next))
    }
}
