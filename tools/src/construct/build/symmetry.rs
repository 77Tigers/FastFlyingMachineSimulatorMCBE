//! Flyers that look the same after a turn or a mirror and a shift in time: every segment becomes another one (or
//! itself). The builder then only looks for a part of the flyer, the rest are its images.
//!
//! A symmetry can also be a step: the same again somewhere else and some ticks later, as in a chain or a tiling. That never comes back to where it began, so some
//! segments have no image, or are the image of none, and the same goes for their pistons.
use super::crew::{parts, Pack};
use super::{Lane, Bits, Plan, Mixer, Arc, State, At, Lists, lane, number, Builder, Job, Atom, Placed, Source, step, Kind};
use crate::construct::physics::{Link, Shot, Track};
use crate::construct::plan::Race;
use std::collections::HashMap;

/// What everything becomes, by its number, if it has an image.
struct Images {
    segment: Vec<Option<usize>>,
    group: Vec<Option<usize>>,
    /// Per group and share. None if there is no such arrow, `Some(None)` if there is but it cannot do that.
    #[allow(clippy::option_option)]
    share: Vec<Vec<Option<Option<usize>>>>,
    spot: Vec<Option<usize>>,
    /// The same for the relays of the plan.
    relay: Vec<Option<usize>>,
}

pub(super) struct Symmetry {
    /// So many times makes everything itself again. For a step: more than there are images.
    order: usize,
    step: bool,
    /// How lanes turn, and later ticks: the image does the same `tick` later.
    turn: usize,
    tick: i32,
    /// Per segment: how much further its image is at tick 0. A step also goes `State::along` further.
    shift: Vec<i32>,
    to_next: Images,
    /// The other way round: of what everything is the image.
    to_last: Images,
    arrow: Vec<Vec<Option<usize>>>,
    /// Per relay the segment of the glue.
    to: Vec<usize>,
    c: i32,
}

parts! { Images { segment group share spot relay } Symmetry { order step turn tick shift to_next to_last arrow to c } }

/// The most images, the first one included: every turn gives itself again after so many.
const MOST: usize = 4;
/// All turns: 1 and 2 mirror, 4 swaps both directions.
const ALL: [usize; 8] = [0, 1, 2, 3, 4, 5, 6, 7];
/// The ones without a mirror: half a turn, and a quarter to either side.
const ROUND: [usize; 3] = [3, 5, 6];
/// With one of these, so many pistons may be their own image: those have to be in the very middle.
const OWN: usize = 2;
/// So many symmetries of one plan are enough.
const ENOUGH: usize = 16;
/// A step goes at most so far to the sides, and along x.
const ASIDE: i32 = 4;
const ALONG: i32 = 6;

fn turned(turn: usize, (y, z): Lane) -> Lane {
    let (y, z) = if turn & 4 != 0 { (z, y) } else { (y, z) };
    (if turn & 1 != 0 { -y } else { y }, if turn & 2 != 0 { -z } else { z })
}

/// The smallest number of times that makes `test` true.
fn order(test: impl Fn(usize) -> bool) -> Option<usize> {
    (1..=MOST).find(|&k| test(k))
}

/// The same ticks, so much later.
pub(super) fn later(set: &Bits, tick: i32, c: i32) -> Bits {
    Track::later(c, set, -tick)
}

