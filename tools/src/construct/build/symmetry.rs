//! Flyers that look the same after a turn or a mirror and a shift in time: every segment becomes another one (or
//! itself). The builder then only looks for a part of the flyer, the rest are its images.
use super::super::timing::parity;
use super::crew::{parts, Pack};
use super::*;
use std::collections::HashMap;

pub(super) struct Symmetry {
    /// So many times makes everything itself again.
    order: usize,
    /// How lanes turn, and later ticks: the image does the same `tick` later.
    turn: usize,
    tick: i32,
    /// Per segment: its image, and how much further that is at tick 0.
    segment: Vec<usize>,
    shift: Vec<i32>,
    group: Vec<usize>,
    arrow: Vec<Vec<usize>>,
    spot: Vec<Option<usize>>,
    /// Like `Plan::knots`.
    pub knots: Vec<(usize, bool)>,
    c: i32,
}

parts! { Symmetry { order turn tick segment shift group arrow spot knots c } }

/// The most images, the first one included.
const MOST: usize = 4;
/// All turns: 1 and 2 mirror, 4 swaps both directions.
const ALL: [usize; 8] = [0, 1, 2, 3, 4, 5, 6, 7];
/// The ones without a mirror: half a turn, and a quarter to either side.
const ROUND: [usize; 3] = [3, 5, 6];
/// With one of these, so many pistons may be their own image: those have to be in the very middle.
const OWN: u32 = 2;
/// So many symmetries of one plan are enough.
const ENOUGH: usize = 16;

fn turned(turn: usize, (y, z): Lane) -> Lane {
    let (y, z) = if turn & 4 != 0 { (z, y) } else { (y, z) };
    (if turn & 1 != 0 { -y } else { y }, if turn & 2 != 0 { -z } else { z })
}

/// The smallest number of times that makes `test` true.
fn order(test: impl Fn(usize) -> bool) -> Option<usize> {
    (1..=MOST).find(|&k| test(k))
}

pub(super) fn later(set: u64, tick: i32, c: i32) -> u64 {
    (set << tick | set >> (c - tick)) & ((1 << c) - 1)
}

impl Symmetry {
    /// Images that the arrows agree with: one segment gets any image, and along the arrows those of the others follow from that.
    fn follow(plan: &Plan, order: usize, tick: i32, mixer: &mut Mixer) -> Option<Vec<usize>> {
        let (c, all) = (plan.world.c, &plan.world.segments);
        // Per segment its arrows: the other end, and what kind of arrow it is.
        let mut ends: Vec<Vec<(usize, (bool, bool, u32))>> = vec![vec![]; all.len()];
        for g in &plan.groups {
            for (&(source, pull), &count) in g.arrows.iter().zip(&g.counts) {
                ends[g.victim].push((source, (false, pull, count)));
                ends[source].push((g.victim, (true, pull, count)));
            }
        }
        let (mut image, mut used) = (vec![None::<usize>; all.len()], vec![false; all.len()]);
        for first in 0..all.len() {
            let mut todo = vec![(first, None)];
            while let Some((s, arrow)) = todo.pop() {
                let fits = |to: usize| arrow.is_none_or(|(from, kind): (usize, _)| ends[image[from].unwrap()].contains(&(to, kind)));
                if let Some(to) = image[s] {
                    if !fits(to) {
                        return None;
                    }
                    continue;
                }
                let options: Vec<usize> = (0..all.len()).filter(|&to| !used[to] && later(all[s].moves, tick, c) == all[to].moves && fits(to)).collect();
                let to = *options.get(mixer.below(options.len()))?;
                (image[s], used[to]) = (Some(to), true);
                todo.extend(ends[s].iter().map(|&(other, kind)| (other, Some((s, kind)))));
            }
        }
        let image: Vec<usize> = image.into_iter().flatten().collect();
        (0..all.len()).all(|s| (0..order).fold(s, |at, _| image[at]) == s).then_some(image)
    }

