//! What changes a flyer: the squeezers, and what they need.
use super::{Builder, State, Weighed, Weights, At, Group, Bits, Job, Never, Placed, lane};

/// Changes a flyer near a place to make it lighter. Nothing if that does not work out, or if the energy would get above the last number.
type Squeezer = fn(&mut Builder, &State, At, f64) -> Option<Weighed>;
/// All squeezers: the name, how many of the turns it gets, and what it does.
pub(super) const SQUEEZERS: [(&str, usize, Squeezer); 6] = [
    ("replace", 49, |b, state, at, most| b.replace(state, at, most)),
    ("share", 7, |b, state, at, most| b.reshare(state, at, most)),
    ("glue", 8, |b, state, at, most| b.reglue(state, at, most)),
    ("untangle", 0, |b, state, at, _| b.untangle(state, at)),
    ("loosen", 0, |b, state, at, most| b.loosen(state, at, most)),
    ("beam", 0, |b, state, at, most| b.renew(state, at, most)),
];

/// One in so many turns goes with what is seldom better and takes long to look through, see `Builder::rich`.
pub(super) const SELDOM: usize = 4;

impl Builder<'_> {
    /// The moves of a group that are left after these shares, in all and per arrow. None if they do not go together.
    pub(super) fn left(group: &Group, choice: &[usize]) -> Option<(Bits, Vec<usize>)> {
        let (mut left, mut counts) = (group.moves.clone(), group.counts.clone());
        for share in choice.iter().map(|&share| &group.shares[share]) {
            if !share.moves.within(&left) || share.moves.count() > counts[share.arrow] {
                return None;
            }
            left = left.minus(&share.moves);
            counts[share.arrow] -= share.moves.count();
        }
        Some((left, counts))
    }

    /// Completes the choice for a group and its images at random, with what the materials allow. Returns the pistons
    /// to place.
    pub(super) fn share(&mut self, state: &mut State, group: usize) -> Option<Vec<Job>> {
        let (plan, g) = (self.plan, &self.plan.groups[group]);
        let mut jobs = vec![];
        let wish = if self.alike { self.wish(state, group) } else { vec![] };
        loop {
            let (left, counts) = Self::left(g, &state.choice[group])?;
            if left.is_empty() {
                return Some(jobs);
            }
            let (same, mut never) = (Some(&state.ties.0[..]), Never::new());
            let mut options: Vec<Vec<(usize, usize)>> = plan.next(g, &left, &counts, same).filter_map(|(share, ..)| {
                let images = state.shares(group, share)?;
                let here: Vec<usize> = images.iter().filter(|i| i.0 == group).map(|i| i.1).collect();
                let (left, counts) = Self::left(g, &[&state.choice[group], &here[..]].concat())?;
                plan.covers(g, &left, &counts, same, &mut never).then_some(images)
            }).collect();
            if options.is_empty() {
                return None;
            }
            if options.iter().any(|images| wish.contains(&images[0].1)) {
                options.retain(|images| wish.contains(&images[0].1));
            }
            // Where one piston can do several moves by shoving there are many more ways, but seldom better ones: those get their turn now and then.
            let shoves = |images: &Vec<(usize, usize)>| !g.shares[images[0].1].shoves.is_empty();
            if options.iter().any(|images| !shoves(images)) && options.iter().any(shoves) {
                options.retain(|images| shoves(images) == self.rich);
            }
            let likely: Vec<f64> = options.iter().map(|images| self.tables.likely[group][images[0].1]).collect();
            let images = options.swap_remove(self.mixer.weighted(&likely));
            jobs.extend((0..g.shares[images[0].1].pistons).map(|i| (group, images[0].1, i)));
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
        let own: Vec<&Placed> = state.pistons.iter().filter(|p| self.plan.world.pistons[p.spot].victim == heavy || p.needs.iter().any(|n| n.0 == heavy)).collect();
        let mut any = || if own.is_empty() { state.pistons[self.mixer.below(state.pistons.len())].at } else { own[self.mixer.below(own.len())].at };
        (any().0, any().1)
    }

    /// The pistons, those closest to a place first.
    fn near<'b>(&mut self, state: &'b State, (i, x): At) -> Vec<&'b Placed> {
        let (y, z) = lane(i);
        let mut near: Vec<(i32, &Placed)> = state.pistons.iter().map(|p| {
            let to = lane(p.at.0);
            ((to.0 - y).abs() + (to.1 - z).abs() + (p.at.1 - x).abs() + self.mixer.below(3) as i32, p)
        }).collect();
        near.sort_by_key(|n| (n.0, n.1.job));
        near.into_iter().map(|n| n.1).collect()
    }

    /// Lets one of the squeezers change the flyer near a place.
    pub(super) fn change(&mut self, state: &State, at: At, most: f64) -> Option<Weighed> {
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
    fn close<'b>(&mut self, state: &'b State, at: At) -> &'b Placed {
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
    fn replace(&mut self, state: &State, mut at: At, most: f64) -> Option<Weighed> {
        if self.mixer.below(2) == 0 {
            at = self.close(state, at).at;
        }
        let gone = Self::some(self.near(state, at).into_iter(), 1 + self.mixer.below(6));
        let mut next = state.clone();
        self.remove(&mut next, |p| gone.iter().any(|g| g.0 == p.orbit));
        self.insert_all(next, gone.into_iter().map(|g| g.1).collect(), most)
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
        self.remove(&mut next, |p| gone.contains(&(p.job.0, p.job.1)));
        let jobs = self.share(&mut next, g)?;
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
        let s = next.segments(s).min().unwrap();
        self.prune(&mut next, s);
        Some(self.weigh(next))
    }

    /// So many segments that have pistons closest to a place, one of those that are images of each other.
    fn crowd(&mut self, state: &State, at: At, count: usize) -> Vec<usize> {
        let mut out = vec![];
        for p in self.near(state, at) {
            for s in p.needs.iter().map(|n| n.0) {
                let s = state.segments(s).min().unwrap();
                if out.len() < count && !out.contains(&s) {
                    out.push(s);
                }
            }
        }
        out
    }

    /// The same pistons, other glue between them, for some segments at once.
    fn untangle(&mut self, state: &State, at: At) -> Option<Weighed> {
        self.steps += 1;
        let count = 2 + self.mixer.below(3);
        let mut all = self.crowd(state, at, count);
        self.mixer.shuffle(&mut all);
        let mut next = state.clone();
        for s in all.iter().flat_map(|&s| state.segments(s)) { self.bare(&mut next, s); }
        let bare = next.clone();
        self.join(&bare, &mut next, &all)?;
        for &s in &all { self.prune(&mut next, s); }
        Some(self.weigh(next))
    }

    /// Takes pistons out and puts them back while what connects the segments around them is in nobody's way, and then connects those.
    fn loosen(&mut self, state: &State, at: At, most: f64) -> Option<Weighed> {
        use super::lab::knob;
        let count = knob("lo_segs", 2.0) as usize + self.mixer.below(1 + knob("lo_more", 2.0) as usize);
        let all = self.crowd(state, at, count);
        let gone = Self::some(self.near(state, at).into_iter(), 1 + self.mixer.below(knob("lo_pist", 6.0) as usize));
        let mut next = state.clone();
        self.remove(&mut next, |p| gone.iter().any(|g| g.0 == p.orbit));
        let old: Vec<Vec<At>> = (0..self.n).map(|s| next.glue[s].to_vec()).collect();
        for s in all.iter().flat_map(|&s| state.segments(s)) { self.bare(&mut next, s); }
        self.old.clone_from(&old);
        self.loose = true;
        let loose = self.insert_all(next, gone.into_iter().map(|g| g.1).collect(), most);
        self.loose = false;
        let old = std::mem::take(&mut self.old);
        let c = &super::lab::COUNT;
        let count = |i: usize| { c[i].fetch_add(1, std::sync::atomic::Ordering::Relaxed); };
        count(0);
        let next = loose?.0;
        count(1);
        let out = self.settle(next, &old)?;
        count(2);
        if self.energy(&out.1) > most { return None; }
        count(3);
        Some(out)
    }

    /// Connects a loose flyer with what connected it before, as far as that still fits.
    fn settle(&mut self, mut next: State, old: &[Vec<At>]) -> Option<Weighed> {
        let before = next.clone();
        let keep = self.mixer.below(1000) < (1000.0 * super::lab::knob("lo_keep", 1.0)) as usize;
        let mut order: Vec<usize> = (0..self.n).filter(|&s| next.leads(s)).collect();
        self.mixer.shuffle(&mut order);
        for &s in order.iter().filter(|_| keep) {
            let atoms = self.atoms(&next);
            for &at in &old[s] {
                if !next.glue[s].contains(&at) { self.put(&mut next, &atoms, s, at); }
            }
        }
        self.repeat(&before, &mut next)?;
        self.tight(&next)
    }

    /// Connects a loose flyer. Who gets stuck goes first the next time.
    fn tight(&mut self, loose: &State) -> Option<Weighed> {
        let mut order: Vec<usize> = (0..self.n).filter(|&s| loose.leads(s)).collect();
        self.mixer.shuffle(&mut order);
        for _ in 0..super::lab::knob("lo_tries", 4.0) as usize {
            match self.tie_up(loose, &order) {
                Ok(next) => return Some(self.weigh(next)),
                Err(stuck) => {
                    order.retain(|&s| s != stuck);
                    order.insert(0, stuck);
                }
            }
        }
        None
    }

    /// Takes all pistons of a segment out and puts them back, with several half-built flyers at a time.
    fn renew(&mut self, state: &State, at: At, most: f64) -> Option<Weighed> {
        use super::lab::knob;
        let (wide, each, pist) = (knob("be_wide", 8.0) as usize, knob("be_each", 3.0) as usize, knob("be_pist", 10.0) as usize);
        let s = self.crowd(state, at, 1)[0];
        let near = self.near(state, at);
        let own = near.into_iter().filter(|p| p.needs.iter().any(|n| n.0 == s));
        let gone = Self::some(own, pist);
        let mut next = state.clone();
        let anew = self.mixer.below(1000) < (1000.0 * knob("be_share", 0.0)) as usize;
        let groups: Vec<usize> = (0..self.plan.groups.len()).filter(|&g| anew && self.plan.groups[g].victim == s).collect();
        let shares: Vec<(usize, usize)> = groups.iter().flat_map(|&g| state.choice[g].iter().filter_map(move |&share| state.shares(g, share))).flatten().collect();
        next.choice.retain(|g, share| !shares.contains(&(g, share)));
        let soft = knob("be_loose", 0.0) > 0.0;
        self.remove(&mut next, |p| gone.iter().any(|g| g.0 == p.orbit) || shares.contains(&(p.job.0, p.job.1)));
        let mut jobs: Vec<Job> = gone.into_iter().map(|g| g.1).filter(|job| !shares.contains(&(job.0, job.1))).collect();
        for g in groups {
            let new = self.share(&mut next, g)?;
            jobs.extend(new);
        }
        if anew { self.rejoin(&mut next).ok()?; }
        if soft {
            self.old = (0..self.n).map(|s| next.glue[s].to_vec()).collect();
            let all = self.crowd(state, at, 3);
            for s in all.iter().flat_map(|&s| state.segments(s)) { self.bare(&mut next, s); }
            self.loose = true;
        }
        self.mixer.shuffle(&mut jobs);
        let mut beam = vec![self.weigh(next)];
        for job in jobs {
            let mut new: Vec<(f64, Weighed)> = vec![];
            for one in &beam {
                new.extend(self.inserts(one, job, 4, each, most).into_iter().map(|next| (self.energy(&next.1), next)));
            }
            new.sort_by(|a, b| a.0.total_cmp(&b.0));
            new.truncate(wide);
            beam = new.into_iter().map(|n| n.1).collect();
        }
        if !self.loose { return beam.into_iter().next(); }
        self.loose = false;
        let old = std::mem::take(&mut self.old);
        let mut done: Vec<(f64, Weighed)> = beam.into_iter().filter_map(|b| self.settle(b.0, &old).map(|n| (self.energy(&n.1), n))).collect();
        done.sort_by(|a, b| a.0.total_cmp(&b.0));
        done.into_iter().next().map(|n| n.1)
    }
}