impl Symmetry {
    /// Images that the arrows agree with: one segment gets any image, and along the arrows those of the others follow from that.
    fn follow(plan: &Plan, order: usize, tick: i32, mixer: &mut Mixer) -> Option<Vec<usize>> {
        let (c, all) = (plan.world.c, &plan.world.segments);
        // Per segment its arrows: the other end, and what kind of arrow it is.
        let mut ends: Vec<Vec<(usize, (bool, bool, usize))>> = vec![vec![]; all.len()];
        for g in &plan.groups {
            for (source, pull, count) in g.arrows.iter().zip(&g.counts).flat_map(|(arrow, &count)| arrow.0.iter().map(move |s| (s, arrow.1, count))) {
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
                let options: Vec<usize> = (0..all.len()).filter(|&to| !used[to] && later(&all[s].moves, tick, c) == all[to].moves && fits(to)).collect();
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
            let mut lengths: Vec<usize> = (1..=order).filter(|l| order.is_multiple_of(*l)).collect();
            mixer.shuffle(&mut lengths);
            let found = lengths.into_iter().find_map(|length| {
                let word = |k: usize| later(&all[first].moves, k as i32 * tick % c, c);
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
        Self::new(plan, (order, turn, tick, &segment.into_iter().map(Some).collect::<Vec<_>>()))
    }

    /// The steps that a plan can have: one segment gets any image, and along the arrows those of the others follow from that, as far as there are any. Those with the most images come first.
    pub fn steps(plan: &Plan) -> Vec<Arc<Self>> {
        let (c, all) = (plan.world.c, &plan.world.segments);
        let mut ends: Vec<Vec<(usize, (bool, bool, usize))>> = vec![vec![]; all.len()];
        for g in &plan.groups {
            for (source, pull, count) in g.arrows.iter().zip(&g.counts).flat_map(|(arrow, &count)| arrow.0.iter().map(move |s| (s, arrow.1, count))) {
                ends[g.victim].push((source, (false, pull, count)));
                ends[source].push((g.victim, (true, pull, count)));
            }
        }
        let mut seen: Vec<(usize, i32, Vec<Option<usize>>)> = vec![];
        for (a, b, tick) in (0..all.len()).flat_map(|a| (0..all.len()).flat_map(move |b| (0..c).map(move |t| (a, b, t)))) {
            if a == b || later(&all[a].moves, tick, c) != all[b].moves || seen.iter().any(|s| s.1 == tick && s.2[a] == Some(b)) { continue; }
            let (mut image, mut used) = (vec![None; all.len()], vec![false; all.len()]);
            (image[a], used[b]) = (Some(b), true);
            let mut todo = vec![a];
            while let Some(s) = todo.pop() {
                for &(other, kind) in ends[s].iter().filter(|e| image[e.0].is_none()).collect::<Vec<_>>() {
                    let fits = |to: usize| to != other && !used[to] && later(&all[other].moves, tick, c) == all[to].moves;
                    let to = ends[image[s].expect("it has one")].iter().find(|e| e.1 == kind && fits(e.0)).map(|e| e.0);
                    let Some(to) = to.filter(|_| image[other].is_none()) else { continue };
                    (image[other], used[to]) = (Some(to), true);
                    todo.push(other);
                }
            }
            // It may not come back to where it began.
            let ends_somewhere = |s: usize| std::iter::successors(Some(s), |&s| image[s]).take(all.len() + 1).count() <= all.len();
            if (0..all.len()).all(ends_somewhere) { seen.push((image.iter().flatten().count(), tick, image)); }
        }
        seen.sort_by_key(|s| std::cmp::Reverse(s.0));
        seen.truncate(ENOUGH);
        seen.iter().filter_map(|(_, tick, image)| Self::new(plan, (0, 0, *tick, image))).map(Arc::new).collect()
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
                let found = Self::new(plan, (order, turn, tick, &new.3.iter().copied().map(Some).collect::<Vec<_>>()));
                out.extend(found.filter(|y| y.own(plan) <= OWN).map(Arc::new));
                seen.push(new);
            }
        }
        out.sort_by_key(|y| std::cmp::Reverse(y.order));
        out
    }

    /// How many moves come from pistons that are their own image.
    fn own(&self, plan: &Plan) -> usize {
        let arrows = plan.groups.iter().enumerate().flat_map(|(g, group)| (0..group.counts.len()).map(move |a| (g, a)));
        arrows.filter(|&first| {
            let mut now = first;
            (1..self.order).any(|k| {
                let image = (self.to_next.group[now.0], self.arrow[now.0][now.1]);
                now = (image.0.expect("it is no step"), image.1.expect("it is no step"));
                now == first && k as i32 * self.tick % self.c == 0
            })
        }).map(|(g, a)| plan.groups[g].counts[a]).sum()
    }

    /// `order` 0: a step.
    fn new(plan: &Plan, (order, turn, tick, segment): (usize, usize, i32, &[Option<usize>])) -> Option<Self> {
        let (c, all, step) = (plan.world.c, &plan.world.segments, order == 0);
        let per = all[0].made(c);
        let group: Vec<Option<usize>> = plan.groups.iter().map(|g| plan.groups.iter().position(|h| Some(h.victim) == segment[g.victim])).collect();
        let arrow: Vec<Vec<Option<usize>>> = plan.groups.iter().zip(&group).map(|(g, h)| {
            let h = h.map(|h| &plan.groups[h]);
            (0..g.counts.len()).map(|a| match g.arrows.get(a) {
                None => h.map(|_| a),
                Some((sources, pull)) => {
                    let (h, to) = (h?, sources.iter().map(|s| segment[s]).collect::<Option<Bits>>()?);
                    h.arrows.iter().position(|b| *b == (to.clone(), *pull)).filter(|&b| h.counts[b] == g.counts[a])
                }
            }).collect()
        }).collect();
        // All arrows must have images too, unless it is a step.
        if !step && arrow.iter().flatten().any(Option::is_none) {
            return None;
        }
        let share: Vec<Vec<Option<Option<usize>>>> = plan.groups.iter().enumerate().map(|(g, from)| from.shares.iter().map(|share| {
            let to = &plan.groups[group[g]?];
            let by = match share.by { Some(s) => match segment[s] { None => return Some(None), by => by }, None => None };
            let mut arrows: Vec<usize> = share.arrows.iter().map(|&a| arrow[g][a]).collect::<Option<_>>()?;
            arrows.sort_unstable();
            let on = |t: usize| (t + tick as usize) % c as usize;
            let race = share.race.map(|race| Race { tick: on(race.tick), hits: race.hits.map(on) });
            Some(to.find((&arrows, &later(&share.moves, tick, c), &later(&share.shoves, tick, c), by, share.pistons, race)))
        }).collect()).collect();
        // The image of a spot does the same with the other segments.
        let key = |i: usize, map: &dyn Fn(usize) -> Option<usize>, tick: i32| {
            let (spot, q) = (&plan.spots[i], &plan.world.pistons[i]);
            let mut roles: Vec<_> = q.roles.iter().map(|r| (Shot::all_later(c, &r.shots, -tick), later(&r.track.moves, tick, c), later(&r.shoves, tick, c))).collect();
            roles.sort();
            // Those that go along by chance differ in who carries them.
            let mut carry = vec![];
            if q.firings().any(|roles| roles.iter().any(|r| r.track != roles[0].track)) {
                for (r, (t, one)) in q.roles.iter().flat_map(|r| r.carry.iter().enumerate().map(move |one| (r, one))) {
                    let mut by: Vec<usize> = one.iter().filter(|s| [spot.source, q.victim].contains(s)).map(map).collect::<Option<_>>()?;
                    by.sort_unstable();
                    carry.push((later(&r.track.moves, tick, c), (t as i32 + tick) % c, by, one.any));
                }
                carry.sort();
            }
            // What is no piston differs in when it pushes.
            let bumps = if roles.is_empty() { plan.world.bumps(spot.source, q.victim, spot.contact + 1).map(|ticks| later(&ticks, tick, c)) } else { None };
            Some((map(spot.source)?, map(q.victim)?, spot.plate, q.sticky, roles, carry, bumps))
        };
        let spots: HashMap<_, usize> = (0..plan.spots.len()).filter_map(|i| Some((key(i, &Some, 0)?, i))).collect();
        let spot: Vec<Option<usize>> = (0..plan.spots.len()).map(|i| spots.get(&key(i, &|s| segment[s], tick)?).copied()).collect();
        let shift: Vec<i32> = all.iter().map(|s| s.made(-tick) + (tick * per).div_euclid(c)).collect();
        let relay: Vec<Option<usize>> = plan.world.relays.iter().map(|l| {
            let image = Link { from: segment[l.from]?, to: segment[l.to]?, ahead: l.ahead + shift[l.from] - shift[l.to], on: l.on };
            plan.world.relays.iter().position(|r| *r == image)
        }).collect();
        let to_next = Images { segment: segment.to_vec(), group, share, spot, relay };
        let to_last = to_next.back(plan, &arrow);
        Some(Symmetry { order: if step { all.len() + 1 } else { order }, step, turn, tick, shift, to_next, to_last, arrow, to: plan.world.relays.iter().map(|l| l.to).collect(), c })
    }
}

impl Images {
    /// The other way round.
    fn back(&self, plan: &Plan, arrow: &[Vec<Option<usize>>]) -> Self {
        let turned = |list: &[Option<usize>]| {
            let mut out = vec![None; list.len()];
            list.iter().enumerate().for_each(|(i, to)| if let Some(to) = to { out[*to] = Some(i); });
            out
        };
        let group = turned(&self.group);
        let share = plan.groups.iter().zip(&group).map(|(to, &from)| to.shares.iter().enumerate().map(|(i, share)| {
            let from = from?;
            // Is there such an arrow at all?
            share.arrows.iter().all(|&a| arrow[from].contains(&Some(a))).then(|| self.share[from].iter().position(|image| *image == Some(Some(i))))
        }).collect()).collect();
        Images { segment: turned(&self.segment), group, share, spot: turned(&self.spot), relay: turned(&self.relay) }
    }
}

/// Without a symmetry, everything is its only image.
impl State {
    /// How many images the pistons of a job have.
    pub(super) fn count(&self, job: Job) -> usize {
        match &self.symmetry {
            Some(y) if y.step => self.shares(job.0, job.1).map_or(1, |all| all.len()),
            Some(y) => y.order,
            None => 1,
        }
    }
    pub(super) fn order(&self) -> usize {
        self.symmetry.as_ref().map_or(1, |s| s.order)
    }
    /// All images of a segment, itself first.
    pub(super) fn segments(&self, s: usize) -> impl Iterator<Item = usize> + '_ {
        self.images(s, |_, to, s| to.segment[s])
    }
    /// Is this the segment that its images are made from?
    pub(super) fn leads(&self, s: usize) -> bool {
        self.segments(s).all(|other| s <= other)
    }
    /// The segments that the images of these are made from.
    pub(super) fn leaders(&self, all: impl Iterator<Item = usize>) -> Vec<usize> {
        let mut out: Vec<usize> = all.filter_map(|s| self.segments(s).min()).collect();
        out.sort_unstable();
        out.dedup();
        out
    }
    /// All images of a share of a group, itself first. None if one of them is not possible.
    pub(super) fn shares(&self, group: usize, share: usize) -> Option<Vec<(usize, usize)>> {
        let images = self.images((group, Some(share)), |_, to, (g, share)| Some((to.group[g]?, to.share[g][share?]?)));
        images.map(|(g, share)| Some((g, share?))).collect()
    }
    /// All images of a block of segment s, itself first.
    pub(super) fn blocks(&self, s: usize, at: At) -> impl Iterator<Item = (usize, At)> + '_ {
        self.images((s, at), |y, to, (s, at)| Some((to.segment[s]?, self.place(y, to, s, at)?)))
    }
    /// The places of these blocks of any segments, seen from segment s. With a step not all images have the same pistons, so then those of its images count too, moved
    /// to where they would be in s itself.
    pub(super) fn seen<'s>(&'s self, s: usize, blocks: impl Iterator<Item = (usize, At)> + 's) -> impl Iterator<Item = At> + 's {
        let step = self.symmetry.as_ref().is_some_and(|y| y.step);
        blocks.filter_map(move |(from, at)| if step { self.blocks(from, at).find(|b| b.0 == s).map(|b| b.1) } else { (from == s).then_some(at) })
    }
    /// Itself, its image, the image of that and so on, and for a step then also what it is the image of.
    fn images<'s, T: PartialEq + Copy + 's>(&'s self, first: T, image: impl Fn(&Symmetry, &Images, T) -> Option<T> + Copy + 's) -> impl Iterator<Item = T> + 's {
        self.numbered(first, image).map(|(_, one)| one)
    }
    /// The same, with how many times further each of them is.
    fn numbered<'s, T: PartialEq + Copy + 's>(&'s self, first: T, image: impl Fn(&Symmetry, &Images, T) -> Option<T> + Copy + 's) -> impl Iterator<Item = (i32, T)> + 's {
        let next = move |now: &T| self.symmetry.as_ref().and_then(|y| image(y, &y.to_next, *now)).filter(|next| *next != first);
        let last = move |now: &T| self.symmetry.as_ref().filter(|y| y.step).and_then(|y| image(y, &y.to_last, *now));
        (0..).zip(std::iter::successors(Some(first), next).take(self.order())).chain((0..).map(|k: i32| -k).zip(std::iter::successors(Some(first), last)).skip(1))
    }
    /// The one that is `k` times further.
    fn image<T: PartialEq + Copy>(&self, k: i32, first: T, image: impl Fn(&Symmetry, &Images, T) -> Option<T> + Copy) -> Option<T> {
        let y = self.symmetry.as_ref()?;
        (0..k.abs()).try_fold(first, |one, _| image(y, if k < 0 { &y.to_last } else { &y.to_next }, one))
    }
    /// The place of the image of a block of segment s, or of what it is the image of.
    fn place(&self, y: &Symmetry, to: &Images, s: usize, at: At) -> Option<At> {
        let (lane, back) = (lane(at.0), std::ptr::eq(to, &raw const y.to_last));
        if back {
            // Only steps go back, and they do not turn.
            return Some((number((lane.0 - self.middle.0, lane.1 - self.middle.1)), at.1 - y.shift[to.segment[s]?] - self.along));
        }
        let (a, b) = turned(y.turn, lane);
        Some((number((a + self.middle.0, b + self.middle.1)), at.1 + y.shift[s] + self.along))
    }
    /// Puts the middle near this lane.
    pub(super) fn around(&mut self, at: Lane, mixer: &mut Mixer) {
        if let Some(y) = &self.symmetry {
            if y.step {
                let mut near = |most: i32| mixer.below(2 * most as usize + 1) as i32 - most;
                (self.middle, self.along) = ((near(ASIDE), near(ASIDE)), near(ALONG));
                return;
            }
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
    /// All images of a job, itself first. None if one of them is not possible. Where a column or a pair is its own image, its pistons are images of each other, if they are enough for that.
    pub(super) fn copies(&self, state: &State, job: Job) -> Option<Vec<Job>> {
        let shares = state.shares(job.0, job.1)?;
        // So many times further the same share comes again.
        let again = if state.symmetry.as_ref().is_some_and(|y| y.step) { 1 } else { state.order() / shares.len() };
        let all = if self.plan.groups[job.0].shares[job.1].pistons.is_multiple_of(again) { again } else { 1 };
        let number = |k: usize| job.2 / all * all + (job.2 + k) % all;
        Some((0..all).flat_map(|k| shares.iter().map(move |&(group, share)| (group, share, number(k)))).collect())
    }

    /// The images of a piston: its spots and places, itself first. None if one is missing.
    pub(super) fn pistons(&self, state: &State, job: Job, spot: usize, at: At) -> Option<Vec<(i32, (usize, At))>> {
        let hit = |spot: usize| self.plan.spots[spot].contact;
        let images = state.numbered((spot, at), |y, to, (spot, at)| {
            let next = to.spot[spot]?;
            let place = state.place(y, to, self.plan.world.pistons[spot].victim, (at.0, at.1 + hit(spot)))?;
            Some((next, (place.0, place.1 - hit(next))))
        });
        let mut all: Vec<(i32, (usize, At))> = images.collect();
        let Some(y) = &state.symmetry else { return Some(all) };
        if y.step {
            // At the ends there may be a spot, but no move for it.
            let groups: Vec<usize> = state.shares(job.0, job.1)?.into_iter().map(|share| share.0).collect();
            let victim = |spot: usize| self.plan.world.pistons[spot].victim;
            all.retain(|&(_, (spot, _))| groups.iter().any(|&g| self.plan.groups[g].victim == victim(spot)));
            return (all.len() == groups.len()).then_some(all);
        }
        // Or else the middle is at the wrong place for it.
        let &(_, (last, at)) = all.last()?;
        let next = y.to_next.spot[last]?;
        let place = state.place(y, &y.to_next, self.plan.world.pistons[last].victim, (at.0, at.1 + hit(last)))?;
        ((next, (place.0, place.1 - hit(next))) == all[0].1).then_some(all)
    }

    /// Does a piston fit in between its own images? They must be as many as the images of its job.
    pub(super) fn repeats(&self, state: &State, job: Job, spot: usize, at: At) -> bool {
        state.symmetry.is_none() || self.pistons(state, job, spot, at).is_some_and(|all| {
            self.copies(state, job).is_some_and(|images| images.len() == all.len()) && (1..all.len()).all(|k| {
                self.allowed(state, &[(Atom::Piston(spot), at)], Atom::Piston(all[k].1.0), all[k].1.1)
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
            self.pistons(next, p.job, p.spot, p.at)?
        } else {
            vec![]
        };
        let new: Vec<(usize, At)> = (0..self.n).flat_map(|s| next.glue[s][before.glue[s].len()..].iter().map(move |&at| (s, at)).collect::<Vec<_>>()).collect();
        for (s, at) in new {
            for (s, at) in next.blocks(s, at).skip(1).collect::<Vec<_>>() {
                if !next.glue[s].contains(&at) {
                    self.put(next, &atoms, s, at).then_some(())?;
                    atoms.push((Atom::Glue(s), at));
                }
            }
        }
        let source_image = |state: &State, k: i32, old: Source| state.image(k, old, |y, to, old| y.source(state, to, &old));
        if !y.step && (1..y.order).contains(&images.len()) {
            // The piston is its own image, so the blocks that power it must be too.
            let last = &next.pistons[first];
            for &i in last.source.iter().chain(last.blocks.iter()) {
                let old = next.sources[i]?;
                let image = source_image(next, images.len() as i32, old)?;
                if (image.segment, image.kind, image.at) != (old.segment, old.kind, old.at) {
                    return None;
                }
            }
        }
        let jobs = if images.is_empty() { vec![] } else { self.copies(next, next.pistons[first].job)? };
        for (&(k, (spot, at)), &job) in images.iter().zip(&jobs).skip(1) {
            let last = next.pistons[first].clone();
            if !self.allowed(next, &atoms, Atom::Piston(spot), at) {
                return None;
            }
            atoms.push((Atom::Piston(spot), at));
            let mut source = |i: usize| {
                let old = next.sources[i].unwrap();
                let image = source_image(next, k, old)?;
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
            let power = if let Some(i) = last.source { Some(source(i)?) } else { None };
            let mut blocks = last.blocks;
            for i in blocks.iter_mut() {
                *i = source(*i)?;
            }
            let mut needs = last.needs;
            for need in needs.iter_mut() {
                *need = next.image(k, *need, |y, to, (s, at)| Some((to.segment[s]?, next.place(y, to, s, at)?)))?;
            }
            // What it needs is there with all of its images.
            let mut leans = last.leans;
            for by in leans.iter_mut() {
                let job = next.pistons.iter().find(|p| (p.spot, p.at) == *by)?.job;
                *by = self.pistons(next, job, by.0, by.1)?.into_iter().find(|image| image.0 == k)?.1;
            }
            next.pistons.push(Placed { job, spot, at, needs, source: power, blocks, leans, ..last });
        }
        Some(())
    }

    /// The same flyer, from now on with one of the symmetries of the plan. None if it has none of them, or would need more blocks for it.
    pub(super) fn again(&mut self, state: &State) -> Option<State> {
        let all = self.tables.symmetries.get_or_init(|| Symmetry::round(self.plan));
        let p = state.pistons.first()?;
        let mut next = all.iter().find_map(|y| {
            let (to, image) = (turned(y.turn, lane(p.at.0)), y.to_next.spot[p.spot]?);
            let middles = state.pistons.iter().filter(|q| q.spot == image).map(|q| (lane(q.at.0).0 - to.0, lane(q.at.0).1 - to.1));
            middles.into_iter().find_map(|middle| self.with(state, y, middle))
        })?;
        let (fits, lost) = self.remove(&mut next, |_| false);
        (fits && lost.is_empty()).then_some(())?;
        (self.energy(&self.weights(&next)) <= self.energy(&self.weights(state)) + 1e-9).then_some(next)
    }

    fn with(&self, state: &State, y: &Arc<Symmetry>, middle: Lane) -> Option<State> {
        let mut next = State { symmetry: Some(y.clone()), middle, pistons: vec![], choice: Lists::new(self.plan.groups.len()), ..state.clone() };
        self.repeat(&State { glue: Lists::new(self.n), ..next.clone() }, &mut next)?;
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
        jobs.sort_unstable();
        jobs.dedup();
        jobs.iter().filter(|job| job.2 == 0).for_each(|job| next.choice.push(job.0, job.1));
        let whole = next.choice.iter().zip(&self.plan.groups).all(|(choice, group)| Self::left(group, choice).is_some_and(|left| left.0.is_empty()));
        if !whole || jobs.len() != next.pistons.len() || jobs.len() != state.pistons.len() {
            return None;
        }
        Some(next)
    }
}

impl Symmetry {
    /// Does this spot have the image that it needs?
    pub fn has(&self, spot: usize) -> bool {
        self.step || self.spot(spot).is_some()
    }
    pub fn spot(&self, spot: usize) -> Option<usize> {
        self.to_next.spot[spot]
    }
    pub fn is_step(&self) -> bool {
        self.step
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
        f64::from(self.shift[s])
    }

    fn source(&self, state: &State, to: &Images, old: &Source) -> Option<Source> {
        // No symmetry knows where the image of such a one is.
        if old.shared.is_some() { return None; }
        let turn = |d: u8| {
            let (lane, x) = step((0, 0), 0, d);
            (0..6).find(|&d| step((0, 0), 0, d) == (turned(self.turn, lane), x)).unwrap()
        };
        let kind = match old.kind {
            Kind::Observer(d) => Kind::Observer(turn(d)),
            Kind::Rod(d) => Kind::Rod(turn(d)),
            kind => kind,
        };
        let place = |s: usize, at: At| state.place(self, to, s, at);
        // The glue that it faces moves with its own segment.
        let of = old.relay.map_or(old.segment, |r| self.to[r]);
        let relay = if let Some(r) = old.relay { Some(to.relay[r]?) } else { None };
        let through = if let Some(glue) = old.through { Some(place(of, glue)?) } else { None };
        Some(Source { segment: to.segment[old.segment]?, kind, at: place(old.segment, old.at)?, through, relay, shared: None })
    }
}