    /// Every segment gets its images at random, among those that move at the right ticks.
    fn any(plan: &Plan, order: usize, tick: i32, mixer: &mut Mixer) -> Option<Vec<usize>> {
        let (c, n, all) = (plan.world.c, plan.world.segments.len(), &plan.world.segments);
        let mut segment = vec![usize::MAX; n];
        let mut free: Vec<usize> = (0..n).collect();
        mixer.shuffle(&mut free);
        while let Some(first) = free.pop() {
            let mut lengths: Vec<usize> = (1..=order).filter(|l| order % l == 0).collect();
            mixer.shuffle(&mut lengths);
            let found = lengths.into_iter().find_map(|length| {
                let word = |k: usize| later(all[first].moves, k as i32 * tick % c, c);
                let mut round = vec![first];
                for k in 1..length {
                    round.push(*free.iter().find(|s| all[**s].moves == word(k) && !round.contains(s))?);
                }
                (word(length) == all[first].moves).then_some(round)
            })?;
            for (k, &s) in found.iter().enumerate() {
                segment[s] = found[(k + 1) % found.len()];
            }
            free.retain(|s| !found.contains(s));
        }
        Some(segment)
    }

    /// One of these turns and a shift in time, with the order that they have together.
    fn turn(plan: &Plan, turns: &[usize], mixer: &mut Mixer) -> Option<(usize, usize, i32)> {
        let c = plan.world.c;
        let ticks: Vec<i32> = (0..c).filter(|t| t * plan.world.segments[0].made(c) % c == 0).collect();
        let (tick, turn) = (ticks[mixer.below(ticks.len())], turns[mixer.below(turns.len())]);
        let power = |k: usize| (0..k).fold((1, 2), |at, _| turned(turn, at));
        Some((order(|k| power(k) == (1, 2) && k as i32 * tick % c == 0).filter(|&k| k > 1)?, turn, tick))
    }

    /// Any turn or mirror with any images. Mostly the plan does not have that: for small graphs.
    pub fn random(plan: &Plan, mixer: &mut Mixer) -> Option<Self> {
        let (order, turn, tick) = Self::turn(plan, &ALL, mixer)?;
        let segment = Self::any(plan, order, tick, mixer)?;
        Self::new(plan, (order, turn, tick, &segment), mixer)
    }

    /// Some that a large flyer can have. Those hardly ever work out with a mirror.
    pub fn round(plan: &Plan) -> Vec<Arc<Self>> {
        let mut mixer = Mixer(0);
        let (mut seen, mut out) = (vec![], vec![]);
        for _ in 0..100 * plan.world.segments.len() {
            let Some((order, turn, tick)) = Self::turn(plan, &ROUND, &mut mixer) else { continue };
            let Some(segment) = Self::follow(plan, order, tick, &mut mixer) else { continue };
            let new = (order, turn, tick, segment);
            if out.len() < ENOUGH && !seen.contains(&new) {
                // With slime and honey for the segments and their images either way around.
                let found = (0..4).find_map(|_| Self::new(plan, (order, turn, tick, &new.3), &mut mixer));
                out.extend(found.filter(|y| y.own(plan) <= OWN).map(Arc::new));
                seen.push(new);
            }
        }
        out
    }

    /// How many moves come from pistons that are their own image.
    fn own(&self, plan: &Plan) -> u32 {
        let arrows = plan.groups.iter().enumerate().flat_map(|(g, group)| (0..group.counts.len()).map(move |a| (g, a)));
        arrows.filter(|&first| {
            let mut now = first;
            (1..self.order).any(|k| {
                now = (self.group[now.0], self.arrow[now.0][now.1]);
                now == first && k as i32 * self.tick % self.c == 0
            })
        }).map(|(g, a)| plan.groups[g].counts[a]).sum()
    }

    fn new(plan: &Plan, (order, turn, tick, segment): (usize, usize, i32, &[usize]), mixer: &mut Mixer) -> Option<Self> {
        let (c, n, all) = (plan.world.c, plan.world.segments.len(), &plan.world.segments);
        let per = all[0].made(c);
        // The arrows must have images too.
        let group = plan.groups.iter().map(|g| plan.groups.iter().position(|h| h.victim == segment[g.victim])).collect::<Option<Vec<_>>>()?;
        let arrow = plan.groups.iter().zip(&group).map(|(g, &h)| {
            let h = &plan.groups[h];
            (0..g.counts.len()).map(|a| match g.arrows.get(a) {
                None => Some(a),
                Some(&(source, pull)) => h.arrows.iter().position(|&b| b == (segment[source], pull)).filter(|&b| h.counts[b] == g.counts[a]),
            }).collect::<Option<Vec<_>>>()
        }).collect::<Option<Vec<_>>>()?;
        let edges = plan.knots.iter().enumerate().map(|(s, k)| (s, k.0, k.1));
        let flip = mixer.below(2) == 1 && plan.without.glue().is_none();
        let knots = parity(n, &edges.chain((0..n).map(|s| (s, segment[s], flip))).collect::<Vec<_>>())?;
        // The image of a spot does the same with the other segments.
        let key = |i: usize, map: &dyn Fn(usize) -> usize, tick: i32| {
            let (spot, q) = (&plan.spots[i], &plan.world.pistons[i]);
            let mut roles: Vec<_> = q.roles.iter().map(|r| ((r.fire + tick) % c, later(r.track.moves, tick, c))).collect();
            roles.sort();
            (map(spot.source), map(q.victim), spot.plate, q.sticky, roles)
        };
        let spots: HashMap<_, usize> = (0..plan.spots.len()).map(|i| (key(i, &|s| s, 0), i)).collect();
        let spot = (0..plan.spots.len()).map(|i| spots.get(&key(i, &|s| segment[s], tick)).copied()).collect();
        let shift = all.iter().map(|s| s.made(-tick) + tick * per / c).collect();
        Some(Symmetry { order, turn, tick, segment: segment.to_vec(), shift, group, arrow, spot, knots, c })
    }
}

/// Without a symmetry, everything is its only image.
impl State {
    pub(super) fn order(&self) -> usize {
        self.symmetry.as_ref().map_or(1, |s| s.order)
    }
    /// All images of a segment, itself first.
    pub(super) fn segments(&self, s: usize) -> Vec<usize> {
        self.images(s, |y, s| y.segment[s])
    }
    /// Is this the segment that its images are made from?
    pub(super) fn leads(&self, s: usize) -> bool {
        self.segments(s).iter().all(|&other| s <= other)
    }
    pub(super) fn shares(&self, group: usize, share: Share) -> Vec<(usize, Share)> {
        self.images((group, share), |y, (g, (a, set))| (y.group[g], (y.arrow[g][a], later(set, y.tick, y.c))))
    }
    /// All images of a block of segment s, itself first.
    pub(super) fn blocks(&self, s: usize, at: At) -> Vec<(usize, At)> {
        self.images((s, at), |y, (s, at)| (y.segment[s], self.place(y, s, at)))
    }
    fn images<T: PartialEq + Copy>(&self, first: T, image: impl Fn(&Symmetry, T) -> T) -> Vec<T> {
        let mut out = vec![first];
        if let Some(y) = &self.symmetry {
            while out.len() < y.order {
                let next = image(y, out[out.len() - 1]);
                if next == first {
                    break;
                }
                out.push(next);
            }
        }
        out
    }
    fn place(&self, y: &Symmetry, s: usize, at: At) -> At {
        let (a, b) = turned(y.turn, lane(at.0));
        let (a, b, board) = (a + self.middle.0, b + self.middle.1, 0..SIZE as i32);
        // Off the board: a lane where nothing is allowed.
        (if board.contains(&a) && board.contains(&b) { number((a, b)) } else { 0 }, at.1 + y.shift[s])
    }
    /// Everything moves by this many lanes.
    pub(super) fn slide(&mut self, by: Lane) {
        if let Some(y) = &self.symmetry {
            let turned = turned(y.turn, by);
            self.middle = (self.middle.0 + by.0 - turned.0, self.middle.1 + by.1 - turned.1);
        }
    }
    /// Puts the middle near this lane.
    pub(super) fn around(&mut self, at: Lane, mixer: &mut Mixer) {
        if let Some(y) = &self.symmetry {
            let from = turned(y.turn, at);
            loop {
                let mut near = |v: i32| v + mixer.below(7) as i32 - 3;
                let to = (near(at.0) - from.0, near(at.1) - from.1);
                // A mirror may not move along itself: the images would never end.
                if (0..y.order).fold((0, 0), |sum, _| turned(y.turn, (sum.0 + to.0, sum.1 + to.1))) == (0, 0) {
                    self.middle = to;
                    break;
                }
            }
        }
    }
}

impl Builder<'_> {
    /// The images of a piston: its spots and places, itself first. None if one is missing.
    pub(super) fn pistons(&self, state: &State, spot: usize, at: At) -> Option<Vec<(usize, At)>> {
        let mut out = vec![(spot, at)];
        let Some(y) = &state.symmetry else { return Some(out) };
        loop {
            let (spot, at) = out[out.len() - 1];
            let next = y.spot[spot]?;
            let hit = |spot: usize| self.plan.spots[spot].contact;
            let to = state.place(y, self.plan.world.pistons[spot].victim, (at.0, at.1 + hit(spot)));
            let new = (next, (to.0, to.1 - hit(next)));
            if new == out[0] {
                return Some(out);
            }
            if out.len() == y.order {
                return None; // the middle is at the wrong place for it
            }
            out.push(new);
        }
    }

    /// Does a piston fit in between its own images? They must be as many as the images of its job.
    pub(super) fn repeats(&self, state: &State, job: Job, spot: usize, at: At) -> bool {
        state.symmetry.is_none() || self.pistons(state, spot, at).is_some_and(|all| {
            all.len() == state.shares(job.0, job.1).len() && (1..all.len()).all(|k| {
                self.allowed(state, &[(Atom::Piston(spot), at)], Atom::Piston(all[k].0), all[k].1)
            })
        })
    }

    /// `next` has a new piston, the last one, with what it needs: adds the images of everything new. The glue of
    /// `before` comes first in that of `next`.
    pub(super) fn repeat(&self, before: &State, next: &mut State) -> Option<()> {
        let Some(y) = next.symmetry.clone() else { return Some(()) };
        let mut atoms = self.atoms(next);
        let first = next.pistons.len().saturating_sub(1);
        let images = if next.pistons.len() > before.pistons.len() {
            let p = &next.pistons[first];
            self.pistons(next, p.spot, p.at)?
        } else {
            vec![]
        };
        let new: Vec<(usize, At)> = (0..self.n).flat_map(|s| next.glue[s][before.glue[s].len()..].iter().map(move |&at| (s, at)).collect::<Vec<_>>()).collect();
        for (s, at) in new {
            for &(s, at) in &next.blocks(s, at)[1..] {
                if !next.glue[s].contains(&at) {
                    if !self.allowed(next, &atoms, Atom::Glue(s), at) {
                        return None;
                    }
                    atoms.push((Atom::Glue(s), at));
                    next.glue[s].push(at);
                }
            }
        }
        if (1..y.order).contains(&images.len()) {
            // The piston is its own image, so the blocks that power it must be too.
            let last = &next.pistons[first];
            for &i in [last.source].iter().chain(last.plate.iter()) {
                let old = next.sources[i].as_ref()?;
                let image = images.iter().fold(old.clone(), |image, _| y.source(next, &image));
                if (image.segment, image.kind, image.at) != (old.segment, old.kind, old.at) {
                    return None;
                }
            }
        }
        for k in 1..images.len() {
            let last = next.pistons.last().unwrap().clone();
            let (spot, at) = images[k];
            if !self.allowed(next, &atoms, Atom::Piston(spot), at) {
                return None;
            }
            atoms.push((Atom::Piston(spot), at));
            let mut source = |i: usize| {
                let old = next.sources[i].clone().unwrap();
                let image = y.source(next, &old);
                if let Some(i) = next.sources.iter().position(|o| o.as_ref().is_some_and(|o| o.segment == image.segment && o.at == image.at && o.kind == image.kind)) {
                    return Some(i);
                }
                let parts = Self::source_atoms(&image);
                if !parts.clone().all(|(atom, at)| self.allowed(next, &atoms, atom, at)) {
                    return None;
                }
                atoms.extend(parts);
                Some(Self::add(next, image))
            };
            let (power, mut plate) = (source(last.source)?, last.plate);
            for i in &mut plate.0[..last.plate.1] {
                *i = source(*i)?;
            }
            let mut needs = last.needs;
            needs.0[..last.needs.1].iter_mut().for_each(|(s, at)| (*s, *at) = (y.segment[*s], next.place(&y, *s, *at)));
            let (group, (arrow, set), i) = last.job;
            let job = (y.group[group], (y.arrow[group][arrow], later(set, y.tick, y.c)), i);
            next.pistons.push(Placed { job, spot, at, needs, source: power, plate, ..last });
        }
        Some(())
    }

    /// The same flyer, from now on with one of the symmetries of the plan. None if it has none of them, or would need more blocks for it.
    pub(super) fn again(&mut self, state: &State) -> Option<State> {
        let all = self.tables.symmetries.get_or_init(|| Symmetry::round(self.plan));
        let p = state.pistons.first()?;
        let mut next = all.iter().find_map(|y| {
            let (to, image) = (turned(y.turn, lane(p.at.0)), y.spot[p.spot]?);
            let middles = state.pistons.iter().filter(|q| q.spot == image).map(|q| (lane(q.at.0).0 - to.0, lane(q.at.0).1 - to.1));
            middles.into_iter().find_map(|middle| self.with(state, y, middle))
        })?;
        self.remove(&mut next, |_| false);
        let energy = |state: &State| self.energy(&self.loads(state));
        (energy(&next) <= energy(state) + 1e-9).then_some(next)
    }

    fn with(&self, state: &State, y: &Arc<Symmetry>, middle: Lane) -> Option<State> {
        let slime = |s: usize| state.slime >> s & 1 == 1;
        if (0..self.n).any(|s| slime(s) != slime(y.knots[s].0) ^ y.knots[s].1 ^ y.knots[y.knots[s].0].1) {
            return None;
        }
        let mut next = State { symmetry: Some(y.clone()), middle, pistons: vec![], choice: vec![vec![]; state.choice.len()], ..state.clone() };
        self.repeat(&State { glue: vec![vec![]; self.n], ..next.clone() }, &mut next)?;
        for p in &state.pistons {
            if next.pistons.iter().all(|q| (q.spot, q.at) != (p.spot, p.at)) {
                let before = next.clone();
                next.orbits += 1;
                next.pistons.push(Placed { orbit: next.orbits, ..p.clone() });
                self.repeat(&before, &mut next)?;
            }
        }
        // Every piston needs a job of its own, and together they make all moves.
        let mut jobs: Vec<Job> = next.pistons.iter().map(|p| p.job).collect();
        jobs.sort();
        jobs.dedup();
        jobs.iter().filter(|job| job.2 == 0).for_each(|job| next.choice[job.0].push(job.1));
        let whole = next.choice.iter().zip(&self.plan.groups).all(|(choice, group)| Self::left(group, choice).is_some_and(|left| left.0 == 0));
        if !whole || jobs.len() != next.pistons.len() || jobs.len() != state.pistons.len() {
            return None;
        }
        Some(next)
    }
}

impl Symmetry {
    /// Does this spot have an image?
    pub fn has(&self, spot: usize) -> bool {
        self.spot[spot].is_some()
    }
    pub fn spot(&self, spot: usize) -> Option<usize> {
        self.spot[spot]
    }
    /// How a point turns, seen from the middle.
    pub fn turned(&self, (y, z): (f64, f64)) -> (f64, f64) {
        let (y, z) = if self.swaps() { (z, y) } else { (y, z) };
        (if self.turn & 1 != 0 { -y } else { y }, if self.turn & 2 != 0 { -z } else { z })
    }
    pub fn swaps(&self) -> bool {
        self.turn & 4 != 0
    }
    /// How much further along x the image of a segment is.
    pub fn shift(&self, s: usize) -> f64 {
        self.shift[s] as f64
    }

    fn source(&self, state: &State, old: &Source) -> Source {
        let turn = |d: u8| {
            let (to, x) = step((0, 0), 0, d);
            (0..6).find(|&d| step((0, 0), 0, d) == (turned(self.turn, to), x)).unwrap()
        };
        let kind = match old.kind {
            Kind::Observer(d) => Kind::Observer(turn(d)),
            Kind::Rod(d) => Kind::Rod(turn(d)),
            kind => kind,
        };
        let place = |at: At| state.place(self, old.segment, at);
        Source { segment: self.segment[old.segment], kind, at: place(old.at), through: old.through.map(place) }
    }
}
